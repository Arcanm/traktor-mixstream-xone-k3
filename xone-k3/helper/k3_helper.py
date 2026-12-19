"""Xone:K3 <-> Traktor helper (runs all the time under the LaunchAgent com.mixstream.k3helper).

K3 -> virtual port 'Xone K3 Traktor' -> Traktor   and   Traktor -> 'Xone K3 Traktor' -> K3.
Every K3 message goes through here. The helper also does what a Traktor mapping cannot do on its own:
  - LAYER button: red layer (stems), blue layer (effects) and, with SHIFT + LAYER, green layer (Deck C).
  - Paints the K3 LEDs with direct RGB colours and brightness (the K3 only gives Traktor 3 fixed colours per button).
  - Reset A/B (notes 24/27): steady in the deck colour; blinks while the deck has something to reset
    (a stem muted or turned down, filter on, an effect with dry/wet up, FX destination not "whole track").
  - FX destination A/B (notes 25/26): see DEST_LOOK (one colour per destination).
  - Effect banks (blue layer, matrix row 1), unit off/back (blue layer, matrix row 2), double push to load normal.

Traktor reports its state on channel 16 (0x9F), which is NOT sent to the K3:
  note base+0..3 stem (127 = playing), +4..7 stem volume, +8 filter on, +9 FX destination (0..4),
  +10/+11 dry/wet of the deck's 2 FX units, +12 filter value (64 = centre). base = 0 Deck A, 32 Deck B.

Testing: write hex lines into inject.txt -> sent to Traktor as if the K3 sent them; 'K3 <hex>' -> to the K3;
'T <hex>' -> as if Traktor sent it on channel 16 (goes through the logic); 'sleep N'. Create a file named
'pause' to stop the LED painting.

GREEN LAYER (Deck C, e.g. a drum machine on Traktor's Live Input): SHIFT + LAYER enters it, LAYER goes back to red.
Only fader 1 (Deck C volume) and matrix column 1 work: TOP button = Deck C headphone cue, the one below it = SYNC
of Traktor's MIDI Clock (it never starts or stops the clock). They go to Traktor on channel 13.
"""

import contextlib
import json
import os
import subprocess
import time

import mido

os.chdir(os.path.dirname(os.path.abspath(__file__)))
REAL, VIRT = 'XONE:K3', 'Xone K3 Traktor'
LOG = 'k3_helper.log'
if os.path.exists(LOG) and os.path.getsize(LOG) > 5e6:
    os.replace(LOG, LOG + '.1')
log = open(LOG, 'a', buffering=1)  # noqa: SIM115 (stays open while the helper runs)


def log_msg(tag, m):
    """Log one MIDI message with a timestamp and a direction tag."""
    log.write(f'{time.time():.3f} {tag} {m.hex()}\n')


_rot = [0.0]
tick = [0.0]


def rotate_log():
    """Rotate the log while running too (not only at start)."""
    global log
    if time.time() - _rot[0] < 60:
        return
    _rot[0] = time.time()
    try:
        if os.path.getsize(LOG) > 5e6:
            log.close()
            os.replace(LOG, LOG + '.1')
            log = open(LOG, 'a', buffering=1)  # noqa: SIM115
    except Exception:
        pass


def save_json(path, data):
    """Save a small state file."""
    with open(path, 'w') as f:
        json.dump(data, f)


REALTIME = ('clock', 'start', 'continue', 'stop', 'active_sensing', 'reset')  # Traktor's MIDI clock -> ignored


def out_names():
    """List output ports; [] if rtmidi fails (it can while a device is being plugged in), so it retries later."""
    try:
        return mido.get_output_names()
    except Exception:
        return []


CH_K3, CH_PRIV = 14, 15  # mido: 0-based channel (0x9E = 14, 0x9F = 15)
RESET = {0: 24, 1: 27}
DEST = {0: 25, 1: 26}
L2, L3 = 36, 72
BLINK = 0.25  # seconds on / off (resets only)
# destination: 0 whole track, 1 drums, 2 bass, 3 other, 4 vocals -> (colour layer, colour)  layer 0 = deck colour
#   the K3 only gives 4 looks per button: deck colour bright, layer 2, layer 3 and dim (background)
# layer 3 is recoloured live by SysEx (message copied from Xone Controller Editor) -> 5 fixed colours
VIOLET, TEAL, PALEBLUE, BLACK, RED, GREEN = 0x0A, 0x06, 0x08, 0x00, 0x01, 0x05
DEST_LOOK = {0: (0, None), 1: (L2, None), 2: (L3, VIOLET), 3: (L3, TEAL), 4: (L3, PALEBLUE)}
LED_IDX = {
    25: 0x19,
    26: 0x1A,
    0x34: 0x1E,
    0x35: 0x1F,
    0x36: 0x20,
    0x37: 0x21,
    0x28: 0x08,
    0x29: 0x09,
    0x2A: 0x0A,
    0x2B: 0x0B,
    28: 0x14,
    29: 0x15,
    30: 0x16,
    31: 0x17,
    0x0C: 0x1C,
    0x0F: 0x1D,
}  # base note -> LED index
OWNED = set()
for n in list(RESET.values()) + list(DEST.values()):
    OWNED |= {n, n + L2, n + L3}
