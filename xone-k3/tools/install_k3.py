"""With Traktor CLOSED: replaces ONLY the device whose comment starts with 'Xone K3' with the one in the new .tsi
(or adds it). Audio, routing and any other controller (the Mixstream, for example) are left alone.
It also makes sure Traktor has 4 FX units (the K3 uses units 3 and 4), puts Reverb in units 3/4 if they are empty,
assigns unit 3 to Deck A and unit 4 to Deck B if they are not assigned, and puts unit 1 back in Insert mode.
Usage: python3 install_k3.py <Traktor Settings.tsi> <Xone-K3-vN.tsi>"""
import sys, re, base64, struct
sys.path.insert(0, sys.path[0])
from tsitools import tlv, mk, u16
SET, NEW = sys.argv[1], sys.argv[2]
def comment(devi):
    nm, o = u16(devi, 0)
    dd = dict(tlv(dict(tlv(devi, o))['DDAT']))
    return u16(dd['DDIC'], 0)[0] if 'DDIC' in dd else ''
def ctrl(xml):
    m = re.search(r'(<Entry Name="DeviceIO\.Config\.Controller" Type="3" Value=")([^"]*)(")', xml)
    return m, base64.b64decode(m.group(2))
def devlist(blob):
    parts = tlv(dict(tlv(blob))['DIOM'])
    return parts, [p for t, p in tlv(dict(parts)['DEVS'], 4) if t == 'DEVI']
xml = open(SET, encoding='utf-8').read()
new_devs = devlist(ctrl(open(NEW, encoding='utf-8').read())[1])[1]
m, blob = ctrl(xml)
parts, devl = devlist(blob)
kept = [d for d in devl if not comment(d).startswith('Xone K3')]
devl2 = kept + new_devs
devs = struct.pack('>I', len(devl2)) + b''.join(mk('DEVI', d) for d in devl2)
blob2 = mk('DIOM', b''.join(mk(t, devs if t == 'DEVS' else p) for t, p in parts))
xml = xml[:m.start(2)] + base64.b64encode(blob2).decode() + xml[m.end(2):]
# 4 FX units (the K3 uses units 3 and 4). Only changed when needed; units 1 and 2 are not touched.
def getv(name):
    m2 = re.search(r'<Entry Name="%s" Type="(\d+)" Value="([^"]*)"' % re.escape(name), xml)
    return m2 and (m2.group(1), m2.group(2))
def setv(name, value):
    global xml
    old = getv(name)
    if old and old[1] != value:
        xml = xml.replace('<Entry Name="%s" Type="%s" Value="%s"' % (name, old[0], old[1]),
                          '<Entry Name="%s" Type="%s" Value="%s"' % (name, old[0], value), 1)
        print('set', name, old[1], '->', value)
setv('Status.4 FX Units', '1')
sel = getv('Status.Effect 1 Select')
if sel:
    v = sel[1].split(';')
    for i in (2, 3):
        if v[i] == '0': v[i] = '21'   # Reverb in units 3 and 4 if they were empty
    setv('Status.Effect 1 Select', ';'.join(v))
u3 = getv('Status.Effect Unit 3 On'); u4 = getv('Status.Effect Unit 4 On')
if u3 and u3[1] == '0;0;0;0': setv('Status.Effect Unit 3 On', '1;0;0;0')
if u4 and u4[1] == '0;0;0;0': setv('Status.Effect Unit 4 On', '0;1;0;0')
# Unit 1 in Send mode (0) is silent with internal mixing: put it back in Insert (1), as it comes from the factory.
rt = getv('Status.Effect Routing')
if rt:
    v = rt[1].split(';')
    if v[0] == '0': v[0] = '1'
    setv('Status.Effect Routing', ';'.join(v))
open(SET, 'w', encoding='utf-8').write(xml)
print('before', [comment(d) for d in devl])
print('after ', [comment(d) for d in devl2])
