#!/bin/bash
# Developer helper: waits until Traktor is closed, backs up your Traktor settings,
# (optionally) swaps in a new translator, loads a new mapping into Traktor Settings.tsi and opens Traktor again.
# Usage: mixstream-pro-go/tools/apply_on_close.sh <Mixstream-Pro-Go-vN.tsi>
# Edit the paths below to match your setup.
set -e
REPO="$(cd "$(dirname "$0")/.." && pwd)"
MIX_DIR=~/Scripts/mixstream                                                 # where the translator is installed
SETTINGS=~/Documents/'Native Instruments'/'Traktor 4.5.1'/'Traktor Settings.tsi'
NEW_TSI="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
mkdir -p "$MIX_DIR/backup"
for i in $(seq 1 900); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
pgrep -x 'Traktor Pro 4' >/dev/null && exit 1
sleep 2
if [ -f "$MIX_DIR/translator_new.py" ]; then
  cp "$MIX_DIR/translator.py" "$MIX_DIR/backup/translator_previous.py"
  mv "$MIX_DIR/translator_new.py" "$MIX_DIR/translator.py"
  launchctl kickstart -k gui/$(id -u)/com.mixstream.translator; sleep 2   # the translator runs under launchd
fi
cp "$SETTINGS" "$MIX_DIR/backup/Traktor Settings before $(basename "$NEW_TSI")"
/usr/bin/python3 "$REPO/tools/update_settings.py" "$SETTINGS" "$NEW_TSI"
/usr/bin/python3 "$REPO/tools/list_devices.py" "$SETTINGS"
open -b com.native-instruments.Traktor
