import mido, sys, time
o = mido.open_output('Mixstream Prueba')
for tok in sys.argv[1:]:
    if tok.startswith('w'): time.sleep(float(tok[1:])); continue
    b = [int(x, 16) for x in tok.split(':')]
    o.send(mido.Message.from_bytes(b)); time.sleep(0.05)
time.sleep(0.2)
