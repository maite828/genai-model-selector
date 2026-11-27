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
from evaluation.energy.workload import (run_block,assess_coverage,WORKLOAD_VERSION,
    MIN_BLOCK_SECONDS,MAX_BLOCK_SECONDS,MIN_CALLS,MAX_CALLS,MIN_COVERAGE,MIN_COVERED_SAMPLES)


def now():return datetime.now(timezone.utc).timestamp()

async def main():
    if hasattr(os,'geteuid') and os.geteuid()==0:
        raise SystemExit('Run Python as the normal user, never with sudo.')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out=ROOT/'data'/('energy-controlled-'+stamp);out.mkdir(mode=0o700)
    raw=out/'powermetrics.plist';target=out/'experiment.json'
    report={'purpose':'exploratory local integration and sensor feasibility; not P1/P2/P3 or final energy benchmark',
        'status':'starting','api_calls':0,'new_downloads':0,'phases':[],
        'controller_version':'sustained-energy-v2','expected_samples':240,'workload_version':WORKLOAD_VERSION,
        'capture_plan':{'minimum_block_seconds':MIN_BLOCK_SECONDS,'maximum_block_seconds':MAX_BLOCK_SECONDS,
                        'minimum_calls':MIN_CALLS,'maximum_calls':MAX_CALLS,'minimum_coverage':MIN_COVERAGE,
                        'minimum_covered_samples':MIN_COVERED_SAMPLES,'fixed_order':True,'allows_energy_ranking':False},
        'timestamp_uncertainty_seconds':1,'baseline_label':'host before workload; other application activity not controlled',
        'source_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                         for p in [ROOT/'energy.py',ROOT/'execution.py',ROOT/'evaluation/energy/workload.py',Path(__file__).resolve()]}}
    def save():target.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print('Se registrarán unos cuatro minutos de datos. Solo se usan los modelos locales ya instalados.',flush=True)
    print('Si macOS pide contraseña, introdúcela aquí; no se envía al chat.',flush=True)
    save()
    with raw.open('wb') as stream:
        sampler=subprocess.Popen(['sudo','/usr/bin/powermetrics','--samplers','cpu_power,gpu_power,ane_power',
            '--sample-count','240','--sample-rate','1000','--format','plist'],stdout=stream)
        try:
            started=time.monotonic()
            while b'</plist>' not in raw.read_bytes():
                if sampler.poll() is not None:raise RuntimeError('Sensor process stopped before data')
                if time.monotonic()-started>120:raise RuntimeError('No sensor sample within startup limit')
                await asyncio.sleep(.5)
            report['status']='capturing'
            start=now();await asyncio.sleep(10)
            report['phases'].append({'kind':'before_workload','start_unix':start,'end_unix':now()});save()
            for model_id,model,profile in [('local-small','llama3.2:latest','cost'),('local-large','qwen2.5:latest','quality')]:
                phase={'kind':'generation_block','model_id':model_id,'model':model,'start_unix':now(),'executions':[]}
                report['phases'].append(phase)
                await run_block(model_id,model,profile,phase,save)
                phase['end_unix']=now();save()
                await asyncio.sleep(5)
            # Let the bounded privileged sampler finish naturally.
            await asyncio.to_thread(sampler.wait,timeout=255)
            if sampler.returncode!=0:raise RuntimeError('Sensor process failed')
            capture=read_powermetrics(raw)
            if capture['samples']!=report['expected_samples']:raise RuntimeError('Incomplete sensor capture')
            report['capture_summary']={k:v for k,v in capture.items() if k!='intervals'}
            for phase in report['phases']:
                if 'end_unix' in phase:
                    phase['energy_window']=summarize_window(capture,phase['start_unix'],phase['end_unix'])
                    if phase['kind']=='generation_block':phase['capture_assessment']=assess_coverage(phase,report['capture_plan'])
            report['all_generation_completed']=all(e['http_status']==200 for phase in report['phases'] for e in phase.get('executions',[]))
            report['all_generation_windows_accepted']=all(p['capture_assessment']['accepted'] for p in report['phases'] if p['kind']=='generation_block')
            report['status']=('completed_capture_accepted' if report['all_generation_completed'] and report['all_generation_windows_accepted'] else 'capture_completed_with_limitations')
        except Exception as error:
            report['status']='failed';report['failure_type']=type(error).__name__
            # Bounded sampler may continue to its 240-sample limit; never hide this.
            report['sampler_may_continue_to_sample_limit']=sampler.poll() is None
            print('La prueba se detuvo. El sensor puede terminar sus 240 muestras; no se han inventado resultados.',flush=True)
            raise
        finally:
            save();print('Informe local:',target,flush=True)

if __name__=='__main__':asyncio.run(main())
