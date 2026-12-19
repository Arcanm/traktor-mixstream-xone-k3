"""Read and write the controller part of Traktor .tsi files.

A .tsi file is XML. Its controller mappings live in one entry, ``DeviceIO.Config.Controller``, as a base64 blob of
nested TLV chunks (4-byte ASCII tag, 4-byte big-endian length, payload)::

    DIOM > DEVS (count) > DEVI (name, DDAT: DDIF, DDIV, DDIC comment, DDPT ports, DDDC, DDCB, DVST)

``DDIC`` is the device name shown in Traktor's Controller Manager (for example "Xone K3 v1"). ``DDCB`` holds the
assignments: ``CMAS`` (count + CMAI entries with index, mapping type, command and a CMAD payload) and ``DCBM`` (the
MIDI name of each entry).

The same file lives in ``mixstream-pro-go/tools`` and ``xone-k3/tools`` so each folder works on its own;
keep the two copies identical.
"""

from __future__ import annotations

import base64
import re
import struct

CONTROLLER_ENTRY = re.compile(r'(<Entry Name="DeviceIO\.Config\.Controller" Type="3" Value=")([^"]*)(")')


def tlv(data: bytes, offset: int = 0) -> list[tuple[str, bytes]]:
    """Split ``data`` (from ``offset``) into a list of (tag, payload) chunks."""
    chunks = []
    while offset + 8 <= len(data):
        tag = data[offset : offset + 4].decode('ascii', 'replace')
        size = struct.unpack('>I', data[offset + 4 : offset + 8])[0]
        chunks.append((tag, data[offset + 8 : offset + 8 + size]))
        offset += 8 + size
    return chunks


def mk(tag: str, payload: bytes) -> bytes:
    """Build one TLV chunk."""
    return tag.encode() + struct.pack('>I', len(payload)) + payload


def s16(text: str) -> bytes:
    """Encode a string the way Traktor does: character count, then UTF-16 BE."""
    return struct.pack('>I', len(text)) + text.encode('utf-16-be')


def u16(data: bytes, offset: int) -> tuple[str, int]:
    """Decode a string written by :func:`s16`; return it and the offset just after it."""
    count = struct.unpack('>I', data[offset : offset + 4])[0]
    end = offset + 4 + 2 * count
    return data[offset + 4 : end].decode('utf-16-be'), end


def controller_blob(xml: str) -> tuple[re.Match, bytes]:
    """Find the controller entry in a .tsi text; return the regex match (group 2 = base64) and the decoded blob."""
    match = CONTROLLER_ENTRY.search(xml)
    if match is None:
        raise ValueError('DeviceIO.Config.Controller not found')
    return match, base64.b64decode(match.group(2))


def blob_of(path: str) -> bytes:
    """Return the controller blob of a .tsi file."""
    with open(path, encoding='utf-8', errors='replace') as f:
        return controller_blob(f.read())[1]


def devices(blob: bytes) -> list[tuple[str, dict[str, bytes]]]:
    """List the devices in a controller blob as (type name, {DDAT tag: payload})."""
    diom = dict(tlv(blob))['DIOM']
    devs = dict(tlv(diom))['DEVS']
    out = []
    for _, devi in tlv(devs, 4):
        name, offset = u16(devi, 0)
        out.append((name, dict(tlv(dict(tlv(devi, offset))['DDAT']))))
    return out


def entries(ddat: dict[str, bytes]) -> list[dict]:
    """List a device's assignments: index, mapping type, command, head/tail values, comment and MIDI name."""
    ddcb = dict(tlv(ddat['DDCB']))
    names = {}
    for _, payload in tlv(ddcb.get('DCBM', b'\0\0\0\0'), 4):
        index = struct.unpack('>I', payload[:4])[0]
        names[index] = u16(payload, 4)[0]
    result = []
    for _, payload in tlv(ddcb['CMAS'], 4):
        index, mapping_type, cmd = struct.unpack('>III', payload[:12])
        cmad = dict(tlv(payload, 12))['CMAD']
        head = list(struct.unpack('>12I', cmad[:48]))
        comment, offset = u16(cmad, 48)
        tail = list(struct.unpack(f'>{(len(cmad) - offset) // 4}I', cmad[offset:]))
        result.append(
            {
                'idx': index,
                'mt': mapping_type,
                'cmd': cmd,
                'head': head,
                'tail': tail,
                'com': comment,
                'name': names.get(index, ''),
            }
        )
    return result


def device_list(blob: bytes) -> tuple[list[tuple[str, bytes]], list[bytes]]:
    """Return the DIOM chunks and the raw DEVI payloads of a controller blob."""
    parts = tlv(dict(tlv(blob))['DIOM'])
    return parts, [payload for tag, payload in tlv(dict(parts)['DEVS'], 4) if tag == 'DEVI']


def device_comment(devi: bytes) -> str:
    """Return a device's name as shown in the Controller Manager (its DDIC string), or '' if it has none."""
    _, offset = u16(devi, 0)
    ddat = dict(tlv(dict(tlv(devi, offset))['DDAT']))
    return u16(ddat['DDIC'], 0)[0] if 'DDIC' in ddat else ''


def replace_devices(xml: str, prefix: str, new_devices: list[bytes]) -> tuple[str, list[bytes], list[bytes]]:
    """Drop every device whose name starts with ``prefix`` and append ``new_devices``.

    Other devices are kept as they are. Returns the new .tsi text and the device lists before and after.
    """
    match, blob = controller_blob(xml)
    parts, before = device_list(blob)
    after = [d for d in before if not device_comment(d).startswith(prefix)] + new_devices
    devs = struct.pack('>I', len(after)) + b''.join(mk('DEVI', d) for d in after)
    new_blob = mk('DIOM', b''.join(mk(tag, devs if tag == 'DEVS' else payload) for tag, payload in parts))
    xml = xml[: match.start(2)] + base64.b64encode(new_blob).decode() + xml[match.end(2) :]
    return xml, before, after
