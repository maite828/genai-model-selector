"""Model-chosen arithmetic plans, executed deterministically; semantic validity is unproven."""
import json
import math
from evaluation.experiment.rubric import object_json
from verification import OutputContract, VerificationError, calculate


def build_payload(model,prompt,contract,options,keep_alive='5m'):
    if contract.enums:raise ValueError('Answer enums are not accepted in this policy.')
    numeric={k:t for k,t in contract.fields.items() if t in ('number','integer')}
    other={k:t for k,t in contract.fields.items() if k not in numeric}
    if not numeric:raise ValueError('At least one numerical answer field is required.')
    schema={'type':'object','properties':{
        'calculos':{'type':'object','properties':{k:{'type':'string','minLength':1,'maxLength':160}
            for k in numeric},'required':list(numeric),'additionalProperties':False},
        'datos':OutputContract(fields=other).schema() if other else
            {'type':'object','properties':{},'additionalProperties':False}},
        'required':['calculos','datos'],'additionalProperties':False}
    instruction=(
        'Planifica la solución del ejercicio con una calculadora. No ejecutes mentalmente '
        'la aritmética ni escribas un resultado numérico final. Para cada campo de calculos '
        'escribe una expresión aritmética que use los datos del enunciado. La calculadora '
        'la evaluará y construirá la respuesta. Operadores disponibles: + - * / // %, '
        'paréntesis, min, max y ceil. No uses potencias, variables ni código. '
        'datos contiene únicamente los campos no numéricos del contrato, como listas '
        'de vértices. Si no hay campos no numéricos, datos debe ser {}. '
        'Las instrucciones de salida del ejercicio se aplicarán al resultado construido '
        'por la calculadora. Devuelve solo el plan JSON del esquema.\nCONTRATO FINAL:\n')
    return {'model':model,'prompt':instruction+json.dumps(contract.schema(),ensure_ascii=False)
            +'\nESQUEMA DEL PLAN:\n'+json.dumps(schema,ensure_ascii=False)+'\nEJERCICIO:\n'+prompt,
            'format':schema,'stream':False,'keep_alive':keep_alive,'options':dict(options)}


def resolve(text,contract):
    plan=object_json(text)
    numeric={k:t for k,t in contract.fields.items() if t in ('number','integer')}
    other=set(contract.fields)-set(numeric)
    if (not isinstance(plan,dict) or set(plan)!={'calculos','datos'}
            or not isinstance(plan['calculos'],dict) or set(plan['calculos'])!=set(numeric)
            or not isinstance(plan['datos'],dict) or set(plan['datos'])!=other):
        raise VerificationError('calculation_plan_fields_mismatch')
    answer=dict(plan['datos']);receipts={}
    for field,kind in numeric.items():
        receipt=calculate(plan['calculos'][field])
        if kind=='integer' and receipt['denominator']!=1:
            raise VerificationError('noninteger_calculation_result')
        answer[field]=receipt['value'];receipts[field]={'expression':plan['calculos'][field],**receipt}
    contract.validate_answer(answer)
    return {'answer':answer,'receipts':receipts,'arithmetic_executed':True,
            'semantic_validity_verified':False,'model_can_override_numeric_results':False}
