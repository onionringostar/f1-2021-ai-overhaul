"""Offline test of the race logger's lap-time/pace summary using synthetic UDP packets (no game needed).
   python tools/test_logger_pace.py"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import race_logger as rl

def header(pid, t):
    return rl.HDR.pack(2021, 1, 18, 1, pid, 1, t, 0, 0, 255)
def participants(ai_flags):
    body = bytes([len(ai_flags)])
    for i in range(22):
        a = ai_flags[i] if i < len(ai_flags) else 1
        body += rl.PART.pack(a, 0, 0, 0, 0, i, 0, ('Car%d' % i).encode().ljust(48, b'\0'), 0)
    return header(4, 1.0) + body
def lapdata(t, rows):
    """rows: {car: (last_lap_ms, lap_num, pit_status)}"""
    body = b''
    for i in range(22):
        last, lap, pit = rows.get(i, (0, 1, 0))
        body += rl.LAP.pack(last, 0, 0, 0, 0.0, 0.0, 0.0, i + 1, lap, pit, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    return header(2, t) + body

def main():
    L = rl.Logger('t')
    L.handle(participants([0, 1, 1, 1]))   # car 0 is the human (AI flag 0)
    # per-car lap times in ms: car1 steady 95.0 s, car2 steady 96.0 s, car3 has a pit lap (must be ignored), player 99 s
    plan = {1: [96000, 95000, 95000, 95000], 2: [97000, 96000, 96000, 96000], 3: [97500, 95500, 130000, 95500], 0: [100000, 99000, 99000, 99000]}
    t = 10.0
    for lap in range(1, 5):                      # lap numbers 1..4 completed, now on lap+1
        L.handle(lapdata(t, {c: (plan[c][lap - 2] if lap > 1 else 0, lap, 0) for c in plan}))
        t += 5
        rows = {c: (plan[c][lap - 1], lap + 1, 0) for c in plan}
        if lap == 3:                                  # car 3 is in the pit lane during lap 3
            L.handle(lapdata(t - 1, {c: (0, lap, 1 if c == 3 else 0) for c in plan}))
        L.handle(lapdata(t, rows))
        t += 5
    p = L.pace()
    print(p)
    assert p['ai_lap_median_s'] == 95.5, p   # laps 2-4 of cars 1-3, pit lap of car 3 excluded
    assert p['ai_lap_best_s'] == 95.0
    assert p['ai_driver_median_spread_s'] == 1.0, p   # medians 95.0, 95.5, 96.0
    assert p['player_lap_median_s'] == 99.0
    # on-track passes: lap 1, pit-stop swaps (car 3 pits on lap 3, so laps 2-4 count as its stop) and the player are left out
    L.events = [{'time': 0, 'lap': lap, 'type': 'overtake', 'car': a, 'other': b, 'pairing': pair, 'info': ''} for lap, a, b, pair in (
        (1, 'Car1', 'Car2', 'AI-AI'), (2, 'Car1', 'Car2', 'AI-AI'), (4, 'Car1', 'Car3', 'AI-AI'), (4, 'Car0', 'Car1', 'AI-player'))]
    assert L.summary()['overtakes_real_AI_AI'] == 1, L.summary()
    assert L.summary()['logger_version'] == 5
    # a flashback to before lap 3 must drop the laps recorded after it
    L.rewind(12.0)
    assert all(l[3] <= 12.0 for l in L.laps)
    print('ok')
main()
