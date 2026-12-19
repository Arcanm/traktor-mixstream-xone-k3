"""Builds the visual reference for the Mixstream Pro Go -> Traktor Pro 4 mapping.

Outputs (in this folder):
  index.html             interactive page, English with a Spanish switch (works as is on GitHub Pages)
  mixstream-pro-go.svg   static diagram with the manual's numbers (for the README)

The diagram is an original, simplified drawing of the console (no Numark photos or artwork).
Control names and numbering come from the official manual
"Mixstream Pro, Mixstream Pro+, Mixstream Pro Go - User Guide v3.3.0" (Top Panel, numbers 1-35).
What each control does comes from tools/build_tsi.py (mapping v1) and translator/translator.py.

Usage: python3 docs/build_docs.py
"""

import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 640

# ---------------------------------------------------------------------------
# What each control does, in English and Spanish. Key = control from the manual.
# 'num' = number in the manual (Top Panel). Each text is (English, Spanish).
# ---------------------------------------------------------------------------
GROUPS = {
    'browser': ('Browser', 'Browser'),
    'mixer': ('Mixer', 'Mixer'),
    'phones': ('Headphones', 'Audífonos'),
    'fx': ('Effects', 'Efectos'),
    'deck': ('Deck', 'Deck'),
    'pads': ('Pads', 'Pads'),
    'center': ('Center', 'Centro'),
    'console': ('Console', 'Consola'),
}


def info_entry(num, name, group, func, shift=None, midi=('—', '—')):
    """Describe one control: manual number, name (EN, ES), group, function, Shift function, MIDI (in, out)."""
    if isinstance(name, str):
        name = (name, name)
    return {'num': num, 'name': name, 'group': group, 'func': func, 'shift': shift, 'midi': midi}


