"""Run predeclared fixtures for reviewed single functions in isolated Docker.

No host mounts, network, host credentials, or host execution of generated code.
"""
import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess
from uuid import uuid4

WORKER=r'''import copy, json, math, resource, sys
resource.setrlimit(resource.RLIMIT_CPU,(2,2))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
data=json.load(sys.stdin)
safe={name:getattr(__import__('builtins'),name) for name in ('range','len','min','max','sum','list','dict','set','tuple','enumerate','zip','abs','ValueError')}
namespace={'__builtins__':safe}
exec(compile(data['source'],'<anonymous-function>','exec'),namespace)
out=[]
for i,fixture in enumerate(data['fixtures'],1):
    args=copy.deepcopy(fixture['args']);before=copy.deepcopy(args)
    try:
        actual=namespace[data['function']](*args)
        expected=fixture['expected']
        equal=(type(actual) is type(expected) and actual==expected)
        if isinstance(expected,(int,float)) and not isinstance(expected,bool):
            equal=type(actual) in (int,float) and math.isclose(actual,expected,rel_tol=0,abs_tol=1e-9)
        unchanged=args==before
        fresh=(not data['fresh_result'] or all(actual is not a for a in args))
        if data['nested_fresh'] and isinstance(actual,list):fresh=fresh and all(a is not args[0] for a in actual)
        out.append({'index':i,'passed':equal and unchanged,'input_unchanged':unchanged,'fresh_result':fresh,'actual':actual,'expected':expected})
    except Exception as error:
        out.append({'index':i,'passed':False,'input_unchanged':args==before,'fresh_result':None,'error':type(error).__name__})
print(json.dumps({'fixtures':out,'passed':sum(x['passed'] for x in out),'total':len(out),
                  'contract_ok':all(x['input_unchanged'] and x['fresh_result'] is not False for x in out)}))
'''


def source(text,function):
    blocks=re.findall(r'```(?:python)?\s*\n(.*?)```',text,re.S)
    if '```' in text and len(blocks)!=1:raise ValueError('Expected a single code block.')
    program=blocks[0] if blocks else text
    tree=ast.parse(program)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError('Single function required.')
    fn=tree.body[0]
    if fn.name!=function or fn.decorator_list or fn.returns or fn.args.defaults or fn.args.kw_defaults:
        raise ValueError('Unsupported function contract.')
    allowed=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,ast.AugAssign,
        ast.If,ast.For,ast.While,ast.Name,ast.Load,ast.Store,ast.Constant,ast.List,ast.Dict,ast.Tuple,
        ast.ListComp,ast.DictComp,ast.GeneratorExp,ast.comprehension,ast.Compare,ast.Eq,ast.NotEq,
        ast.Is,ast.IsNot,ast.In,ast.NotIn,ast.Gt,ast.GtE,ast.Lt,ast.LtE,ast.BoolOp,ast.And,ast.Or,
        ast.UnaryOp,ast.Not,ast.USub,ast.BinOp,ast.Add,ast.Sub,ast.Mod,ast.Mult,ast.Div,ast.FloorDiv,
        ast.Subscript,ast.Slice,ast.Call,ast.Attribute,ast.Expr,ast.IfExp,ast.keyword,ast.Raise)
    calls={'range','len','min','max','sum','list','dict','set','tuple','enumerate','zip','abs','ValueError'}
    for node in ast.walk(tree):
        if not isinstance(node,allowed):raise ValueError('Unsupported AST: '+type(node).__name__)
        if isinstance(node,(ast.Name,ast.arg)):
            name=node.id if isinstance(node,ast.Name) else node.arg
            if name.startswith('_') or isinstance(node,ast.arg) and node.annotation:raise ValueError('Unsupported name or annotation.')
        if isinstance(node,ast.Attribute) and node.attr not in {'append','get','items','copy'}:raise ValueError('Unsupported attribute.')
        if isinstance(node,ast.Call) and not (isinstance(node.func,ast.Attribute) or isinstance(node.func,ast.Name) and node.func.id in calls):
            raise ValueError('Unsupported call.')
    return program


def run(image,program,payload=None):
    name='tfm-code-'+uuid4().hex[:12]
    flags=['docker','run','--rm','--pull=never','--name',name,'--network=none','--read-only',
           '--cap-drop=ALL','--security-opt=no-new-privileges','--memory=128m','--memory-swap=128m',
           '--cpus=0.5','--pids-limit=32','--user=65534:65534','-i',image,'python','-I','-S','-c',program]
    try:
        process=subprocess.run(flags,input=json.dumps(payload or {}),text=True,capture_output=True,timeout=12)
        if process.returncode:raise RuntimeError('Isolated process failed: '+str(process.returncode))
        return json.loads(process.stdout)
    finally:
        subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=10)


def check(out,reviewer='Maite'):
    image_info=json.loads(subprocess.check_output(['docker','image','inspect','python:3.12-slim'],text=True))[0]
    image=image_info['Id']
    probe=r'''import json,os,socket
def blocked(call):
    try:call();return False
    except (PermissionError,OSError):return True
print(json.dumps({'unprivileged':os.getuid()==65534,
  'root_write_denied':blocked(lambda:open('/tfm-write-probe','w')),
  'no_host_credentials':'GROQ_API_KEY' not in os.environ,
  'host_mount_absent':not os.path.exists('/Users/maite828'),
  'loopback_provider_unreachable':blocked(lambda:socket.create_connection(('127.0.0.1',11434),timeout=1))}))'''
    isolation=run(image,probe)
    if not all(isolation.values()):raise RuntimeError('Isolation probe failed.')
    manifest=json.loads((out/'capture_manifest.json').read_text())
    packet=out/manifest['latest_review_snapshot']/('evaluacion_'+reviewer)/'respuestas_anonimas.json'
    responses=json.loads(packet.read_text());cases={c['id']:c for c in json.loads((out/'snapshot_material/cases.json').read_text())['cases']}
    results=[]
    for response in responses:
        case=cases[response['case_id']]
        if case['task']!='code' or response['response'] is None:continue
        spec=case['code_tests'];program=source(response['response'],spec['function'])
        result=run(image,WORKER,{'source':program,'function':spec['function'],'fixtures':spec['fixtures'],
                               'fresh_result':case['id'] in ('P1-C01','P1-C02','P1-C05'),'nested_fresh':case['id']=='P1-C05'})
        result.update(response_id=response['response_id'],case_id=case['id'],source_sha256=hashlib.sha256(program.encode()).hexdigest(),
                      markdown_block='```' in response['response'])
        results.append(result)
        print(response['response_id'],str(result['passed'])+'/'+str(result['total']),'contrato',result['contract_ok'],flush=True)
    report={'created_at':datetime.now(timezone.utc).isoformat(),'image_id':image,'repo_digests':image_info['RepoDigests'],
            'isolation':isolation,'restrictions':'No mounts, network none, read-only, nobody, all capabilities dropped, 128 MiB, 0.5 CPU, 32 PIDs, 2 s CPU, 12 s wall.',
            'scope':'Only predeclared fixtures and contract observations on those fixtures. No post-hoc test inputs.',
            'review_packet_sha256':hashlib.sha256(packet.read_bytes()).hexdigest(),
            'checker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'results':results}
    target=out/('RESTRINGIDO_code_checks_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return target


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Verificar funciones revisadas en Docker sin acceso al anfitrion')
    parser.add_argument('prepared',type=Path)
    args=parser.parse_args();print(check(args.prepared.resolve()))
