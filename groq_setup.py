"""Interactive local setup. Never pass an API key on the command line."""
from datetime import datetime, timezone
import getpass
import json
import os
from pathlib import Path
import tempfile

from external import ExternalConfig, ROOT

KEY_PATH = ROOT/'data/groq.key'
CONFIG_PATH = ROOT/'data/groq.external.json'


def private_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False, encoding='utf-8') as file:
        temporary = Path(file.name)
        try:
            file.write(text)
            file.flush()
            os.fchmod(file.fileno(), 0o600)
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def read_key():
    if not KEY_PATH.exists():
        return None
    if KEY_PATH.is_symlink() or KEY_PATH.stat().st_mode & 0o077:
        raise ValueError('El archivo de clave debe ser privado: ejecuta de nuevo groq_setup.py.')
    return KEY_PATH.read_text(encoding='utf-8').strip()


def main():
    print('Configuracion local de Groq. No se realiza ninguna llamada de red.')
    print('Comprueba el plan en https://console.groq.com/settings/billing')
    print('Debe ser Free, sin habilitar facturacion de pago. Crea la clave en https://console.groq.com/keys')
    answer = input('Escribe FREE para confirmar que la cuenta sigue en el plan gratuito: ').strip()
    if answer != 'FREE':
        print('Sin cambios. El envio externo sigue bloqueado.')
        return
    key = getpass.getpass('Pega aqui la clave de Groq (no se mostrara): ').strip()
    if not key.startswith('gsk_') or not 20 <= len(key) <= 4096 or not key.isascii() or any(c.isspace() for c in key):
        raise SystemExit('Formato de clave no reconocido. No se ha guardado.')
    raw = json.loads((ROOT/'config/groq.free.json').read_text())
    raw.update(enabled=True, free_plan_confirmed_at=datetime.now(timezone.utc).isoformat())
    config = ExternalConfig.model_validate(raw)
    private_write(KEY_PATH, key+'\n')
    private_write(CONFIG_PATH, config.model_dump_json(indent=2)+'\n')
    print('Clave guardada solo en data/groq.key, con acceso privado y excluida de Git.')
    print('Confirmacion Free valida durante siete dias; repite este paso si cambia la cuenta.')
    print('Arranca con: .venv/bin/python run_groq.py')


if __name__ == '__main__':
    main()