INFO = {
    'screen': info_entry(
        1,
        'Touchscreen',
        'center',
        (
            'Does not work with Traktor. The screen only works with Engine DJ.',
            'No funciona con Traktor. La pantalla solo trabaja con Engine DJ.',
        ),
    ),
    'browse': info_entry(
        2,
        'Browse Knob',
        'browser',
        (
            (
                'Turn: move up and down the track list. After pressing Back (Back LED on) it moves through the folders. '
                'Push while in folders: opens the folder and you stay in folders. Push again without turning: back to the track list.'
            ),
            (
                'Girar: sube y baja en la lista de canciones. Si presionaste Back (LED de Back prendido) se mueve por las carpetas. '
                'Presionar estando en carpetas: abre la carpeta y te quedas en carpetas. Presionar otra vez sin girar: regresas a la lista de canciones.'
            ),
        ),
        (
            'Shift + turn: moves through the folders without going through Back.',
            'Shift + girar: se mueve por las carpetas sin pasar por Back.',
        ),
        ('Turn CC 0x05 · push note 0x06 (channel 16, 9F/BF)', 'Giro CC 0x05 · presionar nota 0x06 (canal 16, 9F/BF)'),
    ),
    'load': info_entry(
        '3 · 4',
        'Load 1 / Load 2',
        'browser',
        (
            (
                'Loads the selected track to Deck 1 (Load 1) or Deck 2 (Load 2). '
                'Quick double tap (under 0.4 s): instant double, copies the track playing on the other deck at the same position.'
            ),
            (
                'Carga la canción seleccionada en el Deck 1 (Load 1) o en el Deck 2 (Load 2). '
                'Doble toque rápido (menos de 0.4 s): instant double, copia la canción que suena en el otro deck, en la misma posición.'
            ),
        ),
        midi=('Notes 0x01 / 0x02 (9F)', 'Notas 0x01 / 0x02 (9F)'),
    ),
    'back': info_entry(
        5,
        'Back',
        'browser',
        (
            'Switches browsing to the folders (the Back LED lights up). If you are already in folders, it closes the open folder.',
            'Pasa la navegación a las carpetas (se prende el LED de Back). Si ya estás en carpetas, cierra la carpeta abierta.',
        ),
        midi=('Note 0x03 (9F)', 'Nota 0x03 (9F)'),
    ),
    'view': info_entry(
        6,
        'View',
        'browser',
        (
            'Switches the Traktor layout between Mixer and Parallel.',
            'Cambia el layout de Traktor entre Mixer y Parallel.',
        ),
        (
            'Shift + View: opens the Browser layout (big track list). Press View again to go back to the layout you had.',
            'Shift + View: abre el layout Browser (lista grande). Al presionar View otra vez regresas al layout que tenías.',
        ),
        ('Note 0x10 (9F)', 'Nota 0x10 (9F)'),
    ),
    'lighting': info_entry(
        7,
        'Lighting',
        'browser',
        (
            "Adds or removes the selected track from Traktor's Preparation list.",
            'Agrega o quita la canción seleccionada de la lista de Preparación (Preparation) de Traktor.',
        ),
        midi=('Note 0x22 (9F)', 'Nota 0x22 (9F)'),
    ),
    'control': info_entry(
        8,
        'Control Center',
        'browser',
        (
            "Starts or stops recording your set with Traktor's Audio Recorder. The LED stays on while recording.",
            'Empieza o detiene la grabación del set con el Audio Recorder de Traktor. El LED se queda prendido mientras graba.',
        ),
        midi=('Note 0x07 (9F)', 'Nota 0x07 (9F)'),
    ),
    'shift': info_entry(
        9,
        'Shift',
        'deck',
        (
            'Hold it to use the secondary functions. Use the Shift on the same deck as the control.',
            'Mantenlo presionado para usar las funciones secundarias. Usa el Shift del mismo deck que el control.',
        ),
        midi=('Note 0x1C (92 / 93)', 'Nota 0x1C (92 / 93)'),
    ),
    'level': info_entry(
        10,
        'Channel Level',
        'mixer',
        ('Channel gain in Traktor.', 'Gain del canal en Traktor.'),
        midi=('CC 0x03 (B0 / B1)', 'CC 0x03 (B0 / B1)'),
    ),
    'eq': info_entry(
        11,
        'Channel EQ',
        'mixer',
        (
            'Channel EQ in Traktor: highs (High), mids (Mid) and lows (Low).',
            'EQ del canal en Traktor: agudos (High), medios (Mid) y graves (Low).',
        ),
        midi=('CC 0x04 / 0x06 / 0x08 (B0 / B1)', 'CC 0x04 / 0x06 / 0x08 (B0 / B1)'),
    ),
    'filter': info_entry(
        12,
        'Filter',
        'mixer',
        (
            "Channel filter (Traktor's Mixer FX Filter). It turns on by itself when you move it. Centered it does nothing; left cuts the highs, right cuts the lows.",
            'Filtro del canal (Mixer FX Filter de Traktor). Se prende solo al moverlo. Al centro no filtra; a la izquierda quita agudos, a la derecha quita graves.',
        ),
        midi=('CC 0x0B (B0 / B1), center = 64', 'CC 0x0B (B0 / B1), centro = 64'),
    ),
    'fxsel': info_entry(
        13,
        'FX Select',
        'fx',
        (
            (
                "Echo, Flanger, Delay and Phaser: loads that effect in Traktor's FX Units 1 and 2 (Echo uses Delay T3). "
                'The last one pressed stays bright and the others dim.'
            ),
            (
                'Echo, Flanger, Delay y Phaser: pone ese efecto en las FX Unit 1 y 2 de Traktor (Echo usa el Delay T3). '
                'El último que presionaste se queda con luz fuerte y los demás tenues.'
            ),
        ),
        midi=('Notes 0x00–0x03 (94)', 'Notas 0x00–0x03 (94)'),
    ),
    'fxtog': info_entry(
        14,
        'Effects Toggle',
        'fx',
        (
            (
                "Away from you (latched): turns on the deck's FX Unit with the selected effect and Dry/Wet at 60 %. "
                'Toward you (momentary): the same, only while you hold it. Center: off. Deck 1 uses FX Unit 1 and Deck 2 uses FX Unit 2.'
            ),
            (
                'Hacia adelante (se queda): prende la FX Unit del deck con el efecto elegido y Dry/Wet al 60 %. '
                'Hacia ti (momentáneo): lo mismo, solo mientras lo sostienes. Al centro: apagado. Deck 1 usa la FX Unit 1 y Deck 2 la FX Unit 2.'
            ),
        ),
        midi=(
            'Note 0x04 (94 / 95): 1 away, 2 toward you, 0 center',
            'Nota 0x04 (94 / 95): 1 adelante, 2 hacia ti, 0 centro',
        ),
    ),
    'chfader': info_entry(
        15,
        'Channel Fader',
        'mixer',
        ('Channel volume in Traktor.', 'Volumen del canal en Traktor.'),
        midi=('CC 0x0E (B0 / B1)', 'CC 0x0E (B0 / B1)'),
    ),
    'xfader': info_entry(
        16,
        'Crossfader',
        'mixer',
        ("Traktor's crossfader between Deck 1 and Deck 2.", 'Crossfader de Traktor entre el Deck 1 y el Deck 2.'),
        midi=('CC 0x0E (BF)', 'CC 0x0E (BF)'),
    ),
    'meters': info_entry(
        17,
        'Main Level Meters',
        'mixer',
        (
            'They work. The console drives them itself, so they are not part of the Traktor mapping.',
            'Sí funcionan. Los maneja la consola sola, por eso no van en el mapeo de Traktor.',
        ),
    ),
    'pfl': info_entry(
        18,
        'Headphone Preview',
        'mixer',
        (
            'Sends the channel to the headphones (Traktor Cue). The LED shows when it is on.',
            'Manda el canal a los audífonos (Cue de Traktor). El LED muestra si está activo.',
        ),
        midi=('Note 0x0D (90 / 91)', 'Nota 0x0D (90 / 91)'),
    ),
    'hpmix': info_entry(
        19,
        'Headphone Mix',
        'phones',
        (
            'Blend between Cue and Master in the headphones (Traktor).',
            'Mezcla entre el Cue y el Master en los audífonos (Traktor).',
        ),
        midi=('CC 0x09 (BF)', 'CC 0x09 (BF)'),
    ),
    'hpvol': info_entry(
        20,
        'Headphone Volume',
        'phones',
        ('Headphone volume (Traktor).', 'Volumen de los audífonos (Traktor).'),
        midi=('CC 0x0A (BF)', 'CC 0x0A (BF)'),
    ),
    'platter': info_entry(
        21,
        'Platter',
        'deck',
        (
            (
                'Touching the top: scratch, depending on the Scratch Mode button. Turning the outer edge: pitch bend (speeds up or slows down a little). '
                'With Scratch Mode off, the whole platter bends.'
            ),
            (
                'Tocando la parte de arriba: scratch, según el modo del botón Scratch Mode. Girando la orilla: pitch bend (acelera o frena un poco). '
                'Con Scratch Mode apagado, todo el plato hace pitch bend.'
            ),
        ),
        midi=(
            'Absolute 14-bit position CC 0x37 + 0x4D, touch note 0x21. The translator turns it into relative steps.',
            'Posición absoluta de 14 bits CC 0x37 + 0x4D, touch nota 0x21. El traductor la convierte a relativo.',
        ),
    ),
    'scratch': info_entry(
        22,
        'Scratch Mode',
        'deck',
        (
            (
                'Three states, like Engine. Bright: smart scratch (Traktor Flux: when you let go, the track carries on where it would have been). '
                'Dim: normal scratch, like vinyl. Pressing switches between the two.'
            ),
            (
                'Tres estados, como en Engine. Luz fuerte: smart scratch (Flux de Traktor, al soltar el plato la canción sigue donde iba). '
                'Luz tenue: scratch normal, como vinilo. Presionar alterna entre los dos.'
            ),
        ),
        (
            'Shift + Scratch Mode: turns scratch off (LED off) and the platter only bends. Press again to go back to smart.',
            'Shift + Scratch Mode: apaga el scratch (luz apagada) y el plato solo hace pitch bend. Presionar otra vez regresa a smart.',
        ),
        ('Note 0x23 (92 / 93)', 'Nota 0x23 (92 / 93)'),
    ),
    'sync': info_entry(
        23,
        'Sync / Sync Off',
        'deck',
        (
            'Turns Sync on or off. Bright = on, dim = off.',
            'Prende o apaga Sync. Luz fuerte = prendido, tenue = apagado.',
        ),
        ('Shift + Sync: turns Keylock on or off.', 'Shift + Sync: prende o apaga Keylock.'),
        ('Note 0x08 (92 / 93)', 'Nota 0x08 (92 / 93)'),
    ),
    'cue': info_entry(
        24,
        'Cue / Previous',
        'deck',
        (
            'Traktor Cue. The LED is bright when paused and dim while playing.',
            'Cue de Traktor. La luz está fuerte en pausa y tenue mientras suena.',
        ),
        ('Shift + Cue: back to the start of the track.', 'Shift + Cue: regresa al inicio del track.'),
        ('Note 0x09 (92 / 93)', 'Nota 0x09 (92 / 93)'),
    ),
    'play': info_entry(
        25,
        'Play/Pause',
        'deck',
        (
            'Play and pause. The LED is solid while playing and blinks when paused.',
            'Play y pausa. La luz se queda fija mientras suena y parpadea en pausa.',
        ),
        (
            'Shift + Play: stutter, jumps back to the cue and keeps playing.',
            'Shift + Play: stutter, regresa al cue y sigue tocando.',
        ),
        ('Note 0x0A (92 / 93)', 'Nota 0x0A (92 / 93)'),
    ),
    'pitch': info_entry(
        26,
        'Pitch Fader',
        'deck',
        (
            'Deck tempo with 14-bit resolution. Up is minus, down is plus. The tempo follows the fader right away (no soft takeover).',
            'Tempo del deck, con 14 bits de resolución. Arriba es menos, abajo es más. El tempo sigue al fader de inmediato (sin soft takeover).',
        ),
        midi=('CC 0x1F + 0x4B (B2 / B3)', 'CC 0x1F + 0x4B (B2 / B3)'),
    ),
    'bend': info_entry(
        27,
        'Pitch Bend – / +',
        'deck',
        (
            'Slows down (–) or speeds up (+) for a moment while you hold it.',
            'Mientras lo sostienes baja (–) o sube (+) la velocidad un momento.',
        ),
        (
            'Shift + Pitch Bend: changes the Pitch Fader range between 4, 8, 10, 20, 50 and 100 %. – lowers the range, + raises it.',
            'Shift + Pitch Bend: cambia el rango del Pitch Fader entre 4, 8, 10, 20, 50 y 100 %. – baja el rango, + lo sube.',
        ),
        ('Notes 0x1D / 0x1E (92 / 93)', 'Notas 0x1D / 0x1E (92 / 93)'),
    ),
    'pads': info_entry(
        28,
        'Performance Pads',
        'pads',
        (
            'They do something different in each pad mode (Cue, Saved Loop, Auto Loop or Roll). Press the mode button again for bank 2 (the mode LED blinks).',
            'Hacen algo distinto según el modo de pads (Cue, Saved Loop, Auto Loop o Roll). Presiona el botón del modo otra vez para el banco 2 (la luz del modo parpadea).',
        ),
        ('In Cue mode, Shift + pad deletes that hot cue.', 'En modo Cue, Shift + pad borra ese hot cue.'),
        ('Notes 0x0F–0x12 (92 / 93)', 'Notas 0x0F–0x12 (92 / 93)'),
    ),
    'm-cue': info_entry(
        29,
        ('Cue (mode)', 'Cue (modo)'),
        'pads',
        (
            'Cue mode. Bank 1 = hot cues 1–4, bank 2 = hot cues 5–8. A pad sets the hot cue if it is empty or jumps to it; a bright pad means there is a cue.',
            'Modo Cue. Banco 1 = hot cues 1–4, banco 2 = hot cues 5–8. El pad pone el hot cue si está vacío o salta a él; la luz fuerte indica que hay cue.',
        ),
        ('Shift + pad: deletes that hot cue.', 'Shift + pad: borra ese hot cue.'),
        ('Note 0x0B (92 / 93)', 'Nota 0x0B (92 / 93)'),
    ),
    'm-saved': info_entry(
        30,
        ('Saved Loop (mode)', 'Saved Loop (modo)'),
        'pads',
        (
            (
                'Manual loop. Bank 1: pad 1 sets the loop start and then the end (it stays lit while the loop is active), '
                'pad 2 reloop (turns the last loop on or off), pad 3 halves the loop, pad 4 doubles it. '
                'Bank 2: beatjump –4, +4, –8 and +8 beats (moves the loop if one is active).'
            ),
            (
                'Loop manual. Banco 1: pad 1 marca el inicio y luego el final del loop (se queda prendido mientras el loop está activo), '
                'pad 2 reloop (prende o apaga el último loop), pad 3 loop a la mitad, pad 4 loop al doble. '
                'Banco 2: beatjump –4, +4, –8 y +8 beats (si hay loop activo, lo mueve).'
            ),
        ),
        midi=('Note 0x0C (92 / 93)', 'Nota 0x0C (92 / 93)'),
    ),
    'm-auto': info_entry(
        31,
        ('Auto Loop (mode)', 'Auto Loop (modo)'),
        'pads',
        (
            'Bank 1: 4, 8, 16 and 32 beat loops. Bank 2: 1/8, 1/4, 1/2 and 1 beat. The same pad again turns the loop off.',
            'Banco 1: loops de 4, 8, 16 y 32 beats. Banco 2: 1/8, 1/4, 1/2 y 1 beat. El mismo pad otra vez apaga el loop.',
        ),
        midi=('Note 0x0E (92 / 93)', 'Nota 0x0E (92 / 93)'),
    ),
    'm-roll': info_entry(
        32,
        ('Roll (mode)', 'Roll (modo)'),
        'pads',
        (
            'Loop roll while you hold the pad. Bank 1: 1/16, 1/8, 1/4 and 1/2 beat. Bank 2: 1, 2, 4 and 8 beats. Shift + Roll (Sampler in Engine) is not mapped.',
            'Loop roll mientras sostienes el pad. Banco 1: 1/16, 1/8, 1/4 y 1/2 beat. Banco 2: 1, 2, 4 y 8 beats. Shift + Roll (Sampler en Engine) no está mapeado.',
        ),
        midi=('Note 0x0D (92 / 93)', 'Nota 0x0D (92 / 93)'),
    ),
    'speakers': info_entry(
        33,
        'Speakers',
        'console',
        (
            "The console's built-in speakers. They play the same audio as the Main output.",
            'Bocinas de la consola. Suenan igual que la salida Main.',
        ),
    ),
    'main': info_entry(
        34,
        'Main Level',
        'console',
        (
            'Volume of the Main output. It works: it is a console control, so it is not part of the Traktor mapping.',
            'Volumen de la salida Main. Sí funciona: es control de la consola, por eso no va en el mapeo de Traktor.',
        ),
        midi=('CC 0x0F (BF)', 'CC 0x0F (BF)'),
    ),
    'spk': info_entry(
        35,
        'Speaker Level',
        'console',
        (
            'Volume of the built-in speakers. It works: it is a console control, so it is not part of the Traktor mapping.',
            'Volumen de las bocinas. Sí funciona: es control de la consola, por eso no va en el mapeo de Traktor.',
        ),
        midi=('CC 0x11 (BF)', 'CC 0x11 (BF)'),
    ),
}

