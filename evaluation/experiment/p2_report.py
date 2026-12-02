"""Audit the frozen P2 journal without grading, repairing or replaying responses."""
import argparse
from collections import Counter
import json
from pathlib import Path

from catalogue import TASKS
from evaluation.experiment import capture
from evaluation.experiment.phase_capture import ROOT, digest, inspect_freeze, phase_assignments


def summarize(cases,events,protocol):
 rows=phase_assignments(protocol,cases,'P2')
 pending=capture.pending(rows,events)
 expected={r['assignment_id']:r for r in rows}
 cases_by_id={c['id']:c for c in cases}
 results=[e for e in events if e['event']=='result']
 cells={slot:{task:Counter() for task in TASKS} for slot in ('A','B')}
 for event in results:
  row=expected[event['assignment_id']];result=event['result']
  if event['case_id']!=row['case_id'] or event['generator_slot']!=row['generator_slot'] or result['verified_digest']!=row['expected_model_digest']:
   raise ValueError('Assignment or model provenance changed.')
  if not isinstance(result.get('wall_seconds'),(int,float)) or not 0<result['wall_seconds']<float('inf'):
   raise ValueError('Invalid observed duration.')
  cell=cells[row['generator_slot']][cases_by_id[row['case_id']]['task']]
  cell.update(attempted=1,completed=int(result['status']=='completed'),truncated=int(result.get('truncated') is True),
              evaluable_text=int(isinstance(result.get('response'),str) and bool(result['response'].strip())),
              format_valid=int(result.get('format_valid') is True),quality_scored=int(result.get('Q_IA') is not None))
  if any(result.get(key) is not None for key in ('energy_joules','emissions_gco2e','complete_cost_eur','Q_IA')):
   raise ValueError('The technical capture audit cannot assert measured energy/cost or quality scores.')
 return {'planned':50,'attempted':len(results),'remaining':len(pending),
    'completed':sum(e['result']['status']=='completed' for e in results),
    'truncated':sum(e['result'].get('truncated') is True for e in results),
    'format_valid':sum(e['result'].get('format_valid') is True for e in results),
    'quality_scored':0,'quality_pending':len(results),
    'by_model_family':{s:{t:dict(v) for t,v in ts.items()} for s,ts in cells.items()}}


def report(*,root=ROOT):
 root=Path(root);gate=inspect_freeze(root=root)
 if not gate['ready'] or gate['allowed_phases']!=['P2']:raise ValueError('Verified P2-only freeze required.')
 folder=root/'data/experiment/post-P1/P2';plan=json.loads((folder/'plan.json').read_text())
 path=root/'data/experiment/current/p2.cases.json'
 if plan['freeze_sha256']!=gate['freeze_sha256'] or plan['material_sha256']!=digest(path):raise ValueError('P2 plan or material differs.')
 result=summarize(json.loads(path.read_text())['cases'],capture.read_lines(folder/'capture-journal.jsonl'),plan['protocol'])
 result.update(version='P2-technical-capture-v1',created_at=capture.now(),freeze_sha256=gate['freeze_sha256'],
    journal_sha256=digest(folder/'capture-journal.jsonl'),plan_sha256=digest(folder/'plan.json'),
    material_sha256=digest(path),new_model_calls=0,P3_released=False,human_reviews=0,
    measured_AC_energy=False,quality_evaluated=False,
    limitations=['Completion and format do not establish answer correctness.',
      'P2 quality grading, family diagnostic and frozen normalization remain pending.',
      'Failures and truncations are retained; no selective replacement.',
      'Cost is scenario-estimated; no measured AC consumption or comparable emissions.'])
 return result


def public_status(*,root=ROOT):
 """Expose only verified capture counts, without cases, text or new inferences."""
 root=Path(root);path=root/'evaluation/evidence/p2-capture.json'
 if not path.exists():return None
 try:
  value=json.loads(path.read_text())
  if value['version']!='P2-technical-capture-v1' or value['planned']!=50:raise ValueError('Unknown summary.')
  for field,name in [('journal_sha256','data/experiment/post-P1/P2/capture-journal.jsonl'),
                     ('plan_sha256','data/experiment/post-P1/P2/plan.json'),('freeze_sha256','data/experiment/final-freeze.json')]:
   if value[field]!=digest(root/name):raise ValueError('Summary source differs.')
  keys=('planned','attempted','completed','truncated','quality_scored','quality_pending')
  if any(type(value[k]) is not int or not 0<=value[k]<=50 for k in keys):raise ValueError('Invalid counts.')
  return {**{k:value[k] for k in keys},'P3_released':False}
 except (OSError,ValueError,KeyError,TypeError):return None


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--export',action='store_true');a=p.parse_args()
 r=report()
 if a.export:
  capture.write_new(ROOT/'evaluation/evidence/p2-capture.json',r)
 print(json.dumps({k:v for k,v in r.items() if k!='by_model_family'},ensure_ascii=False))
