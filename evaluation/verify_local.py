"""Two local integration checks; not a quality benchmark or calibration dataset."""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import subprocess
from datetime import datetime, timezone

import httpx

ROOT = Path(__file__).resolve().parents[1]


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = ROOT / 'data' / 'verification-v02' / stamp
    out.mkdir(parents=True)
    sources = [p for pattern in ('*.py', 'src/*', 'config/*.json', 'index.html', 'package*.json', 'requirements.lock')
               for p in ROOT.glob(pattern) if p.is_file()]
    sources.append(Path(__file__).resolve())
    record = {'created_at': stamp, 'purpose': 'local integration smoke; not quality calibration',
              'base_commit': command('git', 'rev-parse', 'HEAD'), 'working_tree_modified': bool(command('git', 'status', '--porcelain')),
              'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
              'platform': platform.platform(), 'python': platform.python_version(),
              'versions': {p: version(p) for p in ('fastapi', 'httpx', 'langgraph', 'pydantic', 'uvicorn')},
              'hardware': {k: command('/usr/sbin/sysctl', '-n', k) for k in ('hw.model', 'hw.memsize', 'machdep.cpu.brand_string')},
              'checks': []}
    target = out / 'verification.json'
    try:
        with httpx.Client(trust_env=False, timeout=190) as client:
            config = client.get('http://127.0.0.1:8765/api/config').raise_for_status().json()
            assert config['api_budget_eur'] == 0 and config['remote_execution'] is False
            record['catalog_sha256'] = config['catalog_sha256']
            record['catalog_mode'] = config['catalog_mode']
            record['policy'] = config['execution_policy']
            record['ollama_version'] = client.get('http://127.0.0.1:11434/api/version').raise_for_status().json()
            record['installed_models'] = client.get('http://127.0.0.1:11434/api/tags').raise_for_status().json()
            for profile, fmt, prompt, expected in [
                ('cost', 'text', 'Responde exactamente con la palabra LISTO.', 'local-small'),
                ('quality', 'json', 'Devuelve un objeto JSON con una sola propiedad: "estado", con valor "LISTO".', 'local-large')]:
                payload = {'prompt': prompt, 'profile': profile, 'expected_format': fmt,
                           'privacy': 'internal', 'allow_remote': False, 'output_tokens': 64}
                response = client.post('http://127.0.0.1:8765/api/execute', json=payload,
                                       headers={'x-session-token': config['token']})
                data = response.json()
                decision = data.get('decision', {})
                check = {'profile': profile, 'format': fmt, 'http_status': response.status_code,
                         'decision': decision, 'response_sha256': hashlib.sha256(data.get('response', '').encode()).hexdigest()}
                record['checks'].append(check)
                target.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
                assert response.status_code == 200, f'{profile}: HTTP {response.status_code}'
                assert decision['execution']['status'] == 'completed'
                assert decision['selected']['id'] == expected
                assert decision['execution']['done_reason'] == 'stop'
                check['advisory_content_match'] = (data['response'].strip() == 'LISTO' if fmt == 'text'
                                                 else json.loads(data['response']) == {'estado': 'LISTO'})
                print(profile, 'OK', decision['execution']['model'], decision['execution']['latency_ms'], 'ms', flush=True)
        record['status'] = 'integration_passed'
    except Exception as error:
        record['status'] = 'failed'
        record['failure_type'] = type(error).__name__
        raise
    finally:
        target.write_text(json.dumps(record, indent=2, ensure_ascii=False)+'\n')
        print(target, flush=True)


if __name__ == '__main__':
    main()