# What each pad does per mode and bank (from translator.py). Same in both languages.
PADS = {
    'cue': {1: ['Cue 1', 'Cue 2', 'Cue 3', 'Cue 4'], 2: ['Cue 5', 'Cue 6', 'Cue 7', 'Cue 8']},
    'saved': {1: ['In / Out', 'Reloop', 'Loop ÷2', 'Loop ×2'], 2: ['Jump –4', 'Jump +4', 'Jump –8', 'Jump +8']},
    'auto': {1: ['4', '8', '16', '32'], 2: ['1/8', '1/4', '1/2', '1']},
    'roll': {1: ['1/16', '1/8', '1/4', '1/2'], 2: ['1', '2', '4', '8']},
}
PADS_SHIFT = {
    'en': {
        'cue': {
            1: ['Delete 1', 'Delete 2', 'Delete 3', 'Delete 4'],
            2: ['Delete 5', 'Delete 6', 'Delete 7', 'Delete 8'],
        }
    },
    'es': {
        'cue': {
            1: ['Borrar 1', 'Borrar 2', 'Borrar 3', 'Borrar 4'],
            2: ['Borrar 5', 'Borrar 6', 'Borrar 7', 'Borrar 8'],
        }
    },
}
MODES = [
    ('cue', 'Cue', 'm-cue'),
    ('saved', 'Saved Loop', 'm-saved'),
    ('auto', 'Auto Loop', 'm-auto'),
    ('roll', 'Roll', 'm-roll'),
]

# ---------------------------------------------------------------------------
# Drawing. Each part: (info, id, shape, params, label, badge (x, y) or None)
# ---------------------------------------------------------------------------
parts = []


def place(info, pid, shape, label=None, badge=None, **kw):
    """Add a part to the drawing: its INFO key, SVG id, shape, label, badge position and shape parameters."""
    parts.append(dict(info=info, id=pid, shape=shape, label=label, badge=badge, **kw))


place('hpmix', 'hpmix', 'knob', 'MIX', (18, 14), cx=40, cy=36, r=13)
place('hpvol', 'hpvol', 'knob', 'VOLUME', (114, 14), cx=92, cy=36, r=13)
place('main', 'main', 'knob', 'MAIN', (1086, 14), cx=1108, cy=36, r=13)
place('spk', 'spk', 'knob', 'SPEAKER', (1182, 14), cx=1160, cy=36, r=13)

for d, ox in ((1, 0), (2, 792)):
    first = d == 1
    place('platter', f'platter{d}', 'platter', None, (ox + 72, 96) if first else None, cx=ox + 200, cy=214, r=148)
    place(
        'scratch',
        f'scratch{d}',
        'rbtn',
        'SCRATCH',
        (ox + 22, 352) if first else None,
        cx=ox + 42,
        cy=366,
        r=12,
        lx=ox + 60,
        la='start',
    )
    place('sync', f'sync{d}', 'btn', 'SYNC', (ox + 12, 388) if first else None, x=ox + 20, y=386, w=60, h=24)
    place('cue', f'cue{d}', 'btn', 'CUE', (ox + 12, 426) if first else None, x=ox + 20, y=418, w=60, h=34)
    place('play', f'play{d}', 'btn', '▶ ❚❚', (ox + 12, 468) if first else None, x=ox + 20, y=460, w=60, h=34)
    place(
        'shift',
        f'shift{d}',
        'btn',
        'SHIFT',
        (ox + 160, 395) if first else None,
        x=ox + 100,
        y=388,
        w=50,
        h=16,
        small=True,
    )
    place('bend', f'bendm{d}', 'rbtn', '–', (ox + 296, 380) if first else None, cx=ox + 302, cy=401, r=10, inner=True)
    place('bend', f'bendp{d}', 'rbtn', '+', None, cx=ox + 330, cy=401, r=10, inner=True)
    place('pitch', f'pitch{d}', 'vfader', None, (ox + 392, 368) if first else None, x=ox + 372, y1=372, y2=500, cap=436)
    for k, (mk, mname, minfo) in enumerate(MODES):
        place(
            minfo,
            f'mode-{mk}{d}',
            'btn',
            mname.upper(),
            ((ox + 100 + 60 * k + 27, 414) if first else None),
            x=ox + 100 + 60 * k,
            y=424,
            w=54,
            h=18,
            small=True,
            mode=mk,
            deck=d,
        )
    for j in range(4):
        place(
            'pads',
            f'pad{d}-{j}',
            'pad',
            '',
            (ox + 96, 446) if (first and j == 0) else None,
            x=ox + 100 + 60 * j,
            y=450,
            w=54,
            h=46,
            deck=d,
            pad=j,
        )
    place('speakers', f'grille{d}', 'grille', None, (ox + 30, 528) if first else None, x=ox + 20, y=518, w=372, h=104)

