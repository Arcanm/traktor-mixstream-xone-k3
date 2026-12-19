"""Builds Xone-K3-vN.tsi: one Generic MIDI device of its own (it does not touch the Mixstream device).

Every entry is cloned from Traktor factory templates and then retargeted. Put these templates (they belong to
Native Instruments and other makers, so they are not included) in one folder:
  DDJ-FLX4 factory .tsi (first argument), 'DDJ-T1 - Traktor Pro.tsi', and the factory templates saved as
  dj2go2.tsi (Numark DJ2GO2), f17.tsi (Kontrol S-series), f8.tsi and f9.tsi (see the donor keys below).
The device's ports are 'Xone K3 Traktor', the virtual port of k3_helper.py (set K3PORT to change it).
Usage: python3 build_k3.py <DDJ-FLX4.tsi> <output.tsi> <version>"""
import sys, struct, base64
sys.path.insert(0, sys.path[0])
from tsitools import tlv, mk, s16, u16, blob_of, devices, entries

FLX4, OUT, VER = sys.argv[1], sys.argv[2], sys.argv[3]
import os; PORT = os.environ.get('K3PORT', 'Xone K3 Traktor')   # everything goes through k3_helper.py
CH = 15
NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def note(n, ch=CH): return 'Ch%02d.Note.%s%d' % (ch, NOTES[n % 12], n // 12 - 1)
def cc(n, ch=CH): return 'Ch%02d.CC.%03d' % (ch, n)

devs = devices(blob_of(FLX4))
donors = {}
for di, (nm, dd) in enumerate(devs):
    for k, e in enumerate(entries(dd)):
        donors[(di, k)] = (e['mt'], e['cmd'], e['head'], e['tail'])
import os
T1 = os.path.join(os.path.dirname(FLX4), 'DDJ-T1 - Traktor Pro.tsi')   # factory template (made by NI)
for di, (nm, dd) in enumerate(devices(blob_of(T1))):
    for k, e in enumerate(entries(dd)):
        donors[('t1', di, k)] = (e['mt'], e['cmd'], e['head'], e['tail'])
for key, fn in (('dj2', 'dj2go2.tsi'), ('f17', 'f17.tsi'), ('f8', 'f8.tsi'), ('f9', 'f9.tsi')):
    for di, (nm, dd) in enumerate(devices(blob_of(os.path.join(os.path.dirname(FLX4), fn)))):
        for k, e in enumerate(entries(dd)):
            donors[(key, di, k)] = (e['mt'], e['cmd'], e['head'], e['tail'])

entries_out = []
def add(donor, name, comment, cmd=None, target=None, value=None, cond=None, cond2=None, invert=None, interaction=None, h=None, t=None):
    mt, dcmd, head, tail = donors[donor]
    head = head[:]; tail = tail[:]
    if target is not None: head[3] = target
    if value is not None: head[11] = value
    if invert is not None: head[5] = invert
    if interaction is not None: head[2] = interaction
    if cond is not None: tail[0], tail[1], tail[2] = cond[0], 0, cond[1]
    if cond2 is not None: tail[3], tail[4], tail[5] = cond2[0], 0, cond2[1]
    for i, v in (h or {}).items(): head[i] = v
    for i, v in (t or {}).items(): tail[i] = v
    entries_out.append((name, mt, cmd if cmd is not None else dcmd, head, tail, comment))

# Donors (factory DDJ-FLX4)
FADER  = (5, 25)   # Channel Fader: direct, soft takeover
TOGGLE = (5, 17)   # HP Cue: toggle button
LEDOUT = (0, 201)  # stem mute LED (output)
SETMOD = (0, 49)   # sets a modifier to a value (direct)
MODLED = (3, 32)   # LED from a modifier value

SETMUTE = (0, 186)  # Stems Reset: sets a stem's mute to a value (direct)

# Traktor modifiers are GLOBAL. The Mixstream mapping uses M1, M4, M5, M7.
ACAP = {0: 2553, 1: 2555}   # M6 / M8: acapella state of Deck A / Deck B (0 normal, 1 acapella, 2 instrumental)
DRUMS, BASS, MELODY, VOCALS = 0, 1, 2, 3
SLOT_VOL, SLOT_MUTE = 251, 259
def slot(deck, s): return deck * 4 + s
# Each K3 button has 3 notes = 3 colours (note, +36, +72). Only the first one is used here;
# the colours are painted by k3_helper.py.
RED, AMBER, GREEN = 0, 36, 72
NAMES = {DRUMS: 'Drums', BASS: 'Bass', MELODY: 'Melody', VOCALS: 'Vocals'}
COLOR = {DRUMS: RED, BASS: RED, MELODY: RED, VOCALS: RED}
CNAME = {RED: '1', AMBER: '2', GREEN: '3'}
POT = {1: 4, 2: 8, 3: 12}      # knob CC of row r, column 0
BTN = {1: 48, 2: 44, 3: 40}    # button note of row r, column 0
NOCOND = (0, 0)

# Columns 1-2 = Deck A, 3-4 = Deck B (same order on both sides)
#   row 1: drums | bass    row 2: melody (other) | vocals    row 3: acapella | instrumental
for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
    c0 = 2 * d
    for r, col, st in ((1, 0, DRUMS), (1, 1, BASS), (2, 0, MELODY), (2, 1, VOCALS)):
        cc_n, nt = POT[r] + c0 + col, BTN[r] + c0 + col
        add(FADER, cc(cc_n), '%s: %s volume' % (dn, NAMES[st]), cmd=SLOT_VOL, target=slot(d, st), cond=NOCOND)
        add(TOGGLE, note(nt), '%s: mute/unmute %s' % (dn, NAMES[st]), cmd=SLOT_MUTE, target=slot(d, st), cond=NOCOND)
        add(LEDOUT, note(nt + COLOR[st]), '%s: light %s = %s playing' % (dn, CNAME[COLOR[st]], NAMES[st]), cmd=SLOT_MUTE, target=slot(d, st), cond=NOCOND, invert=1)
    # Row 3, column 1: acapella (knob fades everything but the vocals, button mutes everything but the vocals)
    cc_n, nt, M = POT[3] + c0, BTN[3] + c0, ACAP[d]
    for st in (DRUMS, BASS, MELODY):
        add(FADER, cc(cc_n), '%s: acapella, fade %s' % (dn, NAMES[st]), cmd=SLOT_VOL, target=slot(d, st), cond=NOCOND)
        add(SETMUTE, cc(cc_n), '%s: acapella knob, unmute %s when moved' % (dn, NAMES[st]), cmd=SLOT_MUTE, target=slot(d, st), value=0, cond=NOCOND)
    add(SETMOD, cc(cc_n), '%s: acapella knob, acapella off' % dn, cmd=M, value=0, cond=NOCOND)
    # absolute buttons. M = 0 normal, 1 acapella, 2 instrumental (switching one on switches the other off)
    ALL = (DRUMS, BASS, MELODY, VOCALS)
    def stems_to(nt, label, cut, mval, conds):
        for mc in conds:
            for st in ALL:
                add(SETMUTE, note(nt), '%s: %s, %s %s' % (dn, label, 'mute' if st in cut else 'unmute', NAMES[st]),
                    cmd=SLOT_MUTE, target=slot(d, st), value=1 if st in cut else 0, cond=(M, mc))
            add(SETMOD, note(nt), '%s: %s (state)' % (dn, label), cmd=M, value=mval, cond=(M, mc))
    stems_to(nt, 'acapella ON', (DRUMS, BASS, MELODY), 1, (0, 2))
    stems_to(nt, 'acapella OFF', (), 0, (1,))
    # Row 3, column 2: instrumental (knob = vocal volume, button = instrumental only)
    cc_n, nt = POT[3] + c0 + 1, BTN[3] + c0 + 1
    add(FADER, cc(cc_n), '%s: instrumental, fade Vocals' % dn, cmd=SLOT_VOL, target=slot(d, VOCALS), cond=NOCOND)
    add(SETMUTE, cc(cc_n), '%s: instrumental knob, unmute Vocals when moved' % dn, cmd=SLOT_MUTE, target=slot(d, VOCALS), value=0, cond=NOCOND)
    add(SETMOD, cc(cc_n), '%s: instrumental knob, instrumental off' % dn, cmd=M, value=0, cond=(M, 2))
    stems_to(nt, 'instrumental ON', (VOCALS,), 2, (0, 1))
    stems_to(nt, 'instrumental OFF', (), 0, (2,))

# --- Top encoders: 1 = filter A, 2 = loop A, 3 = loop B, 4 = filter B
ENC_LOOP  = ('t1', 0, 190)  # DDJ-T1: Loop Size relative
LOOP_SET  = ('t1', 0, 194)  # DDJ-T1: Auto Loop (Loop Set)
ENC_FLOAT = ('t1', 0, 198)  # DDJ-T1: relative knob (float)
LOOP_LED  = (3, 11)         # FLX4: Looping Active (output)
FX_RESET  = (5, 46)         # FLX4: Mixer FX Reset
FX_ON     = (5, 42)         # FLX4: Mixer FX On
FX_ON_LED = (5, 23)         # FLX4: Mixer FX On (output)
LOOP_SIZE, LOOP_ACT, FILTER_ON, FILTER = 2196, 202, 319, 320
SHIFT = 2548   # M1: the same Shift as the Mixstream mapping
MIXFX_SEL = 349   # Mixer FX Selector (FLX4: SHIFT + CFX)
add((5, 28), note(15), 'K3 SHIFT', cmd=SHIFT)
for d, dn, cf, cl in ((0, 'Deck A', 0, 1), (1, 'Deck B', 3, 2)):
    add(ENC_FLOAT, cc(cf), '%s: filter (turn)' % dn, cmd=FILTER, target=d, cond=(SHIFT, 0))
    add(FX_ON, cc(cf), '%s: filter on when turned' % dn, cmd=FILTER_ON, target=d, cond=(SHIFT, 0))
    # SHIFT + turn = choose the channel Mixer FX (Filter, Reverb, Dual Delay, Noise, Time Gater)
    add(ENC_LOOP, cc(cf), '%s: SHIFT, choose Mixer FX' % dn, cmd=MIXFX_SEL, target=d, cond=(SHIFT, 1), t={9: 4})
    add(FX_RESET, note(52 + cf), '%s: filter to centre (push)' % dn, cmd=FILTER, target=d, cond=NOCOND)
    add(FX_ON_LED, note(52 + cf), '%s: red light = filter on' % dn, cmd=FILTER_ON, target=d, cond=NOCOND)
    add(ENC_LOOP, cc(cl), '%s: loop size (turn)' % dn, cmd=LOOP_SIZE, target=d, cond=(SHIFT, 0))
    # SHIFT + turn the loop encoder = move 4 beats (moves the loop if one is on). Traktor Move, sensitivity 5.0
    add(('dj2', 0, 10), cc(cl), '%s: SHIFT, beatjump mode' % dn, target=d, value=0, cond=(SHIFT, 1))
    add(('dj2', 0, 9), cc(cl), '%s: SHIFT, size 4 beats' % dn, target=d, value=8, cond=(SHIFT, 1))
    add(('dj2', 0, 8), cc(cl), '%s: SHIFT + turn = move 4 beats' % dn, target=d, cond=(SHIFT, 1), h={7: 1084227584})
    add(LOOP_SET, note(52 + cl), '%s: loop (push)' % dn, target=d, cond=NOCOND)
    add(LOOP_LED, note(52 + cl), '%s: green light = loop on' % dn, cmd=LOOP_ACT, target=d, cond=NOCOND)

# --- Faders = effect amount (dry/wet). 4 FX units:
#     fader 1 = unit 1 and fader 2 = unit 3 (Deck A); fader 3 = unit 4 and fader 4 = unit 2 (Deck B)
DRYWET = ('t1', 0, 0)       # DDJ-T1: FX Dry/Wet (direct, soft takeover)
ASSIGN = {0: 321, 1: 322, 2: 338, 3: 339}   # Mixer: FX Unit N On (assign the unit to the deck)
UNIT_ON, FX_BTN1, DRYWET_CMD = 369, 370, 365
for fcc, unit, d, dn in ((16, 0, 0, 'Deck A'), (17, 2, 0, 'Deck A'), (18, 3, 1, 'Deck B'), (19, 1, 1, 'Deck B')):
    add(DRYWET, cc(fcc), 'Fader %d: FX unit %d amount (%s)' % (fcc - 15, unit + 1, dn), cmd=DRYWET_CMD, target=unit, cond=NOCOND)
    add(FX_ON, cc(fcc), 'Fader %d: FX unit %d on' % (fcc - 15, unit + 1), cmd=UNIT_ON, target=unit, value=1, cond=NOCOND, interaction=2)
    # the fader does NOT switch effect 1 on or off; it only gives volume (dry/wet) to what is on
    add(FX_ON, cc(fcc), 'Fader %d: FX unit %d assigned to %s' % (fcc - 15, unit + 1, dn), cmd=ASSIGN[unit], target=d, value=1, cond=NOCOND)

# --- Matrix (per deck: columns 1-2 = A, 3-4 = B)
#     row 1: beatjump -4 | +4    row 2: -32 | +32    row 3: play/sync (below)
#     row 4 mirrored: reset A | FX destination A | FX destination B | reset B
BJ = ('f17', 0, 80)          # factory S-series: Beatjump (value 9 = 4 beats, 11 = 16 beats, 12 = 32 beats, negative = back)
def neg(v): return v & 0xffffffff
DEST = {0: 2549, 1: 2550}    # M2 / M3: FX destination (0 whole track, 1 drums, 2 bass, 3 melody, 4 vocals)
DEST_NAMES = ('whole track', 'Drums', 'Bass', 'Melody', 'Vocals')
DEST_SLOT = {1: DRUMS, 2: BASS, 3: MELODY, 4: VOCALS}
SLOT_FX = 239
DECK_UNITS = {0: (0, 2), 1: (3, 1)}
for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
    c0 = 2 * d
    add(BJ, note(36 + c0), '%s: beatjump -4' % dn, target=d, value=neg(-9), cond=NOCOND)
    add(BJ, note(37 + c0), '%s: beatjump +4' % dn, target=d, value=9, cond=NOCOND)
    add(BJ, note(32 + c0), '%s: beatjump -32' % dn, target=d, value=neg(-12), cond=NOCOND)
    add(BJ, note(33 + c0), '%s: beatjump +32' % dn, target=d, value=12, cond=NOCOND)
    # notes k3_helper.py can send for each click of SHIFT + loop encoder (110/111 A, 112/113 B; unused now)
    add(BJ, note(110 + c0), '%s: SHIFT + loop encoder, move -4' % dn, target=d, value=neg(-9), cond=NOCOND)
    add(BJ, note(111 + c0), '%s: SHIFT + loop encoder, move +4' % dn, target=d, value=9, cond=NOCOND)
    # Reset: all stems play, acapella off, filter centred and off, the deck's effects off, destination = whole track
    rn = note(24 if d == 0 else 27)
    for st in (DRUMS, BASS, MELODY, VOCALS):
        add(SETMUTE, rn, '%s: reset, unmute %s' % (dn, NAMES[st]), cmd=SLOT_MUTE, target=slot(d, st), value=0, cond=NOCOND)
        add(FX_RESET, rn, '%s: reset, %s volume to max' % (dn, NAMES[st]), cmd=SLOT_VOL, target=slot(d, st), value=0x3F800000, cond=NOCOND)
        add(SETMUTE, rn, '%s: reset, effect on %s' % (dn, NAMES[st]), cmd=SLOT_FX, target=slot(d, st), value=1, cond=NOCOND)
    add(SETMOD, rn, '%s: reset, acapella off' % dn, cmd=ACAP[d], value=0, cond=NOCOND)
    add(SETMOD, rn, '%s: reset, destination = whole track' % dn, cmd=DEST[d], value=0, cond=NOCOND)
    add(FX_RESET, rn, '%s: reset, filter to centre' % dn, cmd=FILTER, target=d, cond=NOCOND)
    add(FX_ON, rn, '%s: reset, filter off' % dn, cmd=FILTER_ON, target=d, value=0, cond=NOCOND)
    for unit in DECK_UNITS[d]:
        add(FX_ON, rn, '%s: reset, FX unit %d off' % (dn, unit + 1), cmd=UNIT_ON, target=unit, value=0, cond=NOCOND)
        add(FX_RESET, rn, '%s: reset, FX unit %d dry/wet to zero' % (dn, unit + 1), cmd=DRYWET_CMD, target=unit, cond=NOCOND)
        for k, bc in enumerate((370, 371, 372)):   # FX Unit Button 1-3
            add(FX_ON, rn, '%s: reset, FX unit %d effect %d off' % (dn, unit + 1, k + 1), cmd=bc, target=unit, value=0, cond=NOCOND)
    # FX destination: each press goes to the next one
    dnote, M = note(25 if d == 0 else 26), DEST[d]
    for v in range(5):
        w = (v + 1) % 5
        for st in (DRUMS, BASS, MELODY, VOCALS):
            on = 1 if (w == 0 or DEST_SLOT[w] == st) else 0
            add(SETMUTE, dnote, '%s: destination %s, FX on %s %s' % (dn, DEST_NAMES[w], NAMES[st], 'on' if on else 'off'), cmd=SLOT_FX, target=slot(d, st), value=on, cond=(M, v))
        add(SETMOD, dnote, '%s: destination = %s' % (dn, DEST_NAMES[w]), cmd=M, value=w, cond=(M, v))

# --- Bottom encoders = browser: left = folders, right = tracks
#     push left = load to Deck A, push right = load to Deck B, SHIFT + push left = open/close folder
LOAD = (5, 1)                # FLX4: Load Selected (Deck A)
add((5, 48), cc(20), 'Browser: folders (turn)', cond=(SHIFT, 0))
add((5, 49), note(13), 'Browser: SHIFT + push = open/close folder', value=2, cond=(SHIFT, 1))
# single push = Load Selected (load as stems) 3087; double push = the helper sends note 96/97 = load as track 3086
LOAD_STEMS, LOAD_TRACK = 3087, 3086
add(LOAD, note(13), 'Browser: load as STEMS to Deck A (single push)', cmd=LOAD_STEMS, target=0, cond=(SHIFT, 0))
add(LOAD, note(96), 'Browser: load NORMAL to Deck A (double push, sent by the helper)', cmd=LOAD_TRACK, target=0, cond=NOCOND)
add((5, 0), cc(21), 'Browser: tracks (turn)', cond=(SHIFT, 0))
# SHIFT + turn the bottom encoders = waveform zoom (left Deck A, right Deck B)
WAVE_ZOOM = 4162   # Track Deck > Waveform Zoom Adjust
add(ENC_FLOAT, cc(20), 'Deck A: SHIFT, waveform zoom (turn)', cmd=WAVE_ZOOM, target=0, cond=(SHIFT, 1))
add(ENC_FLOAT, cc(21), 'Deck B: SHIFT, waveform zoom (turn)', cmd=WAVE_ZOOM, target=1, cond=(SHIFT, 1))
# test variants in case the relative one did not work (CC/notes the K3 never sends)
FOCUS = 0xFFFFFFFF
add(ENC_FLOAT, cc(116), 'TEST zoom relative, focused deck', cmd=WAVE_ZOOM, target=FOCUS, cond=NOCOND)
add(FADER, cc(117), 'TEST zoom direct, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND)
add(FADER, cc(118), 'TEST zoom direct, focused deck', cmd=WAVE_ZOOM, target=FOCUS, cond=NOCOND)
add(FADER, note(119), 'TEST zoom inc, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND, h={1: 0, 2: 6})
add(FADER, note(120), 'TEST zoom dec, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND, h={1: 0, 2: 5})
add(ENC_FLOAT, cc(121), 'TEST zoom relative, Deck B', cmd=WAVE_ZOOM, target=1, cond=NOCOND)
add(LOAD, note(14), 'Browser: load as STEMS to Deck B (single push)', cmd=LOAD_STEMS, target=1, cond=NOCOND)
add(LOAD, note(97), 'Browser: load NORMAL to Deck B (double push, sent by the helper)', cmd=LOAD_TRACK, target=1, cond=NOCOND)

# --- Matrix row 3: play A | sync A | sync B | play B (mirrored)
#     k3_helper.py paints the LEDs (play green, sync blue; dim off, bright on)
PLAY, PLAY_LED, SYNC, SYNC_LED = (3, 0), (3, 1), (3, 8), (3, 33)
for d, dn, pn, sn in ((0, 'Deck A', 28, 29), (1, 'Deck B', 31, 30)):   # play A | sync A | sync B | play B
    add(PLAY, note(pn), '%s: play/pause' % dn, target=d, cond=NOCOND)
    add(PLAY_LED, note(pn), '%s: play light' % dn, target=d, cond=NOCOND)
    add(SYNC, note(sn), '%s: sync' % dn, target=d, cond=NOCOND)
    add(SYNC_LED, note(sn), '%s: sync light' % dn, target=d, cond=NOCOND)

# === BLUE LAYER (FX) =====================================================================
# k3_helper.py handles the LAYER button: in the blue layer it forwards knobs (CC 4-15), top buttons (40-51)
# and matrix rows 1-2 (32-39) on CHANNEL 14 instead of 15. Traktor has no free modifiers left.
B = 14
U = (0, 2, 3, 1)             # columns = units 1, 3, 4, 2 (like the faders; 1 and 3 on Deck A, 4 and 2 on Deck B)
FX_KNOB, FX_BTN, UNIT_ON_C, FX_SEL1 = 366, 370, 369, 362
LOOPROLL, FLUX = 2317, 2350
for c, u in enumerate(U):
    un = 'unit %d' % (u + 1)
    for s_, r in enumerate((1, 2, 3)):
        add(FADER, cc(POT[r] + c, B), 'BLUE %s: effect %d amount' % (un, s_ + 1), cmd=FX_KNOB + s_, target=u, cond=NOCOND)
        add(TOGGLE, note(BTN[r] + c, B), 'BLUE %s: effect %d on/off' % (un, s_ + 1), cmd=FX_BTN + s_, target=u, cond=NOCOND)
        add(FX_ON_LED, note(BTN[r] + c, B), 'BLUE %s: effect %d light' % (un, s_ + 1), cmd=FX_BTN + s_, target=u, cond=NOCOND)
    # matrix row 1: next effect in slot 1 (the helper replaces this with banks)
    add(('f8', 2, 10), note(36 + c, B), 'BLUE %s: next effect (slot 1)' % un, cmd=FX_SEL1, target=u, cond=NOCOND, cond2=(0, 0), h={2: 6})
    # matrix row 2: unit effects off/back -> done by k3_helper.py (no entries here)
    # matrix row 3: play/sync as in the red layer (Traktor's Unit On only works in Single mode)

# === GREEN LAYER (Deck C, e.g. a drum machine on Live Input) =====================================
# k3_helper.py sends on CHANNEL 13, only in the green layer: fader 1 (volume), note 24 (Deck C cue)
# and note 125 = MIDI Clock SYNC. Since v24 there is no clock start/stop.
# Donors: factory DDJ-T1 (NI), Mixer.C.Vol (cmd 102) and Mixer.C.Cue (cmd 119), both on Deck C (2).
if int(VER) >= 23:
    G, DECK_C = 13, 2
    VOL_C, CUE_C, CUE_C_LED = ('t1', 0, 269), ('t1', 0, 211), ('t1', 0, 229)
    assert donors[VOL_C][1] == 102 and donors[CUE_C][1] == donors[CUE_C_LED][1] == 119
    add(VOL_C, cc(16, G), 'GREEN Deck C: channel volume (fader 1)', target=DECK_C, cond=NOCOND, h={6: 1})   # head[6] = soft takeover
    add(CUE_C, note(24, G), 'GREEN Deck C: headphone cue', target=DECK_C, cond=NOCOND)
    add(CUE_C_LED, note(24, G), 'GREEN Deck C: cue light', target=DECK_C, cond=NOCOND)
    # command numbers (cmdr KnownCommands.cs): Clock Send 2468 (on/off), Clock Trigger MIDI Sync 2473 (trigger), both global
    CLOCK_SEND, CLOCK_SYNC = 2468, 2473
    if int(VER) == 23: add(CUE_C, note(25, G), 'GREEN MIDI Clock: start/stop (Clock Send)', cmd=CLOCK_SEND, target=0, cond=NOCOND)
    if int(VER) == 23: add(CUE_C_LED, note(25, G), 'GREEN MIDI Clock: light', cmd=CLOCK_SEND, target=0, cond=NOCOND)
    add(CUE_C, note(125, G), 'GREEN %sMIDI Clock: resync (Clock Trigger MIDI Sync)' % ('SHIFT + ' if int(VER) == 23 else ''), cmd=CLOCK_SYNC, target=0, cond=NOCOND, interaction=0)

# === pick ANY effect in any slot (for the banks on matrix row 1, sent by k3_helper.py) ===
#   channel 1 + unit*3 + slot (Ch01-Ch12), note = Traktor effect number (Effect 1/2/3 Selector, direct)
SEL_DIRECT = (0, 81)          # FLX4: Effect 1 Selector direct (value = effect)
N_FX = int(os.environ.get('K3NFX', '60'))
for u in range(4):
    for s_ in range(3):
        for v in range(N_FX):
            add(SEL_DIRECT, note(v, 1 + u * 3 + s_), 'Unit %d slot %d: effect #%d' % (u + 1, s_ + 1, v), cmd=362 + s_, target=u, value=v, cond=NOCOND)

# --- TESTS (notes 100+ the K3 never sends; only injected through the helper)
if os.environ.get('K3TEST'):
    add(FX_ON, note(100), 'T A fx_on direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(SETMUTE, note(101), 'T B setmute direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(SETMOD, note(102), 'T C setmod direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(TOGGLE, note(103), 'T D toggle', cmd=370, target=0, cond=NOCOND)
    add(FX_ON, note(104), 'T E hold', cmd=370, target=0, value=1, cond=NOCOND, interaction=2)
    add(SETMUTE, note(105), 'T F drywet setmute 0', cmd=365, target=0, value=0, cond=NOCOND)
    add(FX_RESET, note(106), 'T G drywet reset', cmd=365, target=0, cond=NOCOND)
    add(FX_ON, note(107), 'T H fx_on direct 1', cmd=370, target=0, value=1, cond=NOCOND)
    add(SETMUTE, note(108), 'T I unit on setmute 0', cmd=369, target=0, value=0, cond=NOCOND)

# --- Steady lights: beatjump buttons always lit in the deck colour
#     (destination modifier in range 0..7 = always true)
for d, dn, notes in ((0, 'Deck A', (36, 37, 32, 33)), (1, 'Deck B', (38, 39, 34, 35))):
    for n in notes:
        add(MODLED, note(n), '%s: steady light in deck colour' % dn, cmd=DEST[d], cond=NOCOND, t={7: 0, 9: 7, 10: 0})

# --- The K3 ignores a repeated value on the same note (it keeps the last value, including its own button's = 127).
#     That is why every light turns on with 126 and off with 0.
# --- State for k3_helper.py (channel 16, never reaches the K3): base 0 = Deck A, 32 = Deck B
#     +0..3 stem muted, +4..7 stem volume, +8 filter on, +9 FX destination (0..4), +10/+11 FX unit dry/wet, +12 filter value
FLOAT_OUT = (0, 80)
ONE = 0x3F800000
for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
    b = 32 * d
    for st in (DRUMS, BASS, MELODY, VOCALS):
        add(LEDOUT, note(b + st, 16), 'status %s: %s muted' % (dn, NAMES[st]), cmd=SLOT_MUTE, target=slot(d, st), cond=NOCOND, invert=0)
        add(FLOAT_OUT, note(b + 4 + st, 16), 'status %s: %s volume' % (dn, NAMES[st]), cmd=SLOT_VOL, target=slot(d, st), cond=NOCOND, t={7: 0, 9: ONE})
    add(FX_ON_LED, note(b + 8, 16), 'status %s: filter on' % dn, cmd=FILTER_ON, target=d, cond=NOCOND)
    add(FLOAT_OUT, note(b + 12, 16), 'status %s: filter value' % dn, cmd=FILTER, target=d, cond=NOCOND, t={7: 0, 9: ONE})
    add(MODLED, note(b + 9, 16), 'status %s: FX destination' % dn, cmd=DEST[d], cond=NOCOND, t={7: 0, 9: 7, 10: 0, 11: 7})
    for k, unit in enumerate(DECK_UNITS[d]):
        add(FLOAT_OUT, note(b + 10 + k, 16), 'status %s: dry/wet unit %d' % (dn, unit + 1), cmd=DRYWET_CMD, target=unit, cond=NOCOND, t={7: 0, 9: ONE})

for i, (name, mt, cmd, head, tail, com) in enumerate(entries_out):
    if name.startswith('Ch16'):
        tail[10], tail[11] = (0, 7) if 'destination' in com else (0, 127)
        continue
    if mt == 1:
        tail[10], tail[11] = (126, 126) if 'steady light' in com else (0, 126)

# --- DDCI/DDCO: standard Generic MIDI table (all channels, 7 bits, encoders 7Fh/01h)
base = devs[3][1]
dddc = dict(tlv(base['DDDC']))
ddat = (mk('DDIF', base['DDIF']) + mk('DDIV', base['DDIV']) +
        mk('DDIC', s16('Xone K3 v%s' % VER)) +
        mk('DDPT', s16(PORT) + s16(PORT)) +
        mk('DDDC', mk('DDCI', dddc['DDCI']) + mk('DDCO', dddc['DDCO'])))
cmas = struct.pack('>I', len(entries_out)); dcbm = struct.pack('>I', len(entries_out))
for i, (name, mt, cmd, head, tail, com) in enumerate(entries_out):
    cmad = struct.pack('>12I', *head) + s16(com) + struct.pack('>%dI' % len(tail), *tail)
    cmas += mk('CMAI', struct.pack('>III', i, mt, cmd) + mk('CMAD', cmad))
    dcbm += mk('DCBM', struct.pack('>I', i) + s16(name))
ddat += mk('DDCB', mk('CMAS', cmas) + mk('DCBM', dcbm)) + mk('DVST', base['DVST'])
devi = s16('Generic MIDI') + mk('DDAT', ddat)
blob = mk('DIOM', mk('DIOI', struct.pack('>I', 1)) + mk('DEVS', struct.pack('>I', 1) + mk('DEVI', devi)))
xml = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n<NIXML><TraktorSettings>'
       '<Entry Name="DeviceIO.Config.Controller" Type="3" Value="%s"></Entry>\n'
       '</TraktorSettings></NIXML>\n') % base64.b64encode(blob).decode()
open(OUT, 'w').write(xml)
print('entries', len(entries_out), 'bytes', len(xml))
