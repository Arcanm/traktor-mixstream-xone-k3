#!/bin/bash
# espera a que Traktor se cierre, (opcional) reinicia el traductor, aplica el mapeo y abre Traktor
cd ~/Scripts/mixstream
V="$1"; S=~/Documents/'Native Instruments'/'Traktor 4.5.1'/'Traktor Settings.tsi'
for i in $(seq 1 900); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
pgrep -x 'Traktor Pro 4' >/dev/null && exit 1
sleep 2
if [ -f traductor_nuevo.py ]; then
  cp traductor.py backup/traductor_anterior.py; mv traductor_nuevo.py traductor.py
  launchctl kickstart -k gui/$(id -u)/com.mixstream.traductor; sleep 2   # el traductor vive en launchd (arranque automatico)
fi
cp "$S" backup/"Traktor Settings antes de $V"
cp "$V" ~/Documents/'Mapeos Traktor MIXASTREAM'/
/usr/bin/python3 ajustar_settings.py "$S" "$V"
/usr/bin/python3 listar.py "$S"
open -b com.native-instruments.Traktor
