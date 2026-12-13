"""AI Difficulty slider test for the F1 2021 AI overhaul. Python 3, standard library only, no Claude needed.

Run COLLECT_DATA.bat (double-click). It walks you race by race:
  - installs the right setup for each race (the overhaul build under test, or the original game),
  - starts the race logger for you and files its results under the right name,
  - asks for a one-line impression after each race,
  - restores the original database and track files whenever it stops or finishes.
Everything lands in  <project>\\collected_difficulty\\ . Safe to stop (Ctrl+C or close the window) and run again: it resumes.

  python tools/collect_data.py            normal run
  python tools/collect_data.py --dry-run  print what it would do, change nothing
  python tools/collect_data.py --status   show progress only

The first campaign (stock / aware / aware_pers / full presets, Dec 2026) stopped after 9 races and is filed in collected\\;
its v1 presets are in git history.
"""
import os, sys, json, glob, time, shutil, hashlib, signal, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import overhaul  # noqa: E402  (the one install/restore recipe)
import gamefolder  # noqa: E402  (asks for the F1 2021 folder)

GAME = ''  # the F1 2021 folder, set in main() by tools/gamefolder.py
DIFF = True  # the slider test is the only campaign
OUT = os.environ.get('F1_COLLECT', os.path.join(ROOT, 'collected_difficulty'))
LOGS = os.path.join(ROOT, 'logs')
EXE = overhaul.EXE
STOCK_SHA = 'f14e5178'
DRY = '--dry-run' in sys.argv
PY = sys.executable
# The test started on the v2 build, so it stays on v2 to the end: same racecraft, variety and mistakes files as the
# current overhaul, personalities regenerated without the v3 real-form ratings, no organic file. The generated
# personalities file goes into the results folder, not mod/.
V2_PERSONALITIES = os.path.join(OUT, 'personalities_v2.txt')
DB_PRESETS = {
    'stock': [],
    'full_v2': ['mod/gamedb/racecraft.txt', V2_PERSONALITIES, 'mod/gamedb/variety.txt', 'mod/gamedb/natural_mistakes.txt'],
}
# AI Difficulty campaign. Same track, team, grid slot and laps in every race; only the AI Difficulty slider changes.
# The stock row is a control: it shows what the slider does without the mod, so the mod's own effect can be separated out.
# Slider values 60 / 80 / 100 are about the game's Medium (59), Hard (79) and Legend (100) levels (difficulty.slider_to_level_conversion).
# The label carries the slider value (zero padded so it sorts), the logger files each race under it and compare_runs groups by it.
# (step id, label used for comparison, database preset, zones (always 'stock' here), track, runs)
DIFF_LEVELS = {'D1_v2_d060': 60, 'D2_v2_d080': 80, 'D3_v2_d100': 100, 'D4_stock_d080': 80}
STEPS = [
    ('D1_v2_d060',    'v2_d060',    'full_v2', 'stock', 'bahrain', 2),
    ('D2_v2_d080',    'v2_d080',    'full_v2', 'stock', 'bahrain', 2),
    ('D3_v2_d100',    'v2_d100',    'full_v2', 'stock', 'bahrain', 2),
    ('D4_stock_d080', 'stock_d080', 'stock',   'stock', 'bahrain', 1),
]
RACE_SETUP = ("Grand Prix, the track named above, the same team every race, Damage Simulation on, Clear weather, "
              "start P10, 5 laps. Use exactly the same assists and settings in every race.")
DIFF_QUESTIONS = """# Notes for Claude: AI Difficulty slider test (fill in when you are done, a few words each is plenty)

1. Did the AI feel faster / more aggressive as the slider went up? Where did you notice it (start, braking zones, corner exits, defending)?
2. Did the mod's behaviour (room when passing, defending, natural mistakes) change with the slider, or feel the same?
3. At which slider value did the race feel best, and at which did it feel too easy or too hard for your pace?
4. Anything odd at a particular level (cars stopping, queuing, ignoring blue flags, huge gaps opening up)?
5. Did the game crash or fail to load? Which race?

# Per-race notes (added automatically as you go)
"""
def say(*a):
    print(*a, flush=True)


def ask(prompt, default=''):
    try:
        return input(prompt).strip()
    except EOFError:
        return default


def game_running():
    if os.name != 'nt':
        return False
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + EXE], capture_output=True, text=True).stdout
    return EXE.lower() in out.lower()


def wait_game_closed(why):
    shown = False
    while game_running():
        if not shown:
            say('\n>>> F1 2021 is still running. Close it completely (%s). I will carry on by myself when it is closed.' % why)
            shown = True
        time.sleep(2)


