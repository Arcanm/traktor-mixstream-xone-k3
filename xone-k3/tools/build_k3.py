"""Build Xone-K3-vN.tsi: one Generic MIDI device for Traktor Pro 4 (it does not touch the Mixstream device).

N is the version, written in the device name ("Xone K3 vN").

Every entry is cloned from Traktor factory templates and then retargeted, because a .tsi entry has many undocumented
fields that are safer copied than invented. Put these templates (they belong to Native Instruments and other makers,
so they are not included) in one folder:
  DDJ-FLX4 factory .tsi (first argument), 'DDJ-T1 - Traktor Pro.tsi', and the factory templates saved as
  dj2go2.tsi (Numark DJ2GO2), f17.tsi (Kontrol S-series), f8.tsi and f9.tsi (see the donor keys below).
The device's ports are 'Xone K3 Traktor', the virtual port of k3_helper.py (set K3PORT to change it).

Usage: python3 build_k3.py <DDJ-FLX4.tsi> <output.tsi> <version>
Environment: K3PORT (port name), K3NFX (effects per selector, default 60), K3TEST (add test entries).
"""

from __future__ import annotations

import base64
import os
import struct
import sys
from typing import Callable

from tsitools import blob_of, devices, entries, mk, s16, tlv

Add = Callable[..., None]

PORT = os.environ.get('K3PORT', 'Xone K3 Traktor')  # everything goes through k3_helper.py
N_FX = int(os.environ.get('K3NFX', '60'))  # effects selectable per slot (notes 0..N_FX-1)
CH = 15  # the K3's MIDI channel (red layer and shared controls)
BLUE_CH = 14  # blue layer, re-sent by k3_helper.py
GREEN_CH = 13  # green layer, re-sent by k3_helper.py
STATUS_CH = 16  # state reported to k3_helper.py (never reaches the K3)
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
NOCOND = (0, 0)  # condition that removes the donor's modifier condition

# --- Donors: (template, device, entry). Plain tuples are factory DDJ-FLX4 entries.
FADER = (5, 25)  # Channel Fader: direct, soft takeover
TOGGLE = (5, 17)  # HP Cue: toggle button
LEDOUT = (0, 201)  # stem mute LED (output)
SETMOD = (0, 49)  # sets a modifier to a value (direct)
MODLED = (3, 32)  # LED from a modifier value
SETMUTE = (0, 186)  # Stems Reset: sets a stem's mute to a value (direct)
LOOP_LED = (3, 11)  # Looping Active (output)
FX_RESET = (5, 46)  # Mixer FX Reset
FX_ON = (5, 42)  # Mixer FX On
FX_ON_LED = (5, 23)  # Mixer FX On (output)
LOAD = (5, 1)  # Load Selected (Deck A)
SEL_DIRECT = (0, 81)  # Effect 1 Selector direct (value = effect)
FLOAT_OUT = (0, 80)  # continuous value out
PLAY, PLAY_LED, SYNC, SYNC_LED = (3, 0), (3, 1), (3, 8), (3, 33)
ENC_LOOP = ('t1', 0, 190)  # DDJ-T1: Loop Size relative
LOOP_SET = ('t1', 0, 194)  # DDJ-T1: Auto Loop (Loop Set)
ENC_FLOAT = ('t1', 0, 198)  # DDJ-T1: relative knob (float)
DRYWET = ('t1', 0, 0)  # DDJ-T1: FX Dry/Wet (direct, soft takeover)
VOL_C, CUE_C, CUE_C_LED = ('t1', 0, 269), ('t1', 0, 211), ('t1', 0, 229)  # DDJ-T1: Deck C volume, cue, cue LED
BJ = ('f17', 0, 80)  # S-series: Beatjump (value 9 = 4 beats, 11 = 16 beats, 12 = 32 beats, negative = back)

# --- Traktor commands
SLOT_VOL, SLOT_MUTE, SLOT_FX = 251, 259, 239
LOOP_SIZE, LOOP_ACT, FILTER_ON, FILTER = 2196, 202, 319, 320
MIXFX_SEL = 349  # Mixer FX Selector (FLX4: SHIFT + CFX)
ASSIGN = {0: 321, 1: 322, 2: 338, 3: 339}  # Mixer: FX Unit N On (assign the unit to the deck)
UNIT_ON, DRYWET_CMD = 369, 365
FX_KNOB, FX_BTN, FX_SEL1 = 366, 370, 362
LOAD_STEMS, LOAD_TRACK = 3087, 3086
WAVE_ZOOM = 4162  # Track Deck > Waveform Zoom Adjust
CLOCK_SYNC = 2473  # Clock Trigger MIDI Sync (cmdr KnownCommands.cs), global
FOCUS = 0xFFFFFFFF  # target = focused deck
ONE = 0x3F800000  # 1.0 as a float

