"""Log the console's messages to capture_buttons.log, skipping jog and pitch fader noise.

Usage: python3 capture_buttons.py <seconds>
"""

from __future__ import annotations

import sys
import time

import mido

PORT = 'MIXSTREAM PRO GO'
NOISY_CCS = (0x37, 0x4D, 0x1F, 0x4B)  # jog position MSB/LSB, pitch fader MSB/LSB


def main() -> None:
    """Write one line per message: seconds since start and hex bytes."""
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    duration = float(sys.argv[1])
    start = time.time()
    with mido.open_input(PORT) as port, open('capture_buttons.log', 'w', buffering=1) as log:
        while time.time() - start < duration:
            for message in port.iter_pending():
                if message.type == 'control_change' and message.control in NOISY_CCS:
                    continue
                hex_bytes = ' '.join(f'{b:02X}' for b in message.bytes())
                log.write(f'{time.time() - start:.3f} {hex_bytes}\n')
            time.sleep(0.001)


if __name__ == '__main__':
    main()
