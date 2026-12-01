"""Recover literal evidence spans across paired Markdown bold delimiters only.

Derived analysis of the entire frozen v4 pass, never a provider retry. The raw
judge reply and generator answer remain unchanged. Ambiguous or fabricated
quotes stay ineligible; no score/category is supplied by this preprocessor.
"""
import copy
import json
import re
from pathlib import Path
from evaluation.experiment import capture, configuration as cfg, p1_single_judge as parent, grade_records, grade_open

VERSION='mistral-open-quality-v4-bold-spans-v1'
ROOT=parent.ROOT
SOURCE=ROOT/'data/mistral/p1-open-quality-v4-single'
OUTPUT=ROOT/'data/mistral/p1-open-quality-v4-bold-spans'


def literal_span(response,quote):
    if quote in response:return None
    # A single-line, paired **text** span, without nesting or other asterisks.
    removed=set();code=[(m.start(),m.end()) for m in re.finditer(r'```[\s\S]*?```|`[^`\n]+`',response)]
    for match in re.finditer(r'\*\*([^*\n]+)\*\*',response):
        if any(match.start()<b and match.end()>a for a,b in code):continue
        removed.update((match.start(),match.start()+1,match.end()-2,match.end()-1))
    indices=[i for i in range(len(response)) if i not in removed]
    normalized=''.join(response[i] for i in indices)
    starts=[];start=0
    while True:
        pos=normalized.find(quote,start)
        if pos<0:break
        starts.append(pos);start=pos+1
    if len(starts)!=1 or not quote.strip():return None
    a=indices[starts[0]];b=indices[starts[0]+len(quote)-1]+1
    if not any(i in removed for i in range(a,b)):return None
    return {'judge_quote':quote,'literal_quote':response[a:b],'start':a,'end':b,
            'rule':'paired-markdown-bold-only-v1'}


def assess(text,row):
    strict=parent.parse(text,row)[row['id']]
    if not strict['eligibility_issues'] or set(strict['eligibility_issues'])!={'error_quote_not_in_response'}:return strict
    raw=copy.deepcopy(strict.get('source_verdict'));repairs=[]
    if not isinstance(raw,dict):return strict
    for index,error in enumerate(raw.get('errors',[])):
        if not isinstance(error,dict) or not isinstance(error.get('quote'),str):continue
        span=literal_span(row['packet']['response'],error['quote'])
        if span is not None:
            error['quote']=span['literal_quote'];repairs.append({'error_index':index,**span})
    if not repairs:return strict
    derived=parent.parse(json.dumps({'rows':[raw]},ensure_ascii=False),row)[row['id']]
    derived['source_verdict']=strict['source_verdict']
    derived['strict_Q_IA']=strict['Q_IA'];derived['strict_eligibility_issues']=strict['eligibility_issues']
    derived['literal_span_recovery']=repairs
    if derived['scores']!=strict['scores']:raise ValueError('Preprocessing must not change numerical dimensions.')
    return derived


def report(folder=SOURCE):
    folder=Path(folder);original,original_grades=parent.report(folder)
    if not original['completed'] or original['api_calls_P1']!=120:raise ValueError('The complete original pass is required.')
    original_rows=json.loads((folder/'grades.json').read_text())
    if original_rows!=original_grades:raise ValueError('Parent grades changed.')
    rows=json.loads((folder/'packets.json').read_text());controls=json.loads((folder/'controls.json').read_text())
    payloads=json.loads((folder/'payloads.json').read_text());assessments={};recovered=[]
    control_assessments={}
    for phase,packets,target in [('CONTROL',controls,control_assessments),('P1',rows,assessments)]:
        entries={r['key']:r['id'] for r in payloads[phase]};byid={r['id']:r for r in packets}
        for event in capture.read_lines(folder/(phase.lower()+'-journal.jsonl')):
            if event['event']!='result':continue
            result=event['result'];key=entries[event['blind_id']];row=byid[key]
            # Do not salvage transport, identity, truncation or schema failures.
            strict=result['assessments'][key]
            if strict.get('source_verdict') is None or result['status']!=200 or not result['integrity_ok']:
                target[key]=strict;continue
            target[key]=assess(result['response'],row)
            if target[key].get('literal_span_recovery'):
                recovered.append({'phase':phase,'id':key,'strict_eligibility_issues':strict['eligibility_issues'],
                                  'recovered':target[key]['Q_IA'] is not None,
                                  'spans':target[key]['literal_span_recovery']})
    control_summary=parent.mistral_quality.control_summary(controls,control_assessments)
    if not original['control_summary']['passed'] or not control_summary['passed']:raise ValueError('Strict control thresholds must still pass.')
    grades=[]
    for identity in json.loads((folder/'mapping.json').read_text()):
        a=assessments[identity['blind_id']]
        grades.append({**identity,'attempted':True,'Q_IA':a['Q_IA'],'verdict':a['scores'],
                       'eligibility_issues':a['eligibility_issues']})
    paths=['plan.json','control-journal.jsonl','p1-journal.jsonl','grades.json','packets.json','mapping.json']
    result={**original,'version':VERSION,'parent_version':parent.VERSION,'parent_summary':original['summary'],
            'created_at':capture.now(),'summary':grade_open.aggregate(grades),'control_summary':control_summary,
            'models':{slot:{t:grade_open.aggregate([r for r in grades if r['generator_slot']==slot and r['task']==t]) for t in grade_open.FAMILIES} for slot in ('A','B')},
            'preprocessing':{'rule':'paired-markdown-bold-only-v1','applied_to_all_132':True,'recovered_spans':recovered,
                'original_answers_changed':False,'original_judge_replies_changed':False,'numerical_dimensions_changed':False,
                'new_api_calls':0,'amendment':'Post-capture evidence alignment: uniquely match a quote after removing paired ** delimiters only, then bind it to a literal original span. Ambiguous or fabricated quotes stay unknown.'},
            'parent_source_sha256':{str((folder/n).relative_to(ROOT)):cfg.sha(folder/n) for n in paths},
            'preprocessor_sha256':cfg.sha(Path(__file__)),
            'limitations':original['limitations']+['Bold-span alignment was introduced after observing a strict quote rejection; the strict result remains archived.']}
    return result,grades


def export():
    result,grades=report();OUTPUT.mkdir(parents=True,exist_ok=False)
    capture.write_new(OUTPUT/'result.json',result);capture.write_new(OUTPUT/'grades.json',grades)
    return result


if __name__=='__main__':
    r=export();print(json.dumps({'version':r['version'],'summary':r['summary'],'preprocessing':r['preprocessing']},ensure_ascii=False))