def run(cmd, check=True):
    """Run a helper script from the project folder."""
    say('   $ ' + ' '.join('"%s"' % c if ' ' in c else c for c in cmd))
    if DRY:
        return 0, ''
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (r.stdout or '') + (r.stderr or '')
    if r.returncode != 0 and check:
        say(out)
    return r.returncode, out


def db_path():
    return os.path.join(GAME, 'game_package', 'gamedatabases', 'gamedatabases.bin')


def sha_prefix(path):
    if not os.path.exists(path):
        return 'missing'
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def restore_zones():
    if not DRY:
        overhaul.restore_zones(GAME)


def apply_setup(dbp, zones, state):
    """Make the game folder match (database preset, zones). Always rebuilds from the saved originals."""
    key = [dbp, zones]
    if state.get('applied') == key and not DRY and (dbp != 'stock' or sha_prefix(db_path()).startswith(STOCK_SHA)):
        say('   Setup already in place (%s, zones %s).' % (dbp, zones))
        return True
    say('   Setting up: database = %s, track zones = %s' % (dbp, zones))
    if dbp == 'stock':
        run([PY, 'tools/gamedb/gamedb.py', 'restore', GAME])
    else:
        if dbp == 'full_v2':
            say('   $ (regenerate) ' + V2_PERSONALITIES)
            if not DRY:
                os.makedirs(OUT, exist_ok=True)
                if overhaul.build_personalities(V2_PERSONALITIES, base=False, game=GAME) != 0:
                    return False
        rc, _ = run([PY, 'tools/gamedb/gamedb.py', 'install', GAME] + DB_PRESETS[dbp])
        if rc != 0:
            return False
    restore_zones()
    state['applied'] = key
    save_state(state)
    return True


def restore_everything(state):
    if game_running():
        say('\n!! F1 2021 is running, so I cannot restore the original files yet.')
        say('   Close the game and run COLLECT_DATA.bat again (it restores first) or RESTORE.bat.')
        return False
    say('\nRestoring the original database and track files...')
    run([PY, 'tools/gamedb/gamedb.py', 'restore', GAME], check=False)
    restore_zones()
    state['applied'] = ['stock', 'stock']
    save_state(state)
    s = sha_prefix(db_path())
    if DRY:
        return True
    if s.startswith(STOCK_SHA):
        say('Original database is back (checksum %s...).' % s[:8])
        return True
    say('!! The database checksum is %s..., expected %s... Run RESTORE.bat and tell Claude when you are back.' % (s[:8], STOCK_SHA))
    return False


def state_path():
    return os.path.join(OUT, 'state.json')


def load_state():
    if os.path.exists(state_path()):
        return json.load(open(state_path(), encoding='utf-8'))
    return {'done': {}, 'skipped': [], 'applied': None}


def save_state(st):
    if DRY:
        return
    os.makedirs(OUT, exist_ok=True)
    json.dump(st, open(state_path(), 'w', encoding='utf-8'), indent=1)


def note(text):
    if DRY:
        return
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, 'NOTES.md')
    if not os.path.exists(p):
        open(p, 'w', encoding='utf-8').write(DIFF_QUESTIONS)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(text + '\n')


def progress(state):
    say('\nProgress:')
    nxt = None
    for sid, label, dbp, zn, track, runs in STEPS:
        d = len(state['done'].get(sid, []))
        sk = sid in state['skipped']
        mark = 'skipped' if sk else ('done' if d >= runs else '%d of %d races' % (d, runs))
        say('  %-24s %-11s %s' % (sid, track, mark))
        if nxt is None and not sk and d < runs:
            nxt = (sid, label, dbp, zn, track, runs)
    return nxt


def run_logger(label):
    """Start the race logger and wait for it. It stops itself at the end of the race."""
    before = set(glob.glob(os.path.join(LOGS, '*')))
    say('\nThe race logger is now listening. Start the race in the game.')
    say('It saves by itself when the race ends. If it is still waiting 30 seconds after the final results, press Ctrl+C in this window ONCE.')
    if DRY:
        return before, set(), 0
    t0 = time.time()
    p = subprocess.Popen([PY, os.path.join(HERE, 'race_logger.py'), label], cwd=ROOT)
    # Ctrl+C in this window reaches both processes. The logger saves and exits on it; this process ignores it
    # meanwhile, so it always waits for the logger and then files the race (on Windows a KeyboardInterrupt
    # here can land after the wait has returned and would skip the filing).
    old = signal.signal(signal.SIGINT, signal.SIG_IGN)
    try:
        while p.poll() is None:
            time.sleep(0.5)
    finally:
        signal.signal(signal.SIGINT, old)
    new = set(glob.glob(os.path.join(LOGS, '*'))) - before
    return before, new, time.time() - t0


