"""Unattended AI test races for F1 2021 (offline, PC). Windows only, Python 3.8+, needs Pillow and psutil.

What it does, per preset and run:
  1. installs the gamedatabases.bin preset with tools/gamedb/gamedb.py (game closed; original is backed up by that tool)
  2. starts F1 2021, drives the menus with keyboard/mouse input, checking each screen with Windows OCR
     (rules in menus.json: "when this text is on screen, do this")
  3. in the race, hands the player car over (strategy: retire, drive or park, see below) and logs the AI with
     tools/race_logger.py's Logger (telemetry UDP 127.0.0.1:20777, format 2021)
  4. closes the game, then the next preset
At the end it puts the original gamedatabases.bin and the save folder back and writes a comparison table.

Safety: input is only sent while the F1 2021 window is the foreground window. If you Alt+Tab away the script
waits. It never touches online features: menus.json only has offline Grand Prix rules, and the script stops if it
sees online/multiplayer text on screen.

Player car strategies (--player):
  retire  pause and retire right after the start; the AI keeps racing if the game lets us spectate
  drive   hold the throttle with Steering Assist on (set it in the game's assists first); car runs at the back
  park    do nothing; the car stays on the grid (last resort, it is an obstacle on the main straight)

Usage:
  python autorace.py probe                      screenshot + OCR of the game window (for writing menu rules)
  python autorace.py key ENTER | click "TEXT"   send one input to the game (testing)
  python autorace.py race LABEL                 navigate from wherever the game is and log one race (no install)
  python autorace.py run --presets stock,overhaul --runs 1

Presets: stock (original game) and overhaul (the current overhaul, the same build INSTALL.bat installs).
"""
import argparse, ctypes, ctypes.wintypes as W, json, os, re, shutil, socket, subprocess, sys, threading, time, struct
import psutil
from PIL import ImageGrab

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
PROJECT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import race_logger as RL  # noqa: E402

GAME_DIR = ''  # the F1 2021 folder, set in main() by tools/gamefolder.py
EXE_NAME = 'F1_2021_dx12.exe'
SAVE_DIR = os.path.join(os.environ.get('APPDATA', ''), 'GSE Saves', '1134570')
GAMEDB = os.path.join(TOOLS, 'gamedb', 'gamedb.py')
import overhaul  # noqa: E402  (the one install recipe)
import gamefolder  # noqa: E402  (asks for the F1 2021 folder)
PRESETS = {
    'stock': [],
    'overhaul': overhaul.PRESETS,
}
ONLINE_WORDS = re.compile(r'\b(MULTIPLAYER|ONLINE|LEAGUE|RANKED|UNRANKED|LOBBY|CROSSPLAY|EA ACCOUNT|SIGN IN)\b')

OUT = os.path.join(PROJECT, 'logs', 'autorace')
os.makedirs(OUT, exist_ok=True)
LOGFILE = os.path.join(OUT, 'autorace.log')


def log(*a):
    msg = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(msg, flush=True)
    with open(LOGFILE, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')


# ---------------------------------------------------------------- Windows input and windows
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()
U = ctypes.windll.user32
ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', W.WORD), ('wScan', W.WORD), ('dwFlags', W.DWORD), ('time', W.DWORD), ('dwExtraInfo', ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', W.LONG), ('dy', W.LONG), ('mouseData', W.DWORD), ('dwFlags', W.DWORD), ('time', W.DWORD), ('dwExtraInfo', ULONG_PTR)]


