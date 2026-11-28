"""Genera la referencia visual del mapeo Mixstream Pro Go -> Traktor Pro 4.

Salidas (en esta misma carpeta):
  index.html             pagina interactiva (sirve tal cual en GitHub Pages)
  mixstream-pro-go.svg   diagrama estatico con los numeros del manual (para el README)

El diagrama es un dibujo propio y simplificado de la consola (no usa fotos ni arte de Numark).
Los nombres de los controles y su numeracion vienen del manual oficial
"Mixstream Pro, Mixstream Pro+, Mixstream Pro Go - User Guide v3.3.0" (Top Panel, numeros 1-35).
Lo que hace cada control sale de herramientas/build_tsi.py (mapeo v20) y traductor/traductor.py.

Uso: python3 docs/generar_docs.py
"""
import html, json, os

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 1200, 640

# ---------------------------------------------------------------------------
# Que hace cada control. Clave = control del manual. 'num' = numero en el manual (Top Panel).
# ---------------------------------------------------------------------------
INFO = {
    'screen': dict(num=1, name='Touchscreen', group='Centro',
        func='No funciona con Traktor. La pantalla solo trabaja con Engine DJ.',
        shift=None, midi='—'),
    'browse': dict(num=2, name='Browse Knob', group='Browser',
        func='Girar: sube y baja en la lista de canciones. Si presionaste Back (LED de Back prendido) se mueve por las carpetas. '
             'Presionar estando en carpetas: abre la carpeta y te quedas en carpetas. Presionar otra vez sin girar: regresas a la lista de canciones.',
        shift='Shift + girar: se mueve por las carpetas sin pasar por Back.',
        midi='Giro CC 0x05 · presionar nota 0x06 (canal 16, 9F/BF)'),
    'load': dict(num='3 · 4', name='Load 1 / Load 2', group='Browser',
        func='Carga la canción seleccionada en el Deck 1 (Load 1) o en el Deck 2 (Load 2). '
             'Doble toque rápido (menos de 0.4 s): instant double, copia la canción que suena en el otro deck, en la misma posición.',
        shift=None, midi='Notas 0x01 / 0x02 (9F)'),
    'back': dict(num=5, name='Back', group='Browser',
        func='Pasa la navegación a las carpetas (se prende el LED de Back). Si ya estás en carpetas, cierra la carpeta abierta.',
        shift=None, midi='Nota 0x03 (9F)'),
    'view': dict(num=6, name='View', group='Browser',
        func='Cambia el layout de Traktor entre Mixer y Parallel.',
        shift='Shift + View: abre el layout Browser (lista grande). Al presionar View otra vez regresas al layout que tenías.',
        midi='Nota 0x10 (9F)'),
    'lighting': dict(num=7, name='Lighting', group='Browser',
        func='Agrega o quita la canción seleccionada de la lista de Preparación (Preparation) de Traktor.',
        shift=None, midi='Nota 0x22 (9F)'),
    'control': dict(num=8, name='Control Center', group='Browser',
        func='Empieza o detiene la grabación del set con el Audio Recorder de Traktor. El LED se queda prendido mientras graba.',
        shift=None, midi='Nota 0x07 (9F)'),
    'shift': dict(num=9, name='Shift', group='Deck',
        func='Mantenlo presionado para usar las funciones secundarias. Usa el Shift del mismo deck que el control.',
        shift=None, midi='Nota 0x1C (92 / 93)'),
    'level': dict(num=10, name='Channel Level', group='Mixer',
        func='Gain del canal en Traktor.', shift=None, midi='CC 0x03 (B0 / B1)'),
    'eq': dict(num=11, name='Channel EQ', group='Mixer',
        func='EQ del canal en Traktor: agudos (High), medios (Mid) y graves (Low).',
        shift=None, midi='CC 0x04 / 0x06 / 0x08 (B0 / B1)'),
    'filter': dict(num=12, name='Filter', group='Mixer',
        func='Filtro del canal (Mixer FX Filter de Traktor). Se prende solo al moverlo. Al centro no filtra; a la izquierda quita agudos, a la derecha quita graves.',
        shift=None, midi='CC 0x0B (B0 / B1), centro = 64'),
    'fxsel': dict(num=13, name='FX Select', group='Efectos',
        func='Echo, Flanger, Delay y Phaser: pone ese efecto en las FX Unit 1 y 2 de Traktor (Echo usa el Delay T3). '
             'El último que presionaste se queda con luz fuerte y los demás tenues.',
        shift=None, midi='Notas 0x00–0x03 (94)'),
    'fxtog': dict(num=14, name='Effects Toggle', group='Efectos',
        func='Hacia adelante (se queda): prende la FX Unit del deck con el efecto elegido y Dry/Wet al 60 %. '
             'Hacia ti (momentáneo): lo mismo, solo mientras lo sostienes. Al centro: apagado. Deck 1 usa la FX Unit 1 y Deck 2 la FX Unit 2.',
        shift=None, midi='Nota 0x04 (94 / 95): 1 adelante, 2 hacia ti, 0 centro'),
    'chfader': dict(num=15, name='Channel Fader', group='Mixer',
        func='Volumen del canal en Traktor.', shift=None, midi='CC 0x0E (B0 / B1)'),
    'xfader': dict(num=16, name='Crossfader', group='Mixer',
        func='Crossfader de Traktor entre el Deck 1 y el Deck 2.', shift=None, midi='CC 0x0E (BF)'),
    'meters': dict(num=17, name='Main Level Meters', group='Mixer',
        func='No están mapeados en Traktor.', shift=None, midi='—'),
    'pfl': dict(num=18, name='Headphone Preview', group='Mixer',
        func='Manda el canal a los audífonos (Cue de Traktor). El LED muestra si está activo.',
        shift=None, midi='Nota 0x0D (90 / 91)'),
    'hpmix': dict(num=19, name='Headphone Mix', group='Audífonos',
        func='Mezcla entre el Cue y el Master en los audífonos (Traktor).', shift=None, midi='CC 0x09 (BF)'),
    'hpvol': dict(num=20, name='Headphone Volume', group='Audífonos',
        func='Volumen de los audífonos (Traktor).', shift=None, midi='CC 0x0A (BF)'),
    'platter': dict(num=21, name='Platter', group='Deck',
        func='Tocando la parte de arriba: scratch, según el modo del botón Scratch Mode. Girando la orilla: pitch bend (acelera o frena un poco). '
             'Con Scratch Mode apagado, todo el plato hace pitch bend.',
        shift=None, midi='Posición absoluta 14 bits CC 0x37 + 0x4D, touch nota 0x21. El traductor la convierte a relativo.'),
    'scratch': dict(num=22, name='Scratch Mode', group='Deck',
        func='Tres estados, como en Engine. Luz fuerte: smart scratch (Flux de Traktor, al soltar el plato la canción sigue donde iba). '
             'Luz tenue: scratch normal, como vinilo. Presionar alterna entre los dos.',
        shift='Shift + Scratch Mode: apaga el scratch (luz apagada) y el plato solo hace pitch bend. Presionar otra vez regresa a smart.',
        midi='Nota 0x23 (92 / 93)'),
    'sync': dict(num=23, name='Sync / Sync Off', group='Deck',
        func='Prende o apaga Sync. Luz fuerte = prendido, tenue = apagado.',
        shift='Shift + Sync: prende o apaga Keylock.', midi='Nota 0x08 (92 / 93)'),
    'cue': dict(num=24, name='Cue / Previous', group='Deck',
        func='Cue de Traktor. La luz está fuerte en pausa y tenue mientras suena.',
        shift='Shift + Cue: regresa al inicio del track.', midi='Nota 0x09 (92 / 93)'),
    'play': dict(num=25, name='Play/Pause', group='Deck',
        func='Play y pausa. La luz se queda fija mientras suena y parpadea en pausa.',
        shift='Shift + Play: stutter, regresa al cue y sigue tocando.', midi='Nota 0x0A (92 / 93)'),
    'pitch': dict(num=26, name='Pitch Fader', group='Deck',
        func='Tempo del deck, con 14 bits de resolución. Arriba es menos, abajo es más. El tempo sigue al fader de inmediato (sin soft takeover).',
        shift=None, midi='CC 0x1F + 0x4B (B2 / B3)'),
    'bend': dict(num=27, name='Pitch Bend – / +', group='Deck',
        func='Mientras lo sostienes baja (–) o sube (+) la velocidad un momento.',
        shift='Shift + Pitch Bend: cambia el rango del Pitch Fader entre 4, 8, 10, 20, 50 y 100 %. – baja el rango, + lo sube.',
        midi='Notas 0x1D / 0x1E (92 / 93)'),
    'pads': dict(num=28, name='Performance Pads', group='Pads',
        func='Hacen algo distinto según el modo de pads (Cue, Saved Loop, Auto Loop o Roll). Presiona el botón del modo otra vez para el banco 2 (la luz del modo parpadea).',
        shift='En modo Cue, Shift + pad borra ese hot cue.', midi='Notas 0x0F–0x12 (92 / 93)'),
    'm-cue': dict(num=29, name='Cue (modo)', group='Pads',
        func='Modo Cue. Banco 1 = hot cues 1–4, banco 2 = hot cues 5–8. El pad pone el hot cue si está vacío o salta a él; la luz fuerte indica que hay cue.',
        shift='Shift + pad: borra ese hot cue.', midi='Nota 0x0B (92 / 93)'),
    'm-saved': dict(num=30, name='Saved Loop (modo)', group='Pads',
        func='Loop manual. Banco 1: pad 1 marca el inicio y luego el final del loop (se queda prendido mientras el loop está activo), '
             'pad 2 reloop (prende o apaga el último loop), pad 3 loop a la mitad, pad 4 loop al doble. '
             'Banco 2: beatjump –4, +4, –8 y +8 beats (si hay loop activo, lo mueve).',
        shift=None, midi='Nota 0x0C (92 / 93)'),
    'm-auto': dict(num=31, name='Auto Loop (modo)', group='Pads',
        func='Banco 1: loops de 4, 8, 16 y 32 beats. Banco 2: 1/8, 1/4, 1/2 y 1 beat. El mismo pad otra vez apaga el loop.',
        shift=None, midi='Nota 0x0E (92 / 93)'),
    'm-roll': dict(num=32, name='Roll (modo)', group='Pads',
        func='Loop roll mientras sostienes el pad. Banco 1: 1/16, 1/8, 1/4 y 1/2 beat. Banco 2: 1, 2, 4 y 8 beats. '
             'Shift + Roll (Sampler en Engine) no está mapeado.',
        shift=None, midi='Nota 0x0D (92 / 93)'),
    'speakers': dict(num=33, name='Speakers', group='Consola',
        func='Bocinas de la consola. Suenan igual que la salida Main.', shift=None, midi='—'),
    'main': dict(num=34, name='Main Level', group='Consola',
        func='Volumen de la salida Main. Es control de la consola, no está mapeado en Traktor.', shift=None, midi='CC 0x0F (BF)'),
    'spk': dict(num=35, name='Speaker Level', group='Consola',
        func='Volumen de las bocinas. Es control de la consola, no está mapeado en Traktor.', shift=None, midi='CC 0x11 (BF)'),
}

