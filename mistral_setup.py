"""Private local Mistral key and project budget; no inference unless --smoke is explicit."""
import argparse
import asyncio
from copy import deepcopy
from datetime import datetime,timezone
from decimal import Decimal
import getpass
import json
import os
from pathlib import Path
import sqlite3
import subprocess
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
from catalogue import CATALOGUE
from external import ROOT,ExternalConfig,blockers,execute_provider,load_external
from groq_setup import private_write
from router import RouteRequest

KEY_PATH=ROOT/'data/mistral.key'
CONFIG_PATH=ROOT/'data/mistral.external.json'
PERIOD='tfm-mistral-project'
# New installs remain blocked until a budget is explicitly configured.
DEFAULT_BUDGET=Decimal('0')


def read_key():
    if not KEY_PATH.is_file():return None
    if KEY_PATH.is_symlink() or KEY_PATH.stat().st_mode & 0o077:raise ValueError('La clave debe estar en un archivo privado.')
    return KEY_PATH.read_text().strip()


def set_key():
    key=getpass.getpass('Clave Mistral (entrada oculta): ').strip()
    if not 16<=len(key)<=512 or not key.isascii() or any(c.isspace() for c in key):raise ValueError('Formato de clave no válido.')
    private_write(KEY_PATH,key+'\n')
    print('Clave guardada en privado; no se realizó ninguna llamada.')


def configure():
    if CONFIG_PATH.exists():
        current=load_external(CONFIG_PATH)
        if current.budget_period!=PERIOD or current.mode!='paid':
            raise ValueError('La configuración existente no coincide con el periodo de pago del proyecto; no se modifica.')
        return current
    raw=json.loads((ROOT/'config/mistral.example.json').read_text())
    raw.update(enabled=True,budget_eur=str(DEFAULT_BUDGET),budget_period=PERIOD)
    config=ExternalConfig.model_validate(raw)
    private_write(CONFIG_PATH,config.model_dump_json(indent=2)+'\n')
    return config


def remove_project_limit():
    """Explicit local action: preserve all provider settings, the period and the ledger."""
    current=configure()
    updated=current.model_copy(update={'budget_eur':None})
    private_write(CONFIG_PATH,updated.model_dump_json(indent=2)+'\n')
    return updated


def reserved_eur(ledger):
    ledger=Path(ledger)
    if not ledger.exists():return Decimal(0)
    with sqlite3.connect('file:'+str(ledger)+'?mode=ro',uri=True) as conn:
        exists=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='remote_reservations'").fetchone()
        value=conn.execute('SELECT COALESCE(SUM(micro_eur),0) FROM remote_reservations WHERE period=?',(PERIOD,)).fetchone()[0] if exists else 0
    return Decimal(value)/1000000


def readiness():
    config=load_external(CONFIG_PATH)
    if config.mode!='paid' or config.budget_period!=PERIOD:
        raise ValueError('Se requiere el perfil de pago del proyecto sin reiniciar su contador.')
    provider=next(p for p in config.providers if p.id=='mistral-paid')
    if provider.model!='mistral-large-4-0' or provider.endpoint!='https://api.eu.mistral.ai/v1/chat/completions':
        raise ValueError('El modelo y la región no coinciden con la configuración revisada.')
    key=read_key()
    if not key:raise ValueError('Falta la clave privada local.')
    os.environ[provider.key_env]=key
    reasons=blockers(config,CATALOGUE,provider,connection_test=True)
    if reasons:raise ValueError('Configuración bloqueada: '+','.join(reasons))
    return config,provider


def check_models():
    _,provider=readiness();host=urlsplit(provider.endpoint).netloc
    with httpx.Client(trust_env=False,follow_redirects=False,timeout=20) as client:
        response=client.get('https://'+host+'/v1/models',headers={'Authorization':'Bearer '+os.environ[provider.key_env]})
    if response.status_code!=200:
        return {'checked_at':datetime.now(timezone.utc).isoformat(),'endpoint_host':host,
                'http_status':response.status_code,'requested_model':provider.model,'available':False,'inference_calls':0}
    models=response.json().get('data',[])
    return {'checked_at':datetime.now(timezone.utc).isoformat(),'endpoint_host':host,
            'http_status':200,'requested_model':provider.model,
            'available':any(m.get('id')==provider.model for m in models),'inference_calls':0}


