# Numark Mixstream Pro Go in Traktor Pro 4

Turns the Mixstream Pro Go into a full Traktor controller: mixer, browser, platters with scratch, pitch, the
four pad modes with two banks each, effects and LEDs. Only the touchscreen doesn't work (it is Engine DJ only).

[![Interactive map of the Mixstream Pro Go mapping](../docs/images/mixstream-map.png)](https://arcanm.github.io/traktor-mixstream-xone-k3/mixstream-pro-go/docs/)

**What each control does:** open the [interactive map](https://arcanm.github.io/traktor-mixstream-xone-k3/mixstream-pro-go/docs/)
(online, or `docs/index.html` in the downloaded repo), or read the [control reference](REFERENCE.md).

## Install

From the top folder of the repo: `./install.sh mixstream`. It also sets Traktor's audio to the Mixstream (it asks
first). See the [main README](../README.md#install).

Before you start, put the console in **computer mode**: on its screen, tap the computer icon in the top bar
(manual, *Computer Mode*). macOS then shows the MIDI port `MIXSTREAM PRO GO` and the audio device
`MIXSTREAM PRO GO Audio`. No driver and no IAC Driver needed.

<details>
<summary>Install by hand instead</summary>

1. **Translator.**
   ```bash
   mkdir -p ~/Scripts/mixstream && cp mixstream-pro-go/translator/translator.py ~/Scripts/mixstream/
   python3 -m venv ~/Scripts/mixstream/.venv
   ~/Scripts/mixstream/.venv/bin/pip install -r mixstream-pro-go/translator/requirements.txt
   ```
2. **Start it at login.**
   ```bash
   sed "s|HOMEDIR|$HOME|g" mixstream-pro-go/translator/com.mixstream.translator.plist > ~/Library/LaunchAgents/com.mixstream.translator.plist
   launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mixstream.translator.plist
   ```
3. **Mapping.** Traktor > Preferences > Controller Manager > Add... > Import TSI > Import Other... >
   [`mapping/Mixstream-Pro-Go-v1.tsi`](mapping/Mixstream-Pro-Go-v1.tsi). Set In-Port and Out-Port to
   **Mixstream Traktor** (not `MIXSTREAM PRO GO`).
4. **Audio.** Preferences > Audio Setup: **MIXSTREAM PRO GO Audio**. Output Routing: Mixing Mode **Internal**,
   Master **1/2**, Monitor (headphones) **3/4**.

</details>

## Good to know

- **Import it only once.** With two "Mixstream Pro Go" devices in the Controller Manager every message arrives
  twice: Play and Sync cancel themselves and the browser jumps two steps. Delete the extra one.
- **View button.** View switches between the Mixer and Parallel layouts and Shift + View opens Browser. It picks
  them by their position in Traktor's Layout Manager (Essential, Extended, Browser, Mixer, Parallel, Preparation),
  so don't reorder them.
- **Traktor stores audio routing per sound card.** If you switch devices, check Master and Monitor again.
- **Is the translator running?** `launchctl print gui/$(id -u)/com.mixstream.translator | grep state` should say
  `running`. Log: `~/Scripts/mixstream/translator.log`. It comes back by itself if it crashes or you replug the
  console. Don't run a second copy by hand.

## How it works

```
Mixstream Pro Go ──USB MIDI──▶ translator.py ──virtual port "Mixstream Traktor"──▶ Traktor Pro 4
        ▲                           │                                                 │
        └─────────── LEDs ◀─────────┴──────────────── Traktor state ◀──────────────────┘
```

The console sends the platter position as an absolute 14-bit value and Traktor only understands relative jogs.
The translator converts the platters, sends the pitch fader as 14 bits, keeps the pad modes, banks and Shift,
runs the folder browser, drives the LEDs, turns on Flux in smart scratch, detects the double tap on Load (instant
double) and sets Engine-style pitch ranges (4, 8, 10, 20, 50, 100 %).

## Files

| Path | What it is |
|---|---|
| `mapping/Mixstream-Pro-Go-v1.tsi` | The Traktor mapping. |
| `translator/` | `translator.py`, its requirements and the LaunchAgent template. |
| `docs/` | Interactive map, diagram, [MIDI table](docs/midi-table.md) and `build_docs.py`, which rebuilds the map and diagram. |
| `tools/build_tsi.py` | Builds the `.tsi` from Traktor's factory DDJ-FLX4 and DDJ-T1 templates (not included; extract them with `extract_blob.py`). Needs [py-ni-traktor-tsi](https://github.com/troshab/py-ni-traktor-tsi). |
| `tools/update_settings.py` | With Traktor closed: swaps the Mixstream device in `Traktor Settings.tsi` and sets the audio (`--keep-audio` skips that). |
| `tools/list_devices.py` | Lists the controllers in `Traktor Settings.tsi`. |
| `tools/tsitools.py` | Small reader / writer for Traktor's `.tsi` controller data (same file as in `xone-k3/tools`). |
| `tools/apply_on_close.sh` | Waits for you to quit Traktor, backs up, loads a new mapping and opens Traktor. |
| `tools/monitor.py`, `capture_buttons.py`, `verify.py`, `send_test.py` | Log or send MIDI for testing. |

## Credits

The MIDI table was captured on the hardware and checked against the public *Numark Mixstream Pro* mapping for
[Mixxx](https://mixxx.org). Control names and numbers come from Numark's manual (*User Guide v3.3.0*). The diagram is
an original drawing, not Numark artwork. Numark, Mixstream and Engine DJ are trademarks of inMusic; Traktor is a
trademark of Native Instruments. Not affiliated with either.
