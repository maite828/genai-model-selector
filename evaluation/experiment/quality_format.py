"""Conservative objective failures for fully explicit Spanish Q&A line format.

Only a negative count result is inferred. Correct counts do not prove answers
are present or correct. Unrecognized layout remains with the semantic assessor.
"""
import copy
import re

COUNTS={'una':1,'dos':2,'tres':3,'cuatro':4,'cinco':5}


def objective_failures(packet):
    response=packet['response']
    lines=[line.strip() for line in response.splitlines() if line.strip()]
    # Each complete line contains exactly one punctuated question and its answer.
    # Lists, quotations, wrapped paragraphs or multiple questions per line abstain.
    if not lines or any(not re.fullmatch(r'¿[^¿?\n]+\?\s+[^¿?\n]+',line) for line in lines):
        return {}
    result={}
    for index,check in enumerate(packet['reference']['format_checks']):
        match=re.fullmatch(r'(una|dos|tres|cuatro|cinco|[1-5]) preguntas? con sus respuestas?',check.strip(),re.I)
        if not match:continue
        word=match[1].lower();required=COUNTS[word] if word in COUNTS else int(word)
        if len(lines)!=required:
            result[str(index)]={'passed':False,'rule':'complete_qa_line_count-v1',
                'required':required,'observed':len(lines),'requirement':check}
    return result


def preprocess(rows):
    prepared=copy.deepcopy(rows);facts={}
    for row in prepared:
        found=objective_failures(row['packet'])
        if found:
            facts[row['id']]=found
            row['packet']['preprocessing'].setdefault('known_format_checks',{}).update({i:v['passed'] for i,v in found.items()})
    return prepared,facts