# Mixer
for side, cx in ((1, 440), (2, 760)):
    first = side == 1
    place('filter', f'filter{side}', 'knob', 'FILTER', (cx - 22, 42) if first else None, cx=cx, cy=62, r=17)
    place('level', f'level{side}', 'knob', 'LEVEL', (cx - 22, 236) if first else None, cx=cx, cy=254, r=14)
    for k, (nm, yy) in enumerate((('TREBLE', 312), ('MID', 368), ('BASS', 424))):
        place('eq', f'eq{side}-{k}', 'knob', nm, (cx - 22, 294) if (first and k == 0) else None, cx=cx, cy=yy, r=14)
place('lighting', 'lighting', 'rbtn', 'LIGHTING', (420, 108), cx=440, cy=124, r=9)
place('control', 'control', 'rbtn', 'CONTROL|CENTER', (780, 108), cx=760, cy=124, r=9)
place('screen', 'screen', 'screen', None, (494, 34), x=482, y=22, w=236, h=196)
place('back', 'back', 'btn', 'BACK', (480, 238), x=482, y=246, w=40, h=18, small=True)
place('load', 'load1', 'rbtn', 'LOAD 1', (536, 238), cx=550, cy=255, r=9)
place('browse', 'browse', 'knob', 'BROWSE', (600, 232), cx=600, cy=255, r=15)
place('load', 'load2', 'rbtn', 'LOAD 2', None, cx=650, cy=255, r=9)
place('view', 'view', 'btn', 'VIEW', (720, 238), x=678, y=246, w=40, h=18, small=True)
place('fxtog', 'fxtog1', 'toggle', None, (486, 300), x=494, y=304, w=24, h=50)
place('fxtog', 'fxtog2', 'toggle', None, None, x=682, y=304, w=24, h=50)
for k, (nm, xx, yy) in enumerate((('ECHO', 561, 302), ('FLNGR', 603, 302), ('DELAY', 561, 328), ('PHSR', 603, 328))):
    place('fxsel', f'fx{k}', 'btn', nm, (600, 290) if k == 0 else None, x=xx, y=yy, w=36, h=20, small=True)
place('pfl', 'pfl1', 'rbtn', None, (572, 366), cx=572, cy=382, r=9)
place('pfl', 'pfl2', 'rbtn', None, None, cx=628, cy=382, r=9)
place('chfader', 'chf1', 'vfader', '1', (484, 404), x=506, y1=404, y2=520, cap=470)
place('chfader', 'chf2', 'vfader', '2', None, x=694, y1=404, y2=520, cap=470)
place('meters', 'meters', 'meters', None, (632, 410), x=588, y=404, w=24, h=104)
place('xfader', 'xfader', 'hfader', None, (526, 560), x1=538, x2=662, y=574, cap=600)


# ---------------------------------------------------------------------------
def esc(s):
    """Escape text for HTML."""
    return html.escape(str(s), quote=True)


def shape_svg(p):
    """Return the SVG of one part."""
    s = p['shape']
    o = []
    if s == 'knob':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append(f'<circle class="hit" cx="{cx}" cy="{cy}" r="{r + 5}"/>')
        o.append(f'<circle class="knob" cx="{cx}" cy="{cy}" r="{r}"/>')
        o.append(f'<line class="tick" x1="{cx}" y1="{cy - r + 3}" x2="{cx}" y2="{cy - r * 0.35}"/>')
        if p['label']:
            o.append('<text class="lbl" x="{}" y="{}">{}</text>'.format(cx, cy + r + 11, esc(p['label'])))
    elif s == 'rbtn':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append(f'<circle class="hit" cx="{cx}" cy="{cy}" r="{r + 5}"/>')
        o.append(f'<circle class="btn" cx="{cx}" cy="{cy}" r="{r}"/>')
        if p.get('inner'):
            o.append('<text class="cap" x="{}" y="{}">{}</text>'.format(cx, cy + 4, esc(p['label'])))
        elif p['label']:
            if p.get('la') == 'start':
                o.append(
                    '<text class="lbl" text-anchor="start" x="{}" y="{}">{}</text>'.format(
                        p['lx'], cy + 3, esc(p['label'])
                    )
                )
            else:
                for li, t in enumerate(p['label'].split('|')):
                    o.append(f'<text class="lbl" x="{cx}" y="{cy + r + 11 + 10 * li}">{esc(t)}</text>')
    elif s in ('btn', 'pad'):
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        cls = 'pad' if s == 'pad' else 'btn'
        o.append(f'<rect class="hit" x="{x - 3}" y="{y - 3}" width="{w + 6}" height="{h + 6}" rx="4"/>')
        o.append(
            '<rect class="{}" x="{}" y="{}" width="{}" height="{}" rx="{}"/>'.format(
                cls, x, y, w, h, 5 if s == 'pad' else 3
            )
        )
        fs = 'cap sm' if p.get('small') else 'cap'
        o.append(
            '<text class="{}{}" x="{}" y="{}">{}</text>'.format(
                fs, ' padtxt' if s == 'pad' else '', x + w / 2, y + h / 2 + 4, esc(p['label'])
            )
        )
    elif s == 'platter':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append(f'<circle class="ring" cx="{cx}" cy="{cy}" r="{r}"/>')
        o.append(f'<circle class="ringdots" cx="{cx}" cy="{cy}" r="{r - 12}"/>')
        o.append(f'<circle class="top" cx="{cx}" cy="{cy}" r="{r - 26}"/>')
        o.append(f'<circle class="hub" cx="{cx}" cy="{cy}" r="{22}"/>')
        o.append(f'<circle class="spindle" cx="{cx}" cy="{cy}" r="{4}"/>')
    elif s == 'vfader':
        x, y1, y2, c = p['x'], p['y1'], p['y2'], p['cap']
        o.append(f'<rect class="hit" x="{x - 18}" y="{y1 - 6}" width="36" height="{y2 - y1 + 12}" rx="4"/>')
        o.append(f'<rect class="slot" x="{x - 2}" y="{y1}" width="4" height="{y2 - y1}" rx="2"/>')
        o.append(f'<rect class="fcap" x="{x - 15}" y="{c - 7}" width="30" height="14" rx="2"/>')
        o.append(f'<line class="fline" x1="{x - 13}" y1="{c}" x2="{x + 13}" y2="{c}"/>')
        if p['label']:
            o.append('<text class="lbl" x="{}" y="{}">{}</text>'.format(x, y2 + 16, esc(p['label'])))
    elif s == 'hfader':
        x1, x2, y, c = p['x1'], p['x2'], p['y'], p['cap']
        o.append(f'<rect class="hit" x="{x1 - 6}" y="{y - 17}" width="{x2 - x1 + 12}" height="34" rx="4"/>')
        o.append(f'<rect class="slot" x="{x1}" y="{y - 2}" width="{x2 - x1}" height="4" rx="2"/>')
        o.append(f'<rect class="fcap" x="{c - 7}" y="{y - 14}" width="14" height="28" rx="2"/>')
        o.append(f'<line class="fline" x1="{c}" y1="{y - 12}" x2="{c}" y2="{y + 12}"/>')
        o.append(f'<text class="lbl" x="{(x1 + x2) / 2}" y="{y + 28}">CROSSFADER</text>')
    elif s == 'screen':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append(f'<rect class="screen" x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>')
        o.append(f'<text class="scrtxt" x="{x + w / 2}" y="{y + h / 2 - 4}">TOUCHSCREEN</text>')
        o.append(f'<text class="scrsub" x="{x + w / 2}" y="{y + h / 2 + 14}">not used in Traktor</text>')
    elif s == 'toggle':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append(f'<rect class="hit" x="{x - 6}" y="{y - 6}" width="{w + 12}" height="{h + 12}" rx="4"/>')
        o.append(f'<rect class="slotbox" x="{x}" y="{y}" width="{w}" height="{h}" rx="3"/>')
        o.append(f'<rect class="lever" x="{x + 4}" y="{y + h / 2 - 6}" width="{w - 8}" height="12" rx="2"/>')
        o.append(f'<text class="lbl" x="{x + w / 2}" y="{y + h + 12}">FX</text>')
    elif s == 'meters':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        for col in (x, x + w - 6):
            for i in range(12):
                o.append(
                    '<rect class="seg{}" x="{}" y="{}" width="6" height="6" rx="1"/>'.format(
                        ' segr' if i < 2 else '', col, y + i * 8.6
                    )
                )
        o.append(f'<rect class="hit" x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}"/>')
    elif s == 'grille':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append(f'<rect class="grille" x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>')
        o.append(f'<rect class="grilledots" x="{x + 6}" y="{y + 6}" width="{w - 12}" height="{h - 12}" rx="8"/>')
    return ''.join(o)


