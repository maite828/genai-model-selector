"""Export explicitly attributed AI proposals without modifying human score sheets."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import html
import json
from pathlib import Path
import re
import zipfile


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def esc(text):return html.escape(str(text))
def words(text):return len([w for w in text.split() if not re.fullmatch(r'(?:[-*•]|\d+[.)])',w)])


def score(annotation):
    c,cl=annotation['correction'],annotation['clarity']
    if type(c) is not int or type(cl) is not int or not 0<=c<=3 or not 0<=cl<=3:raise ValueError('Invalid ordinal score.')
    anchors,checks=annotation['anchors'],annotation['format_checks']
    if len(anchors)!=3 or len(checks)!=2 or not all(v in (0,1) for v in anchors+checks):raise ValueError('Invalid anchors or format checks.')
    coverage=sum(anchors);passed=sum(checks)
    instructions=3 if passed==len(checks) else 0 if passed==0 else 1 if passed<len(checks)/2 else 2
    if not annotation['evidence'].strip():raise ValueError('Every proposal needs evidence.')
    numerator=10*c+5*coverage+3*instructions+2*cl
    return {'correccion_0_3':c,'cobertura_0_3':coverage,'instrucciones_0_3':instructions,'claridad_0_3':cl,
            'Q_numerador':numerator,'Q_denominador':60,'Q_propuesta':str(Decimal(numerator)/Decimal(60))}


def build(out,destination,reviewer='Maite'):
    if reviewer not in ('Maite','Arturo'):raise ValueError('Unsupported reviewer destination.')
    suffix=reviewer.lower()
    capture=json.loads((out/'capture_manifest.json').read_text())
    packet=out/capture['latest_review_snapshot']/('evaluacion_'+reviewer)
    responses=json.loads((packet/'respuestas_anonimas.json').read_text())
    cases={c['id']:c for c in json.loads((out/'snapshot_material/cases.json').read_text())['cases']}
    annotations_path=out/('RESTRINGIDO_'+reviewer+'_IA_annotations.json')
    annotations=json.loads(annotations_path.read_text())
    if annotations.get('human_validated') is not False:raise ValueError('Must be explicitly unvalidated AI assistance.')
    grades=annotations['annotations']
    available={r['response_id'] for r in responses if r['response'] is not None}
    if set(grades)!=available:raise ValueError('Annotations must cover exactly the available responses.')
    checked_path=sorted(out.glob('RESTRINGIDO_code_checks_*.json'))[-1]
    code_report=json.loads(checked_path.read_text())
    code={r['response_id']:r for r in code_report['results']}
    original_paths=[out/capture['latest_review_snapshot']/('evaluacion_'+person)/'puntuaciones.csv' for person in ('Maite','Arturo')]
    preserved={str(p):sha(p) for p in original_paths}
    destination.mkdir(parents=True,exist_ok=False)
    rows=[];details=[];priority=[]
    for response in responses:
        rid=response['response_id'];case=cases[response['case_id']]
        row={'run_id':out.name,'evaluador':'IA_asistencia_'+reviewer,'evaluador_destino':reviewer,'origen':'IA',
             'validacion_'+suffix:'pendiente','response_id':rid,'case_id':case['id'],'estado':response['status'],
             'truncada':response['truncated'],'decision_'+suffix:'','observaciones_'+suffix:''}
        if rid not in grades:
            row.update({'validacion_'+suffix:'pendiente_captura','evidencia':'Sin respuesta: no se asigna puntuacion ni cero.'})
            rows.append(row);continue
        annotation=grades[rid];row.update(score(annotation))
        indices=annotation['critical_indices']
        if len(set(indices))!=len(indices) or any(type(i) is not int or not 0<=i<len(case['critical_errors']) for i in indices):
            raise ValueError('A critical error must use a predeclared criterion.')
        if case['task']=='code':
            test=code[rid]
            if (annotation['code_passed'],annotation['code_total'])!=(test['passed'],test['total']):raise ValueError('Code evidence mismatch.')
            row.update(pruebas_codigo_superadas=test['passed'],pruebas_codigo_total=test['total'])
        row.update(errores_criticos=len(indices),evidencia=annotation['evidence'],revision_prioritaria=annotation['priority'],
                   palabras_respuesta=words(response['response']))
        rows.append(row)
        if annotation['priority']:priority.append(rid)
        dims=' · '.join(f'{name}: {row[key]}' for name,key in [('Corrección','correccion_0_3'),('Cobertura','cobertura_0_3'),('Instrucciones','instrucciones_0_3'),('Claridad','claridad_0_3')])
        reference=''.join('<li>'+esc(p)+'</li>' for p in case['expected_points'])
        critical='; '.join(case['critical_errors'][i] for i in indices) or 'Ninguno de la lista predefinida acreditado. Esto no equivale a ausencia de otros errores.'
        details.append(f'<details {"open" if annotation["priority"] else ""}><summary>{esc(rid)} · {esc(case["id"])} · Q propuesta {float(row["Q_propuesta"]):.3f}'+(' · REVISAR CON ATENCIÓN' if annotation['priority'] else '')+'</summary>'
            f'<p><b>{esc(dims)}</b></p><p>{esc(annotation["evidence"])}</p><p><b>Errores críticos enumerados:</b> {esc(critical)}</p>'
            f'<h3>Enunciado</h3><p>{esc(case["prompt"])}</p><h3>Respuesta original</h3><pre>{esc(response["response"])}</pre>'
            f'<h3>Tres anclajes de cobertura</h3><ul>{reference}</ul><p>Cubiertos según propuesta IA: {esc(annotation["anchors"])}. Comprobaciones de formato: {esc(annotation["format_checks"])}.</p></details>')
    fields=['run_id','evaluador','evaluador_destino','origen','validacion_'+suffix,'response_id','case_id','estado','truncada',
            'correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3','Q_propuesta','Q_numerador','Q_denominador',
            'errores_criticos','evidencia','pruebas_codigo_superadas','pruebas_codigo_total','palabras_respuesta',
            'revision_prioritaria','decision_'+suffix,'observaciones_'+suffix]
    with (destination/('PROPUESTAS_IA_para_'+reviewer+'.csv')).open('w',newline='',encoding='utf-8-sig') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    report={'created_at':datetime.now(timezone.utc).isoformat(),'origin':'AI-assisted proposals for '+reviewer+'; not completed human evaluation',
            'reviewer_destination':reviewer,'review_provenance':annotations.get('provenance',{'type':'Initial AI assistance; human validation pending.'}),
            'human_ratings_completed':0,'AI_proposals':len(available),'pending_capture':len(responses)-len(available),
            'priority_response_ids':priority,'critical_flags_proposed':sum(r.get('errores_criticos',0) for r in rows),
            'code_responses_checked':len(code),'code_fixtures_passed':sum(r['passed'] for r in code.values()),
            'code_fixtures_total':sum(r['total'] for r in code.values()),
            'code_all_fixtures_and_identity_checks_passed':sum(r['passed']==r['total'] and r['contract_ok'] for r in code.values()),
            'source_hashes':{'anonymous_responses':sha(packet/'respuestas_anonimas.json'),'rubric':sha(out/'snapshot_material/RUBRIC.md'),
                             'annotations':sha(annotations_path),'code_report':sha(checked_path),'review_exporter':sha(Path(__file__))},
            'limits':[reviewer+' must validate/correct every proposal; AI assistance must be declared in the methodology.',
                      'Not an independent human review and not adjudicated consensus.',
                      'No model identification or overall model ranking is emitted.',
                      'Critical flags use only the initial list; some central errors are not literally covered by that list.',
                      'Five cases per family are exploratory; six captures remain pending.'], 'proposals':rows}
    (destination/'revision_asistida_IA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    import shutil
    shutil.copyfile(annotations_path,destination/'ANOTACIONES_IA_SIN_VALIDAR.json')
    shutil.copyfile(out/'snapshot_material/cases.json',destination/'CASOS_REFERENCIA.json')
    shutil.copyfile(out/'snapshot_material/RUBRIC.md',destination/'RUBRICA_ORIGINAL.md')
    shutil.copyfile(packet/'respuestas_anonimas.json',destination/'respuestas_anonimas.json')
    # The original CSV is copied byte-for-byte; it remains an unfilled human sheet.
    shutil.copyfile(packet/'puntuaciones.csv',destination/'FICHA_HUMANA_ORIGINAL_SIN_MODIFICAR.csv')
    (destination/'pruebas_codigo_aisladas.json').write_text(json.dumps(code_report,ensure_ascii=False,indent=2)+'\n')
    table=''.join('<tr>'+''.join('<td>'+esc(r.get(k,''))+'</td>' for k in ['response_id','case_id','estado','correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3'])+'</tr>' for r in rows)
    body=f'''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>{reviewer} · Propuesta de revisión asistida de P1</title><style>body{{font:17px/1.55 system-ui;max-width:1050px;margin:40px auto;padding:0 24px;color:#18332c}}h1,h2{{line-height:1.2}}.notice{{padding:20px;background:#fff3d6;border-left:5px solid #b37a00}}details{{margin:18px 0;padding:16px;background:#f3f7f5;border:1px solid #c8d8d0;border-radius:8px}}summary{{cursor:pointer;font-weight:650}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:white;padding:18px;border:1px solid #dce5df}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{padding:8px;border-bottom:1px solid #ddd;text-align:left}}@media print{{body{{font-size:11pt}}details{{break-inside:avoid}}}}</style>
<h1>{reviewer} · Revisión asistida del primer lote</h1><p>27 de noviembre de 2026 · {len(available)} respuestas disponibles de 75 previstas.</p>
<div class="notice"><b>Son propuestas de IA para tu validación.</b> No son notas humanas terminadas ni consenso entre Maite y Arturo. Las {len(responses)-len(available)} respuestas pendientes siguen sin nota. Ambas fichas humanas originales permanecen sin cambios.</div>
<p><b>Procedencia de la revisión:</b> {esc(annotations.get('provenance',{}).get('description','Asistencia de IA pendiente de validación humana.'))}</p>
<h2>Cómo resolver tu revisión</h2><ol><li>Revisa los {len(priority)} casos destacados y después las demás propuestas. Contrasta enunciado, respuesta y rúbrica.</li><li>En PROPUESTAS_IA_para_{reviewer}.csv registra tu decisión y observaciones; corrige las notas con las que no estés de acuerdo. No marques validado algo que no hayas revisado.</li><li>La exportación humana y el contraste entre integrantes se harán después de la validación, dejando declarada la ayuda de IA.</li></ol>
<p>Se probaron {report['code_responses_checked']} funciones en Docker, sin red ni carpetas personales: <b>{report['code_fixtures_passed']}/{report['code_fixtures_total']}</b> pruebas originales superadas. {report['code_all_fixtures_and_identity_checks_passed']} respuestas pasan todas las comprobaciones realizadas, incluida la no modificación y el resultado nuevo cuando se pidió. No se añadieron entradas de prueba a posteriori.</p>
<p>Q propuesta = (10×corrección + 5×cobertura + 3×instrucciones + 2×claridad)/60. El CSV conserva numerador y denominador exactos. No se ha cargado calidad en el selector.</p>
<p><b>Límites:</b> los criterios críticos originales no cubren literalmente todos los errores centrales observados. No se amplían retroactivamente. Los recuentos de palabras aplican separación por espacios, excluyendo marcadores de lista aislados; los casos de interpretación dudosa necesitan tu criterio. Esta revisión no identifica modelos ni presenta un ranking.</p>
<h2>Respuestas y propuestas</h2>{''.join(details)}<h2>Índice completo, incluidas pendientes</h2><table><thead><tr><th>Respuesta</th><th>Caso</th><th>Estado</th><th>C</th><th>Cob</th><th>I</th><th>Cl</th></tr></thead><tbody>{table}</tbody></table></html>'''
    (destination/('INFORME_'+reviewer.upper()+'_IA.html')).write_text(body,encoding='utf-8')
    if any(sha(Path(p))!=before for p,before in preserved.items()):raise RuntimeError('An original human sheet changed.')
    archive=destination.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as stream:
        for p in destination.iterdir():stream.write(p,p.name)
    return archive,report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Exportar propuestas IA claramente atribuidas, sin rellenar fichas humanas')
    parser.add_argument('prepared',type=Path);parser.add_argument('destination',type=Path)
    parser.add_argument('--reviewer',choices=('Maite','Arturo'),default='Maite')
    args=parser.parse_args();target,report=build(args.prepared.resolve(),args.destination.resolve(),args.reviewer)
    print(json.dumps({'archive':str(target),'AI_proposals':report['AI_proposals'],'pending_capture':report['pending_capture'],
                     'human_ratings_completed':0,'code_fixtures':str(report['code_fixtures_passed'])+'/'+str(report['code_fixtures_total'])},ensure_ascii=False))
