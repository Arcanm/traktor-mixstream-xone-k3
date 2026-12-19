# Allen & Heath Xone:K3 for Traktor Pro 4

A Traktor Pro 4 mapping for the **Xone:K3** on macOS, made to sit next to the
[Mixstream Pro Go mapping](../README.md) in this repository (it also works on its own). Three layers:

- **Red · stems.** Volume and mute of every stem of Deck A and Deck B, acapella and instrumental, filter and
  loop encoders, beatjumps, play/sync, a reset button and an FX destination per deck.
- **Blue · effects.** Four FX units (two per deck): amount and on/off of every effect, effect banks you switch
  with one button, and unit off/back.
- **Green · Deck C.** Volume and headphone cue of Deck C as a Live Input (a drum machine, a turntable,
  anything) and a MIDI Clock resync button.

It comes with a small Python helper that every K3 message goes through: it switches the layers and paints the
K3's LEDs with colours and brightness Traktor cannot send.

**Interactive map:** open [`docs/index.html`](docs/index.html) in your browser (English, with a switch to
Spanish). Tap any control to see what it does, pick a layer and turn on SHIFT to see the secondary functions.

## How it works

```
Xone:K3 ──USB MIDI──▶ k3_helper.py ──virtual port "Xone K3 Traktor"──▶ Traktor Pro 4
   ▲                        │                                               │
   └──── LEDs (RGB) ◀───────┴────────────── Traktor state ◀─────────────────┘
```

The helper:

- handles LAYER (red ↔ blue) and SHIFT + LAYER (green) and sends each layer to Traktor on its own MIDI channel;
- paints every LED with direct RGB and brightness, and resends the map's colours when the K3 is plugged in;
- loads the effect banks, switches a unit's effects off and back, and tells a single push of a bottom encoder
  (load as stems) from a double push (load as a normal track);
- makes the reset buttons blink while a deck has something to reset;
- reconnects by itself if you unplug and replug the K3.

## Requirements

- A Mac with macOS (tested on a Mac Studio with Apple Silicon) and Traktor Pro 4 (tested with 4.5.1).
- Python 3 with `mido` and `python-rtmidi` ([`helper/requirements.txt`](helper/requirements.txt)).
- The K3 on its factory MIDI setup: global MIDI channel 15 and Latching Layers off (both are the defaults).
  Plug it straight into the Mac; some hubs and monitor USB ports don't pass it through.
- Traktor with **4 FX units**: Preferences > Effects. `tools/install_k3.py` turns it on for you. Keep the
  units in Group mode (three effects per unit).

## Installation

### 1. Helper

If you already installed the Mixstream translator, the virtual environment in `~/Scripts/mixstream/.venv`
is already there: skip the two `venv` lines.

```bash
mkdir -p ~/Scripts/mixstream/k3
cp xone-k3/helper/k3_helper.py xone-k3/helper/k3_map_colors.json ~/Scripts/mixstream/k3/
python3 -m venv ~/Scripts/mixstream/.venv
~/Scripts/mixstream/.venv/bin/pip install -r xone-k3/helper/requirements.txt
```

### 2. Start it automatically (LaunchAgent)

```bash
sed "s|HOMEDIR|$HOME|g" xone-k3/helper/com.mixstream.k3helper.plist > ~/Library/LaunchAgents/com.mixstream.k3helper.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mixstream.k3helper.plist
launchctl print gui/$(id -u)/com.mixstream.k3helper | grep state   # state = running
tail ~/Scripts/mixstream/k3/k3_helper.log
```

The helper must be running **before** Traktor opens, because Traktor only sees virtual ports that exist when
it starts. If you restart the helper while Traktor is open, Traktor loses the port: quit Traktor and open it
again. Connect and power everything before you open Traktor.

### 3. Import the mapping into Traktor

Either way works:

- **Script (recommended).** Quit Traktor, then run
  `python3 xone-k3/tools/install_k3.py ~/Documents/"Native Instruments"/"Traktor 4.5.1"/"Traktor Settings.tsi" xone-k3/mapping/Xone-K3-v1.tsi`.
  Back up that file first. It replaces only the device called "Xone K3 …" (any other controller, audio and
  routing stay as they are), turns on 4 FX units, puts Reverb in units 3 and 4 if they are empty, assigns
  unit 3 to Deck A and unit 4 to Deck B if they are unassigned, and puts unit 1 back in Insert mode.
  `tools/apply_k3_on_close.sh` does the same and waits for you to quit Traktor.
