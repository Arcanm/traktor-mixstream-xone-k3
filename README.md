# Numark Mixstream Pro Go for Traktor Pro 4

A complete mapping that turns the **Numark Mixstream Pro Go** into a **Traktor Pro 4** controller on macOS: mixer, browser, platters with scratch, pitch, pads with all four modes, LEDs and effects. It includes a small Python MIDI translator that handles what Traktor cannot read straight from the console.

Free to use. As far as we know there was no working Traktor mapping for this console anywhere, so here is one.

![Diagram of the Mixstream Pro Go with the manual's numbers](docs/mixstream-pro-go.svg)

**Interactive map:** open [`docs/index.html`](docs/index.html) in your browser (English, with a switch to Spanish). Tap any control to see what it does in Traktor, turn on Shift to see the secondary functions, and pick a pad mode to see what each pad does in each bank. The numbers on the diagram match the official manual (*Mixstream Pro, Mixstream Pro+, Mixstream Pro Go User Guide v3.3.0*, Top Panel section).

> The Mixstream's touchscreen does not work with Traktor. Everything else on this page is mapped, unless it says otherwise.

**Also here: Allen & Heath Xone:K3.** A three-layer Traktor mapping for the Xone:K3 (stems, effects and a Deck C live input) that runs next to the Mixstream. See [`xone-k3/`](xone-k3/README.md).

## How it works

```
Mixstream Pro Go ──USB MIDI──▶ translator.py ──virtual port "Mixstream Traktor"──▶ Traktor Pro 4
        ▲                           │                                                 │
        └─────────── LEDs ◀─────────┴──────────────── Traktor state ◀──────────────────┘
```

The console sends the platter position as an **absolute** 14-bit value, and Traktor only understands **relative** jogs. The translator:

- turns the platter into relative steps and sends the pitch fader as 14 bits;
- keeps the pad mode (Cue, Saved Loop, Auto Loop, Roll), both banks and Shift, and sends Traktor virtual notes on MIDI channels 11 and 12;
- runs a level-by-level browser (tracks and folders) with Back and the encoder;
- drives the Play, Cue, Sync, Scratch Mode, effects and pad LEDs;
- turns Traktor's Flux on while you touch the platter in smart scratch;
- detects the double tap on Load (instant double) and sets Engine-style pitch ranges (4, 8, 10, 20, 50 and 100 %).

The translator creates its own virtual MIDI port, so you **don't need the IAC Driver** or any driver for the Mixstream on a Mac.

## Requirements

- A Mac with macOS (tested on a Mac Studio with Apple Silicon).
- Traktor Pro 4 (tested with 4.5.1).
- Python 3 (the one from Xcode Command Line Tools works) with `mido` and `python-rtmidi` (see [`translator/requirements.txt`](translator/requirements.txt)).
- The Mixstream Pro Go connected over USB and in computer mode: on the console's screen, tap the computer icon in the top bar (manual, *Computer Mode* section). macOS then shows the MIDI port `MIXSTREAM PRO GO` and the audio device `MIXSTREAM PRO GO Audio`.

## Installation

### 1. Translator

```bash
mkdir -p ~/Scripts/mixstream
cp translator/translator.py translator/requirements.txt ~/Scripts/mixstream/
cd ~/Scripts/mixstream
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Try it by hand with the console connected (Ctrl+C to quit):

```bash
.venv/bin/python -u translator.py
# It should print: Translator running. Ctrl+C to quit.
```

### 2. Start it automatically (LaunchAgent)

The LaunchAgent starts the translator when you log in and brings it back within a second or two if it crashes or if you unplug and replug the Mixstream. If the console is not connected, the translator exits and launchd keeps retrying until it shows up.

```bash
sed "s|HOMEDIR|$HOME|g" translator/com.mixstream.translator.plist > ~/Library/LaunchAgents/com.mixstream.translator.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mixstream.translator.plist
launchctl print gui/$(id -u)/com.mixstream.translator | grep state   # state = running
tail ~/Scripts/mixstream/translator.log
```

If you installed the translator somewhere else, change the paths inside the `.plist`. Don't run the translator by hand while the LaunchAgent is active, or two copies will fight over the port.

### 3. Import the mapping into Traktor

1. Open Traktor and go to **Preferences > Controller Manager**.
2. Under **Device**, click **Add...**, choose **Import TSI > Import Other...** and open [`mapping/Mixstream-Pro-Go-v1.tsi`](mapping/Mixstream-Pro-Go-v1.tsi).
3. Set **In-Port** and **Out-Port** to **Mixstream Traktor** (the translator's port, not `MIXSTREAM PRO GO`).
4. Import the mapping **only once**. If there are two "Mixstream Pro Go" devices in the list, every message arrives twice: Play, Sync and the other on/off buttons cancel themselves and the encoder jumps two steps at a time. Delete the duplicates.

Native Instruments reference: [How to Set Up a Generic MIDI Controller in Traktor](https://support.native-instruments.com/support/solutions/articles/69000879394-how-to-set-up-a-generic-midi-controller-in-traktor).

### 4. Audio

In **Preferences > Audio Setup**, choose **MIXSTREAM PRO GO Audio**. In **Preferences > Output Routing**, set Mixing Mode to **Internal**, **Output Master** to outputs **1/2** and **Output Monitor** (headphones) to **3/4**. Traktor stores the routing per audio device, so check it again if you switch sound cards.

### 5. Layouts for the View button

View switches between the **Mixer** and **Parallel** layouts, and Shift+View opens **Browser**. The mapping picks them by their position in Traktor's Layout Manager (Essential, Extended, Browser, Mixer, Parallel, Preparation). If you reordered or deleted any of them, View will land on a different layout.

## What each control does

Names come from the official Mixstream manual. [`docs/index.html`](docs/index.html) has the same information in interactive form, and [`docs/midi-table.md`](docs/midi-table.md) lists the MIDI messages each control sends.

**Browser**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 2 | Browse Knob | Turn: move up and down the track list. After pressing Back (Back LED on) it moves through the folders. Push while in folders: opens the folder and you stay in folders. Push again without turning: back to the track list. | Shift + turn: moves through the folders without going through Back. |
| 3 · 4 | Load 1 / Load 2 | Loads the selected track to Deck 1 (Load 1) or Deck 2 (Load 2). Quick double tap (under 0.4 s): instant double, copies the track playing on the other deck at the same position. | — |
| 5 | Back | Switches browsing to the folders (the Back LED lights up). If you are already in folders, it closes the open folder. | — |
| 6 | View | Switches the Traktor layout between Mixer and Parallel. | Shift + View: opens the Browser layout (big track list). Press View again to go back to the layout you had. |
| 7 | Lighting | Adds or removes the selected track from Traktor's Preparation list. | — |
| 8 | Control Center | Starts or stops recording your set with Traktor's Audio Recorder. The LED stays on while recording. | — |

**Mixer**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 10 | Channel Level | Channel gain in Traktor. | — |
| 11 | Channel EQ | Channel EQ in Traktor: highs (High), mids (Mid) and lows (Low). | — |
| 12 | Filter | Channel filter (Traktor's Mixer FX Filter). It turns on by itself when you move it. Centered it does nothing; left cuts the highs, right cuts the lows. | — |
| 15 | Channel Fader | Channel volume in Traktor. | — |
| 16 | Crossfader | Traktor's crossfader between Deck 1 and Deck 2. | — |
| 17 | Main Level Meters | They work. The console drives them itself, so they are not part of the Traktor mapping. | — |
| 18 | Headphone Preview | Sends the channel to the headphones (Traktor Cue). The LED shows when it is on. | — |

**Headphones**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 19 | Headphone Mix | Blend between Cue and Master in the headphones (Traktor). | — |
| 20 | Headphone Volume | Headphone volume (Traktor). | — |

**Effects**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 13 | FX Select | Echo, Flanger, Delay and Phaser: loads that effect in Traktor's FX Units 1 and 2 (Echo uses Delay T3). The last one pressed stays bright and the others dim. | — |
| 14 | Effects Toggle | Away from you (latched): turns on the deck's FX Unit with the selected effect and Dry/Wet at 60 %. Toward you (momentary): the same, only while you hold it. Center: off. Deck 1 uses FX Unit 1 and Deck 2 uses FX Unit 2. | — |

**Deck**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 9 | Shift | Hold it to use the secondary functions. Use the Shift on the same deck as the control. | — |
| 21 | Platter | Touching the top: scratch, depending on the Scratch Mode button. Turning the outer edge: pitch bend (speeds up or slows down a little). With Scratch Mode off, the whole platter bends. | — |
| 22 | Scratch Mode | Three states, like Engine. Bright: smart scratch (Traktor Flux: when you let go, the track carries on where it would have been). Dim: normal scratch, like vinyl. Pressing switches between the two. | Shift + Scratch Mode: turns scratch off (LED off) and the platter only bends. Press again to go back to smart. |
| 23 | Sync / Sync Off | Turns Sync on or off. Bright = on, dim = off. | Shift + Sync: turns Keylock on or off. |
| 24 | Cue / Previous | Traktor Cue. The LED is bright when paused and dim while playing. | Shift + Cue: back to the start of the track. |
| 25 | Play/Pause | Play and pause. The LED is solid while playing and blinks when paused. | Shift + Play: stutter, jumps back to the cue and keeps playing. |
| 26 | Pitch Fader | Deck tempo with 14-bit resolution. Up is minus, down is plus. The tempo follows the fader right away (no soft takeover). | — |
| 27 | Pitch Bend – / + | Slows down (–) or speeds up (+) for a moment while you hold it. | Shift + Pitch Bend: changes the Pitch Fader range between 4, 8, 10, 20, 50 and 100 %. – lowers the range, + raises it. |

**Pads**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 28 | Performance Pads | They do something different in each pad mode (Cue, Saved Loop, Auto Loop or Roll). Press the mode button again for bank 2 (the mode LED blinks). | In Cue mode, Shift + pad deletes that hot cue. |
| 29 | Cue (mode) | Cue mode. Bank 1 = hot cues 1–4, bank 2 = hot cues 5–8. A pad sets the hot cue if it is empty or jumps to it; a bright pad means there is a cue. | Shift + pad: deletes that hot cue. |
| 30 | Saved Loop (mode) | Manual loop. Bank 1: pad 1 sets the loop start and then the end (it stays lit while the loop is active), pad 2 reloop (turns the last loop on or off), pad 3 halves the loop, pad 4 doubles it. Bank 2: beatjump –4, +4, –8 and +8 beats (moves the loop if one is active). | — |
| 31 | Auto Loop (mode) | Bank 1: 4, 8, 16 and 32 beat loops. Bank 2: 1/8, 1/4, 1/2 and 1 beat. The same pad again turns the loop off. | — |
| 32 | Roll (mode) | Loop roll while you hold the pad. Bank 1: 1/16, 1/8, 1/4 and 1/2 beat. Bank 2: 1, 2, 4 and 8 beats. Shift + Roll (Sampler in Engine) is not mapped. | — |

**Center**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 1 | Touchscreen | Does not work with Traktor. The screen only works with Engine DJ. | — |

**Console**

| # | Control | What it does in Traktor | With Shift |
|---|---|---|---|
| 33 | Speakers | The console's built-in speakers. They play the same audio as the Main output. | — |
| 34 | Main Level | Volume of the Main output. It works: it is a console control, so it is not part of the Traktor mapping. | — |
| 35 | Speaker Level | Volume of the built-in speakers. It works: it is a console control, so it is not part of the Traktor mapping. | — |

### Pads by mode and bank

Press a mode button once for bank 1 and again for bank 2 (in bank 2 the mode LED blinks).

| Mode | Bank | Pad 1 | Pad 2 | Pad 3 | Pad 4 |
|---|---|---|---|---|---|
| Cue | 1 | Hot cue 1 | Hot cue 2 | Hot cue 3 | Hot cue 4 |
| Cue | 2 | Hot cue 5 | Hot cue 6 | Hot cue 7 | Hot cue 8 |
| Saved Loop | 1 | Loop start, then loop end | Reloop (last loop on/off) | Loop ÷2 | Loop ×2 |
| Saved Loop | 2 | Beatjump –4 | Beatjump +4 | Beatjump –8 | Beatjump +8 |
| Auto Loop | 1 | 4 beats | 8 beats | 16 beats | 32 beats |
| Auto Loop | 2 | 1/8 | 1/4 | 1/2 | 1 beat |
| Roll | 1 | 1/16 | 1/8 | 1/4 | 1/2 |
| Roll | 2 | 1 beat | 2 beats | 4 beats | 8 beats |

In Cue mode, **Shift + pad** deletes that hot cue. In Auto Loop, the same pad again turns the loop off. Roll lasts while you hold the pad.

## Handled by the console, not by Traktor

These work, but the console handles them itself, so they are not part of the mapping:

- **Main Level Meters**, **Main Level** and **Speaker Level**.

## Not mapped

- The touchscreen: it only works with Engine DJ.
- Shift + Browse Knob (Prepare list in Engine): in this mapping the Lighting button does that.
- Shift + Roll (Sampler in Engine).
- Pushing the Browse Knob in the track list does nothing (use Load 1 / Load 2 to load).
- Saved Loop does not store loops on the pads like Engine. Here it is a manual loop, because Traktor shares its 8 slots between hot cues and loops.

## Uninstall

```bash
launchctl bootout gui/$(id -u)/com.mixstream.translator
rm ~/Library/LaunchAgents/com.mixstream.translator.plist
rm -r ~/Scripts/mixstream
```

Then remove the device in Traktor under Preferences > Controller Manager.

## What's in the repository

| Folder | Contents |
|---|---|
| `mapping/` | The Traktor mapping (version 1). |
| `translator/` | The MIDI translator, its dependencies and the LaunchAgent template. |
| `docs/` | Interactive map (`index.html`), diagram (`mixstream-pro-go.svg`), MIDI table and the script that builds them (`build_docs.py`). |
| `tools/` | Scripts used to build and test the mapping (see below). |
| `CHANGELOG.md` | Versions of both mappings. |
| `xone-k3/` | The Allen & Heath Xone:K3 mapping, its helper, docs and tools ([README](xone-k3/README.md)). |

### Tools

- `build_tsi.py`: builds the `.tsi` in Python by cloning entries from Traktor's factory templates (Pioneer DDJ-FLX4 and DDJ-T1). It uses the [py-ni-traktor-tsi](https://github.com/troshab/py-ni-traktor-tsi) library. Usage: `python3 build_tsi.py <ddj-flx4.bin> <output.tsi> <ddj-t1.bin>`. Get the `.bin` files from the factory `.tsi` files with `extract_blob.py`. Those templates belong to Native Instruments and are not included.
- `extract_blob.py`: extracts the controller blob from a `.tsi` file.
- `update_settings.py`: with Traktor closed, swaps the mapping inside `Traktor Settings.tsi`, removes duplicates and sets the audio to the Mixstream (Master 1/2, Monitor 3/4).
- `list_devices.py`: lists the controllers in `Traktor Settings.tsi` (handy for spotting duplicates).
- `apply_on_close.sh`: waits until you close Traktor, backs up your settings, loads a new version of the mapping and opens Traktor again. Edit the paths at the top first.
- `monitor.py`, `capture_buttons.py`, `verify.py`: log what the console or the translator sends.
- `send_test.py`: sends test MIDI messages to the translator through the virtual port `Mixstream Test`.

To rebuild the interactive map and the diagram after a change: `python3 docs/build_docs.py`.

## Credits

- The console's MIDI table was captured on the hardware and checked against the public *Numark Mixstream Pro* mapping for [Mixxx](https://mixxx.org).
- Control names and numbering come from Numark's official manual (*User Guide v3.3.0*).
- The diagram is an original, simplified drawing. It uses no Numark photos or artwork.

## License

[MIT](LICENSE). Numark, Mixstream and Engine DJ are trademarks of inMusic; Traktor is a trademark of Native Instruments. This project is not affiliated with or endorsed by either company.
