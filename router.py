"""Deterministic routing over a validated, versioned catalogue."""
import os
import time
from datetime import datetime, timezone
from typing import Literal, TypedDict
from uuid import uuid4

os.environ['LANGSMITH_TRACING'] = 'false'
os.environ['LANGCHAIN_TRACING_V2'] = 'false'

from langgraph.graph import StateGraph, START, END
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from catalogue import CATALOGUE, CRITERIA, Catalogue, effective_weights
from privacy import inspect_privacy
from verification import OutputContract

VERSION = CATALOGUE.version
WEIGHTS = {
    'balanced': [0.34, 0.33, 0.33],
    'quality': [0.60, 0.20, 0.20],
    'cost': [0.20, 0.60, 0.20],
    'emissions': [0.20, 0.20, 0.60],
}
CATALOG = [m.model_dump() for m in CATALOGUE.models]


class RouteRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    prompt: str = Field(min_length=1, max_length=20000)
    task: Literal['knowledge', 'reasoning', 'code', 'summary', 'writing'] = 'summary'
    profile: Literal['balanced', 'quality', 'cost', 'emissions'] = 'balanced'
    privacy: Literal['public', 'internal', 'sensitive'] = 'internal'
    allow_remote: bool = False
    max_cost: float = Field(default=.02, ge=0, le=10)
    min_quality: float = Field(default=0, ge=0, le=1)
    output_tokens: int = Field(default=512, ge=32, le=4096)
    expected_format: Literal['text', 'json'] = 'text'
    output_contract: OutputContract | None = None
    analysis_mode: Literal['declared', 'agent'] = 'declared'
    task_mode: Literal['declared', 'automatic'] = 'declared'

    @model_validator(mode='after')
    def compatible_analysis(self):
        if self.output_contract is not None and self.expected_format != 'json':
            raise ValueError('Output contracts require JSON format.')
        if self.task_mode == 'automatic' and self.analysis_mode != 'agent':
            raise ValueError('Automatic task detection requires the local agent.')
        return self

    @field_validator('prompt')
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError('La solicitud no puede estar vacia.')
        return value.strip()


class State(TypedDict, total=False):
    request: dict
    analysis: dict
    candidates: list
    result: dict
    catalogue: dict
    phase_ms: dict


def analyze(state):
    req = state['request']
    privacy = inspect_privacy(req['prompt'], req['privacy'], req['allow_remote'])
    return {'analysis': {**privacy,
                         'input_tokens_estimated': max(1, (len(req['prompt']) + 3) // 4),
                         'task': req['task'], 'classifier': 'user-task + '+privacy['policy_version']}}



def evaluate(state):
    req, analysis = state['request'], state['analysis']
    scale = (analysis['input_tokens_estimated'] + req['output_tokens']) / 1000
    candidates = []
    for model in state['catalogue']['models']:
        quality = model['quality'][req['task']]
        cost = model['eur_per_1k'] * scale if model['eur_per_1k'] is not None else None
        emissions = model['g_per_1k'] * scale if model['g_per_1k'] is not None else None
        reasons = []
        if model['location'] == 'remote' and analysis['local_only']:
            reasons.append('Politica de privacidad: solo local')
        if cost is None:
            reasons.append('Coste sin evidencia: presupuesto no verificable')
        elif cost > req['max_cost']:
            reasons.append('Supera el presupuesto estimado')
        if quality is None:
            reasons.append('Calidad sin evidencia para esta familia')
        elif quality < req['min_quality']:
            reasons.append('Calidad de referencia inferior al umbral')
        if 'emissions' in state['catalogue']['active_criteria'] and emissions is None:
            reasons.append('Emisiones no estimables para el perfil activo')
        candidates.append({'id': model['id'], 'name': model['name'], 'location': model['location'],
                           'quality': quality, 'cost': cost, 'emissions': emissions,
                           'evidence': model['evidence'],
                           'local_binding': model.get('local_binding'),
                           'quality_samples': model.get('quality_samples', {}).get(req['task']),
                           'quality_interval': model.get('quality_intervals', {}).get(req['task']),
                           'eligible': not reasons, 'reasons': reasons})
    return {'candidates': candidates}


def decide(state):
    req = state['request']
    candidates = state['candidates']
    catalogue = Catalogue.model_validate(state['catalogue'])
    weights = effective_weights(WEIGHTS[req['profile']], catalogue)
    # Bounds use the full frozen catalogue, never just the admissible subset.
    bounds = {}
    for key in CRITERIA:
        available = [c[key] for c in candidates if c[key] is not None]
        bounds[key] = (min(available), max(available)) if available else (None, None)
    for candidate in candidates:
        values = []
        for key in CRITERIA:
            low, high = bounds[key]
            if key not in catalogue.active_criteria or candidate[key] is None:
                values.append(None)
                continue
            value = (candidate[key] - low) / (high - low) if high > low else 1.0
            if key != 'quality' and high > low:
                value = 1 - value
            values.append(value)
        candidate['normalized'] = dict(zip(('quality', 'cost', 'emissions'), values))
        candidate['contributions'] = [v * w if v is not None else None for v, w in zip(values, weights)]
        candidate['score'] = sum(v for v in candidate['contributions'] if v is not None) if candidate['eligible'] else None
    admissible = sorted((c for c in candidates if c['eligible']), key=lambda c: (-c['score'], c['cost'], c['id']))
    winner = admissible[0] if admissible else None
    return {'result': {'id': str(uuid4()), 'created_at': datetime.now(timezone.utc).isoformat(),
                      'catalog_version': catalogue.version, 'catalog_sha256': catalogue.digest,
                      'metric_source': 'synthetic-demonstration' if catalogue.mode == 'demonstration' else 'empirical-catalogue',
                      'active_criteria': catalogue.active_criteria,
                      'calibration': catalogue.calibration.model_dump() if catalogue.calibration else None,
                      'status': 'selected' if winner else 'abstained', 'selected': winner,
                      'analysis': state['analysis'], 'weights': weights,
                      'constraints': {**{k: v for k, v in req.items() if k not in ('prompt','output_contract')},
                          **({'output_contract': {'provided': True, 'field_count': len(req['output_contract']['fields']),
                                'verification_scope':'structure_only'}} if req.get('output_contract') else {})},
                      'candidates': candidates, 'bounds': bounds,
                      'trace': ['Analisis local', 'Evaluacion de restricciones', 'Normalizacion del catalogo',
                                'Seleccion WSM' if winner else 'Abstencion: ningun candidato admisible'],
                      'execution': None}}


def timed_node(name, function):
    def invoke(state):
        started = time.perf_counter()
        update = function(state)
        elapsed = (time.perf_counter()-started)*1000
        update['phase_ms'] = {**state.get('phase_ms', {}), name: elapsed}
        if 'result' in update:
            update['result']['phase_ms'] = update['phase_ms']
        return update
    return invoke


builder = StateGraph(State)
builder.add_node('analyze', timed_node('analyze', analyze))
builder.add_node('evaluate', timed_node('evaluate', evaluate))
builder.add_node('decide', timed_node('decide', decide))
builder.add_edge(START, 'analyze')
builder.add_edge('analyze', 'evaluate')
builder.add_edge('evaluate', 'decide')
builder.add_edge('decide', END)
graph = builder.compile()


def route(request: RouteRequest, catalogue: Catalogue | None = None):
    snapshot = (catalogue or CATALOGUE).model_dump()
    started = time.perf_counter()
    result = graph.invoke({'request': request.model_dump(), 'catalogue': snapshot})['result']
    result['selection_latency_ms'] = (time.perf_counter()-started)*1000
    return result
