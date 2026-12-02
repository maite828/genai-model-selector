"""Recognise explicit unscored abstentions without inventing a clarity grade.

This amendment is registered after the twelve controls, before any P2 open grade.
Original judge replies, strict assessments and numerical categories stay intact.
"""
import argparse
import asyncio
import copy
import json
from pathlib import Path
from unittest.mock import patch
from pydantic import ValidationError
from evaluation.experiment import p2_quality as base, capture, configuration as cfg, grade_records

VERSION='P2-null-abstention-v1'
STRICT=base.quote_evidence.assess
NAME='abstention-amendment.json'


def assess(text,row):
    strict=STRICT(text,row)
    raw=strict.get('source_verdict')
    # Only an explicit, empty, unscored abstention may use a null clarity field.
    if not isinstance(raw,dict) or raw.get('r') not in ('conflict','missing') or raw.get('cl','absent') is not None:
        return strict
    if any(raw.get(k)!=[] for k in ('errors','anchors','checks')):return strict
    probe=copy.deepcopy(raw);probe['cl']=0
    try:grade_records.Rating.model_validate(probe)
    except ValidationError:return strict
    if raw['id']!=row['id'] or not raw['why'].get('ref','').strip():return strict
    value=grade_records.unrated(copy.deepcopy(raw),'reference_unusable')
    value['verdict']={'uncertain':True,'critical_error':None,'reference_state':raw['r'],
                     'reference_reason':raw['why']['ref']}
    value['derived_evidence']={'reference_state':raw['r'],'reference_points':row['packet']['reference']['expected_points']}
    value['schema_amendment']=VERSION
    value['strict_eligibility_issues']=strict['eligibility_issues']
    # probe is only a schema check. Its placeholder never becomes a grade.
    assert value['scores'] is None and value['Q_IA'] is None
    return value


def control_summary(folder):
    folder=Path(folder);rows=json.loads((folder/'controls.json').read_text());byid={r['id']:r for r in rows}
    entries={r['key']:r['id'] for r in json.loads((folder/'payloads.json').read_text())['CONTROL']}
    events=capture.read_lines(folder/'control-journal.jsonl')
    if base.grade_open.pending([{'blind_id':key} for key in entries],events):raise ValueError('Controls incomplete.')
    results={}
    for event in events:
        if event['event']!='result':continue
        r=event['result'];key=entries[event['blind_id']]
        if r['status']!=200 or not r['integrity_ok'] or r['outcome_unknown']:raise ValueError('Control transport/identity failure.')
        results[key]=assess(r['response'],byid[key])
    return base.mistral_quality.control_summary(rows,results)


def prepare(folder=base.FOLDER):
    folder=Path(folder);base.load(folder)
    if capture.read_lines(folder/'p2-journal.jsonl'):raise ValueError('Must register before any P2 grading.')
    result=control_summary(folder)
    if not result['passed']:raise ValueError('Controls still fail; no P2 grading.')
    files=['plan.json','control-journal.jsonl','provider-replies.jsonl']
    value={'version':VERSION,'created_at':capture.now(),'source_sha256':cfg.sha(__file__),
        'prior_artifact_sha256':{n:cfg.sha(folder/n) for n in files},
        'strict_control_summary':base.gate(folder),'amended_control_summary':result,
        'rule':'An explicit conflict/missing with empty errors, anchors and checks, null clarity, valid remaining schema and nonempty reference reason is an unscored abstention. No numeric value is assigned.',
        'scope':'Same parser for all twelve controls and all thirty future P2 open grades.',
        'new_control_calls':0,'raw_replies_changed':False,'rubric_weights_changed':False,
        'limitations':['Schema accommodation follows the observed CONTROL-011 formatting failure; it is disclosed rather than an independent preregistered validation.']}
    capture.write_new(folder/NAME,value);return value


def load(folder=base.FOLDER):
    folder=Path(folder);base.load(folder);v=json.loads((folder/NAME).read_text())
    if v['version']!=VERSION or cfg.sha(__file__)!=v['source_sha256']:raise ValueError('Amendment source changed.')
    # Provider replies are append-only after the amendment; bind the original byte prefix.
    for name,h in v['prior_artifact_sha256'].items():
        if name=='provider-replies.jsonl':
            lines=(folder/name).read_bytes().splitlines(keepends=True)
            if len(lines)<12:raise ValueError('Control provider replies missing.')
            import hashlib
            actual=hashlib.sha256(b''.join(lines[:12])).hexdigest()
        else:actual=cfg.sha(folder/name)
        if actual!=h:raise ValueError('Prior control artifact changed.')
    return v


def gate(folder=base.FOLDER):
    load(folder);return control_summary(folder)


async def run(folder=base.FOLDER):
    load(folder)
    if not gate(folder)['passed']:raise ValueError('Control gate failed.')
    with patch.object(base,'gate',gate),patch.object(base.quote_evidence,'assess',assess):
        return await base.run(folder,phase='P2')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','open','gate']);a=p.parse_args()
    r=prepare() if a.action=='prepare' else gate() if a.action=='gate' else asyncio.run(run())
    print(json.dumps(r,ensure_ascii=False))
