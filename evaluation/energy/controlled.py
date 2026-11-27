"""Interactive two-model local capture. No API provider or new model downloads.
Only powermetrics is privileged. Python and model execution run as the user.
"""
import asyncio
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from energy import read_powermetrics,summarize_window
from router import RouteRequest,route
from execution import ExecutionPolicy,execute_local


def now():return datetime.now(timezone.utc).timestamp()

async def main():
    if hasattr(os,'geteuid') and os.geteuid()==0:
        raise SystemExit('Run Python as the normal user, never with sudo.')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'data'/('energy-controlled-'+stamp);out.mkdir(mode=0o700)
    raw=out/'powermetrics.plist';target=out/'experiment.json'
    policy=ExecutionPolicy(attempt_timeout_seconds=15,total_timeout_seconds=15,max_models=1,retries_per_model=0)
    report={'purpose':'exploratory local integration and sensor feasibility; not P1/P2/P3 or final energy benchmark',
        'status':'starting','api_calls':0,'new_downloads':0,'phases':[],
        'timestamp_uncertainty_seconds':1,'baseline_label':'host before workload; other application activity not controlled',
        'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in [ROOT/'energy.py',ROOT/'execution.py',Path(__file__).resolve()]}}
    def save():target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('Se registrarán unos dos minutos de datos. Solo se usan los modelos locales ya instalados.',flush=True)
    print('Si macOS pide contraseña, introdúcela aquí; no se envía al chat.',flush=True)
    save()
    with raw.open('wb') as stream:
        sampler=subprocess.Popen(['sudo','/usr/bin/powermetrics','--samplers','cpu_power,gpu_power,ane_power',
            '--sample-count','120','--sample-rate','1000','--format','plist'],stdout=stream)
        try:
            started=time.monotonic()
            while b'</plist>' not in raw.read_bytes():
                if sampler.poll() is not None:raise RuntimeError('Sensor process stopped before data')
                if time.monotonic()-started>120:raise RuntimeError('No sensor sample within startup limit')
                await asyncio.sleep(.5)
            report['status']='capturing'
            start=now();await asyncio.sleep(5)
            report['phases'].append({'kind':'before_workload','start_unix':start,'end_unix':now()});save()
            for model_id,model,profile in [('local-small','llama3.2:latest','cost'),('local-large','qwen2.5:latest','quality')]:
                phase={'kind':'generation_block','model_id':model_id,'model':model,'start_unix':now(),'executions':[]}
                report['phases'].append(phase)
                for repetition in range(3):
                    request=RouteRequest(prompt='Responde exactamente con la palabra LISTO.',profile=profile,privacy='internal',allow_remote=False,output_tokens=64)
                    decision=route(request)
                    if not decision['selected'] or decision['selected']['id']!=model_id:
                        raise RuntimeError('Catalogue did not select the intended local model')
                    response,status=await execute_local(decision,request,{model_id:model},'http://127.0.0.1:11434',policy)
                    phase['executions'].append({'http_status':status,'execution':decision['execution'],
                        'response_sha256':hashlib.sha256((response or '').encode()).hexdigest(),
                        'advisory_exact_word_match':(response or '').strip()=='LISTO'})
                    save()
                    print(model,'prueba',repetition+1,'estado',status,flush=True)
                    if decision['execution'].get('outcome_unknown'):
                        raise RuntimeError('Inference outcome uncertain; no further generation launched')
                phase['end_unix']=now();save()
                await asyncio.sleep(3)
            # Let the bounded privileged sampler finish naturally.
            await asyncio.to_thread(sampler.wait,timeout=135)
            if sampler.returncode!=0:raise RuntimeError('Sensor process failed')
            capture=read_powermetrics(raw)
            if capture['samples']!=120:raise RuntimeError('Incomplete sensor capture')
            report['capture_summary']={k:v for k,v in capture.items() if k!='intervals'}
            for phase in report['phases']:
                if 'end_unix' in phase:phase['energy_window']=summarize_window(capture,phase['start_unix'],phase['end_unix'])
            report['all_generation_completed']=all(e['http_status']==200 for phase in report['phases'] for e in phase.get('executions',[]))
            report['status']='completed' if report['all_generation_completed'] else 'capture_completed_with_generation_failures'
        except Exception as error:
            report['status']='failed';report['failure_type']=type(error).__name__
            # Bounded sampler may continue to its 120-sample limit; never hide this.
            report['sampler_may_continue_to_sample_limit']=sampler.poll() is None
            print('La prueba se detuvo. El sensor puede terminar sus 120 muestras; no se han inventado resultados.',flush=True)
            raise
        finally:
            save();print('Informe local:',target,flush=True)

if __name__=='__main__':asyncio.run(main())
