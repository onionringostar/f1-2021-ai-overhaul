"""Record one race while the person drives. Sends NO input of any kind (no keys, clicks or focus changes).
Waits for the race session, logs until the session-end event (or the game closes), then saves the summary.
Flashbacks are handled by race_logger (events after a rewind are dropped and the rewinds are counted).
  python logonly.py LABEL
"""
import json, os, sys, time
import autorace as A

label = sys.argv[1]
outdir = os.path.join(A.OUT, time.strftime('%Y%m%d_%H%M') + '_' + label)
tel = A.Telemetry()
A.log('==== logonly: %s (person drives, no input sent)' % label)
t0 = time.time()
try:
    while not tel.in_race():
        if time.time() - t0 > 3600:
            A.log('logonly: no race session within 60 min, giving up'); sys.exit(2)
        time.sleep(1)
    A.log('logonly: race session live (laps=%s, track=%s)' % (tel.total_laps, tel.track))
    tel.start_logging(label)
    last_note = 0
    while time.time() - t0 < 3 * 3600:
        with tel.lock:
            done = tel.logger.done
        if done:
            A.log('logonly: session end event received'); break
        if not A.game_proc():
            A.log('logonly: game closed'); break
        if time.time() - last_note > 60:
            last_note = time.time()
            with tel.lock:
                L = tel.logger
                lap = L.lap.get(tel.player, 0) if L else 0
                fb = getattr(L, 'flashbacks', 0)
            A.log('logonly: running, player lap %s, flashbacks %d, telemetry %s' % (lap, fb, 'ok' if tel.fresh(5) else 'paused'))
        time.sleep(1)
    with tel.lock:
        L = tel.logger; tel.logger = None
    s = A.save_logger(L, outdir)
    A.log('logonly result:', json.dumps(s))
    print(json.dumps(s, indent=1))
finally:
    tel.close()
