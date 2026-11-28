"""Frozen objective checks for the model-selection development comparison.

Generated Python is parsed on the host and executed only in restricted Docker.
Safe builtin type annotations are allowed; the executed source is never rewritten.
"""
import ast,argparse,hashlib,json,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from evaluation.calibration.code_checks import WORKER,run
from evaluation.improvement.five_family_checks import same
from evaluation.calibration.review_assist import words
from execution import validate_output
from evaluation.improvement.pilot import write,sha,now

WORKER_TYPED=WORKER.replace("namespace={'__builtins__':safe}","safe.update({'int':int,'float':float,'str':str,'bool':bool,'sorted':sorted})\nnamespace={'__builtins__':safe}")

def source(text,function):
    blocks=re.findall(r'```(?:python)?\s*\n(.*?)```',text,re.S)
    if '```' in text and len(blocks)!=1:raise ValueError('single_block_required')
    program=blocks[0] if blocks else text;tree=ast.parse(program)
    if len(tree.body)!=1 or not isinstance(tree.body[0],ast.FunctionDef):raise ValueError('single_function_required')
    fn=tree.body[0];args=fn.args
    if fn.name!=function or fn.decorator_list or args.defaults or args.vararg or args.kwarg or args.posonlyargs or args.kwonlyargs or [a.arg for a in args.args]!=['values']:
        raise ValueError('unsupported_signature')
    types={'int','float','str','bool','list','dict','tuple','set'}
    def annotation(n):
        if isinstance(n,ast.Name):return n.id in types
        if isinstance(n,ast.Constant):return n.value is None or n.value is Ellipsis
        if isinstance(n,ast.Subscript):return annotation(n.value) and annotation(n.slice)
        if isinstance(n,ast.Tuple):return all(annotation(x) for x in n.elts)
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.BitOr):return annotation(n.left) and annotation(n.right)
        return False
    if any(a.annotation and not annotation(a.annotation) for a in args.args) or fn.returns and not annotation(fn.returns):raise ValueError('unsupported_annotation')
    allowed=(ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Return,ast.Assign,ast.AugAssign,ast.If,ast.For,ast.While,
      ast.Name,ast.Load,ast.Store,ast.Constant,ast.List,ast.Dict,ast.Tuple,ast.Set,ast.ListComp,ast.DictComp,ast.SetComp,
      ast.GeneratorExp,ast.comprehension,ast.Compare,ast.Eq,ast.NotEq,ast.Is,ast.IsNot,ast.In,ast.NotIn,ast.Gt,ast.GtE,
      ast.Lt,ast.LtE,ast.BoolOp,ast.And,ast.Or,ast.UnaryOp,ast.Not,ast.USub,ast.BinOp,ast.Add,ast.Sub,ast.Mod,ast.Mult,
      ast.Div,ast.FloorDiv,ast.BitOr,ast.Subscript,ast.Slice,ast.Call,ast.Attribute,ast.Expr,ast.IfExp,ast.keyword,ast.Raise)
    calls={'range','len','min','max','sum','list','dict','set','tuple','enumerate','zip','abs','ValueError','sorted','int','float','str','bool'}
    for n in ast.walk(tree):
        if not isinstance(n,allowed):raise ValueError('unsupported_ast')
        if isinstance(n,(ast.Name,ast.arg)) and (n.id if isinstance(n,ast.Name) else n.arg).startswith('_'):raise ValueError('unsupported_name')
        if isinstance(n,ast.Attribute) and n.attr not in {'append','get','items','copy','add','fromkeys','sort'}:raise ValueError('unsupported_attribute')
        if isinstance(n,ast.Call) and not (isinstance(n.func,ast.Attribute) or isinstance(n.func,ast.Name) and n.func.id in calls):raise ValueError('unsupported_call')
    return program

def check(out):
    plan=json.loads((out/'plan.json').read_text());cases={c['id']:c for c in plan['cases']}
    records=[json.loads(x) for x in (out/'attempts.jsonl').read_text().splitlines()]
    image=json.loads(subprocess.check_output(['docker','image','inspect','python:3.12-slim'],text=True))[0]['Id']
    if image!=plan['docker_image_id']:raise ValueError('checker_image_changed')
    probe="import os,json,socket\ndef blocked(f):\n try:f();return False\n except OSError:return True\nprint(json.dumps({'nobody':os.getuid()==65534,'root_read_only':blocked(lambda:open('/write-probe','w')),'host_unmounted':not os.path.exists('/Users/maite828'),'provider_unreachable':blocked(lambda:socket.create_connection(('127.0.0.1',11434),timeout=1))}))"
    isolation=run(image,probe)
    if not all(isolation.values()):raise ValueError('isolation_failed')
    results=[]
    for r in records:
        if r['stage']!='final' or not isinstance(r.get('response'),str):continue
        c=cases[r['case_id']];text=r['response'];item={k:r[k] for k in ['model','case_id','task','status']}
        item.update(words=words(text),response_sha256=hashlib.sha256(text.encode()).hexdigest())
        if c['format']=='json':
            try:
                validate_output({'done':True,'done_reason':'stop','response':text},'json');obj=json.loads(text)
                item.update(json_valid=True,exact_keys=set(obj)==set(c['expected_json']),reference_correct=same(obj,c['expected_json']))
            except ValueError:item.update(json_valid=False,exact_keys=False,reference_correct=False)
        elif c['task']=='code':
            try:
                program=source(text,c['code_tests']['function'])
                result=run(image,WORKER_TYPED,{'source':program,'function':c['code_tests']['function'],'fixtures':c['code_tests']['fixtures'],'fresh_result':True,'nested_fresh':False})
                item.update(code_checked=True,code=result,program_sha256=hashlib.sha256(program.encode()).hexdigest(),markdown_block='```' in text)
            except (ValueError,SyntaxError):item.update(code_checked=False,reason='source_unsupported_or_incomplete',markdown_block='```' in text)
        else:item.update(word_limit_ok=c.get('word_min',0)<=words(text)<=c['word_max'],semantic_review='pending_AI_review')
        results.append(item)
    target=out/'objective_checks.json'
    if target.exists():raise ValueError('Do not overwrite existing checks')
    write(target,{'created_at':now(),'checker_sha256':sha(Path(__file__)),'plan_sha256':sha(out/'plan.json'),
      'attempts_sha256':sha(out/'attempts.jsonl'),'image_id':image,'worker_sha256':hashlib.sha256(WORKER_TYPED.encode()).hexdigest(),
      'isolation':isolation,'source_not_rewritten':True,'results':results})
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);args=p.parse_args();print('Objective results:',len(check(args.run)))
