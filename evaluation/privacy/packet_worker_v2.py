"""V2 bootstrap: unchanged API fixture inside its own OS containment boundary."""
import os
from pathlib import Path
from evaluation.privacy import packet_worker as worker

ROOT=Path(__file__).resolve().parents[2]

if __name__=='__main__':
    if os.geteuid()==0 or os.environ.get('TFM_PACKET_PROBE')!='v2':
        raise SystemExit('Normal user and v2 launcher required.')
    folder=Path(os.environ['TFM_PACKET_V2_WORKDIR']).resolve()
    if folder!=ROOT/'data/privacy/packet-transport-v2' and not folder.is_relative_to(ROOT/'data/qa'):
        raise SystemExit('Dedicated v2 campaign or private QA folder required.')
    sink=worker.configure(folder)
    try:worker.uvicorn.run(worker.app.app,host='127.0.0.1',port=8766,log_level='warning')
    finally:sink.shutdown();sink.server_close()
