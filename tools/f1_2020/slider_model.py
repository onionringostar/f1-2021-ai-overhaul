#!/usr/bin/env python3
"""Model of the AI difficulty slider, traced in F1 2020's exe (F1_2020_dx12.exe, 2021-05 build).

Usage: python slider_model.py DUMP.csv [track ...]
  DUMP.csv = output of tools/gamedb/gamedb.py dump for a gamedatabases.bin (F1 2020 or F1 2021).
Prints, per track, the slider -> target lap time -> difficulty ratio d -> mass ratio chain, and the
10 behaviour-map values for a driver whose characteristics are all 0.5 / 1.0.
Only standard library. The chain is CONFIRMED for F1 2020; for F1 2021 it is the same data layout and
very likely the same code, but the 2021 code is protected and could not be read.
"""
import csv, sys

def lerp(a, b, t):
    return a + (b - a) * t

def clamp_between(v, a, b):
    lo, hi = min(a, b), max(a, b)
    return max(lo, min(hi, v))

def load(path):
    return {r['name']: r['value'] for r in csv.DictReader(open(path, encoding='utf-8')) if r['name']}

def tracks(db):
    out = {}
    for k, v in db.items():
        if k.startswith('tracks.Track_') and k.endswith('._metadata_') and k.count('.') == 2:
            i = k.split('.')[1]
            if db.get(f'tracks.{i}.ai_difficulty_modifiers.time'):
                out[v] = i
    return out

def table(db, t, story=False):
    p = f'tracks.{t}.ai_difficulty_modifiers{"_story_mode" if story else ""}.'
    f = lambda k: [float(x) for x in db[p + k].split(',')]
    pts = sorted(zip(f('time'), f('difficulty_ratio'), f('mass_ratio')))      # sorted by lap time, fastest first
    bp = int(db[p + 'max_dificulty_no_balast_slider_position'])
    mx = int(db[p + 'max_slider_position'])
    return pts, bp, mx

def target_time(pts, bp, mx, s):
    fastest, slowest = pts[0][0], pts[-1][0]
    full = next(x[0] for x in pts if x[1] == 1.0 and x[2] == 1.0)           # fastest point with ratio 1 and no weight cut
    if s <= bp:
        return clamp_between(lerp(slowest, full, s / bp), slowest, full)
    return clamp_between(lerp(full, fastest, (s - bp) / (mx - bp)), full, fastest)

def lookup(pts, t, col):
    if t <= pts[0][0]: return pts[0][col]
    if t >= pts[-1][0]: return pts[-1][col]
    for a, b in zip(pts, pts[1:]):
        if a[0] <= t <= b[0]:
            return clamp_between(lerp(a[col], b[col], (t - a[0]) / (b[0] - a[0]) if b[0] != a[0] else 0), a[col], b[col])

def maps(db):
    p = 'ai.difficulty.driver_data.parameter_maps.driver_parameter_mapping_'
    out = []
    for i in range(int(db['ai.difficulty.driver_data.parameter_maps._driver_parameter_mapping_instancecount_'])):
        g = lambda k: float(db[f'{p}{i}.{k}'])
        out.append((db[f'{p}{i}._metadata_'], db[f'{p}{i}.characteristic'],
                    g('high_difficulty_high_characteristic_mapping'), g('high_difficulty_low_characteristic_mapping'),
                    g('low_difficulty_high_characteristic_mapping'), g('low_difficulty_low_characteristic_mapping')))
    return out

def map_value(m, c, d):
    """Exactly the F1 2020 blend (function 0x1401BB400): characteristic first, then difficulty, each clamped."""
    _, _, hh, hl, lh, ll = m
    hi = clamp_between(lerp(hl, hh, c), hl, hh)
    lo = clamp_between(lerp(ll, lh, c), ll, lh)
    return clamp_between(lerp(lo, hi, d), lo, hi)

if __name__ == '__main__':
    db = load(sys.argv[1]); tr = tracks(db); want = sys.argv[2:] or sorted(tr)
    M = maps(db)
    for name in want:
        if name not in tr: print(name, 'not found'); continue
        pts, bp, mx = table(db, tr[name])
        print(f'== {name} ({tr[name]})  no-ballast slider {bp}, max {mx}')
        print('  slider  lap_time  d(ratio)  mass_ratio   ' + '  '.join(m[0][:14] + '(c=.5/1)' for m in M[:5]))
        for s in (0, 20, 40, 60, 70, 80, 90, 95, 100, 105, 110):
            t = target_time(pts, bp, mx, s); d = lookup(pts, t, 1); mr = lookup(pts, t, 2)
            vals = '  '.join(f'{map_value(m, .5, d):6.3f}/{map_value(m, 1, d):6.3f}      ' for m in M[:5])
            print(f'  {s:5d}  {t:8.3f}  {d:8.3f}  {mr:9.4f}   {vals}')
