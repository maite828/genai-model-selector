"""Evaluate original P1 code in a pinned local Docker image; never execute it on the host."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from evaluation.experiment import capture,configuration as cfg

IMAGE='sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b'
RUNNER=Path(__file__).with_name('code_runner.py')


def extract(text):
    match=re.fullmatch(r'\s*```(?:python|py)?[ \t]*\n(.*?)\n```\s*',text,re.S)
    return (match.group(1),False) if match else (text,'```' not in text)


def command(name,folder):
    return ['docker','run','--name',name,'--pull=never','--network=none',
            '--read-only','--cap-drop=ALL','--security-opt=no-new-privileges',
            '--user=65534:65534','--cpus=1','--memory=128m','--memory-swap=128m',
            '--pids-limit=32','--tmpfs=/tmp:rw,noexec,nosuid,size=8m',
            '--mount','type=bind,source='+str(folder)+',target=/work,readonly',
            '--env=PYTHONHASHSEED=42',IMAGE,'python','-I','-B','/work/runner.py']


def evaluate_one(text,tests):
    code,format_ok=extract(text);name='tfm-code-'+uuid4().hex
    result={'format_without_markdown':format_ok,'executed':False,'fixtures':[],
            'error':None,'cleanup_confirmed':False}
    with tempfile.TemporaryDirectory(prefix='tfm-code-') as tmp:
        folder=Path(tmp);folder.chmod(0o755)
        (folder/'answer.py').write_text(code);(folder/'job.json').write_text(json.dumps(tests))
        shutil.copyfile(RUNNER,folder/'runner.py')
        for p in folder.iterdir():p.chmod(0o644)
        try:
            p=subprocess.run(command(name,folder),capture_output=True,text=True,timeout=15)
            if p.returncode:result['error']='container_exit_'+str(p.returncode)
            else:
                data=json.loads(p.stdout)
                if not isinstance(data,dict) or not isinstance(data.get('fixtures'),list):raise ValueError('invalid_harness_output')
                result.update(data)
        except subprocess.TimeoutExpired:result['error']='container_wall_timeout'
        except (ValueError,OSError):result['error']='container_or_harness_error'
        finally:
            cleanup=subprocess.run(['docker','rm','-f',name],capture_output=True,text=True,timeout=10)
            result['cleanup_confirmed']=cleanup.returncode==0
            if not result['cleanup_confirmed']:raise RuntimeError('Container cleanup not confirmed; stop grading.')
    result['original_fixture_count']=len(tests['fixtures'])
    result['fixtures_executed']=len(result['fixtures'])
    result['fixtures_passed']=sum(r['passed'] for r in result['fixtures'])
    result['all_original_fixtures_passed']=result['executed'] and result['fixtures_executed']==len(tests['fixtures']) and result['fixtures_passed']==len(tests['fixtures'])
    return result


def verify_image():
    p=subprocess.run(['docker','image','inspect',IMAGE],capture_output=True,text=True,check=True,timeout=15)
    info=json.loads(p.stdout)[0]
    if info['Id']!=IMAGE or info['Os']!='linux' or info['Architecture']!='arm64':raise ValueError('Pinned local image missing or changed.')
    return {'image_id':info['Id'],'repo_digests':info['RepoDigests'],'architecture':info['Architecture']}


def evaluate(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    image=verify_image();cases={c['id']:c for c in json.loads((ROOT/'data/experiment/p1_prepared/p1.cases.json').read_text())['cases']}
    journal=ROOT/'data/experiment/p1_prepared/capture-journal.jsonl';events=capture.read_lines(journal)
    rows=[e for e in events if e['event']=='result' and cases[e['case_id']]['task']=='code']
    if len(rows)!=40 or len({r['assignment_id'] for r in rows})!=40:raise ValueError('Expected all forty P1 code results.')
    plan={'created_at':capture.now(),'purpose':'Original P1 functional fixtures; no new inference or code repair.',
        **image,'journal_sha256':cfg.sha(journal),'material_sha256':cfg.sha(ROOT/'data/experiment/p1_prepared/p1.cases.json'),
        'runner_sha256':cfg.sha(RUNNER),'driver_sha256':cfg.sha(__file__),
        'planned_responses':40,'fixtures_per_generator':sum(len(c['code_tests']['fixtures']) for c in cases.values() if c['task']=='code'),
        'restrictions':command('NAME','READ_ONLY_JOB_FOLDER'),
        'scope':'Values, type and nonmutation on predeclared fixtures. Not full semantic proof. Markdown extraction is recorded, not silently fixed.'}
    capture.write_new(folder/'plan.json',plan);results=[]
    for row in rows:
        capture.append(folder/'journal.jsonl',{'event':'started','assignment_id':row['assignment_id']})
        if not row['result']['response']:
            checked={'executed':False,'error':'no_response','original_fixture_count':len(cases[row['case_id']]['code_tests']['fixtures']),'fixtures_passed':0,'all_original_fixtures_passed':False}
        else:checked=evaluate_one(row['result']['response'],cases[row['case_id']]['code_tests'])
        checked.update(assignment_id=row['assignment_id'],generator_slot=row['generator_slot'])
        capture.append(folder/'journal.jsonl',{'event':'result','result':checked});results.append(checked)
        print(row['assignment_id'],checked['fixtures_passed'],checked['original_fixture_count'],flush=True)
    summary={slot:{'responses':sum(r['generator_slot']==slot for r in results),
        'functions_executed':sum(r['executed'] for r in results if r['generator_slot']==slot),
        'all_original_fixtures_passed':sum(r['all_original_fixtures_passed'] for r in results if r['generator_slot']==slot),
        'fixtures_passed':sum(r['fixtures_passed'] for r in results if r['generator_slot']==slot),
        'fixtures_declared':sum(r['original_fixture_count'] for r in results if r['generator_slot']==slot)} for slot in ('A','B')}
    result={'created_at':capture.now(),'split':'P1','plan_sha256':cfg.sha(folder/'plan.json'),
        'journal_sha256':cfg.sha(folder/'journal.jsonl'),'summary':summary,'new_inferences':0,
        'human_ratings':0,'Q_IA':None,'limitations':['Passing fixtures is not proof of the complete function contract.',
            'Container failure or unsupported code is recorded; do not confuse it with observed wrong returned values.',
            'Original numeric and nonmutation fixtures are preserved; model answers are never repaired.']}
    capture.write_new(folder/'result.json',result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_folder',type=Path);a=p.parse_args()
    print(json.dumps(evaluate(a.new_folder),ensure_ascii=False,indent=2))