# --- Traktor modifiers are GLOBAL. The Mixstream mapping uses M1, M4, M5, M7.
SHIFT = 2548  # M1: the same Shift as the Mixstream mapping
DEST = {0: 2549, 1: 2550}  # M2 / M3: FX destination (0 whole track, 1 drums, 2 bass, 3 melody, 4 vocals)
ACAP = {0: 2553, 1: 2555}  # M6 / M8: acapella state of Deck A / Deck B (0 normal, 1 acapella, 2 instrumental)

# --- Stems and K3 layout
DRUMS, BASS, MELODY, VOCALS = 0, 1, 2, 3
ALL_STEMS = (DRUMS, BASS, MELODY, VOCALS)
NAMES = {DRUMS: 'Drums', BASS: 'Bass', MELODY: 'Melody', VOCALS: 'Vocals'}
DEST_NAMES = ('whole track', 'Drums', 'Bass', 'Melody', 'Vocals')
DEST_SLOT = {1: DRUMS, 2: BASS, 3: MELODY, 4: VOCALS}
DECK_UNITS = {0: (0, 2), 1: (3, 1)}  # FX units of each deck
U = (0, 2, 3, 1)  # blue layer columns = units 1, 3, 4, 2 (like the faders; 1 and 3 on Deck A, 4 and 2 on Deck B)
# Each K3 button has 3 notes = 3 colours (note, +36, +72). Only the first one is used here;
# the colours are painted by k3_helper.py.
RED, AMBER, GREEN = 0, 36, 72
COLOR = {DRUMS: RED, BASS: RED, MELODY: RED, VOCALS: RED}
CNAME = {RED: '1', AMBER: '2', GREEN: '3'}
POT = {1: 4, 2: 8, 3: 12}  # knob CC of row r, column 0
BTN = {1: 48, 2: 44, 3: 40}  # button note of row r, column 0
DECK_C = 2


def note(n: int, ch: int = CH) -> str:
    """Return Traktor's name for a MIDI note, for example 'Ch15.Note.C2'."""
    return f'Ch{ch:02d}.Note.{NOTES[n % 12]}{n // 12 - 1}'


def cc(n: int, ch: int = CH) -> str:
    """Return Traktor's name for a MIDI CC, for example 'Ch15.CC.016'."""
    return f'Ch{ch:02d}.CC.{n:03d}'


def slot(deck: int, stem: int) -> int:
    """Return the Traktor stem slot index of a deck's stem."""
    return deck * 4 + stem


def neg(value: int) -> int:
    """Return a negative value as Traktor stores it (unsigned 32-bit)."""
    return value & 0xFFFFFFFF


class Mapping:
    """The list of assignments being built."""

    def __init__(self, donors: dict[tuple, tuple]) -> None:
        """Start an empty mapping that clones from ``donors`` (key -> (type, cmd, head, tail))."""
        self.donors = donors
        self.entries: list[tuple] = []  # (MIDI name, mapping type, cmd, head, tail, comment)

    def add(
        self,
        donor: tuple,
        name: str,
        comment: str,
        cmd: int | None = None,
        target: int | None = None,
        value: int | None = None,
        cond: tuple[int, int] | None = None,
        cond2: tuple[int, int] | None = None,
        invert: int | None = None,
        interaction: int | None = None,
        h: dict[int, int] | None = None,
        t: dict[int, int] | None = None,
    ) -> None:
        """Clone ``donor`` as a new assignment for MIDI control ``name``.

        cmd: Traktor command id; target: deck/unit/slot (head[3]); value: value sent (head[11]);
        cond/cond2: (modifier command, value) conditions, NOCOND removes one; invert: head[5];
        interaction: head[2]; h/t: raw {index: value} overrides for head/tail.
        """
        mapping_type, donor_cmd, head, tail = self.donors[donor]
        head = head[:]
        tail = tail[:]
        if target is not None:
            head[3] = target
        if value is not None:
            head[11] = value
        if invert is not None:
            head[5] = invert
        if interaction is not None:
            head[2] = interaction
        if cond is not None:
            tail[0], tail[1], tail[2] = cond[0], 0, cond[1]
        if cond2 is not None:
            tail[3], tail[4], tail[5] = cond2[0], 0, cond2[1]
        for i, v in (h or {}).items():
            head[i] = v
        for i, v in (t or {}).items():
            tail[i] = v
        self.entries.append((name, mapping_type, cmd if cmd is not None else donor_cmd, head, tail, comment))


