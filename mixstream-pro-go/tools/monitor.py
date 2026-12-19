"""Logs everything the console sends (port MIXSTREAM PRO GO) to capture.log.
Usage: python monitor.py [seconds]   (default 600)
"""
import mido, time, sys
dur = float(sys.argv[1]) if len(sys.argv) > 1 else 600
end = time.time() + dur
with mido.open_input('MIXSTREAM PRO GO') as p, open('capture.log', 'a', buffering=1) as f:
    f.write('# start %s\n' % time.strftime('%H:%M:%S'))
    while time.time() < end:
        for m in p.iter_pending():
            f.write('%.3f %s\n' % (time.time(), m.hex()))
        time.sleep(0.001)
    f.write('# end\n')
