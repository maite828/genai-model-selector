"""Join all fixed P3 assessments without refitting any reference or selection rule."""
import argparse
import hashlib
import json
from pathlib import Path
from catalogue import TASKS
from evaluation.experiment import p3_quality as base,capture,configuration as cfg,grade_open,code_quality,reasoning_quality

VERSION='P3-quality-ledger-v1'
PUBLIC=base.ROOT/'evaluation/evidence/p3-quality.json'


def local_grades(folder):
 folder=Path(folder);base.load(folder)
 packets=json.loads((folder/'local-packets.json').read_text())
 annotations={}
 for n in ('code','reasoning'):
  raw=json.loads((folder/(n+'-annotations.json')).read_text())
  annotations[n]={r['assignment_id']:r for r in raw}
  if len(raw)!=30 or len(annotations[n])!=30:raise ValueError('Duplicate or missing annotations.')
 contracts={r['assignment_id']:r for r in json.loads((folder/'code-contracts.json').read_text())}
 events=capture.read_lines(folder/'code-journal.jsonl');starts=[e['assignment_id'] for e in events if e['event']=='started']
 results=[e for e in events if e['event']=='result'];fixtures={e['assignment_id']:e['result'] for e in results}
 code_ids={r['assignment_id'] for r in packets if r['case']['task']=='code'}
 if len(results)!=30 or len(starts)!=30 or set(starts)!=code_ids or set(fixtures)!=code_ids:raise ValueError('Code checks incomplete or duplicated.')
 if json.loads((folder/'harness-controls.json').read_text())['passed'] is not True:raise ValueError('Harness control failed.')
 for task in ('code','reasoning'):
  expected={p['assignment_id'] for p in packets if p['case']['task']==task}
  if len(annotations[task])!=30 or set(annotations[task])!=expected:raise ValueError('Annotation population differs.')
 if set(contracts)!=code_ids:raise ValueError('Contract population differs.')
 rows=[]
 for p in packets:
  task=p['case']['task'];key=p['assignment_id']
  if hashlib.sha256(p['response'].encode()).hexdigest()!=p['response_sha256']:raise ValueError('Original answer differs.')
  a=annotations[task][key]
  if task=='code' and not fixtures[key]['executed']:
   value={'Q_IA':None,'verdict':None,'eligibility_issues':['isolated_fixture_execution_unavailable'],'fixture_error':fixtures[key].get('error')}
  else:value=code_quality.assess({**p,'fixture_result':fixtures[key]},a,contracts[key]) if task=='code' else reasoning_quality.assess(p,a)
  rows.append({'assignment_id':key,'response_sha256':p['response_sha256'],'generator_slot':p['generator_slot'],
   'task':task,'semantic_group':p['case']['semantic_group'],'attempted':True,
   'assessor':'objective_checks_and_Codex_AI_inspection','human_review':False,**value})
 if len(rows)!=60:raise ValueError('Sixty local grades required.')
 return rows


