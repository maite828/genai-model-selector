#!/bin/zsh
# Run interactively. Only Apple's installed sampler receives administrator access.
set -eu
umask 077
TASK_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
TASK_STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TASK_DIR="$TASK_ROOT/data/energy-probe-$TASK_STAMP"
mkdir -p "$TASK_DIR"
print 'Comprobación del sensor del Mac: seis muestras, aproximadamente seis segundos.'
print 'macOS pedirá tu contraseña de administrador en esta Terminal. No la envíes al chat.'
print 'Esta prueba no ejecuta modelos ni mide todavía una inferencia.'
if sudo /usr/bin/powermetrics --samplers cpu_power,gpu_power,ane_power --sample-count 6 --sample-rate 1000 --format plist > "$TASK_DIR/powermetrics.plist"; then
  print "Captura guardada en: $TASK_DIR/powermetrics.plist"
  print 'Vuelve al chat e indica que has completado la captura.'
else
  print 'La captura no se completó; no se ha calculado energía ni coste.'
  exit 1
fi
