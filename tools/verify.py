"""Logs what the translator sends to Traktor (virtual port 'Mixstream Traktor') to verify.log for 5 minutes.
"""
import mido, time
end=time.time()+300
with mido.open_input('Mixstream Traktor') as p, open('verify.log','w',buffering=1) as f:
    while time.time()<end:
        for m in p.iter_pending(): f.write('%.3f %s\n'%(time.time(), m.hex()))
        time.sleep(0.001)