# Funcion de cada pad por modo y banco (sale de traductor.py)
PADS = {
    'cue':   {1: ['Cue 1', 'Cue 2', 'Cue 3', 'Cue 4'], 2: ['Cue 5', 'Cue 6', 'Cue 7', 'Cue 8']},
    'saved': {1: ['In / Out', 'Reloop', 'Loop ÷2', 'Loop ×2'], 2: ['Jump –4', 'Jump +4', 'Jump –8', 'Jump +8']},
    'auto':  {1: ['4', '8', '16', '32'], 2: ['1/8', '1/4', '1/2', '1']},
    'roll':  {1: ['1/16', '1/8', '1/4', '1/2'], 2: ['1', '2', '4', '8']},
}
PADS_SHIFT = {'cue': {1: ['Borrar 1', 'Borrar 2', 'Borrar 3', 'Borrar 4'], 2: ['Borrar 5', 'Borrar 6', 'Borrar 7', 'Borrar 8']}}
MODOS = [('cue', 'Cue', 'm-cue'), ('saved', 'Saved Loop', 'm-saved'), ('auto', 'Auto Loop', 'm-auto'), ('roll', 'Roll', 'm-roll')]

# ---------------------------------------------------------------------------
# Dibujo. Cada pieza: (info, id, forma, params, etiqueta, badge (x, y) o None)
# ---------------------------------------------------------------------------
parts = []
def P(info, pid, shape, label=None, badge=None, **kw):
    parts.append(dict(info=info, id=pid, shape=shape, label=label, badge=badge, **kw))

