#!/bin/bash
# Developer helper: waits until you quit Traktor, backs up your Traktor settings, loads a new K3 mapping into
# Traktor Settings.tsi (only the "Xone K3" device) and opens Traktor again.
# For a normal install use ./install.sh at the top of the repo instead.
#
# Usage: xone-k3/tools/apply_k3_on_close.sh <Xone-K3-vN.tsi>
set -euo pipefail

[ $# = 1 ] || { echo "Usage: $0 <Xone-K3-vN.tsi>" >&2; exit 2; }
TOOLS="$(cd "$(dirname "$0")" && pwd)"
BACKUP="$HOME/Scripts/mixstream/backup"
NEW_TSI="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
SETTINGS=""
for f in "$HOME/Documents/Native Instruments/Traktor 4"*/"Traktor Settings.tsi"; do
  if [ -f "$f" ] && { [ -z "$SETTINGS" ] || [ "$f" -nt "$SETTINGS" ]; }; then SETTINGS="$f"; fi   # newest one
done
[ -n "$SETTINGS" ] || { echo "Traktor Settings.tsi not found" >&2; exit 1; }

mkdir -p "$BACKUP"
for _ in $(seq 1 900); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
if pgrep -x 'Traktor Pro 4' >/dev/null; then echo "Traktor is still open" >&2; exit 1; fi
sleep 2   # let Traktor finish writing its settings

cp "$SETTINGS" "$BACKUP/Traktor Settings before $(basename "$NEW_TSI")"
/usr/bin/python3 "$TOOLS/install_k3.py" "$SETTINGS" "$NEW_TSI"
open -b com.native-instruments.Traktor