def build_svg(static=False):
    """Return the console drawing as SVG; ``static`` embeds the CSS so the file works on its own."""
    out = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" class="device" role="img" '
        'aria-label="Diagram of the Numark Mixstream Pro Go with the Traktor mapping">'
    )
    if static:
        out.append('<style>' + STATIC_CSS + '</style>')
    out.append(
        '<defs><pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse">'
        '<circle cx="3.5" cy="3.5" r="1.4" class="dot"/></pattern>'
        '<pattern id="ringpat" width="10" height="10" patternUnits="userSpaceOnUse">'
        '<circle cx="5" cy="5" r="2.2" class="dot"/></pattern></defs>'
    )
    out.append(f'<rect class="body" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="22"/>')
    out.append('<rect class="plate" x="410" y="10" width="380" height="620" rx="10"/>')
    out.append('<text class="brand" x="600" y="626">MIXSTREAM PRO GO · TRAKTOR</text>')
    for p in parts:
        attrs = 'class="ctl" data-id="{}" data-info="{}"'.format(p['id'], p['info'])
        if not static:
            attrs += ' tabindex="0" role="button" aria-label="{}"'.format(esc(INFO[p['info']]['name'][0]))
        if 'mode' in p:
            attrs += ' data-mode="{}" data-deck="{}"'.format(p['mode'], p['deck'])
        if 'pad' in p:
            attrs += ' data-pad="{}" data-deck="{}"'.format(p['pad'], p['deck'])
        out.append(f'<g {attrs}>{shape_svg(p)}</g>')
    if static:
        for p in parts:
            if p['badge']:
                bx, by = p['badge']
                out.append(
                    '<g class="badge"><circle cx="{}" cy="{}" r="9"/><text x="{}" y="{}">{}</text></g>'.format(
                        bx, by, bx, by + 3.5, INFO[p['info']]['num'] if p['info'] != 'load' else '3'
                    )
                )
        # Load 2 has its own number (4)
        out.append('<g class="badge"><circle cx="664" cy="238" r="10"/><text x="664" y="241.5">4</text></g>')
    out.append('</svg>')
    return '\n'.join(out)


STATIC_CSS = """
.body{fill:#16191d;stroke:#3a414a;stroke-width:2}.plate{fill:#1d2126;stroke:#2f353d}
.brand{fill:#5d6772;font:600 11px 'Barlow Condensed',Arial Narrow,sans-serif;letter-spacing:3px;text-anchor:middle}
.hit{fill:transparent}.knob{fill:#2b3138;stroke:#59636e;stroke-width:1.5}.tick{stroke:#e8edf2;stroke-width:2;stroke-linecap:round}
.btn{fill:#262b31;stroke:#59636e;stroke-width:1.2}.pad{fill:#262b31;stroke:#3d8fd1;stroke-width:1.5}
.lbl{fill:#9aa5b1;font:600 8.5px 'Barlow Condensed',Arial Narrow,sans-serif;letter-spacing:.6px;text-anchor:middle}
.cap{fill:#dfe5eb;font:700 10px 'Barlow Condensed',Arial Narrow,sans-serif;letter-spacing:.5px;text-anchor:middle}.cap.sm{font-size:8px}
.padtxt{fill:#7fc4f5}
.ring{fill:#22272d;stroke:#4a535d;stroke-width:1.5}.ringdots{fill:url(#ringpat);stroke:none}.top{fill:#101316;stroke:#3a414a}
.hub{fill:#1c2025;stroke:#4a535d}.spindle{fill:#7d8792}.dot{fill:#3a424b}
.slot{fill:#0c0e10}.fcap{fill:#3a414a;stroke:#78838f}.fline{stroke:#e8edf2;stroke-width:1.5}
.screen{fill:#0d1013;stroke:#3a414a}.scrtxt{fill:#5d6772;font:700 13px 'Barlow Condensed',Arial Narrow,sans-serif;letter-spacing:3px;text-anchor:middle}
.scrsub{fill:#4a535d;font:500 11px 'Barlow',Arial,sans-serif;text-anchor:middle}
.slotbox{fill:#0c0e10;stroke:#3a414a}.lever{fill:#78838f}
.seg{fill:#2f6b3f}.segr{fill:#7a2f2f}.grille{fill:#1a1e22;stroke:#2f353d}.grilledots{fill:url(#dots)}
.badge circle{fill:#ffb547;stroke:#16191d;stroke-width:2}.badge text{fill:#16191d;font:700 10px Arial,sans-serif;text-anchor:middle}
"""