FILT_LED = {0: 0x34, 1: 0x37}  # filter encoder LED: bright only when the filter is doing something
LOOP_LED = {0: 0x35, 1: 0x36}  # loop encoder LED: Traktor reports it, the helper paints it
ENC_COLOR = {0x34: RED, 0x37: RED, 0x35: GREEN, 0x36: GREEN}
OWNED |= set(FILT_LED.values()) | set(LOOP_LED.values())
# top encoders are painted directly in RGB with brightness (K3 SysEx 00 0E, the same one the Mixxx mapping by
# myCatnip uses): F0 00 00 1A 50 15 00 0E <LED index> <r> <g> <b> <brightness> F7
ENC_RGB = {RED: (127, 0, 0), GREEN: (0, 127, 0)}
DIM_HW, BRIGHT_HW = 10, 127  # dim / bright (0-127)
# top buttons row 3 = acapella (light blue) | instrumental (green), dim, bright when active
ACAP_BTN = {0: 0x28, 1: 0x2A}  # Traktor sends the acapella modifier LED here
INST_BTN = {0: 0x29, 1: 0x2B}  # instrumental = vocals muted (state from channel 16)
LIGHTBLUE, MINT = (0, 70, 127), (0, 127, 0)
BTN_DIM_HW = 8  # a little dimmer than the encoders
acap_on = {0: False, 1: False}
# matrix row 3 = play A | sync A | sync B | play B (Traktor sends the LED, the helper paints it)
ROW3 = {28: (0, 127, 0), 29: (0, 0, 127), 30: (0, 0, 127), 31: (0, 127, 0)}  # play green, sync blue
row3_on = dict.fromkeys(ROW3, False)
LAYER_BTN, LAYER_RGB, LAYER_HW = 0x0C, (127, 0, 0), 80  # LAYER button: red (red layer = stems)
# direct RGB (00 0E) does not light LAYER/SHIFT -> they are lit by note (map colour layer 0 = red)
SHIFT_NOTE, SHIFT_DIM = 0x0F, 10  # SHIFT: bright red while held (dim by RGB)
# Mixer FX selector: SHIFT + turn encoder 1/4 changes the effect (the filter does not move).
# MOVE_CC / SEL_PUSH: older variants, switched off (Traktor's own Move is used, and SHIFT + turn is enough).
MOVE_CC = {}
SEL_PUSH = {}
selmode = {0: False, 1: False}
swallow = set()
OWNED |= set(ROW3) | {n + L2 for n in ROW3} | {n + L3 for n in ROW3}
for n in list(ACAP_BTN.values()) + list(INST_BTN.values()):
    OWNED |= {n, n + L2, n + L3}
loop_on = {0: False, 1: False}
PAUSE_NOTES = set()

state = {d: {'mute': [0] * 4, 'vol': [127] * 4, 'filt': 0, 'fval': 64, 'dest': 0, 'dw': [0, 0]} for d in (0, 1)}
# effects: count as "something to reset" only if a K3 fader moved since the last reset
# (when Traktor opens, the saved dry/wet can be up even if nothing is applied).
# Same for stem knobs and the filter: Traktor does not report continuous values well (the filter arrives stuck at 127)
# and restores "filter on" when it opens, so "applied" = moved on the K3 since the last reset.
FADER_DECK = {16: 0, 17: 0, 18: 1, 19: 1}
KNOB_DECK = {4: 0, 5: 0, 8: 0, 9: 0, 12: 0, 13: 0, 6: 1, 7: 1, 10: 1, 11: 1, 14: 1, 15: 1}
FILT_CC = {0: 0, 3: 1}  # encoder CC -> deck
FILT_PUSH = {52: 0, 55: 1}  # push the encoder = filter to centre
fxflag = dict.fromkeys(FADER_DECK, False)
knobflag = dict.fromkeys(KNOB_DECK, False)
filtflag = {0: False, 1: False}


def priv(m):
    """Store the state Traktor reports on channel 16 (stems, volumes, filter, FX destination, dry/wet)."""
    if m.type not in ('note_on', 'note_off'):
        return
    v = m.velocity if m.type == 'note_on' else 0
    d, k = divmod(m.note, 32)
    if d not in state:
        return
    s = state[d]
    if k < 4:
        s['mute'][k] = 1 if v < 64 else 0  # Traktor sends 127 = stem playing
    elif k < 8:
        s['vol'][k - 4] = v
    elif k == 8:
        s['filt'] = 1 if v >= 64 else 0
    elif k == 9:
        s['dest'] = v % 5
    elif k in (10, 11):
        s['dw'][k - 10] = v
    elif k == 12:
        s['fval'] = v


def filt_active(d):
    """Return True if the deck's filter is on and was moved on the K3 since the last reset."""
    return bool(state[d]['filt'] and filtflag[d])


def pending(d):
    """Return True if the deck has something for the Reset button to undo (makes the button blink)."""
    s = state[d]
    fx = any(f for cc, f in fxflag.items() if FADER_DECK[cc] == d)
    knob = any(f for cc, f in knobflag.items() if KNOB_DECK[cc] == d)
    return any(s['mute']) or knob or filt_active(d) or s['dest'] != 0 or fx


# What we learned about the K3 LEDs:
#  - any velocity > 0 = bright colour of that layer; 0 or note off = dim background (layer 1 colour on the matrix,
#    white on the top encoders). Brightness does NOT depend on velocity.
#  - each button shows ONLY the last message it received (on any of its 3 notes); it does not mix colours.
#  - the K3 ignores a repeated value on the same note -> alternate 126/125, and send 1 before a repeated 0.
def looks(now):
    """Return what each reset/destination button should show: button -> (note, lit)."""
    on = (int(now / BLINK) % 2) == 0
    out = {}
    for d in (0, 1):
        out[RESET[d]] = (RESET[d], on or not pending(d))
        dest = state[d]['dest']
        out[DEST[d]] = (DEST[d] + DEST_LOOK[dest][0], True)
    return out


def enc_bright(n):
    """Return True if a top encoder LED should be bright."""
    for d in (0, 1):
        if n == FILT_LED[d] and selmode[d]:
            return (int(time.time() / BLINK) % 2) == 0  # blinks in selector mode
        if n == FILT_LED[d]:
            return filt_active(d)
        if n == LOOP_LED[d]:
            return loop_on[d]
    return False


shown = {}  # button -> (note, lit) shown


def btn_of(n):
    """Return the button (base note) of any of its 3 colour notes."""
    for off in (0, L2, L3):
        if n - off in (24, 25, 26, 27):
            return n - off
    return n


last = {}  # note -> last value sent


