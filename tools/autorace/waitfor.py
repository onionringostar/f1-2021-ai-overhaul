"""Wait until the game screen shows text matching REGEX (or timeout). Sends no game input; only brings the window
to the front (Alt-tap + SetForegroundWindow) when the Claude app has taken it.
  python waitfor.py REGEX [TIMEOUT_S]
"""
import ctypes, re, sys, time
import autorace as A

U = ctypes.windll.user32
rx = re.compile(sys.argv[1], re.I)
limit = float(sys.argv[2]) if len(sys.argv) > 2 else 120
t0 = time.time()
txt = ''
while time.time() - t0 < limit:
    h = A.game_hwnd()
    if h and not A.game_in_front():
        U.keybd_event(0x12, 0, 0, 0); U.keybd_event(0x12, 0, 2, 0)
        U.SetForegroundWindow(h)
        time.sleep(0.5)
    if h and A.game_in_front():
        txt = A.text_of(A.screen())
        if rx.search(txt):
            print('MATCH after %.0f s: %s' % (time.time() - t0, txt[:300]))
            sys.exit(0)
    time.sleep(3)
print('TIMEOUT, last text:', txt[:300])
sys.exit(1)