class _IU(ctypes.Union):
    _fields_ = [('ki', KEYBDINPUT), ('mi', MOUSEINPUT), ('pad', ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [('type', W.DWORD), ('u', _IU)]


VK = {'ENTER': 0x0D, 'ESC': 0x1B, 'UP': 0x26, 'DOWN': 0x28, 'LEFT': 0x25, 'RIGHT': 0x27, 'TAB': 0x09, 'SPACE': 0x20,
      'F1': 0x70, 'F2': 0x71, 'F3': 0x72, 'F5': 0x74, 'F6': 0x75, 'F7': 0x76, 'F8': 0x77, 'BACK': 0x08,
      'THROTTLE': 0x41, 'BRAKE': 0x5A, 'RESET': 0xA2, 'HOME': 0x24, 'END': 0x23, 'DELETE': 0x2E, 'PGDN': 0x22}
EXTENDED = {0x25, 0x26, 0x27, 0x28, 0x2E, 0x24, 0x23, 0x22, 0x21, 0x2D}
for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789':
    VK.setdefault(c, ord(c))


def _send_key(vk, up):
    scan = U.MapVirtualKeyW(vk, 0)
    flags = 0x0008 | (0x0002 if up else 0) | (0x0001 if vk in EXTENDED else 0)  # SCANCODE, KEYUP, EXTENDEDKEY
    i = INPUT(type=1)
    i.u.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    U.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))


def _send_mouse(flags):
    i = INPUT(type=0)
    i.u.mi = MOUSEINPUT(0, 0, 0, flags, 0, 0)
    U.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))


def game_proc():
    for p in psutil.process_iter(['name']):
        if (p.info['name'] or '').lower() == EXE_NAME.lower():
            return p
    return None


def game_hwnd():
    p = game_proc()
    if not p:
        return None
    found = []

    @ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def cb(h, _):
        pid = W.DWORD()
        U.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == p.pid and U.IsWindowVisible(h):
            r = W.RECT()
            U.GetWindowRect(h, ctypes.byref(r))
            found.append(((r.right - r.left) * (r.bottom - r.top), h))
        return True
    U.EnumWindows(cb, 0)
    return max(found)[1] if found else None


def game_in_front():
    h = U.GetForegroundWindow()
    pid = W.DWORD()
    U.GetWindowThreadProcessId(h, ctypes.byref(pid))
    p = game_proc()
    return bool(p and pid.value == p.pid)


def _take_back_from_claude():
    """The Claude desktop app comes to the front when it posts; take the foreground back for the game, but only
    from that app (anything else the person switched to is left alone, so Alt+Tab still pauses the automation)."""
    pid = W.DWORD()
    U.GetWindowThreadProcessId(U.GetForegroundWindow(), ctypes.byref(pid))
    try:
        name = psutil.Process(pid.value).name().lower()
    except Exception:
        return
    h = game_hwnd()
    if h and name == 'claude.exe':
        U.keybd_event(0x12, 0, 0, 0); U.keybd_event(0x12, 0, 2, 0)
        U.SetForegroundWindow(h)
        time.sleep(0.5)


def wait_front(timeout=None):
    """Block until the game is the foreground window. Input is never sent to anything else."""
    t0 = time.time()
    told = False
    while not game_in_front():
        if not game_proc():
            raise RuntimeError('game is not running')
        _take_back_from_claude()
        if game_in_front():
            break
        if not told:
            log('waiting: F1 2021 is not the foreground window (click the game or Alt+Tab back to it)')
            told = True
        if timeout and time.time() - t0 > timeout:
            return False
        time.sleep(1)
    if told:
        log('game is in front again, continuing')
        time.sleep(1)
    return True


HELD = set()


def key(name, hold=0.09, times=1, gap=0.35):
    vk = VK[name.upper()] if isinstance(name, str) else name
    for _ in range(times):
        wait_front()
        _send_key(vk, False)
        time.sleep(hold)
        _send_key(vk, True)
        time.sleep(gap)


def key_down(name):
    wait_front()
    vk = VK[name.upper()]
    _send_key(vk, False)
    HELD.add(vk)


def release_all():
    for vk in list(HELD):
        _send_key(vk, True)
        HELD.discard(vk)


def click(x, y):
    wait_front()
    U.SetCursorPos(int(x), int(y))
    time.sleep(0.25)
    U.SetCursorPos(int(x) + 1, int(y))
    time.sleep(0.25)
    _send_mouse(0x0002)
    time.sleep(0.08)
    _send_mouse(0x0004)
    time.sleep(0.4)


