"""Loopback-only prototype. Prompt and generated text are not persisted."""
import subprocess
import json
import os
from pathlib import Path
import secrets
import sqlite3
from contextlib import contextmanager

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from router import CATALOG, VERSION, WEIGHTS, RouteRequest, route
from catalogue import CATALOGUE, effective_weights
from execution import ExecutionPolicy, execute_local
from external import load_external, readiness, execute_external, test_free_connection
from agent import AgentPolicy, agent_route
from resources import snapshot
from costing import attach_local_accounting
from connections import connection_profiles
from direct import DirectRequest, available_models, execute_direct
from runtime_privacy import apply as guard_request, VERSION as PRIVACY_GUARD_VERSION, SHA as PRIVACY_GUARD_SHA
from agent_workflow import WorkflowRequest, CoordinatorPolicy
from agent_workflow_runtime import run_workflow
from evaluation_agent import EvaluationRequest, run_evaluation, QUALITY_FOLDER

ROOT = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv('TFM_DB_PATH', ROOT / 'data' / 'decisions.sqlite'))
TOKEN = secrets.token_urlsafe(32)
OLLAMA = 'http://127.0.0.1:11434'
LOCAL_BINDINGS = {'local-small': os.getenv('TFM_LOCAL_SMALL', ''),
                  'local-large': os.getenv('TFM_LOCAL_LARGE', '')}
EXECUTION_POLICY = ExecutionPolicy()
AGENT_POLICY = AgentPolicy(model=os.getenv('TFM_AGENT_MODEL', 'qwen2.5:latest'))
EXTERNAL = load_external()
REMOTE_LEDGER = ROOT / 'data' / 'remote_budget.sqlite'
app = FastAPI(title='Selector TFM', version='0.3.0')


@app.middleware('http')
async def local_access(request: Request, call_next):
    host = request.headers.get('host', '').split(':')[0]
    if host not in {'127.0.0.1', 'localhost', 'testserver'}:
        return JSONResponse({'detail': 'Acceso solo local'}, 403)
    if request.method not in {'GET', 'HEAD', 'OPTIONS'} and not secrets.compare_digest(request.headers.get('x-session-token', ''), TOKEN):
        return JSONResponse({'detail': 'Sesion no valida. Recarga la pagina.'}, 403)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'"
    response.headers['Cache-Control'] = 'no-store'
    return response


