#!/usr/bin/env python3
"""Compare the AI-related values of F1 2020's and F1 2021's gamedatabases.bin.

Usage: python diff_2020_2021.py DUMP_2020.csv DUMP_2021.csv OUT.csv
  DUMP_*.csv = output of tools/gamedb/gamedb.py dump (the format and cipher are the same in both games).
Rows: section, key (generic name), what (2020 entity -> 2021 entity), value_2020, value_2021, status.
Car configs are matched by team (2020 vehicle_0..9 -> 2021 vehicle_18..27 "<team>_2021"),
drivers by driver id. Only standard library.
"""
import csv, re, sys

def load(p):
    return {r['name']: r['value'] for r in csv.DictReader(open(p, encoding='utf-8')) if r['name']}

def ids(db, kind):
    pat = re.compile(rf'entrants\.{kind}s\.{kind}_(\d+)\._metadata_$')
    return {v: int(m.group(1)) for k, v in db.items() for m in [pat.match(k)] if m}

def section(db, kind, i, sub):
    p = f'entrants.{kind}s.{kind}_{i}.{sub}.'
    return {k[len(p):]: v for k, v in db.items() if k.startswith(p)}

def main(a_path, b_path, out_path):
    a, b = load(a_path), load(b_path)
    rows = []
    def add(sec, key, what, va, vb):
        st = 'same' if va == vb else ('new in 2021' if va is None else ('removed in 2021' if vb is None else 'changed'))
        if st != 'same': rows.append((sec, key, what, va if va is not None else '', vb if vb is not None else '', st))
    for k in sorted(set(a) | set(b)):
        if k.startswith(('ai.', 'canned_events.', 'difficulty.')):
            add(k.split('.')[0] if not k.startswith('ai.') else '.'.join(k.split('.')[:2]), k, 'global', a.get(k), b.get(k))
    va, vb = ids(a, 'vehicle'), ids(b, 'vehicle')
    for team in ('redbull', 'ferrari', 'mclaren', 'lotus', 'mercedes', 'sauber', 'force_india', 'williams', 'toro_rosso', 'haas'):
        if team in va and team + '_2021' in vb:
            x, y = section(a, 'vehicle', va[team], 'ai_vehicle_config'), section(b, 'vehicle', vb[team + '_2021'], 'ai_vehicle_config')
            for k in sorted(set(x) | set(y)):
                add('ai_vehicle_config', k, f'{team} (2020) -> {team}_2021', x.get(k), y.get(k))
    da, dbi = ids(a, 'driver'), ids(b, 'driver')
    for d in sorted(set(da) & set(dbi)):
        for sub in ('ai_driver_config', 'driver_characteristics'):
            x, y = section(a, 'driver', da[d], sub), section(b, 'driver', dbi[d], sub)
            for k in sorted(set(x) | set(y)):
                add(sub, k, d, x.get(k), y.get(k))
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['section', 'key', 'what', 'value_2020', 'value_2021', 'status']); w.writerows(rows)
    print(len(rows), 'differences written to', out_path)

if __name__ == '__main__':
    main(*sys.argv[1:4])
