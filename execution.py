"""Bounded local execution, with metadata-only attempt records."""
import asyncio
import json
import math
import time
from resources import generation_timings
from verification import VerificationError

import httpx
from pydantic import BaseModel, ConfigDict, Field


class ExecutionPolicy(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, allow_inf_nan=False)
    version: str = 'local-execution-v2'
    retries_per_model: int = Field(default=1, ge=0, le=2)
    max_models: int = Field(default=2, ge=1, le=2)
    attempt_timeout_seconds: float = Field(default=90, gt=0, le=120)
    total_timeout_seconds: float = Field(default=180, gt=0, le=300)
    retry_delay_seconds: float = Field(default=.1, ge=0, le=2)


class InvalidOutput(ValueError):
    pass


def validate_output(data, expected_format, output_contract=None):
    if output_contract is not None and expected_format != 'json':
        raise InvalidOutput('json_contract_requires_json')
    if not isinstance(data, dict) or data.get('done') is not True:
        raise InvalidOutput('incomplete_response')
    if data.get('done_reason') != 'stop':
        raise InvalidOutput('truncated_response' if data.get('done_reason') == 'length' else 'unverified_termination')
    response = data.get('response')
    if not isinstance(response, str) or not response.strip():
        raise InvalidOutput('empty_response')
    if expected_format == 'json':
        def reject_constant(_):
            raise ValueError('non-finite')

        def unique_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('duplicate key')
                result[key] = value
            return result

        try:
            value = json.loads(response, parse_constant=reject_constant, object_pairs_hook=unique_keys)
            if not isinstance(value, dict):
                raise ValueError('object required')
            def finite(item):
                if isinstance(item, float) and not math.isfinite(item):
                    raise ValueError('non-finite')
                if isinstance(item, dict):
                    for child in item.values():
                        finite(child)
                elif isinstance(item, list):
                    for child in item:
                        finite(child)
            finite(value)
        except ValueError:
            raise InvalidOutput('invalid_json_object') from None
        if output_contract is not None:
            try:output_contract.validate_answer(value)
            except VerificationError:
                raise InvalidOutput('output_contract_mismatch') from None
    return response


