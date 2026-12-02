"""Run the prototype with its private Mistral configuration; no budget reset."""
import os
import sys
from external import ROOT
from mistral_setup import CONFIG_PATH,read_key

from operational_catalogue import use_operational_catalogue

if __name__=='__main__':
    if not CONFIG_PATH.is_file():raise SystemExit('Primero configura Mistral con mistral_setup.py configure.')
    key=read_key()
    if not key:raise SystemExit('Falta la clave privada local.')
    os.chdir(ROOT);os.environ['MISTRAL_API_KEY']=key;os.environ['TFM_EXTERNAL_CONFIG']=str(CONFIG_PATH)
    os.environ.setdefault('TFM_LOCAL_SMALL','llama3.2:latest');os.environ.setdefault('TFM_LOCAL_LARGE','qwen2.5:latest')
    use_operational_catalogue()
    os.execv(sys.executable,[sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port','8765'])
