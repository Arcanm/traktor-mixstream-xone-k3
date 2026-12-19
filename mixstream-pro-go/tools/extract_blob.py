"""Extracts the controller blob (DeviceIO.Config.Controller) from a Traktor .tsi file.

build_tsi.py takes this binary blob from Traktor's factory templates
(Pioneer DDJ-FLX4 and DDJ-T1), not the .tsi file itself.
Usage: python3 extract_blob.py <file.tsi> <output.bin>
"""
import base64, re, sys

xml = open(sys.argv[1], encoding='utf-8').read()
m = re.search(r'Name="DeviceIO\.Config\.Controller" Type="3" Value="([^"]*)"', xml)
if not m:
    sys.exit('DeviceIO.Config.Controller not found in ' + sys.argv[1])
data = base64.b64decode(m.group(1))
open(sys.argv[2], 'wb').write(data)
print('ok', len(data), 'bytes ->', sys.argv[2])