P('hpmix', 'hpmix', 'knob', 'MIX', (18, 14), cx=40, cy=36, r=13)
P('hpvol', 'hpvol', 'knob', 'VOLUME', (114, 14), cx=92, cy=36, r=13)
P('main', 'main', 'knob', 'MAIN', (1086, 14), cx=1108, cy=36, r=13)
P('spk', 'spk', 'knob', 'SPEAKER', (1182, 14), cx=1160, cy=36, r=13)

for d, ox in ((1, 0), (2, 792)):
    first = d == 1
    P('platter', 'platter%d' % d, 'platter', None, (ox + 72, 96) if first else None, cx=ox + 200, cy=214, r=148)
    P('scratch', 'scratch%d' % d, 'rbtn', 'SCRATCH', (ox + 22, 352) if first else None, cx=ox + 42, cy=366, r=12, lx=ox + 60, la='start')
    P('sync', 'sync%d' % d, 'btn', 'SYNC', (ox + 12, 388) if first else None, x=ox + 20, y=386, w=60, h=24)
    P('cue', 'cue%d' % d, 'btn', 'CUE', (ox + 12, 426) if first else None, x=ox + 20, y=418, w=60, h=34)
    P('play', 'play%d' % d, 'btn', '▶ ❚❚', (ox + 12, 468) if first else None, x=ox + 20, y=460, w=60, h=34)
    P('shift', 'shift%d' % d, 'btn', 'SHIFT', (ox + 160, 395) if first else None, x=ox + 100, y=388, w=50, h=16, small=True)
    P('bend', 'bendm%d' % d, 'rbtn', '–', (ox + 296, 380) if first else None, cx=ox + 302, cy=401, r=10, inner=True)
    P('bend', 'bendp%d' % d, 'rbtn', '+', None, cx=ox + 330, cy=401, r=10, inner=True)
    P('pitch', 'pitch%d' % d, 'vfader', None, (ox + 392, 368) if first else None, x=ox + 372, y1=372, y2=500, cap=436)
    for k, (mk, mname, minfo) in enumerate(MODOS):
        P(minfo, 'mode-%s%d' % (mk, d), 'btn', mname.upper(), ((ox + 100 + 60 * k + 27, 414) if first else None),
          x=ox + 100 + 60 * k, y=424, w=54, h=18, small=True, mode=mk, deck=d)
    for j in range(4):
        P('pads', 'pad%d-%d' % (d, j), 'pad', '', (ox + 96, 446) if (first and j == 0) else None,
          x=ox + 100 + 60 * j, y=450, w=54, h=46, deck=d, pad=j)
    P('speakers', 'grille%d' % d, 'grille', None, (ox + 30, 528) if first else None, x=ox + 20, y=518, w=372, h=104)