- **By hand.** Preferences > Controller Manager > Add... > Import TSI > Import Other... and open
  [`mapping/Xone-K3-v1.tsi`](mapping/Xone-K3-v1.tsi). Set In-Port and Out-Port to **Xone K3 Traktor**
  (not `XONE:K3`), and turn on 4 FX units in Preferences > Effects. Import it only once.

### 4. Green layer (optional)

For Deck C, set it to **Live Input** in Traktor and route your source to its input (Preferences > Input
Routing). The MIDI Clock button only does something if Traktor sends MIDI Clock to your gear: Preferences >
External Sync, enable MIDI Clock, add a Generic MIDI device whose Out-Port is your drum machine, and start the
clock in the Master Clock panel.

## What each control does

Columns 1–2 control Deck A and columns 3–4 Deck B. Stems: drums, bass, melody (Traktor's "other") and vocals.

### Red layer · stems

| Control | What it does | With SHIFT |
|---|---|---|
| Top encoders 1 / 4 | Filter of Deck A / B (Traktor Mixer FX). It turns on by itself when you turn it. Push: back to centre. Red LED while the filter is on. | Turn: choose the channel's Mixer FX (Filter, Reverb, Dual Delay, Noise, Time Gater). |
| Top encoders 2 / 3 | Loop size of Deck A / B. Push: auto loop on or off. Green LED while a loop is on. | Turn: move 4 beats back or forward (moves the loop if one is on). |
| Knobs rows 1–2 | Volume of each stem. Row 1: drums, bass. Row 2: melody, vocals. | — |
| Buttons rows 1–2 | Mute or unmute each stem. Lit = playing. Drums orange, bass violet, melody green, vocals light blue. | — |
| Knob row 3, columns 1 / 3 | Acapella: fades drums, bass and melody. Moving it unmutes them and turns acapella off. | — |
| Knob row 3, columns 2 / 4 | Instrumental: vocal volume. Moving it unmutes the vocals and turns instrumental off. | — |
| Button row 3, columns 1 / 3 | Acapella on/off (only the vocals). Turning it on switches instrumental off. | — |
| Button row 3, columns 2 / 4 | Instrumental on/off (everything but the vocals). Turning it on switches acapella off. | — |
| Faders | Dry/wet of each FX unit: fader 1 = unit 1, fader 2 = unit 3 (Deck A), fader 3 = unit 4, fader 4 = unit 2 (Deck B). Moving it also assigns the unit to its deck. It never switches an effect on. | — |
| Matrix row 1 | Beatjump –4 / +4 beats. Always lit in the deck colour. | — |
| Matrix row 2 | Beatjump –32 / +32 beats. | — |
| Matrix row 3 | Play A · Sync A · Sync B · Play B. Play green, sync blue. | — |
| Matrix row 4, columns 1 / 4 | Reset Deck A / B: all stems back at full volume, acapella and instrumental off, FX destination back to the whole track, filter centred and off, the deck's effects off and their dry/wet at zero. Blinks while there is something to reset. | — |
| Matrix row 4, columns 2 / 3 | FX destination of Deck A / B. Each press: whole track → drums → bass → melody → vocals. The LED shows it: deck colour, orange, violet, teal, pale blue. | — |
| Left bottom encoder | Turn: folders. Push: load the selected track to Deck A as stems. Double push: load it as a normal track. | Push: open or close the folder. Turn: waveform zoom of Deck A. |
| Right bottom encoder | Turn: tracks. Push: load to Deck B as stems. Double push: load as a normal track. | Turn: waveform zoom of Deck B. |
| LAYER | Red ↔ blue layer. From green, back to red. | SHIFT + LAYER: green layer. |
| SHIFT | Hold for the secondary functions. It is the same Traktor Shift as the Mixstream's. | — |

### Blue layer · effects

The encoders, faders, matrix rows 3–4, the bottom encoders and SHIFT do the same as in red.

| Control | What it does | With SHIFT |
|---|---|---|
| Knobs rows 1–3 | Amount of effect 1, 2 and 3 of the column's FX unit. Column 1 = unit 1, column 2 = unit 3 (Deck A), column 3 = unit 4, column 4 = unit 2 (Deck B). | — |
| Buttons rows 1–3 | Effect 1, 2 or 3 of that unit on/off. Bright = on, very dim = off. Red for Deck A's units, blue for Deck B's. | — |
| Matrix row 1 | Next effect bank for that unit (the effects stay off). The LED shows the bank. | Previous bank. |
| Matrix row 2 | Switches off every effect that is on in that unit and remembers them. Press again to bring them back. Lit while the unit has something on. | — |

**Effect banks.** Columns 1 and 3 load combo A, columns 2 and 4 combo B. When Traktor opens, the helper loads
the techno bank into all four units. Reverbs, gaters and noise are left out on purpose (an external effects unit
does those in the author's setup).

| Bank | LED | Combo A | Combo B |
|---|---|---|---|
| Techno | red | Filter:92 · Delay T3 · Flanger | Beatmasher · Ringmod · Digital LoFi |
| Melodic techno | blue | Filter:92 LFO · Tape Delay · Phaser Flux | Mulholland Drive · Ramp Delay · Flanger Flux |
| Afro house | orange | Filter Pulse · Delay · Phaser Pulse | Auto Bouncer · BeatSlicer · Tape Delay |

To change them, edit `BANKS` in `k3_helper.py` (Traktor's effect numbers are listed right above it).

### Green layer · Deck C

| Control | What it does |
|---|---|
| Fader 1 | Deck C channel volume (soft takeover). |
| Matrix column 1, row 1 | Deck C headphone cue. Dim green, bright while on. |
| Matrix column 1, row 2 | Resync Traktor's MIDI Clock (Clock Trigger MIDI Sync). It never starts or stops the clock. Dim blue, flashes when pressed. |
| LAYER | Back to the red layer. |
| Everything else | Does nothing and stays dark. |

## Not mapped / limits

- The helper is required. Without it Traktor gets nothing from the K3 (the mapping listens on the helper's port).
- Traktor's own FX unit "Unit On" only works in Single mode, so the unit off/back button is done by the helper.
- The Mixer FX list can't be opened from MIDI: SHIFT + turn steps through it.
- The K3's colour changes are sent to its RAM only; nothing is saved on the K3.

## Uninstall

```bash
launchctl bootout gui/$(id -u)/com.mixstream.k3helper
rm ~/Library/LaunchAgents/com.mixstream.k3helper.plist
rm -r ~/Scripts/mixstream/k3
```

Then remove the "Xone K3 v1" device in Traktor under Preferences > Controller Manager.

## What's in this folder

| Folder | Contents |
|---|---|
| `mapping/` | The Traktor mapping (version 1). |
| `helper/` | `k3_helper.py`, the K3 map colours it resends, its dependencies and the LaunchAgent template. |
| `docs/` | Interactive map (`index.html`) and the [MIDI table](docs/midi-table.md). |
| `tools/` | Scripts used to build and install the mapping. |

### Tools

- `build_k3.py`: builds the `.tsi` by cloning entries from Traktor factory templates (Native Instruments' DDJ-FLX4
  and DDJ-T1 templates plus a few other factory ones, listed at the top of the script; they are not included).
  Usage: `python3 build_k3.py <DDJ-FLX4.tsi> <output.tsi> <version>`.
- `install_k3.py`: with Traktor closed, swaps only the K3 device inside `Traktor Settings.tsi` and sets up the FX units.
- `apply_k3_on_close.sh`: waits until you quit Traktor, backs up your settings, runs `install_k3.py` and opens Traktor again.
- `tsitools.py`: small reader/writer for Traktor's `.tsi` controller data.

## Credits

- The K3's MIDI table was read from the hardware; control names follow Allen & Heath's Xone:K3 user guide.
- The direct RGB LED message comes from the [myCatnip Xone:K3 mapping for Mixxx](https://github.com/myCatnip/mixxx-k3-myCatnip).
- The drawing in the interactive map is original and simplified, not Allen & Heath artwork.

## License

[MIT](../LICENSE). Xone is a trademark of Allen & Heath; Traktor is a trademark of Native Instruments. This
project is not affiliated with or endorsed by either company.
