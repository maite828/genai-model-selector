"""Normalize an abstention's unscored shape and derive evidence from explicit states.

Reanalysis of the existing control response is disclosed. No model rating, original
answer or rubric weight is changed. Non-usable references have NO numeric scores.
"""
import argparse
import asyncio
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
from evaluation.experiment import anchored_judge as anchors, reference_judge as ref, factual_judge as facts, groq_judge as base, grade_open as old, grade_open_v2 as local, capture,configuration as cfg


class Rating(anchors.Rating):
    anchors:list[Literal['correcto','ausente','incorrecto']]=Field(max_length=3)
    checks:list[Literal['cumple','incumple']]=Field(max_length=2)


class Envelope(anchors.Envelope):
    rows:list[Rating]=Field(min_length=1,max_length=anchors.BATCH)


def parse_batch(text,rows):
    ratings=Envelope.model_validate(facts.object_json(text)).rows
    ids=[v.id for v in ratings]
    if len(ids)!=len(set(ids)) or set(ids)!={r['id'] for r in rows}:raise ValueError('Normalized judge IDs changed.')
    byid={r['id']:r for r in rows};result={}
    for v in ratings:
        row=byid[v.id];points=row['packet']['reference']['expected_points']
        if v.r!='ok':
            result[v.id]={'verdict':{'uncertain':True,'critical_error':None,'reference_state':v.r,
                'reference_reason':v.why.get('ref') or 'Referencia clasificada '+v.r},
                'source_verdict':v.model_dump(),'scores':None,'Q_IA':None,
                'eligibility_issues':['reference_unusable'],'objective_format_overrides':[],
                'derived_evidence':{'reference_state':v.r,'reference_points':points}}
            continue
        if len(v.anchors)!=3 or len(v.checks)!=2:
            raise ValueError('A usable reference still requires three anchors and two checks.')
        why=dict(v.why);derived={}
        reduced=[f'{i+1}:{state}: {points[i]}' for i,state in enumerate(v.anchors) if state!='correcto']
        if reduced and not why.get('cov'):
            why['cov']='; '.join(reduced)[:120];derived['cov']=reduced
        failed=[str(i+1)+': '+row['packet']['reference']['format_checks'][i]
                for i,state in enumerate(v.checks) if state=='incumple']
        if failed and not why.get('i'):
            why['i']='Incumple '+('; '.join(failed))[:105];derived['i']=failed
        # Reference aliases in raw errors remain intact; their actual cited points
        # are attached, not silently substituted or treated as independently proven.
        if v.errors:derived['error_reference_points']=points
        normalized={'id':v.id,'r':v.r,'errors':[e.model_dump() for e in v.errors],
                    'anchors':v.anchors,'checks':v.checks,'cl':v.cl,'why':why}
        out=anchors.parse_batch(json.dumps({'rows':[normalized]},ensure_ascii=False),[row])[v.id]
        out['source_verdict']=v.model_dump();out['derived_evidence']=derived;result[v.id]=out
    return result


def prepare(folder):
    source=ROOT/'data/experiment/p1_anchored_judging';previous=base.load(source)
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    if base.quota_state(config)['remaining']<8:raise ValueError('Insufficient unchanged Free slots.')
    events=capture.read_lines(source/'controls-journal.jsonl')
    if old.pending([{'blind_id':'CONTROL-01'}],events):raise ValueError('Original model control is incomplete.')
    result=next(e['result'] for e in events if e['event']=='result')
    if result['status']!=200:raise ValueError('Cannot normalize a provider failure or truncated reply.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    for name in ('packets.json','mapping.json','controls.json'):capture.write_new(folder/name,json.loads((source/name).read_text()))
    capture.write_new(folder/'control-reanalysis-input.json',{'raw_reply':result['response'],
        'source_journal_sha256':cfg.sha(source/'controls-journal.jsonl')})
    plan={**previous,'version':'groq-anchored-normalized-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{**previous['source_sha256'],str(Path(__file__).relative_to(ROOT)):cfg.sha(__file__),
              str((source/'controls-journal.jsonl').relative_to(ROOT)):cfg.sha(source/'controls-journal.jsonl')},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in ('packets.json','mapping.json','controls.json','control-reanalysis-input.json')},
          'control_batches':0,'prior_control_batches':1,'P1_batches':8,'maximum_calls':8,
          'quota_at_preparation':base.quota_state(config),
          'revision_scope':'Parser correction AFTER observing the control shape: an unusable reference may have '
            'no anchors/checks and receives null scores. Reduced coverage/instruction evidence can be derived '
            'from explicit states and the exact published anchor/check. Raw model categories and replies are unchanged. '
            'The SAME twelve-case raw control response is reanalysed, not a fresh independent model validation.',
          'limitations':previous['limitations']+['Parser correction and deterministic evidence derivation were added '
            'after observing control output; replay is a software regression check, not a fresh independent calibration.']}
    capture.write_new(folder/'plan.json',plan)
    return plan


