"""Original game against the overhaul: a guided comparison you drive yourself. Python 3, standard library only.

Run COLLECT_DATA.bat (double-click). It walks you race by race:
  - puts the right setup in the game for each race (the original files, or the current overhaul with its track zones),
  - starts the race logger for you and files its results under the right name,
  - asks for a one-line impression after each race,
  - at the end, or whenever you stop, leaves the game as it found it (overhaul installed or original).
Everything lands in  <project>\\collected_compare\\ . Safe to stop (Ctrl+C or close the window) and run again: it resumes.

  python tools/collect_data.py            normal run
  python tools/collect_data.py --dry-run  print what it would do, change nothing
  python tools/collect_data.py --status   show progress only

Earlier campaigns are finished and keep their folders: collected\\ (first presets) and collected_difficulty\\ (AI Difficulty
slider, results in docs/DIFFICULTY_SLIDER.md).
"""
import os, sys, json, glob, time, shutil, signal, subprocess, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import overhaul  # noqa: E402  (the one install/restore recipe)
import gamefolder  # noqa: E402  (asks for the F1 2021 folder)

GAME = ''  # the F1 2021 folder, set in main() by tools/gamefolder.py
OUT = os.environ.get('F1_COLLECT', os.path.join(ROOT, 'collected_compare'))
LOGS = os.path.join(ROOT, 'logs')
EXE = overhaul.EXE
DRY = '--dry-run' in sys.argv
PY = sys.executable
MIN_LAPS = 10  # mechanical failures need a race of at least 10 laps, so shorter ones do not compare
# (step id, label used for comparison, setup, track, runs). Stock first, then the overhaul, so the game is changed once.
STEPS = [
    ('S1_stock_bahrain', 'stock', 'stock', 'bahrain', 1),
    ('S2_stock_monza', 'stock', 'stock', 'monza', 1),
    ('S3_%s_bahrain' % overhaul.VERSION, overhaul.VERSION, 'overhaul', 'bahrain', 1),
    ('S4_%s_monza' % overhaul.VERSION, overhaul.VERSION, 'overhaul', 'monza', 1),
]
RACE_SETUP = ("Grand Prix, the track named above, the same team every race, race length 25%, Damage Simulation on, Clear "
              "weather, start P10. Use the same AI Difficulty, assists and settings in every race.")
QUESTIONS = """# Notes for Claude: original game against the overhaul (fill in when you are done, a few words each is plenty)

1. Did the AI seem more aware of you and of each other? Where did you notice it (braking zones, side by side, defending)?
2. Was the racing closer or duller than the original?
3. Lap 1: cleaner, about the same, or messier?
4. Did any contact, mistake or retirement feel wrong or forced?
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


def setup_in_game():
    """'stock', 'overhaul' (exactly what this folder installed last) or 'other'."""
    cur = overhaul.gamedb.sha256(overhaul.live_db(GAME))
    if cur in overhaul.gamedb.STOCK_SHA256:
        return 'stock'
    return 'overhaul' if cur == overhaul.gamedb.load_state().get('installed_sha256') else 'other'


def apply_setup(want, state):
    """Put the wanted setup in the game: 'stock' or 'overhaul'. Always rebuilt from the saved originals."""
    if DRY:
        say('   Setting up: %s' % want)
        return True
    if state.get('applied') == want and setup_in_game() == want:
        say('   Setup already in place (%s).' % want)
        return True
    rc = (overhaul.restore if want == 'stock' else overhaul.install)(GAME)
    state['applied'] = want if rc == 0 else None
    save_state(state)
    return rc == 0


def leave_as_found(state):
    """At the end or when stopping: back to what the game had before the first race of the kit."""
    want = state.get('found', 'stock')
    if game_running():
        say('\n!! F1 2021 is running, so I cannot put your setup back yet (%s).' % want)
        say('   Close the game, then run %s.' % ('INSTALL.bat' if want == 'overhaul' else 'RESTORE.bat'))
        return False
    say('\nPutting back the setup you had: %s' % want)
    ok = apply_setup(want, state)
    if not ok:
        say('!! That did not work (see above). Copy the text into the chat.')
    return ok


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
        open(p, 'w', encoding='utf-8').write(QUESTIONS)
    with open(p, 'a', encoding='utf-8') as f:
        f.write(text + '\n')


def progress(state):
    say('\nProgress:')
    nxt = None
    for sid, label, setup, track, runs in STEPS:
        d = len(state['done'].get(sid, []))
        sk = sid in state['skipped']
        mark = 'skipped' if sk else ('done' if d >= runs else '%d of %d races' % (d, runs))
        say('  %-24s %-11s %s' % (sid, track, mark))
        if nxt is None and not sk and d < runs:
            nxt = (sid, label, setup, track, runs)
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


def file_run(sid, label, setup, track, runno, new_files, secs):
    """Copy this race's logs into the results folder and write its metadata. Returns (status, summary)."""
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
        if summ.get('laps', 0) < MIN_LAPS:
            problems.append('only %s laps recorded (set race length to 25%%)' % summ.get('laps'))
        if summ.get('label') != label:
            problems.append('label mismatch')
    meta = {'step': sid, 'run': runno, 'label': label, 'setup': setup, 'expected_track': track,
            'database_sha256_prefix': overhaul.gamedb.sha256(overhaul.live_db(GAME))[:12], 'game_dir': GAME,
            'finished_at': datetime.datetime.now().isoformat(timespec='seconds'), 'logger_seconds': round(secs),
            'files': copied, 'problems': problems, 'summary': summ}
    json.dump(meta, open(os.path.join(OUT, 'meta', tag + '.json'), 'w', encoding='utf-8'), indent=1)
    return ('ok' if not problems else 'suspect'), summ, problems, tag


