# Tabla MIDI de la Mixstream Pro Go (capturada en tu equipo el 26 nov 2026)

Puerto MIDI en macOS: `MIXSTREAM PRO GO` (entrada y salida). Los nombres de los controles vienen del manual v3.3.0.
Botones: 127 = presionado, 0 = soltado. Faders y knobs: 0 a 127.

## Decks (Deck 1 = nota 0x92 / CC 0xB2 · Deck 2 = nota 0x93 / CC 0xB3)
| Control | MIDI | Nota |
|---|---|---|
| Sync | Nota 08 | |
| Cue | Nota 09 | |
| Play/Pause | Nota 0A | |
| Shift | Nota 1C | |
| Scratch Mode | Nota 23 | |
| Pitch Bend – / + | Nota 1D / 1E | |
| Modo Cue / Saved Loop / Roll / Auto Loop | Nota 0B / 0C / 0D / 0E | |
| Pads 1–4 | Nota 0F–12 | |
| Touch del plato | Nota 21 | |
| Jog (plato y orilla) | CC 37 (MSB) + 4D (LSB) | Posición ABSOLUTA de 14 bits. Necesita traductor. La orilla manda lo mismo pero sin touch. |
| Pitch Fader | CC 1F (MSB) + 4B (LSB) | 14 bits. Arriba (–) = 0, abajo (+) = 127. Hay que invertirlo. |

## Mixer (Canal 1 = 0xB0 / 0x90 · Canal 2 = 0xB1 / 0x91)
| Control | MIDI |
|---|---|
| Channel Level | CC 03 |
| EQ alto / medio / bajo | CC 04 / 06 / 08 |
| Filter (centro = 64) | CC 0B |
| Channel Fader | CC 0E |
| Headphone Preview | Nota 0D (en 0x90 / 0x91) |

## Global
| Control | MIDI | Nota |
|---|---|---|
| Crossfader | BF 0E | |
| Headphone Mix | BF 09 | |
| Headphone Volume | BF 0A | |
| Speaker Level (bocinas) | BF 11 | Confirmado con una toma de un solo knob (igual que Mixxx) |
| Main Level (master) | BF 0F | Confirmado por descarte |
| Browse Knob (giro) | BF 05 | Relativo: 01 = derecha, 7F = izquierda |
| Browse Knob (presionar) | 9F 06 | Según Mixxx. No capturado. |
| Load 1 / Load 2 | 9F 01 / 9F 02 | |
| Back | 9F 03 | |
| View | 9F 10 | |
| Botón Lighting (izquierda) | 9F 22 | No viene en Mixxx |
| Botón de configuración (derecha) | 9F 07 | |
| FX Select Echo / Flanger / Delay / Phaser | 94 00 / 01 / 02 / 03 | En el orden en que los presionaste |
| Effects Toggle Deck 1 / Deck 2 | 94 04 / 95 04 | 1 = arriba (se queda), 2 = abajo (momentáneo), 0 = centro |

## Salidas (LEDs, según Mixxx, falta probar)
- 127 = encendido, 1 = tenue, 0 = apagado, en la misma nota del botón.
- 0x90 0x75 = todos los LEDs.
- VU: BF 20 (L) y BF 21 (R).
