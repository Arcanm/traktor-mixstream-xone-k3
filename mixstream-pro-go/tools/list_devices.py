"""List the controllers stored in a 'Traktor Settings.tsi' (useful to spot duplicates).

Usage: python3 list_devices.py <Traktor Settings.tsi>
"""

from __future__ import annotations

import struct
import sys

from tsitools import blob_of, devices, tlv, u16


def main() -> None:
    """Print one line per device: type | name | in port | out port | number of assignments."""
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for type_name, ddat in devices(blob_of(sys.argv[1])):
        name = u16(ddat['DDIC'], 0)[0] if 'DDIC' in ddat else ''
        in_port, offset = u16(ddat['DDPT'], 0)
        out_port, _ = u16(ddat['DDPT'], offset)
        count = struct.unpack('>I', dict(tlv(ddat['DDCB']))['CMAS'][:4])[0]
        print(type_name, '|', name, '| in:', in_port, '| out:', out_port, '| entries', count)


if __name__ == '__main__':
    main()
