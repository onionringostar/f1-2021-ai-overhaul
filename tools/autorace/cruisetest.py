"""Short cruise test: throttle only below LO km/h, released above HI, for SECS seconds; prints player speed/distance.
  python cruisetest.py LO HI SECS"""
import sys, time
import autorace as A
lo, hi, secs = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
tel = A.Telemetry()
time.sleep(2)
t0 = time.time(); last = 0
try:
    while time.time() - t0 < secs:
        sp = tel.speed.get(tel.player, 0)
        if not A.game_in_front():
            A.release_all()
        elif sp > hi and A.HELD:
            A.release_all()
        elif sp < lo and not A.HELD:
            A.key_down('THROTTLE')
        if time.time() - last > 2:
            last = time.time()
            ld = tel.lapdata.get(tel.player) if hasattr(tel, 'lapdata') else None
            print('%5.1f s  speed %5.1f  fresh %s  lapdata %s' % (time.time() - t0, sp, tel.fresh(2), str(ld)[:80]), flush=True)
        time.sleep(0.2)
finally:
    A.release_all(); tel.close()
