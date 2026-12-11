"""In-race only: the session is already set up (by hand or by the menu rules). Logs one race.
Never navigates menus. At most one ENTER, on the grid screen that shows START RACE.

  python takeover.py LABEL [drive|park|retire]
"""
import json, os, sys, time
import autorace as A

label = sys.argv[1]
player = sys.argv[2] if len(sys.argv) > 2 else 'drive'
outdir = os.path.join(A.OUT, time.strftime('%Y%m%d_%H%M') + '_manual_' + label)
tel = A.Telemetry()
A.log('==== takeover: %s (in-race only, player %s)' % (label, player))
started = False
t0 = time.time()
try:
    A.wait_front()
    if A.find(A.screen(), r'START RACE'):
        A.log('takeover: ENTER on the grid START RACE prompt')
        A.key('ENTER')
        started = True
    while not tel.in_race():
        if time.time() - t0 > 600:
            A.log('takeover: no live race after 10 min, giving up')
            sys.exit(2)
        time.sleep(3)
        if tel.in_race() or not A.game_in_front():
            continue
        lines = A.screen()
        if not started and A.find(lines, r'START RACE'):
            A.log('takeover: ENTER on the grid START RACE prompt')
            A.key('ENTER')
            started = True
    A.log('telemetry: race session is live (laps=%s, track=%s)' % (tel.total_laps, tel.track))
    s = A.run_race(tel, label, player, outdir)
    A.log('takeover result:', json.dumps(s))
    print(json.dumps(s, indent=1))
finally:
    A.release_all()
    tel.close()