def load_donors(flx4_path: str) -> tuple[dict[tuple, tuple], dict[str, bytes]]:
    """Read every factory template next to ``flx4_path``; return the donors and the FLX4 device used as base."""
    folder = os.path.dirname(flx4_path)
    flx4 = devices(blob_of(flx4_path))
    donors = {}
    for di, (_, ddat) in enumerate(flx4):
        for k, e in enumerate(entries(ddat)):
            donors[(di, k)] = (e['mt'], e['cmd'], e['head'], e['tail'])
    others = (('t1', 'DDJ-T1 - Traktor Pro.tsi'), ('dj2', 'dj2go2.tsi'), ('f17', 'f17.tsi'), ('f8', 'f8.tsi'))
    for key, file_name in (*others, ('f9', 'f9.tsi')):
        for di, (_, ddat) in enumerate(devices(blob_of(os.path.join(folder, file_name)))):
            for k, e in enumerate(entries(ddat)):
                donors[(key, di, k)] = (e['mt'], e['cmd'], e['head'], e['tail'])
    if donors[VOL_C][1] != 102 or not donors[CUE_C][1] == donors[CUE_C_LED][1] == 119:
        raise ValueError('unexpected DDJ-T1 template: Deck C volume/cue entries moved')
    return donors, flx4[3][1]


def stems_to(
    add: Add, d: int, dn: str, modifier: int, nt: int, label: str, cut: tuple, mval: int, conds: tuple
) -> None:
    """Add the entries of an acapella/instrumental button.

    For each modifier state in ``conds``: mute the stems in ``cut``, unmute the others, set the modifier to ``mval``.
    """
    for mc in conds:
        for st in ALL_STEMS:
            add(
                SETMUTE,
                note(nt),
                f'{dn}: {label}, {"mute" if st in cut else "unmute"} {NAMES[st]}',
                cmd=SLOT_MUTE,
                target=slot(d, st),
                value=1 if st in cut else 0,
                cond=(modifier, mc),
            )
        add(SETMOD, note(nt), f'{dn}: {label} (state)', cmd=modifier, value=mval, cond=(modifier, mc))


def add_stems(add: Add) -> None:
    """Red layer, top part: per deck 4 stems (knob = volume, button = mute) plus acapella and instrumental."""
    for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
        c0 = 2 * d
        for r, col, st in ((1, 0, DRUMS), (1, 1, BASS), (2, 0, MELODY), (2, 1, VOCALS)):
            cc_n, nt = POT[r] + c0 + col, BTN[r] + c0 + col
            add(FADER, cc(cc_n), f'{dn}: {NAMES[st]} volume', cmd=SLOT_VOL, target=slot(d, st), cond=NOCOND)
            add(TOGGLE, note(nt), f'{dn}: mute/unmute {NAMES[st]}', cmd=SLOT_MUTE, target=slot(d, st), cond=NOCOND)
            add(
                LEDOUT,
                note(nt + COLOR[st]),
                f'{dn}: light {CNAME[COLOR[st]]} = {NAMES[st]} playing',
                cmd=SLOT_MUTE,
                target=slot(d, st),
                cond=NOCOND,
                invert=1,
            )
        # Row 3, column 1: acapella (knob fades everything but the vocals, button mutes everything but the vocals)
        cc_n, nt, modifier = POT[3] + c0, BTN[3] + c0, ACAP[d]
        for st in (DRUMS, BASS, MELODY):
            add(FADER, cc(cc_n), f'{dn}: acapella, fade {NAMES[st]}', cmd=SLOT_VOL, target=slot(d, st), cond=NOCOND)
            add(
                SETMUTE,
                cc(cc_n),
                f'{dn}: acapella knob, unmute {NAMES[st]} when moved',
                cmd=SLOT_MUTE,
                target=slot(d, st),
                value=0,
                cond=NOCOND,
            )
        add(SETMOD, cc(cc_n), f'{dn}: acapella knob, acapella off', cmd=modifier, value=0, cond=NOCOND)
        # absolute buttons. M = 0 normal, 1 acapella, 2 instrumental (switching one on switches the other off)
        stems_to(add, d, dn, modifier, nt, 'acapella ON', (DRUMS, BASS, MELODY), 1, (0, 2))
        stems_to(add, d, dn, modifier, nt, 'acapella OFF', (), 0, (1,))
        # Row 3, column 2: instrumental (knob = vocal volume, button = instrumental only)
        cc_n, nt = POT[3] + c0 + 1, BTN[3] + c0 + 1
        add(FADER, cc(cc_n), f'{dn}: instrumental, fade Vocals', cmd=SLOT_VOL, target=slot(d, VOCALS), cond=NOCOND)
        add(
            SETMUTE,
            cc(cc_n),
            f'{dn}: instrumental knob, unmute Vocals when moved',
            cmd=SLOT_MUTE,
            target=slot(d, VOCALS),
            value=0,
            cond=NOCOND,
        )
        add(SETMOD, cc(cc_n), f'{dn}: instrumental knob, instrumental off', cmd=modifier, value=0, cond=(modifier, 2))
        stems_to(add, d, dn, modifier, nt, 'instrumental ON', (VOCALS,), 2, (0, 1))
        stems_to(add, d, dn, modifier, nt, 'instrumental OFF', (), 0, (2,))


