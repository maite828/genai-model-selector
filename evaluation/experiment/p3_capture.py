"""Bounded P3 matrix capture under a separately verified fixed decision policy."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from evaluation.experiment import capture,configuration as cfg,p3_release,p3_policy
from evaluation.experiment.phase_capture import ROOT,digest,phase_assignments

FOLDER='data/experiment/post-P1/P3'


def decisions(cases,policy,catalogue):
 # The decision service receives no references or generated answers.
 return [{'case_id':c['id'],'prompt_sha256':hashlib.sha256(c['prompt'].encode()).hexdigest(),
          'decision':p3_policy.select(c['prompt'],c['task'],c['privacy'],policy,catalogue)}
         for c in sorted(cases,key=lambda c:c['id'])]


def run(*,limit=10,root=ROOT,transport=None):
 if type(limit) is not int or not 1<=limit<=10:raise ValueError('Limit must be 1..10.')
 root=Path(root);gate=p3_release.inspect(root=root)
 if not gate['ready']:return {'status':'blocked',**gate,'new_attempts':0,'sealed_content_parsed':False}
 with capture.capture_lock():
  gate=p3_release.inspect(root=root)
  if not gate['ready']:return {'status':'blocked',**gate,'new_attempts':0,'sealed_content_parsed':False}
  policy=json.loads((root/p3_release.RECEIPT).read_text())
  path=root/'data/experiment/current/p3.cases.json'
  if digest(path)!=policy['sealed_file_sha256']['p3.cases.json']:raise ValueError('P3 material differs.')
  data=json.loads(path.read_text())
  if data['split']!='P3' or len(data['cases'])!=75:raise ValueError('P3 population differs.')
  original=cfg.load_protocol(root/'evaluation/experiment/local-protocol.json')
  protocol=deepcopy(original);protocol.update(version='post-P1-capture-v1',allowed_splits=['P3'],parent_P1_protocol_sha256=digest(root/'evaluation/experiment/local-protocol.json'))
  rows=phase_assignments(protocol,data['cases'],'P3')
  selected=decisions(data['cases'],policy,json.loads((root/'config/catalogue.empirical.json').read_text()))
  folder=root/FOLDER;folder.mkdir(parents=True,exist_ok=True)
  if not (folder/'plan.json').exists():
   if (folder/'capture-journal.jsonl').exists():raise ValueError('Attempt exists without plan.')
   capture.write_new(folder/'decisions.json',selected)
   capture.write_new(folder/'plan.json',{'version':'P3-fixed-matrix-plan-v1','phase':'P3','created_at':capture.now(),
    'adjustment_sha256':gate['adjustment_sha256'],'material_sha256':digest(path),'protocol':protocol,
    'decisions_sha256':digest(folder/'decisions.json'),'assignment_ids':[r['assignment_id'] for r in rows],
    'assignment_count':150,'P3_generator_calls_before_decisions':0})
  plan=json.loads((folder/'plan.json').read_text())
  if (plan['version']!='P3-fixed-matrix-plan-v1' or plan['protocol']!=protocol or plan['adjustment_sha256']!=gate['adjustment_sha256']
      or plan['material_sha256']!=digest(path) or plan['assignment_ids']!=[r['assignment_id'] for r in rows]
      or plan['decisions_sha256']!=digest(folder/'decisions.json') or json.loads((folder/'decisions.json').read_text())!=selected):
   raise ValueError('Fixed P3 plan or decisions differ.')
  todo=capture.pending(rows,capture.read_lines(folder/'capture-journal.jsonl'))
  n=capture.run_rows(folder,protocol,todo[:limit],transport=transport) if todo else 0
  remaining=capture.pending(rows,capture.read_lines(folder/'capture-journal.jsonl'))
 return {'status':'captured' if not remaining else 'partial','phase':'P3','new_attempts':n,'remaining':len(remaining),
         'sealed_content_parsed':True,'quality_evaluated':False,'adjustment_sha256':gate['adjustment_sha256']}


def public_status(*,root=ROOT):
 root=Path(root);gate=p3_release.inspect(root=root)
 if not gate['ready']:return {**gate,'planned':150,'attempted':0,'completed':0,'remaining':150}
 folder=root/FOLDER
 if not (folder/'plan.json').exists():return {**gate,'planned':150,'attempted':0,'completed':0,'remaining':150}
 try:
  plan=json.loads((folder/'plan.json').read_text())
  if plan['adjustment_sha256']!=gate['adjustment_sha256'] or plan['decisions_sha256']!=digest(folder/'decisions.json'):raise ValueError('Plan differs.')
  rows=[{'assignment_id':key} for key in plan['assignment_ids']]
  if len(rows)!=150 or len(set(plan['assignment_ids']))!=150:raise ValueError('Unexpected P3 plan.')
  events=capture.read_lines(folder/'capture-journal.jsonl');pending=capture.pending(rows,events)
  results=[e['result'] for e in events if e['event']=='result']
  return {**gate,'planned':150,'attempted':len(results),'completed':sum(r['status']=='completed' for r in results),
          'truncated':sum(r['truncated'] for r in results),'remaining':len(pending),'quality_pending':len(results),
          'quality_scored':0,'new_model_calls':0}
 except (OSError,ValueError,TypeError,KeyError):return {**gate,'ready':False,'blockers':['P3_capture_requires_inspection']}


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['capture','status']);p.add_argument('--limit',type=int,default=10);a=p.parse_args()
 print(json.dumps(run(limit=a.limit) if a.action=='capture' else public_status(),ensure_ascii=False))
