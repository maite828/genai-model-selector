"""Read-only provider inventory; saved profiles never become execution targets."""
import os
from pathlib import Path

from external import ROOT, load_external, readiness


def connection_profiles(active, catalogue, *, root=ROOT, active_path=None):
    root = Path(root)
    current = Path(active_path or os.getenv('TFM_EXTERNAL_CONFIG') or root/'config/external.json').resolve()
    saved = [('groq', 'Groq', root/'data/groq.external.json', root/'data/groq.key'),
             ('mistral', 'Mistral', root/'data/mistral.external.json', root/'data/mistral.key')]
    profiles = []
    matched = False
    for identifier, label, path, key_path in saved:
        is_active = current == path.resolve()
        if not is_active and not path.is_file():
            continue
        matched |= is_active
        try:
            config = active if is_active else load_external(path)
        except (OSError, ValueError):
            profiles.append({'id': identifier, 'label': label, 'active': False,
                             'state': 'invalid', 'providers': []})
            continue
        report = readiness(config, catalogue)
        # Presence and permissions only. Never read or return a key to render the UI.
        try:
            stat = key_path.stat()
            saved_key = key_path.is_file() and not key_path.is_symlink() and not stat.st_mode & 0o077 and stat.st_size > 0
        except OSError:
            saved_key = False
        for provider, public in zip(config.providers, report['providers']):
            public['credential_state'] = 'loaded' if os.getenv(provider.key_env, '').strip() else 'saved' if saved_key else 'missing'
            if not is_active:
                public['ready'] = public['connection_test_ready'] = False
                public['blockers'] = ['profile_inactive'] + public['blockers']
                public['connection_test_blockers'] = ['profile_inactive'] + public['connection_test_blockers']
        profiles.append({'id': identifier, 'label': label, 'active': is_active,
                         'state': 'configured', **report})
    if not matched:
        profiles.insert(0, {'id': 'current', 'label': 'Proveedor externo', 'active': True,
                            'state': 'configured', **readiness(active, catalogue)})
    return profiles
