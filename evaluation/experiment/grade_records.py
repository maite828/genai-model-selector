"""Grade explicit states with full quoted evidence and per-record failure isolation.

Preserves the complete first batch and resumes ONLY unattempted planned batches.
Provider replies/categories and numerical rubric are unchanged; parser corrections
after inspecting output are declared in the amendment. No replay or new generator calls.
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
from pydantic import BaseModel,ConfigDict,Field,StrictBool,StrictInt
from evaluation.experiment import grade_batches as batching, anchored_judge as anchors, reference_judge as ref, groq_judge as base, grade_open as old, grade_open_v2 as local,capture,configuration as cfg
from evaluation.experiment.rubric import object_json


class Error(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    severity:Literal['central','relevant','minor']
    quote:str=Field(min_length=1,max_length=8192)
    reference:str=Field(min_length=1,max_length=8192)
    critical:StrictBool


class Rating(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    id:str=Field(min_length=1,max_length=32)
    r:Literal['ok','conflict','missing']
    errors:list[Error]=Field(max_length=2)
    anchors:list[Literal['correcto','ausente','incorrecto']]=Field(max_length=3)
    checks:list[Literal['cumple','incumple']]=Field(max_length=2)
    cl:StrictInt=Field(ge=0,le=3)
    why:dict[Literal['cov','i','cl','ref'],str]


def unrated(raw,reason):
    return {'verdict':None,'source_verdict':raw,'scores':None,'Q_IA':None,
            'eligibility_issues':[reason],'objective_format_overrides':[],'derived_evidence':{}}


def parse_batch(text,rows):
    data=object_json(text)
    if not isinstance(data,dict) or set(data)!={'rows'} or not isinstance(data['rows'],list):
        raise ValueError('Invalid batch envelope.')
    raw_rows=data['rows']
    if any(not isinstance(r,dict) or not isinstance(r.get('id'),str) for r in raw_rows):
        raise ValueError('Invalid batch identity.')
    ids=[r['id'] for r in raw_rows]
    if len(ids)!=len(set(ids)) or set(ids)!={r['id'] for r in rows}:raise ValueError('Missing, duplicate or unexpected batch ID.')
    byid={r['id']:r for r in rows};result={}
    for raw in raw_rows:
        key=raw['id'];row=byid[key];packet=row['packet'];points=packet['reference']['expected_points']
        try:v=Rating.model_validate(raw)
        except ValueError:
            result[key]=unrated(raw,'invalid_record_schema');continue
        if not isinstance(points,list) or len(points)!=3:
            a=unrated(raw,'reference_missing_or_malformed')
            a['verdict']={'uncertain':True,'critical_error':None,'reference_state':'missing',
                          'reference_reason':'No hay tres anclajes de referencia utilizables',
                          'reference_state_source':'deterministic_material_validation'}
            result[key]=a;continue
        if v.r!='ok':
            a=unrated(raw,'reference_unusable')
            a['verdict']={'uncertain':True,'critical_error':None,'reference_state':v.r,
                          'reference_reason':v.why.get('ref') or 'Referencia clasificada '+v.r}
            a['derived_evidence']={'reference_state':v.r,'reference_points':points};result[key]=a;continue
        if len(v.anchors)!=3 or len(v.checks)!=2:
            result[key]=unrated(raw,'usable_reference_requires_three_anchors_and_two_checks');continue
        flags=[s=='cumple' for s in v.checks];overrides=[]
        for index,value in packet['preprocessing']['known_format_checks'].items():
            i=int(index)
            if flags[i]!=value:overrides.append(i)
            flags[i]=value
        issues=[]
        for e in v.errors:
            if e.quote not in packet['response']:issues.append('error_quote_not_in_response')
            if not e.quote.strip():issues.append('empty_error_quote')
        if 'incorrecto' in v.anchors and not v.errors:issues.append('incorrect_anchor_without_factual_evidence')
        if v.cl<3 and len(v.why.get('cl','').strip())<3:issues.append('missing_clarity_evidence')
        c=min([{'central':0,'relevant':1,'minor':2}[e.severity] for e in v.errors],default=3)
        cov=packet['preprocessing'].get('json_structure',{}).get('coverage_level',v.anchors.count('correcto'))
        scores={'c':c,'cov':cov,'i':local.instruction_level(flags),'cl':v.cl,
                'critical_error':any(e.critical or e.severity=='central' for e in v.errors)}
        evidence={'anchors':[{'index':i,'state':s,'reference':points[i]} for i,s in enumerate(v.anchors)],
                  'checks':[{'index':i,'passed':val,'requirement':packet['reference']['format_checks'][i]} for i,val in enumerate(flags)],
                  'errors':[e.model_dump() for e in v.errors],'reference_points':points,
                  'clarity':v.why.get('cl') or ('Clara según el juez' if v.cl==3 else None)}
        result[key]={'verdict':{**v.model_dump(),'uncertain':False,'reference_state':v.r,
                               'critical_error':scores['critical_error']},'source_verdict':raw,
                     'scores':scores,'Q_IA':old.q_value(scores) if not issues else None,
                     'eligibility_issues':issues,'objective_format_overrides':overrides,'derived_evidence':evidence}
    return result


def validate(folder):
    folder=Path(folder);base.load(folder);controls=json.loads((folder/'controls.json').read_text())
    text=json.loads((folder/'control-reanalysis-input.json').read_text())['raw_reply']
    return {**ref.validation_summary(controls,parse_batch(text,controls)),
            'reanalysis_not_new_model_calls':True,'raw_categories_changed':False}


def prepare(folder):
    source=ROOT/'data/experiment/p1_quality_final';previous=base.load(source)
    rows=json.loads((source/'packets.json').read_text());expected=[{'blind_id':f'P1-{i+1:02d}'} for i in range(8)]
    events=capture.read_lines(source/'p1-journal.jsonl');remaining=old.pending(expected,events)
    if len(remaining)!=7:raise ValueError('Expected exactly one complete original batch and seven unattempted batches.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    if base.quota_state(config)['remaining']<len(remaining):raise ValueError('Insufficient unchanged Free slots.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    names=('packets.json','mapping.json','controls.json','control-reanalysis-input.json','batch-preflight.json')
    for name in names:capture.write_new(folder/name,json.loads((source/name).read_text()))
    # Preserve every original event; the untouched source JSONL is also bound by hash.
    capture.write_new(folder/'inherited-journal.json',events)
    plan={**previous,'version':'p1-open-quality-records-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{**previous['source_sha256'],str(Path(__file__).relative_to(ROOT)):cfg.sha(__file__),
              str((source/'p1-journal.jsonl').relative_to(ROOT)):cfg.sha(source/'p1-journal.jsonl')},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in (*names,'inherited-journal.json')},
          'inherited_api_batches':1,'remaining_api_batches':7,'maximum_additional_calls':7,
          'quota_at_preparation':base.quota_state(config),
          'parser_amendment':'After the first complete fifteen-case reply, the 120-character quote bound rejected '
            'the whole batch. Full evidence up to the reply-size bound is now retained and checked literally. '
            'Invalid individual records become unknown without discarding other IDs. Same rule for all 120 rows. '
            'Raw model values, answers, rubric, payloads and order unchanged. First batch reanalysed, never resent.',
          'failure_policy':'Known complete provider/format failures retain missing scores and the next planned batch '
            'may proceed without replay. Unknown outcomes stop for recovery. No extra attempts or quota increases.',
          'limitations':previous['limitations']+['Quoted-evidence length and record isolation were corrected after '
            'observing the first fifteen P1 judge outputs. Raw categories and grades were not changed.']}
    capture.write_new(folder/'plan.json',plan)
    if not validate(folder)['passed']:raise ValueError('Control replay failed after parser amendment.')
    for e in events:
        if e['event']=='result':
            r=dict(e['result']);index=int(e['blind_id'].split('-')[-1])-1
            r['assessments']=parse_batch(r['response'],rows[index*15:(index+1)*15])
            r['analysis_amendment']='full-evidence/per-record parser; source reply unchanged'
            e={**e,'result':r}
        capture.append(folder/'p1-journal.jsonl',e)
    capture.write_new(folder/'controls-result.json',validate(folder));return plan


async def run(folder):
    folder=Path(folder);plan=base.load(folder)
    if not validate(folder)['passed']:raise ValueError('Control gate failed; no P1.')
    config=base.load_external(ROOT/'data/groq.external.json');base.require_free(config)
    provider=base.Provider.model_validate(plan['provider'])
    rows=json.loads((folder/'packets.json').read_text());preflight=json.loads((folder/'batch-preflight.json').read_text())
    journal=folder/'p1-journal.jsonl';expected=[{'blind_id':f'P1-{i+1:02d}'} for i in range(8)]
    remaining=old.pending(expected,capture.read_lines(journal))
    os.environ[provider.key_env]=base.read_key();active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for identity in remaining:
            key=identity['blind_id'];index=int(key.split('-')[-1])-1;chunk=rows[index*15:(index+1)*15];text=batching.present(chunk)
            if hashlib.sha256(text.encode()).hexdigest()!=preflight[index]['payload_sha256']:raise ValueError('Payload changed.')
            await base.wait_for_slot(config)
            reasons=base.blockers(config,base.CATALOGUE,provider,connection_test=True)
            if reasons:raise ValueError('Readiness failed: '+','.join(reasons))
            request=batching.BatchRequest(prompt=text,task='knowledge',output_tokens=base.OUTPUT,expected_format='json')
            decision={'id':'records-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
            text,status=await base.execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
            execution=decision['execution'];unknown=execution.get('outcome_unknown',False)
            result={'status':status,'execution':execution,'raw':raw,'response':text,'assessments':{},
                    'outcome_unknown':unknown,'integrity_ok':not unknown,'ids':[r['id'] for r in chunk]}
            if status==200:
                try:result['assessments']=parse_batch(text,chunk)
                except ValueError:result['parse_error']='invalid_batch_envelope_or_ids'
            if not result['assessments']:
                result['assessments']={r['id']:unrated(None,'batch_provider_or_identity_failure') for r in chunk}
            capture.append(journal,{'event':'result','blind_id':key,'result':result,'finished_at':capture.now()})
            print(key,status,'rated',sum(a['Q_IA'] is not None for a in result['assessments'].values()),flush=True)
            if unknown:raise ValueError('Unknown provider outcome; no replay.')
            active.unlink()


def report(folder):
    folder=Path(folder);plan=base.load(folder)
    if not validate(folder)['passed']:raise ValueError('Control gate failed.')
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
                     'derived_evidence':a['derived_evidence']})
    summary={'version':plan['version'],'created_at':capture.now(),'split':'P1',
      'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'p1-journal.jsonl'),
      'grading_code_commit':plan['source_commit'],'judge_model':plan['provider']['model'],
      'summary':old.aggregate(rows),'control_summary':validate(folder),
      'models':{s:{t:old.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t]) for t in old.FAMILIES} for s in ('A','B')},
      'api_calls':8,'prior_remote_control_api_calls':5,'budget_eur':0,'mode':'free_only','call_quotas_changed':False,'human_reviews':0,
      'P2_P3_inference_calls':0,'new_generator_calls':0,'catalogue_activated':False,
      'parser_amendment':plan['parser_amendment'],'limitations':plan['limitations']}
    return summary,rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','grade','report'))
    p.add_argument('folder',type=Path);a=p.parse_args()
    if a.action=='prepare':print(json.dumps({'remaining_calls':prepare(a.folder)['remaining_api_batches']}))
    elif a.action=='grade':asyncio.run(run(a.folder))
    else:
        summary,rows=report(a.folder);capture.write_new(a.folder/'result.json',summary);capture.write_new(a.folder/'grades.json',rows)
        candidate=old.candidate(summary);candidate['version']='p1-open-candidate-records-v1'
        capture.write_new(a.folder/'catalogue.candidate.json',candidate);print(json.dumps(summary['summary'],indent=2))
