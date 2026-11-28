"""Traductor MIDI Mixstream Pro Go <-> Traktor.

- Crea un puerto virtual "Mixstream Traktor" (entrada y salida) que es el que usa Traktor.
- Jogs: la consola manda posicion ABSOLUTA de 14 bits (CC 0x37 + 0x4D).
  Se convierte a pasos relativos en CC 0x37 (64 +/- n, modo 3Fh/41h de Traktor).
- Pitch fader: MSB CC 0x1F pasa igual, LSB CC 0x4B se manda como CC 63 (0x3F)
  para que Traktor lo lea como 14 bits (CC 63 + CC 31).
- Browser tipo VDJ (el traductor lleva el estado canciones/carpetas):
  Back (9F 03) -> si estas en canciones pasa a carpetas (LED de Back prendido);
                  si ya estas en carpetas manda 'cerrar carpeta' (9F 03) a Traktor.
  Encoder (BF 05) -> en canciones pasa igual; en carpetas se manda como Shift+encoder.
  Push (9F 06) -> en carpetas abre la carpeta y te quedas en carpetas;
                  un segundo push sin girar te pasa a las canciones.
- Luces de efectos (94 00-03): el traductor prende fuerte el ultimo que presionaste y deja tenues los demas.
  Con Shift (1C de cualquier deck) el encoder pasa igual (Traktor lo manda a carpetas).
- LEDs tipo CDJ: Play fijo cuando suena y parpadea en pausa; Sync fijo si esta prendido, tenue si no.
- Boton Scratch (nota 23) con 3 modos como Engine, lo maneja el traductor:
  brillante = smart, tenue = normal (tocar el plato hace scratch), apagado = el plato solo hace bend.
  Presionar alterna smart/normal (si estaba apagado se prende en smart). Shift+boton lo apaga.
  En modo apagado el traductor no le pasa a Traktor el touch del plato (nota 21).
  OJO: el modo smart por ahora se comporta igual que normal (falta el comando Flux de Traktor).
- Pads: el traductor lleva el modo (Cue, Saved Loop, Auto Loop, Roll), el banco y Shift, y le manda a Traktor
  notas virtuales en Ch11 (deck 1) / Ch12 (deck 2). Traktor le regresa el estado de hot cues (notas 64-71)
  y si hay loop activo (nota 80). Cue = hot cues 1-4, Saved Loop = hot cues 5-8 (In, Out, prender/apagar).
- Todo lo demas pasa directo, y lo que manda Traktor (LEDs) va directo a la consola.
Uso: python traductor.py [escala_jog]
"""
import sys, time, mido

HW = 'MIXSTREAM PRO GO'
VIRT = 'Mixstream Traktor'
JOG_MSB, JOG_LSB = 0x37, 0x4D
PITCH_MSB, PITCH_LSB = 0x1F, 0x4B
DECK_CH = (2, 3)          # 0x92/0xB2 y 0x93/0xB3 (canales MIDI 3 y 4)
SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
MAX_JUMP = 600            # saltos mas grandes se ignoran (ruido / primer mensaje)

