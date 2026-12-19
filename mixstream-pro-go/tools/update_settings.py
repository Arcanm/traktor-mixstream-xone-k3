"""Load the Mixstream mapping into 'Traktor Settings.tsi' (run it with Traktor CLOSED).

- Replaces every 'Mixstream Pro Go ...' controller with the one from the new .tsi (or adds it),
  so the mapping is never loaded twice. Other controllers are left alone.
- Sets the audio device to MIXSTREAM PRO GO Audio, Master on outputs 1/2 and Monitor (headphones) on 3/4.

Usage: python3 update_settings.py <Traktor Settings.tsi> <Mixstream-Pro-Go-vN.tsi> [--keep-audio]
  --keep-audio   only swap the controller; leave the audio device and routing as they are
"""

from __future__ import annotations

import re
import sys

from tsitools import controller_blob, device_comment, device_list, replace_devices

DEVICE_PREFIX = 'Mixstream Pro Go'
AUDIO_SETTINGS = (  # (entry, value, type)
    ('Audio.DeviceName.Mac', 'MIXSTREAM PRO GO Audio', 3),
    ('Routing.Out.Internal.Master.Left', 0, 1),
    ('Routing.Out.Internal.Master.Right', 1, 1),
    ('Routing.Out.Internal.Monitor.Left', 2, 1),
    ('Routing.Out.Internal.Monitor.Right', 3, 1),
)


def set_entry(xml: str, name: str, value: object, entry_type: int) -> str:
    """Set (or add) a settings entry and return the new .tsi text."""
    pattern = rf'<Entry Name="{re.escape(name)}" Type="\d+" Value="[^"]*"'
    entry = f'<Entry Name="{name}" Type="{entry_type}" Value="{value}"'
    if re.search(pattern, xml):
        return re.sub(pattern, entry, xml)
    return xml.replace('</TraktorSettings>', entry + '></Entry>\n</TraktorSettings>')


def main() -> None:
    """Run from the command line (see the module docstring)."""
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    settings_path, mapping_path = sys.argv[1], sys.argv[2]
    keep_audio = '--keep-audio' in sys.argv[3:]

    with open(mapping_path, encoding='utf-8') as f:
        new_device = device_list(controller_blob(f.read())[1])[1][0]
    with open(settings_path, encoding='utf-8') as f:
        xml = f.read()

    xml, before, after = replace_devices(xml, DEVICE_PREFIX, [new_device])
    if not keep_audio:
        for name, value, entry_type in AUDIO_SETTINGS:
            xml = set_entry(xml, name, value, entry_type)

    with open(settings_path, 'w', encoding='utf-8') as f:
        f.write(xml)
    removed = len(before) + 1 - len(after)
    print('devices before', len(before), 'removed', removed, 'now', len(after), '| new:', device_comment(new_device))


if __name__ == '__main__':
    main()
