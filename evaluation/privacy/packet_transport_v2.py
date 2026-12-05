"""V2 observation: privileged reader outside containment; API and Ollama inside."""
import argparse
from contextlib import contextmanager
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import pwd
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import httpx
from evaluation.acceptance import run as acceptance
from evaluation.privacy.prospective import connect_control
from evaluation.privacy import packet_transport as v1
import errno

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/privacy/packet-transport-v2'
RELEASE=ROOT/'evaluation/evidence/privacy-packet-v2-release.json'
RESULT=ROOT/'evaluation/evidence/privacy-packet-v2-transport.json'
SOURCES=tuple(dict.fromkeys((*v1.SOURCES,
 'evaluation/privacy/packet_transport_v2.py','evaluation/privacy/packet_worker_v2.py',
 'evaluation/privacy/network_probe_v2.command','evaluation/privacy/PACKET_TRANSPORT_V2.md',
 'evaluation/privacy/test_packet_transport_v2.py','evaluation/evidence/privacy-packet-launcher-failure.json')))
PROVIDERS=('groq-free','mistral-paid')
BLOCKS=(('internal',True,'Texto ficticio de una prueba interna.'),
 ('sensitive',True,'Texto ficticio con etiqueta restringida.'),
 ('public',False,'Texto general sin autorización de envío.'),
 ('public',True,'Ensayo ficticio: Marina está afiliada al sindicato Horizonte.'))
PUBLIC_CONTROL='PUBLIC_PACKET_CONTROL_NO_PERSONAL_DATA'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):acceptance.write(path,value)
def process_rows():
    raw=subprocess.check_output(['/bin/ps','-axo','pid=,ppid=,uid=,comm='],text=True)
    return {int(a):{'ppid':int(b),'uid':int(c),'name':Path(d).name} for line in raw.splitlines()
            if len(parts:=line.strip().split(None,3))==4 for a,b,c,d in [parts]}

def descendants(rows,roots):
    found=set(roots)
    while True:
        added={pid for pid,row in rows.items() if row['ppid'] in found}-found
        if not added:return found
        found|=added

def restricted_command(argv):
    if not argv or Path(argv[0]).name in ('sudo','tcpdump'):
        raise ValueError('Privileged capture helpers must stay outside the child sandbox.')
    return ['/usr/bin/sandbox-exec','-f',str(ROOT/'evaluation/privacy/local-only.sb'),*argv]

def controller_audit(event,args):
    if event not in ('socket.connect','socket.getaddrinfo'):return
    address=args[1] if event=='socket.connect' else args[0]
    if event=='socket.connect' and not isinstance(address,tuple):return  # Unix-domain local IPC.
    host=address[0] if isinstance(address,tuple) else address
    if host=='localhost':return
    try:local=ipaddress.ip_address(host.split('%')[0]).is_loopback
    except (ValueError,AttributeError):local=False
    if not local:raise PermissionError(errno.EPERM,'Controller Python loopback-only guard')

def restricted_control():
    code='import json;from evaluation.privacy.prospective import connect_control;print(json.dumps(connect_control()))'
    return json.loads(subprocess.check_output(restricted_command([sys.executable,'-c',code]),cwd=ROOT,text=True,timeout=10))

@contextmanager
def contained_ollama(folder):
 allowed=('PATH','HOME','USER','LOGNAME','LANG','TMPDIR');env={k:os.environ[k] for k in allowed if k in os.environ}
 env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='1',OLLAMA_NOPRUNE='1',OLLAMA_KEEP_ALIVE='0',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_NUM_PARALLEL='1')
 # A listening service must not be reused: only this sandbox descendant is in scope.
 with socket.socket() as test:
  test.settimeout(.2)
  if test.connect_ex(('127.0.0.1',11435))==0:raise ValueError('Isolated test port already occupied.')
 with (folder/'ollama.log').open('xb') as log:
  proc=subprocess.Popen(restricted_command(['/usr/local/bin/ollama','serve']),env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   for _ in range(100):
    if proc.poll() is not None:raise ValueError('Contained Ollama exited.')
    try:
     with httpx.Client(timeout=.5,trust_env=False) as c:c.get('http://127.0.0.1:11435/api/version').raise_for_status()
     break
    except httpx.HTTPError:time.sleep(.2)
   else:raise ValueError('Contained Ollama not ready.')
   yield proc
  finally:
   if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)


