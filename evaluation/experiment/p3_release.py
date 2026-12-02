"""Verify and register a separate P3-only release without opening P3 cases."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from evaluation.experiment import capture,p2_completion
from evaluation.experiment.phase_capture import ROOT,inspect_freeze,digest

VERSION='P3-fixed-local-release-v1'
RECEIPT='data/experiment/post-P1/P2-adjustment.json'
PUBLIC='evaluation/evidence/p3-release.json'
SOURCES=('evaluation/experiment/p3_policy.py','evaluation/experiment/p3_release.py','evaluation/experiment/p3_capture.py',
         'evaluation/experiment/p2_completion.py','evaluation_agent.py')


def prerequisites(root):
 root=Path(root);old=inspect_freeze(root=root)
 if not old['ready'] or old['allowed_phases']!=['P2']:raise ValueError('Original P2-only freeze required.')
 status=p2_completion.public_status(root=root)
 if status is None:raise ValueError('Verified P2 assessment receipt required.')
 q=json.loads((root/'evaluation/evidence/p2-quality.json').read_text())
 if not q['assessment_pass_complete'] or q['summary']['planned']!=50 or q['summary']['attempted']!=50 or not q['control_summary']['passed']:
  raise ValueError('P2 pass incomplete.')
 if q['summary']['rated']+q['summary']['unrated']!=50:raise ValueError('P2 denominator differs.')
 # Missing grades are not fabricated; their whole family must be disabled.
 for task,v in q['diagnostic'].items():
  if any(m['P2_n']<5 or m['issues'] for m in v['models'].values()) and v['enabled_for_P3']:
   raise ValueError('Ineligible family cannot be released.')
 public=json.loads((root/'evaluation/evidence/partitions-commitment.json').read_text())
 local=json.loads((root/'data/experiment/current/commitment.json').read_text())
 if public['file_sha256']!=local['file_sha256']:raise ValueError('Material commitment differs.')
 for name,h in local['file_sha256'].items():
  if Path(name).name!=name or digest(root/'data/experiment/current'/name)!=h:raise ValueError('Sealed material changed.')
 return q,public,old


def freeze(*,root=ROOT):
 root=Path(root);q,commitment,old=prerequisites(root)
 if (root/RECEIPT).exists() or (root/PUBLIC).exists() or (root/'data/experiment/post-P1/P3').exists():
  raise FileExistsError('P3 release or attempt already exists; no replacement.')
 current,grades=p2_completion.report()
 for key in ('summary','diagnostic','normalization','source_sha256','control_summary'):
  if current[key]!=q[key]:raise ValueError('P2 recomputation differs.')
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 sources={name:digest(root/name) for name in SOURCES}
 for name,h in sources.items():
  blob=subprocess.check_output(['git','show',commit+':'+name],cwd=root)
  if hashlib.sha256(blob).hexdigest()!=h:raise ValueError('Commit P3 executor before freezing.')
 r={'version':VERSION,'created_at':capture.now(),'source_commit':commit,'source_sha256':sources,
    'P2_quality_sha256':digest(root/'evaluation/evidence/p2-quality.json'),'P2_journal_sha256':q['capture_journal_sha256'],
    'freeze_sha256':old['freeze_sha256'],'catalogue_sha256':digest(root/'config/catalogue.empirical.json'),
    'partition_commitment_sha256':digest(root/'evaluation/evidence/partitions-commitment.json'),
    'sealed_file_sha256':commitment['file_sha256'],'allowed_phases':['P3'],'P3_inferences_at_release':0,
    'diagnostic':q['diagnostic'],'normalization':q['normalization'],'frozen_rules':q['frozen_rules'],
    'cost_kind':'estimated_scenario','measured_AC_energy':False,'human_reviews':0,
    'capture_assignments':150,'capture_all_families_including_disabled':True,
    'decisions':'All 75 WSM/B1/B2 decisions stored before first generator call, using prompts/families and P1 references only.',
    'P3_op_rule':'First two case IDs in lexical order per family, all three strategies; planned slots include abstentions, which invoke no generator. Separate operational release required.',
    'P3_op_released':False,'generation_policy':'Original local P1 configuration, one attempt, 120 seconds, max 512 output tokens; no fallback or answer repair.',
    'limitations':['P3 release is a technical integrity check, not human or academic approval.',
       'Costs are hypothetical scenario estimates; no measured electricity saving or emissions hypothesis is confirmed.',
       'The fixed P2 min-max rule with two generators may make WSM and B1 identical; retain that result.',
       '430 is the planned maximum number of core generator slots; abstentions do not trigger inference.']}
 with capture.capture_lock():
  capture.write_new(root/RECEIPT,r)
  capture.write_new(root/PUBLIC,{**r,'adjustment_sha256':digest(root/RECEIPT),'P3_released':True,'sealed_content_parsed':False})
 return inspect(root=root)


def inspect(*,root=ROOT):
 root=Path(root)
 try:
  q,commitment,old=prerequisites(root)
  r=json.loads((root/RECEIPT).read_text());public=json.loads((root/PUBLIC).read_text())
  if r['version']!=VERSION or r['allowed_phases']!=['P3'] or r['P3_op_released'] is not False:raise ValueError('Unknown release.')
  if public!={**r,'adjustment_sha256':digest(root/RECEIPT),'P3_released':True,'sealed_content_parsed':False}:raise ValueError('Receipts differ.')
  if r['P2_quality_sha256']!=digest(root/'evaluation/evidence/p2-quality.json') or r['P2_journal_sha256']!=q['capture_journal_sha256'] or r['freeze_sha256']!=old['freeze_sha256']:
   raise ValueError('Prior evidence differs.')
  if r['catalogue_sha256']!=digest(root/'config/catalogue.empirical.json') or r['sealed_file_sha256']!=commitment['file_sha256'] or r['partition_commitment_sha256']!=digest(root/'evaluation/evidence/partitions-commitment.json'):
   raise ValueError('Catalogue/materials differ.')
  if any(r[k]!=q[k] for k in ('diagnostic','normalization','frozen_rules')):raise ValueError('P2 adjustment differs.')
  if set(r['source_sha256'])!=set(SOURCES):raise ValueError('Source scope differs.')
  commit=r['source_commit']
  if len(commit)!=40 or any(c not in '0123456789abcdef' for c in commit):raise ValueError('Invalid commit.')
  subprocess.run(['git','merge-base','--is-ancestor',commit,'HEAD'],cwd=root,check=True,capture_output=True)
  for n,h in r['source_sha256'].items():
   blob=subprocess.check_output(['git','show',commit+':'+n],cwd=root,stderr=subprocess.DEVNULL)
   if digest(root/n)!=h or hashlib.sha256(blob).hexdigest()!=h:raise ValueError('Executor changed.')
  return {'ready':True,'released':True,'blockers':[],'adjustment_sha256':digest(root/RECEIPT),
          'enabled_families':[t for t,v in r['diagnostic'].items() if v['enabled_for_P3']],
          'disabled_families':[t for t,v in r['diagnostic'].items() if not v['enabled_for_P3']]}
 except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError):
  return {'ready':False,'released':False,'blockers':['P3_adjustment_missing_or_invalid']}


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['freeze','inspect']);a=p.parse_args()
 print(json.dumps(freeze() if a.action=='freeze' else inspect(),ensure_ascii=False))