def validate(folder):
    folder=Path(folder);base.load(folder)
    controls=json.loads((folder/'controls.json').read_text())
    text=json.loads((folder/'control-reanalysis-input.json').read_text())['raw_reply']
    assessments=parse_batch(text,controls)
    result=ref.validation_summary(controls,assessments)
    return {**result,'reanalysis_not_new_model_calls':True,'raw_categories_changed':False}


async def run(folder):
    folder=Path(folder);plan=base.load(folder)
    if not validate(folder)['passed']:raise ValueError('Normalized control gate failed; no P1.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    provider=base.Provider.model_validate(plan['provider'])
    rows=json.loads((folder/'packets.json').read_text());journal=folder/'p1-journal.jsonl'
    if capture.read_lines(journal):raise ValueError('Phase already started; no automatic replay.')
    os.environ[provider.key_env]=base.read_key();active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for index,start in enumerate(range(0,len(rows),anchors.BATCH)):
            chunk=rows[start:start+anchors.BATCH];await base.wait_for_slot(config)
            reasons=base.blockers(config,base.CATALOGUE,provider,connection_test=True)
            if reasons:raise ValueError('Readiness failed: '+','.join(reasons))
            request=base.RouteRequest(prompt=anchors.INSTRUCTIONS+'\n'+json.dumps({'cases':[{'id':r['id'],**r['packet']} for r in chunk]},ensure_ascii=False),
                task='knowledge',privacy='public',allow_remote=True,max_cost=0,output_tokens=base.OUTPUT,expected_format='json')
            key=f'P1-{index+1:02d}';decision={'id':'normalized-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
            text,status=await base.execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
            execution=decision['execution'];unknown=execution.get('outcome_unknown',False)
            result={'status':status,'execution':execution,'raw':raw,'response':text,'assessments':{},
                    'outcome_unknown':unknown,'integrity_ok':not unknown,'ids':[r['id'] for r in chunk]}
            if status==200:
                try:result['assessments']=parse_batch(text,chunk)
                except ValueError:result['parse_error']='invalid_normalized_schema_or_ids'
            capture.append(journal,{'event':'result','blind_id':key,'result':result,'finished_at':capture.now()})
            print(key,status,'parsed',len(result['assessments']),flush=True)
            if unknown:raise ValueError('Unknown provider outcome; no replay.')
            active.unlink()
            if status!=200 or not result['assessments']:raise ValueError('Batch failed; stopped without replay.')


def report(folder):
    folder=Path(folder);plan=base.load(folder)
    if not validate(folder)['passed']:raise ValueError('Normalized control gate failed.')
    events=capture.read_lines(folder/'p1-journal.jsonl')
    if old.pending([{'blind_id':f'P1-{i+1:02d}'} for i in range(8)],events):raise ValueError('P1 incomplete.')
    assessments={}
    for e in events:
        if e['event']=='result':assessments.update(e['result']['assessments'])
    rows=[]
    for identity in json.loads((folder/'mapping.json').read_text()):
        a=assessments[identity['blind_id']]
        rows.append({**identity,'attempted':True,'Q_IA':a['Q_IA'],'verdict':a['scores'],
                     'judge_verdict':a['verdict'],'source_verdict':a['source_verdict'],
                     'eligibility_issues':a['eligibility_issues'],'objective_format_overrides':a['objective_format_overrides'],
                     'derived_evidence':a.get('derived_evidence',{})})
    summary={'version':plan['version'],'created_at':capture.now(),'split':'P1',
      'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'p1-journal.jsonl'),
      'control_raw_source_sha256':json.loads((folder/'control-reanalysis-input.json').read_text())['source_journal_sha256'],
      'grading_code_commit':plan['source_commit'],'judge_model':plan['provider']['model'],
      'summary':old.aggregate(rows),'control_summary':validate(folder),
      'models':{s:{t:old.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t]) for t in old.FAMILIES} for s in ('A','B')},
      'api_calls':8,'prior_remote_control_api_calls':5,'budget_eur':0,'mode':'free_only','call_quotas_changed':False,'human_reviews':0,
      'P2_P3_inference_calls':0,'new_generator_calls':0,'catalogue_activated':False,
      'revision_scope':plan['revision_scope'],'limitations':plan['limitations']}
    return summary,rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','validate','grade','report'))
    p.add_argument('folder',type=Path);a=p.parse_args()
    if a.action=='prepare':print(json.dumps({'maximum_calls':prepare(a.folder)['maximum_calls']}))
    elif a.action=='validate':
        result=validate(a.folder);capture.write_new(a.folder/'controls-result.json',result);print(json.dumps(result,indent=2))
    elif a.action=='grade':asyncio.run(run(a.folder))
    else:
        summary,rows=report(a.folder);capture.write_new(a.folder/'result.json',summary);capture.write_new(a.folder/'grades.json',rows)
        candidate=old.candidate(summary);candidate['version']='p1-open-candidate-normalized-v1'
        capture.write_new(a.folder/'catalogue.candidate.json',candidate);print(json.dumps(summary['summary'],indent=2))
