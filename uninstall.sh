#!/bin/bash
# Removes what install.sh installed: the background helpers, their LaunchAgents and their files.
# It does not touch Traktor: remove the devices in Traktor > Preferences > Controller Manager,
# or copy one of the backups in ~/Scripts/mixstream/backup over your Traktor Settings.tsi.
set -uo pipefail
DEST="$HOME/Scripts/mixstream"
for label in com.mixstream.translator com.mixstream.k3helper; do
  launchctl bootout "gui/$(id -u)/$label" 2>/dev/null && echo "stopped $label"
  rm -f "$HOME/Library/LaunchAgents/$label.plist"
done
rm -f "$DEST/translator.py" "$DEST"/translator.log*
rm -f "$DEST/k3/k3_helper.py" "$DEST/k3/k3_map_colors.json" "$DEST"/k3/k3_helper.* \
      "$DEST/k3/blue_layer_state.json" "$DEST/k3/green_layer_state.json" "$DEST/k3/green_layer_dim.txt"
rmdir "$DEST/k3" 2>/dev/null
echo "Removed the helpers. The Python environment ($DEST/.venv) and your backups ($DEST/backup) are still there."