CSS = r"""
/* Layout: console drawing full width on top, detail panel and pad modes beside it (desktop) or below (phone), reference table at the end. */
:root{
  --bg:#e9edf1; --surface:#ffffff; --fg:#13171c; --muted:#5a6573; --line:#d3d9e0;
  --accent:#0a7cc2; --accent-soft:#d9ecf8; --shift:#b86e00; --shift-soft:#fbecd2;
  /* console: black in both themes */
  --dev-body:#16191d; --dev-edge:#3a414a; --dev-plate:#1d2126; --dev-ctl:#2b3138; --dev-ctl-edge:#59636e;
  --dev-lbl:#9aa5b1; --dev-cap:#dfe5eb; --dev-led:#7fc4f5; --dev-led-shift:#ffb547; --dev-dot:#3a424b;
  --f-display:'Barlow Condensed','Arial Narrow',sans-serif; --f-body:'Barlow',system-ui,-apple-system,'Segoe UI',sans-serif;
  --f-mono:'JetBrains Mono',ui-monospace,Menlo,monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#0e1114; --surface:#161a1f; --fg:#e6ebf0; --muted:#97a2ae; --line:#29303a;
  --accent:#4cb6f5; --accent-soft:#12334a; --shift:#ffb547; --shift-soft:#3d2a0c; --dev-edge:#46505b; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#0e1114; --surface:#161a1f; --fg:#e6ebf0; --muted:#97a2ae; --line:#29303a;
  --accent:#4cb6f5; --accent-soft:#12334a; --shift:#ffb547; --shift-soft:#3d2a0c; --dev-edge:#46505b; color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{background:var(--bg);color:var(--fg);font:16px/1.55 var(--f-body);margin:0}
.wrap{max-width:1320px;margin:0 auto;padding-block:28px 56px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:grid;gap:28px}
header{display:grid;gap:6px}
.eyebrow{font:600 13px var(--f-display);letter-spacing:.14em;text-transform:uppercase;color:var(--accent)}
h1{font:700 clamp(30px,4.4vw,46px)/1.02 var(--f-display);letter-spacing:.01em;margin:0;text-wrap:balance}
.lede{color:var(--muted);max-width:68ch;margin:0}
.lede b{color:var(--fg);font-weight:600}
.stage{display:grid;grid-template-columns:minmax(0,1fr);gap:20px}
@media (min-width:1120px){.stage{grid-template-columns:minmax(0,1fr) 340px;align-items:start}}
.devbox{overflow-x:auto;border-radius:18px;-webkit-overflow-scrolling:touch}
.devbox svg{display:block;width:100%;min-width:760px;height:auto}
.hint{font-size:13px;color:var(--muted);margin:8px 2px 0}
.side{display:grid;gap:14px;min-width:0}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.seg-group{display:inline-flex;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--surface)}
.seg-group button{all:unset;cursor:pointer;font:600 14px var(--f-display);letter-spacing:.06em;text-transform:uppercase;padding:8px 12px;color:var(--muted)}
.seg-group button+button{border-left:1px solid var(--line)}
.seg-group button[aria-pressed="true"]{background:var(--accent-soft);color:var(--accent)}
.seg-group button:focus-visible,.shiftbtn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.shiftbtn{all:unset;cursor:pointer;font:700 14px var(--f-display);letter-spacing:.12em;text-transform:uppercase;padding:8px 16px;border-radius:10px;border:1px solid var(--line);background:var(--surface);color:var(--muted)}
.shiftbtn[aria-pressed="true"]{background:var(--shift-soft);border-color:var(--shift);color:var(--shift)}
.label{font:600 12px var(--f-display);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.panel{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:18px;display:grid;gap:12px;min-width:0}
.panel h2{font:700 26px/1.05 var(--f-display);margin:0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.num{font:700 13px var(--f-mono);min-width:26px;height:26px;padding:0 6px;border-radius:13px;display:inline-grid;place-items:center;background:var(--fg);color:var(--bg)}
.grp{font:600 12px var(--f-display);letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}
.panel p{margin:0}
.fn{border-left:3px solid var(--accent);padding-left:12px}
.sh{border-left:3px solid var(--shift);padding-left:12px}
.sh.none{border-left-color:var(--line);color:var(--muted)}
.tag{font:700 12px var(--f-display);letter-spacing:.12em;text-transform:uppercase;display:block;margin-bottom:2px}
.fn .tag{color:var(--accent)} .sh .tag{color:var(--shift)} .sh.none .tag{color:var(--muted)}
.midi{font:13px/1.5 var(--f-mono);color:var(--muted);overflow-wrap:anywhere}
.padgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}
.padgrid div{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 4px;text-align:center;font:600 14px var(--f-display);letter-spacing:.03em}
.padgrid div.on{border-color:var(--accent);color:var(--accent)}
body.shift-on .padgrid div.sh-on{border-color:var(--shift);color:var(--shift)}
/* console */
.device .body{fill:var(--dev-body);stroke:var(--dev-edge);stroke-width:2}
.device .plate{fill:var(--dev-plate);stroke:#2f353d}
.device .brand{fill:#5d6772;font:600 11px var(--f-display);letter-spacing:3px;text-anchor:middle}
.device .hit{fill:transparent}
.device .knob{fill:var(--dev-ctl);stroke:var(--dev-ctl-edge);stroke-width:1.5}
.device .tick{stroke:#e8edf2;stroke-width:2;stroke-linecap:round}
.device .btn{fill:#262b31;stroke:var(--dev-ctl-edge);stroke-width:1.2}
.device .pad{fill:#262b31;stroke:#3d8fd1;stroke-width:1.5}
.device .lbl{fill:var(--dev-lbl);font:600 8.5px var(--f-display);letter-spacing:.6px;text-anchor:middle;pointer-events:none}
.device .cap{fill:var(--dev-cap);font:700 10px var(--f-display);letter-spacing:.5px;text-anchor:middle;pointer-events:none}
.device .cap.sm{font-size:8px}
.device .padtxt{fill:var(--dev-led);font-size:11.5px}
.device .ring{fill:#22272d;stroke:#4a535d;stroke-width:1.5}
.device .ringdots{fill:url(#ringpat)} .device .top{fill:#101316;stroke:var(--dev-edge)}
.device .hub{fill:#1c2025;stroke:#4a535d} .device .spindle{fill:#7d8792} .device .dot{fill:var(--dev-dot)}
.device .slot{fill:#0c0e10} .device .fcap{fill:#3a414a;stroke:#78838f} .device .fline{stroke:#e8edf2;stroke-width:1.5}
.device .screen{fill:#0d1013;stroke:var(--dev-edge)}
.device .scrtxt{fill:#5d6772;font:700 13px var(--f-display);letter-spacing:3px;text-anchor:middle}
.device .scrsub{fill:#4a535d;font:500 11px var(--f-body);text-anchor:middle}
.device .slotbox{fill:#0c0e10;stroke:var(--dev-edge)} .device .lever{fill:#78838f}
.device .seg{fill:#2f6b3f} .device .segr{fill:#7a2f2f}
.device .grille{fill:#1a1e22;stroke:#2f353d} .device .grilledots{fill:url(#dots)}
.device .ctl{cursor:pointer;outline:none}
.device .ctl .knob,.device .ctl .btn,.device .ctl .pad,.device .ctl .fcap,.device .ctl .ring,.device .ctl .slotbox,.device .ctl .screen,.device .ctl .grille{transition:stroke .15s,fill .15s}
.device .ctl:hover .knob,.device .ctl:hover .btn,.device .ctl:hover .fcap,.device .ctl:hover .ring,.device .ctl:hover .slotbox,.device .ctl:hover .pad{stroke:var(--dev-led)}
.device .ctl:focus-visible .hit{stroke:var(--dev-led);stroke-width:2;stroke-dasharray:3 3}
.device .ctl.sel .knob,.device .ctl.sel .btn,.device .ctl.sel .pad,.device .ctl.sel .fcap,.device .ctl.sel .ring,.device .ctl.sel .slotbox,.device .ctl.sel .screen,.device .ctl.sel .grille{stroke:var(--dev-led);stroke-width:2.5}
.device .ctl.sel .seg{fill:#4bbf6a}
.device .ctl.modeon .btn{fill:#13405f;stroke:var(--dev-led)}
.device .ctl.modeon.blink .btn{fill:#0f2c42}
body.shift-on .device .ctl.has-shift .knob,body.shift-on .device .ctl.has-shift .btn,body.shift-on .device .ctl.has-shift .pad,body.shift-on .device .ctl.has-shift .fcap{stroke:var(--dev-led-shift);stroke-width:2.5}
body.shift-on .device .ctl.has-shift .cap{fill:var(--dev-led-shift)}
body.shift-on .device .ctl:not(.has-shift){opacity:.45}
body.shift-on .device .ctl.has-shift .padtxt{fill:var(--dev-led-shift)}
body.shift-on .device .ctl[data-info="shift"] .btn{fill:#5a3a08;stroke:var(--dev-led-shift)}
@media (max-width:700px){table{min-width:0}thead{display:none}tbody tr{display:grid;grid-template-columns:auto 1fr;border-bottom:1px solid var(--line)}tbody tr:last-child{border-bottom:0}td{border-bottom:0;padding:4px 14px}td.n{width:auto;padding-top:12px}td.c{width:auto;padding-top:10px;padding-left:0}tbody tr td:nth-child(3),tbody tr td:nth-child(4){grid-column:1/-1}tbody tr td:nth-child(4){padding-bottom:12px}tr.grp td{grid-column:1/-1}}
/* table */
.ref{display:grid;gap:12px}
.ref h2{font:700 28px var(--f-display);margin:0}
.tablewrap{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:var(--surface)}
table{border-collapse:collapse;width:100%;min-width:720px;font-size:15px}
th,td{text-align:left;vertical-align:top;padding:10px 14px;border-bottom:1px solid var(--line)}
thead th{font:600 12px var(--f-display);letter-spacing:.12em;text-transform:uppercase;color:var(--muted);background:var(--bg);position:sticky;top:0}
tbody tr{cursor:pointer}
tbody tr:hover{background:var(--accent-soft)}
tbody tr.sel{background:var(--accent-soft)}
tbody tr:last-child td{border-bottom:0}
td.n{font:600 13px var(--f-mono);color:var(--muted);width:56px;font-variant-numeric:tabular-nums;white-space:nowrap}
td.c{font:700 17px var(--f-display);letter-spacing:.02em;width:170px}
td.s{color:var(--shift)} td.s.none{color:var(--muted)}
tr.grp td{background:var(--bg);font:600 12px var(--f-display);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);cursor:default;padding:6px 14px}
footer{color:var(--muted);font-size:13px;max-width:80ch}
footer a{color:var(--accent)}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
"""

