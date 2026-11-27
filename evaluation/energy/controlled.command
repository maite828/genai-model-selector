#!/bin/zsh
set -eu
umask 077
TASK_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$TASK_ROOT"
exec "$TASK_ROOT/.venv/bin/python" "$TASK_ROOT/evaluation/energy/controlled.py"
