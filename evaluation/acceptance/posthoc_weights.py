"""Descriptive weight sensitivity after P3; never changes the frozen policy."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from collections import Counter
from evaluation.acceptance import run as acceptance

ROOT=acceptance.ROOT
FOLDER=ROOT/'data/acceptance/posthoc-weights-v1'
RELEASE=ROOT/'evaluation/evidence/posthoc-weights-release.json'
RESULT=ROOT/'evaluation/evidence/posthoc-weights.json'
SOURCES=('evaluation/acceptance/posthoc_weights.py','evaluation/acceptance/POSTHOC_WEIGHTS.md')
PRIVATE='data/experiment/post-P1/P3/decisions.json'
GRID=[i/10 for i in range(11)]

def prepare():
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 for n,h in acceptance.hashes(SOURCES).items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit analysis protocol first.')
 plan={'version':'posthoc-weight-analysis-release-v1','source_commit':commit,'created_at':acceptance.now(),'source_sha256':acceptance.hashes(SOURCES),
  'decisions_sha256':acceptance.sha(ROOT/PRIVATE),'core_journal_sha256':acceptance.hashes(acceptance.JOURNALS),'quality_weight_grid':GRID,
  'declared_after_P3_outcomes_known':True,'confirmatory_analysis':False,'original_policy_changed':False,'model_calls_authorized':False,
  'scope':'Use original admissibility, utilities, clipping and deterministic tie-break. Change only hypothetical weights. No quality refit, new generation, policy adoption, environmental imputation or superiority selection.'}
 FOLDER.mkdir(parents=True,exist_ok=False);acceptance.write(FOLDER/'release.json',plan);acceptance.write(RELEASE,{**plan,'private_release_sha256':acceptance.sha(FOLDER/'release.json')});return {'released':True,'executed':False}

def run():
 plan=json.loads((FOLDER/'release.json').read_text())
 if plan['source_sha256']!=acceptance.hashes(SOURCES) or plan['decisions_sha256']!=acceptance.sha(ROOT/PRIVATE):raise ValueError('Analysis sources differ.')
 acceptance.write(FOLDER/'started.json',{'created_at':acceptance.now()});rows=json.loads((ROOT/PRIVATE).read_text());assert len(rows)==75
 results=[];baseline=[r['decision']['selected']['WSM'] for r in rows]
 for w in GRID:
  destinations=[];cost=0;by_family={};margins=[]
  for row in rows:
   decision=row['decision'];valid=[c for c in decision['candidates'] if c['eligible']]
   valid=sorted(valid,key=lambda c:(-(w*c['utilities']['quality']+(1-w)*c['utilities']['cost']),c['estimated_cost_eur'],c['id']))
   winner=valid[0] if valid else None;destination=winner['id'] if winner else None;destinations.append(destination)
   counts=by_family.setdefault(decision['task'],Counter());counts[destination or 'abstained']+=1
   if winner:cost+=winner['estimated_cost_eur']
   if len(valid)>1:margins.append((w*valid[0]['utilities']['quality']+(1-w)*valid[0]['utilities']['cost'])-(w*valid[1]['utilities']['quality']+(1-w)*valid[1]['utilities']['cost']))
  if w==.5:assert destinations==baseline,'Original policy baseline must be reproduced exactly.'
  if w==0:assert destinations==[r['decision']['selected']['B2'] for r in rows]
  if w==1:assert destinations==[r['decision']['selected']['B1'] for r in rows]
  assert destinations.count(None)==30
  results.append({'quality_weight':w,'cost_weight':1-w,'positions':75,'selected_local_small':destinations.count('local-small'),'selected_local_large':destinations.count('local-large'),
   'abstentions':destinations.count(None),'changed_vs_frozen_WSM':sum(a!=b for a,b in zip(destinations,baseline,strict=True)),
   'selected_estimated_cost_sum_eur':cost,'minimum_score_margin':min(margins) if margins else None,'by_family':dict(by_family)})
 core=acceptance.hashes(acceptance.JOURNALS)==plan['core_journal_sha256'];assert core
 result={'version':'posthoc-weight-sensitivity-v1','source_commit':plan['source_commit'],'release_sha256':acceptance.sha(RELEASE),'created_at':acceptance.now(),
  'decisions_sha256':plan['decisions_sha256'],'original_P3_positions':75,'hypothetical_decisions':825,'grid':results,'baseline_reproduced_exactly':True,
  'core_unchanged':core,'original_quality_cost_weights':[.5,.5],'policy_adoption':False,'new_model_calls':0,'new_paid_calls':0,'human_reviews':0,
  'limitations':['Post-hoc descriptive sensitivity on already observed P3 inputs; not a new held-out or confirmatory experiment.',
  'Admissibility and clipped P2 utilities remain fixed. Other weights do not validate or improve the estimators.',
  'Cost is the same P1 estimated scenario, excludes agents, and is not measured expenditure. Unknown emissions are not scored.',
  'No alternative weight is selected or adopted from these outcomes. No additional quality significance tests.']}
 acceptance.write(FOLDER/'result.json',result);acceptance.write(RESULT,{**result,'private_result_sha256':acceptance.sha(FOLDER/'result.json')})
 return {'positions':75,'hypothetical_decisions':825,'baseline_exact':True,'rows':[{k:r[k] for k in ('quality_weight','selected_local_small','selected_local_large','abstentions','changed_vs_frozen_WSM')} for r in results]}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args();print(json.dumps(prepare() if a.action=='prepare' else run()))
