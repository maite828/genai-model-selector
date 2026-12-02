"""Gated P2/P3 local capture. Check prerequisites before parsing sealed cases.

The original P1 protocol remains untouched. Post-P1 plans explicitly inherit its
model identities and generation settings, use their own split and durable journal,
and never replay started assignments. No quality, energy or cost is manufactured.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from catalogue import load_catalogue
from evaluation.experiment import capture,configuration as cfg

FREEZE=ROOT/'data/experiment/final-freeze.json'
SNAPSHOT=ROOT/'data/experiment/current'
PHASES=ROOT/'data/experiment/post-P1'
CATALOGUE=ROOT/'config/catalogue.empirical.json'
SOURCES=('router.py','catalogue.py','privacy.py','agent.py','agent_workflow.py','execution.py',
         'evaluation/experiment/phase_capture.py','evaluation/experiment/capture.py',
         'evaluation/experiment/configuration.py','evaluation/experiment/local-protocol.json')
SOURCES_V2=SOURCES+('evaluation/experiment/post_p1_freeze.py','evaluation/experiment/p2-protocol.json',
        'operational_catalogue.py','resources.py','verification.py','evaluation/experiment/RUBRIC.md',
        'config/catalogue.empirical.json','evaluation/evidence/catalogue-activation.json')


def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()


def inspect_freeze(*,root=ROOT):
 root=Path(root);path=root/'data/experiment/final-freeze.json'
 if not path.is_file():return {'ready':False,'blockers':['final_protocol_freeze_pending']}
 try:
  freeze=json.loads(path.read_text());expected={'version','source_commit','source_sha256','partition_commitment_sha256',
        'catalogue_sha256','quality_receipt_sha256','cost_receipt_sha256'}
  v2=freeze.get('version')=='post-P1-P2-freeze-v2'
  if v2:expected|={'protocol_sha256','allowed_phases'}
  if set(freeze)!=expected or freeze['version'] not in ('post-P1-freeze-v1','post-P1-P2-freeze-v2'):raise ValueError('freeze_schema')
  if set(freeze['source_sha256'])!=set(SOURCES_V2 if v2 else SOURCES):raise ValueError('freeze_source_scope')
  for name,h in freeze['source_sha256'].items():
   if digest(root/name)!=h:raise ValueError('freeze_source_changed')
  commit=freeze['source_commit']
  if not isinstance(commit,str) or len(commit)!=40 or any(c not in '0123456789abcdef' for c in commit):raise ValueError('freeze_commit')
  subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=root,check=True,capture_output=True)
  for name,h in freeze['source_sha256'].items():
   committed=subprocess.check_output(['git','show',commit+':'+name],cwd=root,stderr=subprocess.DEVNULL)
   if hashlib.sha256(committed).hexdigest()!=h:raise ValueError('freeze_not_committed')
  commitment=root/'evaluation/evidence/partitions-commitment.json'
  if digest(commitment)!=freeze['partition_commitment_sha256']:raise ValueError('freeze_partitions_changed')
  cat=load_catalogue(root/'config/catalogue.empirical.json')
  if cat.mode!='empirical' or cat.digest!=freeze['catalogue_sha256']:raise ValueError('empirical_catalogue_missing')
  qpath=root/'data/experiment/accepted-quality.json'
  cpath=root/('data/experiment/accepted-cost-estimated.json' if v2 else 'data/experiment/accepted-cost.json')
  if digest(qpath)!=freeze['quality_receipt_sha256'] or digest(cpath)!=freeze['cost_receipt_sha256']:raise ValueError('receipt_changed')
  q=json.loads(qpath.read_text());cost=json.loads(cpath.read_text())
  if q.get('controls_passed') is not True or q.get('all_five_families_complete') is not True:raise ValueError('quality_profile_incomplete')
  if v2:
   from evaluation.experiment.post_p1_freeze import verify_estimated_cost,validate_protocol
   verify_estimated_cost(cost,cat,root=root)
   protocol=root/'evaluation/experiment/p2-protocol.json'
   if digest(protocol)!=freeze['protocol_sha256'] or freeze['allowed_phases']!=['P2']:raise ValueError('phase_scope_changed')
   validate_protocol(json.loads(protocol.read_text()))
  elif cost.get('complete_cost_profiles_accepted') is not True or cost.get('catalogue_sha256')!=cat.digest:raise ValueError('complete_cost_evidence_missing')
  return {'ready':True,'blockers':[],'freeze_sha256':digest(path),'catalogue_sha256':cat.digest,
          'allowed_phases':freeze['allowed_phases'] if v2 else ['P2','P3']}
 except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError):
  return {'ready':False,'blockers':['final_freeze_or_evidence_invalid']}


def run_phase(phase,*,limit=10,root=ROOT,transport=None):
 if phase not in ('P2','P3') or type(limit) is not int or not 1<=limit<=10:raise ValueError('Invalid bounded phase')
 root=Path(root);gate=inspect_freeze(root=root)
 if not gate['ready']:return {'status':'blocked',**gate,'new_attempts':0,'sealed_content_parsed':False}
 if phase not in gate.get('allowed_phases',['P2','P3']):
  return {'status':'blocked','blockers':['P3_release_requires_separate_verified_adjustment'],'new_attempts':0,'sealed_content_parsed':False}
 snapshot=root/'data/experiment/current';phase_root=root/'data/experiment/post-P1'
 # P3 cannot be released before all P2 captures and a frozen adjustment receipt.
 if phase=='P3':
  p2=phase_root/'P2';journal=capture.read_lines(p2/'capture-journal.jsonl')
  results=[e for e in journal if e['event']=='result']
  receipt=phase_root/'P2-adjustment.json'
  if len(results)!=50 or any(e['result']['outcome_unknown'] for e in results) or not receipt.is_file():
   return {'status':'blocked','blockers':['P2_capture_and_frozen_adjustment_required'],'new_attempts':0,'sealed_content_parsed':False}
  adjustment=json.loads(receipt.read_text())
  if adjustment.get('P2_journal_sha256')!=digest(p2/'capture-journal.jsonl') or adjustment.get('freeze_sha256')!=gate['freeze_sha256']:
   raise ValueError('P2 adjustment changed')
 commitment=json.loads((root/'evaluation/evidence/partitions-commitment.json').read_text())
 local=json.loads((snapshot/'commitment.json').read_text())
 if commitment['file_sha256']!=local['file_sha256']:raise ValueError('Material commitment changed')
 for name,h in local['file_sha256'].items():
  if Path(name).name!=name or digest(snapshot/name)!=h:raise ValueError('Sealed material changed')
 # Only now release the authorized phase to the capture service, never to the agent.
 data=json.loads((snapshot/(phase.lower()+'.cases.json')).read_text())
 expected=25 if phase=='P2' else 75
 if data['split']!=phase or len(data['cases'])!=expected:raise ValueError('Unexpected phase size')
 original=cfg.load_protocol(root/'evaluation/experiment/local-protocol.json')
 protocol=deepcopy(original);protocol.update(version='post-P1-capture-v1',allowed_splits=[phase],parent_P1_protocol_sha256=digest(root/'evaluation/experiment/local-protocol.json'))
 rows=phase_assignments(protocol,data['cases'],phase);folder=phase_root/phase
 with capture.capture_lock():
  folder.mkdir(parents=True,exist_ok=True)
  plan_path=folder/'plan.json'
  if not plan_path.exists():
   capture.write_new(plan_path,{'version':'post-P1-phase-plan-v1','phase':phase,'freeze_sha256':gate['freeze_sha256'],
        'material_sha256':digest(snapshot/(phase.lower()+'.cases.json')),'protocol':protocol,'assignment_count':len(rows)})
  plan=json.loads(plan_path.read_text())
  if plan['freeze_sha256']!=gate['freeze_sha256'] or plan['protocol']!=protocol or plan['material_sha256']!=digest(snapshot/(phase.lower()+'.cases.json')):
   raise ValueError('Frozen phase plan changed')
  todo=capture.pending(rows,capture.read_lines(folder/'capture-journal.jsonl'))
  n=capture.run_rows(folder,protocol,todo[:limit],transport=transport) if todo else 0
  remaining=capture.pending(rows,capture.read_lines(folder/'capture-journal.jsonl'))
 return {'status':'captured' if not remaining else 'partial','phase':phase,'new_attempts':n,'remaining':len(remaining),
         'sealed_content_parsed':True,'quality_evaluated':False,'freeze_sha256':gate['freeze_sha256']}


def phase_assignments(protocol,cases,phase):
 """Use the P1 payload policy without weakening its P1-only material guard."""
 from collections import Counter
 from catalogue import TASKS
 expected=25 if phase=='P2' else 75 if phase=='P3' else 0
 if not expected or len(cases)!=expected or protocol.get('allowed_splits')!=[phase]:raise ValueError('Phase size or scope differs.')
 if len({c['id'] for c in cases})!=expected or any(not c['id'].startswith(phase+'-') for c in cases):raise ValueError('Phase identities differ.')
 if Counter(c['task'] for c in cases)!=Counter({t:expected//5 for t in TASKS}):raise ValueError('Phase family balance differs.')
 rows=[]
 for i,case in enumerate(sorted(cases,key=lambda c:c['id'])):
  if case['privacy']!='public' or case['allow_remote'] is not False:raise ValueError('Only public local material is authorized.')
  for model in protocol['generators'] if i%2==0 else reversed(protocol['generators']):
   payload={'model':model['name'],'prompt':case['prompt'],'stream':False,'keep_alive':protocol['generation']['keep_alive'],
            'options':dict(protocol['generation']['options'])}
   if 'expected_json' in case:payload['format']='json'
   rows.append({'assignment_id':case['id']+'-'+model['slot'],'case_id':case['id'],'generator_slot':model['slot'],
                'expected_model_digest':model['digest'],'status':'not_executed','payload':payload})
 return rows


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['P2','P3']);p.add_argument('--limit',type=int,default=10)
 a=p.parse_args();print(json.dumps(run_phase(a.phase,limit=a.limit),ensure_ascii=False))
