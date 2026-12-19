#!/bin/bash
# One-command installer (macOS). Installs the helpers that must run in the background,
# starts them at login, and loads the mappings into Traktor.
#
#   ./install.sh                 Mixstream Pro Go + Xone:K3
#   ./install.sh mixstream       only the Mixstream Pro Go
#   ./install.sh xone-k3         only the Xone:K3
#
# Options:
#   --keep-audio    don't touch Traktor's audio device and routing (otherwise the Mixstream install sets
#                   MIXSTREAM PRO GO Audio, Master 1/2, headphones 3/4; it asks first when run in a terminal)
#   --no-traktor    install the helpers only; import the .tsi files yourself in Traktor's Controller Manager
#   --replace-old   stop an older install of these helpers (com.mixstream.traductor / com.mixstream.lucesk3)
#
# Everything goes to ~/Scripts/mixstream. Your Traktor settings are backed up to ~/Scripts/mixstream/backup first.
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/Scripts/mixstream"
AGENT_DIR="$HOME/Library/LaunchAgents"
GUI="gui/$(id -u)"
MIX=0; K3=0; KEEP_AUDIO=0; NO_TRAKTOR=0; REPLACE_OLD=0; AUDIO_ASKED=0

for a in "$@"; do
  case "$a" in
    mixstream|mixstream-pro-go) MIX=1 ;;
    xone-k3|k3) K3=1 ;;
    --keep-audio) KEEP_AUDIO=1; AUDIO_ASKED=1 ;;
    --no-traktor) NO_TRAKTOR=1 ;;
    --replace-old) REPLACE_OLD=1 ;;
    -h|--help) sed -n '2,17p' "$0"; exit 0 ;;
    *) echo "Unknown option: $a (see ./install.sh --help)"; exit 2 ;;
  esac
done
[ $MIX = 0 ] && [ $K3 = 0 ] && MIX=1 && K3=1

