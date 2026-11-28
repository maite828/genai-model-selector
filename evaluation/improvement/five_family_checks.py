"""Objective checks for frozen development cases, with code executed only in Docker."""
import argparse,ast,hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from execution import validate_output
from evaluation.calibration.code_checks import WORKER,run
from evaluation.calibration.review_assist import words
from evaluation.improvement.pilot import write,sha,now

def program_source(text,function):
 blocks=re.findall(r'```(?:python)?\s*\n(.*?)```',text,re.S)
 if '```' in text and len(blocks)!=1:raise ValueError('single_code_block_required')
 program=blocks[0] if blocks else text;tree=ast.parse(program)
 if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError('single_function_required')
 fn=tree.body[0]
 if fn.name!=function or fn.decorator_list or fn.returns or fn.args.defaults or fn.args.kw_defaults:raise ValueError('unsupported_contract')
 allowed=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,ast.AugAssign,ast.If,ast.For,ast.While,
  ast.Name,ast.Load,ast.Store,ast.Constant,ast.List,ast.Dict,ast.Tuple,ast.Set,ast.ListComp,ast.DictComp,ast.SetComp,
  ast.GeneratorExp,ast.comprehension,ast.Compare,ast.Eq,ast.NotEq,ast.Is,ast.IsNot,ast.In,ast.NotIn,ast.Gt,ast.GtE,
  ast.Lt,ast.LtE,ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.USub,ast.BinOp,ast.Add,ast.Sub,ast.Mod,ast.Mult,
  ast.Div,ast.FloorDiv,ast.Subscript,ast.Slice,ast.Call,ast.Attribute,ast.Expr,ast.IfExp,ast.keyword,ast.Raise)
 calls={'range','len','min','max','sum','list','dict','set','tuple','enumerate','zip','abs','ValueError','sorted'}
 methods={'append','get','items','copy','add','fromkeys','sort'}
 for n in ast.walk(tree):
  if not isinstance(n,allowed):raise ValueError('unsupported_ast_'+type(n).__name__)
  if isinstance(n,(ast.Name,ast.arg)):
   name=n.id if isinstance(n,ast.Name) else n.arg
   if name.startswith('_') or isinstance(n,ast.arg) and n.annotation:raise ValueError('unsupported_name_annotation')
  if isinstance(n,ast.Attribute) and n.attr not in methods:raise ValueError('unsupported_attribute')
  if isinstance(n,ast.Call) and not (isinstance(n.func,ast.Attribute) or isinstance(n.func,ast.Name) and n.func.id in calls):raise ValueError('unsupported_call')
 return program

def same(value,expected):
 if isinstance(expected,bool):return type(value) is bool and value==expected
 if isinstance(expected,(int,float)):return type(value) in (int,float) and abs(value-expected)<=1e-9
 if isinstance(expected,dict):return isinstance(value,dict) and set(value)==set(expected) and all(same(value[k],v) for k,v in expected.items())
 if isinstance(expected,list):return isinstance(value,list) and len(value)==len(expected) and all(same(x,y) for x,y in zip(value,expected))
 return type(value) is type(expected) and value==expected

def check(out):
 plan=json.loads((out/'plan.json').read_text());cases={c['id']:c for c in plan['cases']}
 records=[json.loads(x) for x in (out/'attempts.jsonl').read_text().splitlines()]
 # No pull; immutable image ID, no host mounts, no host execution of generated code.
 image=json.loads(subprocess.check_output(['docker','image','inspect','python:3.12-slim'],text=True))[0]['Id']
 probe="import os,json,socket\ndef blocked(f):\n try:f();return False\n except (OSError,PermissionError):return True\nprint(json.dumps({'nobody':os.getuid()==65534,'read_only':blocked(lambda:open('/write-probe','w')),'host_unmounted':not os.path.exists('/Users/maite828'),'provider_unreachable':blocked(lambda:socket.create_connection(('127.0.0.1',11434),timeout=1))}))"
 isolation=run(image,probe)
 if not all(isolation.values()):raise ValueError('isolation_probe_failed')
 worker=WORKER.replace("namespace={'__builtins__':safe}","safe['sorted']=sorted\nnamespace={'__builtins__':safe}")
 results=[]
 for r in records:
  if r['stage']!='final' or not isinstance(r.get('response'),str):continue
  c=cases[r['case_id']];text=r['response'];item={k:r[k] for k in ('case_id','task','model','policy','status')}
  item.update(response_sha256=hashlib.sha256(text.encode()).hexdigest(),words=words(text))
  if c['format']=='json':
   try:
    # Parse syntax independently of provider completion; report truncation separately.
    validate_output({'done':True,'done_reason':'stop','response':text},'json')
    obj=json.loads(text);item.update(json_valid=True,exact_keys=set(obj)==set(c['expected_json']),reference_correct=same(obj,c['expected_json']))
   except ValueError:item.update(json_valid=False,exact_keys=False,reference_correct=False)
  elif c['task']=='code':
   try:
    program=program_source(text,c['code_tests']['function'])
    result=run(image,worker,{'source':program,'function':c['code_tests']['function'],'fixtures':c['code_tests']['fixtures'],'fresh_result':True,'nested_fresh':False})
    item.update(code=result,code_checked=True,program_sha256=hashlib.sha256(program.encode()).hexdigest(),markdown_block='```' in text)
   except (ValueError,SyntaxError):item.update(code_checked=False,reason='source_not_supported_or_incomplete',markdown_block='```' in text)
  else:
   item.update(word_limit_ok=c.get('word_min',0)<=words(text)<=c['word_max'],semantic_review='pending_AI_review_not_human')
  results.append(item)
 report={'created_at':now(),'plan_sha256':sha(out/'plan.json'),'attempts_sha256':sha(out/'attempts.jsonl'),'checker_sha256':sha(Path(__file__)),
  'worker_sha256':hashlib.sha256(worker.encode()).hexdigest(),'isolation':isolation,'image_id':image,'results':results,
  'limits':['No host execution, no network/mounts, immutable local image, no new code fixtures.',
            'Unsupported generated syntax remains unchecked, not automatically scored as functional failure.',
            'Word counts and JSON/code checks are separate from semantic quality and from human validation.']}
 target=out/'objective_checks.json'
 if target.exists():raise ValueError('Do not overwrite checks')
 write(target,report);return report
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);args=p.parse_args();r=check(args.run)
 print(json.dumps({'results':len(r['results']),'isolation':r['isolation']},ensure_ascii=False))
