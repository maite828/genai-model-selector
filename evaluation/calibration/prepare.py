"""Prepare P1 materials and blank independent review packets. No model calls."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import secrets
import shutil
import subprocess
from uuid import uuid4

MATERIAL = Path(__file__).resolve().parent
ROOT = MATERIAL.parents[1]
FAMILIES = {'knowledge':'K', 'reasoning':'R', 'code':'C', 'summary':'S', 'writing':'W'}
MODELS = {'local-small':'llama3.2:latest', 'local-large':'qwen2.5:latest', 'groq-free':'openai/gpt-oss-120b'}
FIELDS = ['run_id','evaluador','response_id','case_id','estado','truncada',
          'correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3',
          'errores_criticos','evidencia','pruebas_codigo_superadas','pruebas_codigo_total']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(data, pilot=None):
    if data.get('split') != 'P1_characterization_seed' or data.get('protocol_status') != 'exploratory_draft':
        raise ValueError('Only the exploratory P1 seed is accepted; P2/P3 are not executable here.')
    cases = data['cases']
    if len(cases) != 25 or Counter(c['task'] for c in cases) != {task:5 for task in FAMILIES}:
        raise ValueError('Expected 25 cases: five per family.')
    for field in ('id','prompt','semantic_group'):
        if len({c[field] for c in cases}) != len(cases):
            raise ValueError('Duplicate identifier, prompt or semantic group.')
    ids = {f'P1-{prefix}{i:02}' for prefix in FAMILIES.values() for i in range(1,6)}
    if {c['id'] for c in cases} != ids:
        raise ValueError('Unexpected case identifiers.')
    pilot_prompts = {c['prompt'].strip() for c in (pilot or {}).get('cases',[])}
    for case in cases:
        if not case['id'].startswith('P1-'+FAMILIES[case['task']]):
            raise ValueError('Identifier and family disagree.')
        if not case['prompt'].strip() or case['prompt'].strip() in pilot_prompts:
            raise ValueError('Empty prompt or exact reuse of a pilot prompt.')
        if case['privacy'] != 'public' or case['allow_remote'] is not True or case['public_synthetic'] is not True:
            raise ValueError('This shared-model quality set only accepts authorized public synthetic cases.')
        if len(case['prompt'].encode('utf-8')) + 256 > 2048:
            raise ValueError('Prompt exceeds the configured Groq byte precheck.')
        if 'difficulty' in case:
            raise ValueError('Unvalidated difficulty labels are not part of this design.')
        if len(case['expected_points']) != 3:
            raise ValueError('Three explicit content anchors are required.')
        for field in ('expected_points','critical_errors','format_checks'):
            if not case[field] or not all(isinstance(s,str) and s.strip() for s in case[field]):
                raise ValueError('Missing rubric anchors.')
        if case['task'] == 'code':
            spec=case['code_tests']
            if spec['function'] not in case['prompt'] or spec['preserve_inputs'] is not True or len(spec['fixtures']) < 6:
                raise ValueError('Incomplete code contract.')
            if any(not isinstance(f['args'],list) or 'expected' not in f for f in spec['fixtures']):
                raise ValueError('Invalid code fixture.')
    return cases


def render(data):
    lines=['# P1: primera tanda exploratoria (25 casos)', '',
           'Material sintetico preparado con asistencia de IA. Pendiente de revision humana.',
           'Cinco casos por familia; no constituye todavia la caracterizacion completa.',
           'Enviar al modelo exclusivamente el enunciado. Criterios y soluciones son para evaluadores.', '']
    for case in data['cases']:
        lines += [f"## {case['id']} · {case['title']}", '',
                  f"Familia: {case['task']} | Grupo semantico: {case['semantic_group']} | Publico ficticio", '',
                  '### Enunciado', '', case['prompt'], '', '### Tres puntos esperados', '']
        lines += ['- '+p for p in case['expected_points']]
        lines += ['', '### Errores criticos', '']+['- '+p for p in case['critical_errors']]
        lines += ['', '### Comprobaciones de formato', '']+['- '+p for p in case['format_checks']]
        for key in ('expected_json','code_tests'):
            if key in case:
                lines += ['', '### Referencia de correccion (no enviar al modelo)', '',
                          '```json', json.dumps(case[key],ensure_ascii=False,indent=2), '```']
        lines += ['']
    return '\n'.join(lines)


def prepare(destination=None):
    data=json.loads((MATERIAL/'cases.json').read_text(encoding='utf-8'))
    pilot=json.loads((ROOT/'evaluation/pilot/cases.json').read_text(encoding='utf-8'))
    cases=validate(data,pilot)
    (MATERIAL/'CASES.md').write_text(render(data),encoding='utf-8')
    run_id=datetime.now(timezone.utc).strftime('prepared_%Y%m%dT%H%M%SZ_')+uuid4().hex[:8]
    out=Path(destination) if destination else ROOT/'data/calibration'/run_id
    out.mkdir(parents=True,exist_ok=False)
    snapshots=out/'snapshot_material';snapshots.mkdir()
    materials=[p for p in MATERIAL.iterdir() if p.is_file() and p.suffix in ('.json','.md','.py')]
    for source in materials:
        shutil.copyfile(source,snapshots/source.name)
    requests=[{'case_id':c['id'],'prompt':c['prompt'],'task':c['task'],'privacy':'public',
               'allow_remote':True,'expected_format':'json' if 'expected_json' in c else 'text',
               'output_tokens':512} for c in cases]
    with (out/'requests.jsonl').open('w',encoding='utf-8') as stream:
        for item in requests:stream.write(json.dumps(item,ensure_ascii=False)+'\n')
    matrix=[]
    # Rotate the first model by case to expose the proposed order explicitly.
    # A future runner must record the actual order and timings; this is only a plan.
    names=list(MODELS)
    for index,case in enumerate(cases):
        for offset in range(3):
            model=names[(index+offset)%3]
            matrix.append({'response_id':'R-'+uuid4().hex[:12],'case_id':case['id'],
                           'model_id':model,'requested_model':MODELS[model],'state':'not_executed'})
    (out/'RESTRINGIDO_execution_plan.json').write_text(json.dumps(matrix,indent=2)+'\n')
    for reviewer in ('Maite','Arturo'):
        folder=out/('evaluacion_'+reviewer);folder.mkdir()
        shutil.copyfile(MATERIAL/'RUBRIC.md',folder/'RUBRIC.md')
        order=list(matrix);secrets.SystemRandom().shuffle(order)
        with (folder/'puntuaciones.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader()
            for item in order:
                writer.writerow({'run_id':out.name,'evaluador':reviewer,'response_id':item['response_id'],
                                 'case_id':item['case_id'],'estado':'not_executed'})
        (folder/'LEER_PRIMERO.md').write_text(
            '# Plantilla de revision, aun sin respuestas\n\n'
            '75 filas previstas; las puntuaciones vacias son pendientes, nunca cero.\n'
            'No empezar a puntuar hasta recibir el paquete de respuestas anonimizadas.\n'
            'Las dos personas deben evaluar los mismos identificadores de respuesta.\n'
            'No consultar el plan restringido, modelo, tiempos ni notas de la otra persona.\n',encoding='utf-8')
    sources={p.name:sha(p) for p in materials}
    manifest={'prepared_at':datetime.now(timezone.utc).isoformat(),'state':'prepared_not_executed',
              'dataset_version':data['version'],'split':data['split'],'cases':25,'planned_responses':75,
              'captured_responses':0,'human_ratings_completed':0,'source_sha256':sources,
              'git_base_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
              'git_working_tree_modified':bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True)),
              'planned_models':MODELS,'groq_daily_attempt_limit':20,'minimum_groq_utc_days':2,
              'network_calls':0,'final_test_opened':False,'final_test_cases_authored':False,
              'limitations':['Five cases per family are exploratory; target remains twenty.',
                             'P2/P3 reserved, not authored or opened.',
                             'Semantic separation needs human review; exact-match validation is insufficient.',
                             'This preparation utility does not execute the matrix or generated code.']}
    (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Preparar P1 sin inferencias ni llamadas API')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    print(prepare(args.output))