# ---------------------------------------------------------------------------
# Interface text (English first, Spanish second)
# ---------------------------------------------------------------------------
UI = {
    'title': ('Numark Mixstream Pro Go in Traktor', 'Numark Mixstream Pro Go en Traktor'),
    'eyebrow': ('Mapping v1 · Traktor Pro 4', 'Mapeo v1 · Traktor Pro 4'),
    'lede': (
        'Tap any control on the console to see what it does in Traktor. Turn on <b>Shift</b> to see the secondary functions, and switch the pad mode to see what each pad does. Control names and numbers come from the official Mixstream manual.',
        'Toca cualquier control de la consola para ver qué hace en Traktor. Prende <b>Shift</b> para ver las funciones secundarias y cambia el modo de pads para ver qué hace cada pad. Los nombres y números son los del manual oficial de la Mixstream.',
    ),
    'hint': (
        'Blue = normal function · Amber = with Shift. You can also press SHIFT and the pad mode buttons on the drawing.',
        'Azul = función normal · Ámbar = con Shift. En el dibujo también puedes presionar SHIFT y los botones de modo de pads.',
    ),
    'bank1': ('Bank 1', 'Banco 1'),
    'bank2': ('Bank 2', 'Banco 2'),
    'banklabel': ('Pad bank', 'Banco de pads'),
    'modelabel': ('Pad mode', 'Modo de pads'),
    'all': ('All controls', 'Todos los controles'),
    'th_ctl': ('Control', 'Control'),
    'th_fn': ('What it does in Traktor', 'Qué hace en Traktor'),
    'th_sh': ('With Shift', 'Con Shift'),
    'what': ('What it does', 'Qué hace'),
    'withshift': ('With Shift', 'Con Shift'),
    'noshift': ('No extra function.', 'Sin función extra.'),
    'padsgen': ('Pads in general', 'Pads en general'),
    'mode': ('Mode', 'Modo'),
    'bank': ('bank', 'banco'),
    'screen': ('not used in Traktor', 'no se usa en Traktor'),
    'footer': (
        'This is an original, simplified drawing, not official Numark artwork. Numark, Mixstream and Engine DJ are trademarks of inMusic; Traktor is a trademark of Native Instruments. This project is not affiliated with either. The platter, pads and browser need the MIDI translator from this repository running.',
        'Diagrama propio y simplificado, no es arte oficial de Numark. Numark, Mixstream y Engine DJ son marcas de inMusic; Traktor es marca de Native Instruments. Este proyecto no está afiliado con ninguna de las dos. El plato, los pads y el browser necesitan el traductor MIDI del repositorio corriendo.',
    ),
    'repo': ('Repository and install guide', 'Repositorio e instalación'),
}

EXTRA_CSS = """
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:16px;flex-wrap:wrap}
.lang button{padding:6px 10px;font-size:13px}
"""

