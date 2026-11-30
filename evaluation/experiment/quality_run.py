"""Current P1 open-quality protocol: eight responses/call, 4096 output tokens.

Uniform replacement pass; no pooling with the truncated 15-case pilot. Shared
20/day and 100-total Free limits remain unchanged; resume only unattempted IDs.
"""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from pydantic import Field
from evaluation.experiment import grade_records as records, grade_batches as batching, anchored_judge as anchors, reference_judge as ref, groq_judge as base, grade_open as old,capture,configuration as cfg

BATCH=8
OUTPUT=4096


class JudgeProvider(base.Provider):
    output_token_ceiling:int=Field(ge=32,le=4096)


class JudgeRequest(batching.BatchRequest):
    output_tokens:int=Field(default=OUTPUT,ge=32,le=OUTPUT)


def prepare(folder):
    source=ROOT/'data/experiment/p1_quality_current';previous=base.load(source)
    if (ROOT/'data/experiment/active-attempt.json').exists():raise ValueError('Prior attempt still active.')
    events=capture.read_lines(source/'p1-journal.jsonl')
    pilot=[e['result'] for e in events if e['event']=='result']
    if any(r['outcome_unknown'] for r in pilot):raise ValueError('Uncertain pilot outcome requires recovery.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    provider=JudgeProvider.model_validate({**previous['provider'],'input_token_ceiling':24000,'output_token_ceiling':OUTPUT})
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    names=('packets.json','mapping.json','controls.json')
    for name in names:capture.write_new(folder/name,json.loads((source/name).read_text()))
    rows=json.loads((folder/'packets.json').read_text());controls=json.loads((folder/'controls.json').read_text())
    chunks=[controls]+[rows[i:i+BATCH] for i in range(0,len(rows),BATCH)];checks=[]
    for chunk in chunks:
        text=batching.present(chunk)
        JudgeRequest(prompt=text,task='knowledge',expected_format='json')
        if len(text.encode())+256>provider.input_token_ceiling:raise ValueError('Predeclared provider byte bound exceeded.')
        checks.append({'characters':len(text),'utf8_bytes':len(text.encode()),'sha256':hashlib.sha256(text.encode()).hexdigest()})
    capture.write_new(folder/'preflight.json',checks)
    plan={**previous,'version':'p1-open-quality-small-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{**previous['source_sha256'],str(Path(__file__).relative_to(ROOT)):cfg.sha(__file__),
              str((source/'p1-journal.jsonl').relative_to(ROOT)):cfg.sha(source/'p1-journal.jsonl')},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in (*names,'preflight.json')},
          'provider':provider.model_dump(mode='json'),'batch_size':BATCH,'output_tokens':OUTPUT,
          'control_batches':1,'P1_batches':15,'maximum_calls':16,
          'request_schema':JudgeRequest.model_json_schema(),
          'quota_at_preparation':base.quota_state(config),
          'revision_scope':'The fifteen-case/2048-token pilot was stopped between calls after repeated truncation. '
            'All its outcomes are preserved, never pooled. New uniform pass over ALL 120 originals, '
            'eight per call, 4096-token ceiling; question/reference/answer and rubric unchanged. '
            'The twelve constructed controls are reused as engineering regression, not fresh independent validation.',
          'quota_policy':'Same shared Free confirmation, 20/day, 100 total and minimum interval. '
            'Stop cleanly at existing quota; continue only unattempted fixed batches after capacity returns. '
            'No same-batch retries, quota reset, paid mode or increased call quotas.',
          'pilot_summary':{'batches_attempted':len(pilot),'truncated':sum(r['execution'].get('reason')=='truncated_response' for r in pilot)},
          'limitations':previous['limitations']+['Small-batch/output-budget revision follows observed pilot truncation.',
            'Control cases are reused engineering regression data; human/external calibration remains absent.',
            'This pass can span UTC days because the unchanged Free call quota is shared.']}
    capture.write_new(folder/'plan.json',plan);return plan


def control_result(folder):
    folder=Path(folder);base.load(folder)
    events=capture.read_lines(folder/'controls-journal.jsonl')
    if old.pending([{'blind_id':'CONTROL-01'}],events):raise ValueError('Control regression incomplete.')
    assessments=next(e['result']['assessments'] for e in events if e['event']=='result')
    result=ref.validation_summary(json.loads((folder/'controls.json').read_text()),assessments)
    return {**result,'reused_controls_not_independent_validation':True}