def send(k3_out, n, v, quiet=False):
    """Light (v > 0) or dim (v = 0) a note LED, working around the K3 ignoring repeated values."""
    if v and last.get(n) == 126:
        v = 125
    elif v:
        v = 126
    elif last.get(n) == 0:
        k3_out.send(mido.Message('note_on', channel=CH_K3, note=n, velocity=1))
    m = mido.Message('note_on', channel=CH_K3, note=n, velocity=v)
    k3_out.send(m)
    last[n] = v
    if not quiet:
        log_msg('L>K3', m)


HDR = [0x00, 0x00, 0x1A, 0x50, 0x15]
color = {}  # (LED index, layer) -> colour set by the helper


def set_color(k3_out, n, layer, c):
    """Recolour one colour layer of a button (n = base note) with the message Xone Controller Editor sends."""
    idx = LED_IDX[n]
    if color.get((idx, layer)) == c:
        return False
    data = [*HDR, 4, idx, layer, c, 16, 0, 1, n + (0, L2, L3)[layer], 0, 0, 0, 127, 0, 0, 0, 0, 0, 0, 0]
    m = mido.Message('sysex', data=data)
    k3_out.send(m)
    log_msg('C>K3', m)
    color[(idx, layer)] = c
    return True


with open('k3_map_colors.json') as _f:
    MAP_COLORS = json.load(_f)  # LED colours of the K3 user map (Controller Editor messages)


def setup_colors(k3_out):
    """Resend the map colours and repaint everything (when the K3 connects)."""
    # if the K3 starts on another map (happens after unplugging it), its colours are factory (all red):
    # resend the 102 colours of the map, RAM only (nothing is saved on the K3)
    for d in MAP_COLORS:
        k3_out.send(mido.Message('sysex', data=[*d, 0, 0]))
        time.sleep(0.002)
    log.write(f'# map colours resent ({len(MAP_COLORS)})\n')
    color.clear()
    for n, c in ENC_COLOR.items():  # layers as in the saved map
        set_color(k3_out, n, 0, c)
        set_color(k3_out, n, 1, 0x02)
    note_raw(k3_out, LAYER_BTN, 1)
    note_raw(k3_out, LAYER_BTN, 126)
    shift_led(False)
    if blue[0]:
        blue_colors(k3_out)
    if green[0]:
        green_colors(k3_out)


def note_raw(k3_out, n, v):
    """Send a note to the K3 as it is."""
    m = mido.Message('note_on', channel=CH_K3, note=n, velocity=v)
    k3_out.send(m)
    log_msg('L>K3', m)


def shift_led(on):
    """Paint SHIFT: bright while held, dim otherwise."""
    # on SHIFT direct RGB does work (the dim level shows) and it wins over notes -> RGB only
    set_rgb(k3_out, SHIFT_NOTE, (127, 0, 0), BRIGHT_HW if on else SHIFT_DIM)


def set_rgb(k3_out, n, rgb, hw):
    """Paint a LED with a direct RGB colour and brightness (0-127)."""
    m = mido.Message('sysex', data=[*HDR, 0, 14, led_idx(n), *list(rgb), hw])
    k3_out.send(m)
    log_msg('RGB>K3', m)
    time.sleep(0.005)  # two RGB messages back to back -> the K3 drops the second one


def push(k3_out, force=()):
    """Repaint whatever changed (``force`` = buttons to repaint anyway)."""
    if green[0]:
        paint_green(k3_out, force)
        return
    for btn, base_look in looks(time.time()).items():
        look = base_look
        if btn in DEST.values():
            d = 0 if btn == DEST[0] else 1
            lay, c = DEST_LOOK[state[d]['dest']]
            if c is not None and set_color(k3_out, btn, 2, c):
                force = set(force) | {btn}
            look = (btn + lay, c)
        if shown.get(btn) == look and btn not in force:
            continue
        send(k3_out, look[0], 0 if look[1] is False else 126)
        shown[btn] = look
    paint = [(n, ENC_RGB[c], enc_bright(n)) for n, c in ENC_COLOR.items()]
    for d in (0, 1):
        # Traktor does not report the modifier: acapella = drums, bass and other muted, vocals playing
        m = state[d]['mute']
        paint.append((ACAP_BTN[d], LIGHTBLUE, all(m[:3]) and not m[3]))
        paint.append((INST_BTN[d], MINT, bool(state[d]['mute'][3])))
    if blue[0]:  # in blue, paint_blue paints the acapella/instrumental buttons
        paint = paint[: len(ENC_COLOR)]
    for n, rgb in ROW3.items():  # play/sync in both layers
        paint.append((n, rgb, row3_on[n]))
    if not blue[0]:  # stems by RGB (bright = playing, dim = muted)
        for n, (d, st) in STEM_BTN.items():
            paint.append((n, STEM_RGB[n], not state[d]['mute'][st]))
        for n in sorted(RGB2):
            m = red_cache.get(n)
            paint.append((n, (127, 0, 0), m is None or (m.type == 'note_on' and m.velocity > 0)))
    for i, (n, rgb, bright) in enumerate(paint):
        dim = DIM_HW if i < len(ENC_COLOR) else BTN_DIM_HW
        want = ('rgb', bright)
        if shown.get(n) == want and n not in force:
            continue
        set_rgb(k3_out, n, rgb, BRIGHT_HW if bright else dim)
        shown[n] = want
    if blue[0]:
        paint_blue(k3_out)


