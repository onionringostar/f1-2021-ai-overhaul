"""Turn the hand-written track research (data/track_spots.tsv) into numeric lap-fraction zones.
usage: python build_track_table.py
reads  data/track_spots.tsv, data/stock_track_anchors.json, data/track_sources.tsv
writes data/track_zones.csv, data/track_zones.json and the per-track section of docs/TRACK_RESEARCH.md
Positions are fractions of a lap from the start line, the same unit the game's trackmarkup zones use.
Nothing here touches the game."""
import csv, json, os, re
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(root, *a)
anchors = json.load(open(P('data', 'stock_track_anchors.json')))
KIND = {'L': 'lockup', 'G': 'gear', 'D': 'drs_act'}

def pos(track, expr):
    m = re.fullmatch(r'([LGD])(\d+)([se])([+-]\d*\.?\d+)?', expr)
    if not m:
        return float(expr) % 1.0
    k, n, side, off = m.groups()
    z = anchors[track][KIND[k]][int(n) - 1]
    v = z[0] if side == 's' else z[1]
    return round((v + float(off or 0)) % 1.0, 4)

def suggest(ot, inc, lap1):
    """Map research weights onto the game's ai_override values (Default / Disable / Pressure).
    Pressure is used only for a track's top passing spots; Disable only where real drivers essentially never try."""
    ot, inc = int(ot), int(inc)
    if ot >= 3: return 'Default', 'Pressure'
    if ot >= 1: return 'Default', 'Default'
    if inc >= 2: return 'Disable', 'Disable'   # blind / walled / flat-out: nobody attacks or weaves here
    return 'Default', 'Default'

rows = []
for r in csv.DictReader((l for l in open(P('data', 'track_spots.tsv')) if not l.startswith('#')), delimiter='\t'):
    t = r['track']
    s, e = pos(t, r['start']), pos(t, r['end'])
    block, overtake = suggest(r['ot'], r['inc'], r['lap1'])
    # braking zone right at a DRS zone's end: the zone ends within 0.04 of the spot's start, or inside the spot's window
    drs_end = any(abs(((s - z[1]) + 0.5) % 1.0 - 0.5) < 0.04 or (s - 0.02) <= z[1] <= (e + 0.02) for z in anchors[t]['drs_act'])
    rows.append(dict(track=t, spot=r['spot'], corner=r['corner'], start=s, end=e,
                     overtake_weight=int(r['ot']), incident_weight=int(r['inc']), lap1_risk=int(r['lap1']), wet_risk=int(r['wet']),
                     pass_styles=r['pass'], incident_causes=r['causes'], position_confidence=r['conf'],
                     suggested_block=block, suggested_overtake=overtake,
                     defend_window_start=round((s - 0.03) % 1.0, 4) if int(r['ot']) >= 2 else '',
                     after_drs_zone=drs_end, sources=r['src'], note=r['note']))

fields = list(rows[0])
with open(P('data', 'track_zones.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fields); w.writeheader(); w.writerows(rows)
out = {}
for r in rows:
    out.setdefault(r['track'], []).append({k: v for k, v in r.items() if k != 'track'})
json.dump({'_about': 'Researched overtaking/incident spots per track, positions as lap fractions (game trackmarkup units). '
           'Built by tools/build_track_table.py from data/track_spots.tsv; see docs/TRACK_RESEARCH.md.', 'tracks': out},
          open(P('data', 'track_zones.json'), 'w'), indent=1)

# per-track markdown section
src = {r['key']: r for r in csv.DictReader(open(P('data', 'track_sources.tsv')), delimiter='\t')}
md = []
for t in sorted(out):
    md.append('### %s\n' % t.replace('_', ' ').title())
    md.append('| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |')
    md.append('|---|---|---|---|---|---|---|---|---|')
    for r in out[t]:
        refs = ', '.join('[%s](%s)' % (k, src[k]['url']) for k in r['sources'].split('|') if k in src) or '-'
        md.append('| **%s** %s | %.3f-%.3f | %d | %d | %d | %d | %s | %s | %s |' % (
            r['corner'], '' if r['position_confidence'] == 'high' else '(%s conf.)' % r['position_confidence'],
            r['start'], r['end'], r['overtake_weight'], r['incident_weight'], r['lap1_risk'], r['wet_risk'],
            r['pass_styles'].replace('|', ', ') or '-', r['incident_causes'].replace('|', ', ').replace('_', ' ') or '-', refs))
    md.append('')
    for r in out[t]:
        md.append('- **%s**: %s' % (r['corner'], r['note']))
    md.append('')
def overlap(a0, a1, b0, b1):
    span = lambda x0, x1: [(x0, x1)] if x0 <= x1 else [(x0, 1.0), (0.0, x1)]
    return any(min(p1, q1) > max(p0, q0) for p0, p1 in span(a0, a1) for q0, q1 in span(b0, b1))
md.append('### Where the stock game disagrees with real racing\n')
md.append('Stock AI override zones that ban blocking or overtaking in the braking half of a real passing spot (overtake weight 2 or more). These are the first candidates to change in a researched preset.\n')
md.append('| Track | Stock zone | Lap position | Stock setting | Real spot it covers |')
md.append('|---|---|---|---|---|')
for t in sorted(out):
    for name, z0, z1, blk, ovt, blue in anchors[t]['ai_override']:
        bans = [k for k, v in (('block', blk), ('overtake', ovt)) if v == 'Disable']
        hits = [r['corner'] for r in out[t] if r['overtake_weight'] >= 2 and overlap(z0, z1, r['start'], round((r['start'] + ((r['end'] - r['start']) % 1.0) / 2) % 1.0, 4))]  # braking half only
        if bans and hits:
            md.append('| %s | %s | %.3f-%.3f | %s disabled | %s |' % (t, name, z0, z1, ' and '.join(bans), '; '.join(hits)))
md.append('')
md.append('### Sources\n')
for k, r in src.items():
    md.append('- `%s`: [%s](%s) - %s' % (k, r['url'].split('/')[2], r['url'], r['what it supports']))
doc = P('docs', 'TRACK_RESEARCH.md')
text = open(doc).read()
a, b = '<!-- BEGIN GENERATED TRACKS -->', '<!-- END GENERATED TRACKS -->'
text = text.split(a)[0] + a + '\n\n' + '\n'.join(md) + '\n' + b + text.split(b)[1]
open(doc, 'w').write(text)
print('%d spots on %d tracks' % (len(rows), len(out)))
