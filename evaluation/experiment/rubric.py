"""Objective JSON completeness helper. Does not assign human Q or correctness."""
import json
import math


def object_json(text):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('Duplicate key.')
            result[key]=value
        return result
    def constant(_):raise ValueError('Nonfinite number.')
    def number(s):
        value=float(s)
        if not math.isfinite(value):raise ValueError('Nonfinite number.')
        return value
    try:
        result=json.loads(text,object_pairs_hook=pairs,parse_constant=constant,parse_float=number)
        return result if isinstance(result,dict) else None
    except (ValueError,TypeError,RecursionError):return None


def delivery_type(value,reference):
    if isinstance(reference,bool):return type(value) is bool
    if type(reference) in (int,float):return type(value) in (int,float) and math.isfinite(value)
    if isinstance(reference,str):return isinstance(value,str) and bool(value.strip())
    if isinstance(reference,list):return isinstance(value,list)
    if isinstance(reference,dict):return isinstance(value,dict)
    return value is not None


def json_coverage(text,reference):
    if not isinstance(reference,dict) or not reference:raise ValueError('Nonempty object reference required.')
    actual=object_json(text)
    delivered=[] if actual is None else [k for k,v in reference.items() if k in actual and delivery_type(actual[k],v)]
    count=len(delivered);total=len(reference)
    level=0 if count==0 else 3 if count==total else 1 if count/total<.5 else 2
    return {'coverage_level':level,'delivered_fields':delivered,'delivered_count':count,'required_count':total,
            'json_object_valid':actual is not None,'scope':'Structural completeness only; not factual correctness, instruction score or human Q.'}