# === BLUE LAYER (FX) ==========================================================================================
# LAYER (note 12) switches layers; the helper swallows it. In blue, knobs (CC 4-15), top buttons (40-51)
# and matrix rows 1-2 (32-39) go to Traktor on channel 14 (mido 13). Row 3, row 4, encoders, faders and SHIFT
# stay the same. Traktor sends the blue layer LEDs back on channel 14 (they never reach the K3).
CH_BLUE = 13
blue = [False]
BLUE_CC = set(range(4, 16))
BLUE_NOTES = set(range(32, 52))  # matrix row 3 = play/sync in both layers
BLUE_RGB = set(range(40, 52))  # the whole top part by RGB (in red too: an RGB colour cannot be released)
# 36 and 32 (cue and SYNC in the green layer) go by RGB in ALL THREE layers: it is the only way to choose the
# dim level, and an RGB colour cannot be released. In red and blue they keep the same colour (map red / bank colour).
RGB2 = {36, 32}
BLUE_NOTE_LED = set(range(32, 40)) - RGB2  # LEDs by note: their 3 colour layers are recoloured
BLUE_DIM_HW = 3  # off = VERY dim (to see the button in a dark booth)
# red layer stems by RGB. (deck, stem) and colour = the map colour (layer 0)
STEM_BTN = {48: (0, 0), 49: (0, 1), 44: (0, 2), 45: (0, 3), 50: (1, 0), 51: (1, 1), 46: (1, 2), 47: (1, 3)}
ORANGE_RGB, VIOLET_RGB = (127, 40, 0), (80, 0, 127)
STEM_RGB = {
    48: ORANGE_RGB,
    49: VIOLET_RGB,
    50: ORANGE_RGB,
    51: VIOLET_RGB,
    44: (0, 127, 0),
    45: (0, 70, 127),
    46: (0, 127, 0),
    47: (0, 70, 127),
}
for n in STEM_BTN:
    OWNED |= {n, n + L2, n + L3}  # Traktor no longer paints the stems: the helper does
COL_RGB = {0: (127, 0, 0), 1: (127, 0, 0), 2: (0, 0, 127), 3: (0, 0, 127)}  # left red (Deck A), right blue (Deck B)
PAL_RGB = {0x01: (127, 0, 0), 0x09: (0, 0, 127), 0x02: ORANGE_RGB}
COL_PAL = {0: 0x01, 1: 0x01, 2: 0x09, 3: 0x09}
BLUE_PAL = 0x09
routed = {}  # pressed note -> channel it went to (so the release goes to the same one)
held_blue = set()  # matrix rows 1-2 in blue: bright while held
BLUE_STATE = 'blue_layer_state.json'  # Traktor only sends LEDs when they change: saved in case the helper restarts
try:
    with open(BLUE_STATE) as _f:
        blue_on = {int(k): v for k, v in json.load(_f).items()}
except Exception:
    blue_on = {}  # note -> lit (Traktor LEDs on channel 14)
bshown = {}
red_cache = {}  # button -> last LED message from Traktor (channel 15) for 32-39 and 44-51
TEMPL = {(d[6], d[7]): d for d in MAP_COLORS}


def led_idx(n):
    """Return the K3 LED index of a base note."""
    if 40 <= n <= 51:
        return (2 - ((n - 40) >> 2)) * 4 + (n & 3)
    if 24 <= n <= 39:
        return 0x0C + (3 - ((n - 24) >> 2)) * 4 + (n & 3)
    return LED_IDX[n]


def red_btn(n):
    """Return the red-layer button that keeps its Traktor LED state for note n, or None."""
    for off in (0, L2, L3):
        if n - off in BLUE_NOTE_LED or n - off in RGB2:
            return n - off
    return None


def templ_send(k3_out, idx, layer, c=None):
    """Resend a map colour message for (LED index, layer), optionally with another palette colour."""
    d = list(TEMPL[(idx, layer)])
    if c is not None:
        d[8] = c
    m = mido.Message('sysex', data=[*d, 0, 0])
    k3_out.send(m)
    log_msg('C>K3', m)
    time.sleep(0.002)


def force_note(k3_out, n, v):
    """Send a note LED value even if it is the same as the last one."""
    k3_out.send(mido.Message('note_on', channel=CH_K3, note=n, velocity=1 if v == 0 else 0))
    m = mido.Message('note_on', channel=CH_K3, note=n, velocity=v)
    k3_out.send(m)
    last[n] = v
    log_msg('L>K3', m)


def blue_colors(k3_out):
    """Recolour the matrix and LAYER for the blue layer."""
    for n in sorted(BLUE_NOTE_LED):
        pal = BANKS[bank[n & 3]][1] if BANK_ROW <= n < BANK_ROW + 4 else COL_PAL[n & 3]
        for layer in (0, 1, 2):
            templ_send(k3_out, led_idx(n), layer, pal)
    templ_send(k3_out, 0x1C, 0, BLUE_PAL)
    force_note(k3_out, LAYER_BTN, 126)
    bshown.clear()


def enter_blue(k3_out):
    """Switch to the blue layer (effects)."""
    blue[0] = True
    log.write('# BLUE layer\n')
    blue_colors(k3_out)


def exit_blue(k3_out):
    """Switch back to the red layer and restore the LEDs Traktor reported meanwhile."""
    blue[0] = False
    log.write('# RED layer\n')
    for n in sorted(BLUE_NOTE_LED):
        for layer in (0, 1, 2):
            templ_send(k3_out, led_idx(n), layer)
    templ_send(k3_out, 0x1C, 0)
    force_note(k3_out, LAYER_BTN, 126)
    for b in sorted(BLUE_NOTE_LED):
        m = red_cache.get(b)
        if m is None:  # no data: matrix rows 1-2 steady on, stems off
            force_note(k3_out, b, 126 if b < 40 else 0)
        else:
            v = m.velocity if m.type == 'note_on' else 0
            force_note(k3_out, m.note, v)
    shown.clear()


# Matrix row 2 in blue: Traktor's "Unit On" only works in Single mode and the units are in Group mode ->
# the helper switches off the unit's effects that are on (and remembers them); if none is on, it brings them back.
FX_ROWS = (48, 44, 40)
unit_mem = {c: [] for c in range(4)}


