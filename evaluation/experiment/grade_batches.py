"""Present unchanged public P1 answers in bounded experimental batches.

The app's 20k-character single-request limit is unchanged. This separate public-only,
zero-cost batch type retains the provider's declared 40k-byte input ceiling.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Literal
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from pydantic import Field
from evaluation.experiment import grading_normalize as scoring, anchored_judge as anchors, groq_judge as base, capture,configuration as cfg


class BatchRequest(base.RouteRequest):
    prompt:str=Field(min_length=1,max_length=40000)
    privacy:Literal['public']='public'
    allow_remote:Literal[True]=True
    max_cost:Literal[0]=0


def present(chunk):
    cases=[]
    for row in chunk:
        packet=row['packet'];prep=packet['preprocessing']
        facts={k:prep[k] for k in ('word_count','known_format_checks')}
        if 'json_structure' in prep:
            facts['json_structure']={k:prep['json_structure'][k] for k in ('coverage_level','delivered_fields','required_count')}
        cases.append({'id':row['id'],**{k:packet[k] for k in ('prompt','response','reference')},'preprocessing':facts})
    return anchors.INSTRUCTIONS+'\n'+json.dumps({'cases':cases},ensure_ascii=False,separators=(',',':'))


def prepare(folder):
    source=ROOT/'data/experiment/p1_open_quality';previous=base.load(source)
    if (source/'p1-journal.jsonl').exists():raise ValueError('Prior phase has attempts; do not replace it.')
    if not scoring.validate(source)['passed']:raise ValueError('Control gate failed.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    if base.quota_state(config)['remaining']<8:raise ValueError('Insufficient unchanged Free slots.')
    rows=json.loads((source/'packets.json').read_text());checks=[]
    for start in range(0,len(rows),anchors.BATCH):
        text=present(rows[start:start+anchors.BATCH])
        BatchRequest(prompt=text,task='knowledge',output_tokens=base.OUTPUT,expected_format='json')
        if len(text.encode())+256>previous['provider']['input_token_ceiling']:raise ValueError('Provider byte bound exceeded.')
        checks.append({'characters':len(text),'utf8_bytes':len(text.encode()),'payload_sha256':hashlib.sha256(text.encode()).hexdigest()})
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    names=('packets.json','mapping.json','controls.json','control-reanalysis-input.json')
    for name in names:capture.write_new(folder/name,json.loads((source/name).read_text()))
    capture.write_new(folder/'batch-preflight.json',checks)
    plan={**previous,'version':'p1-open-quality-batched-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{**previous['source_sha256'],str(Path(__file__).relative_to(ROOT)):cfg.sha(__file__)},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in (*names,'batch-preflight.json')},
          'batch_request_schema':BatchRequest.model_json_schema(),
          'presentation':'Question, original answer, reference, word count and objective flags unchanged. '
            'Only JSON whitespace and duplicate descriptions/scope strings in preprocessing metadata removed. '
            'Experimental batch request is public-only, zero-cost, with the predeclared provider byte bound. '
            'The earlier app-request length error occurred BEFORE any P1 journal entry or API attempt.',
          'limitations':previous['limitations']+['P1 uses a compact metadata presentation; control replies came from fuller metadata. '
            'No sensitivity experiment for this representation is claimed.']}
    capture.write_new(folder/'plan.json',plan);return plan


async def run(folder):
    folder=Path(folder);plan=base.load(folder)
    if not scoring.validate(folder)['passed']:raise ValueError('Control gate failed; no P1.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    provider=base.Provider.model_validate(plan['provider'])
    rows=json.loads((folder/'packets.json').read_text());preflight=json.loads((folder/'batch-preflight.json').read_text())
    journal=folder/'p1-journal.jsonl'
    if capture.read_lines(journal):raise ValueError('Phase already started; no automatic replay.')
    os.environ[provider.key_env]=base.read_key();active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for index,start in enumerate(range(0,len(rows),anchors.BATCH)):
            chunk=rows[start:start+anchors.BATCH];text=present(chunk)
            if hashlib.sha256(text.encode()).hexdigest()!=preflight[index]['payload_sha256']:raise ValueError('Batch payload changed.')
            await base.wait_for_slot(config)
            reasons=base.blockers(config,base.CATALOGUE,provider,connection_test=True)
            if reasons:raise ValueError('Readiness failed: '+','.join(reasons))
            request=BatchRequest(prompt=text,task='knowledge',output_tokens=base.OUTPUT,expected_format='json')
            key=f'P1-{index+1:02d}';decision={'id':'batch-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
            answer,status=await base.execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
            execution=decision['execution'];unknown=execution.get('outcome_unknown',False)
            result={'status':status,'execution':execution,'raw':raw,'response':answer,'assessments':{},
                    'outcome_unknown':unknown,'integrity_ok':not unknown,'ids':[r['id'] for r in chunk]}
            if status==200:
                try:result['assessments']=scoring.parse_batch(answer,chunk)
                except ValueError:result['parse_error']='invalid_normalized_schema_or_ids'
            capture.append(journal,{'event':'result','blind_id':key,'result':result,'finished_at':capture.now()})
            print(key,status,'parsed',len(result['assessments']),flush=True)
            if unknown:raise ValueError('Unknown provider outcome; no replay.')
            active.unlink()
            if status!=200 or not result['assessments']:raise ValueError('Batch failed; stopped without replay.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','grade','report'))
    p.add_argument('folder',type=Path);a=p.parse_args()
    if a.action=='prepare':print(json.dumps({'planned_calls':prepare(a.folder)['maximum_calls']}))
    elif a.action=='grade':asyncio.run(run(a.folder))
    else:
        summary,rows=scoring.report(a.folder);capture.write_new(a.folder/'result.json',summary);capture.write_new(a.folder/'grades.json',rows)
        candidate=scoring.old.candidate(summary);candidate['version']='p1-open-candidate-batched-v1'
        capture.write_new(a.folder/'catalogue.candidate.json',candidate);print(json.dumps(summary['summary'],indent=2))
