"""Record a series of races driven entirely by the person. Sends NO input to the game and never starts or closes it.
For each preset in order: log one race (from race start to the session-end event). A race counts as finished when the
leader completed all laps. After a finished race, wait for the person to close the game, then install the next preset
with gamedb.py. If the game closes without a finished race, the same preset is logged again next time.
After the last race and the game closing: restore the stock database and the given save backup, run compare_runs.
Progress lines go to logs/autorace/autorace.log with the prefix 'series:'.
  python manual_series.py SAVE_BACKUP_DIR
"""
import json, os, subprocess, sys, time
import autorace as A

ORDER = ['stock', 'overhaul']
save_backup = sys.argv[1]
outdir = os.path.join(A.OUT, time.strftime('%Y%m%d_%H%M') + '_manual_series')
os.makedirs(outdir, exist_ok=True)
tel = A.Telemetry()
A.log('series: started, output', outdir, 'order', ORDER)


def wait_game_closed():
    told = False
    while A.game_proc():
        if not told:
            A.log('series: waiting for the game to be closed'); told = True
        time.sleep(3)


try:
    i = 0
    while i < len(ORDER):
        label = ORDER[i]
        st = A.gamedb('status', A.GAME_DIR).strip().splitlines()[0]
        A.log('series: race %d/%d = %s, database: %s' % (i + 1, len(ORDER), label, st))
        A.log('series: waiting for a race session (person sets up and starts the race)')
        while not tel.in_race():
            time.sleep(1)
        A.log('series: race session live (laps=%s, track=%s), logging %s' % (tel.total_laps, tel.track, label))
        tel.start_logging(label)
        last_note = 0
        ended = 'unknown'
        while True:
            with tel.lock:
                done = tel.logger.done
            if done:
                ended = 'session end'; break
            if not A.game_proc():
                ended = 'game closed'; break
            if time.time() - last_note > 60:
                last_note = time.time()
                with tel.lock:
                    L = tel.logger
                    lead = max(L.lap.values() or [0]); fb = getattr(L, 'flashbacks', 0)
                A.log('series: %s running, leader lap %s/%s, flashbacks %d, telemetry %s'
                      % (label, lead, tel.total_laps, fb, 'ok' if tel.fresh(5) else 'paused'))
            time.sleep(1)
        with tel.lock:
            L = tel.logger; tel.logger = None
        total = tel.total_laps or 5
        lead = max(L.lap.values() or [0])
        finished = ended == 'session end' and (lead >= total)
        s = A.save_logger(L, outdir if finished else os.path.join(outdir, 'unfinished'))
        A.log('series: %s ended (%s), leader lap %s/%s -> %s' % (label, ended, lead, total, 'FINISHED' if finished else 'not finished, will log this preset again'))
        A.log('series: summary %s %s' % (label, json.dumps(s)))
        if not finished:
            continue
        i += 1
        wait_game_closed()
        if i < len(ORDER):
            nxt = ORDER[i]
            installed = A.install_preset(nxt)
            A.log('series: installed %s -> %s' % (nxt, installed))
    # all done
    wait_game_closed()
    A.gamedb('restore', A.GAME_DIR)
    A.log('series: stock database restored:', A.gamedb('status', A.GAME_DIR).strip().splitlines()[0])
    A.restore_saves(save_backup)
    A.log('series: saves restored from', save_backup)
    r = subprocess.run([sys.executable, os.path.join(A.TOOLS, 'compare_runs.py'), outdir], capture_output=True, text=True)
    A.log('series: comparison written to', os.path.join(outdir, 'comparison.md'))
    A.log('series: DONE')
finally:
    tel.close()
