#!/bin/zsh
set -u
repo_dir="$(cd -- "$(dirname -- "$0")/../.." && pwd)"
cd -- "$repo_dir" || exit 1
print 'Comprobando preparación de la prueba de red del TFM…'
"$repo_dir/.venv/bin/python" -m evaluation.privacy.packet_transport check || exit 1
print 'macOS necesita tu contraseña de administrador solo para leer paquetes.'
print 'La aplicación y Ollama se ejecutarán con tu usuario normal.'
print 'Durante esta prueba no utilices el prototipo ordinario.'
/usr/bin/sudo -v || exit 1
/usr/bin/sandbox-exec -f "$repo_dir/evaluation/privacy/local-only.sb" \
  "$repo_dir/.venv/bin/python" -m evaluation.privacy.packet_transport run
probe_status=$?
if (( probe_status == 0 )); then
  print 'Prueba completada. Los resultados se han conservado para revisión.'
else
  print 'Prueba detenida o con incidencias. No la repitas; revisaremos los registros.'
fi
print 'Pulsa Intro para cerrar esta ventana.'
read -r
exit "$probe_status"
