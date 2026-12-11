"""Follow the menus.json rules from wherever the game is to the grid screen that shows START RACE, and stop there
WITHOUT pressing it (the person drives). Brings the game back to the front only when the Claude app has taken it.
Stops (exit 1) when a screen matches no rule for 60 s, or when the same rule fires 8 times in a row.
  python nav_to_grid.py
"""
import ctypes, ctypes.wintypes as W, os, sys, time, psutil
import autorace as A

U = ctypes.windll.user32


def fg_name():
    pid = W.DWORD(); U.GetWindowThreadProcessId(U.GetForegroundWindow(), ctypes.byref(pid))
    try:
        return psutil.Process(pid.value).name().lower()
    except Exception:
        return ''


def front():
    h = A.game_hwnd()
    if h and not A.game_in_front() and fg_name() == 'claude.exe':
        U.keybd_event(0x12, 0, 0, 0); U.keybd_event(0x12, 0, 2, 0)
        U.SetForegroundWindow(h); time.sleep(0.5)


A.HUMAN_DRIVER = '--human' in sys.argv
rules = [r for r in A.load_rules() if r['name'] != 'grid start race']
A.log('==== nav_to_grid: menus to the START RACE screen (not pressed)')
last_name, repeats, last_hit, skipped = None, 0, time.time(), False
t0 = time.time()
while time.time() - t0 < 900:
    front()
    if not A.game_in_front():
        time.sleep(2); continue
    lines = A.screen(); txt = A.text_of(lines)
    if A.find(lines, r'START RACE') and not A.find(lines, r'PAUSE MENU'):
        A.log('nav_to_grid: on the grid, START RACE showing; stopped here')
        print('AT GRID'); sys.exit(0)
    hit = next((r for r in rules if A.rule_matches(r, lines)), None)
    if hit:
        repeats = repeats + 1 if hit['name'] == last_name else 1
        last_name = hit['name']
        if repeats > 8:
            A.log('nav_to_grid: rule "%s" fired 8 times in a row, stopping. Screen: %s' % (hit['name'], txt[:300]))
            sys.exit(1)
        A.log('screen "%s" -> %s' % (hit['name'], hit['do']))
        A.do_actions(hit['do'], lines)
        last_hit = time.time(); skipped = False
        time.sleep(hit.get('after', 1.5))
    else:
        if time.time() - last_hit > 20 and not skipped:
            # intro / pre-race cutscenes have no menu text; ENTER skips them
            A.log('nav_to_grid: no rule for 20 s (video/cutscene?), pressing ENTER to skip')
            A.key('ENTER'); skipped = True
            time.sleep(3); continue
        if time.time() - last_hit > 60:
            snap = os.path.join(A.OUT, 'unknown_%s.png' % time.strftime('%H%M%S'))
            A.screen(save_as=snap)
            A.log('nav_to_grid: no rule matches for 60 s, stopping. Saved', snap, 'text:', txt[:300])
            sys.exit(1)
        time.sleep(2)
sys.exit(1)
