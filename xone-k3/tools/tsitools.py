import struct, re, base64
def tlv(d, o=0):
    r = []
    while o + 8 <= len(d):
        t = d[o:o+4].decode('ascii', 'replace'); n = struct.unpack('>I', d[o+4:o+8])[0]
        r.append((t, d[o+8:o+8+n])); o += 8 + n
    return r
def mk(tag, p): return tag.encode() + struct.pack('>I', len(p)) + p
def s16(s): return struct.pack('>I', len(s)) + s.encode('utf-16-be')
def u16(p, o):
    n = struct.unpack('>I', p[o:o+4])[0]; return p[o+4:o+4+2*n].decode('utf-16-be'), o+4+2*n
def blob_of(path):
    x = open(path, encoding='utf-8', errors='replace').read()
    v = re.search(r'Name="DeviceIO.Config.Controller" Type="3" Value="([^"]*)"', x).group(1)
    return base64.b64decode(v)
def devices(blob):
    diom = dict(tlv(blob))['DIOM']; devs = dict(tlv(diom))['DEVS']
    out = []
    for t, d in tlv(devs, 4):
        nm, o = u16(d, 0); dd = dict(tlv(dict(tlv(d, o))['DDAT'])); out.append((nm, dd))
    return out
def entries(dd):
    cb = dict(tlv(dd['DDCB']))
    names = {}
    for t, p in tlv(cb.get('DCBM', b'\0\0\0\0'), 4):
        i = struct.unpack('>I', p[:4])[0]; names[i] = u16(p, 4)[0]
    res = []
    for t, p in tlv(cb['CMAS'], 4):
        idx, mt, cmd = struct.unpack('>III', p[:12])
        cmad = dict(tlv(p, 12))['CMAD']
        head = list(struct.unpack('>12I', cmad[:48])); com, o = u16(cmad, 48)
        tail = list(struct.unpack('>%dI' % ((len(cmad) - o) // 4), cmad[o:]))
        res.append(dict(idx=idx, mt=mt, cmd=cmd, head=head, tail=tail, com=com, name=names.get(idx, '')))
    return res
