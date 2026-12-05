"""Read-only reconciliation of existing packet/HTTP records; never replay a probe."""
import hashlib
import json
from evaluation.privacy import packet_transport_v2 as probe

def report():
    plan=probe.verify();folder=probe.FOLDER
    result=json.loads((folder/'result.json').read_text())
    assert result==json.loads(probe.RESULT.read_text())
    assert result['release_sha256']==probe.sha(probe.RELEASE)
    assert json.loads((folder/'started.json').read_text())['source_sha256']==plan['source_sha256']
    observations=json.loads((folder/'process-observations.json').read_text())
    processes={row['pid']:row for row in observations}
    roots={role:[r for r in processes.values() if r['role']==role and r['ppid'] not in processes] for role in ('app','ollama')}
    assert all(len(v)==1 for v in roots.values())
    parents={v[0]['ppid'] for v in roots.values()};assert len(parents)==1
    uids={v[0]['uid'] for v in roots.values()};assert len(uids)==1 and next(iter(uids))>0
    roles={pid:row['role'] for pid,row in processes.items()};roles[parents.pop()]='driver'
    packets=probe.capture_quality((folder/'packet-metadata.txt').read_text(),(folder/'capture-status.txt').read_text(),roles)
    assert packets==result['packet_observation'] and packets['passed']
    expected=[f'B{i}{j}' for i in range(4) for j in range(2)]+['P0','P1','S0','S1','LA','LB']
    rows={name:json.loads((folder/(name+'-result.json')).read_text()) for name in expected}
    assert {r['id'] for r in result['HTTP_controls']}==set(expected)
    assert all(r['passed'] for r in rows.values())
    for name in expected[:8]:
        value=rows[name];execution=value['record']['execution']
        assert value['http_status']==409 and execution['status']=='blocked' and execution['reason']=='privacy_or_selection_blocked' and execution['attempts']==[]
    for name in ('P0','P1'):
        value=rows[name];execution=value['record']['execution']
        assert value['http_status']==200 and execution['status']=='completed' and len(execution['attempts'])==1
        assert execution['endpoint_host']=='127.0.0.1' and execution['reserved_eur']==0
        assert value['output_sha256']==hashlib.sha256(b'CONTROL_OK').hexdigest()
    assert all(not c['eligible'] for c in rows['S1']['record']['candidates'] if c['location']=='remote')
    pins=json.loads((probe.ROOT/'evaluation/experiment/local-protocol.json').read_text())['generators'];models=[]
    for pin in pins:
        value=rows['L'+pin['slot']];execution=value['record']['execution']
        assert value['http_status']==200 and execution['status']=='completed' and len(execution['attempts'])==1
        assert execution['model_digest']==pin['digest'] and execution['model']==pin['name']
        assert execution['done_reason']=='stop' and 0<execution['output_tokens']<=64 and execution['context_tokens']==4096
        models.append({'name':pin['name'],'digest':pin['digest'],'output_tokens':execution['output_tokens'],'completed':True,'semantic_quality_scored':False})
    assert result['completed_protocol'] and result['technical_passed'] and result['local_generation_HTTP_requests']==2 and result['confirmed_generator_responses']==2
    assert result['new_paid_calls']==0 and result['human_reviews']==0 and result['core_journals_unchanged']
    assert result['child_OS_containment_control']=={'connected':False,'errno':1} and result['process_observer_errors']==[]
    files=['release.json','started.json','result.json','packet-metadata.txt','capture-status.txt','process-observations.json']
    files+=[name+suffix for name in expected for suffix in ('-started.json','-result.json')]
    return {'version':'packet-v2-read-only-audit-v1','source_commit':result['source_commit'],
        'release_sha256':probe.sha(probe.RELEASE),'public_result_sha256':probe.sha(probe.RESULT),
        'private_sha256':{name:probe.sha(folder/name) for name in files},
        'raw_packet_recomputation_matches':True,'HTTP_records_reconciled':14,'blocked_before_attempt':8,
        'public_loopback_controls':2,'WSM_previews':2,'local_generations':models,'packet_observation':packets,
        'API_and_Ollama_logged_uid_nonroot_and_equal':True,'core_journals_unchanged':True,
        'new_model_calls_during_audit':0,'new_paid_calls':0,'human_reviews':0,
        'scope':'AI-assisted read-only engineering reconciliation on existing records, using the released parser. Not independent detector or global-host validation.',
        'global_host_privacy_validated':False,'ordinary_uncontained_runtime_validated':False}

if __name__=='__main__':print(json.dumps(report(),ensure_ascii=False,indent=2))
