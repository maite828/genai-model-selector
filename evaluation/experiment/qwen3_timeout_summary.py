"""Offline aggregation of the recorded Qwen3 timeout and three never-attempted cases. No inference or recovery mutation."""
import json,sys
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R))
from evaluation.experiment import qwen3_characterization as q,capture,summarize,configuration as cfg
f=R/'data/qwen3/p1-reasoning';plan,p,cs,rows=q.load(f)
a=capture.read_lines(f/'journal.jsonl');b=capture.read_lines(f/'remaining-after-timeout/journal.jsonl');es=a+b
rr=[e for e in es if e['event']=='result'];starts=[e for e in es if e['event']=='started']
assert len(rr)==len(starts)==20 and len({e['assignment_id'] for e in starts})==20
assert {e['assignment_id'] for e in starts}=={r['assignment_id'] for r in rows}
rs=[e['result'] for e in rr];checks=[r['reference_check'] for r in rs if r['reference_check']]
assert sum(r['outcome_unknown'] for r in rs)==1 and rr[16]['case_id']=='P1-R17'
loaded=[m for r in rs for m in r['ollama_loaded_after'].get('models') or [] if m['name']==q.MODEL]
s={'planned':20,'results':20,'not_attempted':0,'completed':sum(r['status']=='completed' for r in rs),'outcome_unknown':1,'statuses':dict(Counter(r['status'] for r in rs)),'truncated':sum(r['truncated'] for r in rs),'json_checks':{'with_text':len(checks),'valid_object':sum(c['json_object_valid'] for c in checks),'exact_keys':sum(c['exact_keys'] for c in checks),'full_structural_coverage':sum(c['coverage_level']==3 for c in checks),'all_reference_values_match':sum(c['all_reference_values_match'] for c in checks)},'wall_seconds':summarize.distribution([r['wall_seconds'] for r in rs]),'reported_eval_count':summarize.distribution([r['provider_metrics']['eval_count'] for r in rs]),'thinking_present':sum(r['thinking_present'] is True for r in rs),'ollama_reported_model_allocation_bytes':summarize.distribution([x['size'] for x in loaded]),'ollama_reported_vram_allocation_bytes':summarize.distribution([x['size_vram'] for x in loaded]),'host_memory_bytes':[17179869184],'memory_available_bytes':None,'reasoning_tokens':None,'answer_tokens':None,'Q_IA':None}
original=json.loads((R/'data/mistral/p1-reasoning/result.json').read_text())
report={'version':'qwen3-public-reasoning-evidence-v2','created_at':capture.now(),'source_commit':plan['source_commit'],'source_sha256':plan['source_sha256'],'plan_sha256':cfg.sha(f/'plan.json'),'journal_sha256':cfg.sha(f/'journal.jsonl'),'remaining_journal_sha256':cfg.sha(f/'remaining-after-timeout/journal.jsonl'),'recovery_record_sha256':cfg.sha(f/'remaining-after-timeout/recovery.json'),'protocol':p,'summary':s,'all_assignments_have_results':True,'all_outcomes_known':False,'descriptive_comparison':{'original_locals':original['local_descriptive_comparison'],'mistral':original['summary']['json_checks']},'extra_local_control_inferences':2,'additional_candidate_P1_inferences':20,'original_local_430_changed':False,'remote_api_calls':0,'P2_P3_inference_calls':0,'human_reviews':0,'production_model_replaced':False,'catalogue_activated':False,'energy_kwh':None,'emissions_gco2e':None,'complete_cost_eur':None,'timeout_case':'P1-R17','recovery':'Outcome unknown retained. No replay. Ollama reported no loaded models before archiving the global marker; only never-attempted P1-R18..20 ran under the same source and payload policy. Separate journal, hashed recovery record.','limitations':['Post-diagnostic candidate, not independent final P3.','Different architecture, sampling, context and output cap from original locals; no causal equal-compute claim.','Typed reference matches are not semantic Q_IA or absence of critical errors.','One timeout without recoverable response is retained in denominator 20.','Wall time includes timeout; loaded allocation is not physical RAM/RSS.','No reasoning/answer token split, energy or complete cost measured.','Recovery pause and warm/thermal state are uncontrolled.']}
existing=json.loads((f/'result.json').read_text())
for key in ('summary','source_commit','plan_sha256','journal_sha256','remaining_journal_sha256','recovery_record_sha256','protocol'):
    if report[key]!=existing[key]:raise ValueError('Recorded summary does not match preserved evidence: '+key)

print(json.dumps(s,indent=2))
