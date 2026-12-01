"""One disclosed post-hoc exception probe, isolated from the original fixtures."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from evaluation.experiment import capture, code_checks, configuration as cfg

ROOT=Path(__file__).resolve().parents[2]
RUNNER='''import json
from pathlib import Path
scope={}
exec(compile(Path('/work/answer.py').read_text(), 'original-answer.py', 'exec'),scope)
try:
    scope['proper_divisors'](10**400)
except Exception as error:
    print(json.dumps({'status':'raised','exception':type(error).__name__}))
else:
    print(json.dumps({'status':'returned','exception':None}))
'''


def run(folder):
    packet=next(r for r in json.loads((ROOT/'data/experiment/p1_code_audit/packets.json').read_text()) if r['assignment_id']=='P1-C13-B')
    code,plain=code_checks.extract(packet['response'])
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    image=code_checks.verify_image()
    (folder/'runner.py').write_text(RUNNER);(folder/'answer.py').write_text(code)
    plan={'version':'code-large-integer-probe-v1','created_at':capture.now(),**image,
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'assignment_id':packet['assignment_id'],'response_sha256':packet['response_sha256'],
        'source_packet_sha256':cfg.sha(ROOT/'data/experiment/p1_code_audit/packets.json'),
        'runner_sha256':cfg.sha(folder/'runner.py'),'extracted_code_sha256':cfg.sha(folder/'answer.py'),
        'probe':'Call the unchanged proper_divisors function with the valid positive integer 10**400; observe exception or termination only, without an invented reference list.',
        'post_hoc':True,'previous_uncertainty_known':True,'new_model_calls':0,'original_fixture_denominator_changed':False,
        'container_restrictions':code_checks.command('NAME','READ_ONLY_PROBE_FOLDER')}
    capture.write_new(folder/'plan.json',plan)
    name='tfm-probe-'+__import__('uuid').uuid4().hex
    result={'version':plan['version'],'assignment_id':packet['assignment_id'],'plan_sha256':cfg.sha(folder/'plan.json'),
        'status':'unknown','exception':None,'post_hoc':True,'original_fixtures_added':0,'new_model_calls':0}
    with tempfile.TemporaryDirectory(prefix='tfm-contract-probe-') as tmp:
        private=Path(tmp);private.chmod(0o755)
        for n in ('runner.py','answer.py'):shutil.copyfile(folder/n,private/n);(private/n).chmod(0o644)
        try:
            process=subprocess.run(code_checks.command(name,private),capture_output=True,text=True,timeout=10)
            if process.returncode==0:
                observed=json.loads(process.stdout)
                if observed.get('status') in ('raised','returned') and set(observed)=={'status','exception'}:result.update(observed)
            else:result['reason']='container_nonzero_exit'
        except subprocess.TimeoutExpired:result['reason']='probe_wall_timeout'
        finally:
            cleanup=subprocess.run(['docker','rm','-f',name],capture_output=True,text=True,timeout=10)
            result['cleanup_confirmed']=cleanup.returncode==0
            capture.write_new(folder/'result.json',result)
            if cleanup.returncode:raise RuntimeError('Probe cleanup not confirmed.')
    return result


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path)
    print(json.dumps(run(parser.parse_args().folder),indent=2))
