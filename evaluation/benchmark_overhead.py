"""Paired graph/direct benchmark. No model calls, no economic conclusions."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from router import RouteRequest,route,analyze,evaluate,decide
from catalogue import CATALOGUE

def direct(request):
    state={'request':request.model_dump(),'catalogue':CATALOGUE.model_dump()}
    for function in (analyze,evaluate,decide):state.update(function(state))
    return state['result']

def stable(result):
    return {k:v for k,v in result.items() if k not in ('id','created_at','phase_ms','selection_latency_ms')}

def main(n):
    if n<100:raise ValueError('At least 100 pairs required')
    cases=[RouteRequest(prompt='Caso sintético de medición.',task=t,privacy=p,profile=w)
           for t in ['code','summary','writing','knowledge','reasoning'] for p in ['public','sensitive'] for w in ['balanced','cost','quality','emissions']]
    for request in cases:route(request);direct(request)
    samples=[]
    for i in range(n):
        request=cases[i%len(cases)];values={};outputs={}
        for name in (['graph','direct'] if i%2 else ['direct','graph']):
            start=time.perf_counter_ns();outputs[name]=(route if name=='graph' else direct)(request)
            values[name+'_ms']=(time.perf_counter_ns()-start)/1e6
        if stable(outputs['graph'])!=stable(outputs['direct']):raise AssertionError('Different decisions')
        values['overhead_ms']=values['graph_ms']-values['direct_ms'];samples.append(values)
    def stats(key):
        values=sorted(s[key] for s in samples)
        return {'median_ms':statistics.median(values),'p95_ms':values[math.ceil(.95*len(values))-1]}
    report={'created_at':datetime.now(timezone.utc).isoformat(),'pairs':n,'case_templates':len(cases),
        'scope':'decision graph only; excludes agent, generation, HTTP, persistence and resource probes',
        'catalog_mode':CATALOGUE.mode,'catalog_sha256':CATALOGUE.digest,'python':platform.python_version(),
        'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'router.py',ROOT/'privacy.py',Path(__file__)]},
        'paired_decisions_equal':True,'summary':{k:stats(k) for k in ['graph_ms','direct_ms','overhead_ms']},'samples':samples}
    path=ROOT/'data'/'verification-agent'/('overhead-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['summary']));print(path)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--pairs',type=int,default=1000)
    main(parser.parse_args().pairs)
