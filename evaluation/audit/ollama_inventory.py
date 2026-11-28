"""Audit installed local models against public registry metadata, without downloading weights.

--hash-weights reads installed blobs in bounded chunks; never changes models/settings.
"""
import argparse,hashlib,json,re,shutil,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from evaluation.improvement.pilot import MODELS,write,sha,now

def audit(out,hash_weights=False,models=None):
    models=tuple(MODELS if models is None else models)
    if not 1<=len(models)<=8 or len(set(models))!=len(models) or any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*:[a-zA-Z0-9._-]+",m) for m in models):
        raise ValueError("invalid_model_selection")
    result={'created_at':now(),'source_sha256':sha(Path(__file__)),'hash_weights_requested':hash_weights,
      'models_or_configuration_changed':False,'inference_calls':0,'models':[]}
    with httpx.Client(timeout=20,trust_env=False,follow_redirects=False) as client:
        result['ollama_version']=client.get('http://127.0.0.1:11434/api/version').raise_for_status().json()['version']
        tags=client.get('http://127.0.0.1:11434/api/tags').raise_for_status().json()['models']
        result['initial_runners']=client.get('http://127.0.0.1:11434/api/ps').raise_for_status().json()
        for name in models:
            entry=next(m for m in tags if m['name']==name);family,_,tag=name.partition(':')
            show=client.post('http://127.0.0.1:11434/api/show',json={'model':name}).raise_for_status().json()
            if 'cloud' in name or any(x.get(k) for x in (entry,show) for k in ('remote_host','remote_model')):raise ValueError('local_model_required')
            response=client.get('https://registry.ollama.ai/v2/library/'+family+'/manifests/'+tag,
                  headers={'Accept':'application/vnd.docker.distribution.manifest.v2+json'}).raise_for_status()
            manifest=response.json();registry_digest=hashlib.sha256(response.content).hexdigest()
            row={'name':name,'local_digest':entry['digest'],'registry_manifest_sha256':registry_digest,
                'manifest_matches':entry['digest']==registry_digest,'details':show['details'],'capabilities':show.get('capabilities'),
                'parameters_declared':show.get('parameters'),'system_length':len(show.get('system','')),
                'system_sha256':hashlib.sha256(show.get('system','').encode()).hexdigest(),
                'template_sha256':hashlib.sha256(show['template'].encode()).hexdigest()}
            template=next(l for l in manifest['layers'] if l['mediaType']=='application/vnd.ollama.image.template')
            row['template_matches']=row['template_sha256']==template['digest'].split(':')[1]
            system=next((l for l in manifest['layers'] if l['mediaType']=='application/vnd.ollama.image.system'),None)
            row['system_matches']=row['system_sha256']==system['digest'].split(':')[1] if system else row['system_length']==0
            row['declared_context_length']={k:v for k,v in show.get('model_info',{}).items() if k.endswith('.context_length')}
            if hash_weights:
                layer=next(l for l in manifest['layers'] if l['mediaType']=='application/vnd.ollama.image.model')
                line=next(l for l in show['modelfile'].splitlines() if l.startswith('FROM '))
                blob=Path(line[5:].strip().strip('"')).resolve()
                if blob.name!='sha256-'+layer['digest'].split(':')[1] or blob.stat().st_size!=layer['size']:
                    row['weights_match']=False
                else:
                    h=hashlib.sha256();started=time.perf_counter()
                    with blob.open('rb') as stream:
                        while chunk:=stream.read(8*1024*1024):h.update(chunk)
                    row.update(weights_sha256=h.hexdigest(),weights_match=h.hexdigest()==layer['digest'].split(':')[1],
                               weight_size=layer['size'],hash_seconds=round(time.perf_counter()-started,3))
            result['models'].append(row)
            write(out/(family+'.show.json'),show);write(out/(family+'.registry_manifest.json'),manifest)
    cli=shutil.which('ollama');result['cli_binary']=str(Path(cli).resolve()) if cli else None
    pids=subprocess.run(['lsof','-nP','-t','-iTCP:11434','-sTCP:LISTEN'],capture_output=True,text=True)
    result['server_binaries']=[]
    for pid in set(pids.stdout.split()):
        if pid.isdigit():result['server_binaries'].append(subprocess.run(['ps','-p',pid,'-o','comm='],capture_output=True,text=True).stdout.strip())
    result['memory_bytes']=int(subprocess.check_output(['sysctl','-n','hw.memsize'],text=True))
    result['os_version']=subprocess.check_output(['sw_vers','-productVersion'],text=True).strip()
    write(out/'inventory.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--hash-weights',action='store_true');p.add_argument('--models',nargs='+');args=p.parse_args()
    out=ROOT/'data/audit'/datetime.now(timezone.utc).strftime('inventory_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
    result=audit(out,args.hash_weights,args.models)
    print(json.dumps({'folder':str(out),'ollama_version':result['ollama_version'],'models':[{k:v for k,v in m.items() if k.endswith('matches') or k in ('name','weights_match')} for m in result['models']]},ensure_ascii=False))