def park_mouse():
    """Move the cursor to the window corner so hover highlights do not fight keyboard navigation."""
    r = window_rect()
    if r:
        U.SetCursorPos(r[2] - 5, r[3] - 5)


# ---------------------------------------------------------------- screen and OCR
def window_rect():
    h = game_hwnd()
    if not h:
        return None
    r = W.RECT()
    U.GetWindowRect(h, ctypes.byref(r))
    return r.left, r.top, r.right, r.bottom


SHOT = os.path.join(OUT, 'last_screen_%d.png' % os.getpid())  # per process: parallel checks must not collide


def screen(save_as=None):
    """Returns list of (x, y, w, h, TEXT) in screen coordinates, text upper-cased."""
    r = window_rect()
    if not r:
        return []
    full = ImageGrab.grab(all_screens=True)
    vx, vy = U.GetSystemMetrics(76), U.GetSystemMetrics(77)
    img = full.crop((r[0] - vx, r[1] - vy, r[2] - vx, r[3] - vy))
    if img.width > 2600:  # OCR is faster and still reliable at about 1920 wide
        scale = img.width / 1920.0
        img = img.resize((1920, int(img.height / scale)))
    else:
        scale = 1.0
    try:
        img.save(SHOT)
    except OSError:
        time.sleep(0.5); return []
    if save_as:
        img.save(save_as)
    out = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(HERE, 'ocr.ps1'), SHOT],
                         capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
    lines = []
    for ln in out.splitlines():
        p = ln.split('\t')
        if len(p) == 5:
            x, y, w, h = (int(v) for v in p[:4])
            lines.append((r[0] + x * scale, r[1] + y * scale, w * scale, h * scale, p[4].upper().strip()))
    return lines


def find(lines, pattern):
    rx = re.compile(pattern, re.I)
    for ln in lines:
        if rx.search(ln[4]):
            return ln
    return None


def click_text(lines, pattern):
    ln = find(lines, pattern)
    if not ln:
        return False
    if ONLINE_WORDS.search(ln[4]):
        log('refusing to click an online/multiplayer item:', ln[4])
        return False
    click(ln[0] + ln[2] / 2, ln[1] + ln[3] / 2)
    return True


def text_of(lines):
    return ' | '.join(l[4] for l in lines)


# ---------------------------------------------------------------- telemetry
class Telemetry:
    """Reads the game's UDP feed. Keeps a small state for automation and feeds race_logger.Logger during the race."""

    def __init__(s, port=20777):
        s.sock = RL.open_socket(port)
        if s.sock is None:
            raise RuntimeError('UDP port %d is busy (close START_RACE_LOGGER first)' % port)
        s.last = 0; s.session_type = None; s.total_laps = None; s.track = None; s.paused = None; s.spectating = None
        s.player = 0; s.lapdata = {}; s.speed = {}; s.uid = None; s.logger = None; s.events = []; s.stop = False
        s.lock = threading.Lock()
        threading.Thread(target=s.loop, daemon=True).start()

    def start_logging(s, label):
        with s.lock:
            s.logger = RL.Logger(label)
            s.logger_uid = s.uid

    def loop(s):
        while not s.stop:
            try:
                data = s.sock.recv(2048)
            except socket.timeout:
                continue
            except OSError:
                return
            if len(data) < 24:
                continue
            fmt, _, _, _, pid, uid, st, frame, pc, _ = RL.HDR.unpack_from(data, 0)
            if fmt != 2021:
                continue
            s.last = time.time(); s.player = pc; s.uid = uid; o = 24
            if pid == 1:
                s.total_laps = data[o + 3]; s.session_type = data[o + 6]
                s.track = RL.TRACKS.get(struct.unpack_from('<b', data, o + 7)[0], 'unknown')
                s.paused = data[o + 14]; s.spectating = data[o + 15]
            elif pid == 2:
                for i in range(22):
                    f = RL.LAP.unpack_from(data, o + i * 43)
                    s.lapdata[i] = {'pos': f[7], 'lap': f[8], 'pit': f[9], 'driver': f[18], 'result': f[19], 'dist': f[5]}
            elif pid == 0:
                for i in range(22):
                    v = RL.MOT.unpack_from(data, o + i * 60)
                    s.speed[i] = (v[3] ** 2 + v[4] ** 2 + v[5] ** 2) ** 0.5 * 3.6
            elif pid == 3:
                code = data[o:o + 4].decode(errors='replace')
                s.events.append((time.time(), code))
            with s.lock:
                if s.logger is not None and uid == s.logger_uid:
                    try:
                        s.logger.handle(data)
                    except Exception as e:  # keep logging even if one packet is odd
                        log('logger error', e)

    def fresh(s, secs=3):
        return time.time() - s.last < secs

    def in_race(s):
        return s.fresh() and s.session_type in (10, 11)

    def ai_moving(s):
        return sum(1 for i, v in s.speed.items() if i != s.player and v > 60)


    def close(s):
        s.stop = True
        try:
            s.sock.close()
        except Exception:
            pass