def add_top_encoders(add: Add) -> None:
    """Top encoders: 1 = filter A, 2 = loop A, 3 = loop B, 4 = filter B; plus the K3 SHIFT."""
    add((5, 28), note(15), 'K3 SHIFT', cmd=SHIFT)
    for d, dn, cf, cl in ((0, 'Deck A', 0, 1), (1, 'Deck B', 3, 2)):
        add(ENC_FLOAT, cc(cf), f'{dn}: filter (turn)', cmd=FILTER, target=d, cond=(SHIFT, 0))
        add(FX_ON, cc(cf), f'{dn}: filter on when turned', cmd=FILTER_ON, target=d, cond=(SHIFT, 0))
        # SHIFT + turn = choose the channel Mixer FX (Filter, Reverb, Dual Delay, Noise, Time Gater)
        add(ENC_LOOP, cc(cf), f'{dn}: SHIFT, choose Mixer FX', cmd=MIXFX_SEL, target=d, cond=(SHIFT, 1), t={9: 4})
        add(FX_RESET, note(52 + cf), f'{dn}: filter to centre (push)', cmd=FILTER, target=d, cond=NOCOND)
        add(FX_ON_LED, note(52 + cf), f'{dn}: red light = filter on', cmd=FILTER_ON, target=d, cond=NOCOND)
        add(ENC_LOOP, cc(cl), f'{dn}: loop size (turn)', cmd=LOOP_SIZE, target=d, cond=(SHIFT, 0))
        # SHIFT + turn the loop encoder = move 4 beats (moves the loop if one is on). Traktor Move, sensitivity 5.0
        add(('dj2', 0, 10), cc(cl), f'{dn}: SHIFT, beatjump mode', target=d, value=0, cond=(SHIFT, 1))
        add(('dj2', 0, 9), cc(cl), f'{dn}: SHIFT, size 4 beats', target=d, value=8, cond=(SHIFT, 1))
        add(('dj2', 0, 8), cc(cl), f'{dn}: SHIFT + turn = move 4 beats', target=d, cond=(SHIFT, 1), h={7: 1084227584})
        add(LOOP_SET, note(52 + cl), f'{dn}: loop (push)', target=d, cond=NOCOND)
        add(LOOP_LED, note(52 + cl), f'{dn}: green light = loop on', cmd=LOOP_ACT, target=d, cond=NOCOND)


def add_faders(add: Add) -> None:
    """Faders = effect amount (dry/wet): fader 1 = unit 1, 2 = unit 3 (Deck A), 3 = unit 4, 4 = unit 2 (Deck B)."""
    for fcc, unit, d, dn in ((16, 0, 0, 'Deck A'), (17, 2, 0, 'Deck A'), (18, 3, 1, 'Deck B'), (19, 1, 1, 'Deck B')):
        add(
            DRYWET,
            cc(fcc),
            f'Fader {fcc - 15}: FX unit {unit + 1} amount ({dn})',
            cmd=DRYWET_CMD,
            target=unit,
            cond=NOCOND,
        )
        add(
            FX_ON,
            cc(fcc),
            f'Fader {fcc - 15}: FX unit {unit + 1} on',
            cmd=UNIT_ON,
            target=unit,
            value=1,
            cond=NOCOND,
            interaction=2,
        )
        # the fader does NOT switch effect 1 on or off; it only gives volume (dry/wet) to what is on
        add(
            FX_ON,
            cc(fcc),
            f'Fader {fcc - 15}: FX unit {unit + 1} assigned to {dn}',
            cmd=ASSIGN[unit],
            target=d,
            value=1,
            cond=NOCOND,
        )


