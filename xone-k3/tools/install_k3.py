"""Load the Xone:K3 mapping into 'Traktor Settings.tsi' (run it with Traktor CLOSED).

- Replaces ONLY the devices whose name starts with 'Xone K3' with the one in the new .tsi (or adds it).
  Audio, routing and any other controller (the Mixstream, for example) are left alone.
- Makes sure Traktor has 4 FX units (the K3 uses units 3 and 4), puts Reverb in units 3/4 if they are empty,
  assigns unit 3 to Deck A and unit 4 to Deck B if they are not assigned, and puts unit 1 back in Insert mode.

Usage: python3 install_k3.py <Traktor Settings.tsi> <Xone-K3-vN.tsi>
"""

from __future__ import annotations

import re
import sys

from tsitools import controller_blob, device_comment, device_list, replace_devices

DEVICE_PREFIX = 'Xone K3'
REVERB = '21'


class Settings:
    """The text of a 'Traktor Settings.tsi' with small get/set helpers for its entries."""

    def __init__(self, xml: str) -> None:
        """Wrap the .tsi text."""
        self.xml = xml

    def get(self, name: str) -> tuple[str, str] | None:
        """Return (type, value) of an entry, or None if it is not there."""
        match = re.search(rf'<Entry Name="{re.escape(name)}" Type="(\d+)" Value="([^"]*)"', self.xml)
        return (match.group(1), match.group(2)) if match else None

    def set(self, name: str, value: str) -> None:
        """Change an existing entry (entries that are missing are left alone) and print what changed."""
        old = self.get(name)
        if old and old[1] != value:
            entry_type, old_value = old
            self.xml = self.xml.replace(
                f'<Entry Name="{name}" Type="{entry_type}" Value="{old_value}"',
                f'<Entry Name="{name}" Type="{entry_type}" Value="{value}"',
                1,
            )
            print('set', name, old_value, '->', value)


def setup_fx_units(settings: Settings) -> None:
    """Turn on 4 FX units and prepare units 3 and 4 for the K3. Units 1 and 2 are not touched except unit 1's mode."""
    settings.set('Status.4 FX Units', '1')
    select = settings.get('Status.Effect 1 Select')
    if select:
        values = select[1].split(';')
        for unit in (2, 3):
            if values[unit] == '0':
                values[unit] = REVERB  # Reverb in units 3 and 4 if they were empty
        settings.set('Status.Effect 1 Select', ';'.join(values))
    unit3 = settings.get('Status.Effect Unit 3 On')
    unit4 = settings.get('Status.Effect Unit 4 On')
    if unit3 and unit3[1] == '0;0;0;0':
        settings.set('Status.Effect Unit 3 On', '1;0;0;0')  # unit 3 -> Deck A
    if unit4 and unit4[1] == '0;0;0;0':
        settings.set('Status.Effect Unit 4 On', '0;1;0;0')  # unit 4 -> Deck B
    # Unit 1 in Send mode (0) is silent with internal mixing: put it back in Insert (1), as it comes from the factory.
    routing = settings.get('Status.Effect Routing')
    if routing:
        values = routing[1].split(';')
        if values[0] == '0':
            values[0] = '1'
        settings.set('Status.Effect Routing', ';'.join(values))


def main() -> None:
    """Run from the command line (see the module docstring)."""
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    settings_path, mapping_path = sys.argv[1], sys.argv[2]
    with open(mapping_path, encoding='utf-8') as f:
        new_devices = device_list(controller_blob(f.read())[1])[1]
    with open(settings_path, encoding='utf-8') as f:
        xml = f.read()

    xml, before, after = replace_devices(xml, DEVICE_PREFIX, new_devices)
    settings = Settings(xml)
    setup_fx_units(settings)

    with open(settings_path, 'w', encoding='utf-8') as f:
        f.write(settings.xml)
    print('before', [device_comment(d) for d in before])
    print('after ', [device_comment(d) for d in after])


if __name__ == '__main__':
    main()