def redact_thinking(data):
    copy=deepcopy(data)
    for choice in copy.get('choices',[]):
        content=choice.get('message',{}).get('content')
        if isinstance(content,list):
            choice['message']['content']=[{'type':'thinking','omitted':True} if c.get('type')=='thinking' else c for c in content]
    return copy


async def smoke(folder):
    from evaluation.experiment import capture,configuration as cfg
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    config,provider=readiness();availability=check_models()
    capture.write_new(folder/'availability.json',availability)
    if not availability['available']:raise ValueError('Modelo no disponible en el endpoint europeo; no se cambia de región automáticamente.')
    ledger=ROOT/'data/remote_budget.sqlite'
    capture.write_new(folder/'plan.json',{'created_at':capture.now(),'purpose':'One public fictional integration control, not P1/P2/P3 characterization',
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'model':provider.model,'endpoint_host':urlsplit(provider.endpoint).hostname,'reasoning_effort':provider.reasoning_effort,
        'max_tokens':4096,'authorized_project_budget_eur':str(config.budget_eur) if config.budget_eur is not None else None,'budget_period':PERIOD,
        'reservation_rates_eur_per_million':{'input':'2','output':'6','kind':'conservative ceilings, not vendor prices'},
        'config_sha256':cfg.sha(CONFIG_PATH),'source_sha256':{n:cfg.sha(ROOT/n) for n in ('external.py','mistral_adapter.py','mistral_setup.py','router.py')},
        'reserved_before_eur':str(reserved_eur(ledger)),'max_api_attempts':1,'human_reviews':0,'P1_P2_P3_calls':0})
    request=RouteRequest(prompt='Prueba técnica con datos ficticios. Devuelve únicamente el objeto JSON {"estado":"LISTO"}.',
        task='summary',privacy='public',allow_remote=True,max_cost=.05,output_tokens=4096,expected_format='json')
    decision={'id':'mistral-smoke-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
    with capture.capture_lock():
        capture.append(folder/'journal.jsonl',{'event':'started','created_at':capture.now(),'decision_id':decision['id']})
        raw=[]
        def preserve(data):
            safe=redact_thinking(data);raw.append(safe)
            capture.append(folder/'provider-replies.jsonl',{'received_at':capture.now(),'thinking_omitted':True,'payload':safe})
        text,status=await execute_provider(decision,request,config,provider,ledger,capture_payload=preserve)
        result={'finished_at':capture.now(),'http_status':status,'response':text,'execution':decision['execution'],
            'raw_provider_thinking_redacted':raw,'reserved_after_eur':str(reserved_eur(ledger)),
            'model_identity_matches':decision['execution'].get('model') in ('mistral-large-4-0','mistral-large-4'),
            'literal_control_matches':json.loads(text)=={'estado':'LISTO'} if text else False,
            'energy_measured':False,'emissions_gco2e':None,'actual_invoiced_eur':None,'human_reviews':0,'P1_P2_P3_calls':0}
        capture.append(folder/'journal.jsonl',{'event':'result','result':result})
    capture.write_new(folder/'result.json',result)
    return {k:result[k] for k in ('http_status','model_identity_matches','literal_control_matches','reserved_after_eur')}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('set-key','configure','remove-project-limit','models','smoke'))
    p.add_argument('--output',type=Path);a=p.parse_args()
    try:
        if a.action=='set-key':set_key()
        elif a.action=='configure':
            c=configure();print(json.dumps({'configured':True,'budget_eur':str(c.budget_eur),'period':c.budget_period}))
        elif a.action=='remove-project-limit':
            c=remove_project_limit();print(json.dumps({'configured':True,'budget_eur':None,'period':c.budget_period,'ledger_reset':False}))
        elif a.action=='models':print(json.dumps(check_models(),ensure_ascii=False))
        else:
            if a.output is None:p.error('--output es obligatorio')
            print(json.dumps(asyncio.run(smoke(a.output)),ensure_ascii=False))
    except (ValueError,httpx.HTTPError) as error:
        raise SystemExit(type(error).__name__+': configuración o conexión no completada; no se muestra la clave.') from None