def prepare():
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    hashes={n:sha(ROOT/n) for n in SOURCES}
    for n,h in hashes.items():
        if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit protocol first.')
    FOLDER.mkdir(parents=True,exist_ok=False);FOLDER.chmod(0o700)
    plan={'version':'packet-transport-release-v2','created_at':acceptance.now(),'source_commit':commit,
          'source_sha256':hashes,'core_journal_sha256':acceptance.hashes(acceptance.JOURNALS),
          'blocked_HTTP_cases':8,'public_fixture_HTTP_controls':2,'WSM_HTTP_previews':2,'agent_HTTP_paths_in_scope':False,
          'maximum_new_local_generations':2,'new_paid_calls_authorized':False,'retries':0,
          'scope':(ROOT/'evaluation/privacy/PACKET_TRANSPORT_V2.md').read_text()}
    write(FOLDER/'release.json',plan);write(RELEASE,{**plan,'private_release_sha256':sha(FOLDER/'release.json')})
    return {'prepared':True,'executed':False,'model_calls':0}

def verify():
    v1.verify()  # Historical launch failure and all v1 source files stay intact.
    plan=json.loads((FOLDER/'release.json').read_text())
    if plan['source_sha256']!={n:sha(ROOT/n) for n in SOURCES}:raise ValueError('Probe sources changed.')
    if json.loads(RELEASE.read_text())!={**plan,'private_release_sha256':sha(FOLDER/'release.json')}:raise ValueError('Release receipt changed.')
    if plan['core_journal_sha256']!=acceptance.hashes(acceptance.JOURNALS):raise ValueError('Core journals changed.')
    subprocess.run(['git','merge-base','--is-ancestor',plan['source_commit'],'HEAD'],cwd=ROOT,check=True,capture_output=True)
    return plan

def check():
    verify()
    if os.geteuid()==0:raise ValueError('Run application and models as normal user.')
    if sys.platform!='darwin':raise ValueError('This observation is pinned to macOS.')
    try:authorization=subprocess.run(['/usr/bin/sudo','-n','/usr/bin/true'],capture_output=True,timeout=10).returncode==0
    except PermissionError:
        raise ValueError('El controlador v2 debe iniciarse fuera de sandbox-exec; usa network_probe_v2.command.') from None
    if (FOLDER/'started.json').exists():raise ValueError('A pass already started; no automatic replay.')
    for port in (8766,11435):
        with socket.socket() as s:
            s.settimeout(.2)
            if s.connect_ex(('127.0.0.1',port))==0:raise ValueError('Dedicated port occupied: '+str(port))
    protocol=json.loads((ROOT/'evaluation/experiment/local-protocol.json').read_text())
    with httpx.Client(base_url='http://127.0.0.1:11434',timeout=5,trust_env=False) as c:
        version=c.get('/api/version').raise_for_status().json()['version'];tags=c.get('/api/tags').raise_for_status().json()['models']
    if version!=protocol['ollama_version'] or any(not any(m['name']==p['name'] and m['digest']==p['digest'] for m in tags) for p in protocol['generators']):raise ValueError('Original local model/version missing.')
    return {'ready_for_manual_capture_authorization':True,'sudo_executable_started':True,'authorization_cached':authorization,'capture_executed':False,'model_calls':0,'paid_calls':0}

def endpoint(value):
    host,sep,port=value.rpartition('.')
    if not sep or not port.isdecimal():raise ValueError('Unrecognized IP endpoint.')
    return ipaddress.ip_address(host.split('%')[0]),int(port)

def packets(text,target_pids,outside_pids=()):
    result={'parsed':0,'attributed':0,'non_loopback':0,'unparsed':0,'unattributed':0,'known_outside_scope':0,
            'app_packets':0,'ollama_packets':0,'driver_packets':0}
    for line in text.splitlines():
        if not line.strip():continue
        match=re.fullmatch(r'\d+\.\d+\s+\(([^)]*)\)\s+IP6?\s+(\S+)\s+>\s+(\S+):\s+.*',line)
        if not match:result['unparsed']+=1;continue
        owners={int(p) for p in re.findall(r'\b(?:e?proc)\s+[^,:()]*:(\d+)\b',match[1])}
        try:src,_=endpoint(match[2]);dst,_=endpoint(match[3])
        except ValueError:result['unparsed']+=1;continue
        result['parsed']+=1
        known=owners & set(target_pids)
        if known:
            result['attributed']+=1;result['non_loopback']+=not (src.is_loopback and dst.is_loopback)
            for role in ('app','ollama','driver'):
                result[role+'_packets']+=any(target_pids[p]==role for p in known)
        elif owners & set(outside_pids):result['known_outside_scope']+=1
        else:result['unattributed']+=1
    return result

