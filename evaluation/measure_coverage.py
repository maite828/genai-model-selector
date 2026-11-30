"""Measure Python statement/branch coverage; no model calls or human approval claims."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
PIN='7.18.0'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(output, tool_path=None):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ)
    if tool_path:
        env['PYTHONPATH']=str(Path(tool_path).resolve())
    observed=subprocess.check_output([sys.executable,'-c','import coverage;print(coverage.__version__)'],
                                     cwd=ROOT,env=env,text=True).strip()
    if observed!=PIN:raise ValueError('Install the QA dependency pin before measurement.')
    sources=sorted(p for p in ROOT.glob('*.py') if not p.name.startswith('test'))
    sources += [ROOT/'.coveragerc',ROOT/'requirements.qa.txt',Path(__file__).resolve()]
    plan={'created_at':datetime.now(timezone.utc).isoformat(),'coverage_version':PIN,
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in sources},
          'suites':[['-m','unittest','-q'],['-m','unittest','discover','-s','evaluation/experiment','-q']],
          'scope':'All root-level Python runtime modules and launch helpers; tests, evaluation tooling, '
                  'dependencies and private data excluded. Frontend JS and actual model/network behavior are not covered.',
          'threshold':'No post-hoc pass percentage threshold; report actual lines and branches.'}
    (output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    base=[sys.executable,'-m','coverage']
    data=str(output/'.coverage')
    for index,suite in enumerate(plan['suites']):
        command=base+['run','--branch','--rcfile',str(ROOT/'.coveragerc'),'--data-file',data]
        if index:command.append('--append')
        subprocess.run(command+suite,cwd=ROOT,env=env,check=True)
    subprocess.run(base+['json','--rcfile',str(ROOT/'.coveragerc'),'--data-file',data,
                         '--pretty-print','-o',str(output/'coverage.json')],cwd=ROOT,env=env,check=True)
    raw=json.loads((output/'coverage.json').read_text())
    files=raw['files'];totals=raw['totals']
    if set(files)!={p.name for p in sources if p.suffix=='.py' and p.parent==ROOT}:
        raise ValueError('Measured file scope differs from declared root modules.')
    for name,digest in plan['source_sha256'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Source changed during coverage run.')
    summary={'version':'python-coverage-v1','created_at':datetime.now(timezone.utc).isoformat(),
             'coverage_version':PIN,'source_commit':plan['source_commit'],'scope':plan['scope'],
             'plan_sha256':sha(output/'plan.json'),'report_sha256':sha(output/'coverage.json'),
             'source_sha256':plan['source_sha256'],
             'files':len(files),'covered_lines':totals['covered_lines'],'statements':totals['num_statements'],
             'line_percent':100*totals['covered_lines']/totals['num_statements'],
             'covered_branches':totals['covered_branches'],'branches':totals['num_branches'],
             'branch_percent':100*totals['covered_branches']/totals['num_branches'],
             'per_file':{name:info['summary'] for name,info in files.items()},
             'suites_completed':2,'new_model_calls':0,
             'limitations':['Coverage measures executed code, not correctness or adequacy of test assertions.',
                            'Mocked transport and synthetic inputs do not validate providers or operational privacy.',
                            'No browser JS coverage, generated-code coverage or actual inference coverage.']}
    (output/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:summary[k] for k in ('files','covered_lines','statements','line_percent',
                                          'covered_branches','branches','branch_percent')},indent=2))
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--tool-path',type=Path);a=p.parse_args();measure(a.output,a.tool_path)