def file_run(sid, label, dbp, zn, track, runno, new_files, secs, level=None):
    """Copy this race's logs into collected/logs and write its metadata. Returns (status, summary)."""
    os.makedirs(os.path.join(OUT, 'logs'), exist_ok=True)
    os.makedirs(os.path.join(OUT, 'meta'), exist_ok=True)
    tag = '%s_run%d' % (sid, runno)
    summ = {}
    copied = []
    for f in sorted(new_files):
        base = os.path.basename(f)
        dst = os.path.join(OUT, 'logs', tag + '__' + base)
        shutil.copyfile(f, dst)
        copied.append(os.path.basename(dst))
        if base.endswith('_summary.json'):
            summ = json.load(open(f, encoding='utf-8'))
            # keep a copy with the plain name too, so COMPARE reads it with the right label
            shutil.copyfile(f, os.path.join(OUT, 'logs', tag + '_summary.json'))
            os.remove(dst)
            copied.remove(os.path.basename(dst))
            copied.append(tag + '_summary.json')
    problems = []
    if not summ:
        problems.append('no summary saved (logger heard nothing: check Settings > Telemetry: UDP On, port 20777, format 2021)')
    else:
        if summ.get('track') != track:
            problems.append('track in the log is %s, expected %s' % (summ.get('track'), track))
        if summ.get('laps', 0) < 4:
            problems.append('only %s laps recorded' % summ.get('laps'))
        if summ.get('label') != label:
            problems.append('label mismatch')
    meta = {'step': sid, 'run': runno, 'label': label, 'database_preset': dbp, 'zones': zn, 'expected_track': track,
            'database_sha256_prefix': sha_prefix(db_path())[:12], 'game_dir': GAME,
            'finished_at': datetime.datetime.now().isoformat(timespec='seconds'), 'logger_seconds': round(secs),
            'files': copied, 'problems': problems, 'summary': summ}
    if level is not None:
        meta['ai_difficulty_slider'] = level
    json.dump(meta, open(os.path.join(OUT, 'meta', tag + '.json'), 'w', encoding='utf-8'), indent=1)
    return ('ok' if not problems else 'suspect'), summ, problems, tag


def do_step(step, state):
    sid, label, dbp, zn, track, runs = step
    while len(state['done'].get(sid, [])) < runs:
        runno = len(state['done'].get(sid, [])) + 1
        say('\n' + '=' * 70)
        say('RACE: %s   (%d of %d for this step)' % (sid, runno, runs))
        say('Track: %s | setup: database=%s, zones=%s' % (track.upper(), dbp, zn))
        say('=' * 70)
        wait_game_closed('so I can install the setup')
        if not apply_setup(dbp, zn, state):
            say('!! Setup failed (see above). Stopping so nothing is left half-installed.')
            return False
        say('\nNow, in the game:')
        say('  1. Open F1 2021 (Settings > Telemetry: UDP On, port 20777, format 2021, rate 20 Hz, broadcast Off, IP 127.0.0.1).')
        say('  2. Start: ' + RACE_SETUP)
        level = None
        if DIFF and sid in DIFF_LEVELS:
            level = DIFF_LEVELS[sid]
            say('     AI Difficulty slider: set it to %d for this race (Grand Prix race setup, or Game Options > Settings > Game Settings)' % level)
            say('     and double-check it on screen before the lights go out. Leave every other setting as in the earlier races.')
        say('  3. Race the whole 5 laps at your normal pace. Flashbacks are fine.')
        say('  4. At the final classification, wait for the logger to say "saved", then close the game.')
        ask('\nPress Enter here when the game is open and you are ready to race...')
        if level is not None:
            # the value you actually set is what counts: it names the race in the results (v2_d060 = slider 60)
            while True:
                got = ask('AI Difficulty slider value you set in the game [%d]: ' % level, str(level)) or str(level)
                if got.isdigit() and 0 <= int(got) <= 110:
                    break
                say('  Please type a whole number from 0 to 110.')
            level = int(got)
            label = '%s_d%03d' % (label.rsplit('_d', 1)[0], level)
            say('  Recording this race as "%s".' % label)
        _, new, secs = run_logger(label)
        if DRY:
            state['done'].setdefault(sid, []).append({'run': runno, 'status': 'dry'})
            continue
        status, summ, problems, tag = file_run(sid, label, dbp, zn, track, runno, new, secs, level)
        if DIFF and summ and summ.get('ai_lap_median_s') is None:
            problems.append('no AI lap times recorded (needs the v4 logger and a race with at least 3 completed laps)')
            status = 'suspect'
        say('\nResult: %s' % status.upper())
        if summ:
            say('  laps %s | overtakes after lap 1: %s | AI-AI contacts: %s | retirements: %s' % (
                summ.get('laps'), summ.get('overtakes_after_lap1'), summ.get('contacts_AI_AI'), summ.get('retirements')))
        for p in problems:
            say('  ! ' + p)
        choice = ''
        while choice not in ('k', 'r', 's'):
            choice = ask('Keep this race (K), redo it (R) or skip this whole step (S)? [%s]: ' % ('R' if problems else 'K'),
                         'k').lower() or ('r' if problems else 'k')
        if choice in ('r', 's'):
            for f in glob.glob(os.path.join(OUT, 'logs', tag + '*')):
                os.rename(f, f + '.discarded')
            if choice == 's':
                state['skipped'].append(sid)
                save_state(state)
                return True
            continue
        if summ and summ.get('ai_lap_median_s') is not None:
            say('  AI median lap %.2f s | AI pace spread %s s' % (summ['ai_lap_median_s'], summ.get('ai_driver_median_spread_s')))
        imp = ask('Anything you noticed in this race? One line, or Enter to skip: ')
        note('- %s run %d (%s, %s%s): %s%s' % (sid, runno, label, track, ', slider %d' % level if level is not None else '', imp or '(no comment)', ' [auto-check: ' + '; '.join(problems) + ']' if problems else ''))
        state['done'].setdefault(sid, []).append({'run': runno, 'status': status, 'tag': tag})
        save_state(state)
        say('Saved. Close the game now if it is still open.')
        wait_game_closed('the next race needs a different setup')
    return True


