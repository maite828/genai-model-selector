"""Bounded deterministic verification helpers; no eval/exec or generated-code execution."""
import ast
from fractions import Fraction
import math
import re
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import Literal

VERSION='bounded-verification-v1'
class VerificationError(ValueError):pass


def calculate(expression):
    if not isinstance(expression,str) or not 1<=len(expression)<=160:
        raise VerificationError('invalid_expression')
    try:tree=ast.parse(expression,mode='eval')
    except (SyntaxError,ValueError):raise VerificationError('invalid_expression') from None
    if len(list(ast.walk(tree)))>63:raise VerificationError('expression_limit')
    def bounded(value):
        value=Fraction(value)
        if abs(value)>10**12 or value.denominator>10**12 or abs(value.numerator)>10**24:
            raise VerificationError('numeric_limit')
        return value
    def visit(n,depth=0):
        if depth>12:raise VerificationError('expression_limit')
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):
            token=ast.get_source_segment(expression,n)
            if len(token)>24 or not re.fullmatch(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d{1,2})?',token):
                raise VerificationError('invalid_number')
            return bounded(Fraction(token))
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            v=visit(n.operand,depth+1);return bounded(-v if isinstance(n.op,ast.USub) else v)
        if isinstance(n,ast.BinOp) and isinstance(n.op,(ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod)):
            a,b=visit(n.left,depth+1),visit(n.right,depth+1)
            if isinstance(n.op,ast.Add):return bounded(a+b)
            if isinstance(n.op,ast.Sub):return bounded(a-b)
            if isinstance(n.op,ast.Mult):return bounded(a*b)
            if not b:raise VerificationError('division_by_zero')
            if isinstance(n.op,ast.Div):return bounded(a/b)
            if isinstance(n.op,ast.FloorDiv):return bounded(a//b)
            return bounded(a%b)
        if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and not n.keywords:
            name=n.func.id
            if name=='ceil' and len(n.args)==1:
                v=visit(n.args[0],depth+1);return bounded(-(-v.numerator//v.denominator))
            if name in ('min','max') and 2<=len(n.args)<=8:
                vv=[visit(a,depth+1) for a in n.args];return bounded(min(vv) if name=='min' else max(vv))
        raise VerificationError('unsupported_expression')
    try:value=visit(tree.body)
    except (ArithmeticError,OverflowError):raise VerificationError('invalid_arithmetic') from None
    return {'value':int(value) if value.denominator==1 else float(value),
            'numerator':value.numerator,'denominator':value.denominator}


Kind=Literal['integer','number','string','boolean','string_list']
class OutputContract(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True)
    fields:dict[str,Kind]=Field(min_length=1,max_length=16)
    enums:dict[str,list[str]]=Field(default_factory=dict)

    @model_validator(mode='after')
    def check_fields(self):
        if any(not re.fullmatch(r'[a-z][a-z0-9_]{0,39}',k) for k in self.fields):raise ValueError('invalid_field_name')
        for k,values in self.enums.items():
            if self.fields.get(k)!='string' or not 1<=len(values)<=16 or len(set(values))!=len(values) or any(not 1<=len(s)<=40 for s in values):
                raise ValueError('invalid_enum')
        return self

    def schema(self):
        props={}
        for k,t in self.fields.items():
            if t=='string_list':spec={'type':'array','items':{'type':'string','maxLength':40},'maxItems':16}
            else:spec={'type':t}
            if t=='string':spec['maxLength']=128
            if k in self.enums:spec['enum']=self.enums[k]
            props[k]=spec
        return {'type':'object','properties':props,'required':list(props),'additionalProperties':False}

    def validate_answer(self,answer):
        if not isinstance(answer,dict) or set(answer)!=set(self.fields):raise VerificationError('answer_keys_mismatch')
        for k,t in self.fields.items():
            v=answer[k]
            ok=(type(v) is int if t=='integer' else type(v) in (int,float) and abs(v)<=10**12 and math.isfinite(v) if t=='number' else
                type(v) is bool if t=='boolean' else isinstance(v,str) and len(v)<=128 if t=='string' else
                isinstance(v,list) and len(v)<=16 and all(isinstance(x,str) and len(x)<=40 for x in v))
            if not ok:raise VerificationError('answer_type_mismatch')
            if t in ('integer','number') and abs(v)>10**12:raise VerificationError('numeric_limit')
            if k in self.enums and v not in self.enums[k]:raise VerificationError('answer_enum_mismatch')
        return answer


def verify_receipts(answer,contract,links,receipts):
    contract.validate_answer(answer)
    fields={k for k,t in contract.fields.items() if t in ('integer','number')}
    if not isinstance(links,dict) or set(links)!=fields:raise VerificationError('receipt_fields_mismatch')
    for k,rid in links.items():
        if not isinstance(rid,str) or rid not in receipts:raise VerificationError('unknown_receipt')
        r=receipts[rid];actual=Fraction(str(answer[k]));expected=Fraction(r['numerator'],r['denominator'])
        if abs(actual-expected)>Fraction(1,10**9):raise VerificationError('receipt_value_mismatch')
    return answer


def check_python_contract(text,function_name,parameter_names):
    """Syntax/signature/format only. Does not establish safety or functional correctness."""
    if not isinstance(text,str) or len(text)>16000:raise VerificationError('python_size_limit')
    if '```' in text:raise VerificationError('markdown_not_allowed')
    try:tree=ast.parse(text)
    except (SyntaxError,ValueError):raise VerificationError('invalid_python_syntax') from None
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise VerificationError('single_function_required')
    f=tree.body[0];args=f.args
    if f.name!=function_name or f.decorator_list or args.posonlyargs or args.vararg or args.kwarg or args.kwonlyargs or args.defaults:
        raise VerificationError('function_signature_mismatch')
    if [a.arg for a in args.args]!=list(parameter_names):raise VerificationError('function_signature_mismatch')
    if any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree)):raise VerificationError('imports_not_allowed')
    return {'syntax_and_signature_valid':True,'functional_correctness':'not_checked','generated_code_executed':False}
