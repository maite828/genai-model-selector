"""Freeze P2 only with explicitly estimated costs; never claim measured AC cost."""
import argparse
import json
from pathlib import Path
import subprocess

from catalogue import load_catalogue
from evaluation.experiment import capture
from evaluation.experiment.phase_capture import ROOT, SOURCES_V2, digest

PROTOCOL=ROOT/'evaluation/experiment/p2-protocol.json'


def validate_protocol(p):
 if p.get('version')!='P2-local-diagnostic-v1' or p.get('allowed_capture_phases')!=['P2'] or p.get('release_P3') is not False:
  raise ValueError('Only the declared P2 scope is authorized.')
 if (p['requests'],p['responses'],p['families'],p['requests_per_family'])!=(25,50,5,5):raise ValueError('P2 population changed.')
 if p['main_profile']!={'quality':.5,'cost':.5,'emissions':0} or p['minimum_reference_quality']!=.6 or p['request_budget_eur']!=.02:
  raise ValueError('Profile, quality threshold or budget changed.')
 if p['diagnostic']['absolute_family_mean_difference_limit']!=.15 or p['diagnostic']['P1_profiles_refitted_using_P2'] is not False or p['diagnostic']['minimum_quality_retuned_using_P2'] is not False:
  raise ValueError('Diagnostic rules changed.')
 if p['quality_assessment']['rubric_weights']!=[.5,.25,.15,.1] or p['quality_assessment']['human_validation_claimed'] is not False:
  raise ValueError('Rubric or provenance changed.')
 return p


def verify_estimated_cost(receipt,cat,*,root=ROOT):
 root=Path(root)
 if receipt.get('version')!='accepted-estimated-cost-v1' or receipt.get('cost_kind')!='estimated_scenario' or receipt.get('measured_AC_energy') is not False:
  raise ValueError('An explicit estimated-cost receipt is required.')
 if receipt.get('catalogue_sha256')!=cat.digest or receipt.get('allowed_phases')!=['P2']:
  raise ValueError('Estimated receipt is not bound to this catalogue and phase.')
 if not cat.calibration or cat.calibration.assumed_ac_watts!=20 or cat.calibration.lifetime_active_hours!=6000:
  raise ValueError('Declared economic assumptions differ.')
 if any(m.eur_per_1k is None or m.evidence['cost'].kind!='estimated' or m.g_per_1k is not None or not m.local_binding for m in cat.models):
  raise ValueError('Estimated cost, unknown emissions and model binding required.')
 required={'data/experiment/p1_cost_scenarios/result.json','data/experiment/p1_cost_scenarios/adopted-approximation.json',
           'data/experiment/quality-selection.json','evaluation/evidence/catalogue-activation.json'}
 sources=receipt.get('source_sha256',{})
 if not required<=set(sources):raise ValueError('Cost provenance missing.')
 for name,h in sources.items():
  path=(root/name).resolve()
  if not path.is_relative_to(root.resolve()) or digest(path)!=h:raise ValueError('Estimated cost source changed.')
 from evaluation.experiment.p1_completion import selected
 if selected(root=root) is None:raise ValueError('Complete verified P1 quality required.')
 return True


def freeze_p2(*,root=ROOT):
 root=Path(root);path=root/'data/experiment/final-freeze.json';cost_path=root/'data/experiment/accepted-cost-estimated.json'
 if path.exists() or cost_path.exists():raise FileExistsError('P2 freeze already exists; no silent replacement.')
 if any((root/'data/experiment/post-P1'/phase/'capture-journal.jsonl').exists() for phase in ('P2','P3')):
  raise ValueError('Existing post-P1 attempts require their original freeze; no retrospective preregistration.')
 protocol_path=root/'evaluation/experiment/p2-protocol.json'
 validate_protocol(json.loads(protocol_path.read_text()))
 cat=load_catalogue(root/'config/catalogue.empirical.json')
 from evaluation.experiment import p1_completion,cost_profile
 from operational_catalogue import build
 quality=p1_completion.selected(root=root)
 folder=root/'data/experiment/p1_cost_scenarios'
 scenario=json.loads((folder/'result.json').read_text());adoption=json.loads((folder/'adopted-approximation.json').read_text())
 proposal,_=cost_profile.propose(quality,scenario)
 if proposal.digest!=adoption['proposal_sha256'] or digest(folder/'result.json')!=adoption['scenario_result_sha256']:
  raise ValueError('Original adopted proposal differs.')
 pin=json.loads((root/'evaluation/experiment/local-protocol.json').read_text())
 if build(quality,proposal,pin).digest!=cat.digest:raise ValueError('Operational catalogue no longer matches original P1.')
 sources={**scenario['source_sha256'],**{name:digest(root/name) for name in (
     'data/experiment/p1_cost_scenarios/result.json','data/experiment/p1_cost_scenarios/adopted-approximation.json',
     'data/experiment/quality-selection.json','evaluation/evidence/catalogue-activation.json')}}
 cost={'version':'accepted-estimated-cost-v1','cost_kind':'estimated_scenario','catalogue_sha256':cat.digest,
       'measured_AC_energy':False,'allowed_phases':['P2'],'source_sha256':sources,
       'limitations':'Scenario electricity and amortization only; no measured saving or emissions claim. P3 is not released.'}
 verify_estimated_cost(cost,cat,root=root)
 source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 hashes={name:digest(root/name) for name in SOURCES_V2}
 for name,h in hashes.items():
  blob=subprocess.check_output(['git','show',source_commit+':'+name],cwd=root,stderr=subprocess.DEVNULL)
  import hashlib
  if hashlib.sha256(blob).hexdigest()!=h:raise ValueError('Commit the verified source before freezing P2.')
 freeze={'version':'post-P1-P2-freeze-v2','source_commit':source_commit,'source_sha256':hashes,
         'partition_commitment_sha256':digest(root/'evaluation/evidence/partitions-commitment.json'),
         'catalogue_sha256':cat.digest,'quality_receipt_sha256':digest(root/'data/experiment/accepted-quality.json'),
         'cost_receipt_sha256':None,'protocol_sha256':digest(protocol_path),'allowed_phases':['P2']}
 # Durable append-only receipts; no changes to historical accepted-quality or cost observations.
 capture.write_new(cost_path,cost);freeze['cost_receipt_sha256']=digest(cost_path);capture.write_new(path,freeze)
 public={'version':'P2-freeze-evidence-v1','created_at':capture.now(),'source_commit':source_commit,
         'freeze_sha256':digest(path),'protocol_sha256':digest(protocol_path),'catalogue_sha256':cat.digest,
         'allowed_phases':['P2'],'P2_inferences_at_freeze':0,'P3_released':False,
         'cost_kind':'estimated_scenario','measured_AC_energy':False,'human_reviews':0}
 capture.write_new(root/'evaluation/evidence/p2-freeze.json',public)
 return public


if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['freeze-p2'])
 parser.parse_args();print(json.dumps(freeze_p2(),ensure_ascii=False))
