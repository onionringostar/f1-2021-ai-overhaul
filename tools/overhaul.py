#!/usr/bin/env python3
"""Install or remove the AI overhaul for F1 2021, or for F1 2020 with F1_MOD_GAME=2020 (see game.py). Python 3 standard library only. Close the game first.

    python tools/overhaul.py install    back up the original game database (once), then install the overhaul
    python tools/overhaul.py restore    put the original game database and any changed track files back
    python tools/overhaul.py status     show what is installed

INSTALL.bat and RESTORE.bat call this. Game folder: asked for on each run (saved in mod_config.json), or set F1_GAME.

There is only ever one version of the overhaul in this folder: the files listed in PRESETS below. A new version
changes those files in place (git history keeps the old ones), so there are no v1/v2/v3 copies or installers.
Every install starts again from the backed-up original database, so installing twice never stacks.
If the game still has a version that was installed from another folder (a new release unzipped next to the old one),
install and restore find that folder, or ask for it, and put its saved originals back first.
"""
import json
import os
import shutil
import subprocess
import sys

import game as gm
import gamefolder  # asks for the F1 2021 folder and remembers it

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'gamedb'))
import gamedb  # noqa: E402  (checksums of the known original database)

VERSION = gm.VERSION
EXE = gm.EXE
ROOT = gm.HOME  # this mod's own files; the helper scripts are in HERE
PY = sys.executable

# Paths are relative to the project folder (every helper runs with it as the working folder).
TRAITS = 'mod/gamedb/personality_traits.csv'        # the per-driver personality table you edit
BASE_RATINGS = 'mod/gamedb/driver_base_ratings.csv'  # real-form ratings for drivers the game rates with placeholders
PERSONALITIES = 'mod/gamedb/personalities.txt'      # generated from the two files above at every install
PERSONALITY_BIAS = ['--bias', 'risk=-0.2', '--bias', 'defend=0.3']
PRESETS = [p for p in (
    'mod/gamedb/racecraft.txt',         # awareness, room when defending and alongside
    PERSONALITIES,                      # per-driver traits
    'mod/gamedb/variety.txt',           # wet/slide spread by control, more race-pace shapes
    'mod/gamedb/natural_mistakes.txt',  # scripted spin-outs off, pressure lock-ups by track
    'mod/gamedb/organic.txt',           # bigger in-race pace swings, line variety, exit slides
    'mod/gamedb/tyres_pit_damage.txt',  # AI tyre wear, per-driver pit strategy, wing-damage response, off-line grip
    'mod/gamedb/classic_cars.txt',      # F1 2020 only: each classic car by its year; stays last
) if p not in gm.NOT_USED]
DB_BACKUP = os.path.join(ROOT, 'backups', 'gamedb', 'gamedatabases.bin.original')
ZONE_BACKUP = os.path.join(ROOT, 'backups', gm.ASSETS)
ZONES_FAILED = 3  # install() result: database installed, track zones not
ZONE_STATE = os.path.join(ROOT, 'backups', 'installed.json')


def tool(name):
    return os.path.join(HERE, *name.split('/'))


def say(*a):
    print(*a, flush=True)


def run(args, quiet=False):
    """Run a helper script from the project folder; return its exit code."""
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=quiet, text=True)
    return r.returncode


def game_running():
    if os.name != 'nt':
        return False
    for exe in gm.EXES:
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + exe], capture_output=True, text=True).stdout
        if exe.lower() in out.lower():
            return True
    return False


def build_personalities(game, out=PERSONALITIES, base=True):
    """Regenerate the personalities preset. base=False gives the earlier build without real-form ratings."""
    args = [tool('gamedb/personalities.py'), TRAITS, out, game] + PERSONALITY_BIAS
    if base and BASE_RATINGS not in gm.NOT_USED:
        args += ['--base', BASE_RATINGS]
    return run(args)


def zones_installed():
    try:
        with open(ZONE_STATE, encoding='utf-8') as f:
            return f.read().strip() not in ('', '{}')
    except OSError:
        return False


