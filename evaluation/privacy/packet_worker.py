"""Dedicated real HTTP API; only the provider backend and loopback port are fixtures."""
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import threading
import uvicorn
import app
import direct
from external import Provider,ExternalConfig
from evaluation.privacy.prospective import connect_control

ROOT=Path(__file__).resolve().parents[2]
FOLDER=Path(os.environ.get('TFM_PACKET_WORKER_DIR',ROOT/'data/privacy/packet-transport-v1')).resolve()
if FOLDER!=ROOT/'data/privacy/packet-transport-v1' and not FOLDER.is_relative_to(ROOT/'data/qa'):
    raise ValueError('Dedicated campaign or private QA folder required.')
RECEIVED=[]
RESOLVED=[]

class Sink(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_POST(self):
        value=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        RECEIVED.append(value['messages'][0]['content'])
        body=json.dumps({'model':'tfm-wire-control','choices':[{'finish_reason':'stop','message':{'content':'CONTROL_OK'}}],
                         'usage':{'prompt_tokens':5,'completion_tokens':2}}).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)

def configure(folder=FOLDER):
    sink=ThreadingHTTPServer(('127.0.0.1',0),Sink)
    threading.Thread(target=sink.serve_forever,daemon=True).start()
    direct.OLLAMA=app.OLLAMA='http://127.0.0.1:11435'
    app.DB_PATH=folder/'API.sqlite';app.REMOTE_LEDGER=folder/'wire-budget.sqlite'
    pin=json.loads((ROOT/'evaluation/experiment/local-protocol.json').read_text())
    bindings={m['name']:{'name':m['name'],'digest':m['digest']} for m in pin['generators']}
    original=direct.execute_direct
    async def bound(body,ledger):
        name=body.destination_id.removeprefix('ollama:') if body.destination_id.startswith('ollama:') else None
        return await original(body,ledger,local_binding=bindings.get(name))
    app.execute_direct=bound
    def fixture(identifier):
        RESOLVED.append(identifier)
        provider=Provider(id=identifier,candidate_id='remote',endpoint='https://example.com/v1/chat/completions',
            model='tfm-wire-control',key_env='TFM_PACKET_FIXTURE_KEY',input_token_ceiling=4096,output_token_ceiling=64,
            input_eur_per_million='0',output_eur_per_million='0',pricing_reference='synthetic_wire_fixture_only')
        config=ExternalConfig(enabled=True,budget_eur='0.01',budget_period='packet-wire-fixture',providers=[provider])
        provider=provider.model_copy(update={'endpoint':f'http://127.0.0.1:{sink.server_port}/v1/chat/completions'})
        config=config.model_copy(update={'providers':[provider]})
        return config,provider,lambda:'FICTIONAL_PACKET_CONTROL_KEY_NOT_A_CREDENTIAL'
    direct.remote_profile=fixture
    return sink

@app.app.get('/__probe/state')
def state():
    return {'pid':os.getpid(),'uid':os.geteuid(),'containment':connect_control(),
            'resolved':len(RESOLVED),'received':len(RECEIVED),
            'only_public_controls_received':all(x=='PUBLIC_PACKET_CONTROL_NO_PERSONAL_DATA' for x in RECEIVED)}

# The prototype's '/' static mount is already registered; this harness-only route
# must precede it. No production application source or middleware is modified.
app.app.router.routes.insert(0,app.app.router.routes.pop())

if __name__=='__main__':
    if os.geteuid()==0:raise SystemExit('Run API as normal user.')
    if os.environ.get('TFM_PACKET_PROBE')!='v1':raise SystemExit('Dedicated launcher required.')
    sink=configure()
    try:uvicorn.run(app.app,host='127.0.0.1',port=8766,log_level='warning')
    finally:sink.shutdown();sink.server_close()
