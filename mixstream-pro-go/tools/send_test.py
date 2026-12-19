"""Sends test MIDI messages to the translator through its virtual port 'Mixstream Test'.
Each argument is a hex message like 92:0A:7F; 'w0.5' waits 0.5 s.
Usage: python send_test.py 92:0A:7F w0.1 92:0A:00
"""
import mido, sys, time
o = mido.open_output('Mixstream Test')
for tok in sys.argv[1:]:
    if tok.startswith('w'): time.sleep(float(tok[1:])); continue
    b = [int(x, 16) for x in tok.split(':')]
    o.send(mido.Message.from_bytes(b)); time.sleep(0.05)
time.sleep(0.2)
