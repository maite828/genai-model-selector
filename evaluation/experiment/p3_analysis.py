"""Paired exploratory analysis of fixed P3 choices and original quality records."""
import argparse
import json
from pathlib import Path
import random
import statistics
from catalogue import TASKS
from evaluation.experiment import p3_quality as q,p3_completion as quality,capture,configuration as cfg,p3_release

VERSION='P3-fixed-paired-analysis-v1'
FOLDER=q.ROOT/'data/experiment/post-P1/P3-analysis'
PUBLIC=q.ROOT/'evaluation/evidence/p3-comparison.json'
STRATEGIES=('WSM','B1','B2')
SLOTS={'local-small':'A','local-large':'B'}


def paired(rows,left,right,metric):
 values=[(r['semantic_group'],r[left][metric]-r[right][metric]) for r in rows
         if r[left][metric] is not None and r[right][metric] is not None]
 if not values:return {'paired_n':0,'missing_pairs':len(rows),'mean_difference':None,'bootstrap_95':None}
 groups={}
 for group,value in values:groups.setdefault(group,[]).append(value)
 series=list(groups.values());rng=random.Random(4204);draws=[]
 for _ in range(5000):
  sample=rng.choices(series,k=len(series));draws.append(sum(sum(g) for g in sample)/sum(len(g) for g in sample))
 draws.sort()
 return {'paired_n':len(values),'missing_pairs':len(rows)-len(values),'mean_difference':statistics.mean(v for _,v in values),
  'bootstrap_95':{'lower':draws[124],'upper':draws[4874],'groups':len(series),'resamples':5000,'seed':4204,'unit':'declared_semantic_group'}}


def selected_rows(decisions,grades):
 index={(r['case_id'] if 'case_id' in r else r['assignment_id'].rsplit('-',1)[0],r['generator_slot']):r for r in grades}
 if len(index)!=len(grades):raise ValueError('Duplicate grade identity.')
 result=[]
 for row in decisions:
  key=row['case_id'];d=row['decision'];a=index[(key,'A')];b=index[(key,'B')]
  if a['task']!=b['task'] or a['semantic_group']!=b['semantic_group']:raise ValueError('Pair provenance differs.')
  entry={'case_id':key,'task':a['task'],'semantic_group':a['semantic_group']}
  for strategy in STRATEGIES:
   model=d['selected'][strategy]
   if model is None:
    entry[strategy]={'selected':None,'abstained':True,'Q_IA':None,'critical_error':None,'effective_quality':0.,'estimated_cost_eur':0.}
   else:
    candidate=next(c for c in d['candidates'] if c['id']==model)
    if candidate['eligible'] is not True:raise ValueError('Ineligible frozen selection.')
    g=index[(key,SLOTS[model])];v=g['Q_IA']
    entry[strategy]={'selected':model,'abstained':False,'Q_IA':v,'critical_error':g['verdict']['critical_error'] if v is not None else None,
     'effective_quality':v,'estimated_cost_eur':candidate['estimated_cost_eur']}
  result.append(entry)
 return result


def strategy_summary(rows,strategy):
 selected=[r[strategy] for r in rows if not r[strategy]['abstained']]
 rated=[r for r in selected if r['Q_IA'] is not None];effective=[r[strategy]['effective_quality'] for r in rows]
 missing=sum(v is None for v in effective);known_sum=sum(v for v in effective if v is not None)
 return {'requests':len(rows),'selected':len(selected),'abstained':len(rows)-len(selected),'selection_coverage':len(selected)/len(rows),
  'quality_rated':len(rated),'quality_unknown_selected':len(selected)-len(rated),'Q_IA_mean_selected_rated':statistics.mean(r['Q_IA'] for r in rated) if rated else None,
  'critical_errors_among_rated':sum(r['critical_error'] for r in rated),'critical_error_denominator':len(rated),
  'estimated_generator_cost_eur_sum':sum(r[strategy]['estimated_cost_eur'] for r in rows),
  'estimated_generator_cost_eur_mean_per_request':statistics.mean(r[strategy]['estimated_cost_eur'] for r in rows),
  'effective_quality_mean':None if missing else known_sum/len(rows),'effective_quality_unknown':missing,
  'effective_quality_range_due_to_missing':[known_sum/len(rows),(known_sum+missing)/len(rows)]}


def build(decisions,grades,scenarios):
 rows=selected_rows(decisions,grades)
 comparisons={f'WSM_minus_{other}':{metric:paired(rows,'WSM',other,metric) for metric in ('Q_IA','effective_quality','estimated_cost_eur')} for other in ('B1','B2')}
 sensitivity=[]
 for scenario in scenarios:
  costs={s:sum(0. if r[s]['selected'] is None else
    scenario['models'][SLOTS[r[s]['selected']]]['in_sample_envelope_eur_per_1k_planning_tokens']*d['decision']['planning_units']/1000
    for r,d in zip(rows,decisions)) for s in STRATEGIES}
  sensitivity.append({'scenario':scenario['id'],'fixed_selection_generator_cost_eur':costs,'WSM_minus_B1_eur':costs['WSM']-costs['B1'],
   'WSM_minus_B2_eur':costs['WSM']-costs['B2']})
 return {'strategies':{s:strategy_summary(rows,s) for s in STRATEGIES},'paired_comparisons':comparisons,
  'families':{t:{'strategies':{s:strategy_summary([r for r in rows if r['task']==t],s) for s in STRATEGIES},
   'paired_comparisons':{f'WSM_minus_{b}':{m:paired([r for r in rows if r['task']==t],'WSM',b,m) for m in ('Q_IA','effective_quality','estimated_cost_eur')} for b in ('B1','B2')}} for t in TASKS if any(r['task']==t for r in rows)},
  'fixed_selection_cost_sensitivity':sensitivity,'WSM_B1_identical_destinations':sum(r['WSM']['selected']==r['B1']['selected'] for r in rows)},rows


