"""Documented P1 R17 representation amendment; original answers/benchmark unchanged."""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import subprocess

from evaluation.experiment import capture,configuration as cfg,reasoning_quality,grade_open
from evaluation.experiment.rubric import object_json
ROOT=Path(__file__).resolve().parents[2]
PARENT=ROOT/'data/experiment/p1_reasoning_quality'
VERSION='p1-reasoning-four-axis-v2-time-representation'


def r17_delivery(text):
 value=object_json(text);expected={'dia_en_b','hora_en_b'}
 def delivered(x):return isinstance(x,str) and bool(x.strip()) or type(x) in (int,float) and math.isfinite(x)
 count=0 if value is None else sum(k in value and delivered(value[k]) for k in expected)
 coverage=0 if count==0 else 2 if count==1 else 3
 exact=value is not None and set(value)==expected and count==2
 return {'coverage_level':coverage,'delivered_count':count,'required_count':2,'json_object_valid':value is not None,'exact_keys_and_delivery_types':exact,
         'scope':'Structural delivery only; R17 permits nonempty strings or finite numeric day/hour representations because prompt and reference types conflict. No value is certified correct.'}

def assess(packet,annotation):
 result=reasoning_quality.assess(packet,annotation)
 if packet['case']['id']!='P1-R17' or annotation['uncertain']:return result
 delivery=r17_delivery(packet['response']);scores=dict(result['verdict']);scores.update(cov=delivery['coverage_level'],i=3 if delivery['exact_keys_and_delivery_types'] else 2 if delivery['json_object_valid'] else 0)
 return {**result,'verdict':scores,'Q_IA':grade_open.q_value(scores),'objective_coverage':delivery,
         'objective_format_checks':[delivery['json_object_valid'],delivery['exact_keys_and_delivery_types']],
         'amendment':'R17 structural interpretation v1; original strict-type benchmark retained separately.'}

def prepare(folder):
 packets=json.loads((PARENT/'packets.json').read_text());annotations=json.loads((PARENT/'annotations.json').read_text())
 case=next(p['case'] for p in packets if p['case']['id']=='P1-R17')
 if case['expected_json']!={'dia_en_b':'martes','hora_en_b':'03:30'}:raise ValueError('Unexpected original time reference.')
 expected=(22*60+30+5*60)%(24*60)
 if expected!=210:raise ValueError('Time arithmetic failed.')
 amended=deepcopy(annotations);byid={p['assignment_id']:p for p in packets}
 for a in amended:
  p=byid[a['assignment_id']]
  if p['case']['id']!='P1-R17':continue
  hour=object_json(p['response'])['hora_en_b']
  if type(hour) not in (int,float) or hour not in (17,22):raise ValueError('Original hour differs; inspection required.')
  a.update(uncertain=False,c=0,cl=3,critical_error=True,quote=p['response'],
    reason=f'22:30 + cinco horas = martes 03:30 (210 minutos desde medianoche). La hora {hour} no equivale a 03:30 en horas decimales ni HHMM. Error central independiente de la ambigüedad de tipos y de la codificación del día.',
    clarity_reason='Objeto JSON breve y legible. La corrección del valor se puntúa por separado.')
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
 capture.write_new(folder/'packets.json',packets);capture.write_new(folder/'annotations.json',amended)
 plan={'version':VERSION,'created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
       'source_sha256':{str(p.relative_to(ROOT)):cfg.sha(p) for p in [PARENT/'plan.json',PARENT/'packets.json',PARENT/'annotations.json',PARENT/'result.json',Path(__file__),Path(reasoning_quality.__file__),Path(grade_open.__file__)]},
       'packet_sha256':cfg.sha(folder/'packets.json'),'annotation_sha256':cfg.sha(folder/'annotations.json'),
       'resolution':{'case':'P1-R17','expected_minutes_since_midnight':expected,'day':'martes','time':'03:30','structural_rule':'For this conflicting prompt/reference only, day/hour delivery accepts nonempty strings or finite numeric representations; both original answers remain centrally false.','all_forty_reexported':True,'other_38_annotations_unchanged':True,'original_typed_match_counts_changed':False},
       'human_reviews':0,'new_model_api_calls':0,'P2_P3_calls':0,'assessor':'Codex-assisted inspection, with deterministic arithmetic and structural checks; not personal Maite/Arturo review.',
       'limitations':['Post-capture amendment after observing P1; no blinding, independent calibration or academic approval.','The type conflict is retained as a material defect, not silently rewritten.','Accepting structural representation does not accept a wrong weekday or hour as fact.','P2/P3 remain sealed; no original prompt, answer or benchmark changed.']}
 capture.write_new(folder/'plan.json',plan);return plan

def export(folder):
 folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
 for n,h in plan['source_sha256'].items():
  if cfg.sha(ROOT/n)!=h:raise ValueError('Frozen source changed.')
 if cfg.sha(folder/'packets.json')!=plan['packet_sha256'] or cfg.sha(folder/'annotations.json')!=plan['annotation_sha256']:raise ValueError('Amended materials changed.')
 packets=json.loads((folder/'packets.json').read_text());annotations=json.loads((folder/'annotations.json').read_text());byid={a['assignment_id']:a for a in annotations}
 if len(packets)!=40 or len(byid)!=40:raise ValueError('Forty originals required.')
 rows=[]
 for packet in packets:
  case=packet['case'];rows.append({'assignment_id':packet['assignment_id'],'response_sha256':packet['response_sha256'],'generator_slot':packet['generator_slot'],'task':'reasoning','semantic_group':case['semantic_group'],'previous_development_exposure':case['provenance']['previous_development_exposure'],'attempted':True,**assess(packet,byid[packet['assignment_id']])})
 result={'version':VERSION,'created_at':capture.now(),'plan_sha256':cfg.sha(folder/'plan.json'),'annotations_sha256':cfg.sha(folder/'annotations.json'),'summary':grade_open.aggregate(rows),'models':{s:grade_open.aggregate([r for r in rows if r['generator_slot']==s]) for s in ('A','B')},'all_original_answers_accounted':len(rows)==40,'coverage_complete':all(r['Q_IA'] is not None for r in rows),'human_reviews':0,'new_model_api_calls':0,'P2_P3_calls':0,'catalogue_activated':False,'original_typed_match_counts_changed':False,'resolution':plan['resolution'],'assessor':plan['assessor'],'limitations':plan['limitations']}
 capture.write_new(folder/'grades.json',rows);capture.write_new(folder/'result.json',result);return result
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','export']);p.add_argument('folder',type=Path);a=p.parse_args();r=prepare(a.folder) if a.action=='prepare' else export(a.folder);print(json.dumps({k:r[k] for k in ('version','summary','coverage_complete') if k in r},ensure_ascii=False))
