"""MIDI translator: Numark Mixstream Pro Go <-> Traktor Pro 4.

- Creates a virtual MIDI port "Mixstream Traktor" (in and out). That is the port Traktor uses.
- Jogs: the console sends an ABSOLUTE 14-bit position (CC 0x37 + 0x4D).
  It is turned into relative steps on CC 0x37 (64 +/- n, Traktor's 3Fh/41h mode).
- Pitch fader: the MSB (CC 0x1F) passes through, the LSB (CC 0x4B) is sent as CC 63 (0x3F)
  so Traktor reads it as 14 bits (CC 63 + CC 31).
- VDJ-style browser (the translator keeps the tracks/folders state):
  Back (9F 03)    -> in tracks: go to folders (Back LED on);
                     already in folders: send "close folder" (9F 03) to Traktor.
  Encoder (BF 05) -> in tracks: passes through; in folders: sent as Shift+encoder.
  Push (9F 06)    -> in folders: opens the folder and you stay in folders;
                     a second push without turning takes you back to the tracks.
  With Shift (1C on either deck) the encoder passes through (Traktor moves the folder tree).
- FX Select LEDs (94 00-03): the last one pressed is bright, the others dim.
- CDJ-style LEDs: Play solid while playing and blinking when paused; Sync bright when on, dim when off;
  Cue bright when paused, dim while playing.
- Scratch Mode button (note 23) has 3 states like Engine, handled here:
  bright = smart scratch (Traktor Flux on while you touch the platter, off 0.4 s after it stops moving),
  dim = normal (touching the platter scratches), off = the platter only bends.
  Pressing toggles smart/normal (from off it goes to smart). Shift+button turns it off.
  When off, the platter touch (note 21) is not passed to Traktor.
- Pads: the translator keeps the mode (Cue, Saved Loop, Auto Loop, Roll), the bank and Shift, and sends Traktor
  virtual notes on Ch11 (deck 1) / Ch12 (deck 2). Traktor sends back the hot cue state (notes 64-71),
  whether each hot cue is a loop (72-79) and whether a loop is active (note 80).
- Shift + Pitch Bend: pitch fader range 4/8/10/20/50/100 % like Engine.
- Double tap on Load (< 0.4 s): instant double.
- Everything else passes straight through, and what Traktor sends (LEDs) goes straight to the console.
- Exits if the Mixstream is not connected or is unplugged, so launchd (KeepAlive) restarts it.
Usage: python translator.py [jog_scale]
"""

import contextlib
import sys
import time

import mido

HW = 'MIXSTREAM PRO GO'
VIRT = 'Mixstream Traktor'
JOG_MSB, JOG_LSB = 0x37, 0x4D
PITCH_MSB, PITCH_LSB = 0x1F, 0x4B
DECK_CH = (2, 3)  # 0x92/0xB2 and 0x93/0xB3 (MIDI channels 3 and 4)
DEFAULT_SCALE = 1.0  # jog steps per position step (argv[1] overrides it)
MAX_JUMP = 600  # bigger jumps are ignored (noise / first message)


