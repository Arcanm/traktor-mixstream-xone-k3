"""Log what the translator sends to Traktor (virtual port 'Mixstream Traktor') to verify.log for 5 minutes.

Usage: python3 verify.py
"""

from __future__ import annotations

import time

import mido

PORT = 'Mixstream Traktor'
DURATION = 300  # seconds


def main() -> None:
    """Write one line per message: time and hex bytes."""
    end = time.time() + DURATION
    with mido.open_input(PORT) as port, open('verify.log', 'w', buffering=1) as log:
        while time.time() < end:
            for message in port.iter_pending():
                log.write(f'{time.time():.3f} {message.hex()}\n')
            time.sleep(0.001)


if __name__ == '__main__':
    main()