def main():
    # Si la Mixstream no esta conectada, salir: launchd (KeepAlive) vuelve a arrancar el traductor en 1-2 s
    if HW not in mido.get_input_names():
        print('Mixstream no conectada, reintentando...', flush=True); time.sleep(2); sys.exit(1)
    hw_in = mido.open_input(HW)
    hw_out = mido.open_output(HW)
    v_out = mido.open_output(VIRT, virtual=True)   # Traktor lo ve como entrada
    v_in = mido.open_input(VIRT, virtual=True)     # Traktor lo ve como salida
    inj = mido.open_input('Mixstream Prueba', virtual=True)  # para pruebas: lo que llegue aqui va a Traktor
    msb = {c: 0 for c in DECK_CH}
    last = {c: None for c in DECK_CH}
    acc = {c: 0.0 for c in DECK_CH}
    folders = False
    shift = set()
    def back_led():
        hw_out.send(mido.Message('note_on', channel=15, note=0x03, velocity=127 if folders else 1))
    back_led()
    PLAY, SYNC, SCR, TOUCH = 0x0A, 0x08, 0x23, 0x21
    playing = {c: False for c in DECK_CH}
    scr = {c: 'smart' for c in DECK_CH}
    blink_on = False; last_blink = time.time()
    CUE = 0x09
    flux_off_at = {c: None for c in DECK_CH}
    jog_last_move = {c: 0.0 for c in DECK_CH}
    touched = {c: False for c in DECK_CH}
    pitch_last = {c: [None, None] for c in DECK_CH}   # MSB, LSB del pitch fader
    pitch_resend_at = {c: None for c in DECK_CH}
    last_load = {}
    last_hw_check = time.time()
    # Rangos del pitch fader como en Engine (manual Mixstream): 4, 8, 10, 20, 50, 100 %
    # (porcentaje, valor de Tempo Range en Traktor; medido: 0=2 1=4 2=6 3=8 4=10 7=16 8=18 9=20 11=35 12=50 13=100)
    RANGES = [(4, 1), (8, 3), (10, 4), (20, 9), (50, 12), (100, 13)]
    rng = {c: 1 for c in DECK_CH}   # empieza en 8 %
    def cue_led(c):   # Cue: fuerte en pausa, tenue mientras suena
        hw_out.send(mido.Message('note_on', channel=c, note=CUE, velocity=1 if playing[c] else 127))
    def scr_led(c):
        v = {'smart': 127, 'normal': 1, 'off': 0}[scr[c]]
        hw_out.send(mido.Message('note_on', channel=c, note=SCR, velocity=v))
    FX_CH = 4   # 0x94: botones de efecto, notas 0-3
    fx_sel = 0
    def fx_leds():
        for n in range(4):
            hw_out.send(mido.Message('note_on', channel=FX_CH, note=n, velocity=127 if n == fx_sel else 1))
    fx_leds()
    pushed_once = False
    # ---- Pads ----
    MODE_NOTES = {0x0B: 'cue', 0x0C: 'saved', 0x0D: 'roll', 0x0E: 'auto'}
    MODE_LED = {v: k for k, v in MODE_NOTES.items()}
    PAD0 = 0x0F
    VCH = {2: 10, 3: 11}                       # canal virtual hacia Traktor (Ch11 / Ch12)
    # indices de tamano Traktor: 0=1/32 1=1/16 2=1/8 3=1/4 4=1/2 5=1 6=2 7=4 8=8 9=16 10=32
    AUTO = {1: (7, 8, 9, 10), 2: (2, 3, 4, 5)}  # 4,8,16,32 / 1/8,1/4,1/2,1
    ROLL = {1: (1, 2, 3, 4), 2: (5, 6, 7, 8)}   # 1/16,1/8,1/4,1/2 / 1,2,4,8
    BANKS = {'cue': 2, 'saved': 2, 'auto': 2, 'roll': 2}
    MANUAL = {1: (None, None, 91, 92), 2: (96, 97, 98, 99)}
    def slot(P, j):   # hot cue de Traktor (0-7) para el pad j
        if P['mode'] == 'cue': return j if P['bank'] == 1 else 4 + j
        return 4 + j if P['bank'] == 1 else j
    # Saved Loop: solo usa slots que ya son loop o estan vacios; nunca toca un cue normal.
    # Los loops se listan en orden de hot cue: pad 1 = primer loop guardado, etc.
    # Un loop nuevo va al primer lugar vacio despues del ultimo loop (asi no se reordenan los pads).
    def saved_list(P):
        return [s_ for s_ in range(8) if P['hot'][s_] > 0 and P['isloop'][s_] > 0]
    def free_slot(P):
        L_ = saved_list(P); start = L_[-1] + 1 if L_ else 0
        for s_ in list(range(start, 8)) + list(range(0, start)):
            if P['hot'][s_] == 0: return s_
        return None
    pad = {c: {'mode': 'cue', 'bank': 1, 'hot': [0] * 8, 'isloop': [0] * 8, 'loop': False, 'pending': None,
               'saved': None, 'auto': None, 'held': set()} for c in DECK_CH}
    def vsend(c, n, on=True):
        v_out.send(mido.Message('note_on', channel=VCH[c], note=n, velocity=127 if on else 0))
    def vtap(c, n):
        vsend(c, n, True); time.sleep(0.005); vsend(c, n, False)
    def pad_leds(c):
        P = pad[c]; mode = P['mode']
        for j in range(4):
            if mode == 'cue': v = 127 if P['hot'][slot(P, j)] > 0 else 1
            elif mode == 'saved':
                if j in P['held']: v = 127
                elif P['bank'] == 1 and j == 0: v = 127 if (P['loop'] or P['pending']) else 1
                else: v = 1
            elif mode == 'auto': v = 127 if (P['loop'] and P['auto'] == AUTO[P['bank']][j]) else 1
            else: v = 127 if j in P['held'] else 1
            hw_out.send(mido.Message('note_on', channel=c, note=PAD0 + j, velocity=v))
        for n, m_ in MODE_NOTES.items():
            on = m_ == mode and (P['bank'] == 1 or blink_on)
            hw_out.send(mido.Message('note_on', channel=c, note=n, velocity=127 if on else 1))
    def pad_press(c, j, down):
        P = pad[c]; mode = P['mode']; sh = c in shift
        if mode == 'cue':
            h = slot(P, j)
            if sh:
                if down: vtap(c, 8 + h)
            else: vsend(c, h, down)
        elif mode == 'saved':
            # Loop manual. Banco 1: pad1 inicio/final, pad2 apagar, pad3 mitad, pad4 doble.
            # Banco 2: beatjump -4, +4, -8, +8 (mueve el loop si hay uno activo)
            if P['bank'] == 1 and j == 0:
                if down and not P['loop']:   # con loop activo no hace nada
                    if P['pending']: vtap(c, 17); P['pending'] = None; P['loop'] = True
                    else: vtap(c, 16); P['pending'] = True
            elif P['bank'] == 1 and j == 1:
                if down: vtap(c, 93); P['pending'] = None; P['loop'] = not P['loop']   # prender/apagar el ultimo loop
            else:
                vsend(c, MANUAL[P['bank']][j], down)
            if down: P['held'].add(j)
            else: P['held'].discard(j)
        elif mode == 'auto' and down:
            k = AUTO[P['bank']][j]
            if P['loop'] and P['auto'] == k: vtap(c, 18); P['auto'] = None; P['loop'] = False
            else: vtap(c, 20 + k); P['auto'] = k; P['loop'] = True
        elif mode == 'roll':
            k = ROLL[P['bank']][j]
            vsend(c, 40 + k, down)
            if down: P['held'].add(j)
            else: P['held'].discard(j)
        print('pad', c, mode, P['bank'], j, 'down' if down else 'up', flush=True)
        pad_leds(c)
    def set_range(c):
        vtap(c, 110 + RANGES[rng[c]][1])
        pitch_resend_at[c] = time.time() + 0.05
    for c in DECK_CH:
        pad_leds(c)   # (el rango de pitch no se fuerza al arrancar, para no cambiarlo si el traductor se reinicia tocando)
    for c in DECK_CH:
        scr_led(c); cue_led(c)
        hw_out.send(mido.Message('note_on', channel=c, note=SYNC, velocity=1))
    print('Traductor activo. Ctrl+C para salir.', flush=True)
    while True:
        busy = False
        for m in list(hw_in.iter_pending()) + list(inj.iter_pending()):
            busy = True
            ch = getattr(m, 'channel', None)
            if ch == FX_CH and m.type == 'note_on' and m.velocity and m.note < 4:
                fx_sel = m.note; fx_leds()
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and (m.note in MODE_NOTES or PAD0 <= m.note < PAD0 + 4):
                down = m.type == 'note_on' and m.velocity > 0
                if m.note in MODE_NOTES:
                    if down:
                        P = pad[ch]; newm = MODE_NOTES[m.note]
                        if P['mode'] == newm: P['bank'] = 2 if (P['bank'] == 1 and BANKS[newm] == 2) else 1
                        else: P['mode'] = newm; P['bank'] = 1
                        P['pending'] = None; P['held'].clear()
                        print('modo', ch, P['mode'], P['bank'], flush=True)
                        pad_leds(ch)
                else:
                    pad_press(ch, m.note - PAD0, down)
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == SCR:
                if m.type == 'note_on' and m.velocity:
                    if ch in shift: scr[ch] = 'off'
                    else: scr[ch] = 'normal' if scr[ch] == 'smart' else 'smart'
                    scr_led(ch); print('scratch', ch, scr[ch], flush=True)
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == TOUCH and scr[ch] == 'off':
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == TOUCH and scr[ch] == 'smart':
                if m.type == 'note_on' and m.velocity:
                    vtap(ch, 100); flux_off_at[ch] = None; touched[ch] = True     # Flux on mientras tocas el jog
                    v_out.send(m)
                else:
                    # al soltar: Flux se apaga hasta que el jog deja de girar (backspin / frontspin)
                    v_out.send(m); touched[ch] = False; flux_off_at[ch] = time.time() + 0.4
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note in (0x1D, 0x1E) and ch in shift:
                if m.type == 'note_on' and m.velocity:
                    rng[ch] = max(0, rng[ch] - 1) if m.note == 0x1D else min(len(RANGES) - 1, rng[ch] + 1)
                    set_range(ch)
                    print('rango pitch', ch, RANGES[rng[ch]][0], '%', flush=True)
                continue
            if m.type in ('note_on', 'note_off') and ch in DECK_CH and m.note == 0x1C:
                if m.type == 'note_on' and m.velocity: shift.add(m.channel)
                else: shift.discard(m.channel)
            if ch == 15 and m.type == 'note_on' and m.velocity and m.note in (0x01, 0x02):
                # doble toque en Load = instant double (copia el track del otro deck)
                dk = 2 if m.note == 0x01 else 3
                tnow = time.time()
                v_out.send(m)
                if tnow - last_load.get(dk, 0) < 0.4:
                    time.sleep(0.05); vtap(dk, 120); print('instant double', dk, flush=True)
                    last_load[dk] = 0
                else: last_load[dk] = tnow
                continue
            if ch == 15 and m.type in ('note_on', 'note_off') and m.note in (0x03, 0x06):
                pressed = m.type == 'note_on' and m.velocity > 0
                if m.note == 0x03 and pressed:
                    if folders:
                        v_out.send(m); v_out.send(mido.Message('note_off', channel=15, note=0x03))
                    folders = True; pushed_once = False; back_led()
                elif m.note == 0x06 and pressed and folders:
                    if pushed_once:
                        folders = False; pushed_once = False; back_led()   # segundo push: a las canciones
                    else:
                        v_out.send(m); v_out.send(mido.Message('note_off', channel=15, note=0x06))
                        pushed_once = True
                print('browser', 'carpetas' if folders else 'canciones', m, flush=True)
                continue
            if ch == 15 and m.type == 'control_change' and m.control == 0x05:
                print('encoder', m.value, 'carpetas' if folders else 'canciones', 'shift' if shift else '', flush=True)
            if ch == 15 and m.type == 'control_change' and m.control == 0x05 and folders and not shift:
                pushed_once = False
                print('browser carpetas giro', m.value, flush=True)
                # en carpetas: se manda como Shift+encoder (Traktor mueve el arbol de carpetas)
                v_out.send(mido.Message('note_on', channel=2, note=0x1C, velocity=127))
                v_out.send(m)
                v_out.send(mido.Message('note_off', channel=2, note=0x1C))
                continue
            if m.type == 'control_change' and m.channel in DECK_CH:
                c = m.channel
                if m.control == JOG_MSB:
                    msb[c] = m.value
                    continue
                if m.control == JOG_LSB:
                    jog_last_move[c] = time.time()
                    if flux_off_at[c] is not None: flux_off_at[c] = max(flux_off_at[c], time.time() + 0.4)
                    pos = (msb[c] << 7) | m.value
                    if last[c] is not None:
                        d = pos - last[c]
                        if d > 8192: d -= 16384
                        if d < -8192: d += 16384
                        if abs(d) <= MAX_JUMP:
                            acc[c] += d * SCALE
                            step = int(acc[c])
                            if step:
                                acc[c] -= step
                                step = max(-63, min(63, step))
                                v_out.send(mido.Message('control_change', channel=c, control=JOG_MSB, value=64 + step))
                    last[c] = pos
                    continue
                if m.control == PITCH_LSB:
                    pitch_last[c][1] = m.value
                    v_out.send(m.copy(control=0x3F))
                    continue
                if m.control == PITCH_MSB:
                    pitch_last[c][0] = m.value
            v_out.send(m)
        for m in v_in.iter_pending():
            busy = True
            if getattr(m, 'channel', None) == 15 and m.type in ('note_on', 'note_off') and m.note == 0x03:
                continue   # el LED de Back lo maneja el traductor
            if getattr(m, 'channel', None) in (10, 11) and m.type in ('note_on', 'note_off'):
                c = 2 if m.channel == 10 else 3
                val = m.velocity if m.type == 'note_on' else 0
                print('traktor', c, m.note, val, flush=True)
                if 64 <= m.note < 72: pad[c]['hot'][m.note - 64] = val
                elif 72 <= m.note < 80: pad[c]['isloop'][m.note - 72] = val
                elif m.note == 80: pad[c]['loop'] = val > 0
                pad_leds(c)
                continue
            if getattr(m, 'channel', None) == FX_CH and m.type in ('note_on', 'note_off') and m.note < 4:
                continue   # luces de efectos las maneja el traductor
            if getattr(m, 'channel', None) in DECK_CH and m.type in ('note_on', 'note_off'):
                on = m.type == 'note_on' and m.velocity > 0
                if m.note == SCR:
                    continue
                if m.note == PLAY:
                    playing[m.channel] = on
                    hw_out.send(mido.Message('note_on', channel=m.channel, note=PLAY, velocity=127 if (on or blink_on) else 1))
                    cue_led(m.channel)
                    continue
                if m.note == CUE:
                    continue   # la luz de Cue la maneja el traductor
                if m.note == SYNC:
                    hw_out.send(mido.Message('note_on', channel=m.channel, note=SYNC, velocity=127 if on else 1))
                    continue
            hw_out.send(m)
        now = time.time()
        if now - last_hw_check >= 2:
            last_hw_check = now
            if HW not in mido.get_input_names():
                print('Mixstream desconectada, reiniciando traductor', flush=True); sys.exit(2)
        for c in DECK_CH:
            if pitch_resend_at[c] is not None and now >= pitch_resend_at[c]:
                # tras cambiar el rango: reenviar la posicion del fader para que el tempo siga al fader (como Engine)
                pitch_resend_at[c] = None
                ms, ls = pitch_last[c]
                if ms is not None:
                    ls = ls or 0
                    for l_ in (ls ^ 1, ls):   # un valor distinto y luego el real, para que Traktor lo tome
                        v_out.send(mido.Message('control_change', channel=c, control=PITCH_MSB, value=ms))
                        v_out.send(mido.Message('control_change', channel=c, control=0x3F, value=l_))
            if flux_off_at[c] is not None and now >= flux_off_at[c]:
                flux_off_at[c] = None
                if not (pad[c]['mode'] == 'roll' and pad[c]['held']): vtap(c, 101)
        if now - last_blink >= 0.4:
            last_blink = now; blink_on = not blink_on
            for c in DECK_CH:
                if pad[c]['pending'] is not None or pad[c]['bank'] == 2: pad_leds(c)
            for c in DECK_CH:
                if not playing[c]:
                    hw_out.send(mido.Message('note_on', channel=c, note=PLAY, velocity=127 if blink_on else 1))
        if not busy:
            time.sleep(0.0005)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