async def run(folder,phase):
    folder=Path(folder);plan=base.load(folder)
    if phase=='P1' and not control_result(folder)['passed']:raise ValueError('Regression controls failed; no P1.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    provider=JudgeProvider.model_validate(plan['provider'])
    controls=json.loads((folder/'controls.json').read_text());rows=json.loads((folder/'packets.json').read_text())
    chunks=[controls] if phase=='CONTROL' else [rows[i:i+BATCH] for i in range(0,len(rows),BATCH)]
    journal=folder/('controls-journal.jsonl' if phase=='CONTROL' else 'p1-journal.jsonl')
    expected=[{'blind_id':f'{phase}-{i+1:02d}'} for i in range(len(chunks))]
    remaining=old.pending(expected,capture.read_lines(journal));preflight=json.loads((folder/'preflight.json').read_text())
    os.environ[provider.key_env]=base.read_key();active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for identity in remaining:
            if base.quota_state(config)['remaining']<=0:
                print('Existing shared Free quota reached; unattempted batches retained.',flush=True);return
            key=identity['blind_id'];index=int(key.split('-')[-1])-1;chunk=chunks[index];text=batching.present(chunk)
            wanted=preflight[0 if phase=='CONTROL' else index+1]['sha256']
            if hashlib.sha256(text.encode()).hexdigest()!=wanted:raise ValueError('Payload changed.')
            await base.wait_for_slot(config)
            reasons=base.blockers(config,base.CATALOGUE,provider,connection_test=True)
            if reasons:raise ValueError('Readiness failed: '+','.join(reasons))
            request=JudgeRequest(prompt=text,task='knowledge',expected_format='json')
            decision={'id':'small-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
            answer,status=await base.execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
            execution=decision['execution'];unknown=execution.get('outcome_unknown',False)
            capture.append(folder/'provider-replies.jsonl',{'blind_id':key,'received_at':capture.now(),
                'status':status,'execution':execution,'raw':raw,'response':answer})
            result={'status':status,'execution':execution,'raw':raw,'response':answer,'assessments':{},
                    'outcome_unknown':unknown,'integrity_ok':not unknown,'ids':[r['id'] for r in chunk]}
            if status==200:
                try:result['assessments']=records.parse_batch(answer,chunk)
                except ValueError:result['parse_error']='invalid_batch_envelope_or_ids'
            if not result['assessments']:
                result['assessments']={r['id']:records.unrated(None,'batch_provider_or_identity_failure') for r in chunk}
            capture.append(journal,{'event':'result','blind_id':key,'result':result,'finished_at':capture.now()})
            print(key,status,'rated',sum(a['Q_IA'] is not None for a in result['assessments'].values()),flush=True)
            if unknown:raise ValueError('Unknown provider outcome; no replay.')
            active.unlink()
    if phase=='CONTROL':capture.write_new(folder/'controls-result.json',control_result(folder))


def quality_rows(mapping,assessments):
    return [{**identity,'attempted':identity['blind_id'] in assessments,
             'Q_IA':assessments.get(identity['blind_id'],{}).get('Q_IA'),
             'verdict':assessments.get(identity['blind_id'],{}).get('scores'),
             'eligibility_issues':assessments.get(identity['blind_id'],{}).get('eligibility_issues',['not_executed'])}
            for identity in mapping]


def report(folder):
    folder=Path(folder);plan=base.load(folder)
    events=capture.read_lines(folder/'p1-journal.jsonl')
    pending=old.pending([{'blind_id':f'P1-{i+1:02d}'} for i in range(15)],events)
    assessments={}
    for e in events:
        if e['event']=='result':assessments.update(e['result']['assessments'])
    mapping=json.loads((folder/'mapping.json').read_text());rows=quality_rows(mapping,assessments)
    summary={'version':plan['version'],'created_at':capture.now(),'split':'P1','completed':not pending,
      'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'p1-journal.jsonl') if (folder/'p1-journal.jsonl').exists() else None,
      'grading_code_commit':plan['source_commit'],'judge_model':plan['provider']['model'],
      'summary':old.aggregate(rows),'control_summary':control_result(folder),
      'models':{s:{t:old.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t]) for t in old.FAMILIES} for s in ('A','B')},
      'remaining_batches':len(pending),'remaining_rows':sum(not r['attempted'] for r in rows),
      'api_calls_P1':15-len(pending),'control_api_calls':1,'budget_eur':0,'mode':'free_only','call_quotas_changed':False,
      'human_reviews':0,'P2_P3_inference_calls':0,'new_generator_calls':0,'catalogue_activated':False,
      'revision_scope':plan['revision_scope'],'limitations':plan['limitations']}
    return summary,rows,assessments


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','controls','grade','report'))
    p.add_argument('folder',type=Path);a=p.parse_args()
    if a.action=='prepare':print(json.dumps({'planned_calls':prepare(a.folder)['maximum_calls']}))
    elif a.action in ('controls','grade'):asyncio.run(run(a.folder,'CONTROL' if a.action=='controls' else 'P1'))
    else:
        summary,rows,assessments=report(a.folder)
        # A current snapshot can be refreshed after additional UNATTEMPTED batches; journals remain append-only.
        (a.folder/'result.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
        (a.folder/'grades.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
        (a.folder/'assessments.json').write_text(json.dumps(assessments,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(summary['summary'],indent=2))