def unit_toggle(c):
    """Blue matrix row 2: switch the unit's effects off (remembering them), or bring them back."""
    ons = [b + c for b in FX_ROWS if blue_on.get(b + c)]
    if ons:
        unit_mem[c] = ons
    targets = ons or unit_mem[c] or [b + c for b in FX_ROWS]
    log.write(f'# unit col {c}: {"off" if ons else "on"} {targets}\n')
    for n in targets:
        to_traktor.send(mido.Message('note_on', channel=CH_BLUE, note=n, velocity=127))
        to_traktor.send(mido.Message('note_off', channel=CH_BLUE, note=n, velocity=0))


# === EFFECT BANKS on matrix row 1 (blue layer) =============================================================
# Traktor mapping: channel 1 + unit*3 + slot, note = effect number -> puts that effect in that slot.
# Numbers (Traktor 4): 0 none, 1 Delay, 2 Reverb, 3 Flanger, 4 Flanger Pulse, 5 Flanger Flux, 6 Gater, 7 Beatmasher,
#  8 Delay T3, 9 Filter LFO, 10 Filter Pulse, 11 Filter, 12 Filter:92 LFO, 13 Filter:92 Pulse, 14 Filter:92, 15 Phaser,
#  16 Phaser Pulse, 17 Phaser Flux, 18 Reverse Grain, 19 Turntable FX, 20 Iceverb, 21 Reverb T3, 22 Ringmod,
#  23 Digital LoFi, 24 Mulholland Drive, 25 Transpose Stretch, 26 BeatSlicer, 27 Formant Filter, 28 Peak Filter,
#  29 Tape Delay, 30 Ramp Delay, 31 Auto Bouncer, 32 Bouncer, 33 Wormhole, 34 LaserSlicer, 35 Granuma,
#  36 Bass-O-Matic, 37 PolarWind, 38 EventHorizon, 39 Zzzurp, 40 Flight Test, 41-42 Strrretch, 43 Dark Matter
# No reverbs, gater or noise (an external effects unit does those). Columns 1 and 3 (first unit of each deck) =
# combo A, columns 2 and 4 = combo B. Each press = next bank; SHIFT + press = previous. When Traktor opens: techno.
BANKS = [  # (name, palette colour, {combo: (slot 1, slot 2, slot 3)})
    # red: Filter:92, Delay T3, Flanger | Beatmasher, Ringmod, LoFi
    ('techno', 0x01, {'A': (14, 8, 3), 'B': (7, 22, 23)}),
    # blue: Filter:92 LFO, Tape Delay, Phaser Flux | Mulholland, Ramp Delay, Flanger Flux
    ('melodic', 0x09, {'A': (12, 29, 17), 'B': (24, 30, 5)}),
    # orange: Filter Pulse, Delay, Phaser Pulse | Auto Bouncer, BeatSlicer, Tape Delay
    ('afro', 0x02, {'A': (10, 1, 16), 'B': (31, 26, 29)}),
]
bank = dict.fromkeys(range(4), 0)
U = (0, 2, 3, 1)  # column -> Traktor FX unit (0 = unit 1)
BANK_ROW = 36  # matrix row 1


def load_bank(c, i):
    """Load effect bank i into column c (its FX unit) and switch its effects off."""
    bank[c] = i % len(BANKS)
    name, _, combos = BANKS[bank[c]]
    u = U[c]
    for n in [b + c for b in FX_ROWS if blue_on.get(b + c)]:  # effects are left off
        to_traktor.send(mido.Message('note_on', channel=CH_BLUE, note=n, velocity=127))
        to_traktor.send(mido.Message('note_off', channel=CH_BLUE, note=n, velocity=0))
    for s_, v in enumerate(combos['A' if c % 2 == 0 else 'B']):
        to_traktor.send(mido.Message('note_on', channel=u * 3 + s_, note=v, velocity=127))
        to_traktor.send(mido.Message('note_off', channel=u * 3 + s_, note=v, velocity=0))
    log.write(f'# bank col {c} (unit {u + 1}): {name}\n')
    if blue[0] and k3_out is not None:
        bank_color(k3_out, c)


def bank_color(k3_out, c):
    """Paint the bank button of column c in the bank colour."""
    pal = BANKS[bank[c]][1]
    if BANK_ROW + c in RGB2:
        bshown.pop(BANK_ROW + c, None)
        return  # paint_blue paints it
    for layer in (0, 1, 2):
        templ_send(k3_out, led_idx(BANK_ROW + c), layer, pal)
    bshown.pop(BANK_ROW + c, None)


def paint_blue(k3_out):
    """Repaint the blue layer buttons that changed."""
    for n in sorted(BLUE_NOTES):
        c = n & 3
        if n in BLUE_RGB:
            on = blue_on.get(n, False)
            if bshown.get(n) == on:
                continue
            set_rgb(k3_out, n, COL_RGB[c], BRIGHT_HW if on else BLUE_DIM_HW)
        else:
            if n < 36:
                on = any(blue_on.get(b + c) for b in FX_ROWS)  # row 2: the unit has something on
            elif n < 40:
                on = True  # row 1: always lit in the bank colour
            else:
                on = blue_on.get(n, False)
            if bshown.get(n) == on:
                continue
            if n in RGB2:
                pal = BANKS[bank[c]][1] if n >= BANK_ROW else COL_PAL[c]
                set_rgb(k3_out, n, PAL_RGB[pal], BRIGHT_HW if on else BLUE_DIM_HW)
            else:
                force_note(k3_out, n, 126 if on else 0)
        bshown[n] = on