async def execute_local(result, request, bindings, endpoint, policy):
    started = time.perf_counter()
    initial = result['selected']
    result['initial_selected_id'] = initial['id'] if initial else None
    attempts = []
    execution = {'status': 'failed', 'policy_version': policy.version, 'attempts': attempts,
                 'energy_measured': False, 'energy_kwh': None, 'emissions_g': None,
                 'outcome_unknown': False}
    result['execution'] = execution
    contract = getattr(request, 'output_contract', None)
    if contract is not None:
        execution['output_contract_verification'] = 'structure_only'
        execution['semantic_validation'] = 'not_performed'
    if not initial:
        execution.update(status='blocked', reason='no_admissible_candidate')
        return None, 409
    candidates = sorted((c for c in result['candidates'] if c['eligible'] and c['location'] == 'local'),
                        key=lambda c: (-c['score'], c['cost'], c['id']))
    configured = [c for c in candidates if bindings.get(c['id'])][:policy.max_models]
    if not configured:
        execution.update(status='blocked', reason='destination_not_configured')
        return None, 409
    current = None
    last_code = 'provider_unavailable'
    try:
        async with asyncio.timeout(policy.total_timeout_seconds):
            async with httpx.AsyncClient(timeout=policy.attempt_timeout_seconds, trust_env=False, follow_redirects=False) as client:
                for candidate in configured:
                    binding = bindings[candidate['id']]
                    for retry in range(policy.retries_per_model + 1):
                        current = {'candidate_id': candidate['id'], 'model': binding, 'retry': retry,
                                   'status': 'started'}
                        attempts.append(current)
                        attempt_started = time.perf_counter()
                        try:
                            async with asyncio.timeout(policy.attempt_timeout_seconds):
                                tags = await client.get(endpoint+'/api/tags')
                                tags.raise_for_status()
                                installed = tags.json().get('models', [])
                                model = next((m for m in installed if m.get('name') == binding), None)
                                expected = candidate.get('local_binding')
                                if expected and (binding != expected['name'] or not model or model.get('digest') != expected['digest']):
                                    current.update(status='blocked', reason='model_profile_mismatch')
                                    last_code = 'model_profile_mismatch'
                                    break
                                if not model or model.get('remote_host') or model.get('remote_model') or 'cloud' in binding.lower():
                                    current.update(status='blocked', reason='local_model_required')
                                    last_code = 'local_model_required'
                                    break
                                info = await client.post(endpoint+'/api/show', json={'model': binding})
                                info.raise_for_status()
                                if info.json().get('remote_host') or info.json().get('remote_model'):
                                    current.update(status='blocked', reason='local_model_required')
                                    last_code = 'local_model_required'
                                    break
                                payload = {'model': binding, 'prompt': request.prompt, 'stream': False, 'keep_alive': '2m',
                                           'options': {'temperature': 0, 'num_ctx': 4096, 'seed': 42,
                                                       'num_predict': request.output_tokens}}
                                if request.expected_format == 'json':
                                    payload['format'] = contract.schema() if contract is not None else 'json'
                                response = await client.post(endpoint+'/api/generate', json=payload)
                                response.raise_for_status()
                                data = response.json()
                                current.update(done_reason=data.get('done_reason'),
                                    input_tokens=data.get('prompt_eval_count'), output_tokens=data.get('eval_count'))
                                text = validate_output(data, request.expected_format, contract)
                                current['provider_timings_ms'] = generation_timings(data)
                                current.update(status='completed', model_digest=model.get('digest'))
                                execution.update(status='completed', model=binding, model_digest=model.get('digest'),
                                    context_tokens=4096, done_reason=data.get('done_reason'),
                                    input_tokens=data.get('prompt_eval_count'), output_tokens=data.get('eval_count'),
                                    fallback_used=candidate['id'] != initial['id'])
                                result['selected'] = candidate
                                if execution['fallback_used']:
                                    result['trace'].append('Recuperacion: alternativa local admisible')
                                return text, 200
                        except InvalidOutput as error:
                            last_code = str(error)
                            current.update(status='invalid', reason=last_code)
                            # An unfinished provider might still be using the GPU.
                            if last_code == 'incomplete_response':
                                execution['outcome_unknown'] = True
                                return None, 502
                            break
                        except httpx.HTTPStatusError as error:
                            code = error.response.status_code
                            last_code = 'provider_http_error'
                            current.update(status='failed', reason=last_code, http_status=code)
                            if code not in (429, 502, 503, 504):
                                break
                        except (TimeoutError, httpx.TimeoutException):
                            last_code = 'timeout'
                            current.update(status='failed', reason=last_code)
                            execution['outcome_unknown'] = True
                            # Cancellation of HTTP does not prove cancellation of inference.
                            return None, 504
                        except httpx.TransportError:
                            last_code = 'provider_transport_error'
                            current.update(status='failed', reason=last_code)
                            execution['outcome_unknown'] = True
                            return None, 502
                        except (ValueError, KeyError, TypeError, AttributeError):
                            last_code = 'invalid_provider_payload'
                            current.update(status='failed', reason=last_code)
                            execution['outcome_unknown'] = True
                            return None, 502
                        finally:
                            current['latency_ms'] = round((time.perf_counter()-attempt_started)*1000, 3)
                        if retry < policy.retries_per_model:
                            await asyncio.sleep(policy.retry_delay_seconds * (2**retry))
    except TimeoutError:
        last_code = 'total_timeout'
        if current and current['status'] == 'started':
            current.update(status='failed', reason=last_code)
        execution['outcome_unknown'] = True
        return None, 504
    finally:
        execution['latency_ms'] = round((time.perf_counter()-started)*1000, 3)
        if execution['status'] != 'completed':
            execution['reason'] = last_code
            execution['status'] = 'blocked' if last_code in {'local_model_required', 'model_profile_mismatch'} and all(a['status']=='blocked' for a in attempts) else 'failed'
            result['selected'] = None
            result['status'] = 'abstained'
            result['trace'].append('Abstencion: ejecucion no completada; restricciones conservadas')
    return None, 409 if execution['status'] == 'blocked' else 502
