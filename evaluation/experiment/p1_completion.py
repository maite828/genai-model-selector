"""Join the complete P1 assessment components; never activate costs or a catalogue."""
import argparse
import json
from pathlib import Path

from catalogue import TASKS
from evaluation.experiment import capture,configuration as cfg,quality_ledger,p1_single_judge,reasoning_resolution,quote_evidence
ROOT=Path(__file__).resolve().parents[2]
OPEN=quote_evidence.OUTPUT
REASON=ROOT/'data/experiment/p1_reasoning_quality_v2'
CODE=ROOT/'data/experiment/p1_code_quality'
PROFILE=ROOT/'data/experiment/p1_quality_ledger_v2'


def checked_path(root,name):
 path=(Path(root)/name).resolve()
 if not path.is_relative_to(Path(root).resolve()):raise ValueError('Evidence path leaves workspace.')
 return path

def build(open_summary,open_rows,code_rows,reason_rows,cases,originals):
 if not open_summary['completed'] or open_summary['unique_P1_answers_attempted']!=120 or open_summary['api_calls_P1']!=121 or not open_summary['control_summary']['passed']:
  raise ValueError('The complete uniform single-answer pass and strict controls are required.')
 result=quality_ledger.build(cases,originals,[open_rows,code_rows,reason_rows])
 result.update(version='p1-quality-ledger-v2',source_protocol=open_summary['version'],open_control_summary=open_summary['control_summary'],open_api_calls=open_summary['api_calls_P1'],unique_open_answers_attempted=120)
 result['primary_assessor_by_family'].update(reasoning='Codex-assisted inspection with disclosed R17 representation amendment',**{family:'Mistral v4, single-answer uniform pass with objective format checks' for family in ('knowledge','summary','writing')})
 result['candidate']['version']='p1-five-family-quality-candidate-v2'
 result['limitations']+=['R17 representation was amended after P1 exposure; original typed benchmark unchanged.','No earlier open-family pass is pooled into this profile.']
 return result

def export(folder=PROFILE):
 folder=Path(folder);source=ROOT/'data/experiment/p1_prepared'
 summary,open_rows=quote_evidence.report()
 stored=json.loads((OPEN/'result.json').read_text())
 for key in ('version','summary','models','control_summary','preprocessing','parent_source_sha256','preprocessor_sha256'):
  if stored[key]!=summary[key]:raise ValueError('Preprocessing receipt differs from the frozen report.')
 remote_grades=json.loads((OPEN/'grades.json').read_text())
 if open_rows!=remote_grades:raise ValueError('Open grades differ from the frozen report.')
 code_public=json.loads((ROOT/'evaluation/evidence/p1-code-quality.json').read_text())
 if cfg.sha(CODE/'grades.json')!=code_public['private_grades_sha256']:raise ValueError('Original code grades changed.')
 reason_plan=json.loads((REASON/'plan.json').read_text());reason_result=json.loads((REASON/'result.json').read_text())
 if reason_plan['version']!=reasoning_resolution.VERSION or reason_result['plan_sha256']!=cfg.sha(REASON/'plan.json') or reason_result['annotations_sha256']!=cfg.sha(REASON/'annotations.json'):raise ValueError('Reasoning receipt changed.')
 for name,h in reason_plan['source_sha256'].items():
  if cfg.sha(checked_path(ROOT,name))!=h:raise ValueError('Reasoning source changed.')
 packets=json.loads((REASON/'packets.json').read_text());annotations={a['assignment_id']:a for a in json.loads((REASON/'annotations.json').read_text())}
 if cfg.sha(REASON/'packets.json')!=reason_plan['packet_sha256']:raise ValueError('Reasoning originals changed.')
 expected=[reasoning_resolution.assess(p,annotations[p['assignment_id']]) for p in packets]
 reason_rows=json.loads((REASON/'grades.json').read_text())
 for actual,assessment in zip(reason_rows,expected,strict=True):
  if any(actual[k]!=assessment[k] for k in assessment):raise ValueError('Reasoning grade differs from the frozen assessment.')
 code_rows=json.loads((CODE/'grades.json').read_text())
 cases={c['id']:c for c in json.loads((source/'p1.cases.json').read_text())['cases']}
 originals={e['assignment_id']:e for e in capture.read_lines(source/'capture-journal.jsonl') if e['event']=='result'}
 result=build(summary,open_rows,code_rows,reason_rows,cases,originals)
 paths=[source/'capture-journal.jsonl',OPEN/'result.json',OPEN/'grades.json',CODE/'grades.json',REASON/'plan.json',REASON/'annotations.json',REASON/'grades.json',Path(__file__),Path(quote_evidence.__file__)]
 paths.extend(checked_path(ROOT,name) for name in summary['parent_source_sha256'])
 result['source_sha256']={str(path.relative_to(ROOT)):cfg.sha(path) for path in paths}
 result['created_at']=capture.now();result['new_model_calls']=0
 folder.mkdir(parents=True,exist_ok=False)
 capture.write_new(folder/'result.json',result);capture.write_new(folder/'grades.json',open_rows+code_rows+reason_rows)
 return result