@contextmanager
def database():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        with conn:
            conn.execute('CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            yield conn
    finally:
        conn.close()


def save(result):
    with database() as conn:
        conn.execute('INSERT INTO decisions VALUES (?, ?)', (result['id'], json.dumps(result)))


@app.get('/api/config')
def config():
    return {'token': TOKEN, 'catalog': CATALOG, 'version': VERSION,
            'privacy_guard':{'version':PRIVACY_GUARD_VERSION,'sha256':PRIVACY_GUARD_SHA},
            'weights': {name: effective_weights(value, CATALOGUE) for name, value in WEIGHTS.items()},
            'catalog_sha256': CATALOGUE.digest, 'catalog_mode': CATALOGUE.mode,
            'calibration': CATALOGUE.calibration.model_dump() if CATALOGUE.calibration else None,
            'active_criteria': CATALOGUE.active_criteria,
            'execution_policy': EXECUTION_POLICY.model_dump(),
            'bindings': LOCAL_BINDINGS,
            'external': readiness(EXTERNAL, CATALOGUE),
            'connection_profiles': connection_profiles(EXTERNAL, CATALOGUE),
            'remote_execution': any(p['ready'] for p in readiness(EXTERNAL, CATALOGUE)['providers']),
            'api_budget_eur': float(EXTERNAL.budget_eur) if EXTERNAL.budget_eur is not None else None,
            'agent': {'model': AGENT_POLICY.model, 'local_only': True, 'max_steps': AGENT_POLICY.max_steps}}


@app.get('/api/evaluation/status')
def evaluation_status():
    from evaluation_agent import quality_state
    from evaluation.experiment.p2_report import public_status
    from evaluation.experiment.p2_completion import public_status as quality_status
    from evaluation.experiment.p3_capture import public_status as p3_status
    from evaluation.experiment.p3_completion import public_status as p3_quality_status
    from evaluation.experiment.p3_operational import public_status as operational_status
    try:
        state=quality_state()
        p3=p3_status(root=ROOT)
        p3_quality=p3_quality_status(root=ROOT)
        if p3_quality:
            p3={**p3,'quality_scored':p3_quality['rated'],'quality_unrated':p3_quality['unrated'],
                'quality_pending':0,'assessment_pass_complete':True}
        return {'components':state['components'],
                'accounted':state.get('all_original_answers_accounted',0),
                'quality_consolidated':state['full_quality_profile_consolidated'],
                'P2':public_status(root=ROOT),
                'P2_quality':quality_status(root=ROOT),
                'P3':p3,
                'P3_quality':p3_quality,
                'P3_op':operational_status(root=ROOT),
                'new_api_calls':0}
    except (OSError,ValueError,KeyError,subprocess.SubprocessError):
        raise HTTPException(409,'Los registros de calidad requieren revisión; no se han realizado inferencias.') from None


@app.get('/api/health')
def health():
    try:
        with httpx.Client(timeout=2, trust_env=False) as client:
            res = client.get(OLLAMA + '/api/tags')
            res.raise_for_status()
            models = [m['name'] for m in res.json().get('models', [])]
        return {'ollama': True, 'models': models}
    except (httpx.HTTPError, ValueError, KeyError):
        return {'ollama': False, 'models': []}


@app.get('/api/direct/models')
async def direct_models():
    return await available_models(EXTERNAL)


@app.post('/api/evaluation/run')
async def evaluation_run(body: EvaluationRequest):
    identifier='evaluation:'+str(body.run_id)
    with database() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS workflow_runs (id TEXT PRIMARY KEY, status TEXT NOT NULL, decision_id TEXT)')
        try:conn.execute('INSERT INTO workflow_runs VALUES (?, ?, NULL)', (identifier, 'running'))
        except sqlite3.IntegrityError:
            return JSONResponse({'detail':'Esta ejecución de evaluación ya se ha iniciado. No se repite.'},status_code=409)
    def progress(stage):
        with database() as conn:conn.execute('UPDATE workflow_runs SET status=? WHERE id=?',(stage,identifier))
    record=await run_evaluation(body,policy=CoordinatorPolicy(model=AGENT_POLICY.model),progress=progress)
    progress(record['status'])
    return JSONResponse(record,status_code=200 if record['status']!='failed' else 409)


@app.get('/api/evaluation/progress/{identifier}')
def evaluation_progress(identifier: str):
    from uuid import UUID
    try:identifier=str(UUID(identifier))
    except ValueError:raise HTTPException(422,'Identificador no válido')
    with database() as conn:
        exists=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='workflow_runs'").fetchone()
        row=conn.execute('SELECT status FROM workflow_runs WHERE id=?',('evaluation:'+identifier,)).fetchone() if exists else None
    counts={}
    # Only aggregate counts leave the server; journals and assessments remain private.
    if row and row[0]=='assess_open_answers':
        for name in ['control','p1']:
            path=QUALITY_FOLDER/(name+'-journal.jsonl')
            counts[name]=sum(json.loads(line).get('event')=='result' for line in path.read_text().splitlines()) if path.exists() else 0
    return {'status':row[0] if row else 'not_found','completed_api_calls':counts}


@app.get('/api/agent/progress/{identifier}')
def workflow_progress(identifier: str):
    from uuid import UUID
    try:identifier=str(UUID(identifier))
    except ValueError:raise HTTPException(422,'Identificador no válido')
    with database() as conn:
        exists=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='workflow_runs'").fetchone()
        row=conn.execute('SELECT status FROM workflow_runs WHERE id=?',(identifier,)).fetchone() if exists else None
    return {'status':row[0] if row else 'not_found'}


@app.post('/api/agent/run')
async def agent_workflow(body: WorkflowRequest):
    effective, privacy_guard = guard_request(body.request)
    body = body.model_copy(update={'request':effective})
    # Persistent claim prevents a browser/network retry from repeating inference.
    with database() as conn:
        conn.execute('CREATE TABLE IF NOT EXISTS workflow_runs (id TEXT PRIMARY KEY, status TEXT NOT NULL, decision_id TEXT)')
        try:
            conn.execute('INSERT INTO workflow_runs VALUES (?, ?, NULL)', (str(body.run_id), 'running'))
        except sqlite3.IntegrityError:
            return JSONResponse({'detail':'Este identificador de ejecución ya se ha utilizado. No se repite el envío.'}, status_code=409)
    def progress(stage):
        with database() as conn:conn.execute('UPDATE workflow_runs SET status=? WHERE id=?',(stage,str(body.run_id)))
    try:
        record, response, status = await run_workflow(body, EXTERNAL, LOCAL_BINDINGS, REMOTE_LEDGER,
                policy=CoordinatorPolicy(model=AGENT_POLICY.model), analyst_policy=AGENT_POLICY,progress=progress)
        record['runtime_privacy'] = privacy_guard
        save(record)
        with database() as conn:
            conn.execute('UPDATE workflow_runs SET status=?, decision_id=? WHERE id=?',
                         (record['workflow']['status'], record['id'], str(body.run_id)))
        return JSONResponse({'decision':record,'response':response,
                             'detail':'Flujo agéntico no completado; consulta la traza.'}, status_code=status)
    except Exception:
        with database() as conn:
            conn.execute('UPDATE workflow_runs SET status=? WHERE id=?', ('interrupted', str(body.run_id)))
        raise


@app.post('/api/direct/execute')
async def direct_execution(body: DirectRequest):
    effective, privacy_guard = guard_request(body.request)
    body = body.model_copy(update={'request':effective})
    record, response, status = await execute_direct(body, REMOTE_LEDGER)
    record['runtime_privacy'] = privacy_guard
    save(record)
    return JSONResponse({'decision': record, 'response': response,
                         'detail': 'Prueba directa; consulta el motivo si no se ha completado.'}, status_code=status)


async def prepare_decision(request):
    request, privacy_guard = guard_request(request)
    observed = snapshot()
    if request.analysis_mode == 'agent':
        result, effective = await agent_route(request, task_mode=request.task_mode, policy=AGENT_POLICY)
    else:
        result, effective = route(request), request
    result['host_resources_before'] = observed
    result['runtime_privacy'] = privacy_guard
    return result, effective


@app.post('/api/route')
async def select_model(request: RouteRequest):
    result, _ = await prepare_decision(request)
    save(result)
    return result


@app.post('/api/execute')
async def execute_model(request: RouteRequest):
    # Re-evaluate on the server; never trust a client-supplied model or decision.
    result, effective = await prepare_decision(request)
    selected = result['selected']
    if not selected:
        save(result)
        return JSONResponse({'detail':'No hay una selección ejecutable. Revisa la aclaración o los motivos de abstención.', 'decision':result}, status_code=409)
    if selected['location'] == 'remote':
        response, status = await execute_external(result, effective, EXTERNAL, CATALOGUE, REMOTE_LEDGER)
    else:
        response, status = await execute_local(result, effective, LOCAL_BINDINGS, OLLAMA, EXECUTION_POLICY)
        attach_local_accounting(result)
    result['host_resources_after'] = snapshot()
    save(result)
    if status != 200:
        return JSONResponse({'detail': 'La ejecucion no se ha completado. Consulta la traza de intentos; no se han relajado las restricciones.',
                             'decision': result}, status_code=status)
    return {'decision': result, 'response': response}


@app.get('/api/history')
def history():
    with database() as conn:
        rows = conn.execute('SELECT body FROM decisions ORDER BY rowid DESC LIMIT 100').fetchall()
    return [json.loads(row[0]) for row in rows]


@app.post('/api/external/test')
async def test_external_connection():
    record, response, status = await test_free_connection(EXTERNAL, REMOTE_LEDGER)
    save(record)
    return JSONResponse({'decision': record, 'response': response,
                         'detail': 'Prueba publica de conexion; no es una evaluacion de calidad.'}, status_code=status)


@app.delete('/api/history')
def clear_history():
    with database() as conn:
        conn.execute('DELETE FROM decisions')
    return {'deleted': True}


app.mount('/', StaticFiles(directory=ROOT / 'dist', html=True), name='ui')
