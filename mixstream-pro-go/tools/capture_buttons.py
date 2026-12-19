"""Logs the console's messages to capture_buttons.log, skipping jog and pitch fader noise.
Usage: python capture_buttons.py <seconds>
"""
import mido,time,sys
i=mido.open_input('MIXSTREAM PRO GO')
t0=time.time(); f=open('capture_buttons.log','w')
while time.time()-t0<float(sys.argv[1]):
    for m in i.iter_pending():
        if m.type=='control_change' and m.control in (0x37,0x4D,0x1F,0x4B): continue
        f.write('%.3f %s\n'%(time.time()-t0,' '.join('%02X'%b for b in m.bytes()))); f.flush()
    time.sleep(0.001)