def finish(state):
    say('\nAll steps are done. Building the comparison...')
    if DRY:
        return
    if os.path.isdir(os.path.join(OUT, 'logs')):
        run([PY, os.path.join(HERE, 'compare_runs.py'), os.path.join(OUT, 'logs')], check=False)
        if os.path.exists(os.path.join(OUT, 'logs', 'comparison.md')):
            shutil.copyfile(os.path.join(OUT, 'logs', 'comparison.md'), os.path.join(OUT, 'comparison.md'))
    open(os.path.join(OUT, 'READ_ME_FIRST.txt'), 'w', encoding='utf-8').write(
        'Data collected with tools/collect_data.py on %s.\n'
        'meta/    one JSON per race: which preset, zones, database checksum, auto-checks, summary numbers\n'
        'logs/    race logger output per race (events csv + summary json), comparison.md = averages per setup\n'
        'NOTES.md the person\'s impressions and questions (answer the questions at the top)\n'
        'state.json progress. Labels: v2_dNNN = v2 full overhaul at AI Difficulty slider NNN, stock_dNNN = original game at slider NNN (Bahrain).\n'
        % datetime.date.today())
    say('Please open  %s\\NOTES.md  and answer the questions at the top (a few words each).' % OUT)


def main():
    global GAME
    if '--status' in sys.argv:
        progress(load_state())
        return
    state = load_state()
    say('F1 2021 AI data collection kit' + ('  [DRY RUN]' if DRY else ''))
    say('Results folder: ' + OUT)
    GAME = gamefolder.saved() if DRY else gamefolder.resolve(ask=True)
    if not DRY:
        os.makedirs(OUT, exist_ok=True)
        if not os.path.exists(os.path.join(OUT, 'NOTES.md')):
            open(os.path.join(OUT, 'NOTES.md'), 'w', encoding='utf-8').write(DIFF_QUESTIONS)
    try:
        wait_game_closed('I start by putting the original files back')
        if not DRY:
            state['applied'] = None
            restore_everything(state)
        while True:
            nxt = progress(state)
            if not nxt:
                finish(state)
                break
            c = ask('\n[Enter] continue with the next race   [S] skip step %s   [Q] quit for now (restores originals): ' % nxt[0]).lower()
            if c == 'q':
                break
            if c == 's':
                state['skipped'].append(nxt[0])
                save_state(state)
                continue
            if not do_step(nxt, state):
                break
    except KeyboardInterrupt:
        say('\nStopped. Your progress is saved; run COLLECT_DATA.bat again to resume.')
    finally:
        if not DRY:
            restore_everything(state)
        say('\nDone for now. Close this window.')


if __name__ == '__main__':
    main()
