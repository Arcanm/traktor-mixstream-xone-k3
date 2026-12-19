"""Build Mixstream-Pro-Go-vN.tsi: one Generic MIDI device for Traktor Pro 4.

Every assignment is cloned from an entry of Traktor's factory templates (Pioneer DDJ-FLX4 and DDJ-T1, both Generic
MIDI) and then retargeted, because a .tsi entry has many undocumented fields that are safer copied than invented.

Usage: python3 build_tsi.py <ddj-flx4.bin> <output.tsi> <ddj-t1.bin>
The .bin files are the controller blobs of the factory .tsi files (see extract_blob.py). The templates belong to
Native Instruments and are not in this repo.
Needs py-ni-traktor-tsi (https://github.com/troshab/py-ni-traktor-tsi).
"""

from __future__ import annotations

import base64
import struct
import sys
from typing import Callable

from traktor_tsi.tlv import build_tlv, find_chunk, parse_tlv

DEVICE_NAME = 'Mixstream Pro Go v1'
PORT = 'Mixstream Traktor'  # the translator's virtual port, used as In and Out port
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

# Donor devices inside the DDJ-FLX4 template, by index.
D0, D3, D5 = 0, 3, 5
NOCOND = (0, 0)  # condition that removes the donor's modifier condition
SHIFT = 2548  # Modifier #1 = Shift
VIEW = 2554  # Modifier #7 = View button state (0 Mixer, 1 Parallel)

# DDCI (input) definitions patched into the template's table
DEF7 = bytes.fromhex('000000070000000042fe000000000001ffffffff')  # default 7-bit control
ENC3F = bytes.fromhex('000000070000000042fe000000000000ffffffff')  # relative encoder, 3Fh/41h
BIT14 = bytes.fromhex('0000000700000000467ffc0000000001ffffffff')  # 14-bit control

Donor = tuple  # (mapping type, command, head values, tail values)


def note(ch: int, n: int) -> str:
    """Return Traktor's name for a MIDI note, for example 'Ch03.Note.A#-1'."""
    return f'Ch{ch:02d}.Note.{NOTES[n % 12]}{n // 12 - 1}'


def cc(ch: int, n: int) -> str:
    """Return Traktor's name for a MIDI CC, for example 'Ch16.CC.005'."""
    return f'Ch{ch:02d}.CC.{n:03d}'


def s16(text: str) -> bytes:
    """Encode a string the way Traktor does: character count, then UTF-16 BE."""
    return struct.pack('>I', len(text)) + text.encode('utf-16-be')


def u16(data: bytes, offset: int) -> tuple[str, int]:
    """Decode a string written by :func:`s16`; return it and the offset just after it."""
    count = struct.unpack('>I', data[offset : offset + 4])[0]
    return data[offset + 4 : offset + 4 + 2 * count].decode('utf-16-be'), offset + 4 + 2 * count


def device_tables(blob: bytes) -> list[dict[str, bytes]]:
    """Return the DDAT chunks ({tag: payload}) of every device in a controller blob."""
    diom = find_chunk(parse_tlv(blob), 'DIOM')
    devs = find_chunk(parse_tlv(diom), 'DEVS')
    tables = []
    for _, devi, _ in parse_tlv(devs, 4):
        _, offset = u16(devi, 0)
        ddat = find_chunk(parse_tlv(devi, offset), 'DDAT')
        tables.append({tag: payload for tag, payload, _ in parse_tlv(ddat)})
    return tables


def read_donors(ddat: dict[str, bytes]) -> list[Donor]:
    """Return a device's assignments as donors: (mapping type, command, head values, tail values)."""
    ddcb = {tag: payload for tag, payload, _ in parse_tlv(ddat['DDCB'])}
    donors = []
    for _, cmai, _ in parse_tlv(ddcb['CMAS'], 4):
        _, mapping_type, cmd = struct.unpack('>III', cmai[:12])
        cmad = find_chunk(parse_tlv(cmai, 12), 'CMAD')
        head = list(struct.unpack('>12I', cmad[:48]))
        _, offset = u16(cmad, 48)
        tail = list(struct.unpack(f'>{(len(cmad) - offset) // 4}I', cmad[offset:]))
        donors.append((mapping_type, cmd, head, tail))
    return donors