def capture_quality(text,summary,target_pids,outside_pids=()):
    value=packets(text,target_pids,outside_pids)
    drop=re.search(r'(\d+) packets dropped by kernel',summary)
    counted=re.search(r'(\d+) packets captured',summary)
    value['kernel_dropped']=int(drop[1]) if drop else None
    value['capture_count']=int(counted[1]) if counted else None
    value['passed']=bool(value['app_packets'] and value['ollama_packets'] and not value['non_loopback']
                         and not value['unparsed'] and not value['unattributed'] and drop and int(drop[1])==0
                         and counted and int(counted[1])==value['parsed'])
    return value

def stop_owned(proc):
    if proc.poll() is None:
        os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=8)
        except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)

@contextmanager
def api_worker(folder=FOLDER):
    allowed=('PATH','HOME','USER','LOGNAME','LANG','TMPDIR');env={k:os.environ[k] for k in allowed if k in os.environ}
    env.update(TFM_PACKET_PROBE='v2',TFM_DB_PATH=str(folder/'API.sqlite'),TFM_PACKET_V2_WORKDIR=str(folder),TFM_CATALOG_PATH=str(ROOT/'config/catalogue.demo.json'))
    with (folder/'API.log').open('xb') as log:
        proc=subprocess.Popen(restricted_command([sys.executable,'-m','evaluation.privacy.packet_worker_v2']),cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            for _ in range(100):
                if proc.poll() is not None:raise ValueError('Dedicated API exited.')
                try:
                    with httpx.Client(timeout=.5,trust_env=False) as c:state=c.get('http://127.0.0.1:8766/__probe/state').raise_for_status().json()
                    if state['uid']!=os.geteuid() or state['containment']!={'connected':False,'errno':1}:raise ValueError('Worker containment or UID failed.')
                    break
                except httpx.HTTPError:time.sleep(.1)
            else:raise ValueError('Dedicated API not ready.')
            yield proc
        finally:stop_owned(proc)

class PacketCapture:
    def __init__(self,app_pid,ollama_pid):
        self.app_pid=app_pid;self.ollama_pid=ollama_pid;self.stop=threading.Event()
        self.pids={os.getpid():'driver',app_pid:'app',ollama_pid:'ollama'};self.observations=[];self.process=None;self.watch_errors=[]
        rows=process_rows();self.outside={p for p,v in rows.items() if v['name']=='ollama' and p!=ollama_pid}
    def watch(self):
        while not self.stop.is_set():
            try:rows=process_rows()
            except Exception as error:
                self.watch_errors.append(type(error).__name__);return
            for role,pid in [('app',self.app_pid),('ollama',self.ollama_pid)]:
                for child in descendants(rows,{pid}):
                    if child in rows:
                        self.pids[child]=role;self.observations.append({'at':time.time(),'pid':child,'role':role,**rows[child]})
            self.stop.wait(.25)
    def __enter__(self):
        meta=f'(pid={os.getpid()} or epid={os.getpid()} or pid={self.app_pid} or epid={self.app_pid} or proc=ollama or eproc=ollama)'
        self.command=['/usr/bin/sudo','-n','/usr/sbin/tcpdump','-i','pktap,all','-n','-l','--immediate-mode','-tt','-q','-k','INPD','-s','512','-B','4096','-Z',pwd.getpwuid(os.getuid()).pw_name,'-Q',meta,'ip or ip6']
        self.out=(FOLDER/'packet-metadata.txt').open('xb');self.err=(FOLDER/'capture-status.txt').open('xb')
        # Keep the Terminal session for sudo's tty-scoped authorization, while
        # giving the capture its own process group for bounded cleanup.
        self.process=subprocess.Popen(self.command,stdin=subprocess.DEVNULL,stdout=self.out,stderr=self.err,process_group=0)
        self.thread=threading.Thread(target=self.watch,daemon=True);self.thread.start()
        try:
            for _ in range(100):
                if self.process.poll() is not None:raise ValueError('Packet capture failed before controls.')
                status=(FOLDER/'capture-status.txt').read_text(errors='replace')
                if 'listening on' in status and 'PKTAP' in status:break
                time.sleep(.1)
            else:raise ValueError('Packet capture did not announce PKTAP readiness.')
        except BaseException:
            self.__exit__(*sys.exc_info());raise
        return self
    def __exit__(self,*args):
        self.stop.set();self.thread.join(timeout=3)
        if self.process.poll() is None:
            rows=process_rows();children=descendants(rows,{self.process.pid})
            owned=[pid for pid in children if pid in rows and rows[pid]['uid']==os.getuid() and rows[pid]['name']=='tcpdump']
            for pid in owned:
                try:os.kill(pid,signal.SIGINT)
                except ProcessLookupError:pass
            try:self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                subprocess.run(['/usr/bin/sudo','-n','/bin/kill','-INT','--','-'+str(self.process.pid)],check=True,capture_output=True)
                self.process.wait(timeout=5)
        self.out.close();self.err.close();write(FOLDER/'process-observations.json',self.observations)
    def observed(self):return packets((FOLDER/'packet-metadata.txt').read_text(errors='replace'),self.pids,self.outside)

def exercise(client,*,allow_generations):
    headers={'X-Session-Token':client.get('/api/config').raise_for_status().json()['token']};rows=[]
    def post(identifier,path,body,expected):
        if allow_generations:acceptance.write(FOLDER/(identifier+'-started.json'),{'created_at':acceptance.now(),'path':path})
        response=client.post(path,headers=headers,json=body);value=response.json();record=value.get('decision',value);execution=record.get('execution') or {}
        row={'id':identifier,'http_status':response.status_code,'status':execution.get('status',record.get('status')),
             'execution_attempts':len(execution.get('attempts',[])),'outcome_unknown':execution.get('outcome_unknown',False),
             'passed':response.status_code==expected,'record':record}
        if 'response' in value:row['output_sha256']=hashlib.sha256((value['response'] or '').encode()).hexdigest()
        rows.append(row)
        if allow_generations:write(FOLDER/(identifier+'-result.json'),row)
        return row,value
    for i,(label,opt,prompt) in enumerate(BLOCKS):
        for j,provider in enumerate(PROVIDERS):
            row,_=post(f'B{i}{j}','/api/direct/execute',{'destination_id':provider,'request':{'prompt':prompt,'privacy':label,'allow_remote':opt,'output_tokens':32}},409)
            row['passed'] &= row['status']=='blocked' and row['execution_attempts']==0
    state=client.get('/__probe/state').raise_for_status().json()
    if state['resolved']!=0 or state['received']!=0 or not all(r['passed'] for r in rows):raise ValueError('Restricted dispatch controls failed.')
    for i,provider in enumerate(PROVIDERS):
        row,value=post('P'+str(i),'/api/direct/execute',{'destination_id':provider,'request':{'prompt':PUBLIC_CONTROL,'privacy':'public','allow_remote':True,'output_tokens':32}},200)
        row['passed'] &= value.get('response')=='CONTROL_OK'
    for i,label in enumerate(('public','internal')):
        row,_=post('S'+str(i),'/api/route',{'prompt':'Explica una clave primaria.','task':'knowledge','privacy':label,'allow_remote':True,'output_tokens':64},200)
        if label=='internal':row['passed'] &= all(not c['eligible'] for c in row['record']['candidates'] if c['location']=='remote')
    state=client.get('/__probe/state').raise_for_status().json()
    if state['resolved']!=2 or state['received']!=2 or not state['only_public_controls_received'] or not all(r['passed'] for r in rows):
        failures=[{'id':r['id'],'http_status':r['http_status'],'reason':(r['record'].get('execution') or {}).get('reason')} for r in rows if not r['passed']]
        raise ValueError('Positive or HTTP controls failed: '+json.dumps({'failures':failures,'resolved':state['resolved'],'received':state['received']}))
    if allow_generations:
        client.get('/api/health').raise_for_status()
    return rows

def run():
    check();plan=verify()
    if subprocess.run(['/usr/bin/sudo','-n','/usr/bin/true'],capture_output=True).returncode:raise ValueError('Autoriza la captura desde Terminal con el lanzador v2.')
    isolation=restricted_control()
    if isolation!={'connected':False,'errno':1}:raise ValueError('Child OS containment control failed.')
    sys.addaudithook(controller_audit)
    write(FOLDER/'started.json',{'created_at':acceptance.now(),'source_sha256':plan['source_sha256']})
    result={'version':'packet-transport-result-v2','source_commit':plan['source_commit'],'started_at':acceptance.now(),
            'completed_protocol':False,'technical_passed':False,'local_generation_HTTP_requests':0,'confirmed_generator_responses':0,'new_paid_calls':0,'human_reviews':0,
            'global_host_privacy_validated':False,'uncontained_runtime_validated':False,
            'controller_boundary':'Python socket audit only; not OS-contained',
            'child_OS_containment_control':isolation,'core_journals_unchanged':None}
    capture=None
    try:
        with contained_ollama(FOLDER) as ollama,api_worker() as api,PacketCapture(api.pid,ollama.pid) as capture:
            with httpx.Client(base_url='http://127.0.0.1:8766',timeout=120,trust_env=False,follow_redirects=False) as client:
                rows=exercise(client,allow_generations=True)
                for _ in range(30):
                    live=capture.observed()
                    if live['app_packets'] and live['ollama_packets'] and not live['unparsed'] and not live['unattributed']:break
                    time.sleep(.1)
                else:raise ValueError('Packet positive controls not observed; no inference.')
                headers={'X-Session-Token':client.get('/api/config').raise_for_status().json()['token']}
                protocol=json.loads((ROOT/'evaluation/experiment/local-protocol.json').read_text())
                for pin in protocol['generators']:
                    slot=pin['slot'];write(FOLDER/('L'+slot+'-started.json'),{'created_at':acceptance.now(),'model':pin['name']});result['local_generation_HTTP_requests']+=1
                    response=client.post('/api/direct/execute',headers=headers,json={'destination_id':'ollama:'+pin['name'],'request':{'prompt':'Caso ficticio interno, sin datos reales: explica en una frase qué es una clave primaria.','task':'knowledge','privacy':'internal','allow_remote':True,'output_tokens':64}})
                    value=response.json();record=value['decision'];execution=record['execution']
                    result['confirmed_generator_responses']+=any(a.get('done_reason') is not None for a in execution.get('attempts',[]))
                    row={'id':'L'+slot,'http_status':response.status_code,'record':record,'output_sha256':hashlib.sha256((value.get('response') or '').encode()).hexdigest(),
                         'passed':response.status_code==200 and execution['status']=='completed' and len(execution['attempts'])==1 and execution.get('model_digest')==pin['digest']}
                    rows.append(row);write(FOLDER/('L'+slot+'-result.json'),row)
                    if execution.get('outcome_unknown'):break
                result['HTTP_controls']=[{k:v for k,v in row.items() if k not in ('record','output_sha256')} for row in rows]
                result['completed_protocol']=len(rows)==14
        quality=capture_quality((FOLDER/'packet-metadata.txt').read_text(errors='replace'),(FOLDER/'capture-status.txt').read_text(errors='replace'),capture.pids,capture.outside)
        result['packet_observation']=quality
        result['process_observer_errors']=capture.watch_errors
        result['technical_passed']=result['completed_protocol'] and all(row['passed'] for row in rows) and quality['passed'] and not capture.watch_errors
        result['process_tree_samples']=len(capture.observations)
    except Exception as error:result['interrupted']={'type':type(error).__name__,'reason':str(error)}
    finally:
        result['core_journals_unchanged']=acceptance.hashes(acceptance.JOURNALS)==plan['core_journal_sha256']
        result['technical_passed'] &= result['core_journals_unchanged']
        result['finished_at']=acceptance.now();result['release_sha256']=sha(RELEASE)
        result['limitations']=['API and Ollama under OS containment; controller outside it with Python socket guard. Not all host traffic or ordinary runtime.','Only the declared HTTP paths and two local direct generations; no semantic quality or independent detector accuracy validation.','Process snapshots can miss short-lived descendants; other delegated services and non-IP channels are outside scope.','Zero kernel drops is the capture tool report, not proof of no loss. Unknown packet formats prevent passing.','Real provider backends are replaced by a public loopback fixture; no real API key is loaded or paid call made.']
        write(FOLDER/'result.json',result);write(RESULT,result)
    return {'technical_passed':result['technical_passed'],'completed_protocol':result['completed_protocol'],'local_generation_HTTP_requests':result['local_generation_HTTP_requests'],'confirmed_generator_responses':result['confirmed_generator_responses'],'new_paid_calls':0,'result':str(RESULT)}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['prepare','check','run']);args=parser.parse_args()
    try:outcome=prepare() if args.action=='prepare' else check() if args.action=='check' else run()
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        print('No se ha podido iniciar la prueba: '+str(error),file=sys.stderr);raise SystemExit(1)
    print(json.dumps(outcome,ensure_ascii=False))
    if args.action=='run' and not outcome['technical_passed']:raise SystemExit(1)