def selected(root=ROOT):
 root=Path(root);path=root/'data/experiment/quality-selection.json'
 if not path.exists():return None
 selection=json.loads(path.read_text())
 if selection['version']!='p1-quality-selection-v1' or selection['protocol'] not in (p1_single_judge.VERSION,quote_evidence.VERSION):raise ValueError('Unsupported quality selection.')
 report=checked_path(root,selection['report_path']);grades=checked_path(root,selection['grades_path'])
 if cfg.sha(report)!=selection['report_sha256'] or cfg.sha(grades)!=selection['grades_sha256']:raise ValueError('Selected quality receipt changed.')
 value=json.loads(report.read_text())
 if value['version']!='p1-quality-ledger-v2' or value['source_protocol']!=selection['protocol']:raise ValueError('Selected protocol differs.')
 if any(value.get(k)!=v for k,v in {'planned':200,'accounted':200,'rated':200,'unrated':0,'all_cells_twenty_rated':True}.items()):raise ValueError('Incomplete selected quality.')
 if set(value['models'])!={'A','B'} or any(set(cells)!=set(TASKS) or any(c['planned']!=20 or c['rated']!=20 or c['unrated']!=0 for c in cells.values()) for cells in value['models'].values()):raise ValueError('Incomplete family coverage.')
 gate=value['open_control_summary']
 if not gate['passed'] or any(gate.get(k)!=v for k,v in {'total':12,'ordinary':9,'eligible_ordinary':9,'c_exact':9,'cov_exact':9,'i_exact':9,'clarity_in_range':9,'central_error_controls_detected':3,'unusable_references_abstained':3}.items()):raise ValueError('Strict control evidence missing.')
 for name,h in value['source_sha256'].items():
  if cfg.sha(checked_path(root,name))!=h:raise ValueError('Selected quality source changed.')
 return value

def select_quality(folder=PROFILE):
 folder=Path(folder).resolve();report=json.loads((folder/'result.json').read_text())
 if not report['all_cells_twenty_rated'] or report['rated']!=200:raise ValueError('All 200 ratings are required for consolidation.')
 selection={'version':'p1-quality-selection-v1','protocol':report['source_protocol'],'selected_at':capture.now(),'report_path':str((folder/'result.json').relative_to(ROOT)),'report_sha256':cfg.sha(folder/'result.json'),'grades_path':str((folder/'grades.json').relative_to(ROOT)),'grades_sha256':cfg.sha(folder/'grades.json')}
 capture.write_new(ROOT/'data/experiment/quality-selection.json',selection)
 selected()  # Verify the exact same bound state consumed by the application.
 receipt={'version':'accepted-P1-quality-v2','controls_passed':True,'all_five_families_complete':True,'planned':200,'rated':200,'unrated':0,'profile_sha256':selection['report_sha256'],'selection_sha256':cfg.sha(ROOT/'data/experiment/quality-selection.json'),'quality_kind':'AI-estimated','independent_human_validation':False,'academic_approval_claimed':False,'cost_profiles_accepted':False,'catalogue_activated':False,'P2_P3_released':False}
 capture.write_new(ROOT/'data/experiment/accepted-quality.json',receipt)
 return receipt

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['export','select']);a=p.parse_args();r=export() if a.action=='export' else select_quality();print(json.dumps({k:r[k] for k in ('planned','rated','unrated','all_cells_twenty_rated','all_five_families_complete') if k in r}))