# === GREEN LAYER (Deck C) =====================================================================================
CH_GREEN = 12  # mido 12 = channel 13 (free: 1-12 banks, 14 blue, 15 red, 16 state)
green = [False]
VOL_C_CC = 16  # fader 1
CUE_C_BTN, CLOCK_BTN = 36, 32  # matrix column 1: row 1 = Deck C cue, row 2 = MIDI Clock SYNC
CUE_C_NOTE = 24  # cue note in the Traktor mapping (channel 13), input and LED
CLOCK_SYNC_NOTE = 125  # SYNC ALWAYS sends this note (Clock Trigger MIDI Sync); never 25
FLASH, flash_to = 0.30, [0.0]  # the SYNC LED is dim and flashes bright when pressed
GREEN_PAL = 0x05
# cue green, SYNC blue, by RGB (see RGB2). Dim level (0-127): can be changed WITHOUT restarting
# by writing a number into green_layer_dim.txt
GREEN_BTNS = (CUE_C_BTN, CLOCK_BTN)
GREEN_RGB = {CUE_C_BTN: (0, 127, 0), CLOCK_BTN: (0, 0, 127)}
GREEN_DIM_FILE, GREEN_DIM_DEF = 'green_layer_dim.txt', 20
gdim = [GREEN_DIM_DEF, 0.0]


def green_dim():
    """Return the dim level of the green layer buttons (green_layer_dim.txt, read at most once a second)."""
    if time.time() - gdim[1] > 1:
        gdim[1] = time.time()
        try:
            with open(GREEN_DIM_FILE) as f:
                gdim[0] = max(1, min(127, int(f.read())))
        except Exception:
            gdim[0] = GREEN_DIM_DEF
    return gdim[0]


GREEN_DARK = set(range(24, 40)) - set(ROW3) - set(GREEN_BTNS)  # LEDs by note -> colour layers to black
GREEN_RGB_LEDS = sorted(set(range(40, 52)) | set(ROW3) | set(ENC_COLOR))  # these go by RGB -> black
green_held = {}  # button pressed in green -> note that was sent (None = none), to release the same one
GREEN_STATE = 'green_layer_state.json'
try:
    with open(GREEN_STATE) as _f:
        green_on = {CUE_C_NOTE: bool(json.load(_f).get(str(CUE_C_NOTE)))}
except Exception:
    green_on = {CUE_C_NOTE: False}


def green_colors(k3_out):
    """Darken everything except the green layer buttons."""
    for n in sorted(GREEN_DARK):
        for layer in (0, 1, 2):
            templ_send(k3_out, led_idx(n), layer, BLACK)
        force_note(k3_out, n, 126)
    templ_send(k3_out, 0x1C, 0, GREEN_PAL)
    force_note(k3_out, LAYER_BTN, 126)
    shown.clear()


def enter_green(k3_out):
    """Switch to the green layer (Deck C)."""
    blue[0] = False
    green[0] = True
    log.write('# GREEN layer\n')
    green_colors(k3_out)


def exit_green(k3_out):
    """Leave the green layer (always back to red) and restore the map colours."""
    green[0] = False
    for n in list(RESET.values()) + list(DEST.values()):  # row 4: map colours (exit_blue does rows 1 and 2)
        for layer in (0, 1, 2):
            templ_send(k3_out, led_idx(n), layer)
            color.pop((led_idx(n), layer), None)
    exit_blue(k3_out)  # rows 1-2, LAYER red and shown.clear() -> push repaints everything else


def paint_green(k3_out, force=()):
    """Repaint the green layer buttons that changed."""
    for n in GREEN_RGB_LEDS:
        if shown.get(n) == 'black' and n not in force:
            continue
        set_rgb(k3_out, n, (0, 0, 0), 0)
        shown[n] = 'black'
    for n in GREEN_BTNS:
        on = time.time() < flash_to[0] if n == CLOCK_BTN else green_on[CUE_C_NOTE]
        hw = BRIGHT_HW if on else green_dim()
        want = ('green', hw)
        if shown.get(n) == want and n not in force:
            continue
        set_rgb(k3_out, n, GREEN_RGB[n], hw)
        shown[n] = want


shift_held = [False]
LOAD_PUSH, LOAD_DBL = {13: 96, 14: 97}, 0.30  # double push = load normal
load_pend, load_up = {}, set()


def tx(m):
    """Send a message to Traktor and log it."""
    to_traktor.send(m)
    log_msg('SEL>T', m)


