"""Lists the controllers stored in a 'Traktor Settings.tsi' (useful to spot duplicates).
Usage: python3 list_devices.py <Traktor Settings.tsi>
"""
import sys,re,base64,struct
x=open(sys.argv[1],encoding='utf-8').read()
v=re.search(r'Name="DeviceIO.Config.Controller" Type="3" Value="([^"]*)"',x).group(1); b=base64.b64decode(v)
def tlv(d,o=0):
    r=[]
    while o+8<=len(d):
        t=d[o:o+4].decode(); n=struct.unpack('>I',d[o+4:o+8])[0]; r.append((t,d[o+8:o+8+n])); o+=8+n
    return r
def u16(p,o):
    n=struct.unpack('>I',p[o:o+4])[0]; return p[o+4:o+4+2*n].decode('utf-16-be'),o+4+2*n
diom=dict(tlv(b))['DIOM']; devs=dict(tlv(diom))['DEVS']
for t,d in tlv(devs,4):
    nm,o=u16(d,0); dd=dict(tlv(dict(tlv(d,o))['DDAT']))
    c=u16(dd['DDIC'],0)[0] if 'DDIC' in dd else ''
    pi,o2=u16(dd['DDPT'],0); po,_=u16(dd['DDPT'],o2)
    cb=dict(tlv(dd['DDCB'])); n=struct.unpack('>I',cb['CMAS'][:4])[0]
    print(nm,'|',c,'| in:',pi,'| out:',po,'| entries',n)
