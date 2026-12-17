#!/usr/bin/env python3
"""Install or remove the F1 2021 AI overhaul. Python 3 standard library only. Close the game first.

    python tools/overhaul.py install    back up the original game database (once), then install the overhaul
    python tools/overhaul.py restore    put the original game database and any changed track files back
    python tools/overhaul.py status     show what is installed

INSTALL.bat and RESTORE.bat call this. Game folder: asked for on each run (saved in mod_config.json), or set F1_GAME.

There is only ever one version of the overhaul in this folder: the files listed in PRESETS below. A new version
changes those files in place (git history keeps the old ones), so there are no v1/v2/v3 copies or installers.
Every install starts again from the backed-up original database, so installing twice never stacks.
"""
import os
import shutil
import subprocess
import sys

import gamefolder  # asks for the F1 2021 folder and remembers it

VERSION = 'v10'

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXE = 'F1_2021_dx12.exe'
PY = sys.executable

# Paths are relative to the project folder (every helper runs with it as the working folder).
TRAITS = 'mod/gamedb/personality_traits.csv'        # the per-driver personality table you edit
BASE_RATINGS = 'mod/gamedb/driver_base_ratings.csv'  # real-form ratings for drivers the game rates with placeholders
PERSONALITIES = 'mod/gamedb/personalities.txt'      # generated from the two files above at every install
PERSONALITY_BIAS = ['--bias', 'risk=-0.2', '--bias', 'defend=0.3']
PRESETS = [
    'mod/gamedb/racecraft.txt',         # awareness, room when defending and alongside
    PERSONALITIES,                      # per-driver traits
    'mod/gamedb/variety.txt',           # wet/slide spread by control, more race-pace shapes
    'mod/gamedb/natural_mistakes.txt',  # scripted spin-outs off, pressure lock-ups by track
    'mod/gamedb/organic.txt',           # bigger in-race pace swings, line variety, exit slides
    'mod/gamedb/tyres_pit_damage.txt',  # AI tyre wear, per-driver pit strategy, wing-damage response, off-line grip
]
DB_BACKUP = os.path.join(ROOT, 'backups', 'gamedb', 'gamedatabases.bin.original')
ZONE_BACKUP = os.path.join(ROOT, 'backups', '2021_asset_groups')
ZONE_STATE = os.path.join(ROOT, 'backups', 'installed.json')


def say(*a):
    print(*a, flush=True)


def run(args, quiet=False):
    """Run a helper script from the project folder; return its exit code."""
    r = subprocess.run([PY] + args, cwd=ROOT, capture_output=quiet, text=True)
    return r.returncode


def game_running():
    if os.name != 'nt':
        return False
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + EXE], capture_output=True, text=True).stdout
    return EXE.lower() in out.lower()


def build_personalities(game, out=PERSONALITIES, base=True):
    """Regenerate the personalities preset. base=False gives the earlier build without real-form ratings."""
    args = ['tools/gamedb/personalities.py', TRAITS, out, game] + PERSONALITY_BIAS
    if base:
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
    if run(['tools/install_zones.py', 'uninstall', game]) == 0:
        return 0
    if not os.path.isdir(ZONE_BACKUP):
        return 1
    say('Python restore failed, copying the saved original track files back directly.')
    shutil.copytree(ZONE_BACKUP, os.path.join(game, '2021_asset_groups'), dirs_exist_ok=True)
    os.remove(ZONE_STATE)
    return 0


def zone_tracks():
    """Every track the game has (all 24). Each gets the researched zones in mod/zones_balanced (see tools/build_zones.py)."""
    with open(os.path.join(ROOT, 'tools', 'track_files.tsv'), encoding='utf-8') as f:
        return sorted({line.split('\t')[0] for line in f if line.strip()})


def install_zones(game):
    """Researched zones on all 24 tracks: stock bans lifted at real passing spots (tools/balanced_rules.json), Pressure
    overtaking at each track's main passing spot and no-pass walled sections kept closed (data/track_zones.csv).
    Always rebuilt from the original game files (needs zstd, bundled) so old built files never linger."""
    tracks = zone_tracks()
    zdir = 'mod/zones_balanced'
    say('Building track zone files for %d tracks' % len(tracks))
    if run(['tools/build_zones.py', game, 'balanced', zdir] + tracks) != 0:
        return 1
    return run(['tools/install_zones.py', 'install', game, zdir] + tracks)


def install(game):
    say('Installing the F1 2021 AI overhaul %s into %s' % (VERSION, game))
    if build_personalities(game=game) != 0:
        return 1
    if os.path.exists(DB_BACKUP):
        # rules check on the whole build (nothing scripted or lap-gated, human slot untouched, values in range)
        if run(['tools/gamedb/check_overhaul.py', DB_BACKUP] + PRESETS) != 0:
            return 1
    if run(['tools/gamedb/gamedb.py', 'install', game] + PRESETS) != 0:
        return 1
    run(['tools/gamedb/gamedb.py', 'status', game])
    if install_zones(game) != 0:
        say('Track zone files were NOT installed (the rest of the overhaul is). Copy the text above into the chat.')
    return 0


def restore(game):
    say('Putting the original game files back in %s' % game)
    rc = 0
    if os.path.exists(DB_BACKUP):
        rc |= run(['tools/gamedb/gamedb.py', 'restore', game])
    else:
        say('game database: never changed by this mod, nothing to restore')
    rc |= restore_zones(game)
    status(game)
    return rc


def status(game):
    say('Overhaul in this folder: %s' % VERSION)
    run(['tools/gamedb/gamedb.py', 'status', game])
    say('track zone files: %s' % ('changed (RESTORE.bat puts them back)' if zones_installed() else 'original'))
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ''
    if cmd not in ('install', 'restore', 'status'):
        say(__doc__)
        return 2
    game_dir = gamefolder.resolve(ask=True)
    if cmd != 'status' and game_running():
        say('F1 2021 is still running. Close the game, then run this again.')
        return 1
    rc = {'install': install, 'restore': restore, 'status': status}[cmd](game_dir)
    if rc != 0 and cmd == 'install':
        say('\nSomething went wrong; the game database was NOT changed. Copy the text above into the chat.')
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
