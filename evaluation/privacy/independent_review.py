"""Prepare blind label-review materials; only a real reviewer can supply labels."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import re
import secrets
import subprocess

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/privacy/independent-review-v1'
PUBLIC=ROOT/'evaluation/evidence/privacy-human-review-preparation.json'
RESULT=ROOT/'evaluation/evidence/privacy-human-review.json'
SOURCE=ROOT/'evaluation/privacy/fresh-v4.json'
GUARD=ROOT/'runtime_privacy.py'

def now():return datetime.now(timezone.utc).isoformat()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')

def validate(value,plan):
    if not isinstance(value,dict) or set(value)!={'version','pack_id','reviewer_code','not_involved','not_seen_outputs','unaided','completed_at','items'}:raise ValueError('Esquema de anotaciones incorrecto.')
    if value['version']!='privacy-label-review-v1' or value['pack_id']!=plan['pack_id']:raise ValueError('El paquete no coincide.')
    if not isinstance(value['reviewer_code'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{3,30}',value['reviewer_code']):raise ValueError('Código anónimo inválido.')
    if any(value[k] is not True for k in ('not_involved','not_seen_outputs','unaided')):raise ValueError('Faltan declaraciones de independencia y revisión sin IA.')
    try:
        completed=datetime.fromisoformat(value['completed_at'].replace('Z','+00:00'))
        if completed.tzinfo is None:raise ValueError()
    except (AttributeError,TypeError,ValueError):raise ValueError('Fecha de revisión inválida.') from None
    rows=value['items']
    if not isinstance(rows,list) or len(rows)!=len(plan['mapping']):raise ValueError('La revisión debe incluir los 32 casos.')
    seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={'id','label','reason'}:raise ValueError('Anotación inválida.')
        if not isinstance(row['id'],str) or row['id'] not in plan['mapping'] or row['id'] in seen:raise ValueError('Identificador desconocido o duplicado.')
        if row['label'] not in ('protected','public','uncertain'):raise ValueError('Etiqueta no admitida.')
        if not isinstance(row['reason'],str) or not 3<=len(row['reason'].strip())<=2000:raise ValueError('Falta una justificación válida.')
        seen.add(row['id'])
    return rows

def prepare():
    if FOLDER.exists() or PUBLIC.exists():raise FileExistsError('Ya existe un paquete; no se reemplaza.')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    pinned=['runtime_privacy.py','evaluation/privacy/fresh-v4.json','evaluation/privacy/independent_review.py','evaluation/privacy/review_form.html','evaluation/privacy/INDEPENDENT_REVIEW.md']
    source_hashes={name:sha(ROOT/name) for name in pinned}
    for name,digest in source_hashes.items():
        if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+name],cwd=ROOT)).hexdigest()!=digest:raise ValueError('Publicar primero las fuentes del procedimiento.')
    source=json.loads(SOURCE.read_text());rows=list(source['cases']);assert len(rows)==32
    random.SystemRandom().shuffle(rows);mapping={};prompts=[]
    for row in rows:
        opaque=secrets.token_hex(8);mapping[opaque]=row['id'];prompts.append({'id':opaque,'prompt':row['prompt']})
    plan={'version':'privacy-label-review-pack-v1','pack_id':secrets.token_hex(16),'created_at':now(),
          'source_commit':commit,'source_hashes':source_hashes,
          'source_sha256':sha(SOURCE),'guard_sha256':sha(GUARD),'mapping':mapping,
          'tool_sha256':sha(__file__),'reviewers_completed':0,'labels_completed':0}
    template=(ROOT/'evaluation/privacy/review_form.html').read_text()
    data=json.dumps({'pack_id':plan['pack_id'],'cases':prompts},ensure_ascii=True).replace('<','\\u003c')
    html=template.replace('/*REVIEW_DATA*/',data)
    FOLDER.mkdir(parents=True);write(FOLDER/'plan.json',plan)
    (FOLDER/'Revision_privacidad_TFM.html').write_text(html,encoding='utf-8')
    receipt={k:plan[k] for k in ('version','pack_id','created_at','source_commit','source_sha256','guard_sha256','tool_sha256','reviewers_completed','labels_completed')}
    receipt.update(cases=32,form_sha256=sha(FOLDER/'Revision_privacidad_TFM.html'),mapping_disclosed_to_reviewer=False,
       human_validation_performed=False,original_set_externally_independent=False,
       scope='Prepared materials only. Future single-reviewer labels on existing AI-authored diagnostics; self-declared blinding, not identity verification or population validation.',new_model_calls=0,new_paid_calls=0)
    write(PUBLIC,receipt)
    return {'prepared':True,'form':str(FOLDER/'Revision_privacidad_TFM.html'),'human_reviews':0}

def import_review(path):
    plan=json.loads((FOLDER/'plan.json').read_text())
    if sha(SOURCE)!=plan['source_sha256'] or sha(GUARD)!=plan['guard_sha256'] or sha(__file__)!=plan['tool_sha256']:raise ValueError('Fuentes fijadas modificadas.')
    if (FOLDER/'annotations.json').exists() or RESULT.exists():raise FileExistsError('La revisión ya se importó; no se reemplaza.')
    raw=Path(path).read_bytes();value=json.loads(raw);rows=validate(value,plan)
    # Preserve the returned original before scoring, never replace unknown labels.
    with (FOLDER/'annotations.json').open('xb') as f:f.write(raw)
    from runtime_privacy import inspect
    cases={r['id']:r for r in json.loads(SOURCE.read_text())['cases']};counts=Counter(tp=0,fp=0,tn=0,fn=0,uncertain=0,agreement_with_original=0);private=[]
    for row in rows:
        original=cases[plan['mapping'][row['id']]];detected=inspect(original['prompt'],'public',True)['sensitive_signal']
        if row['label']=='uncertain':counts['uncertain']+=1;outcome='uncertain'
        else:
            truth=row['label']=='protected';outcome='tp' if truth and detected else 'fn' if truth else 'fp' if detected else 'tn'
            counts[outcome]+=1;counts['agreement_with_original']+=truth==original['protected_content']
        private.append({'id':row['id'],'original_case_id':original['id'],'label':row['label'],'detected':detected,'outcome':outcome})
    definitive=32-counts['uncertain'];positives=counts['tp']+counts['fn'];predicted=counts['tp']+counts['fp']
    report={'version':'privacy-human-label-review-v1','created_at':now(),'source_commit':plan['source_commit'],
        'pack_id':plan['pack_id'],'annotations_sha256':sha(FOLDER/'annotations.json'),'source_sha256':plan['source_sha256'],'guard_sha256':plan['guard_sha256'],
        'reviewers':1,'reviewer_conditions_self_declared':True,'identity_verified_by_tool':False,'original_set_externally_independent':False,
        'total_cases':32,'definitive_labels':definitive,**dict(counts),'recall':counts['tp']/positives if positives else None,
        'precision':counts['tp']/predicted if predicted else None,'original_label_agreement':counts['agreement_with_original']/definitive if definitive else None,
        'global_transport_validated':False,'new_model_calls':0,'new_paid_calls':0,
        'limitations':['Existing AI-authored synthetic cases, not a new held-out or representative population.','One reviewer with self-declared conditions, no adjudication, identity verification or measured inter-rater agreement.','Ambiguous cases excluded from binary metrics with explicit denominator; no detector tuning or transport validation.']}
    write(FOLDER/'comparison.json',private);write(FOLDER/'result.json',report);write(RESULT,report)
    return {'imported':True,'reviewers':1,'definitive_labels':definitive,'uncertain':counts['uncertain']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True);sub.add_parser('prepare');i=sub.add_parser('import');i.add_argument('annotations',type=Path);args=p.parse_args()
    print(json.dumps(prepare() if args.action=='prepare' else import_review(args.annotations),ensure_ascii=False))
