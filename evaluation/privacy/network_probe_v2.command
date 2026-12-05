#!/bin/zsh
set -u
repo_dir="$(cd -- "$(dirname -- "$0")/../.." && pwd)"
cd -- "$repo_dir" || exit 1
print 'Comprobando preparación de la captura corregida (v2)…'
"$repo_dir/.venv/bin/python" -m evaluation.privacy.packet_transport_v2 check || exit 1
print 'La contraseña del Mac autoriza solo el capturador de paquetes.'
print 'Aplicación y Ollama conservan su aislamiento y tu usuario normal.'
print 'Durante la prueba no utilices el prototipo ordinario.'
/usr/bin/sudo -v || exit 1
"$repo_dir/.venv/bin/python" -m evaluation.privacy.packet_transport_v2 run
probe_status=$?
if (( probe_status == 0 )); then
  print 'Prueba completada. Los registros están listos para revisión.'
else
  print 'Prueba detenida o con incidencias. No la repitas; revisaremos los registros.'
fi
print 'Pulsa Intro para cerrar esta ventana.'
read -r
exit "$probe_status"
