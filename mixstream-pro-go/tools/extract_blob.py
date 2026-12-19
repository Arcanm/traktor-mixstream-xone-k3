"""Extract the controller blob (DeviceIO.Config.Controller) from a Traktor .tsi file.

build_tsi.py takes this binary blob from Traktor's factory templates (Pioneer DDJ-FLX4 and DDJ-T1),
not the .tsi file itself.

Usage: python3 extract_blob.py <file.tsi> <output.bin>
"""

from __future__ import annotations

import sys

from tsitools import blob_of


def main() -> None:
    """Write the decoded controller blob of argv[1] to argv[2]."""
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    source, target = sys.argv[1], sys.argv[2]
    try:
        data = blob_of(source)
    except ValueError:
        sys.exit('DeviceIO.Config.Controller not found in ' + source)
    with open(target, 'wb') as f:
        f.write(data)
    print('ok', len(data), 'bytes ->', target)


if __name__ == '__main__':
    main()