def add_matrix(add: Add) -> None:
    """Matrix rows 1, 2 and 4: beatjumps, reset and FX destination for each deck."""
    for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
        c0 = 2 * d
        add(BJ, note(36 + c0), f'{dn}: beatjump -4', target=d, value=neg(-9), cond=NOCOND)
        add(BJ, note(37 + c0), f'{dn}: beatjump +4', target=d, value=9, cond=NOCOND)
        add(BJ, note(32 + c0), f'{dn}: beatjump -32', target=d, value=neg(-12), cond=NOCOND)
        add(BJ, note(33 + c0), f'{dn}: beatjump +32', target=d, value=12, cond=NOCOND)
        # notes k3_helper.py can send for each click of SHIFT + loop encoder (110/111 A, 112/113 B; unused now)
        add(BJ, note(110 + c0), f'{dn}: SHIFT + loop encoder, move -4', target=d, value=neg(-9), cond=NOCOND)
        add(BJ, note(111 + c0), f'{dn}: SHIFT + loop encoder, move +4', target=d, value=9, cond=NOCOND)
        # Reset: all stems play, acapella off, filter centred and off, the deck's effects off, destination = whole track
        rn = note(24 if d == 0 else 27)
        for st in (DRUMS, BASS, MELODY, VOCALS):
            add(
                SETMUTE,
                rn,
                f'{dn}: reset, unmute {NAMES[st]}',
                cmd=SLOT_MUTE,
                target=slot(d, st),
                value=0,
                cond=NOCOND,
            )
            add(
                FX_RESET,
                rn,
                f'{dn}: reset, {NAMES[st]} volume to max',
                cmd=SLOT_VOL,
                target=slot(d, st),
                value=0x3F800000,
                cond=NOCOND,
            )
            add(
                SETMUTE,
                rn,
                f'{dn}: reset, effect on {NAMES[st]}',
                cmd=SLOT_FX,
                target=slot(d, st),
                value=1,
                cond=NOCOND,
            )
        add(SETMOD, rn, f'{dn}: reset, acapella off', cmd=ACAP[d], value=0, cond=NOCOND)
        add(SETMOD, rn, f'{dn}: reset, destination = whole track', cmd=DEST[d], value=0, cond=NOCOND)
        add(FX_RESET, rn, f'{dn}: reset, filter to centre', cmd=FILTER, target=d, cond=NOCOND)
        add(FX_ON, rn, f'{dn}: reset, filter off', cmd=FILTER_ON, target=d, value=0, cond=NOCOND)
        for unit in DECK_UNITS[d]:
            add(FX_ON, rn, f'{dn}: reset, FX unit {unit + 1} off', cmd=UNIT_ON, target=unit, value=0, cond=NOCOND)
            add(
                FX_RESET,
                rn,
                f'{dn}: reset, FX unit {unit + 1} dry/wet to zero',
                cmd=DRYWET_CMD,
                target=unit,
                cond=NOCOND,
            )
            for k, bc in enumerate((370, 371, 372)):  # FX Unit Button 1-3
                add(
                    FX_ON,
                    rn,
                    f'{dn}: reset, FX unit {unit + 1} effect {k + 1} off',
                    cmd=bc,
                    target=unit,
                    value=0,
                    cond=NOCOND,
                )
        # FX destination: each press goes to the next one
        dnote, modifier = note(25 if d == 0 else 26), DEST[d]
        for v in range(5):
            w = (v + 1) % 5
            for st in (DRUMS, BASS, MELODY, VOCALS):
                on = 1 if (w == 0 or DEST_SLOT[w] == st) else 0
                add(
                    SETMUTE,
                    dnote,
                    '{}: destination {}, FX on {} {}'.format(dn, DEST_NAMES[w], NAMES[st], 'on' if on else 'off'),
                    cmd=SLOT_FX,
                    target=slot(d, st),
                    value=on,
                    cond=(modifier, v),
                )
            add(SETMOD, dnote, f'{dn}: destination = {DEST_NAMES[w]}', cmd=modifier, value=w, cond=(modifier, v))