def save_logger(L, outdir):
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, '%s_%s_%s' % (time.strftime('%Y%m%d_%H%M%S'), L.track, L.label))
    import csv
    with open(base + '_events.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['time', 'lap', 'type', 'car', 'other', 'pairing', 'info'])
        w.writeheader(); w.writerows(L.events)
    if getattr(L, 'dropped_events', None):
        with open(base + '_dropped_events.csv', 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=['time', 'lap', 'type', 'car', 'other', 'pairing', 'info'], extrasaction='ignore')
            w.writeheader(); w.writerows(L.dropped_events)
    summ = L.summary()
    with open(base + '_summary.json', 'w') as f:
        json.dump(summ, f, indent=1)
    log('saved', base, json.dumps(summ))
    return summ


# ---------------------------------------------------------------- menus
def load_rules():
    with open(os.path.join(HERE, 'menus.json'), encoding='utf-8') as f:
        return json.load(f)['rules']


def do_actions(actions, lines):
    for a in actions:
        op = a[0]
        if op == 'key':
            key(a[1], times=a[2] if len(a) > 2 else 1)
        elif op == 'click':
            if not click_text(lines, a[1]):
                log('  click target not found:', a[1])
                return False
        elif op == 'wait':
            time.sleep(a[1])
        elif op == 'park_mouse':
            park_mouse()
        elif op == 'rescan':
            lines = screen()
        elif op == 'call':
            if not globals()[a[1]]():
                raise RuntimeError('menu step %s failed (see log)' % a[1])
    return True


def _expect(pattern, what, tries=3):
    """Re-read the screen until pattern shows up. Returns the text, or None (logged) if it never does."""
    for _ in range(tries):
        time.sleep(1.2)
        txt = text_of(screen())
        if re.search(pattern, txt, re.I):
            return txt
    log('  setup: expected %s, screen shows: %s' % (what, txt[:300]))
    return None


def _k(name, times=1):
    """Menu key with a pause after it: keys sent while a page is still animating in are dropped."""
    for _ in range(times):
        key(name); time.sleep(0.9)


HUMAN_DRIVER = False   # True: the person drives the player car, so their own assists and manual starts are used


def setup_gp_settings():
    """Grand Prix settings hub (Start Event selected on arrival). Checks and, where needed, sets: steering assist on
    (which also sets braking assist High and traction control Full), Short session = 5 laps race, assisted race starts,
    clear weather. Then starts the event. Hub layout: Start Event | Assists, Weekend Structure, Weather | Rules & Flags,
    Simulation Settings. ESC from a page returns to the hub with that tile still selected."""
    # Assists
    _k('RIGHT'); _k('ENTER')
    txt = _expect(r'DRIVING PROFICIENCY|BRAKING ASSIST', 'assists page')
    if not txt:
        return False
    if HUMAN_DRIVER:
        # the person drives: their own saved setup (steering, braking, ABS and traction all off; auto gearbox)
        ALL_OFF = r'CUSTOM \| [<> ]*OFF \| [<> ]*OFF \| [<> ]*OFF \| [<> ]*OFF'
        if not re.search(ALL_OFF, txt):
            log('  setup: setting steering / braking / ABS / traction assists back to off')
            _k('DOWN'); _k('LEFT', times=2)      # steering assist: On -> Off
            _k('DOWN'); _k('LEFT', times=4)      # braking assist: High -> Off
            _k('DOWN'); _k('LEFT', times=2)      # ABS: On -> Off
            _k('DOWN'); _k('LEFT', times=3)      # traction control: Full -> Off
            _k('UP', times=4)
            if not _expect(ALL_OFF, 'steering / braking / ABS / traction all off'):
                return False
        log('  setup: assists ok (person drives: steering, braking, ABS, traction off)')
    else:
        if not re.search(r'HIGH \| [<> ]*ON \| [<> ]*FULL', txt):
            log('  setup: steering assist off, turning it on')
            _k('DOWN'); _k('RIGHT')
            if not _expect(r'HIGH \| [<> ]*ON \| [<> ]*FULL', 'steering on / braking high / ABS on / TC full'):
                return False
            _k('UP')
        log('  setup: assists ok (steering on, braking high, ABS on, TC full)')
    _k('ESC')
    # Weekend structure: session length Short = race 5 laps
    _k('DOWN'); _k('ENTER')
    if not _expect(r'PRACTICE FORMAT|WEEKEND STRUCTURE \|', 'weekend structure page'):
        return False
    _k('DOWN', times=2)
    if not _expect(r'RACE: 5 LAPS', 'session length Short (race 5 laps)'):
        return False
    log('  setup: weekend ok (race 5 laps)')
    _k('UP', times=2); _k('ESC')
    # Simulation settings: race starts assisted
    _k('RIGHT'); _k('ENTER')
    if not _expect(r'SIMULATION SETTINGS \||SURFACE TYPE|DIFFICULTY', 'simulation settings page'):
        return False
    _k('DOWN', times=7)
    txt = _expect(r'SPECIFY IF RACE STARTS|RELEASE THE \| CLUTCH|CLUTCH IN ORDER', 'race starts row')
    if not txt:
        return False
    want = 'MANUAL' if HUMAN_DRIVER else 'ASSISTED'
    if not re.search(r'\| [<> ]*%s \|' % want, txt):
        _k('LEFT' if HUMAN_DRIVER else 'RIGHT')
        if not _expect(r'\| [<> ]*%s \|' % want, 'race starts ' + want.lower()):
            return False
    log('  setup: simulation ok (%s starts)' % want.lower())
    _k('UP', times=7); _k('ESC')
    # Weather: clear
    _k('LEFT'); _k('DOWN'); _k('ENTER')
    txt = _expect(r'QUICK WEATHER|WEATHER AND TIME OF DAY \|', 'weather page')
    if not txt:
        return False
    if not re.search(r'CLEAR [\[(]DRY', txt):
        for _ in range(8):
            _k('RIGHT')
            if _expect(r'CLEAR [\[(]DRY', 'clear weather', tries=1):
                break
        else:
            return False
    log('  setup: weather ok (clear, dry)')
    _k('ESC')
    # back to Start Event and go
    _k('UP', times=2); _k('LEFT')
    if not _expect(r'RACE STYLE', 'Start Event tile selected'):
        return False
    _k('ENTER')
    log('  setup: start event')
    return True


def rule_matches(rule, lines):
    txt = text_of(lines)
    if any(not re.search(p, txt, re.I) for p in rule.get('when', [])):
        return False
    if any(re.search(p, txt, re.I) for p in rule.get('unless', [])):
        return False
    return True


def navigate_to_race(tel, timeout=600):
    """Apply menu rules until telemetry shows a race session with the cars on the grid."""
    rules = load_rules()
    t0 = time.time(); last_hit = time.time(); n = 0
    while time.time() - t0 < timeout:
        if tel.in_race():
            log('telemetry: race session is live (laps=%s, track=%s)' % (tel.total_laps, tel.track))
            return True
        wait_front()
        lines = screen()
        txt = text_of(lines)

        hit = None
        for r in rules:
            if rule_matches(r, lines):
                hit = r
                break
        if hit:
            n += 1
            log('screen "%s" -> %s' % (hit['name'], hit['do']))
            do_actions(hit['do'], lines)
            last_hit = time.time()
            time.sleep(hit.get('after', 1.5))
        else:
            if time.time() - last_hit > 45:
                snap = os.path.join(OUT, 'unknown_%s.png' % time.strftime('%H%M%S'))
                screen(save_as=snap)
                log('no rule matches this screen for 45 s, saved', snap, 'text:', txt[:400])
                last_hit = time.time()
            time.sleep(2)
    return False


# ---------------------------------------------------------------- race
def pause_and_retire():
    """Pause menu -> Retire -> confirm. Returns True if the menu items were found."""
    key('ESC'); time.sleep(1.5)
    for _ in range(3):
        lines = screen()
        # OCR sometimes clips the first letter of pause-menu items ("ETIRE FROM SESSION"), so it is optional here
        if click_text(lines, r'^R?ETIRE FROM'):
            time.sleep(1.5)
            lines = screen()
            if click_text(lines, r'^(Y?ES|C?ONFIRM|R?ETIRE)$'):
                return True
            key('ENTER')
            return True
        time.sleep(1)
    log('retire item not found on the pause screen:', text_of(screen())[:300])
    key('ESC')
    return False


CRUISE = [60, 75]          # throttle on below [0] km/h, off above [1]; lowered after every flashback
CRUISE_MIN = [40, 50]
MAX_FLASHBACKS = 30


def flashback():
    """Player car crashed or stuck: open the instant replay (the RESET binding opens it; on the Terminal Damage
    dialog its first, pre-selected item does), rewind a few seconds with F7, then F1 = flashback. True if back racing."""
    release_all()
    txt = text_of(screen())
    if re.search(r'TERMINAL DAMAGE', txt):
        key('ENTER')
    else:
        key('RESET', hold=0.2)
    time.sleep(2)
    txt = text_of(screen())
    if not re.search(r'REPLAY', txt):
        log('flashback: replay screen did not open, screen shows:', txt[:200])
        if re.search(r'PAUSE MENU', txt):
            key('ESC')
        return False
    key('F7', times=2); time.sleep(2.5)
    key('F1'); time.sleep(2.5)
    txt = text_of(screen())
    if re.search(r'REPLAY', txt) and not re.search(r'LAP \|', txt):
        log('flashback: still in replay after F1, screen shows:', txt[:200])
        return False
    return True


def run_race(tel, label, player='retire', outdir=OUT, max_minutes=40):
    """Called with the race session live. Hands the player car over and logs until the session ends."""
    tel.start_logging(label)
    log('logging race as', label, 'player strategy', player)
    t0 = time.time()
    # wait for lights out: AI cars moving
    while time.time() - t0 < 240 and tel.ai_moving() < 5:
        lines = screen() if int(time.time() - t0) % 10 == 0 else None
        if lines and find(lines, r'^(START RACE|CONTINUE|SKIP)'):
            pass
        time.sleep(1)
    log('lights out: %d AI cars moving' % tel.ai_moving())
    flashbacks = 0
    if player == 'drive':
        time.sleep(5)  # let the field clear before moving off from the back
    elif player == 'retire':
        time.sleep(8)  # let the start happen first
        ok = pause_and_retire()
        log('retire', 'done' if ok else 'FAILED')
    stuck = 0
    while time.time() - t0 < max_minutes * 60:
        with tel.lock:
            done = tel.logger.done
        if done:
            log('session end event received')
            break
        if not tel.fresh(4) and game_in_front():
            # F1 2021 pauses itself whenever it loses focus (e.g. a notification); resume it.
            txt = text_of(screen())
            if re.search(r'PAUSE MENU', txt) and not re.search(r'TERMINAL DAMAGE', txt):
                log('game paused itself (focus loss), resuming with ESC')
                key('ESC'); time.sleep(1)
        if not tel.fresh(20):
            log('no telemetry for 20 s')
            if not game_proc():
                break
        if player == 'drive':
            # Slow cruise with steering + braking assists: throttle only below CRUISE[0] km/h, released above
            # CRUISE[1] (full throttle overrides the braking assist). Crash or stuck -> flashback, then slower.
            for _ in range(4):
                sp = tel.speed.get(tel.player, 0)
                if not game_in_front():
                    release_all()
                elif sp > CRUISE[1] and HELD:
                    release_all()
                elif sp < CRUISE[0] and not HELD:
                    key_down('THROTTLE')
                time.sleep(0.25)
            stuck = stuck + 1 if sp < 10 and tel.fresh(3) and tel.ai_moving() > 3 else 0
            if stuck == 6 or (game_in_front() and stuck == 0 and int(time.time()) % 5 == 0
                              and re.search(r'TERMINAL DAMAGE', text_of(screen()))):
                release_all()
                if flashbacks >= MAX_FLASHBACKS or not flashback():
                    log('player car: flashback limit or flashback failed; stopping input, logging continues')
                    player = 'out'
                else:
                    flashbacks += 1
                    CRUISE[0] = max(CRUISE_MIN[0], CRUISE[0] - 10); CRUISE[1] = max(CRUISE_MIN[1], CRUISE[1] - 10)
                    log('flashback %d done, cruise now %d-%d km/h' % (flashbacks, CRUISE[0], CRUISE[1]))
                stuck = 0
        else:
            time.sleep(1)
    release_all()
    with tel.lock:
        L = tel.logger; tel.logger = None
    summ = save_logger(L, outdir)
    summ['player_strategy'] = player
    return summ


# ---------------------------------------------------------------- game process and presets
def launch_game():
    if game_proc():
        log('game already running')
    else:
        log('starting', EXE_NAME)
        # The exe has a 'Run as administrator' compatibility flag on this PC. An elevated game would ignore input from
        # this non-elevated script (Windows UIPI), so start it as the invoking user instead. The flag itself is untouched.
        env = dict(os.environ, __COMPAT_LAYER='RunAsInvoker')
        subprocess.Popen([os.path.join(GAME_DIR, EXE_NAME)], cwd=GAME_DIR, env=env)
    t0 = time.time()
    while time.time() - t0 < 180:
        if game_hwnd():
            time.sleep(5)
            return True
        time.sleep(2)
    raise RuntimeError('game window did not appear')


def close_game():
    p = game_proc()
    if not p:
        return
    log('closing the game')
    release_all()
    subprocess.run(['taskkill', '/PID', str(p.pid)], capture_output=True)
    try:
        p.wait(60)
    except psutil.TimeoutExpired:
        log('game did not close in 60 s, ending it')
        p.kill(); p.wait(30)
    time.sleep(5)


def gamedb(*args):
    r = subprocess.run([sys.executable, GAMEDB] + list(args), capture_output=True, text=True)
    log('gamedb', args[0], (r.stdout + r.stderr).strip()[-300:])
    if r.returncode:
        raise RuntimeError('gamedb %s failed' % args[0])
    return r.stdout


def install_preset(name):
    if game_proc():
        raise RuntimeError('game must be closed to install a preset')
    files = PRESETS[name]
    if not files:
        st = gamedb('status', GAME_DIR)
        if not st.strip().startswith('stock'):
            gamedb('restore', GAME_DIR)
    else:
        if overhaul.build_personalities(game=GAME_DIR) != 0:
            raise RuntimeError('could not generate the personalities preset')
        gamedb('install', GAME_DIR, *[os.path.join(PROJECT, f) for f in files])
    st = gamedb('status', GAME_DIR)
    return st.strip().splitlines()[0] if st.strip() else '?'


def backup_saves(dest):
    if os.path.isdir(SAVE_DIR):
        shutil.copytree(SAVE_DIR, dest)
        log('save folder backed up to', dest)


def restore_saves(src):
    if not os.path.isdir(src):
        return
    for name in os.listdir(SAVE_DIR):
        p = os.path.join(SAVE_DIR, name)
        shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    for name in os.listdir(src):
        s, d = os.path.join(src, name), os.path.join(SAVE_DIR, name)
        shutil.copytree(s, d) if os.path.isdir(s) else shutil.copy2(s, d)
    log('save folder restored from', src)


def one_race(tel, label, player, outdir):
    launch_game()
    if not navigate_to_race(tel):
        raise RuntimeError('could not reach the race from the menus (see logs/autorace/unknown_*.png)')
    return run_race(tel, label, player, outdir)


def cmd_run(a):
    if game_proc():
        sys.exit('Close F1 2021 first.')
    stamp = time.strftime('%Y%m%d_%H%M')
    outdir = os.path.join(OUT, stamp)
    os.makedirs(outdir, exist_ok=True)
    initial = gamedb('status', GAME_DIR).strip().splitlines()[0]
    save_bak = os.path.join(PROJECT, 'backups', 'saves_' + stamp)
    backup_saves(save_bak)
    tel = Telemetry()
    results = []
    try:
        for rnd in range(a.runs):
            for preset in a.presets.split(','):
                log('==== preset %s, run %d' % (preset, rnd + 1))
                installed = install_preset(preset)
                log('installed:', installed)
                try:
                    s = one_race(tel, preset, a.player, outdir)
                    s['installed'] = installed
                    results.append(s)
                except Exception as e:
                    log('race failed:', e)
                    results.append({'label': preset, 'error': str(e)})
                finally:
                    close_game()
    finally:
        release_all()
        close_game()
        tel.close()
        if initial.startswith('stock'):
            gamedb('restore', GAME_DIR)
        else:
            log('NOTE: the game had a non-stock preset before this run (%s); reinstall it with INSTALL.bat' % initial)
        restore_saves(save_bak)
        with open(os.path.join(outdir, 'runs.json'), 'w') as f:
            json.dump(results, f, indent=1)
        r = subprocess.run([sys.executable, os.path.join(TOOLS, 'compare_runs.py'), outdir], capture_output=True, text=True)
        log('comparison:\n' + r.stdout)


def main():
    global GAME_DIR
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('probe')
    k = sub.add_parser('key'); k.add_argument('name'); k.add_argument('times', nargs='?', type=int, default=1)
    c = sub.add_parser('click'); c.add_argument('pattern')
    rc = sub.add_parser('race'); rc.add_argument('label'); rc.add_argument('--player', default='retire', choices=['retire', 'drive', 'park'])
    r = sub.add_parser('run')
    r.add_argument('--presets', default='stock,overhaul')
    r.add_argument('--runs', type=int, default=1)
    r.add_argument('--player', default='retire', choices=['retire', 'drive', 'park'])
    a = ap.parse_args()
    if a.cmd in ('run', 'race'):
        GAME_DIR = gamefolder.resolve(ask=sys.stdin.isatty())
    if a.cmd == 'probe':
        snap = os.path.join(OUT, 'probe_%s.png' % time.strftime('%H%M%S'))
        for ln in screen(save_as=snap):
            print('%5d %5d  %s' % (ln[0], ln[1], ln[4]))
        print('saved', snap, '| game in front:', game_in_front())
    elif a.cmd == 'key':
        key(a.name, times=a.times)
    elif a.cmd == 'click':
        print('clicked' if click_text(screen(), a.pattern) else 'not found')
    elif a.cmd == 'race':
        tel = Telemetry()
        if not navigate_to_race(tel):
            sys.exit('could not reach the race')
        run_race(tel, a.label, a.player, os.path.join(OUT, 'manual'))
        tel.close()
    elif a.cmd == 'run':
        cmd_run(a)


if __name__ == '__main__':
    main()