only_tsi() {  # the one .tsi in <folder>/mapping (the repo keeps only the current version)
  set -- "$REPO/$1"/mapping/*.tsi
  [ $# = 1 ] && [ -f "$1" ] || fail "expected exactly one .tsi in $(dirname "$1")"
  echo "$1"
}
step() { printf '\n==> %s\n' "$1"; }
fail() { printf '\nERROR: %s\n' "$1" >&2; exit 1; }

[ "$(uname)" = "Darwin" ] || fail "This installer is for macOS."
command -v python3 >/dev/null || fail "python3 not found. Install Apple's Command Line Tools: xcode-select --install"
MIX_TSI=""; K3_TSI=""
[ $MIX = 1 ] && MIX_TSI="$(only_tsi mixstream-pro-go)"
[ $K3 = 1 ] && K3_TSI="$(only_tsi xone-k3)"

# --- An older install of the same helpers would fight over the MIDI ports ---------------------------------
for old in com.mixstream.traductor com.mixstream.lucesk3; do
  if launchctl print "$GUI/$old" >/dev/null 2>&1; then
    if [ $REPLACE_OLD = 1 ]; then
      step "Stopping the older helper $old"
      launchctl bootout "$GUI/$old" 2>/dev/null || true
      mkdir -p "$DEST/backup"
      [ -f "$AGENT_DIR/$old.plist" ] && mv "$AGENT_DIR/$old.plist" "$DEST/backup/$old.plist.disabled"
    else
      fail "An older helper ($old) is running. Run again with --replace-old to switch to this version, or leave it as it is."
    fi
  fi
done

# --- Python environment -----------------------------------------------------------------------------------
step "Python environment in $DEST/.venv"
mkdir -p "$DEST"
[ -x "$DEST/.venv/bin/python" ] || python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/pip" install -q --disable-pip-version-check -r "$REPO/mixstream-pro-go/translator/requirements.txt"
PY="$DEST/.venv/bin/python"

load_agent() {  # <label> <plist template>
  mkdir -p "$AGENT_DIR"
  sed "s|HOMEDIR|$HOME|g" "$2" > "$AGENT_DIR/$1.plist"
  launchctl bootout "$GUI/$1" 2>/dev/null || true
  launchctl bootstrap "$GUI" "$AGENT_DIR/$1.plist"
}

if [ $MIX = 1 ]; then
  step "Mixstream Pro Go: translator (starts at login)"
  cp "$REPO/mixstream-pro-go/translator/translator.py" "$DEST/"
  load_agent com.mixstream.translator "$REPO/mixstream-pro-go/translator/com.mixstream.translator.plist"
fi
if [ $K3 = 1 ]; then
  step "Xone:K3: helper (starts at login)"
  mkdir -p "$DEST/k3"
  cp "$REPO/xone-k3/helper/k3_helper.py" "$REPO/xone-k3/helper/k3_map_colors.json" "$DEST/k3/"
  load_agent com.mixstream.k3helper "$REPO/xone-k3/helper/com.mixstream.k3helper.plist"
fi

# --- Traktor -----------------------------------------------------------------------------------------------
MANUAL="Import the .tsi by hand: Traktor > Preferences > Controller Manager > Add... > Import TSI > Import Other..."
if [ $NO_TRAKTOR = 1 ]; then
  step "Skipping Traktor. $MANUAL"; exit 0
fi
SETTINGS=""
for f in "$HOME/Documents/Native Instruments/Traktor 4"*/"Traktor Settings.tsi"; do
  if [ -f "$f" ] && { [ -z "$SETTINGS" ] || [ "$f" -nt "$SETTINGS" ]; }; then SETTINGS="$f"; fi   # newest one
done
if [ -z "$SETTINGS" ]; then
  step "Traktor settings not found (open Traktor 4 once first). $MANUAL"; exit 0
fi

if pgrep -x 'Traktor Pro 4' >/dev/null; then
  step "Quit Traktor (Cmd+Q) to continue. Waiting..."
  for _ in $(seq 1 300); do pgrep -x 'Traktor Pro 4' >/dev/null || break; sleep 2; done
  pgrep -x 'Traktor Pro 4' >/dev/null && fail "Traktor is still open. Quit it and run the installer again."
  sleep 3   # let Traktor finish writing its settings
fi

if [ $MIX = 1 ] && [ $AUDIO_ASKED = 0 ] && [ -t 0 ]; then
  read -r -p "Set Traktor's audio to the Mixstream (Master 1/2, headphones 3/4)? [Y/n] " ans
  case "$ans" in n|N|no|No) KEEP_AUDIO=1 ;; esac
fi

step "Backing up your Traktor settings"
mkdir -p "$DEST/backup"
BACKUP="$DEST/backup/Traktor Settings $(date +%Y%m%d-%H%M%S).tsi"
cp "$SETTINGS" "$BACKUP"
echo "   $BACKUP"

if [ $MIX = 1 ]; then
  step "Loading the Mixstream mapping into Traktor"
  ARGS=""; [ $KEEP_AUDIO = 1 ] && ARGS="--keep-audio"
  "$PY" "$REPO/mixstream-pro-go/tools/update_settings.py" "$SETTINGS" "$MIX_TSI" $ARGS
fi
if [ $K3 = 1 ]; then
  step "Loading the Xone:K3 mapping into Traktor"
  "$PY" "$REPO/xone-k3/tools/install_k3.py" "$SETTINGS" "$K3_TSI"
fi

step "Controllers now in Traktor"
"$PY" "$REPO/mixstream-pro-go/tools/list_devices.py" "$SETTINGS"

cat <<EOF

Done. Connect your controllers, then open Traktor.
  - Helpers running:  launchctl list | grep com.mixstream
  - Logs:             $DEST/translator.log  and  $DEST/k3/k3_helper.log
  - To undo Traktor:  quit Traktor and copy the backup over "$SETTINGS"
EOF