class Mapping:
    """The list of assignments being built."""

    def __init__(self, donors: dict[tuple, Donor]) -> None:
        """Start an empty mapping that clones from ``donors`` (key -> donor)."""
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
        invert: int | None = None,
        cond2: tuple[int, int] | None = None,
        interaction: int | None = None,
        h: dict[int, int] | None = None,
        t: dict[int, int] | None = None,
    ) -> None:
        """Clone ``donor`` as a new assignment for MIDI control ``name``.

        cmd: Traktor command id; target: deck/unit (head[3]); value: value sent (head[11]);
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
        if cond is not None:
            tail[0], tail[1], tail[2] = cond[0], 0, cond[1]
        if cond2 is not None:
            tail[3], tail[4], tail[5] = cond2[0], 0, cond2[1]
        if interaction is not None:
            head[2] = interaction
        for i, v in (h or {}).items():
            head[i] = v
        for i, v in (t or {}).items():
            tail[i] = v
        self.entries.append((name, mapping_type, cmd if cmd is not None else donor_cmd, head, tail, comment))


def add_deck_controls(add: Callable[..., None]) -> None:
    """Both decks: transport, jog, pitch, pads (through the translator), scratch, FX toggle, channel strip, load."""
    for deck, ch, mch, tgt in ((1, 3, 1, 0), (2, 4, 2, 1)):
        deck_label = f'Deck {deck}: '
        # Transport
        add((D3, 0), note(ch, 0x0A), deck_label + 'Play', target=tgt, cond=(SHIFT, 0))
        add(
            (D3, 6),
            note(ch, 0x0A),
            deck_label + 'Stutter (Shift+Play = CUP from cue)',
            cmd=204,
            target=tgt,
            cond=(SHIFT, 1),
        )
        add((D3, 1), note(ch, 0x0A), deck_label + 'Play LED', target=tgt)
        add((D3, 6), note(ch, 0x09), deck_label + 'Cue', target=tgt, cond=(SHIFT, 0))
        add((D3, 2), note(ch, 0x09), deck_label + 'Cue LED', target=tgt)
        add((D3, 8), note(ch, 0x08), deck_label + 'Sync', target=tgt, cond=(SHIFT, 0))
        add((D3, 33), note(ch, 0x08), deck_label + 'Sync LED', target=tgt)
        add((D3, 27), note(ch, 0x08), deck_label + 'Keylock (Shift+Sync)', target=tgt, cond=(SHIFT, 1))
        add((D5, 28), note(ch, 0x1C), deck_label + 'Shift')
        # Jog (the translator sends CC 55 relative 3Fh/41h) and touch
        add((D3, 3), cc(ch, 0x37), deck_label + 'Jog Turn (via translator)', target=tgt)
        add(
            (D3, 34),
            note(ch, 0x21),
            deck_label + 'Jog Touch (scratch)',
            target=tgt,
            cond=(2551 if deck == 1 else 2552, 0),
        )
        # 14-bit pitch fader (the translator sends the LSB on CC 63); no soft takeover: tempo follows the fader
        add((D3, 5), cc(ch, 63) + '+' + cc(ch, 0x1F), deck_label + 'Tempo Fader', target=tgt, h={1: 0})
        # Pads: handled by the translator (mode, bank, Shift). Traktor only receives "virtual notes"
        # on channel 11 (deck 1) / 12 (deck 2) and sends the state back (hot cues, loop active) on the same channel.
        vch = 11 if deck == 1 else 12
        pad_label = deck_label + 'Pads (via translator): '
        for j in range(8):
            add((D0, 0), note(vch, j), pad_label + f'Hotcue {j + 1}', target=tgt, value=j, cond=NOCOND)
            add((D0, 8), note(vch, 8 + j), pad_label + f'Delete Hotcue {j + 1}', target=tgt, value=j, cond=NOCOND)
            add(
                ('t1', 0, 127),
                note(vch, 64 + j),
                pad_label + f'Hotcue state {j + 1}',
                cmd=2333 + j,
                target=tgt,
                cond=NOCOND,
            )
            add(
                ('t1', 0, 127),
                note(vch, 72 + j),
                pad_label + f'Hotcue {j + 1} is loop',
                cmd=2333 + j,
                target=tgt,
                cond=NOCOND,
                t={7: 5, 9: 5},
            )
        add((D3, 10), note(vch, 16), pad_label + 'Loop In', target=tgt, cond=NOCOND)
        add((D3, 17), note(vch, 17), pad_label + 'Loop Out', target=tgt, cond=NOCOND)
        # Saved Loop = manual loop (via translator)
        add((D3, 14), note(vch, 91), pad_label + 'Loop half', target=tgt, cond=NOCOND)
        add((D3, 15), note(vch, 92), pad_label + 'Loop double', target=tgt, cond=NOCOND)
        add((D3, 37), note(vch, 93), pad_label + 'Loop on/off', target=tgt, cond=NOCOND)
        # Direct pitch range (via translator, Engine ranges): note 110+v = Tempo Range value v
        for v_ in range(14):
            add(
                (D0, 49),
                note(vch, 110 + v_),
                deck_label + f'Pitch range value {v_} (via translator)',
                cmd=19,
                target=tgt,
                value=v_,
                cond=NOCOND,
                t={9: 13},
            )
        # Smart scratch: the translator turns Flux on while you touch the jog
        # (cmd 2350 = Flux Mode, taken from the factory Reloop READY mapping)
        add(
            (D0, 49),
            note(vch, 100),
            deck_label + 'Flux on (smart scratch, via translator)',
            cmd=2350,
            target=tgt,
            value=1,
            cond=NOCOND,
            t={9: 1},
        )
        add(
            (D0, 49),
            note(vch, 101),
            deck_label + 'Flux off (smart scratch, via translator)',
            cmd=2350,
            target=tgt,
            value=0,
            cond=NOCOND,
            t={9: 1},
        )
        for n_, ds, dj, nm_ in ((96, 37, 45, '-4'), (97, 38, 46, '+4'), (98, 39, 47, '-8'), (99, 40, 48, '+8')):
            add((D0, ds), note(vch, n_), pad_label + f'Beatjump {nm_} (size)', target=tgt, cond=NOCOND)
            add((D0, dj), note(vch, n_), pad_label + f'Beatjump {nm_}', target=tgt, cond=NOCOND)
        add((D0, 49), note(vch, 18), pad_label + 'Loop off', cmd=202, target=tgt, value=0, cond=NOCOND, t={9: 1})
        add(('t1', 0, 42), note(vch, 80), pad_label + 'Loop active state', cmd=202, target=tgt, cond=NOCOND)
        for k in range(11):  # 0=1/32 ... 5=1 beat ... 10=32
            add((D3, 12), note(vch, 20 + k), pad_label + f'Auto Loop size {k}', target=tgt, value=k, cond=NOCOND)
            add((D0, 169), note(vch, 40 + k), pad_label + f'Roll {k}', target=tgt, cond=NOCOND)
            add((D0, 173), note(vch, 40 + k), pad_label + f'Roll {k} (loop set)', target=tgt, cond=NOCOND)
            add((D0, 177), note(vch, 40 + k), pad_label + f'Roll {k} (size)', target=tgt, value=k, cond=NOCOND)
        # Shift+Cue = track start; Cue only without Shift
        add((D3, 7), note(ch, 0x09), deck_label + 'Track start (Shift+Cue)', target=tgt, cond=(SHIFT, 1))
        # Pitch Bend -/+
        add(
            (D5, 28),
            note(ch, 0x1D),
            deck_label + 'Pitch Bend -',
            cmd=406,
            target=tgt,
            value=0xFFFFFFFF,
            cond=(SHIFT, 0),
            t={7: 0xFFFFFFFF, 9: 1},
        )
        add(
            (D5, 28),
            note(ch, 0x1E),
            deck_label + 'Pitch Bend +',
            cmd=406,
            target=tgt,
            value=1,
            cond=(SHIFT, 0),
            t={7: 0xFFFFFFFF, 9: 1},
        )
        add(
            (D5, 28),
            note(ch, 0x1D),
            deck_label + 'Pitch range down (Shift+Bend -)',
            cmd=19,
            target=tgt,
            interaction=6,
            h={9: 0, 11: 0},
            cond=(SHIFT, 1),
            t={7: 0, 9: 0xD},
        )
        add(
            (D5, 28),
            note(ch, 0x1E),
            deck_label + 'Pitch range up (Shift+Bend +)',
            cmd=19,
            target=tgt,
            interaction=5,
            h={9: 0, 11: 0},
            cond=(SHIFT, 1),
            t={7: 0, 9: 0xD},
        )
        # Scratch Mode (button under the jog): per-deck modifier, 0 = scratch on (default)
        scratch_mod = 2551 if deck == 1 else 2552
        add((D3, 29), note(ch, 0x23), deck_label + 'Scratch Mode off', cmd=scratch_mod, cond=(scratch_mod, 0))
        add((D3, 30), note(ch, 0x23), deck_label + 'Scratch Mode on', cmd=scratch_mod, cond=(scratch_mod, 1))
        add(
            (D3, 32),
            note(ch, 0x23),
            deck_label + 'LED Scratch Mode',
            cmd=scratch_mod,
            cond=NOCOND,
            t={7: 0, 9: 0, 10: 1},
        )
        # FX: deck toggle = that deck's FX Unit On (1 = away from you, latched; 2 = toward you, momentary)
        fxch = 5 if deck == 1 else 6
        add(
            (2, 0),
            note(fxch, 0x04),
            deck_label + f'Effects Toggle: FX Unit {deck} On',
            cmd=369,
            target=tgt,
            interaction=2,
            cond=NOCOND,
            cond2=(0, 0),
        )
        add(
            ('t1', 0, 295),
            note(fxch, 0x04),
            deck_label + 'Effects Toggle: effect 1 On',
            target=tgt,
            interaction=2,
            cond=NOCOND,
        )
        add(
            ('t1', 0, 0),
            note(fxch, 0x04),
            deck_label + 'Effects Toggle: Dry/Wet 60%',
            target=tgt,
            cond=NOCOND,
            h={1: 0, 2: 3, 9: 1, 11: 0x3F19999A},
        )
        add(
            (D5, 42),
            note(fxch, 0x04),
            deck_label + f'Effects Toggle: assign FX Unit {deck} to channel',
            cmd=321 if deck == 1 else 322,
            target=tgt,
            cond=NOCOND,
        )
        # Channel mixer
        add((D5, 5), cc(mch, 0x03), deck_label + 'Gain (Channel Level)', target=tgt)
        add((D5, 7), cc(mch, 0x04), deck_label + 'EQ High', target=tgt)
        add((D5, 9), cc(mch, 0x06), deck_label + 'EQ Mid', target=tgt)
        add((D5, 11), cc(mch, 0x08), deck_label + 'EQ Low', target=tgt)
        add((D5, 13), cc(mch, 0x0B), deck_label + 'Filter (Mixer FX)', target=tgt, cond=NOCOND, invert=0)
        add((D5, 42), cc(mch, 0x0B), deck_label + 'Mixer FX On when Filter moves', target=tgt, cond=NOCOND)
        add((D5, 25), cc(mch, 0x0E), deck_label + 'Channel Fader', target=tgt)
        add((D5, 17), note(mch, 0x0D), deck_label + 'Headphone Preview', target=tgt)
        add((D5, 19), note(mch, 0x0D), deck_label + 'Headphone Preview LED', target=tgt)
        # Browser: Load
        add((D5, 1), note(16, deck), deck_label + 'Load', target=tgt)
        # Instant double (double tap on Load, via translator): copies the other deck
        add(
            (D5, 1),
            note(vch, 120),
            deck_label + 'Instant double (via translator)',
            cmd=2402 if deck == 1 else 2401,
            target=tgt,
            cond=NOCOND,
        )


def add_global_controls(add: Callable[..., None]) -> None:
    """Crossfader, headphones, Lighting / Control Center, browser, View and FX select."""
    NS = (SHIFT, 0)  # noqa: N806 (short name keeps the table readable)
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
    # Traktor layouts (Layout Manager): 0 Essential, 1 Extended, 2 Browser, 3 Mixer, 4 Parallel, 5 Preparation
    # View states: 0 Mixer, 1 Parallel, 2 Browser (came from Mixer), 3 Browser (came from Parallel)
    add((D0, 49), note(16, 0x10), 'View: layout Parallel', cmd=4208, value=4, cond=(VIEW, 0), cond2=NS, t={9: 5})
    add((D0, 49), note(16, 0x10), 'View: Parallel state', cmd=VIEW, value=1, cond=(VIEW, 0), cond2=NS)
    add((D0, 49), note(16, 0x10), 'View: layout Mixer', cmd=4208, value=3, cond=(VIEW, 1), cond2=NS, t={9: 5})
    add((D0, 49), note(16, 0x10), 'View: Mixer state', cmd=VIEW, value=0, cond=(VIEW, 1), cond2=NS)
    add((D0, 49), note(16, 0x10), 'View: back to Mixer', cmd=4208, value=3, cond=(VIEW, 2), cond2=NS, t={9: 5})
    add((D0, 49), note(16, 0x10), 'View: Mixer state (from browser)', cmd=VIEW, value=0, cond=(VIEW, 2), cond2=NS)
    add((D0, 49), note(16, 0x10), 'View: back to Parallel', cmd=4208, value=4, cond=(VIEW, 3), cond2=NS, t={9: 5})
    add((D0, 49), note(16, 0x10), 'View: Parallel state (from browser)', cmd=VIEW, value=1, cond=(VIEW, 3), cond2=NS)
    for v_from, v_to in ((0, 2), (1, 3)):
        add(
            (D0, 49),
            note(16, 0x10),
            'Shift+View: layout Browser',
            cmd=4208,
            value=2,
            cond=(VIEW, v_from),
            cond2=(SHIFT, 1),
            t={9: 5},
        )
        add(
            (D0, 49),
            note(16, 0x10),
            'Shift+View: Browser state',
            cmd=VIEW,
            value=v_to,
            cond=(VIEW, v_from),
            cond2=(SHIFT, 1),
        )
    for n, (label, fxid) in enumerate((('Echo (Delay T3)', 8), ('Flanger', 3), ('Delay', 1), ('Phaser', 15))):
        for unit in (0, 1):
            add(
                (D0, 81),
                note(5, n),
                f'FX Select {label} -> FX Unit {unit + 1}',
                target=unit,
                value=fxid,
                cond=NOCOND,
            )
        add((D3, 32), note(5, n), f'LED FX Select {label}', cmd=362, target=0, cond=NOCOND, t={7: fxid, 9: fxid, 10: 1})


def controller_tables(base: dict[str, bytes]) -> bytes:
    """Build DDDC: the template's input/output definitions with the jog, encoder and 14-bit pitch fixes."""

    def table(tag: str) -> list[list]:
        items = []
        for _, payload, _ in parse_tlv(find_chunk(parse_tlv(base['DDDC']), tag), 4):
            name, offset = u16(payload, 0)
            items.append([name, payload[offset:]])
        return items

    def build_table(tag: str, items: list[list]) -> bytes:
        body = b''.join(build_tlv('DCDT', s16(name) + payload) for name, payload in items)
        return build_tlv(tag, struct.pack('>I', len(items)) + body)

    ddci = table('DDCI')
    ddco = table('DDCO')
    index = {name: i for i, (name, _) in enumerate(ddci)}
    for ch in (3, 4):
        ddci[index[cc(ch, 0x37)]][1] = ENC3F  # jog: relative steps from the translator
        ddci.append([cc(ch, 63) + '+' + cc(ch, 0x1F), BIT14])  # pitch fader: CC 63 (LSB) + CC 31 (MSB)
    for name in ('Ch01.CC.033', 'Ch01.CC.034', 'Ch01.CC.035', 'Ch01.CC.038', 'Ch01.CC.041'):
        ddci[index[name]][1] = DEF7  # the FLX4 jog CCs go back to the default
    return build_table('DDCI', ddci) + build_table('DDCO', ddco)


