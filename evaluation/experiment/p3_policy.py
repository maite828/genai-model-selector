"""Fixed P3 decision service; no response quality or test references are inputs."""
import math
from catalogue import TASKS
from privacy import inspect_privacy


def utility(value,bounds,*,higher):
 if value is None:return None,None
 if type(value) not in (int,float) or not math.isfinite(value):raise ValueError('Nonfinite metric.')
 lo,hi=bounds['min'],bounds['max']
 if not all(type(v) in (int,float) and math.isfinite(v) for v in (lo,hi)) or lo>hi:raise ValueError('Invalid frozen bounds.')
 outside='below' if value<lo else 'above' if value>hi else None
 if hi==lo:return 1.,outside
 fraction=(value-lo)/(hi-lo)
 result=fraction if higher else 1-fraction
 return max(0.,min(1.,result)),outside


def select(prompt,task,privacy,policy,catalogue):
 if task not in TASKS or not isinstance(prompt,str) or not prompt.strip():raise ValueError('Invalid request.')
 rules=policy['frozen_rules']
 if rules['main_profile']!={'quality':.5,'cost':.5,'emissions':0}:raise ValueError('Unsupported profile.')
 safety=inspect_privacy(prompt,privacy,False)
 units=max(1,math.ceil(len(prompt)/4))+512
 enabled=policy['diagnostic'][task]['enabled_for_P3'];bounds=policy['normalization'][task]
 candidates=[]
 for m in catalogue['models']:
  q=m['quality'][task];rate=m['eur_per_1k'];cost=None if rate is None else rate*units/1000
  reasons=[]
  if not enabled:reasons.append('P2_family_diagnostic_disabled')
  if m['location']=='remote' and safety['local_only']:reasons.append('privacy_local_only')
  if q is None:reasons.append('quality_unknown')
  elif q<rules['minimum_reference_quality']:reasons.append('reference_quality_below_threshold')
  if cost is None:reasons.append('estimated_cost_unknown')
  elif cost>rules['request_budget_eur']:reasons.append('estimated_budget_exceeded')
  qu,qe=utility(q,bounds['quality'],higher=True);cu,ce=utility(cost,bounds['cost'],higher=False)
  candidates.append({'id':m['id'],'quality_reference':q,'estimated_cost_eur':cost,'eligible':not reasons,
     'reasons':reasons,'utilities':{'quality':qu,'cost':cu},'boundary_exceedance':{'quality':qe,'cost':ce},
     'score':None if reasons else .5*qu+.5*cu})
 admissible=[c for c in candidates if c['eligible']]
 order={
  'WSM':lambda c:(-c['score'],c['estimated_cost_eur'],c['id']),
  'B1':lambda c:(-c['quality_reference'],c['estimated_cost_eur'],c['id']),
  'B2':lambda c:(c['estimated_cost_eur'],c['id'])}
 selections={name:min(admissible,key=key)['id'] if admissible else None for name,key in order.items()}
 return {'task':task,'family_enabled':enabled,'planning_units':units,'candidates':candidates,'selected':selections,
         'abstained':{k:v is None for k,v in selections.items()},'measured_energy_joules':None,'emissions_gco2e':None}
