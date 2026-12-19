"""Log everything the console sends (port MIXSTREAM PRO GO) to capture.log.

Usage: python3 monitor.py [seconds]   (default 600)
"""

from __future__ import annotations

import sys
import time

import mido

PORT = 'MIXSTREAM PRO GO'


def main() -> None:
    """Append one line per message to capture.log: time and hex bytes."""
    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 600
    end = time.time() + duration
    with mido.open_input(PORT) as port, open('capture.log', 'a', buffering=1) as log:
        log.write(f'# start {time.strftime("%H:%M:%S")}\n')
        while time.time() < end:
            for message in port.iter_pending():
                log.write(f'{time.time():.3f} {message.hex()}\n')
            time.sleep(0.001)
        log.write('# end\n')


if __name__ == '__main__':
    main()
