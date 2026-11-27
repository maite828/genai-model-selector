"""Configurable external boundary. Defaults never open an HTTP client.

Adapters encode protocols; policy, accounting and privacy remain outside them.
"""
import argparse
import asyncio
from contextlib import closing
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_CEILING
import ipaddress
import json
import os
from pathlib import Path
import sqlite3
import time
from typing import Literal, Protocol
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from catalogue import Catalogue, load_catalogue
from execution import InvalidOutput, validate_output

ROOT = Path(__file__).resolve().parent


class Provider(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, allow_inf_nan=False)
    id: str = Field(pattern=r'^[a-zA-Z0-9_-]+$')
    candidate_id: str = Field(min_length=1)
    protocol: Literal['chat_completions'] = 'chat_completions'
    endpoint: str
    model: str = Field(min_length=1)
    key_env: str = Field(pattern=r'^[A-Z][A-Z0-9_]*$')
    auth: Literal['bearer', 'api-key'] = 'bearer'
    output_parameter: Literal['max_tokens', 'max_completion_tokens'] = 'max_tokens'
    json_mode: bool = False
    temperature: float | None = Field(default=None, ge=0, le=2)
    input_token_ceiling: int = Field(ge=1024, le=2000000)
    output_token_ceiling: int = Field(ge=32, le=2048)
    input_eur_per_million: Decimal | None = Field(default=None, ge=0)
    output_eur_per_million: Decimal | None = Field(default=None, ge=0)
    pricing_reference: str | None = None

    @model_validator(mode='after')
    def safe_endpoint(self):
        url = urlsplit(self.endpoint)
        if (url.scheme != 'https' or not url.hostname or url.username or url.password
                or url.fragment or not url.path or url.hostname == 'localhost'
                or url.hostname.endswith(('.localhost', '.local'))):
            raise ValueError('Use a complete HTTPS endpoint without embedded credentials.')
        try:
            address = ipaddress.ip_address(url.hostname)
        except ValueError:
            address = None
        if address and not address.is_global:
            raise ValueError('External endpoints cannot use private IP addresses.')
        # Queries may carry an API version, never authentication.
        from urllib.parse import parse_qsl
        if any(key != 'api-version' for key, _ in parse_qsl(url.query)):
            raise ValueError('Only api-version is allowed in endpoint query parameters.')
        return self


class ExternalConfig(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, allow_inf_nan=False)
    enabled: bool = False
    budget_eur: Decimal = Field(default=Decimal('0'), ge=0)
    budget_period: str = Field(default='unapproved', pattern=r'^[a-zA-Z0-9_-]+$')
    catalogue_sha256: str | None = Field(default=None, pattern=r'^[a-f0-9]{64}$')
    timeout_seconds: float = Field(default=60, gt=0, le=120)
    providers: list[Provider] = Field(default_factory=list)

    @model_validator(mode='after')
    def unique_bindings(self):
        for key in ('id', 'candidate_id'):
            values = [getattr(p, key) for p in self.providers]
            if len(set(values)) != len(values):
                raise ValueError('Duplicate provider or candidate binding.')
        return self


def load_external(path=None):
    path = Path(path or os.getenv('TFM_EXTERNAL_CONFIG') or ROOT/'config/external.json')
    return ExternalConfig.model_validate_json(path.read_text(encoding='utf-8'))


def blockers(config, catalogue, provider):
    reasons = []
    if not config.enabled:
        reasons.append('external_disabled')
    if config.budget_eur <= 0:
        reasons.append('api_budget_zero')
    if config.budget_period == 'unapproved':
        reasons.append('budget_period_unapproved')
    if catalogue.mode != 'empirical' or catalogue.digest != config.catalogue_sha256:
        reasons.append('empirical_catalogue_not_bound')
    if provider is None:
        return reasons + ['destination_not_configured']
    candidate = next((m for m in catalogue.models if m.id == provider.candidate_id), None)
    if candidate is None or candidate.location != 'remote':
        reasons.append('remote_candidate_not_found')
    if provider.endpoint.split('/')[2].split(':')[0].endswith('.invalid'):
        reasons.append('placeholder_endpoint')
    if provider.model.startswith('REPLACE_'):
        reasons.append('placeholder_model')
    if not os.getenv(provider.key_env, '').strip():
        reasons.append('credentials_missing')
    if (provider.input_eur_per_million is None or provider.output_eur_per_million is None
            or not provider.pricing_reference or not provider.pricing_reference.strip()):
        reasons.append('pricing_missing')
    return reasons


