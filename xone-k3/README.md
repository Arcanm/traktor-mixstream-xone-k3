# Allen & Heath Xone:K3 in Traktor Pro 4

A three-layer mapping made to sit next to the Mixstream (it also works on its own):

- **Red · stems.** Volume and mute of every stem on Deck A and B, acapella / instrumental, filter and loop
  encoders, beatjumps, play / sync, reset and FX destination per deck.
- **Blue · effects.** Four FX units, two per deck: amount and on/off of each effect, effect banks on one button,
  unit off / back.
- **Green · Deck C** (SHIFT + LAYER). Volume and headphone cue of Deck C as a Live Input (a drum machine, a
  turntable) and a MIDI Clock resync button.

[![Interactive map of the Xone:K3 mapping](../docs/images/xone-k3-map.png)](https://arcanm.github.io/traktor-mixstream-xone-k3/xone-k3/docs/)

**What each control does:** open the [interactive map](https://arcanm.github.io/traktor-mixstream-xone-k3/xone-k3/docs/)
(online, or `docs/index.html` in the downloaded repo), or read the [control reference](REFERENCE.md).

## Install

From the top folder of the repo: `./install.sh xone-k3`. See the [main README](../README.md#install).

The K3 must be on its factory MIDI setup (global channel 15, Latching Layers off; both are the defaults). Plug it
straight into the Mac: some hubs and monitor USB ports don't pass it through.

<details>
<summary>Install by hand instead</summary>

1. **Helper.**
   ```bash
   mkdir -p ~/Scripts/mixstream/k3
   cp xone-k3/helper/k3_helper.py xone-k3/helper/k3_map_colors.json ~/Scripts/mixstream/k3/
   python3 -m venv ~/Scripts/mixstream/.venv      # skip if you already have it
   ~/Scripts/mixstream/.venv/bin/pip install -r xone-k3/helper/requirements.txt
   ```
2. **Start it at login.**
   ```bash
   sed "s|HOMEDIR|$HOME|g" xone-k3/helper/com.mixstream.k3helper.plist > ~/Library/LaunchAgents/com.mixstream.k3helper.plist
   launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.mixstream.k3helper.plist
   ```
3. **Mapping.** Traktor > Preferences > Controller Manager > Add... > Import TSI > Import Other... >
   [`mapping/Xone-K3-v1.tsi`](mapping/Xone-K3-v1.tsi). Set In-Port and Out-Port to **Xone K3 Traktor**
   (not `XONE:K3`). In Preferences > Effects, turn on **4 FX units**.

</details>

## Good to know

- **The helper must be running before Traktor opens.** Traktor only sees virtual ports that exist when it starts.
  If you restart the helper with Traktor open, quit Traktor and open it again. Connect and power everything first.
- **Keep the FX units in Group mode** (three effects per unit).
- **Effect banks.** When Traktor opens, the helper loads the techno bank into the four units. To change the banks,
  edit `BANKS` in `k3_helper.py` (Traktor's effect numbers are listed above it). The banks are in the
  [reference](REFERENCE.md#blue-layer--effects).
- **Green layer.** Set Deck C to **Live Input** and route your source to it (Preferences > Input Routing). The
  clock button only helps if Traktor sends MIDI Clock to your gear: Preferences > External Sync, enable MIDI Clock,
  add a Generic MIDI device whose Out-Port is your drum machine, and start the clock in the Master Clock panel.
- **Is the helper running?** `launchctl print gui/$(id -u)/com.mixstream.k3helper | grep state` should say
  `running`. Log: `~/Scripts/mixstream/k3/k3_helper.log`. It reconnects by itself when you replug the K3.

## How it works

```
Xone:K3 ──USB MIDI──▶ k3_helper.py ──virtual port "Xone K3 Traktor"──▶ Traktor Pro 4
   ▲                        │                                               │
   └──── LEDs (RGB) ◀───────┴────────────── Traktor state ◀─────────────────┘
```

Every K3 message goes through the helper. It switches the layers and sends each one to Traktor on its own MIDI
channel, paints the LEDs with RGB colours and brightness Traktor can't send, loads the effect banks, switches a
unit's effects off and back, tells a single push of a bottom encoder (load as stems) from a double push (load as a
normal track) and makes the reset buttons blink while a deck has something to reset.

## Files

| Path | What it is |
|---|---|
| `mapping/Xone-K3-v1.tsi` | The Traktor mapping. |
| `helper/` | `k3_helper.py`, the K3 map colours it resends, its requirements and the LaunchAgent template. |
| `docs/` | Interactive map and [MIDI table](docs/midi-table.md). |
| `tools/build_k3.py` | Builds the `.tsi` from Traktor factory templates (not included, listed at the top of the script). Usage: `python3 build_k3.py <DDJ-FLX4.tsi> <output.tsi> <version>`. |
| `tools/install_k3.py` | With Traktor closed: swaps only the K3 device in `Traktor Settings.tsi` and sets up 4 FX units. |
| `tools/apply_k3_on_close.sh` | Waits for you to quit Traktor, backs up, runs `install_k3.py` and opens Traktor. |
| `tools/tsitools.py` | Small reader / writer for Traktor's `.tsi` controller data (same file as in `mixstream-pro-go/tools`). |

## Credits

The MIDI table was read from the hardware; control names follow Allen & Heath's Xone:K3 user guide. The direct RGB
LED message comes from the [myCatnip Xone:K3 mapping for Mixxx](https://github.com/myCatnip/mixxx-k3-myCatnip). The
drawing in the map is original, not Allen & Heath artwork. Xone is a trademark of Allen & Heath; Traktor is a
trademark of Native Instruments. Not affiliated with either.
