"""Builds Mixstream-Pro-Go.tsi by cloning entries from Traktor's factory DDJ-FLX4 template (Generic MIDI).

Usage: python3 build_tsi.py <ddj-flx4.bin> <output.tsi> <ddj-t1.bin>
The .bin files are the controller blobs of the factory .tsi files (see extract_blob.py).
Needs py-ni-traktor-tsi (https://github.com/troshab/py-ni-traktor-tsi).
"""
import sys, struct, base64
from traktor_tsi.tlv import parse_tlv, find_chunk, build_tlv

FLX4_BIN, OUT = sys.argv[1], sys.argv[2]
PORT = 'Mixstream Traktor'
NOTES = ['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
def note(ch, n): return 'Ch%02d.Note.%s%d' % (ch, NOTES[n % 12], n // 12 - 1)
def cc(ch, n): return 'Ch%02d.CC.%03d' % (ch, n)
def s16(s): return struct.pack('>I', len(s)) + s.encode('utf-16-be')
def u16(p, o):
    n = struct.unpack('>I', p[o:o+4])[0]; return p[o+4:o+4+2*n].decode('utf-16-be'), o+4+2*n

b = open(FLX4_BIN, 'rb').read()
diom = find_chunk(parse_tlv(b), 'DIOM'); devs = find_chunk(parse_tlv(diom), 'DEVS')
devl = parse_tlv(devs, 4)
def dev(di):
    devi = devl[di][1]; nm, o = u16(devi, 0); ddat = find_chunk(parse_tlv(devi, o), 'DDAT')
    return {t: p for t, p, _ in parse_tlv(ddat)}
donors = {}
for di in range(6):
    ddcb = {t: p for t, p, _ in parse_tlv(dev(di)['DDCB'])}
    for k, (t, p, _) in enumerate(parse_tlv(ddcb['CMAS'], 4)):
        idx, mt, cmd = struct.unpack('>III', p[:12])
        cmad = find_chunk(parse_tlv(p, 12), 'CMAD')
        head = list(struct.unpack('>12I', cmad[:48])); com, o = u16(cmad, 48)
        tail = list(struct.unpack('>%dI' % ((len(cmad) - o) // 4), cmad[o:]))
        donors[(di, k)] = (mt, cmd, head, tail)
def load_extra(key, path):
    bb = open(path, 'rb').read()
    dm = find_chunk(parse_tlv(bb), 'DIOM'); dv = find_chunk(parse_tlv(dm), 'DEVS')
    for di, (_, devi, _) in enumerate(parse_tlv(dv, 4)):
        nm, o = u16(devi, 0); dd = {t: p for t, p, _ in parse_tlv(find_chunk(parse_tlv(devi, o), 'DDAT'))}
        cb = {t: p for t, p, _ in parse_tlv(dd['DDCB'])}
        for k, (t, p, _) in enumerate(parse_tlv(cb['CMAS'], 4)):
            idx, mt, cmd = struct.unpack('>III', p[:12])
            cmad = find_chunk(parse_tlv(p, 12), 'CMAD')
            head = list(struct.unpack('>12I', cmad[:48])); com, o2 = u16(cmad, 48)
            tail = list(struct.unpack('>%dI' % ((len(cmad) - o2) // 4), cmad[o2:]))
            assert len(tail) == 17
            donors[(key, di, k)] = (mt, cmd, head, tail)
load_extra('t1', sys.argv[3])

entries = []  # (name, mapping_type, cmd, head, tail, comment)
def add(donor, name, comment, cmd=None, target=None, value=None, cond=None, invert=None, cond2=None, interaction=None, h=None, t=None):
    mt, dcmd, head, tail = donors[donor]
    head = head[:]; tail = tail[:]
    if target is not None: head[3] = target
    if value is not None: head[11] = value
    if invert is not None: head[5] = invert
    if cond is not None:  # (modifier_cmd, value) or (0,0) to remove the condition
        tail[0], tail[1], tail[2] = cond[0], 0, cond[1]
    if cond2 is not None:
        tail[3], tail[4], tail[5] = cond2[0], 0, cond2[1]
    if interaction is not None: head[2] = interaction
    for i, v in (h or {}).items(): head[i] = v
    for i, v in (t or {}).items(): tail[i] = v
    entries.append((name, mt, cmd if cmd is not None else dcmd, head, tail, comment))

NOCOND = (0, 0)
SHIFT = 2548   # Modifier #1 = Shift
D3 = 3; D5 = 5; D0 = 0
for deck, ch, mch, tgt in ((1, 3, 1, 0), (2, 4, 2, 1)):
    L = 'Deck %d: ' % deck
    # Transport
    add((D3, 0), note(ch, 0x0A), L + 'Play', target=tgt, cond=(SHIFT, 0))
    add((D3, 6), note(ch, 0x0A), L + 'Stutter (Shift+Play = CUP from cue)', cmd=204, target=tgt, cond=(SHIFT, 1))
    add((D3, 1), note(ch, 0x0A), L + 'Play LED', target=tgt)
    add((D3, 6), note(ch, 0x09), L + 'Cue', target=tgt, cond=(SHIFT, 0))
    add((D3, 2), note(ch, 0x09), L + 'Cue LED', target=tgt)
    add((D3, 8), note(ch, 0x08), L + 'Sync', target=tgt, cond=(SHIFT, 0))
    add((D3, 33), note(ch, 0x08), L + 'Sync LED', target=tgt)
    add((D3, 27), note(ch, 0x08), L + 'Keylock (Shift+Sync)', target=tgt, cond=(SHIFT, 1))
    add((D5, 28), note(ch, 0x1C), L + 'Shift')
    # Jog (the translator sends CC 55 relative 3Fh/41h) and touch
    add((D3, 3), cc(ch, 0x37), L + 'Jog Turn (via translator)', target=tgt)
    add((D3, 34), note(ch, 0x21), L + 'Jog Touch (scratch)', target=tgt, cond=(2551 if deck == 1 else 2552, 0))
    # 14-bit pitch fader (the translator sends the LSB on CC 63)
    add((D3, 5), cc(ch, 63) + '+' + cc(ch, 0x1F), L + 'Tempo Fader', target=tgt, h={1: 0})   # no soft takeover: tempo follows the fader
    # Pads: handled by the translator (mode, bank, Shift). Traktor only receives "virtual notes"
    # on channel 11 (deck 1) / 12 (deck 2) and sends the state back (hot cues, loop active) on the same channel.
    vch = 11 if deck == 1 else 12
    V = L + 'Pads (via translator): '
    for j in range(8):
        add((D0, 0), note(vch, j), V + 'Hotcue %d' % (j + 1), target=tgt, value=j, cond=NOCOND)
        add((D0, 8), note(vch, 8 + j), V + 'Delete Hotcue %d' % (j + 1), target=tgt, value=j, cond=NOCOND)
        add(('t1', 0, 127), note(vch, 64 + j), V + 'Hotcue state %d' % (j + 1), cmd=2333 + j, target=tgt, cond=NOCOND)
        add(('t1', 0, 127), note(vch, 72 + j), V + 'Hotcue %d is loop' % (j + 1), cmd=2333 + j, target=tgt, cond=NOCOND, t={7: 5, 9: 5})
    add((D3, 10), note(vch, 16), V + 'Loop In', target=tgt, cond=NOCOND)
    add((D3, 17), note(vch, 17), V + 'Loop Out', target=tgt, cond=NOCOND)
    # Saved Loop = manual loop (via translator)
    add((D3, 14), note(vch, 91), V + 'Loop half', target=tgt, cond=NOCOND)
    add((D3, 15), note(vch, 92), V + 'Loop double', target=tgt, cond=NOCOND)
    add((D3, 37), note(vch, 93), V + 'Loop on/off', target=tgt, cond=NOCOND)
    # Direct pitch range (via translator, Engine ranges): note 110+v = Tempo Range value v
    for v_ in range(14):
        add((D0, 49), note(vch, 110 + v_), L + 'Pitch range value %d (via translator)' % v_, cmd=19, target=tgt, value=v_, cond=NOCOND, t={9: 13})
    # Smart scratch: the translator turns Flux on while you touch the jog (cmd 2350 = Flux Mode, from the factory Reloop READY mapping)
    add((D0, 49), note(vch, 100), L + 'Flux on (smart scratch, via translator)', cmd=2350, target=tgt, value=1, cond=NOCOND, t={9: 1})
    add((D0, 49), note(vch, 101), L + 'Flux off (smart scratch, via translator)', cmd=2350, target=tgt, value=0, cond=NOCOND, t={9: 1})
    for n_, ds, dj, nm_ in ((96, 37, 45, '-4'), (97, 38, 46, '+4'), (98, 39, 47, '-8'), (99, 40, 48, '+8')):
        add((D0, ds), note(vch, n_), V + 'Beatjump %s (size)' % nm_, target=tgt, cond=NOCOND)
        add((D0, dj), note(vch, n_), V + 'Beatjump %s' % nm_, target=tgt, cond=NOCOND)
    add((D0, 49), note(vch, 18), V + 'Loop off', cmd=202, target=tgt, value=0, cond=NOCOND, t={9: 1})
    add(('t1', 0, 42), note(vch, 80), V + 'Loop active state', cmd=202, target=tgt, cond=NOCOND)
    for k in range(11):   # 0=1/32 ... 5=1 beat ... 10=32
        add((D3, 12), note(vch, 20 + k), V + 'Auto Loop size %d' % k, target=tgt, value=k, cond=NOCOND)
        add((D0, 169), note(vch, 40 + k), V + 'Roll %d' % k, target=tgt, cond=NOCOND)
        add((D0, 173), note(vch, 40 + k), V + 'Roll %d (loop set)' % k, target=tgt, cond=NOCOND)
        add((D0, 177), note(vch, 40 + k), V + 'Roll %d (size)' % k, target=tgt, value=k, cond=NOCOND)
    # Shift+Cue = track start; Cue only without Shift
    add((D3, 7), note(ch, 0x09), L + 'Track start (Shift+Cue)', target=tgt, cond=(SHIFT, 1))
    # Pitch Bend -/+
    add((D5, 28), note(ch, 0x1D), L + 'Pitch Bend -', cmd=406, target=tgt, value=0xffffffff, cond=(SHIFT, 0), t={7: 0xffffffff, 9: 1})
    add((D5, 28), note(ch, 0x1E), L + 'Pitch Bend +', cmd=406, target=tgt, value=1, cond=(SHIFT, 0), t={7: 0xffffffff, 9: 1})
    add((D5, 28), note(ch, 0x1D), L + 'Pitch range down (Shift+Bend -)', cmd=19, target=tgt, interaction=6, h={9: 0, 11: 0}, cond=(SHIFT, 1), t={7: 0, 9: 0xd})
    add((D5, 28), note(ch, 0x1E), L + 'Pitch range up (Shift+Bend +)', cmd=19, target=tgt, interaction=5, h={9: 0, 11: 0}, cond=(SHIFT, 1), t={7: 0, 9: 0xd})
    # Scratch Mode (button under the jog): per-deck modifier, 0 = scratch on (default)
    SM = 2551 if deck == 1 else 2552
    add((D3, 29), note(ch, 0x23), L + 'Scratch Mode off', cmd=SM, cond=(SM, 0))
    add((D3, 30), note(ch, 0x23), L + 'Scratch Mode on', cmd=SM, cond=(SM, 1))
    add((D3, 32), note(ch, 0x23), L + 'LED Scratch Mode', cmd=SM, cond=NOCOND, t={7: 0, 9: 0, 10: 1})
    # FX: deck toggle = that deck's FX Unit On (1 = away from you, latched; 2 = toward you, momentary)
    fxch = 5 if deck == 1 else 6
    add((2, 0), note(fxch, 0x04), L + 'Effects Toggle: FX Unit %d On' % deck, cmd=369, target=tgt, interaction=2, cond=NOCOND, cond2=(0, 0))
    add(('t1', 0, 295), note(fxch, 0x04), L + 'Effects Toggle: effect 1 On', target=tgt, interaction=2, cond=NOCOND)
    add(('t1', 0, 0), note(fxch, 0x04), L + 'Effects Toggle: Dry/Wet 60%', target=tgt, cond=NOCOND, h={1: 0, 2: 3, 9: 1, 11: 0x3f19999a})
    add((D5, 42), note(fxch, 0x04), L + 'Effects Toggle: assign FX Unit %d to channel' % deck, cmd=321 if deck == 1 else 322, target=tgt, cond=NOCOND)
    # Channel mixer
    add((D5, 5), cc(mch, 0x03), L + 'Gain (Channel Level)', target=tgt)
    add((D5, 7), cc(mch, 0x04), L + 'EQ High', target=tgt)
    add((D5, 9), cc(mch, 0x06), L + 'EQ Mid', target=tgt)
    add((D5, 11), cc(mch, 0x08), L + 'EQ Low', target=tgt)
    add((D5, 13), cc(mch, 0x0B), L + 'Filter (Mixer FX)', target=tgt, cond=NOCOND, invert=0)
    add((D5, 42), cc(mch, 0x0B), L + 'Mixer FX On when Filter moves', target=tgt, cond=NOCOND)
    add((D5, 25), cc(mch, 0x0E), L + 'Channel Fader', target=tgt)
    add((D5, 17), note(mch, 0x0D), L + 'Headphone Preview', target=tgt)
    add((D5, 19), note(mch, 0x0D), L + 'Headphone Preview LED', target=tgt)
    # Browser: Load
    add((D5, 1), note(16, deck), L + 'Load', target=tgt)
    # Instant double (double tap on Load, via translator): copies the other deck
    add((D5, 1), note(vch, 120), L + 'Instant double (via translator)', cmd=2402 if deck == 1 else 2401, target=tgt, cond=NOCOND)

add((D5, 27), cc(16, 0x0E), 'Crossfader')
add((D5, 37), cc(16, 0x09), 'Headphone Mix')
add((D5, 38), cc(16, 0x0A), 'Headphone Volume')
add((D5, 1), note(16, 0x22), 'Lighting: add/remove from Preparation list', cmd=3480, cond=NOCOND)
add(('t1', 0, 260), note(16, 0x07), 'Control Center: record set (Record/Stop)', cond=NOCOND)
add((D3, 1), note(16, 0x07), 'Control Center: recording LED', cmd=2056, target=0, cond=NOCOND)
# VDJ-style browsing: the translator keeps the state (tracks/folders).
#   CC 0x05 = move in tracks, CC 0x15 = move in folders,
#   note 0x06 = open folder, note 0x03 = close folder (sent by the translator)
add((D5, 0), cc(16, 0x05), 'Browse Knob (tracks)', cond=(SHIFT, 0))
add((D5, 48), cc(16, 0x05), 'Shift+Browse Knob (folders)', cond=(SHIFT, 1))
add((D5, 48), cc(16, 0x15), 'Browse Knob in folders (via translator)', cond=NOCOND)
add((D5, 49), note(16, 0x06), 'Open folder (via translator)', value=1, cond=NOCOND)
add((D5, 49), note(16, 0x03), 'Close folder (via translator)', value=2, cond=NOCOND)
VIEW = 2554   # Modifier #7 = View button state (0 Mixer, 1 Parallel)
# Traktor layouts (Layout Manager): 0 Essential, 1 Extended, 2 Browser, 3 Mixer, 4 Parallel, 5 Preparation
# View states: 0 Mixer, 1 Parallel, 2 Browser (came from Mixer), 3 Browser (came from Parallel)
NS = (SHIFT, 0)
add((D0, 49), note(16, 0x10), 'View: layout Parallel', cmd=4208, value=4, cond=(VIEW, 0), cond2=NS, t={9: 5})
add((D0, 49), note(16, 0x10), 'View: Parallel state', cmd=VIEW, value=1, cond=(VIEW, 0), cond2=NS)
add((D0, 49), note(16, 0x10), 'View: layout Mixer', cmd=4208, value=3, cond=(VIEW, 1), cond2=NS, t={9: 5})
add((D0, 49), note(16, 0x10), 'View: Mixer state', cmd=VIEW, value=0, cond=(VIEW, 1), cond2=NS)
add((D0, 49), note(16, 0x10), 'View: back to Mixer', cmd=4208, value=3, cond=(VIEW, 2), cond2=NS, t={9: 5})
add((D0, 49), note(16, 0x10), 'View: Mixer state (from browser)', cmd=VIEW, value=0, cond=(VIEW, 2), cond2=NS)
add((D0, 49), note(16, 0x10), 'View: back to Parallel', cmd=4208, value=4, cond=(VIEW, 3), cond2=NS, t={9: 5})
add((D0, 49), note(16, 0x10), 'View: Parallel state (from browser)', cmd=VIEW, value=1, cond=(VIEW, 3), cond2=NS)
for v_from, v_to in ((0, 2), (1, 3)):
    add((D0, 49), note(16, 0x10), 'Shift+View: layout Browser', cmd=4208, value=2, cond=(VIEW, v_from), cond2=(SHIFT, 1), t={9: 5})
    add((D0, 49), note(16, 0x10), 'Shift+View: Browser state', cmd=VIEW, value=v_to, cond=(VIEW, v_from), cond2=(SHIFT, 1))
for n, (label, fxid) in enumerate((('Echo (Delay T3)', 8), ('Flanger', 3), ('Delay', 1), ('Phaser', 15))):
    for unit in (0, 1):
        add((D0, 81), note(5, n), 'FX Select %s -> FX Unit %d' % (label, unit + 1), target=unit, value=fxid, cond=NOCOND)
    add((D3, 32), note(5, n), 'LED FX Select %s' % label, cmd=362, target=0, cond=NOCOND, t={7: fxid, 9: fxid, 10: 1})

# --- DDCI/DDCO: base table from the template + tweaks
base = dev(3)
def table(tag):
    dddc = find_chunk(parse_tlv(base['DDDC']), tag)
    items = []
    for t, p, _ in parse_tlv(dddc, 4):
        n, o = u16(p, 0); items.append([n, p[o:]])
    return items
ddci = table('DDCI'); ddco = table('DDCO')
DEF7 = bytes.fromhex('000000070000000042fe000000000001ffffffff')
ENC3F = bytes.fromhex('000000070000000042fe000000000000ffffffff')
BIT14 = bytes.fromhex('0000000700000000467ffc0000000001ffffffff')
names = {n: i for i, (n, _) in enumerate(ddci)}
for ch in (3, 4):
    ddci[names[cc(ch, 0x37)]][1] = ENC3F
    ddci.append([cc(ch, 63) + '+' + cc(ch, 0x1F), BIT14])
# the FLX4 jog CCs go back to the default
for n in ('Ch01.CC.033', 'Ch01.CC.034', 'Ch01.CC.035', 'Ch01.CC.038', 'Ch01.CC.041'):
    ddci[names[n]][1] = DEF7
def build_table(tag, items):
    return build_tlv(tag, struct.pack('>I', len(items)) + b''.join(build_tlv('DCDT', s16(n) + p) for n, p in items))
dddc = build_table('DDCI', ddci) + build_table('DDCO', ddco)

cmas = struct.pack('>I', len(entries)); dcbm = struct.pack('>I', len(entries))
for i, (name, mt, cmd, head, tail, comment) in enumerate(entries):
    cmad = struct.pack('>12I', *head) + s16(comment) + struct.pack('>%dI' % len(tail), *tail)
    cmas += build_tlv('CMAI', struct.pack('>III', i, mt, cmd) + build_tlv('CMAD', cmad))
    dcbm += build_tlv('DCBM', struct.pack('>I', i) + s16(name))
ddcb = build_tlv('CMAS', cmas) + build_tlv('DCBM', dcbm)

ddat = (build_tlv('DDIF', base['DDIF']) + build_tlv('DDIV', base['DDIV']) +
        build_tlv('DDIC', s16('Mixstream Pro Go v20')) +
        build_tlv('DDPT', s16(PORT) + s16(PORT)) +
        build_tlv('DDDC', dddc) + build_tlv('DDCB', ddcb) + build_tlv('DVST', base['DVST']))
devi = s16('Generic MIDI') + build_tlv('DDAT', ddat)
diom_new = build_tlv('DIOI', struct.pack('>I', 1)) + build_tlv('DEVS', struct.pack('>I', 1) + build_tlv('DEVI', devi))
blob = build_tlv('DIOM', diom_new)
xml = ('<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n<NIXML><TraktorSettings>'
       '<Entry Name="DeviceIO.Config.Controller" Type="3" Value="%s"></Entry>\n'
       '</TraktorSettings></NIXML>\n') % base64.b64encode(blob).decode()
open(OUT, 'w').write(xml)
print('entries', len(entries), 'bytes', len(xml))
