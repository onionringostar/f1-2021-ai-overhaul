"""Menu exploration helper. Brings the game to the front (Alt-tap + SetForegroundWindow), optionally sends keys,
then saves a screenshot and prints the OCR text.

  python look.py NAME [KEY[xN] ...]     e.g.  python look.py main DOWNx2 ENTER
Screenshots go to logs/autorace/explore/NAME.png
"""
import ctypes, os, sys, time
import autorace as A

U = ctypes.windll.user32


def front():
    h = A.game_hwnd()
    if not h:
        sys.exit('game is not running')
    if not A.game_in_front():
        U.keybd_event(0x12, 0, 0, 0); U.keybd_event(0x12, 0, 2, 0)
        U.ShowWindow(h, 9)
        U.SetForegroundWindow(h)
        time.sleep(0.5)
    if not A.game_in_front():
        sys.exit('could not bring the game to the front')


name = sys.argv[1]
front()
for k in sys.argv[2:]:
    kn, _, n = k.partition('x')
    A.key(kn, times=int(n or 1))
    time.sleep(0.6)
time.sleep(1.2)
d = os.path.join(A.OUT, 'explore'); os.makedirs(d, exist_ok=True)
p = os.path.join(d, name + '.png')
print(A.text_of(A.screen(save_as=p)))
print('saved', p)