def restore_zones(game):
    """Put back any track zone files changed by tools/install_zones.py (nothing to do if none are installed)."""
    if not zones_installed():
        return 0
    if run([tool('install_zones.py'), 'uninstall', game]) == 0:
        return 0
    if not os.path.isdir(ZONE_BACKUP):
        return 1
    say('Python restore failed, copying the saved original track files back directly.')
    shutil.copytree(ZONE_BACKUP, os.path.join(game, gm.ASSETS), dirs_exist_ok=True)
    os.remove(ZONE_STATE)
    return 0


def live_db(game):
    return os.path.join(game, gamedb.DB_REL)


def read_json(path):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def old_backup(folder):
    """The backups folder of another copy of this mod, if its saved database is a known original; else ''."""
    b = os.path.join(folder, 'backups')
    orig = os.path.join(b, 'gamedb', 'gamedatabases.bin.original')
    if os.path.isfile(orig) and gamedb.sha256(orig) in gamedb.STOCK_SHA256:
        return b
    return ''


def find_old_backup(installed_sha):
    """Look next to this folder for the copy of the mod that installed what the game has now."""
    parent = os.path.dirname(ROOT)
    near = []
    for base in (parent, os.path.dirname(parent)):
        try:
            near += [os.path.join(base, d) for d in sorted(os.listdir(base))]
        except OSError:
            pass
    near += [os.path.join(d, os.path.basename(ROOT)) for d in near]
    for d in near:
        state = read_json(os.path.join(d, 'backups', 'gamedb', 'state.json'))
        if state.get('installed_sha256') == installed_sha and old_backup(d):
            return old_backup(d)
    return ''


def restore_from(backups, game):
    """Put the originals saved by another copy of the mod back into the game. Every file is checked before and after."""
    zone_state = os.path.join(backups, 'installed.json')
    jobs = [(os.path.join(backups, e['rel']), os.path.join(game, e['rel']), e['sha256'])
            for e in read_json(zone_state).values()]
    orig = os.path.join(backups, 'gamedb', 'gamedatabases.bin.original')
    jobs.append((orig, live_db(game), gamedb.sha256(orig)))  # last: until it is back, a stopped run can start over
    say('Checking the %d saved original files in %s' % (len(jobs), backups))
    for src, _, sha in jobs:
        if not os.path.isfile(src) or gamedb.sha256(src) != sha:
            say('The saved original %s is missing or damaged. Nothing was changed.' % src)
            return 1
    for src, dst, sha in jobs:
        shutil.copyfile(src, dst)
        if gamedb.sha256(dst) != sha:
            say('Copying back %s failed.' % dst)
            return 1
    if os.path.exists(zone_state):
        with open(zone_state, 'w', encoding='utf-8') as f:
            f.write('{}')
    # so that copy is not taken for the installed one again
    state_file = os.path.join(backups, 'gamedb', 'state.json')
    state = read_json(state_file)
    state.pop('installed_sha256', None)
    state.pop('installed_presets', None)
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2)
    say('The original game files are back.')
    return 0


def undo_other_copy(game):
    """If another copy of the mod changed the game and this folder has no originals, undo that first. 0 = ready."""
    if os.path.exists(DB_BACKUP):
        return 0
    cur = gamedb.sha256(live_db(game))
    if cur in gamedb.STOCK_SHA256:
        return 0
    say('The game database is already changed, and the originals are not in this folder.')
    b = find_old_backup(cur)
    while not b:
        try:
            text = gamefolder.clean(input('If you installed an earlier version of this mod from another folder, type or paste that '
                                          'folder\n(the one with its INSTALL.bat and "backups"), or press Enter to stop: '))
        except EOFError:
            text = ''
        if not text:
            say('Stopped, nothing was changed. If the earlier folder is gone, use "Verify integrity of game files" in Steam\n'
                'to get the original files back, then run this again.')
            return 1
        b = old_backup(text)
        if not b:
            say('No saved original game database in %s.' % os.path.join(text, 'backups'))
    say('Found an earlier copy of the mod: %s' % os.path.dirname(b))
    return restore_from(b, game)