def add_browser(add: Add) -> None:
    """Bottom encoders = browser (left folders, right tracks), push = load, SHIFT + turn = waveform zoom."""
    add((5, 48), cc(20), 'Browser: folders (turn)', cond=(SHIFT, 0))
    add((5, 49), note(13), 'Browser: SHIFT + push = open/close folder', value=2, cond=(SHIFT, 1))
    # single push = Load Selected (load as stems) 3087; double push = the helper sends note 96/97 = load as track 3086
    add(LOAD, note(13), 'Browser: load as STEMS to Deck A (single push)', cmd=LOAD_STEMS, target=0, cond=(SHIFT, 0))
    add(
        LOAD,
        note(96),
        'Browser: load NORMAL to Deck A (double push, sent by the helper)',
        cmd=LOAD_TRACK,
        target=0,
        cond=NOCOND,
    )
    add((5, 0), cc(21), 'Browser: tracks (turn)', cond=(SHIFT, 0))
    # SHIFT + turn the bottom encoders = waveform zoom (left Deck A, right Deck B)
    add(ENC_FLOAT, cc(20), 'Deck A: SHIFT, waveform zoom (turn)', cmd=WAVE_ZOOM, target=0, cond=(SHIFT, 1))
    add(ENC_FLOAT, cc(21), 'Deck B: SHIFT, waveform zoom (turn)', cmd=WAVE_ZOOM, target=1, cond=(SHIFT, 1))
    # test variants in case the relative one did not work (CC/notes the K3 never sends)
    add(ENC_FLOAT, cc(116), 'TEST zoom relative, focused deck', cmd=WAVE_ZOOM, target=FOCUS, cond=NOCOND)
    add(FADER, cc(117), 'TEST zoom direct, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND)
    add(FADER, cc(118), 'TEST zoom direct, focused deck', cmd=WAVE_ZOOM, target=FOCUS, cond=NOCOND)
    add(FADER, note(119), 'TEST zoom inc, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND, h={1: 0, 2: 6})
    add(FADER, note(120), 'TEST zoom dec, Deck A', cmd=WAVE_ZOOM, target=0, cond=NOCOND, h={1: 0, 2: 5})
    add(ENC_FLOAT, cc(121), 'TEST zoom relative, Deck B', cmd=WAVE_ZOOM, target=1, cond=NOCOND)
    add(LOAD, note(14), 'Browser: load as STEMS to Deck B (single push)', cmd=LOAD_STEMS, target=1, cond=NOCOND)
    add(
        LOAD,
        note(97),
        'Browser: load NORMAL to Deck B (double push, sent by the helper)',
        cmd=LOAD_TRACK,
        target=1,
        cond=NOCOND,
    )


def add_play_sync(add: Add) -> None:
    """Matrix row 3: play A | sync A | sync B | play B (k3_helper.py paints the lights)."""
    for d, dn, pn, sn in ((0, 'Deck A', 28, 29), (1, 'Deck B', 31, 30)):  # play A | sync A | sync B | play B
        add(PLAY, note(pn), f'{dn}: play/pause', target=d, cond=NOCOND)
        add(PLAY_LED, note(pn), f'{dn}: play light', target=d, cond=NOCOND)
        add(SYNC, note(sn), f'{dn}: sync', target=d, cond=NOCOND)
        add(SYNC_LED, note(sn), f'{dn}: sync light', target=d, cond=NOCOND)


def add_blue_layer(add: Add) -> None:
    """Blue layer (channel 14): knobs = effect amount, buttons = effect on/off, matrix row 1 = next effect."""
    for c, u in enumerate(U):
        un = f'unit {u + 1}'
        for s_, r in enumerate((1, 2, 3)):
            add(
                FADER,
                cc(POT[r] + c, BLUE_CH),
                f'BLUE {un}: effect {s_ + 1} amount',
                cmd=FX_KNOB + s_,
                target=u,
                cond=NOCOND,
            )
            add(
                TOGGLE,
                note(BTN[r] + c, BLUE_CH),
                f'BLUE {un}: effect {s_ + 1} on/off',
                cmd=FX_BTN + s_,
                target=u,
                cond=NOCOND,
            )
            add(
                FX_ON_LED,
                note(BTN[r] + c, BLUE_CH),
                f'BLUE {un}: effect {s_ + 1} light',
                cmd=FX_BTN + s_,
                target=u,
                cond=NOCOND,
            )
        # matrix row 1: next effect in slot 1 (the helper replaces this with banks)
        add(
            ('f8', 2, 10),
            note(36 + c, BLUE_CH),
            f'BLUE {un}: next effect (slot 1)',
            cmd=FX_SEL1,
            target=u,
            cond=NOCOND,
            cond2=(0, 0),
            h={2: 6},
        )
        # matrix row 2: unit effects off/back -> done by k3_helper.py (no entries here)
        # matrix row 3: play/sync as in the red layer (Traktor's Unit On only works in Single mode)


def add_green_layer(add: Add) -> None:
    """Green layer (channel 13): fader 1 = Deck C volume, Deck C headphone cue, MIDI clock resync."""
    # head[6] = soft takeover
    add(VOL_C, cc(16, GREEN_CH), 'GREEN Deck C: channel volume (fader 1)', target=DECK_C, cond=NOCOND, h={6: 1})
    add(CUE_C, note(24, GREEN_CH), 'GREEN Deck C: headphone cue', target=DECK_C, cond=NOCOND)
    add(CUE_C_LED, note(24, GREEN_CH), 'GREEN Deck C: cue light', target=DECK_C, cond=NOCOND)
    add(
        CUE_C,
        note(125, GREEN_CH),
        'GREEN MIDI Clock: resync (Clock Trigger MIDI Sync)',
        cmd=CLOCK_SYNC,
        target=0,
        cond=NOCOND,
        interaction=0,
    )


def add_effect_selectors(add: Add) -> None:
    """Any effect in any slot (for the effect banks sent by k3_helper.py): channel 1 + unit*3 + slot."""
    for u in range(4):
        for s_ in range(3):
            for v in range(N_FX):
                add(
                    SEL_DIRECT,
                    note(v, 1 + u * 3 + s_),
                    f'Unit {u + 1} slot {s_ + 1}: effect #{v}',
                    cmd=362 + s_,
                    target=u,
                    value=v,
                    cond=NOCOND,
                )


def add_test_entries(add: Add) -> None:
    """Test entries on notes 100+ (the K3 never sends them; only injected through the helper)."""
    add(FX_ON, note(100), 'T A fx_on direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(SETMUTE, note(101), 'T B setmute direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(SETMOD, note(102), 'T C setmod direct 0', cmd=370, target=0, value=0, cond=NOCOND)
    add(TOGGLE, note(103), 'T D toggle', cmd=370, target=0, cond=NOCOND)
    add(FX_ON, note(104), 'T E hold', cmd=370, target=0, value=1, cond=NOCOND, interaction=2)
    add(SETMUTE, note(105), 'T F drywet setmute 0', cmd=365, target=0, value=0, cond=NOCOND)
    add(FX_RESET, note(106), 'T G drywet reset', cmd=365, target=0, cond=NOCOND)
    add(FX_ON, note(107), 'T H fx_on direct 1', cmd=370, target=0, value=1, cond=NOCOND)
    add(SETMUTE, note(108), 'T I unit on setmute 0', cmd=369, target=0, value=0, cond=NOCOND)


def add_steady_lights(add: Add) -> None:
    """Beatjump buttons always lit in the deck colour (destination modifier in range 0..7 = always true)."""
    for d, dn, notes in ((0, 'Deck A', (36, 37, 32, 33)), (1, 'Deck B', (38, 39, 34, 35))):
        for n in notes:
            add(MODLED, note(n), f'{dn}: steady light in deck colour', cmd=DEST[d], cond=NOCOND, t={7: 0, 9: 7, 10: 0})


def add_status(add: Add) -> None:
    """State for k3_helper.py on channel 16 (never reaches the K3); see the helper docstring."""
    for d, dn in ((0, 'Deck A'), (1, 'Deck B')):
        b = 32 * d
        for st in (DRUMS, BASS, MELODY, VOCALS):
            add(
                LEDOUT,
                note(b + st, 16),
                f'status {dn}: {NAMES[st]} muted',
                cmd=SLOT_MUTE,
                target=slot(d, st),
                cond=NOCOND,
                invert=0,
            )
            add(
                FLOAT_OUT,
                note(b + 4 + st, 16),
                f'status {dn}: {NAMES[st]} volume',
                cmd=SLOT_VOL,
                target=slot(d, st),
                cond=NOCOND,
                t={7: 0, 9: ONE},
            )
        add(FX_ON_LED, note(b + 8, 16), f'status {dn}: filter on', cmd=FILTER_ON, target=d, cond=NOCOND)
        add(
            FLOAT_OUT,
            note(b + 12, 16),
            f'status {dn}: filter value',
            cmd=FILTER,
            target=d,
            cond=NOCOND,
            t={7: 0, 9: ONE},
        )
        add(
            MODLED,
            note(b + 9, 16),
            f'status {dn}: FX destination',
            cmd=DEST[d],
            cond=NOCOND,
            t={7: 0, 9: 7, 10: 0, 11: 7},
        )
        for k, unit in enumerate(DECK_UNITS[d]):
            add(
                FLOAT_OUT,
                note(b + 10 + k, 16),
                f'status {dn}: dry/wet unit {unit + 1}',
                cmd=DRYWET_CMD,
                target=unit,
                cond=NOCOND,
                t={7: 0, 9: ONE},
            )


def set_light_values(entries_out: list[tuple]) -> None:
    """Set the on/off values of every light.

    The K3 ignores a repeated value on the same note (it keeps the last value, including its own button's 127),
    so every light turns on with 126 and off with 0.
    """
    for name, mt, _, _, tail, com in entries_out:
        if name.startswith('Ch16'):
            tail[10], tail[11] = (0, 7) if 'destination' in com else (0, 127)
            continue
        if mt == 1:
            tail[10], tail[11] = (126, 126) if 'steady light' in com else (0, 126)


def tsi_xml(entries_out: list[tuple], base: dict[str, bytes], version: str) -> str:
    """Serialize the assignments as a one-device .tsi file (standard Generic MIDI tables from the FLX4 base)."""
    dddc = dict(tlv(base['DDDC']))
    ddat = (
        mk('DDIF', base['DDIF'])
        + mk('DDIV', base['DDIV'])
        + mk('DDIC', s16(f'Xone K3 v{version}'))
        + mk('DDPT', s16(PORT) + s16(PORT))
        + mk('DDDC', mk('DDCI', dddc['DDCI']) + mk('DDCO', dddc['DDCO']))
    )
    cmas = struct.pack('>I', len(entries_out))
    dcbm = struct.pack('>I', len(entries_out))
    for i, (name, mapping_type, cmd, head, tail, com) in enumerate(entries_out):
        cmad = struct.pack('>12I', *head) + s16(com) + struct.pack(f'>{len(tail)}I', *tail)
        cmas += mk('CMAI', struct.pack('>III', i, mapping_type, cmd) + mk('CMAD', cmad))
        dcbm += mk('DCBM', struct.pack('>I', i) + s16(name))
    ddat += mk('DDCB', mk('CMAS', cmas) + mk('DCBM', dcbm)) + mk('DVST', base['DVST'])
    devi = s16('Generic MIDI') + mk('DDAT', ddat)
    blob = mk('DIOM', mk('DIOI', struct.pack('>I', 1)) + mk('DEVS', struct.pack('>I', 1) + mk('DEVI', devi)))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n<NIXML><TraktorSettings>'
        f'<Entry Name="DeviceIO.Config.Controller" Type="3" Value="{base64.b64encode(blob).decode()}"></Entry>\n'
        '</TraktorSettings></NIXML>\n'
    )


def main() -> None:
    """Run from the command line (see the module docstring)."""
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    flx4_path, out_path, version = sys.argv[1], sys.argv[2], sys.argv[3]
    donors, base = load_donors(flx4_path)
    mapping = Mapping(donors)
    add = mapping.add
    add_stems(add)
    add_top_encoders(add)
    add_faders(add)
    add_matrix(add)
    add_browser(add)
    add_play_sync(add)
    add_blue_layer(add)
    add_green_layer(add)
    add_effect_selectors(add)
    if os.environ.get('K3TEST'):
        add_test_entries(add)
    add_steady_lights(add)
    add_status(add)
    set_light_values(mapping.entries)
    xml = tsi_xml(mapping.entries, base, version)
    with open(out_path, 'w') as f:
        f.write(xml)
    print('entries', len(mapping.entries), 'bytes', len(xml))


if __name__ == '__main__':
    main()
