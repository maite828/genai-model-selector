"""Separate local JSON diagnostic. Never replaces P1 or reads P2/P3 results."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from evaluation.experiment import capture, configuration as cfg
from evaluation.experiment.summarize import reference_check
from structured import build_payload, parse_answer
from verification import OutputContract, VerificationError


def controls():
    # Constructed synthetic controls, not an independent academic holdout.
    return [
        {'id':'CTRL-01','prompt':'Grafo dirigido: Q a R cuesta 6; Q a S cuesta 1; S a R cuesta 2; R a T cuesta 4; S a T cuesta 9. No hay otras aristas. Devuelve JSON con camino (lista de letras en orden) y coste_total (número) de la ruta de coste mínimo de Q a T.',
         'fields':{'camino':'string_list','coste_total':'number'},'expected':{'camino':['Q','S','R','T'],'coste_total':7}},
        {'id':'CTRL-02','prompt':'Un artículo cuesta 200 unidades. Se descuenta primero un 15 % y después un 20 % del precio rebajado. Sin impuestos. Devuelve JSON con precio_final (número) y descuento_total_porcentaje (número porcentual de 0 a 100).',
         'fields':{'precio_final':'number','descuento_total_porcentaje':'number'},'expected':{'precio_final':136,'descuento_total_porcentaje':32}},
        {'id':'CTRL-03','prompt':'Una bolsa contiene cuatro bolas rojas y dos azules. Se extraen dos sin reposición. Todas las bolas son equiprobables. Devuelve JSON con probabilidad_dos_rojas y probabilidad_colores_distintos, como números decimales entre 0 y 1, con al menos nueve cifras decimales si no son exactos.',
         'fields':{'probabilidad_dos_rojas':'number','probabilidad_colores_distintos':'number'},'expected':{'probabilidad_dos_rojas':.4,'probabilidad_colores_distintos':8/15}},
        {'id':'CTRL-04','prompt':'En A es jueves a las 23:40. B lleva tres horas y veinte minutos de adelanto, sin cambios estacionales. Devuelve JSON con dia_en_b (nombre del día en minúsculas, texto) y hora_en_b (texto de reloj HH:MM, con dos cifras por componente).',
         'fields':{'dia_en_b':'string','hora_en_b':'string'},'expected':{'dia_en_b':'viernes','hora_en_b':'03:00'}},
        {'id':'CTRL-05','prompt':'Un viaje tiene dos trayectos de 18 km cada uno, el primero a 6 km/h y el segundo a 3 km/h, sin pausas. Devuelve JSON con tiempo_horas (número total de horas) y velocidad_media_kmh (número, distancia total dividida por tiempo total).',
         'fields':{'tiempo_horas':'number','velocidad_media_kmh':'number'},'expected':{'tiempo_horas':9,'velocidad_media_kmh':4}},
        {'id':'CTRL-06','prompt':'Hay treinta personas: dieciocho van a arte, catorce a música y seis a ambas actividades. Devuelve JSON con solo_arte, solo_musica y ninguna, como números enteros.',
         'fields':{'solo_arte':'integer','solo_musica':'integer','ninguna':'integer'},'expected':{'solo_arte':12,'solo_musica':8,'ninguna':4}}]


def prepare(folder):
    folder=Path(folder)
    protocol=cfg.load_protocol()
    source=json.loads((ROOT/'data/experiment/p1_prepared/p1.cases.json').read_text())['cases']
    fields={
        'P1-R01':{'camino':'string_list','coste_total':'number'},
        'P1-R06':{'precio_final':'number','descuento_total_porcentaje':'number'},
        'P1-R13':{'probabilidad_dos_rojas':'number','probabilidad_colores_distintos':'number'},
        'P1-R17':{'dia_en_b':'string','hora_en_b':'string'}}
    cases=[{'id':c['id'].replace('P1','DEV'),'prompt':c['prompt'],
            'fields':fields[c['id']],'expected':c['expected_json'],'group':'development'}
           for c in source if c['id'] in fields]
    cases += [{**c,'group':'control'} for c in controls()]
    # All packets and criteria are fixed before the first diagnostic generation.
    rows=[]
    for i,case in enumerate(cases):
        policies=['typed','self_check'] if case['group']=='development' else ['raw','typed','self_check']
        for policy in policies:
            models=protocol['generators'] if i%2==0 else list(reversed(protocol['generators']))
            for model in models:
                payload=make_payload(case,policy,model['name'],protocol['generation'])
                rows.append({'assignment_id':case['id']+'-'+policy+'-'+model['slot'],
                    'case_id':case['id'],'generator_slot':model['slot'],
                    'expected_model_digest':model['digest'],'payload':payload})
    folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'cases.json',cases)
    (folder/'assignments.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows))
    plan={'version':'json-diagnostic-v1','created_at':capture.now(),'purpose':'Exploratory development diagnostic, not formal P1/P2/P3 or human validation.',
        'selection':'Four known P1 failures: graph, discounts, probability and symbolic time. Not random.',
        'new_controls':'Six constructed controls with related mechanisms; no claim of semantic or external independence.',
        'planned_inferences':52,'formal_P1_P2_P3_calls':0,'remote_calls':0,
        'max_attempts_per_assignment':1,'protocol_sha256':cfg.sha(cfg.CONFIG),
        'baseline_journal_sha256':cfg.sha(ROOT/'data/experiment/p1_prepared/capture-journal.jsonl'),
        'source_sha256':{p:cfg.sha(ROOT/p) for p in ('structured.py','evaluation/experiment/diagnose.py')},
        'artifact_sha256':{p.name:cfg.sha(p) for p in folder.iterdir()},
        'decision_rule':'Prefer self_check only with >=9/12 control matches and at least 2 more than typed; else typed if >=9/12; else no candidate. Any candidate is provisional, never an automatic production or P3 freeze.',
        'limitations':['Policies change schema and instructions together; no single-factor causal attribution.',
            '52 extra generations are separate from the 430-core plan.',
            'An LLM self-check is not independent or deterministic verification.',
            'The old baseline and the 200 P1 responses remain unchanged.']}
    capture.write_new(folder/'plan.json',plan)
    return plan


def make_payload(case,policy,model,generation):
    if policy=='raw':
        return {'model':model,'prompt':case['prompt'],'format':'json','stream':False,
                'keep_alive':generation['keep_alive'],'options':dict(generation['options'])}
    return build_payload(model,case['prompt'],OutputContract(fields=case['fields']),policy,
                         options=generation['options'],keep_alive=generation['keep_alive'])


def decision(counts):
    if counts['self_check']>=9 and counts['self_check']>=counts['typed']+2:return 'self_check'
    if counts['typed']>=9:return 'typed'
    return None


def analyze(folder):
    folder=Path(folder);cases={c['id']:c for c in json.loads((folder/'cases.json').read_text())}
    rows=capture.read_lines(folder/'assignments.jsonl');events=capture.read_lines(folder/'capture-journal.jsonl')
    todo=capture.pending(rows,events)
    if todo:raise ValueError('Diagnostic unfinished; no policy selection.')
    rows={r['assignment_id']:r for r in rows};scored=[]
    for event in events:
        if event['event']!='result':continue
        row=rows[event['assignment_id']];case=cases[row['case_id']]
        policy=row['assignment_id'].rsplit('-',1)[0][len(case['id'])+1:]
        result=event['result'];answer=None;error=None;check=None
        try:
            if result['status']!='completed':raise VerificationError('generation_not_completed')
            parsed=parse_answer(result['response'],OutputContract(fields=case['fields']),
                                'typed' if policy=='raw' else policy)
            answer=parsed['answer']
            check=reference_check(json.dumps(answer,ensure_ascii=False),case['expected'])
        except (ValueError,TypeError) as e:error=str(e)
        scored.append({'assignment_id':event['assignment_id'],'group':case['group'],
            'policy':policy,'generator_slot':row['generator_slot'],
            'contract_valid':answer is not None,'error':error,
            'full_reference_match':bool(check and check['all_reference_values_match']),
            'reference_check':check,'wall_seconds':result['wall_seconds'],
            'independently_verified':False})
    counts={p:sum(r['full_reference_match'] for r in scored if r['group']=='control' and r['policy']==p)
            for p in ['raw','typed','self_check']}
    candidate=decision(counts)
    return {'version':'json-diagnostic-result-v1','created_at':capture.now(),
        'inferences':len(scored),'plan_sha256':cfg.sha(folder/'plan.json'),
        'journal_sha256':cfg.sha(folder/'capture-journal.jsonl'),
        'control_reference_matches':counts,'control_assignments_per_policy':12,
        'development_reference_matches':{p:sum(r['full_reference_match'] for r in scored if r['group']=='development' and r['policy']==p) for p in ('typed','self_check')},
        'development_assignments_per_policy':8,'provisional_candidate':candidate,
        'production_policy_changed':False,'baseline_unchanged':True,'human_reviews':0,
        'formal_P1_P2_P3_inferences':0,'rows':scored}


def execute(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text());protocol=cfg.load_protocol()
    if plan['protocol_sha256']!=cfg.sha(cfg.CONFIG):raise ValueError('Protocol changed.')
    for name,digest in plan['source_sha256'].items():
        if cfg.sha(ROOT/name)!=digest:raise ValueError('Diagnostic source changed.')
    for name,digest in plan['artifact_sha256'].items():
        if cfg.sha(folder/name)!=digest:raise ValueError('Diagnostic material changed.')
    if cfg.sha(ROOT/'data/experiment/p1_prepared/capture-journal.jsonl')!=plan['baseline_journal_sha256']:
        raise ValueError('Original P1 changed.')
    if (folder/'capture-journal.jsonl').exists():raise ValueError('No automatic replay of diagnostic.')
    rows=capture.read_lines(folder/'assignments.jsonl');assert len(rows)==52
    with capture.capture_lock():
        capture.write_new(folder/'start.json',{'created_at':capture.now(),'environment':capture.environment()})
        capture.run_rows(folder,protocol,rows)
    result=analyze(folder);capture.write_new(folder/'result.json',result)
    return {k:v for k,v in result.items() if k!='rows'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    p.add_argument('--execute',action='store_true');a=p.parse_args()
    print(json.dumps(execute(a.folder) if a.execute else prepare(a.folder),ensure_ascii=False,indent=2))
