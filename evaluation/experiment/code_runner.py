"""Trusted container-only harness. Never import or execute this file on model text on the host."""
import ast
import builtins
import copy
import json
import math
import resource
import signal
from pathlib import Path


def equal(a,b,tolerance):
    if type(a) is bool or type(b) is bool:return type(a) is type(b) and a==b
    if type(a) in (int,float) and type(b) in (int,float):
        try:return math.isfinite(a) and math.isclose(a,b,abs_tol=tolerance,rel_tol=0)
        except OverflowError:return False
    if type(a) is not type(b):return False
    if isinstance(a,list):return len(a)==len(b) and all(equal(x,y,tolerance) for x,y in zip(a,b))
    if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k],tolerance) for k in a)
    return a==b


def run():
    job=json.loads(Path('/work/job.json').read_text());source=Path('/work/answer.py').read_text()
    result={'executed':False,'error':None,'fixtures':[]}
    try:
        tree=ast.parse(source)
        if (len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef)
                or tree.body[0].name!=job['function'] or tree.body[0].decorator_list):
            raise ValueError('single_named_function_required')
        for n in ast.walk(tree):
            if isinstance(n,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal,ast.ClassDef)):
                raise ValueError('restricted_syntax')
            if isinstance(n,ast.Attribute) and n.attr.startswith('_'):raise ValueError('private_attribute')
            if isinstance(n,ast.Name) and n.id.startswith('__'):raise ValueError('private_name')
        allowed=('abs','all','any','bool','dict','divmod','enumerate','filter','float','int',
                 'isinstance','len','list','map','max','min','pow','range','reversed','round',
                 'set','sorted','str','sum','tuple','zip','ValueError','TypeError','Exception')
        namespace={'__builtins__':{k:getattr(builtins,k) for k in allowed}}
        resource.setrlimit(resource.RLIMIT_CPU,(2,3))
        exec(compile(tree,'/work/answer.py','exec'),namespace)
        function=namespace[job['function']];result['executed']=True
        def expire(*_):raise TimeoutError('fixture_time_limit')
        signal.signal(signal.SIGALRM,expire)
        for i,fixture in enumerate(job['fixtures']):
            args=copy.deepcopy(fixture['args']);before=copy.deepcopy(args)
            row={'index':i,'value_match':False,'inputs_preserved':None,'returned_top_level_input':None,'error':None}
            try:
                signal.setitimer(signal.ITIMER_REAL,.25)
                actual=function(*args)
                signal.setitimer(signal.ITIMER_REAL,0)
                row.update(value_match=equal(actual,fixture['expected'],job['float_abs_tolerance']),
                    inputs_preserved=equal(args,before,0),
                    returned_top_level_input=any(actual is a for a in args if isinstance(a,(dict,list))))
            except BaseException as e:row['error']=type(e).__name__
            finally:signal.setitimer(signal.ITIMER_REAL,0)
            row['passed']=row['value_match'] and (row['inputs_preserved'] if job['preserve_inputs'] else True)
            result['fixtures'].append(row)
    except BaseException as e:result['error']=type(e).__name__+':'+str(e)[:100]
    print(json.dumps(result,allow_nan=False))


if __name__=='__main__':run()