def readiness(config, catalogue):
    # No endpoint probes, key values, or key variable names in the public report.
    return {'enabled': config.enabled, 'budget_eur': float(config.budget_eur),
            'network_probe_performed': False,
            'providers': [{'id': p.id, 'candidate_id': p.candidate_id, 'model': p.model,
                           'protocol': p.protocol, 'ready': not blockers(config, catalogue, p),
                           'blockers': blockers(config, catalogue, p)} for p in config.providers]}


@dataclass
class Generation:
    text: str = field(repr=False)
    model: str
    finish_reason: str
    input_tokens: int | None
    output_tokens: int | None


class Adapter(Protocol):
    def payload(self, provider: Provider, request) -> dict: ...
    def parse(self, data: dict, expected_format: str) -> Generation: ...


class ChatCompletions:
    def payload(self, provider, request):
        body = {'model': provider.model, 'messages': [{'role': 'user', 'content': request.prompt}],
                'stream': False, provider.output_parameter: request.output_tokens}
        if provider.temperature is not None:
            body['temperature'] = provider.temperature
        if request.expected_format == 'json' and provider.json_mode:
            body['response_format'] = {'type': 'json_object'}
        return body

    def parse(self, data, expected_format):
        choices = data['choices']
        if not isinstance(choices, list) or len(choices) != 1:
            raise InvalidOutput('unexpected_choices')
        choice = choices[0]
        message = choice['message']
        if message.get('refusal') or message.get('tool_calls') or message.get('function_call'):
            raise InvalidOutput('unsupported_or_refused_output')
        text = validate_output({'done': True, 'done_reason': choice['finish_reason'],
                                'response': message.get('content')}, expected_format)
        usage = data.get('usage') or {}
        counts = [usage.get('prompt_tokens'), usage.get('completion_tokens')]
        if any(n is not None and (type(n) is not int or n < 0) for n in counts):
            raise InvalidOutput('invalid_usage')
        model = data.get('model')
        if not isinstance(model, str) or not model:
            raise InvalidOutput('missing_model_identity')
        return Generation(text, model, choice['finish_reason'], *counts)


ADAPTERS: dict[str, Adapter] = {'chat_completions': ChatCompletions()}