# Mixer
for side, cx in ((1, 440), (2, 760)):
    first = side == 1
    P('filter', 'filter%d' % side, 'knob', 'FILTER', (cx - 22, 42) if first else None, cx=cx, cy=62, r=17)
    P('level', 'level%d' % side, 'knob', 'LEVEL', (cx - 22, 236) if first else None, cx=cx, cy=254, r=14)
    for k, (nm, yy) in enumerate((('TREBLE', 312), ('MID', 368), ('BASS', 424))):
        P('eq', 'eq%d-%d' % (side, k), 'knob', nm, (cx - 22, 294) if (first and k == 0) else None, cx=cx, cy=yy, r=14)
P('lighting', 'lighting', 'rbtn', 'LIGHTING', (420, 108), cx=440, cy=124, r=9)
P('control', 'control', 'rbtn', 'CONTROL|CENTER', (780, 108), cx=760, cy=124, r=9)
P('screen', 'screen', 'screen', None, (494, 34), x=482, y=22, w=236, h=196)
P('back', 'back', 'btn', 'BACK', (480, 238), x=482, y=246, w=40, h=18, small=True)
P('load', 'load1', 'rbtn', 'LOAD 1', (536, 238), cx=550, cy=255, r=9)
P('browse', 'browse', 'knob', 'BROWSE', (600, 232), cx=600, cy=255, r=15)
P('load', 'load2', 'rbtn', 'LOAD 2', None, cx=650, cy=255, r=9)
P('view', 'view', 'btn', 'VIEW', (720, 238), x=678, y=246, w=40, h=18, small=True)
P('fxtog', 'fxtog1', 'toggle', None, (486, 300), x=494, y=304, w=24, h=50)
P('fxtog', 'fxtog2', 'toggle', None, None, x=682, y=304, w=24, h=50)
for k, (nm, xx, yy) in enumerate((('ECHO', 561, 302), ('FLNGR', 603, 302), ('DELAY', 561, 328), ('PHSR', 603, 328))):
    P('fxsel', 'fx%d' % k, 'btn', nm, (600, 290) if k == 0 else None, x=xx, y=yy, w=36, h=20, small=True)
