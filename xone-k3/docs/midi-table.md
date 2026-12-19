# Xone:K3 MIDI table (read from the hardware, Dec 1 2026)

macOS MIDI port: `XONE:K3` (input and output). Factory map, global MIDI channel 15
(notes `0x9E`, CC `0xBE`), Latching Layers off. Columns 1 to 4 from left to right.

## What the K3 sends

| Control | Col 1 | Col 2 | Col 3 | Col 4 | Type |
|---|---|---|---|---|---|
| Top encoder · turn | CC 0 | CC 1 | CC 2 | CC 3 | relative: 1 = right, 127 = left |
| Top encoder · push | note 52 | 53 | 54 | 55 | note on/off |
| Knob row 1 | CC 4 | 5 | 6 | 7 | 0–127 |
| Button row 1 | note 48 | 49 | 50 | 51 | note on/off |
| Knob row 2 | CC 8 | 9 | 10 | 11 | 0–127 |
| Button row 2 | note 44 | 45 | 46 | 47 | note on/off |
| Knob row 3 | CC 12 | 13 | 14 | 15 | 0–127 |
| Button row 3 | note 40 | 41 | 42 | 43 | note on/off |
| Fader | CC 16 | 17 | 18 | 19 | 0–127 |
| Matrix row 1 | note 36 | 37 | 38 | 39 | note on/off |
| Matrix row 2 | note 32 | 33 | 34 | 35 | note on/off |
| Matrix row 3 | note 28 | 29 | 30 | 31 | note on/off |
| Matrix row 4 | note 24 | 25 | 26 | 27 | note on/off |

Bottom row: LAYER = note 12 · left encoder turn = CC 20, push = note 13 · right encoder turn = CC 21,
push = note 14 · SHIFT = note 15.

## LEDs

- Each button has three colours, one per note: the button's own note, note + 36 and note + 72. Each colour is
  set in Xone Controller Editor (16-colour palette).
- Any velocity above 0 lights that colour; 0 or note off shows the dim background. Each button shows only the
  last message it got. The K3 ignores a repeated value on the same note, so the helper alternates 126/125.
- Direct RGB with brightness (used by the helper, method from the
  [myCatnip Mixxx mapping](https://github.com/myCatnip/mixxx-k3-myCatnip)):
  `F0 00 00 1A 50 15 00 0E <LED index> <r> <g> <b> <brightness> F7`.
- Colour of one colour slot, the same message Xone Controller Editor sends:
  `F0 00 00 1A 50 15 04 <LED index> <slot> <palette colour> 10 00 01 <note> 00 00 00 7F 00 00 00 00 00 00 00 F7`.
  `helper/k3_map_colors.json` holds the 102 messages of the map's colours.
- Only replay SysEx you captured from Xone Controller Editor. Unknown SysEx can reset the K3 to factory
  settings and leave it in update mode.

## What Traktor gets (virtual port `Xone K3 Traktor`)

Everything goes through `k3_helper.py`, which moves some controls to other channels depending on the layer.

| Channel | Used for |
|---|---|
| 15 | Red layer and everything that is the same in every layer (the K3's own channel). Also the LEDs Traktor sends back. |
| 14 | Blue layer: knobs CC 4–15, top buttons 40–51 and their LEDs. |
| 13 | Green layer: CC 16 (Deck C volume), note 24 (Deck C cue and its LED), note 125 (MIDI Clock sync). |
| 1–12 | Effect banks: channel 1 + unit × 3 + slot, note = Traktor effect number (Effect Selector, direct). |
| 16 | State Traktor reports to the helper (never sent to the K3): per deck, base 0 = Deck A, 32 = Deck B; +0..3 stem playing, +4..7 stem volume, +8 filter on, +9 FX destination (0..4), +10/+11 dry/wet of the deck's two FX units, +12 filter value. |

Notes 96 / 97 on channel 15 = load as a normal track to Deck A / B (the helper sends them on a double push).

## Traktor modifiers

Traktor modifiers are global, shared by every controller. This mapping uses **M1** (Shift, the same one the
Mixstream mapping uses), **M2 / M3** (FX destination of Deck A / B) and **M6 / M8** (acapella / instrumental
state of Deck A / B). The Mixstream mapping uses M1, M4, M5 and M7, so both can run at the same time.
