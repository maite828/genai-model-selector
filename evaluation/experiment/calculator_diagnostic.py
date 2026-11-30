"""Prespecified follow-up of a calculator policy after the JSON diagnostic failed."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from evaluation.experiment import capture,configuration as cfg
from evaluation.experiment.diagnose import controls
from evaluation.experiment.summarize import reference_check
from calculation_solver import build_payload,resolve
from verification import OutputContract


def new_controls():
    return [
        {'id':'NEW-01','prompt':'Un artículo cuesta 250 unidades. Primero se descuenta un 12 % y después un 10 % sobre el precio rebajado. Sin impuestos. Devuelve JSON con precio_final y descuento_total_porcentaje, como números; el porcentaje usa escala 0 a 100.',
         'fields':{'precio_final':'number','descuento_total_porcentaje':'number'},'expected':{'precio_final':198,'descuento_total_porcentaje':20.8}},
        {'id':'NEW-02','prompt':'Un recipiente recibe simultáneamente 8 litros por minuto y 5 litros por minuto durante seis minutos. Parte vacío y no tiene fugas. Devuelve JSON con litros_en_seis_minutos y minutos_para_130_litros, como números.',
         'fields':{'litros_en_seis_minutos':'number','minutos_para_130_litros':'number'},'expected':{'litros_en_seis_minutos':78,'minutos_para_130_litros':10}},
        {'id':'NEW-03','prompt':'De veinticuatro personas, trece asisten a A, once a B y cinco a ambas. Devuelve JSON con solo_a, solo_b y ninguna, como enteros.',
         'fields':{'solo_a':'integer','solo_b':'integer','ninguna':'integer'},'expected':{'solo_a':8,'solo_b':6,'ninguna':5}},
        {'id':'NEW-04','prompt':'Una mezcla tiene concentrado y agua en proporción de volumen 3 a 5. Se preparan 32 litros sin pérdidas. Devuelve JSON con litros_concentrado y litros_agua, como números.',
         'fields':{'litros_concentrado':'number','litros_agua':'number'},'expected':{'litros_concentrado':12,'litros_agua':20}},
        {'id':'NEW-05','prompt':'Un rectángulo tiene perímetro 42 cm. El lado largo supera al corto en 3 cm. Devuelve JSON con lado_corto_cm, lado_largo_cm y area_cm2, como números.',
         'fields':{'lado_corto_cm':'number','lado_largo_cm':'number','area_cm2':'number'},'expected':{'lado_corto_cm':9,'lado_largo_cm':12,'area_cm2':108}},
        {'id':'NEW-06','prompt':'Un grupo tiene cinco personas con media exacta de seis puntos; otro tiene tres con media exacta de diez puntos. Misma escala. Devuelve JSON con suma_a, suma_b, suma_total y media_conjunta, como números.',
         'fields':{'suma_a':'number','suma_b':'number','suma_total':'number','media_conjunta':'number'},'expected':{'suma_a':30,'suma_b':30,'suma_total':60,'media_conjunta':7.5}}]


def prepare(folder):
    folder=Path(folder);protocol=cfg.load_protocol()
    cases=[{**c,'group':'reused_development'} for c in controls() if c['id']!='CTRL-04']
    cases += [{**c,'group':'new_control'} for c in new_controls()]
    rows=[]
    for i,case in enumerate(cases):
        for m in protocol['generators'] if i%2==0 else list(reversed(protocol['generators'])):
            rows.append({'assignment_id':case['id']+'-calculator-'+m['slot'],
                'case_id':case['id'],'generator_slot':m['slot'],'expected_model_digest':m['digest'],
                'payload':build_payload(m['name'],case['prompt'],OutputContract(fields=case['fields']),
                    protocol['generation']['options'],protocol['generation']['keep_alive'])})
    folder.mkdir(parents=True,exist_ok=False);capture.write_new(folder/'cases.json',cases)
    (folder/'assignments.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    plan={'version':'calculator-diagnostic-v1','created_at':capture.now(),'planned_inferences':22,
        'selection':'Five reused numerical controls from the failed diagnostic; symbolic day/time excluded because policy requires numerical output fields.',
        'new_controls':'Six new synthetic numerical exercises, related mechanisms. Not external or semantically independent validation.',
        'scope':'Model proposes expressions; trusted calculator constructs numeric outputs. Expression-to-problem correspondence remains unverified.',
        'activation_rule':'No automatic production activation. Provisional only if >=9/12 new-control matches and >=4/6 per model, without unknown outcomes.',
        'source_sha256':{n:cfg.sha(ROOT/n) for n in ('calculation_solver.py','verification.py','evaluation/experiment/calculator_diagnostic.py')},
        'protocol_sha256':cfg.sha(cfg.CONFIG),'baseline_journal_sha256':cfg.sha(ROOT/'data/experiment/p1_prepared/capture-journal.jsonl'),
        'artifact_sha256':{p.name:cfg.sha(p) for p in folder.iterdir()},
        'formal_P1_P2_P3_calls':0,'remote_calls':0,'max_attempts_per_assignment':1}
    capture.write_new(folder/'plan.json',plan);return plan


def execute(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text());protocol=cfg.load_protocol()
    for n,h in plan['source_sha256'].items():
        if cfg.sha(ROOT/n)!=h:raise ValueError('Source changed.')
    for n,h in plan['artifact_sha256'].items():
        if cfg.sha(folder/n)!=h:raise ValueError('Material changed.')
    if cfg.sha(cfg.CONFIG)!=plan['protocol_sha256']:raise ValueError('Configuration changed.')
    if cfg.sha(ROOT/'data/experiment/p1_prepared/capture-journal.jsonl')!=plan['baseline_journal_sha256']:raise ValueError('P1 changed.')
    if (folder/'capture-journal.jsonl').exists():raise ValueError('No automatic replay.')
    rows=capture.read_lines(folder/'assignments.jsonl')
    with capture.capture_lock():
        capture.write_new(folder/'start.json',{'created_at':capture.now(),'environment':capture.environment()})
        capture.run_rows(folder,protocol,rows)
    events=capture.read_lines(folder/'capture-journal.jsonl')
    if capture.pending(rows,events):raise ValueError('Incomplete diagnostic.')
    cases={c['id']:c for c in json.loads((folder/'cases.json').read_text())};scored=[]
    for e in events:
        if e['event']!='result':continue
        c=cases[e['case_id']];out={'assignment_id':e['assignment_id'],'group':c['group'],
            'generator_slot':e['generator_slot'],'resolved':False,'match':False,'error':None,'receipts':None}
        try:
            if e['result']['status']!='completed':raise ValueError('generation_not_completed')
            resolved=resolve(e['result']['response'],OutputContract(fields=c['fields']))
            checked=reference_check(json.dumps(resolved['answer'],ensure_ascii=False),c['expected'])
            out.update(resolved=True,match=checked['all_reference_values_match'],receipts=resolved['receipts'])
        except (ValueError,TypeError) as error:out['error']=str(error)
        scored.append(out)
    bymodel={s:sum(r['match'] for r in scored if r['group']=='new_control' and r['generator_slot']==s) for s in ('A','B')}
    result={'created_at':capture.now(),'inferences':len(scored),'plan_sha256':cfg.sha(folder/'plan.json'),
        'journal_sha256':cfg.sha(folder/'capture-journal.jsonl'),
        'reused_control_matches':sum(r['match'] for r in scored if r['group']=='reused_development'),
        'reused_control_total':10,'new_control_matches':sum(bymodel.values()),'new_control_total':12,
        'new_control_by_generator':bymodel,'provisional_threshold_passed':sum(bymodel.values())>=9 and min(bymodel.values())>=4,
        'production_policy_changed':False,'semantic_validity_verified':False,'human_reviews':0,
        'baseline_unchanged':True,'formal_P1_P2_P3_calls':0,'rows':scored}
    capture.write_new(folder/'result.json',result);return {k:v for k,v in result.items() if k!='rows'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
    print(json.dumps(execute(a.folder) if a.execute else prepare(a.folder),ensure_ascii=False,indent=2))
