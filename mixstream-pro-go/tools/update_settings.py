"""Updates 'Traktor Settings.tsi' (with Traktor CLOSED):
- Audio device MIXSTREAM PRO GO Audio, Master 1/2 and Monitor (headphones) 3/4.
- Replaces every 'Mixstream Pro Go ...' controller with the one from the new .tsi (or adds it),
  so the mapping is never loaded twice.
Usage: python3 update_settings.py <Traktor Settings.tsi> <Mixstream-Pro-Go-vN.tsi> [--keep-audio]
  --keep-audio   only swap the controller; leave the audio device and routing as they are
"""
import sys, re, base64, struct

SET, NEW = sys.argv[1], sys.argv[2]
KEEP_AUDIO = '--keep-audio' in sys.argv[3:]

def tlv(data, off=0):
    out = []
    while off + 8 <= len(data):
        tag = data[off:off+4].decode('ascii'); n = struct.unpack('>I', data[off+4:off+8])[0]
        out.append((tag, data[off+8:off+8+n])); off += 8 + n
    return out
def mk(tag, p): return tag.encode() + struct.pack('>I', len(p)) + p
def u16(p, o):
    n = struct.unpack('>I', p[o:o+4])[0]; return p[o+4:o+4+2*n].decode('utf-16-be'), o+4+2*n
def comment(devi):
    nm, o = u16(devi, 0)
    for t, p in tlv(devi, o):
        if t == 'DDAT':
            for t2, p2 in tlv(p):
                if t2 == 'DDIC': return u16(p2, 0)[0]
    return ''
def ctrl_blob(xml):
    m = re.search(r'(<Entry Name="DeviceIO\.Config\.Controller" Type="3" Value=")([^"]*)(")', xml)
    return m, base64.b64decode(m.group(2))
def devices(blob):
    diom = dict(tlv(blob))['DIOM']; parts = tlv(diom)
    devs = dict(parts)['DEVS']
    return parts, [p for t, p in tlv(devs, 4) if t == 'DEVI']

xml = open(SET, encoding='utf-8').read()
new_xml = open(NEW, encoding='utf-8').read()
_, newblob = ctrl_blob(new_xml)
new_dev = devices(newblob)[1][0]

m, blob = ctrl_blob(xml)
parts, devl = devices(blob)
kept = [d for d in devl if not comment(d).startswith('Mixstream Pro Go')]
removed = len(devl) - len(kept)
devl2 = kept + [new_dev]
devs = struct.pack('>I', len(devl2)) + b''.join(mk('DEVI', d) for d in devl2)
diom = b''.join(mk(t, devs if t == 'DEVS' else p) for t, p in parts)
blob2 = mk('DIOM', diom)
xml = xml[:m.start(2)] + base64.b64encode(blob2).decode() + xml[m.end(2):]

def setv(name, value, typ):
    global xml
    pat = r'<Entry Name="%s" Type="\d+" Value="[^"]*"' % re.escape(name)
    rep = '<Entry Name="%s" Type="%s" Value="%s"' % (name, typ, value)
    if re.search(pat, xml):
        xml = re.sub(pat, rep, xml)
    else:
        xml = xml.replace('</TraktorSettings>', rep + '></Entry>\n</TraktorSettings>')
if not KEEP_AUDIO:
    setv('Audio.DeviceName.Mac', 'MIXSTREAM PRO GO Audio', 3)
    setv('Routing.Out.Internal.Master.Left', 0, 1)
    setv('Routing.Out.Internal.Master.Right', 1, 1)
    setv('Routing.Out.Internal.Monitor.Left', 2, 1)
    setv('Routing.Out.Internal.Monitor.Right', 3, 1)
open(SET, 'w', encoding='utf-8').write(xml)
print('devices before', len(devl), 'removed', removed, 'now', len(devl2), '| new:', comment(new_dev))
