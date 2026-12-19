"""Send test MIDI messages to the translator through its virtual port 'Mixstream Test'.

Each argument is a hex message like 92:0A:7F; 'w0.5' waits 0.5 s.
Usage: python3 send_test.py 92:0A:7F w0.1 92:0A:00
"""

from __future__ import annotations

import sys
import time

import mido

PORT = 'Mixstream Test'


def main() -> None:
    """Send the messages given on the command line, 50 ms apart."""
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    with mido.open_output(PORT) as port:
        for token in sys.argv[1:]:
            if token.startswith('w'):
                time.sleep(float(token[1:]))
                continue
            port.send(mido.Message.from_bytes([int(x, 16) for x in token.split(':')]))
            time.sleep(0.05)
        time.sleep(0.2)


if __name__ == '__main__':
    main()
