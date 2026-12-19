# Mixstream Pro Go MIDI table (captured on the hardware, Nov 26 2026)

macOS MIDI port: `MIXSTREAM PRO GO` (input and output). Control names come from the manual (v3.3.0).
Buttons: 127 = pressed, 0 = released. Faders and knobs: 0 to 127.

## Decks (Deck 1 = note 0x92 / CC 0xB2 · Deck 2 = note 0x93 / CC 0xB3)
| Control | MIDI | Note |
|---|---|---|
| Sync | Note 08 | |
| Cue | Note 09 | |
| Play/Pause | Note 0A | |
| Shift | Note 1C | |
| Scratch Mode | Note 23 | |
| Pitch Bend – / + | Note 1D / 1E | |
| Mode Cue / Saved Loop / Roll / Auto Loop | Note 0B / 0C / 0D / 0E | |
| Pads 1–4 | Note 0F–12 | |
| Platter touch | Note 21 | |
| Jog (platter and edge) | CC 37 (MSB) + 4D (LSB) | ABSOLUTE 14-bit position. Needs the translator. The edge sends the same thing without touch. |
| Pitch Fader | CC 1F (MSB) + 4B (LSB) | 14 bits. Top (–) = 0, bottom (+) = 127. Needs inverting. |

## Mixer (Channel 1 = 0xB0 / 0x90 · Channel 2 = 0xB1 / 0x91)
| Control | MIDI |
|---|---|
| Channel Level | CC 03 |
| EQ high / mid / low | CC 04 / 06 / 08 |
| Filter (center = 64) | CC 0B |
| Channel Fader | CC 0E |
| Headphone Preview | Note 0D (on 0x90 / 0x91) |

## Global
| Control | MIDI | Note |
|---|---|---|
| Crossfader | BF 0E | |
| Headphone Mix | BF 09 | |
| Headphone Volume | BF 0A | |
| Speaker Level | BF 11 | Confirmed with a single-knob capture (same as Mixxx) |
| Main Level | BF 0F | Confirmed by elimination |
| Browse Knob (turn) | BF 05 | Relative: 01 = right, 7F = left |
| Browse Knob (push) | 9F 06 | |
| Load 1 / Load 2 | 9F 01 / 9F 02 | |
| Back | 9F 03 | |
| View | 9F 10 | |
| Lighting | 9F 22 | Not in the Mixxx mapping |
| Control Center | 9F 07 | |
| FX Select Echo / Flanger / Delay / Phaser | 94 00 / 01 / 02 / 03 | |
| Effects Toggle Deck 1 / Deck 2 | 94 04 / 95 04 | 1 = away from you (latched), 2 = toward you (momentary), 0 = center |

## Outputs (LEDs)
- 127 = on, 1 = dim, 0 = off, on the same note as the button.
- 0x90 0x75 = all LEDs (from the Mixxx mapping).
- VU: BF 20 (L) and BF 21 (R) (from the Mixxx mapping, not used here).