HTML = r"""
<div class="wrap">
  <header class="top">
    <div style="display:grid;gap:6px;min-width:0">
      <div class="eyebrow" data-t="eyebrow"></div>
      <h1 data-t="title"></h1>
      <p class="lede" data-t="lede" data-html="1"></p>
    </div>
    <div class="seg-group lang" role="group" aria-label="Language / Idioma">
      <button id="lang-en" data-lang="en" aria-pressed="true">English</button><button id="lang-es" data-lang="es" aria-pressed="false">Español</button>
    </div>
  </header>

  <section class="stage">
    <div>
      <div class="devbox">__SVG__</div>
      <p class="hint" data-t="hint"></p>
    </div>
    <aside class="side">
      <div class="bar">
        <button class="shiftbtn" id="shiftbtn" aria-pressed="false">Shift</button>
        <div class="seg-group" role="group" id="bankgroup">
          <button id="bank1" aria-pressed="true" data-t="bank1"></button><button id="bank2" aria-pressed="false" data-t="bank2"></button>
        </div>
      </div>
      <div class="seg-group" role="group" id="modes">__MODEBTNS__</div>
      <div class="panel" id="panel" aria-live="polite"></div>
    </aside>
  </section>

  <section class="ref">
    <h2 data-t="all"></h2>
    <div class="tablewrap"><table>
      <thead><tr><th>#</th><th data-t="th_ctl"></th><th data-t="th_fn"></th><th data-t="th_sh"></th></tr></thead>
      <tbody id="tbody"></tbody>
    </table></div>
  </section>

  <footer><span data-t="footer"></span> <a href="https://github.com/Arcanm/traktor-mixstream-xone-k3" data-t="repo"></a></footer>
</div>

<script>
const INFO = __INFO__;
const GROUPS = __GROUPS__;
const UI = __UI__;
const PADS = __PADS__;
const PADS_SHIFT = __PADS_SHIFT__;
const ORDER = __ORDER__;
const MODE_INFO = {cue:'m-cue', saved:'m-saved', auto:'m-auto', roll:'m-roll'};
let lang = 'en';
try { const s = localStorage.getItem('mixstream-lang'); if (s === 'en' || s === 'es') lang = s; } catch (e) {}
const L = () => lang === 'en' ? 0 : 1;
const T = k => UI[k][L()];
const state = {shift:false, mode:'cue', bank:1, sel:'pads', pad:null};
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

$$('.device .ctl').forEach(g => { if (INFO[g.dataset.info].shift || g.dataset.info === 'shift') g.classList.add('has-shift'); });

function shiftLabels(){ const t = PADS_SHIFT[lang][state.mode]; return t ? t[state.bank] : null; }
function padLabels(){
  const sl = shiftLabels();
  const labels = (state.shift && sl) ? sl : PADS[state.mode][state.bank];
  $$('.device [data-pad]').forEach(g => {
    g.querySelector('.padtxt').textContent = labels[+g.dataset.pad];
    g.classList.toggle('has-shift', state.mode === 'cue');
  });
  $$('.device [data-mode]').forEach(g => {
    g.classList.toggle('modeon', g.dataset.mode === state.mode);
    g.classList.toggle('has-shift', g.dataset.mode === 'cue');
  });
  $$('#modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === state.mode));
  $('#bank1').setAttribute('aria-pressed', state.bank === 1); $('#bank2').setAttribute('aria-pressed', state.bank === 2);
}
let blinkT = null;
function blink(){
  clearInterval(blinkT); $$('.device .ctl.blink').forEach(g => g.classList.remove('blink'));
  if (state.bank === 2 && !matchMedia('(prefers-reduced-motion: reduce)').matches)
    blinkT = setInterval(() => $$('.device .ctl.modeon').forEach(g => g.classList.toggle('blink')), 400);
}

function staticText(){
  document.documentElement.lang = lang;
  document.title = lang === 'en' ? 'Mixstream Pro Go in Traktor' : 'Mixstream Pro Go en Traktor';
  $$('[data-t]').forEach(el => { if (el.dataset.html) el.innerHTML = T(el.dataset.t); else el.textContent = T(el.dataset.t); });
  $$('.lang button').forEach(b => b.setAttribute('aria-pressed', b.dataset.lang === lang));
  $('#bankgroup').setAttribute('aria-label', T('banklabel')); $('#modes').setAttribute('aria-label', T('modelabel'));
  $$('.device .scrsub').forEach(t => t.textContent = T('screen'));
  $$('.device .ctl').forEach(g => g.setAttribute('aria-label', INFO[g.dataset.info].name[L()]));
  let lastGroup = null, rows = '';
  ORDER.forEach(k => {
    const it = INFO[k];
    if (it.group !== lastGroup) { rows += `<tr class="grp"><td colspan="4">${esc(GROUPS[it.group][L()])}</td></tr>`; lastGroup = it.group; }
    rows += `<tr data-info="${k}"><td class="n">${esc(it.num)}</td><td class="c">${esc(it.name[L()])}</td><td>${esc(it.func[L()])}</td>` +
            `<td class="s ${it.shift?'':'none'}">${esc(it.shift ? it.shift[L()] : '—')}</td></tr>`;
  });
  $('#tbody').innerHTML = rows;
  $$('#tbody tr[data-info]').forEach(tr => tr.addEventListener('click', () => {
    select(tr.dataset.info); $('.devbox').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block:'start'});
  }));
}

function render(){
  document.body.classList.toggle('shift-on', state.shift);
  $('#shiftbtn').setAttribute('aria-pressed', state.shift);
  padLabels(); blink();
  $$('.device .ctl').forEach(g => g.classList.toggle('sel', g.dataset.info === state.sel && (state.pad === null || g.dataset.pad === undefined || +g.dataset.pad === state.pad)));
  $$('#tbody tr[data-info]').forEach(tr => tr.classList.toggle('sel', tr.dataset.info === state.sel));
  const it = INFO[state.sel], i = L();
  let h = `<h2><span class="num">${esc(it.num)}</span>${esc(it.name[i])}</h2><div class="grp">${esc(GROUPS[it.group][i])}</div>`;
  if (state.sel === 'pads' || state.sel.startsWith('m-')) {
    const mi = INFO[MODE_INFO[state.mode]];
    const labels = PADS[state.mode][state.bank], sl = shiftLabels();
    const mname = mi.name[i].replace(/ \((mode|modo)\)$/, '');
    h += `<div class="label">${T('mode')} ${esc(mname)} · ${T('bank')} ${state.bank}</div><div class="padgrid">` +
      labels.map((l, j) => `<div class="${state.pad===j?'on':''} ${sl?'sh-on':''}">${esc(state.shift && sl ? sl[j] : l)}</div>`).join('') + '</div>';
  }
  const main = state.sel === 'pads' ? INFO[MODE_INFO[state.mode]] : it;
  h += `<p class="fn"><span class="tag">${T('what')}</span>${esc(main.func[i])}</p>`;
  h += main.shift ? `<p class="sh"><span class="tag">${T('withshift')}</span>${esc(main.shift[i])}</p>`
                  : `<p class="sh none"><span class="tag">${T('withshift')}</span>${T('noshift')}</p>`;
  if (state.sel === 'pads') h += `<p class="sh none"><span class="tag">${T('padsgen')}</span>${esc(it.func[i])}</p>`;
  h += `<div class="midi">MIDI: ${esc(it.midi[i])}</div>`;
  $('#panel').innerHTML = h;
}

function select(info, pad=null){ state.sel = info; state.pad = pad; render(); }
function setLang(l){ lang = l; try { localStorage.setItem('mixstream-lang', l); } catch (e) {} staticText(); render(); }

$$('.device .ctl').forEach(g => {
  const act = () => {
    const info = g.dataset.info;
    if (g.dataset.mode) {   // like the console: the same mode again = bank 2
      if (state.mode === g.dataset.mode) state.bank = state.bank === 1 ? 2 : 1; else { state.mode = g.dataset.mode; state.bank = 1; }
    }
    if (info === 'shift') state.shift = !state.shift;
    select(info, g.dataset.pad !== undefined ? +g.dataset.pad : null);
  };
  g.addEventListener('click', act);
  g.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); act(); } });
});
$('#shiftbtn').addEventListener('click', () => { state.shift = !state.shift; render(); });
$('#bank1').addEventListener('click', () => { state.bank = 1; render(); });
$('#bank2').addEventListener('click', () => { state.bank = 2; render(); });
$$('#modes button').forEach(b => b.addEventListener('click', () => { state.mode = b.dataset.mode; state.bank = 1; select(MODE_INFO[b.dataset.mode]); }));
$$('.lang button').forEach(b => b.addEventListener('click', () => setLang(b.dataset.lang)));
staticText(); render();
</script>
"""

HEAD = """<title>Mixstream Pro Go in Traktor</title>
<meta name="description" content="Interactive map of the Numark Mixstream Pro Go mapping for Traktor Pro 4: what every control and every Shift combination does.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Condensed:wght@500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
"""

# Table order: by group, then by manual number
GROUP_ORDER = ['browser', 'mixer', 'phones', 'fx', 'deck', 'pads', 'center', 'console']


def numkey(k):
    """Sort key: the first number of a control's manual number (e.g. '12 / 13' -> 12)."""
    n = INFO[k]['num']
    return int(str(n).split(' ')[0])


ORDER = sorted(INFO, key=lambda k: (GROUP_ORDER.index(INFO[k]['group']), numkey(k)))


def page_body():
    """Return the page: head, CSS and body with the drawing and the data the script needs."""
    modebtns = ''.join(
        '<button data-mode="{}" aria-pressed="{}">{}</button>'.format(k, 'true' if k == 'cue' else 'false', esc(n))
        for k, n, _ in MODES
    )

    def j(o):
        return json.dumps(o, ensure_ascii=False)

    return (
        HEAD
        + '<style>'
        + CSS
        + EXTRA_CSS
        + '</style>\n'
        + HTML.replace('__SVG__', build_svg(False))
        .replace('__MODEBTNS__', modebtns)
        .replace('__INFO__', j(INFO))
        .replace('__GROUPS__', j(GROUPS))
        .replace('__UI__', j(UI))
        .replace('__PADS__', j(PADS))
        .replace('__PADS_SHIFT__', j(PADS_SHIFT))
        .replace('__ORDER__', j(ORDER))
    )


def write(path, text):
    """Write a UTF-8 text file."""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def main():
    """Write index.html and mixstream-pro-go.svg next to this script (and the bare page to argv[1] if given)."""
    body = page_body()
    head, rest = body.split('<style>', 1)
    css, html_body = rest.split('</style>', 1)
    full = (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + head
        + '<style>'
        + css
        + '</style>\n</head>\n<body>\n'
        + html_body
        + '\n</body>\n</html>\n'
    )
    write(os.path.join(HERE, 'index.html'), full)
    write(os.path.join(HERE, 'mixstream-pro-go.svg'), build_svg(True) + '\n')
    # Optional: the same page without <html>/<head>, for embedding elsewhere
    if len(sys.argv) > 1:
        write(sys.argv[1], body)
    print('index.html and mixstream-pro-go.svg written')


if __name__ == '__main__':
    main()
