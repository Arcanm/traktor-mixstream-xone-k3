#!/bin/bash
# Waits until you quit Traktor, backs up your Traktor settings, loads a new K3 mapping into
# Traktor Settings.tsi (only the "Xone K3" device) and opens Traktor again.
# Usage: xone-k3/tools/apply_k3_on_close.sh <Xone-K3-vN.tsi>
# Edit SETTINGS below if your Traktor version folder is different.
set -e
TOOLS="$(cd "$(dirname "$0")" && pwd)"
BACKUP=~/Scripts/mixstream/backup
SETTINGS=~/Documents/'Native Instruments'/'Traktor 4.5.1'/'Traktor Settings.tsi'
NEW_TSI="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
mkdir -p "$BACKUP"
for i in $(seq 1 900); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
pgrep -x 'Traktor Pro 4' >/dev/null && exit 1
sleep 2
cp "$SETTINGS" "$BACKUP/Traktor Settings before $(basename "$NEW_TSI")"
/usr/bin/python3 "$TOOLS/install_k3.py" "$SETTINGS" "$NEW_TSI"
open -b com.native-instruments.Traktor
