"""Start the local prototype with the selected free Groq configuration."""
import os
import sys

from external import ROOT
from groq_setup import CONFIG_PATH, read_key


if __name__ == '__main__':
    os.chdir(ROOT)
    if not CONFIG_PATH.is_file():
        raise SystemExit('Primero ejecuta: .venv/bin/python groq_setup.py')
    try:
        key = os.getenv('GROQ_API_KEY') or read_key()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    if not key:
        raise SystemExit('Falta la clave local. Ejecuta: .venv/bin/python groq_setup.py')
    os.environ['GROQ_API_KEY'] = key
    os.environ['TFM_EXTERNAL_CONFIG'] = str(CONFIG_PATH)
    os.environ.setdefault('TFM_LOCAL_SMALL', 'llama3.2:latest')
    os.environ.setdefault('TFM_LOCAL_LARGE', 'qwen2.5:latest')
    # Keep the demo catalogue until empirical characterization is complete.
    # The fixed connection test is independent of WSM and synthetic quality values.
    os.execv(sys.executable, [sys.executable, '-m', 'uvicorn', 'app:app', '--host', '127.0.0.1', '--port', '8765'])
