# Xone:K3 · control reference

Everything each control does in each layer. Columns 1–2 control Deck A and columns 3–4 Deck B. Stems: drums, bass, melody (Traktor's "other") and vocals. The same information is in the [interactive map](docs/index.html), and the MIDI messages are in the [MIDI table](docs/midi-table.md).

## Red layer · stems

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

## Blue layer · effects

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

## Green layer · Deck C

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