def zone_tracks():
    """Every track the mod knows (F1 2021: all 24). Each gets the researched zones in mod/zones_balanced (see tools/build_zones.py)."""
    with open(os.path.join(gm.TABLES, 'track_files.tsv'), encoding='utf-8') as f:
        return sorted({line.split('\t')[0] for line in f if line.strip()})


def install_zones(game):
    """Researched zones on all 24 tracks: stock bans lifted at real passing spots (tools/balanced_rules.json) and
    no-pass walled sections kept closed (data/track_zones.csv). Passing is allowed everywhere else, as in the original.
    Always rebuilt from the original game files (needs zstd, bundled) so old built files never linger."""
    tracks = zone_tracks()
    zdir = 'mod/zones_balanced'
    say('Building track zone files for %d tracks' % len(tracks))
    if run([tool('build_zones.py'), game, 'balanced', zdir] + tracks) != 0:
        return 1
    if gm.ONLY_CHANGED_TRACKS:
        with open(os.path.join(ROOT, zdir, 'manifest.tsv'), encoding='utf-8') as f:
            changed = [line.split('\t')[0] for line in f if not line.rstrip().endswith('\t0 changes')]
        old = [t for t in read_json(ZONE_STATE) if t not in changed]
        if old and run([tool('install_zones.py'), 'uninstall', game] + old) != 0:
            return 1
        tracks = changed
    return run([tool('install_zones.py'), 'install', game, zdir] + tracks)


def install(game):
    say('Installing the %s AI overhaul %s into %s' % (gm.TITLE, VERSION, game))
    if undo_other_copy(game) != 0:
        return 1
    if build_personalities(game=game) != 0:
        return 1
    # rules check on the whole build, before anything is written. The first install has no backup yet, so it reads the
    # game's own file, which is the original at that point (gamedb.py refuses to install over anything else).
    if run([tool('gamedb/check_overhaul.py'), DB_BACKUP if os.path.exists(DB_BACKUP) else live_db(game)] + PRESETS) != 0:
        return 1
    if run([tool('gamedb/gamedb.py'), 'install', game] + PRESETS) != 0:
        return 1
    run([tool('gamedb/gamedb.py'), 'status', game])
    if install_zones(game) != 0:
        restore_zones(game)
        say('\nPARTLY INSTALLED: the driving changes are in, but the track zones failed (see the text above).')
        say(zone_status(game) + '\nCopy the text above into the chat.')
        return ZONES_FAILED
    say('\nInstalled: overhaul %s, driving changes and track zones.' % VERSION)
    return 0


def restore(game):
    say('Putting the original game files back in %s' % game)
    rc = undo_other_copy(game)
    if os.path.exists(DB_BACKUP):
        rc |= run([tool('gamedb/gamedb.py'), 'restore', game])
    elif rc == 0:
        say('game database: original')
    rc |= restore_zones(game)
    status(game)
    return rc


def zone_status(game):
    if zones_installed():
        return 'track zone files: changed (RESTORE.bat puts them back)'
    r = subprocess.run([PY, tool('install_zones.py'), 'leftovers', game], cwd=ROOT, capture_output=True, text=True)
    if r.returncode == 0:
        return 'track zone files: original'
    tracks = ', '.join(r.stdout.split())
    if not tracks:
        return 'track zone files: could not be checked\n' + r.stderr
    return ('track zone files: STILL CHANGED by another copy of this mod: %s\n'
            'Run RESTORE.bat in that folder, or "Verify integrity of game files" in Steam.' % tracks)


def status(game):
    say('Overhaul in this folder: %s' % VERSION)
    run([tool('gamedb/gamedb.py'), 'status', game])
    say(zone_status(game))
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd not in ('install', 'restore', 'status'):
        say(__doc__)
        return 2
    game_dir = gamefolder.resolve(ask=True)
    if cmd != 'status' and game_running():
        say(gm.TITLE + ' is still running. Close the game, then run this again.')
        return 1
    rc = {'install': install, 'restore': restore, 'status': status}[cmd](game_dir)
    if rc not in (0, ZONES_FAILED) and cmd == 'install':
        say('\nSomething went wrong; the game database was NOT changed. Copy the text above into the chat.')
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