def do_step(step, state):
    sid, label, setup, track, runs = step
    while len(state['done'].get(sid, [])) < runs:
        runno = len(state['done'].get(sid, [])) + 1
        say('\n' + '=' * 70)
        say('RACE: %s   (%d of %d for this step)' % (sid, runno, runs))
        say('Track: %s | setup: %s' % (track.upper(), 'original game' if setup == 'stock' else 'overhaul ' + label))
        say('=' * 70)
        wait_game_closed('so I can install the setup')
        if not apply_setup(setup, state):
            say('!! Setup failed (see above). Stopping here.')
            return False
        say('\nNow, in the game:')
        say('  1. Open F1 2021 (Settings > Telemetry: UDP On, port 20777, format 2021, rate 20 Hz, broadcast Off, IP 127.0.0.1).')
        say('  2. Start: ' + RACE_SETUP)
        say('  3. Race the whole distance at your normal pace. Flashbacks are fine.')
        say('  4. At the final classification, wait for the logger to say "saved", then close the game.')
        if DRY:
            run_logger(label)
            state['done'].setdefault(sid, []).append({'run': runno, 'status': 'dry'})
            continue
        ask('\nPress Enter here when the game is open and you are ready to race...')
        _, new, secs = run_logger(label)
        status, summ, problems, tag = file_run(sid, label, setup, track, runno, new, secs)
        say('\nResult: %s' % status.upper())
        if summ:
            say('  laps %s | AI passes on track: %s | AI-AI contacts: %s (lap 1: %s) | retirements: %s' % (
                summ.get('laps'), summ.get('overtakes_real_AI_AI'), summ.get('contacts_AI_AI'),
                summ.get('contacts_AI_AI_lap1'), summ.get('retirements')))
        for p in problems:
            say('  ! ' + p)
        choice = ''
        while choice not in ('k', 'r', 's'):
            choice = ask('Keep this race (K), redo it (R) or skip this step (S)? [%s]: ' % ('R' if problems else 'K'),
                         'k').lower() or ('r' if problems else 'k')
        if choice in ('r', 's'):
            for f in glob.glob(os.path.join(OUT, 'logs', tag + '*')):
                os.replace(f, f + '.discarded')
            if choice == 's':
                state['skipped'].append(sid)
                save_state(state)
                return True
            continue
        imp = ask('Anything you noticed in this race? One line, or Enter to skip: ')
        note('- %s run %d (%s, %s): %s%s' % (sid, runno, label, track, imp or '(no comment)',
                                             ' [auto-check: ' + '; '.join(problems) + ']' if problems else ''))
        state['done'].setdefault(sid, []).append({'run': runno, 'status': status, 'tag': tag})
        save_state(state)
        say('Saved. Close the game now if it is still open.')
        wait_game_closed('the next race may need a different setup')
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
        'meta/    one JSON per race: which setup, database checksum, auto-checks, summary numbers\n'
        'logs/    race logger output per race (events csv + summary json), comparison.md = averages per setup\n'
        'NOTES.md the person\'s impressions and questions (answer the questions at the top)\n'
        'state.json progress. Labels: stock = original game, %s = overhaul version.\n'
        % (datetime.date.today(), overhaul.VERSION))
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
            open(os.path.join(OUT, 'NOTES.md'), 'w', encoding='utf-8').write(QUESTIONS)
    try:
        wait_game_closed('the setup can only change while it is closed')
        if not DRY and 'found' not in state:
            state['found'] = 'stock' if setup_in_game() == 'stock' else 'overhaul'
            save_state(state)
        while True:
            nxt = progress(state)
            if not nxt:
                finish(state)
                break
            c = ask('\n[Enter] continue with the next race   [S] skip step %s   [Q] quit for now: ' % nxt[0]).lower()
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
        if not DRY and 'found' in state and leave_as_found(state):
            del state['found']  # the next run looks again
            save_state(state)
        say('\nDone for now. Close this window.')


if __name__ == '__main__':
    main()