def report(folder=base.FOLDER):
 folder=Path(folder);plan=base.load(folder);controls=base.gate(folder)
 if not controls['passed']:raise ValueError('Judge controls failed.')
 packets={r['id']:r for r in json.loads((folder/'packets.json').read_text())}
 mapping=json.loads((folder/'mapping.json').read_text())
 entries={r['key']:r['id'] for r in json.loads((folder/'payloads.json').read_text())['P3']}
 events=capture.read_lines(folder/'p3-journal.jsonl')
 if list(folder.glob('active-*.json')) or grade_open.pending([{'blind_id':key} for key in entries],events):raise ValueError('Open assessment incomplete or unresolved.')
 results=[e for e in events if e['event']=='result']
 if len(results)!=90:raise ValueError('Exactly ninety original open attempts required.')
 assessed={}
 for e in results:
  key=entries[e['blind_id']];r=e['result']
  assessed[key]=base.p2_abstention.assess(r['response'],packets[key]) if r['status']==200 and r['integrity_ok'] and not r['outcome_unknown'] else r['assessments'][key]
 rows=local_grades(folder)
 for identity in mapping:
  v=assessed[identity['blind_id']]
  rows.append({**identity,'attempted':True,'Q_IA':v['Q_IA'],'verdict':v['scores'],
   'eligibility_issues':v['eligibility_issues'],'judge_evidence':v,'assessor':'Mistral_v4_with_objective_checks','human_review':False})
 if len(rows)!=150 or len({r['assignment_id'] for r in rows})!=150:raise ValueError('150 distinct P3 originals required.')
 names=['plan.json','packets.json','mapping.json','local-packets.json','control-journal.jsonl','p3-journal.jsonl',
  'provider-replies.jsonl','code-journal.jsonl','harness-controls.json','code-annotations.json','code-contracts.json','reasoning-annotations.json']
 result={'version':VERSION,'created_at':capture.now(),'split':'P3','summary':grade_open.aggregate(rows),
  'models':{s:{t:grade_open.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t]) for t in TASKS} for s in ('A','B')},
  'control_summary':controls,'source_sha256':{str((folder/n).relative_to(base.ROOT)):cfg.sha(folder/n) for n in names},
  'grading_plan_source_sha256':plan['source_sha256'],'capture_journal_sha256':plan['capture_journal_sha256'],
  'adjustment_sha256':plan['adjustment_sha256'],'assessment_pass_complete':True,'quality_complete':all(r['Q_IA'] is not None for r in rows),
  'judge_control_calls':12,'open_judge_calls':90,'generated_code_runs':30,'trusted_harness_runs':2,
  'new_generator_calls':0,'retries':0,'human_reviews':0,'independent_validation':False,
  'P1_profiles_refitted':False,'P2_diagnostic_changed':False,'P3_decisions_changed':False,'P3_op_executed':False,
  'reserved_eur':str(base.reserved_eur(base.ROOT/'data/remote_budget.sqlite')),'actual_invoiced_eur':None,
  'limitations':plan['limitations']+['Local AI inspection is not blind, independent validation or proof of the complete code domain.',
   'All five families are retained in the assessment; disabled families are still abstentions for all three selection strategies.',
   'Code fixtures retain their original denominator. A technical inability to run a function is left unscored rather than asserted to be observed wrong output.',
   'Any unknown score stays null with its reason; no answer or judge response is selectively repeated.',
   'This ledger does not by itself establish cost saving, non-inferiority or privacy validation.']}
 return result,rows


def export(folder=base.FOLDER):
 folder=Path(folder);result,rows=report(folder)
 capture.write_new(folder/'grades.json',rows);result['grades_sha256']=cfg.sha(folder/'grades.json')
 capture.write_new(folder/'result.json',result);capture.write_new(PUBLIC,result)
 return result


def public_status(*,root=base.ROOT):
 root=Path(root);path=root/'evaluation/evidence/p3-quality.json'
 if not path.exists():return None
 try:
  r=json.loads(path.read_text());folder=root/'data/experiment/post-P1/P3-quality'
  if r['version']!=VERSION or json.loads((folder/'result.json').read_text())!=r:raise ValueError('Quality receipt differs.')
  for n,h in {**r['source_sha256'],**r['grading_plan_source_sha256']}.items():
   p=(root/n).resolve()
   if not p.is_relative_to(root.resolve()) or cfg.sha(p)!=h:raise ValueError('Quality source differs.')
  if cfg.sha(folder/'grades.json')!=r['grades_sha256']:raise ValueError('Grades differ.')
  if r['summary']['planned']!=150:raise ValueError('Population differs.')
  return {'rated':r['summary']['rated'],'unrated':r['summary']['unrated'],'assessment_pass_complete':True,'human_reviews':0}
 except (OSError,ValueError,TypeError,KeyError):return None


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['local','report','export']);a=p.parse_args()
 r=local_grades(base.FOLDER) if a.action=='local' else export() if a.action=='export' else report()[0]
 print(json.dumps(r if a.action=='local' else {k:r[k] for k in ('summary','models','control_summary')},ensure_ascii=False))