P('pfl', 'pfl1', 'rbtn', None, (572, 366), cx=572, cy=382, r=9)
P('pfl', 'pfl2', 'rbtn', None, None, cx=628, cy=382, r=9)
P('chfader', 'chf1', 'vfader', '1', (484, 404), x=506, y1=404, y2=520, cap=470)
P('chfader', 'chf2', 'vfader', '2', None, x=694, y1=404, y2=520, cap=470)
P('meters', 'meters', 'meters', None, (632, 410), x=588, y=404, w=24, h=104)
P('xfader', 'xfader', 'hfader', None, (526, 560), x1=538, x2=662, y=574, cap=600)

# ---------------------------------------------------------------------------
def esc(s): return html.escape(str(s), quote=True)

def shape_svg(p):
    s = p['shape']; o = []
    if s == 'knob':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append('<circle class="hit" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r + 5))
        o.append('<circle class="knob" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r))
        o.append('<line class="tick" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (cx, cy - r + 3, cx, cy - r * 0.35))
        if p['label']: o.append('<text class="lbl" x="%s" y="%s">%s</text>' % (cx, cy + r + 11, esc(p['label'])))
    elif s == 'rbtn':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append('<circle class="hit" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r + 5))
        o.append('<circle class="btn" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r))
        if p.get('inner'):
            o.append('<text class="cap" x="%s" y="%s">%s</text>' % (cx, cy + 4, esc(p['label'])))
        elif p['label']:
            if p.get('la') == 'start':
                o.append('<text class="lbl" text-anchor="start" x="%s" y="%s">%s</text>' % (p['lx'], cy + 3, esc(p['label'])))
            else:
                for li, t in enumerate(p['label'].split('|')):
                    o.append('<text class="lbl" x="%s" y="%s">%s</text>' % (cx, cy + r + 11 + 10 * li, esc(t)))
    elif s in ('btn', 'pad'):
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        cls = 'pad' if s == 'pad' else 'btn'
        o.append('<rect class="hit" x="%s" y="%s" width="%s" height="%s" rx="4"/>' % (x - 3, y - 3, w + 6, h + 6))
        o.append('<rect class="%s" x="%s" y="%s" width="%s" height="%s" rx="%s"/>' % (cls, x, y, w, h, 5 if s == 'pad' else 3))
        fs = 'cap sm' if p.get('small') else 'cap'
        o.append('<text class="%s%s" x="%s" y="%s">%s</text>' % (fs, ' padtxt' if s == 'pad' else '', x + w / 2, y + h / 2 + 4, esc(p['label'])))
    elif s == 'platter':
        cx, cy, r = p['cx'], p['cy'], p['r']
        o.append('<circle class="ring" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r))
        o.append('<circle class="ringdots" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r - 12))
        o.append('<circle class="top" cx="%s" cy="%s" r="%s"/>' % (cx, cy, r - 26))
        o.append('<circle class="hub" cx="%s" cy="%s" r="%s"/>' % (cx, cy, 22))
        o.append('<circle class="spindle" cx="%s" cy="%s" r="%s"/>' % (cx, cy, 4))
    elif s == 'vfader':
        x, y1, y2, c = p['x'], p['y1'], p['y2'], p['cap']
        o.append('<rect class="hit" x="%s" y="%s" width="36" height="%s" rx="4"/>' % (x - 18, y1 - 6, y2 - y1 + 12))
        o.append('<rect class="slot" x="%s" y="%s" width="4" height="%s" rx="2"/>' % (x - 2, y1, y2 - y1))
        o.append('<rect class="fcap" x="%s" y="%s" width="30" height="14" rx="2"/>' % (x - 15, c - 7))
        o.append('<line class="fline" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (x - 13, c, x + 13, c))
        if p['label']: o.append('<text class="lbl" x="%s" y="%s">%s</text>' % (x, y2 + 16, esc(p['label'])))
    elif s == 'hfader':
        x1, x2, y, c = p['x1'], p['x2'], p['y'], p['cap']
        o.append('<rect class="hit" x="%s" y="%s" width="%s" height="34" rx="4"/>' % (x1 - 6, y - 17, x2 - x1 + 12))
        o.append('<rect class="slot" x="%s" y="%s" width="%s" height="4" rx="2"/>' % (x1, y - 2, x2 - x1))
        o.append('<rect class="fcap" x="%s" y="%s" width="14" height="28" rx="2"/>' % (c - 7, y - 14))
        o.append('<line class="fline" x1="%s" y1="%s" x2="%s" y2="%s"/>' % (c, y - 12, c, y + 12))
        o.append('<text class="lbl" x="%s" y="%s">CROSSFADER</text>' % ((x1 + x2) / 2, y + 28))
    elif s == 'screen':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append('<rect class="screen" x="%s" y="%s" width="%s" height="%s" rx="6"/>' % (x, y, w, h))
        o.append('<text class="scrtxt" x="%s" y="%s">TOUCHSCREEN</text>' % (x + w / 2, y + h / 2 - 4))
        o.append('<text class="scrsub" x="%s" y="%s">no se usa en Traktor</text>' % (x + w / 2, y + h / 2 + 14))
    elif s == 'toggle':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append('<rect class="hit" x="%s" y="%s" width="%s" height="%s" rx="4"/>' % (x - 6, y - 6, w + 12, h + 12))
        o.append('<rect class="slotbox" x="%s" y="%s" width="%s" height="%s" rx="3"/>' % (x, y, w, h))
        o.append('<rect class="lever" x="%s" y="%s" width="%s" height="12" rx="2"/>' % (x + 4, y + h / 2 - 6, w - 8))
        o.append('<text class="lbl" x="%s" y="%s">FX</text>' % (x + w / 2, y + h + 12))
    elif s == 'meters':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        for col in (x, x + w - 6):
            for i in range(12):
                o.append('<rect class="seg%s" x="%s" y="%s" width="6" height="6" rx="1"/>' % (' segr' if i < 2 else '', col, y + i * 8.6))
        o.append('<rect class="hit" x="%s" y="%s" width="%s" height="%s"/>' % (x - 4, y - 4, w + 8, h + 8))
    elif s == 'grille':
        x, y, w, h = p['x'], p['y'], p['w'], p['h']
        o.append('<rect class="grille" x="%s" y="%s" width="%s" height="%s" rx="8"/>' % (x, y, w, h))
        o.append('<rect class="grilledots" x="%s" y="%s" width="%s" height="%s" rx="8"/>' % (x + 6, y + 6, w - 12, h - 12))
    return ''.join(o)

def build_svg(static=False):
    out = []
    out.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" class="device" role="img" '
               'aria-label="Diagrama de la Numark Mixstream Pro Go con el mapeo de Traktor">' % (W, H))
    if static:
        out.append('<style>' + STATIC_CSS + '</style>')
    out.append('<defs><pattern id="dots" width="7" height="7" patternUnits="userSpaceOnUse">'
               '<circle cx="3.5" cy="3.5" r="1.4" class="dot"/></pattern>'
               '<pattern id="ringpat" width="10" height="10" patternUnits="userSpaceOnUse">'
               '<circle cx="5" cy="5" r="2.2" class="dot"/></pattern></defs>')
    out.append('<rect class="body" x="1" y="1" width="%d" height="%d" rx="22"/>' % (W - 2, H - 2))
    out.append('<rect class="plate" x="410" y="10" width="380" height="620" rx="10"/>')
    out.append('<text class="brand" x="600" y="626">MIXSTREAM PRO GO · TRAKTOR</text>')
    for p in parts:
        attrs = 'class="ctl" data-id="%s" data-info="%s"' % (p['id'], p['info'])
        if not static:
            attrs += ' tabindex="0" role="button" aria-label="%s"' % esc(INFO[p['info']]['name'])
        if 'mode' in p: attrs += ' data-mode="%s" data-deck="%s"' % (p['mode'], p['deck'])
        if 'pad' in p: attrs += ' data-pad="%s" data-deck="%s"' % (p['pad'], p['deck'])
        out.append('<g %s>%s</g>' % (attrs, shape_svg(p)))
    if static:
        for p in parts:
            if p['badge']:
                bx, by = p['badge']
                out.append('<g class="badge"><circle cx="%s" cy="%s" r="9"/><text x="%s" y="%s">%s</text></g>'
                           % (bx, by, bx, by + 3.5, INFO[p['info']]['num'] if p['info'] != 'load' else '3'))
        # Load 2 lleva su propio numero (4)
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

# ---------------------------------------------------------------------------
PAGE = r"""<title>Mixstream Pro Go en Traktor</title>
<meta name="claude:viewport-fit-sides" content="cover">
<meta name="description" content="Mapa interactivo del mapeo de la Numark Mixstream Pro Go para Traktor Pro 4: qué hace cada control y cada combinación con Shift.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow:wght@400;500;600&family=Barlow+Condensed:wght@500;600;700&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
/* Layout: consola dibujada arriba a todo lo ancho, panel de detalle y modos al lado (desktop) o abajo (telefono), tabla de referencia al final. */
:root{
  --bg:#e9edf1; --surface:#ffffff; --fg:#13171c; --muted:#5a6573; --line:#d3d9e0;
  --accent:#0a7cc2; --accent-soft:#d9ecf8; --shift:#b86e00; --shift-soft:#fbecd2;
  /* consola: negra en los dos temas */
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
/* consola */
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
/* tabla */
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
</style>

<div class="wrap">
  <header>
    <div class="eyebrow">Mapeo v20 · Traktor Pro 4</div>
    <h1>Numark Mixstream Pro Go en Traktor</h1>
    <p class="lede">Toca cualquier control de la consola para ver qué hace en Traktor. Prende <b>Shift</b> para ver las funciones secundarias y cambia el modo de pads para ver qué hace cada pad. Los nombres y números son los del manual oficial de la Mixstream.</p>
  </header>

  <section class="stage">
    <div>
      <div class="devbox">__SVG__</div>
      <p class="hint">Azul = función normal · Ámbar = con Shift. En el dibujo también puedes presionar SHIFT y los botones de modo de pads.</p>
    </div>
    <aside class="side">
      <div class="bar">
        <button class="shiftbtn" id="shiftbtn" aria-pressed="false">Shift</button>
        <div class="seg-group" role="group" aria-label="Banco de pads">
          <button id="bank1" aria-pressed="true">Banco 1</button><button id="bank2" aria-pressed="false">Banco 2</button>
        </div>
      </div>
      <div class="seg-group" role="group" aria-label="Modo de pads" id="modes">__MODEBTNS__</div>
      <div class="panel" id="panel" aria-live="polite"></div>
    </aside>
  </section>

  <section class="ref">
    <h2>Todos los controles</h2>
    <div class="tablewrap"><table>
      <thead><tr><th>#</th><th>Control</th><th>Qué hace en Traktor</th><th>Con Shift</th></tr></thead>
      <tbody id="tbody"></tbody>
    </table></div>
  </section>

  <footer>Diagrama propio y simplificado, no es arte oficial de Numark. Numark, Mixstream y Engine DJ son marcas de inMusic; Traktor es marca de Native Instruments. Este proyecto no está afiliado con ninguna de las dos. Necesita el traductor MIDI del repositorio corriendo para que funcionen el plato, los pads y el browser.</footer>
</div>

<script>
const INFO = __INFO__;
const PADS = __PADS__;
const PADS_SHIFT = __PADS_SHIFT__;
const ORDER = __ORDER__;
const MODE_INFO = {cue:'m-cue', saved:'m-saved', auto:'m-auto', roll:'m-roll'};
const state = {shift:false, mode:'cue', bank:1, sel:'pads', pad:null};
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

$$('.device .ctl').forEach(g => { if (INFO[g.dataset.info].shift || g.dataset.info === 'shift') g.classList.add('has-shift'); });

function padLabels(){
  const labels = (state.shift && PADS_SHIFT[state.mode]) ? PADS_SHIFT[state.mode][state.bank] : PADS[state.mode][state.bank];
  $$('.device [data-pad]').forEach(g => { g.querySelector('.padtxt').textContent = labels[+g.dataset.pad]; });
  $$('.device [data-mode]').forEach(g => {
    g.classList.toggle('modeon', g.dataset.mode === state.mode);
    g.classList.toggle('has-shift', g.dataset.mode === 'cue');
  });
  $$('#modes button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === state.mode));
  $('#bank1').setAttribute('aria-pressed', state.bank === 1); $('#bank2').setAttribute('aria-pressed', state.bank === 2);
  // pads con funcion Shift solo en modo Cue
  $$('.device [data-pad]').forEach(g => g.classList.toggle('has-shift', state.mode === 'cue'));
}
let blinkT = null;
function blink(){
  clearInterval(blinkT); $$('.device .ctl.blink').forEach(g => g.classList.remove('blink'));
  if (state.bank === 2 && !matchMedia('(prefers-reduced-motion: reduce)').matches)
    blinkT = setInterval(() => $$('.device .ctl.modeon').forEach(g => g.classList.toggle('blink')), 400);
}

function render(){
  document.body.classList.toggle('shift-on', state.shift);
  $('#shiftbtn').setAttribute('aria-pressed', state.shift);
  padLabels(); blink();
  $$('.device .ctl').forEach(g => g.classList.toggle('sel', g.dataset.info === state.sel && (state.pad === null || g.dataset.pad === undefined || +g.dataset.pad === state.pad)));
  $$('#tbody tr[data-info]').forEach(tr => tr.classList.toggle('sel', tr.dataset.info === state.sel));
  const it = INFO[state.sel];
  let h = `<h2><span class="num">${esc(it.num)}</span>${esc(it.name)}</h2><div class="grp">${esc(it.group)}</div>`;
  if (state.sel === 'pads' || state.sel.startsWith('m-')) {
    const mi = INFO[MODE_INFO[state.mode]];
    const labels = PADS[state.mode][state.bank], sl = PADS_SHIFT[state.mode] ? PADS_SHIFT[state.mode][state.bank] : null;
    h += `<div class="label">Modo ${esc(mi.name.replace(' (modo)',''))} · banco ${state.bank}</div><div class="padgrid">` +
      labels.map((l,i) => `<div class="${state.pad===i?'on':''} ${sl?'sh-on':''}">${esc(state.shift && sl ? sl[i] : l)}</div>`).join('') + '</div>';
  }
  const main = state.sel === 'pads' ? INFO[MODE_INFO[state.mode]] : it;
  h += `<p class="fn"><span class="tag">Qué hace</span>${esc(main.func)}</p>`;
  h += main.shift ? `<p class="sh"><span class="tag">Con Shift</span>${esc(main.shift)}</p>`
                  : `<p class="sh none"><span class="tag">Con Shift</span>Sin función extra.</p>`;
  if (state.sel === 'pads') h += `<p class="sh none"><span class="tag">Pads en general</span>${esc(it.func)}</p>`;
  h += `<div class="midi">MIDI: ${esc(it.midi)}</div>`;
  $('#panel').innerHTML = h;
}

function select(info, pad=null){ state.sel = info; state.pad = pad; render(); }

$$('.device .ctl').forEach(g => {
  const act = () => {
    const info = g.dataset.info;
    if (g.dataset.mode) {           // como en la consola: el mismo modo otra vez = banco 2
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

// tabla
let lastGroup = null, rows = '';
ORDER.forEach(k => {
  const it = INFO[k];
  if (it.group !== lastGroup) { rows += `<tr class="grp"><td colspan="4">${esc(it.group)}</td></tr>`; lastGroup = it.group; }
  rows += `<tr data-info="${k}"><td class="n">${esc(it.num)}</td><td class="c">${esc(it.name)}</td><td>${esc(it.func)}</td>` +
          `<td class="s ${it.shift?'':'none'}">${esc(it.shift || '—')}</td></tr>`;
});
$('#tbody').innerHTML = rows;
$$('#tbody tr[data-info]').forEach(tr => tr.addEventListener('click', () => {
  select(tr.dataset.info); $('.devbox').scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block:'start'});
}));
render();
</script>
"""

# Orden de la tabla: por grupo, y dentro por numero del manual
GROUP_ORDER = ['Browser', 'Mixer', 'Audífonos', 'Efectos', 'Deck', 'Pads', 'Centro', 'Consola']
def numkey(k):
    n = INFO[k]['num']; return int(str(n).split(' ')[0])
ORDER = sorted(INFO, key=lambda k: (GROUP_ORDER.index(INFO[k]['group']), numkey(k)))

def page_body():
    modebtns = ''.join('<button data-mode="%s" aria-pressed="%s">%s</button>' % (k, 'true' if k == 'cue' else 'false', esc(n))
                       for k, n, _ in MODOS)
    return (PAGE.replace('__SVG__', build_svg(False))
                .replace('__MODEBTNS__', modebtns)
                .replace('__INFO__', json.dumps(INFO, ensure_ascii=False))
                .replace('__PADS__', json.dumps(PADS, ensure_ascii=False))
                .replace('__PADS_SHIFT__', json.dumps(PADS_SHIFT, ensure_ascii=False))
                .replace('__ORDER__', json.dumps(ORDER)))

def main():
    body = page_body()
    # index.html completo para GitHub Pages / abrir local
    head, rest = body.split('<style>', 1)
    full = ('<!doctype html>\n<html lang="es">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + head + '<style>' + rest.split('</style>', 1)[0] + '</style>\n</head>\n<body>\n'
            + rest.split('</style>', 1)[1] + '\n</body>\n</html>\n')
    open(os.path.join(AQUI, 'index.html'), 'w', encoding='utf-8').write(full)
    open(os.path.join(AQUI, 'mixstream-pro-go.svg'), 'w', encoding='utf-8').write(build_svg(True) + '\n')
    # Version sin <html>/<head> para vista previa como Artifact (opcional)
    if len(os.sys.argv) > 1:
        open(os.sys.argv[1], 'w', encoding='utf-8').write(body)
    print('index.html y mixstream-pro-go.svg generados')

if __name__ == '__main__':
    main()