def prepare():
 if FOLDER.exists():raise FileExistsError('Analysis registration already exists.')
 gate=p3_release.inspect()
 if not gate['ready']:raise ValueError('P3 release differs.')
 paths=[Path(__file__),q.ROOT/'evaluation/experiment/p2-protocol.json',q.ROOT/'evaluation/evidence/p3-quality-plan.json',
  q.ROOT/'data/experiment/post-P1/P3/decisions.json',q.ROOT/'evaluation/evidence/local-cost-scenarios.json']
 FOLDER.mkdir(parents=True,exist_ok=False)
 p={'version':VERSION,'created_at':capture.now(),'source_sha256':{str(p.relative_to(q.ROOT)):cfg.sha(p) for p in paths},
  'analysis':'Paired request differences, clustered on declared semantic groups; 5000 percentile bootstrap draws, seed 4204. Cost and coverage retain all requests and abstentions. Unknown quality remains null, paired quality uses known pairs with explicit n. Effective quality sets abstentions/failures to zero, never unscored successful responses.',
  'scope':'Fixed P3 decisions and nine previously declared economic scenarios; sensitivity holds destinations fixed. No parameter tuning, confirmatory non-inferiority, emissions imputation or additional inference.'}
 capture.write_new(FOLDER/'plan.json',p);return p


def export():
 plan=json.loads((FOLDER/'plan.json').read_text())
 for n,h in plan['source_sha256'].items():
  if cfg.sha(q.ROOT/n)!=h:raise ValueError('Analysis source differs.')
 if not quality.public_status():raise ValueError('Verified complete quality ledger required.')
 grades=json.loads((q.FOLDER/'grades.json').read_text());decisions=json.loads((q.ROOT/'data/experiment/post-P1/P3/decisions.json').read_text())
 if len(grades)!=150 or len(decisions)!=75:raise ValueError('P3 population differs.')
 scenarios=json.loads((q.ROOT/'evaluation/evidence/local-cost-scenarios.json').read_text())['scenarios']
 if len(scenarios)!=9:raise ValueError('Nine original scenarios required.')
 value,rows=build(decisions,grades,scenarios)
 result={'version':VERSION,'created_at':capture.now(),**value,'plan_sha256':cfg.sha(FOLDER/'plan.json'),
  'source_sha256':{**plan['source_sha256'],str((q.FOLDER/'grades.json').relative_to(q.ROOT)):cfg.sha(q.FOLDER/'grades.json'),
   'evaluation/evidence/p3-quality.json':cfg.sha(q.ROOT/'evaluation/evidence/p3-quality.json')},
  'hypotheses':{'H1':'Exploratory estimated generator-scenario cost; WSM/B1 identity yields zero difference, no positive saving demonstrated.',
   'H2':'Not evaluable: comparable emissions unknown.','H3':'Exploratory paired Q_IA, coverage and critical errors; same WSM/B1 destination reuses the same original response. No non-inferiority claim.',
   'H4':'Not tested by the public quality cases; independent detector/policy/network validation remains pending.'},
  'new_generator_calls':0,'new_judge_calls':0,'human_reviews':0,'P3_op_executed':False,
  'limitations':['Q_IA uses AI assistance without human calibration; synthetic cases and provisional groups restrict generalization.',
   'Paired bootstrap intervals are exploratory and do not account for judge uncertainty or validate semantic group independence.',
   'Unknown grades remain unknown; effective-quality bounds show [0,1] uncertainty without selecting an imputed score.',
   'Cost uses frozen P1 rates and planning units, with zero generator cost for abstention; excludes agent/coordinator costs and is not measured AC electricity or full pipeline TCO.',
   'Identical WSM/B1 choices reuse the same captured answer: zero observed difference is algebraic, not independent evidence of equivalent future performance.',
   'Economic sensitivity holds the destinations fixed and shares power/lifetime assumptions; it does not validate real model-dependent consumption.',
   'P3-op has not been executed; captured generator timings are not controlled end-to-end agent latencies.']}
 capture.write_new(FOLDER/'paired-records.json',rows);result['paired_records_sha256']=cfg.sha(FOLDER/'paired-records.json')
 capture.write_new(FOLDER/'result.json',result);capture.write_new(PUBLIC,result)
 return result


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','export']);a=p.parse_args()
 r=prepare() if a.action=='prepare' else export()
 print(json.dumps({k:v for k,v in r.items() if k in ('version','strategies','paired_comparisons','WSM_B1_identical_destinations')},ensure_ascii=False))
