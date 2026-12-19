#!/bin/bash
# Developer helper: waits until Traktor is closed, backs up your Traktor settings, (optionally) swaps in a new
# translator, loads a new mapping into Traktor Settings.tsi and opens Traktor again.
# For a normal install use ./install.sh at the top of the repo instead.
#
# Usage: mixstream-pro-go/tools/apply_on_close.sh <Mixstream-Pro-Go-vN.tsi>
#   A file ~/Scripts/mixstream/translator_new.py, if present, replaces the installed translator.
set -euo pipefail

[ $# = 1 ] || { echo "Usage: $0 <Mixstream-Pro-Go-vN.tsi>" >&2; exit 2; }
REPO="$(cd "$(dirname "$0")/.." && pwd)"
MIX_DIR="$HOME/Scripts/mixstream"   # where the translator is installed
NEW_TSI="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
SETTINGS=""
for f in "$HOME/Documents/Native Instruments/Traktor 4"*/"Traktor Settings.tsi"; do
  if [ -f "$f" ] && { [ -z "$SETTINGS" ] || [ "$f" -nt "$SETTINGS" ]; }; then SETTINGS="$f"; fi   # newest one
done
[ -n "$SETTINGS" ] || { echo "Traktor Settings.tsi not found" >&2; exit 1; }

mkdir -p "$MIX_DIR/backup"
for _ in $(seq 1 900); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
if pgrep -x 'Traktor Pro 4' >/dev/null; then echo "Traktor is still open" >&2; exit 1; fi
sleep 2   # let Traktor finish writing its settings

if [ -f "$MIX_DIR/translator_new.py" ]; then
  cp "$MIX_DIR/translator.py" "$MIX_DIR/backup/translator_previous.py"
  mv "$MIX_DIR/translator_new.py" "$MIX_DIR/translator.py"
  launchctl kickstart -k "gui/$(id -u)/com.mixstream.translator"   # the translator runs under launchd
  sleep 2
fi
cp "$SETTINGS" "$MIX_DIR/backup/Traktor Settings before $(basename "$NEW_TSI")"
/usr/bin/python3 "$REPO/tools/update_settings.py" "$SETTINGS" "$NEW_TSI"
/usr/bin/python3 "$REPO/tools/list_devices.py" "$SETTINGS"
open -b com.native-instruments.Traktor