def reserve(path, period, decision_id, amount_micro_eur, limit_micro_eur):
    """Reserve once, atomically, across processes/restarts. Never refund uncertainty."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=5)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS remote_reservations '
                     '(decision_id TEXT PRIMARY KEY, period TEXT NOT NULL, micro_eur INTEGER NOT NULL)')
        conn.execute('BEGIN IMMEDIATE')
        used = conn.execute('SELECT COALESCE(SUM(micro_eur),0) FROM remote_reservations WHERE period=?', (period,)).fetchone()[0]
        if used + amount_micro_eur > limit_micro_eur:
            return False
        try:
            conn.execute('INSERT INTO remote_reservations VALUES (?,?,?)', (decision_id, period, amount_micro_eur))
        except sqlite3.IntegrityError:
            return False
    return True


async def execute_external(result, request, config: ExternalConfig, catalogue: Catalogue, ledger):
    started = time.perf_counter()
    execution = {'status': 'blocked', 'reason': None, 'attempts': [], 'policy_version': 'external-v1',
                 'energy_measured': False, 'energy_kwh': None, 'emissions_g': None,
                 'outcome_unknown': False}
    result['execution'] = execution
    selected = result.get('selected')
    provider = next((p for p in config.providers if selected and p.candidate_id == selected['id']), None)
    # Recheck local analysis and the raw declaration before reading a credential.
    if (not selected or selected['location'] != 'remote' or not selected['eligible']
            or request.privacy != 'public' or not request.allow_remote or result['analysis']['local_only']):
        execution['reason'] = 'privacy_or_selection_blocked'
        return None, 409
    reasons = blockers(config, catalogue, provider)
    if result['catalog_sha256'] != catalogue.digest:
        reasons.append('decision_catalogue_mismatch')
    if reasons:
        execution.update(reason=reasons[0], blockers=reasons)
        return None, 409
    if request.output_tokens > provider.output_token_ceiling:
        execution['reason'] = 'output_limit_exceeded'
        return None, 409
    # Byte length plus message overhead is a conservative precheck for byte-based
    # tokenizers, not a universal tokenizer. Provider context limits still apply.
    if len(request.prompt.encode('utf-8')) + 256 > provider.input_token_ceiling:
        execution['reason'] = 'input_limit_exceeded'
        return None, 409
    if request.expected_format == 'json' and not provider.json_mode:
        execution['reason'] = 'json_mode_not_supported'
        return None, 409
    # Rates in EUR / million tokens directly yield micro-EUR here. Reserve the
    # whole declared input ceiling, not a guessed token count. No automatic refunds.
    amount = int((provider.input_eur_per_million * provider.input_token_ceiling
                  + provider.output_eur_per_million * request.output_tokens).to_integral_value(rounding=ROUND_CEILING))
    limit = int(config.budget_eur * 1000000)
    if amount > int(Decimal(str(request.max_cost)) * 1000000):
        execution['reason'] = 'request_budget_insufficient_for_reservation'
        return None, 409
    # Zero prices do not bypass the explicit positive-budget gate above.
    try:
        reserved = reserve(ledger, config.budget_period, result['id'], amount, limit)
    except sqlite3.Error:
        execution['reason'] = 'budget_ledger_unavailable'
        return None, 409
    if not reserved:
        execution['reason'] = 'budget_exhausted_or_duplicate'
        return None, 409
    execution.update(status='failed', provider_id=provider.id, requested_model=provider.model,
                     reserved_eur=amount/1000000, cost_actual_eur=None)
    attempt = {'candidate_id': selected['id'], 'provider_id': provider.id, 'status': 'started'}
    execution['attempts'].append(attempt)
    secret = os.environ[provider.key_env].strip()
    headers = {'Authorization': 'Bearer '+secret} if provider.auth == 'bearer' else {'api-key': secret}
    adapter = ADAPTERS[provider.protocol]
    try:
        async with asyncio.timeout(config.timeout_seconds):
            async with httpx.AsyncClient(timeout=config.timeout_seconds, trust_env=False, follow_redirects=False) as client:
                response = await client.post(provider.endpoint, headers=headers, json=adapter.payload(provider, request))
                response.raise_for_status()
                generation = adapter.parse(response.json(), request.expected_format)
        execution.update(status='completed', reason=None, model=generation.model,
                         done_reason=generation.finish_reason, input_tokens=generation.input_tokens,
                         output_tokens=generation.output_tokens)
        attempt['status'] = 'completed'
        result['trace'].append('Ejecucion externa explicita: un intento, sin cambio de proveedor')
        return generation.text, 200
    except InvalidOutput as error:
        execution['reason'] = str(error)
    except httpx.HTTPStatusError as error:
        execution.update(reason='provider_http_error', http_status=error.response.status_code)
    except (TimeoutError, httpx.TimeoutException):
        execution.update(reason='timeout', outcome_unknown=True)
        return None, 504
    except httpx.TransportError:
        execution.update(reason='provider_transport_error', outcome_unknown=True)
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        execution.update(reason='invalid_provider_payload', outcome_unknown=True)
    finally:
        execution['latency_ms'] = round((time.perf_counter()-started)*1000, 3)
        if execution['status'] != 'completed':
            attempt.update(status='failed', reason=execution['reason'])
            result.update(status='abstained', selected=None)
            result['trace'].append('Abstencion: ejecucion externa no completada; sin reintento')
    return None, 502


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Revision externa sin llamadas de red')
    parser.add_argument('--config')
    parser.add_argument('--catalogue')
    args = parser.parse_args()
    print(json.dumps(readiness(load_external(args.config), load_catalogue(args.catalogue)), indent=2))