def tsi_xml(entries: list[tuple], base: dict[str, bytes]) -> str:
    """Serialize the assignments as a one-device .tsi file."""
    cmas = struct.pack('>I', len(entries))
    dcbm = struct.pack('>I', len(entries))
    for i, (name, mapping_type, cmd, head, tail, comment) in enumerate(entries):
        cmad = struct.pack('>12I', *head) + s16(comment) + struct.pack(f'>{len(tail)}I', *tail)
        cmas += build_tlv('CMAI', struct.pack('>III', i, mapping_type, cmd) + build_tlv('CMAD', cmad))
        dcbm += build_tlv('DCBM', struct.pack('>I', i) + s16(name))
    ddat = (
        build_tlv('DDIF', base['DDIF'])
        + build_tlv('DDIV', base['DDIV'])
        + build_tlv('DDIC', s16(DEVICE_NAME))
        + build_tlv('DDPT', s16(PORT) + s16(PORT))
        + build_tlv('DDDC', controller_tables(base))
        + build_tlv('DDCB', build_tlv('CMAS', cmas) + build_tlv('DCBM', dcbm))
        + build_tlv('DVST', base['DVST'])
    )
    devi = s16('Generic MIDI') + build_tlv('DDAT', ddat)
    devs = build_tlv('DEVS', struct.pack('>I', 1) + build_tlv('DEVI', devi))
    blob = build_tlv('DIOM', build_tlv('DIOI', struct.pack('>I', 1)) + devs)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="no" ?>\n<NIXML><TraktorSettings>'
        f'<Entry Name="DeviceIO.Config.Controller" Type="3" Value="{base64.b64encode(blob).decode()}"></Entry>\n'
        '</TraktorSettings></NIXML>\n'
    )


def main() -> None:
    """Run from the command line (see the module docstring)."""
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    flx4_path, out_path, t1_path = sys.argv[1], sys.argv[2], sys.argv[3]
    with open(flx4_path, 'rb') as f:
        flx4 = device_tables(f.read())
    with open(t1_path, 'rb') as f:
        t1 = device_tables(f.read())
    donors: dict[tuple, Donor] = {}
    for di in range(6):
        for k, donor in enumerate(read_donors(flx4[di])):
            donors[(di, k)] = donor
    for di, ddat in enumerate(t1):
        for k, donor in enumerate(read_donors(ddat)):
            if len(donor[3]) != 17:
                raise ValueError(f'unexpected DDJ-T1 entry layout ({di}, {k})')
            donors[('t1', di, k)] = donor

    mapping = Mapping(donors)
    add_deck_controls(mapping.add)
    add_global_controls(mapping.add)
    xml = tsi_xml(mapping.entries, flx4[3])
    with open(out_path, 'w') as f:
        f.write(xml)
    print('entries', len(mapping.entries), 'bytes', len(xml))


if __name__ == '__main__':
    main()
