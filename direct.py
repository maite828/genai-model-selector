"""Explicit model trials, separate from WSM and sealed experiments."""
from datetime import datetime, timezone
import os
from uuid import uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from catalogue import CATALOGUE
from connections import connection_profiles
from execution import ExecutionPolicy, execute_local
from external import ROOT, blockers, execute_provider, load_external
from privacy import inspect_privacy
from router import RouteRequest

OLLAMA = 'http://127.0.0.1:11434'


class DirectRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    destination_id: str = Field(min_length=1, max_length=512)
    request: RouteRequest

    @model_validator(mode='after')
    def declared_trial(self):
        if self.request.analysis_mode != 'declared' or self.request.task_mode != 'declared' or self.request.min_quality:
            raise ValueError('Direct trials require a declared task and no quality threshold; no WSM is performed.')
        return self


def remote_profile(identifier):
    if identifier == 'groq-free':
        from groq_setup import CONFIG_PATH, read_key
    elif identifier == 'mistral-paid':
        from mistral_setup import CONFIG_PATH, read_key
    else:
        raise ValueError('Unknown provider')
    config = load_external(CONFIG_PATH)
    provider = next(p for p in config.providers if p.id == identifier)
    return config, provider, read_key


async def available_models(active):
    models = []
    ollama = False
    try:
        async with httpx.AsyncClient(timeout=3, trust_env=False, follow_redirects=False) as client:
            response = await client.get(OLLAMA+'/api/tags')
            response.raise_for_status()
            for model in response.json().get('models', []):
                name = model.get('name')
                if not isinstance(name, str) or model.get('remote_host') or model.get('remote_model') or 'cloud' in name.lower():
                    continue
                models.append({'id': 'ollama:'+name, 'provider': 'Ollama', 'model': name,
                               'location': 'local', 'ready': True, 'blockers': [], 'digest': model.get('digest')})
            ollama = True
    except (httpx.HTTPError, ValueError, TypeError, AttributeError):
        pass
    for profile in connection_profiles(active, CATALOGUE):
        for provider in profile['providers']:
            if provider['id'] not in {'groq-free', 'mistral-paid'}:
                continue
            reasons = [r for r in provider['connection_test_blockers'] if r != 'profile_inactive']
            if provider.get('credential_state') in {'saved', 'loaded'}:
                reasons = [r for r in reasons if r != 'credentials_missing']
            models.append({'id': provider['id'], 'provider': profile['label'], 'model': provider['model'],
                           'location': 'remote', 'ready': not reasons, 'blockers': reasons,
                           'budget_eur': profile['budget_eur'], 'mode': profile['mode']})
            try:
                _, bound, _ = remote_profile(provider['id'])
                models[-1]['output_token_ceiling'] = bound.output_token_ceiling
            except (OSError, ValueError, StopIteration):
                models[-1].update(ready=False, blockers=['destination_not_configured'])
    return {'models': models, 'ollama': ollama,
            'purpose': 'Explicit trials; not automatic selection or experimental evaluation.'}


async def execute_direct(body, ledger, *, local_binding=None):
    request = body.request
    privacy = inspect_privacy(request.prompt, request.privacy, request.allow_remote)
    record = {'id': str(uuid4()), 'created_at': datetime.now(timezone.utc).isoformat(),
              'status': 'direct_trial', 'selection_method': 'manual', 'purpose': 'direct_trial',
              'constraints': request.model_dump(exclude={'prompt', 'output_contract'}),
              'analysis': privacy, 'selected': None, 'candidates': [],
              'trace': ['Elección manual; sin WSM, métricas de calidad ni participación en P1/P2/P3.']}

    def blocked(reason):
        record['execution'] = {'status': 'blocked', 'reason': reason, 'attempts': []}
        return record, None, 409

    identifier = body.destination_id
    if identifier.startswith('ollama:'):
        model = identifier[len('ollama:'):]
        if not model or len(model) > 256:
            return blocked('local_model_required')
        # Internal sort fields only; remove before persistence and presentation.
        candidate = {'id': identifier, 'name': model, 'location': 'local', 'eligible': True, 'score': 0, 'cost': 0}
        if local_binding is not None:
            candidate['local_binding'] = local_binding
        record['selected'] = candidate
        record['candidates'] = [candidate]
        try:
            text, status = await execute_local(record, request, {identifier: model}, OLLAMA,
                                               ExecutionPolicy(retries_per_model=0, max_models=1))
        finally:
            candidate.pop('score', None)
            candidate.pop('cost', None)
        return record, text, status

    # Check before loading credentials, reserving quota or opening remote transport.
    if privacy['local_only']:
        return blocked('privacy_or_selection_blocked')
    try:
        config, provider, read_key = remote_profile(identifier)
        key = read_key()
        if not key:
            return blocked('credentials_missing')
        os.environ[provider.key_env] = key
        reasons = blockers(config, CATALOGUE, provider, connection_test=True)
    except (OSError, ValueError, StopIteration):
        return blocked('destination_not_configured')
    if reasons:
        return blocked(reasons[0])
    record['selected'] = {'id': provider.candidate_id, 'name': provider.model, 'location': 'remote', 'eligible': True}
    text, status = await execute_provider(record, request, config, provider, ledger)
    return record, text, status