def from_k3(m, force):
    """Handle a message from the K3: update the state; return False if it must NOT be sent to Traktor."""
    isnote = m.type in ('note_on', 'note_off') and m.channel == CH_K3
    down = m.type == 'note_on' and m.velocity > 0
    if isnote and m.note == SHIFT_NOTE:
        shift_held[0] = down
        shift_led(down)
    if isnote and m.note == LAYER_BTN:  # layer change, does not go to Traktor
        if down and green[0]:
            exit_green(k3_out)  # from green always back to red
        elif down and shift_held[0]:
            enter_green(k3_out)  # SHIFT + LAYER = green
        elif down:
            (exit_blue if blue[0] else enter_blue)(k3_out)
        return False
    # SHIFT always goes through (it is the modifier shared with the Mixstream; otherwise it could get stuck)
    if isnote and m.note != SHIFT_NOTE and not down and m.note in green_held:
        n2 = green_held.pop(m.note)
        force.add(m.note)
        if n2 is not None:
            to_traktor.send(m.copy(channel=CH_GREEN, note=n2))
            log_msg('GR>T', m)
        return False
    if green[0] and m.type == 'control_change':
        if m.channel == CH_K3 and m.control == VOL_C_CC:
            to_traktor.send(m.copy(channel=CH_GREEN))
            log_msg('GR>T', m)
        return False
    if green[0] and isnote and m.note != SHIFT_NOTE and down:
        n2 = {CUE_C_BTN: CUE_C_NOTE, CLOCK_BTN: CLOCK_SYNC_NOTE}.get(m.note)
        if m.note == CLOCK_BTN:
            flash_to[0] = time.time() + FLASH
        green_held[m.note] = n2
        force.add(m.note)
        if n2 is not None:
            to_traktor.send(m.copy(channel=CH_GREEN, note=n2))
            log_msg('GR>T', m)
        return False  # (releasing something pressed BEFORE entering green goes the normal way)
    if m.type == 'control_change' and m.channel == CH_K3 and m.control in BLUE_CC and blue[0]:
        to_traktor.send(m.copy(channel=CH_BLUE))
        log_msg('BL>T', m)
        return False
    if isnote and m.note in BLUE_NOTES:
        if down:
            routed[m.note] = CH_BLUE if blue[0] else CH_K3
        ch = (
            routed.get(m.note, CH_BLUE if blue[0] else CH_K3)
            if down
            else routed.pop(m.note, CH_BLUE if blue[0] else CH_K3)
        )
        if ch == CH_BLUE:
            if m.note < 36:  # row 2: switch the unit's effects off / bring them back (done by the helper)
                if down:
                    unit_toggle(m.note - 32)
                log_msg('BLx', m)
                return False
            if m.note < 40:  # row 1: change bank (done by the helper)
                if down:
                    load_bank(m.note - BANK_ROW, bank[m.note - BANK_ROW] + (-1 if shift_held[0] else 1))
                log_msg('BLx', m)
                return False
            to_traktor.send(m.copy(channel=CH_BLUE))
            log_msg('BL>T', m)
            return False
    # push a bottom encoder: single push = load as stems (note 13/14), double push = load normal (note 96/97)
    if isnote and m.note in LOAD_PUSH and not (m.note == 13 and shift_held[0] and m.note not in load_pend):
        if down:
            if m.note in load_pend:
                del load_pend[m.note]
                n2 = LOAD_PUSH[m.note]
                tx(mido.Message('note_on', channel=CH_K3, note=n2, velocity=127))
                tx(mido.Message('note_off', channel=CH_K3, note=n2, velocity=0))
            else:
                load_pend[m.note] = time.time() + LOAD_DBL
            load_up.add(m.note)
            return False
        if m.note in load_up:
            load_up.discard(m.note)
            return False
    if isnote and m.note in SEL_PUSH:
        d = SEL_PUSH[m.note]
        if down and shift_held[0] and not selmode[d]:
            selmode[d] = True
            swallow.add(m.note)
            log_msg('SEL open', m)
            return False
        if down and selmode[d]:
            selmode[d] = False
            log_msg('SEL choose', m)  # goes to Traktor: filter to centre = starts at 0
        elif not down and m.note in swallow:
            swallow.discard(m.note)
            return False
    if m.type == 'control_change' and m.channel == CH_K3 and m.control in MOVE_CC and shift_held[0]:
        base = MOVE_CC[m.control] + (1 if m.value < 64 else 0)  # 01 = forward, 7F = back
        tx(mido.Message('note_on', channel=CH_K3, note=base, velocity=127))
        tx(mido.Message('note_off', channel=CH_K3, note=base, velocity=0))
        return False
    if m.type == 'control_change' and m.channel == CH_K3 and m.control in FILT_CC and selmode[FILT_CC[m.control]]:
        if shift_held[0]:
            tx(m)
        else:
            tx(mido.Message('note_on', channel=CH_K3, note=SHIFT_NOTE, velocity=127))
            tx(m)
            tx(mido.Message('note_off', channel=CH_K3, note=SHIFT_NOTE, velocity=0))
        return False
    if m.type in ('note_on', 'note_off') and m.note in OWNED:
        force.add(btn_of(m.note))
    if m.type == 'control_change' and m.channel == CH_K3:
        if m.control in fxflag:
            fxflag[m.control] = m.value > 0
        if m.control in knobflag:
            knobflag[m.control] = m.value < 120
        if m.control in FILT_CC and not shift_held[0]:
            filtflag[FILT_CC[m.control]] = True  # SHIFT + turn = choose Mixer FX
    if m.type == 'note_on' and m.channel == CH_K3 and m.velocity and m.note in FILT_PUSH:
        filtflag[FILT_PUSH[m.note]] = False
    if m.type == 'note_on' and m.channel == CH_K3 and m.velocity and m.note in (RESET[0], RESET[1]):
        d = 0 if m.note == RESET[0] else 1
        for cc in fxflag:
            if FADER_DECK[cc] == d:
                fxflag[cc] = False
        for cc in knobflag:
            if KNOB_DECK[cc] == d:
                knobflag[cc] = False
        filtflag[d] = False
    return True


# Ports: set by main(); the functions above use them.
to_traktor = None  # virtual port 'Xone K3 Traktor' (helper -> Traktor)
k3_in = k3_out = None  # the K3 itself (None while it is unplugged)


