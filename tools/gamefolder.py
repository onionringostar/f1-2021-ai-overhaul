#!/usr/bin/env python3
"""Find the F1 2021 (or F1 2020) install folder for the mod tools. Python 3 standard library only.

Order: the F1_GAME environment variable if it is set, otherwise you are asked. The answer is saved in mod_config.json
(in the project folder, never committed) and offered as the default next time, so INSTALL.bat, RESTORE.bat and
COLLECT_DATA.bat use the same folder. A folder is accepted only if it holds the game's program (F1_2021_dx12.exe) and
game_package/gamedatabases. There is no built-in fallback path.
"""
import json
import os
import sys

import game

CONFIG = os.path.join(game.HOME, 'mod_config.json')
EXE = game.EXE_TEXT


def say(*a):
    print(*a, flush=True)


def is_game_folder(path):
    return (any(os.path.isfile(os.path.join(path, e)) for e in game.EXES)
            and os.path.isdir(os.path.join(path, 'game_package', 'gamedatabases')))


def saved():
    """The folder saved by an earlier run, or ''."""
    try:
        with open(CONFIG, encoding='utf-8') as f:
            return str(json.load(f).get('game_folder', '')).strip()
    except (OSError, ValueError, AttributeError):
        return ''


def save(path):
    with open(CONFIG, 'w', encoding='utf-8') as f:
        json.dump({'game_folder': path}, f, indent=2)
        f.write('\n')


def clean(text):
    # Drag and drop from Explorer adds quotes around the path.
    text = text.strip().strip('"').strip("'").strip()
    return os.path.normpath(text) if text else ''


def resolve(ask=True):
    """Return the game folder. With ask=True the user is asked (Enter keeps the saved one). Exits if there is none."""
    env = clean(os.environ.get('F1_GAME', ''))
    if env:
        if not is_game_folder(env):
            sys.exit('F1_GAME is set to %s, which has no %s and game_package\\gamedatabases.' % (env, EXE))
        return env
    default = saved()
    if default and not is_game_folder(default):
        say('The saved folder is no longer an %s folder: %s' % (game.TITLE, default))
        default = ''
    if not ask:
        if default:
            return default
        sys.exit('No %s folder is saved yet. Run INSTALL.bat once and type the folder.' % game.TITLE)
    for _ in range(3):
        if default:
            text = input('\n%s install folder (the one that holds %s).\n'
                         'Press Enter to use the saved one:\n  %s\n'
                         'or type or paste another folder: ' % (game.TITLE, EXE, default))
        else:
            text = input('\n%s install folder (the one that holds %s): ' % (game.TITLE, EXE))
        path = clean(text) if text.strip() else default
        if not path:
            say('Type or paste the folder.')
            continue
        if is_game_folder(path):
            if path != saved():
                save(path)
                say('Saved in mod_config.json, offered as the default next time: %s' % path)
            return path
        say('Not an %s folder: %s has no %s and game_package\\gamedatabases. Try again.' % (game.TITLE, path, EXE))
    sys.exit('No valid %s folder was given.' % game.TITLE)