def main():
    """Open the ports and translate until the Mixstream is unplugged (launchd then restarts it)."""
    scale = float(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SCALE
    # If the Mixstream is not connected, exit: launchd (KeepAlive) starts the translator again in 1-2 s
    if HW not in mido.get_input_names():
        print('Mixstream not connected, retrying...', flush=True)
        time.sleep(2)
        sys.exit(1)
    hw_in = mido.open_input(HW)
    hw_out = mido.open_output(HW)
    v_out = mido.open_output(VIRT, virtual=True)  # Traktor sees it as an input
    v_in = mido.open_input(VIRT, virtual=True)  # Traktor sees it as an output
    inj = mido.open_input('Mixstream Test', virtual=True)  # for testing: whatever arrives here goes to Traktor
    msb = dict.fromkeys(DECK_CH, 0)
    last = dict.fromkeys(DECK_CH)
    acc = dict.fromkeys(DECK_CH, 0.0)
    folders = False
    shift = set()

    def back_led():
        hw_out.send(mido.Message('note_on', channel=15, note=0x03, velocity=127 if folders else 1))

    back_led()
    PLAY, SYNC, SCR, TOUCH = 0x0A, 0x08, 0x23, 0x21
    playing = dict.fromkeys(DECK_CH, False)
    scr = dict.fromkeys(DECK_CH, 'smart')
    blink_on = False
    last_blink = time.time()
    CUE = 0x09
    flux_off_at = dict.fromkeys(DECK_CH)
    jog_last_move = dict.fromkeys(DECK_CH, 0.0)
    touched = dict.fromkeys(DECK_CH, False)
    pitch_last = {c: [None, None] for c in DECK_CH}  # pitch fader MSB, LSB
    pitch_resend_at = dict.fromkeys(DECK_CH)
    last_load = {}
    last_hw_check = time.time()
    # Pitch fader ranges like Engine (Mixstream manual): 4, 8, 10, 20, 50, 100 %
    # (percent, Traktor Tempo Range value; measured: 0=2 1=4 2=6 3=8 4=10 7=16 8=18 9=20 11=35 12=50 13=100)
    RANGES = [(4, 1), (8, 3), (10, 4), (20, 9), (50, 12), (100, 13)]
    rng = dict.fromkeys(DECK_CH, 1)  # starts at 8 %

    def cue_led(c):  # Cue: bright when paused, dim while playing
        hw_out.send(mido.Message('note_on', channel=c, note=CUE, velocity=1 if playing[c] else 127))

    def scr_led(c):
        v = {'smart': 127, 'normal': 1, 'off': 0}[scr[c]]
        hw_out.send(mido.Message('note_on', channel=c, note=SCR, velocity=v))

    FX_CH = 4  # 0x94: FX Select buttons, notes 0-3
    fx_sel = 0

    def fx_leds():
        for n in range(4):
            hw_out.send(mido.Message('note_on', channel=FX_CH, note=n, velocity=127 if n == fx_sel else 1))

    fx_leds()
    pushed_once = False
    # ---- Pads ----
    MODE_NOTES = {0x0B: 'cue', 0x0C: 'saved', 0x0D: 'roll', 0x0E: 'auto'}
    PAD0 = 0x0F
    VCH = {2: 10, 3: 11}  # virtual channel to Traktor (Ch11 / Ch12)
    # Traktor size indexes: 0=1/32 1=1/16 2=1/8 3=1/4 4=1/2 5=1 6=2 7=4 8=8 9=16 10=32
    AUTO = {1: (7, 8, 9, 10), 2: (2, 3, 4, 5)}  # 4,8,16,32 / 1/8,1/4,1/2,1
    ROLL = {1: (1, 2, 3, 4), 2: (5, 6, 7, 8)}  # 1/16,1/8,1/4,1/2 / 1,2,4,8
    BANKS = {'cue': 2, 'saved': 2, 'auto': 2, 'roll': 2}
    MANUAL = {1: (None, None, 91, 92), 2: (96, 97, 98, 99)}

    def slot(pad_state, j):  # Traktor hot cue (0-7) for pad j
        if pad_state['mode'] == 'cue':
            return j if pad_state['bank'] == 1 else 4 + j
        return 4 + j if pad_state['bank'] == 1 else j

    # Saved Loop helpers (from an earlier design, kept for reference): only use slots that are loops or empty.
    # Loops are listed in hot cue order: pad 1 = first saved loop, etc.
    # A new loop goes to the first empty slot after the last loop (so the pads do not reorder).
    def saved_list(pad_state):
        return [s_ for s_ in range(8) if pad_state['hot'][s_] > 0 and pad_state['isloop'][s_] > 0]

    def free_slot(pad_state):
        L_ = saved_list(pad_state)
        start = L_[-1] + 1 if L_ else 0
        for s_ in list(range(start, 8)) + list(range(start)):
            if pad_state['hot'][s_] == 0:
                return s_
        return None

    pad = {
        c: {
            'mode': 'cue',
            'bank': 1,
            'hot': [0] * 8,
            'isloop': [0] * 8,
            'loop': False,
            'pending': None,
            'saved': None,
            'auto': None,
            'held': set(),
        }
        for c in DECK_CH
    }

    def vsend(c, n, on=True):
        v_out.send(mido.Message('note_on', channel=VCH[c], note=n, velocity=127 if on else 0))

    def vtap(c, n):
        vsend(c, n, True)
        time.sleep(0.005)
        vsend(c, n, False)

    def pad_leds(c):
        pad_state = pad[c]
        mode = pad_state['mode']
        for j in range(4):
            if mode == 'cue':
                v = 127 if pad_state['hot'][slot(pad_state, j)] > 0 else 1
            elif mode == 'saved':
                if j in pad_state['held']:
                    v = 127
                elif pad_state['bank'] == 1 and j == 0:
                    v = 127 if (pad_state['loop'] or pad_state['pending']) else 1
                else:
                    v = 1
            elif mode == 'auto':
                v = 127 if (pad_state['loop'] and pad_state['auto'] == AUTO[pad_state['bank']][j]) else 1
            else:
                v = 127 if j in pad_state['held'] else 1
            hw_out.send(mido.Message('note_on', channel=c, note=PAD0 + j, velocity=v))
        for n, m_ in MODE_NOTES.items():
            on = m_ == mode and (pad_state['bank'] == 1 or blink_on)
            hw_out.send(mido.Message('note_on', channel=c, note=n, velocity=127 if on else 1))

    def pad_press(c, j, down):
        pad_state = pad[c]
        mode = pad_state['mode']
        sh = c in shift
        if mode == 'cue':
            h = slot(pad_state, j)
            if sh:
                if down:
                    vtap(c, 8 + h)
            else:
                vsend(c, h, down)
        elif mode == 'saved':
            # Manual loop. Bank 1: pad1 loop in/out, pad2 reloop on/off, pad3 half, pad4 double.
            # Bank 2: beatjump -4, +4, -8, +8 (moves the loop if one is active)
            if pad_state['bank'] == 1 and j == 0:
                if down and not pad_state['loop']:  # does nothing while a loop is active
                    if pad_state['pending']:
                        vtap(c, 17)
                        pad_state['pending'] = None
                        pad_state['loop'] = True
                    else:
                        vtap(c, 16)
                        pad_state['pending'] = True
            elif pad_state['bank'] == 1 and j == 1:
                if down:
                    vtap(c, 93)
                    pad_state['pending'] = None
                    pad_state['loop'] = not pad_state['loop']  # turn the last loop on/off
            else:
                vsend(c, MANUAL[pad_state['bank']][j], down)
            if down:
                pad_state['held'].add(j)
            else:
                pad_state['held'].discard(j)
        elif mode == 'auto' and down:
            k = AUTO[pad_state['bank']][j]
            if pad_state['loop'] and pad_state['auto'] == k:
                vtap(c, 18)
                pad_state['auto'] = None
                pad_state['loop'] = False
            else:
                vtap(c, 20 + k)
                pad_state['auto'] = k
                pad_state['loop'] = True
        elif mode == 'roll':
            k = ROLL[pad_state['bank']][j]
            vsend(c, 40 + k, down)
            if down:
                pad_state['held'].add(j)
            else:
                pad_state['held'].discard(j)
        print('pad', c, mode, pad_state['bank'], j, 'down' if down else 'up', flush=True)
        pad_leds(c)

    def set_range(c):
        vtap(c, 110 + RANGES[rng[c]][1])
        pitch_resend_at[c] = time.time() + 0.05

    for c in DECK_CH:
        pad_leds(c)  # (the pitch range is not forced at startup, so a restart mid-set does not change it)
    for c in DECK_CH:
        scr_led(c)
        cue_led(c)
        hw_out.send(mido.Message('note_on', channel=c, note=SYNC, velocity=1))
    print('Translator running. Ctrl+C to quit.', flush=True)
    while True:
        busy = False
        for m in list(hw_in.iter_pending()) + list(inj.iter_pending()):
            busy = True
            ch = getattr(m, 'channel', None)
            if ch == FX_CH and m.type == 'note_on' and m.velocity and m.note < 4:
                fx_sel = m.note
                fx_leds()
            if (
                ch in DECK_CH
                and m.type in ('note_on', 'note_off')
                and (m.note in MODE_NOTES or PAD0 <= m.note < PAD0 + 4)
            ):
                down = m.type == 'note_on' and m.velocity > 0
                if m.note in MODE_NOTES:
                    if down:
                        pad_state = pad[ch]
                        newm = MODE_NOTES[m.note]
                        if pad_state['mode'] == newm:
                            pad_state['bank'] = 2 if (pad_state['bank'] == 1 and BANKS[newm] == 2) else 1
                        else:
                            pad_state['mode'] = newm
                            pad_state['bank'] = 1
                        pad_state['pending'] = None
                        pad_state['held'].clear()
                        print('mode', ch, pad_state['mode'], pad_state['bank'], flush=True)
                        pad_leds(ch)
                else:
                    pad_press(ch, m.note - PAD0, down)
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == SCR:
                if m.type == 'note_on' and m.velocity:
                    if ch in shift:
                        scr[ch] = 'off'
                    else:
                        scr[ch] = 'normal' if scr[ch] == 'smart' else 'smart'
                    scr_led(ch)
                    print('scratch', ch, scr[ch], flush=True)
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == TOUCH and scr[ch] == 'off':
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note == TOUCH and scr[ch] == 'smart':
                if m.type == 'note_on' and m.velocity:
                    vtap(ch, 100)
                    flux_off_at[ch] = None
                    touched[ch] = True  # Flux on while you touch the jog
                    v_out.send(m)
                else:
                    # on release: Flux turns off only after the jog stops turning (backspin / frontspin)
                    v_out.send(m)
                    touched[ch] = False
                    flux_off_at[ch] = time.time() + 0.4
                continue
            if ch in DECK_CH and m.type in ('note_on', 'note_off') and m.note in (0x1D, 0x1E) and ch in shift:
                if m.type == 'note_on' and m.velocity:
                    rng[ch] = max(0, rng[ch] - 1) if m.note == 0x1D else min(len(RANGES) - 1, rng[ch] + 1)
                    set_range(ch)
                    print('pitch range', ch, RANGES[rng[ch]][0], '%', flush=True)
                continue
            if m.type in ('note_on', 'note_off') and ch in DECK_CH and m.note == 0x1C:
                if m.type == 'note_on' and m.velocity:
                    shift.add(m.channel)
                else:
                    shift.discard(m.channel)
            if ch == 15 and m.type == 'note_on' and m.velocity and m.note in (0x01, 0x02):
                # double tap on Load = instant double (copies the other deck's track)
                dk = 2 if m.note == 0x01 else 3
                tnow = time.time()
                v_out.send(m)
                if tnow - last_load.get(dk, 0) < 0.4:
                    time.sleep(0.05)
                    vtap(dk, 120)
                    print('instant double', dk, flush=True)
                    last_load[dk] = 0
                else:
                    last_load[dk] = tnow
                continue
            if ch == 15 and m.type in ('note_on', 'note_off') and m.note in (0x03, 0x06):
                pressed = m.type == 'note_on' and m.velocity > 0
                if m.note == 0x03 and pressed:
                    if folders:
                        v_out.send(m)
                        v_out.send(mido.Message('note_off', channel=15, note=0x03))
                    folders = True
                    pushed_once = False
                    back_led()
                elif m.note == 0x06 and pressed and folders:
                    if pushed_once:
                        folders = False
                        pushed_once = False
                        back_led()  # second push: back to tracks
                    else:
                        v_out.send(m)
                        v_out.send(mido.Message('note_off', channel=15, note=0x06))
                        pushed_once = True
                print('browser', 'folders' if folders else 'tracks', m, flush=True)
                continue
            if ch == 15 and m.type == 'control_change' and m.control == 0x05:
                print('encoder', m.value, 'folders' if folders else 'tracks', 'shift' if shift else '', flush=True)
            if ch == 15 and m.type == 'control_change' and m.control == 0x05 and folders and not shift:
                pushed_once = False
                print('browser folders turn', m.value, flush=True)
                # in folders: sent as Shift+encoder (Traktor moves the folder tree)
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
                    if flux_off_at[c] is not None:
                        flux_off_at[c] = max(flux_off_at[c], time.time() + 0.4)
                    pos = (msb[c] << 7) | m.value
                    if last[c] is not None:
                        d = pos - last[c]
                        if d > 8192:
                            d -= 16384
                        if d < -8192:
                            d += 16384
                        if abs(d) <= MAX_JUMP:
                            acc[c] += d * scale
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
                continue  # the Back LED is handled by the translator
            if getattr(m, 'channel', None) in (10, 11) and m.type in ('note_on', 'note_off'):
                c = 2 if m.channel == 10 else 3
                val = m.velocity if m.type == 'note_on' else 0
                print('traktor', c, m.note, val, flush=True)
                if 64 <= m.note < 72:
                    pad[c]['hot'][m.note - 64] = val
                elif 72 <= m.note < 80:
                    pad[c]['isloop'][m.note - 72] = val
                elif m.note == 80:
                    pad[c]['loop'] = val > 0
                pad_leds(c)
                continue
            if getattr(m, 'channel', None) == FX_CH and m.type in ('note_on', 'note_off') and m.note < 4:
                continue  # FX Select LEDs are handled by the translator
            if getattr(m, 'channel', None) in DECK_CH and m.type in ('note_on', 'note_off'):
                on = m.type == 'note_on' and m.velocity > 0
                if m.note == SCR:
                    continue
                if m.note == PLAY:
                    playing[m.channel] = on
                    hw_out.send(
                        mido.Message('note_on', channel=m.channel, note=PLAY, velocity=127 if (on or blink_on) else 1)
                    )
                    cue_led(m.channel)
                    continue
                if m.note == CUE:
                    continue  # the Cue LED is handled by the translator
                if m.note == SYNC:
                    hw_out.send(mido.Message('note_on', channel=m.channel, note=SYNC, velocity=127 if on else 1))
                    continue
            hw_out.send(m)
        now = time.time()
        if now - last_hw_check >= 2:
            last_hw_check = now
            if HW not in mido.get_input_names():
                print('Mixstream disconnected, restarting translator', flush=True)
                sys.exit(2)
        for c in DECK_CH:
            if pitch_resend_at[c] is not None and now >= pitch_resend_at[c]:
                # after a range change: resend the fader position so the tempo follows the fader (like Engine)
                pitch_resend_at[c] = None
                ms, ls = pitch_last[c]
                if ms is not None:
                    ls = ls or 0
                    for l_ in (ls ^ 1, ls):  # a different value and then the real one, so Traktor picks it up
                        v_out.send(mido.Message('control_change', channel=c, control=PITCH_MSB, value=ms))
                        v_out.send(mido.Message('control_change', channel=c, control=0x3F, value=l_))
            if flux_off_at[c] is not None and now >= flux_off_at[c]:
                flux_off_at[c] = None
                if not (pad[c]['mode'] == 'roll' and pad[c]['held']):
                    vtap(c, 101)
        if now - last_blink >= 0.4:
            last_blink = now
            blink_on = not blink_on
            for c in DECK_CH:
                if pad[c]['pending'] is not None or pad[c]['bank'] == 2:
                    pad_leds(c)
            for c in DECK_CH:
                if not playing[c]:
                    hw_out.send(mido.Message('note_on', channel=c, note=PLAY, velocity=127 if blink_on else 1))
        if not busy:
            time.sleep(0.0005)


if __name__ == '__main__':
    with contextlib.suppress(KeyboardInterrupt):
        main()