def main():
    """Open the virtual port and run until stopped: K3 <-> Traktor, LED painting, reconnects."""
    global to_traktor, k3_in, k3_out
    to_traktor = mido.open_output(VIRT, virtual=True)
    from_traktor = mido.open_input(VIRT, virtual=True)
    with contextlib.suppress(Exception):
        from_traktor._rt.ignore_types(False, True, True)  # sysex yes, timing (F8 clock) and active sensing no
    log.write(f'# start {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
    last_chk = 0.0
    probe = {'sent': 0.0, 'ok': True}

    def traktor_pid():
        """Return the process id of Traktor Pro 4, or None if it is not running."""
        r = subprocess.run(
            ['pgrep', '-f', 'Contents/MacOS/Traktor Pro 4$'], capture_output=True, text=True, check=False
        ).stdout.split()
        return r[0] if r else None

    tk = {'pid': traktor_pid(), 'chk': 0.0, 'load_at': None}  # nothing changes when the helper itself starts
    while True:
        # every 10 s resend the layer 0 colour of encoder 1 (Controller Editor message, changes nothing);
        # the K3 always answers it. No answer within the next round -> the ports are dead -> reconnect.
        if k3_in is not None and time.time() - probe['sent'] > 10:
            if not probe['ok']:
                log.write('# K3 does not answer, reconnecting\n')
                try:
                    k3_in.close()
                    k3_out.close()
                except Exception:
                    pass
                k3_in = k3_out = None
                probe['ok'] = True
                time.sleep(1)
                continue
            color.pop((0x1E, 0), None)
            set_color(k3_out, 0x34, 0, RED)
            probe['sent'] = time.time()
            probe['ok'] = False
        # Traktor just opened -> 10 s later load the techno bank into the 4 units
        if time.time() - tk['chk'] > 3:
            tk['chk'] = time.time()
            pid = traktor_pid()
            if pid and pid != tk['pid']:
                log.write(f'# Traktor opened (pid {pid}), techno bank in 10 s\n')
                tk['load_at'] = time.time() + 10
            tk['pid'] = pid
        if tk['load_at'] and time.time() > tk['load_at']:
            tk['load_at'] = None
            for c in range(4):
                load_bank(c, 0)
        # if the K3 is unplugged and plugged back, CoreMIDI does not always raise an error
        # -> check every 2 s that it is still listed
        if k3_in is not None and time.time() - last_chk > 2:
            last_chk = time.time()
            names = out_names()
            if names and REAL not in names:
                log.write('# K3 is gone\n')
                k3_in = k3_out = None
                while REAL not in out_names():
                    time.sleep(1)
                time.sleep(2)
        if k3_in is None:
            try:
                k3_in, k3_out = mido.open_input(REAL), mido.open_output(REAL)
                with contextlib.suppress(Exception):
                    k3_in._rt.ignore_types(False, True, True)
                shown.clear()
                last.clear()
                log.write('# K3 connected\n')
                setup_colors(k3_out)
            except Exception:
                time.sleep(1)
                continue
        for n_, t_ in list(load_pend.items()):  # no second push in time -> load as stems
            if time.time() > t_:
                del load_pend[n_]
                tx(mido.Message('note_on', channel=CH_K3, note=n_, velocity=127))
                tx(mido.Message('note_off', channel=CH_K3, note=n_, velocity=0))
        try:
            force = set()
            for m in k3_in.iter_pending():
                if m.type in REALTIME:
                    continue
                if m.type == 'sysex':
                    if len(m.data) > 5 and m.data[5] == 0x04:
                        probe['ok'] = True
                    continue
                if from_k3(m, force):
                    to_traktor.send(m)
                    log_msg('K3>T', m)
                else:
                    log_msg('K3x', m)
            for m in from_traktor.iter_pending():
                if m.type in REALTIME:
                    continue
                ch = getattr(m, 'channel', None)
                if ch == CH_PRIV:
                    priv(m)
                    log_msg('Tpriv', m)
                    continue
                if ch == CH_GREEN:  # Deck C cue LED and MIDI Clock
                    if m.type in ('note_on', 'note_off') and m.note in green_on:
                        green_on[m.note] = m.type == 'note_on' and m.velocity > 0
                        save_json(GREEN_STATE, green_on)
                    log_msg('Tgreen', m)
                    continue
                if ch == CH_BLUE:  # blue layer LEDs
                    if m.type in ('note_on', 'note_off'):
                        blue_on[m.note] = m.type == 'note_on' and m.velocity > 0
                        save_json(BLUE_STATE, blue_on)
                    log_msg('Tblue', m)
                    continue
                if m.type in ('note_on', 'note_off') and ch == CH_K3 and red_btn(m.note) is not None:
                    red_cache[red_btn(m.note)] = m
                    if blue[0] or green[0] or red_btn(m.note) in RGB2:
                        log_msg('Tkeep', m)
                        continue
                if m.type in ('note_on', 'note_off') and ch == CH_K3 and m.note in LOOP_LED.values():
                    d = 0 if m.note == LOOP_LED[0] else 1
                    loop_on[d] = m.type == 'note_on' and m.velocity > 0
                    log_msg('Tloop', m)
                    continue
                if m.type in ('note_on', 'note_off') and ch == CH_K3 and m.note in ROW3:
                    row3_on[m.note] = m.type == 'note_on' and m.velocity > 0
                    log_msg('Trow3', m)
                    continue
                if m.type in ('note_on', 'note_off') and ch == CH_K3 and m.note in ACAP_BTN.values():
                    d = 0 if m.note == ACAP_BTN[0] else 1
                    acap_on[d] = m.type == 'note_on' and m.velocity > 0
                    log_msg('Tacap', m)
                    continue
                if m.type in ('note_on', 'note_off') and ch == CH_K3 and m.note in OWNED:
                    continue
                if green[0]:
                    log_msg('Tgreenx', m)
                    continue
                k3_out.send(m)
                log_msg('T>K3', m)
            now_ = time.time()
            slow = now_ - tick[0] > 0.01  # paint / check files every 10 ms (every 1 ms cost ~6% CPU)
            if slow:
                tick[0] = now_
            if slow and os.path.exists('inject.txt'):
                with open('inject.txt') as f:
                    lines = f.read().splitlines()
                os.remove('inject.txt')
                for raw in lines:
                    ln = raw.strip()
                    if not ln:
                        continue
                    if ln.startswith('K3 '):
                        m = mido.Message.from_hex(ln[3:])
                        k3_out.send(m)
                        log_msg('INJ>K3', m)
                    elif ln.startswith('T '):
                        m = mido.Message.from_hex(ln[2:])
                        priv(m)
                        log_msg('INJ>Tpriv', m)
                    elif ln.startswith('sleep '):
                        time.sleep(float(ln[6:]))
                    else:
                        m = mido.Message.from_hex(ln)
                        if from_k3(m, force):
                            to_traktor.send(m)
                            log_msg('INJ>T', m)
                        else:
                            log_msg('INJx', m)
                log.write(
                    f'# state {state} fx={fxflag} knob={knobflag} filt={filtflag} pend A={pending(0)} B={pending(1)}\n'
                )
            if (slow or force) and not os.path.exists('pause'):
                push(k3_out, force)
        except Exception as e:
            log.write(f'# K3 disconnected {e}\n')
            k3_in = k3_out = None
            continue
        rotate_log()
        time.sleep(0.002)  # 2 ms; the extra ~1 ms of latency is not noticeable


if __name__ == '__main__':
    main()
