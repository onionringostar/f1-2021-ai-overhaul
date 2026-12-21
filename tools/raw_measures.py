#!/usr/bin/env python3
"""Per-race measures from the raw F1 2021 UDP recordings written by tools/autorace/autorace.py.

Input: logs/autorace/<stamp>/*_<track>_<label>.udp.gz. Each file is a gzip stream of records, struct '<dH'
(wall time, packet length) followed by the raw UDP packet (packet format 2021). Inputs are only read.
Python 3, standard library only (imports race_logger for HDR, PART and TRACKS; that starts nothing).

  python tools/raw_measures.py <dir or files...> [--include-partial] [--out PATH]

Prints a markdown report grouped by track and label (means over races) and writes raw_measures.md into the
first directory given (or the directory of the first file). A file whose gzip stream is cut short (the race is
still being written) is listed but left out of the means unless --include-partial is given.

Per race, all cars are counted (the player car is AI-driven in these races):
  cc           track-limit warnings: sum over cars of the last LapData warnings byte
  pena         penalties from PENA events, counted by (penaltyType, infringementType)
  offtrack     off-track excursions: CarTelemetry, a car with 3 or more wheels on surfaceType other than
               0 (tarmac) or 1 (rumble strip), counted on the transition from on-track, when speed > 60 km/h and
               the car is not in the pit lane (LapData pitStatus == 0)
  pit_stops    sum over cars of the last LapData numPitStops
  retirements  first LapData resultStatus 4 (DNF) or 7 (retired) per car, with the car's lap
  drs_cars     cars that ever reported CarDamage drsFault != 0
  eng/gb_max   maximum CarDamage engineDamage / gearBoxDamage (percent) over cars and time
  wing_n       front-wing damage events: FL+FR wing damage rising by DMG_STEP or more above the last reference
  sc           safety car deployments: Session safetyCarStatus going from 0 to 1 (full) or 2 (virtual);
               formation-lap status 3 is not counted
  med / best   AI lap times in seconds from LapData lastLapTimeInMS: laps 2+ with no pit visit (pitStatus != 0)
  win          winner total time: sum of the winner's lap times 1..N (N = Session totalLaps); None if a lap is
               missing. The winner is the first car to reach resultStatus 3 (finished).
"""
import sys, os, glob, gzip, struct, zlib, statistics, collections, argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import race_logger as RL  # HDR, PART, TRACKS, dec (no side effects on import)

REC = struct.Struct('<dH')
HDR = RL.HDR
HDR_SIZE = HDR.size  # 24
PID_SESSION, PID_LAP, PID_EVENT, PID_PART, PID_TEL, PID_DMG = 1, 2, 3, 4, 6, 10
N_CARS = 22
PACKET_SIZE = {PID_SESSION: 625, PID_LAP: 970, PID_EVENT: 36, PID_TEL: 1347, PID_DMG: 882}

# F1 2021 per-car layouts (packet format 2021)
LAP_CAR = struct.Struct('<IIHHfffBBBBBBBBBBBBBBHHB')  # 43 bytes: lastLapTimeInMS ... pitStopShouldServePen
TEL_CAR = struct.Struct('<HfffBbHBBH4H4B4BH4f4B')      # 60 bytes: speed ... surfaceType[4]
TEL_TAIL = struct.Struct('<BBb')                       # mfdPanelIndex, mfdPanelIndexSecondaryPlayer, suggestedGear
DMG_CAR = struct.Struct('<4f4B4B15B')                  # 39 bytes: tyresWear[4], tyresDamage[4], brakesDamage[4], 15 x u8
SES_HEAD = struct.Struct('<BbbBHBbBHHBBBBBB')          # weather .. numMarshalZones (19 bytes)
SES_MARSHAL = struct.Struct('<' + 'fb' * 21)           # marshal zones (105 bytes)
SES_FMT = ('<BbbBHBbBHHBBBBBB' + 'fb' * 21 + 'BBB' + 'BBBbbbbB' * 56 + 'BB' + 'III' + 'B' * 12)
SES = struct.Struct(SES_FMT)                           # whole Session body: 601 bytes, packet 625

# LapData field indices (tuple from LAP_CAR)
L_LAST, L_POS, L_LAP, L_PIT, L_STOPS, L_CC, L_RESULT = 0, 7, 8, 9, 10, 14, 19  # 2021 has one "warnings" byte, no corner-cut count
# CarDamage field indices (tuple from DMG_CAR; the 15 u8 start at 12)
D_FRONT_L, D_FRONT_R, D_DRS, D_GEARBOX, D_ENGINE = 12, 13, 18, 19, 20
# CarTelemetry: surfaceType[4] are the last four values
T_SPEED, T_SURF = 0, slice(27, 31)

SC_OFF = HDR_SIZE + SES_HEAD.size + SES_MARSHAL.size   # 148: safetyCarStatus
TOTAL_LAPS_OFF = HDR_SIZE + 3                          # 27: totalLaps
SC_DEPLOY = (1, 2)
DMG_STEP = 2                # percent; wing damage rise that counts as one event
OFF_WHEELS = 3
OFF_SPEED = 60.0
RESULT_FINISHED, RESULT_DNF, RESULT_RETIRED = 3, 4, 7

PEN_TYPE = {0: 'Drive through', 1: 'Stop Go', 2: 'Grid penalty', 3: 'Penalty reminder', 4: 'Time penalty',
            5: 'Warning', 6: 'Disqualified', 7: 'Removed from formation lap', 8: 'Parked too long',
            9: 'Tyre regulations', 10: 'Lap invalidated', 11: 'Lap and next lap invalidated',
            12: 'Lap invalidated (no reason)', 13: 'Lap and next invalidated (no reason)',
            14: 'Lap and previous invalidated', 15: 'Lap and previous invalidated (no reason)',
            16: 'Retired', 17: 'Black flag timer'}


def _check_layouts():
    """Assert the struct layouts against the known F1 2021 packet sizes."""
    checks = [
        (HDR_SIZE == 24, 'header size'),
        (LAP_CAR.size == 43 and HDR_SIZE + N_CARS * LAP_CAR.size == 970, 'LapData 970'),
        (TEL_CAR.size == 60 and HDR_SIZE + N_CARS * TEL_CAR.size + TEL_TAIL.size == 1347, 'CarTelemetry 1347'),
        (DMG_CAR.size == 39 and HDR_SIZE + N_CARS * DMG_CAR.size == 882, 'CarDamage 882'),
        (HDR_SIZE + N_CARS * struct.calcsize('<ffffff6h6f') + struct.calcsize('<30f') == 1464, 'Motion 1464'),
        (HDR_SIZE + SES.size == 625, 'Session 625'),
        (HDR_SIZE + struct.calcsize('<4s8s') == 36, 'Event 36'),
        (RL.PART.size == 56, 'participant 56'),
        (SC_OFF == 148 and TOTAL_LAPS_OFF == 27, 'Session field offsets'),
    ]
    for ok, what in checks:
        if not ok:
            raise AssertionError('struct layout check failed: ' + what)


_check_layouts()


def _read_exact(f, n):
    buf = b''
    while len(buf) < n:
        chunk = f.read(n - len(buf))
        if not chunk:
            break
        buf += chunk
    return buf


class PacketStream:
    """Iterates raw packets of one .udp.gz file. complete is True only if the gzip stream ended cleanly."""

    def __init__(self, path):
        self.path = path
        self.complete = False

    def __iter__(self):
        try:
            with gzip.open(self.path, 'rb') as f:
                while True:
                    hdr = _read_exact(f, REC.size)
                    if not hdr:
                        self.complete = True
                        return
                    if len(hdr) < REC.size:
                        return  # cut inside a record header
                    _, n = REC.unpack(hdr)
                    data = _read_exact(f, n)
                    if len(data) < n:
                        return  # cut inside a packet
                    yield data
        except (EOFError, OSError, zlib.error):
            return  # gzip stream cut short (file still being written, or damaged)


class Race:
    def __init__(self):
        self.t = 0.0
        self.packets = 0
        self.bad_size = collections.Counter()
        self.rewinds = 0
        self.n_active = None
        self.names = {}
        self.cars = {}
        self.total_laps = None
        self.sc_prev = None
        self.ev = []      # (session_time, kind, payload); pruned on rewinds
        self.first = {}   # (kind, car) -> session time of first occurrence; pruned on rewinds
        self.eng = []     # (session_time, max engine damage, max gearbox damage) per CarDamage packet

    # ---- state helpers -------------------------------------------------
    def car(self, i):
        s = self.cars.get(i)
        if s is None:
            s = self.cars[i] = {'lap': None, 'pit': 0, 'pitlaps': {}, 'cc': 0, 'stops': 0, 'pos': 0,
                                'front_ref': None, 'off': False, 'laps': {}, 'ret_lap': None}
        return s

    def active(self, i):
        if self.n_active is not None:
            return i < self.n_active
        s = self.cars.get(i)
        return bool(s and s['pos'] > 0)

    def _rewind(self, st):
        """A flashback moved session time back: drop everything recorded after st."""
        self.rewinds += 1
        self.ev = [e for e in self.ev if e[0] <= st]
        self.first = {k: t for k, t in self.first.items() if t <= st}
        self.eng = [e for e in self.eng if e[0] <= st]
        for s in self.cars.values():
            s['laps'] = {k: v for k, v in s['laps'].items() if v[0] <= st}
            s['pitlaps'] = {k: v for k, v in s['pitlaps'].items() if v <= st}
            s['front_ref'] = None
            s['off'] = False
        self.sc_prev = None

    # ---- packet handling -------------------------------------------------
    def feed(self, data):
        if len(data) < HDR_SIZE:
            return
        fmt, _, _, _, pid, _, st, _, _, _ = HDR.unpack_from(data, 0)
        if fmt != 2021:
            return
        if st < 1.0 and self.t > 5:
            return  # post-race packets restart session time at 0
        if st < self.t - 1.0 and self.t > 5:
            self._rewind(st)
        self.t = st
        self.packets += 1
        want = PACKET_SIZE.get(pid)
        if want is not None and len(data) != want:
            self.bad_size[pid] += 1
            return
        if pid == PID_LAP:
            self._lap(data)
        elif pid == PID_TEL:
            self._tel(data)
        elif pid == PID_DMG:
            self._dmg(data)
        elif pid == PID_SESSION:
            self._session(data)
        elif pid == PID_EVENT:
            self._event(data)
        elif pid == PID_PART and len(data) >= HDR_SIZE + 1 + N_CARS * RL.PART.size:
            self._part(data)

    def _part(self, data):
        n = data[HDR_SIZE]
        if n > N_CARS:
            return
        self.n_active = n
        for i in range(n):
            nm = RL.PART.unpack_from(data, HDR_SIZE + 1 + i * RL.PART.size)[7]
            self.names[i] = RL.dec(nm.split(b'\0')[0]) or 'car%d' % i

    def _lap(self, data):
        o = HDR_SIZE
        for i in range(N_CARS):
            if self.n_active is not None and i >= self.n_active:
                continue
            f = LAP_CAR.unpack_from(data, o + i * LAP_CAR.size)
            if self.n_active is None and f[L_POS] == 0:
                continue
            s = self.car(i)
            lap, last = f[L_LAP], f[L_LAST]
            s['pos'], s['lap'], s['pit'] = f[L_POS], lap, f[L_PIT]
            s['stops'], s['cc'] = f[L_STOPS], f[L_CC]
            if f[L_PIT]:
                s['pitlaps'].setdefault(lap, self.t)
            # lastLapTimeInMS always holds the time of lap (currentLapNum - 1)
            if lap >= 2 and last > 0 and (lap - 1) not in s['laps']:
                s['laps'][lap - 1] = (self.t, last, (lap - 1) in s['pitlaps'])
            res = f[L_RESULT]
            if res in (RESULT_DNF, RESULT_RETIRED) and ('ret', i) not in self.first:
                self.first[('ret', i)] = self.t
                s['ret_lap'] = lap
            if res == RESULT_FINISHED and ('fin', i) not in self.first:
                self.first[('fin', i)] = self.t

    def _tel(self, data):
        for i in range(N_CARS):
            if not self.active(i):
                continue
            f = TEL_CAR.unpack_from(data, HDR_SIZE + i * TEL_CAR.size)
            s = self.car(i)
            wheels = sum(1 for x in f[T_SURF] if x not in (0, 1))
            if wheels >= OFF_WHEELS:
                if not s['off'] and f[T_SPEED] > OFF_SPEED and not s['pit']:
                    self.ev.append((self.t, 'offtrack', (i, s['lap'])))
                s['off'] = True
            else:
                s['off'] = False

    def _dmg(self, data):
        eng = gb = 0
        for i in range(N_CARS):
            if not self.active(i):
                continue
            f = DMG_CAR.unpack_from(data, HDR_SIZE + i * DMG_CAR.size)
            s = self.car(i)
            eng = max(eng, f[D_ENGINE])
            gb = max(gb, f[D_GEARBOX])
            if f[D_DRS] and ('drs', i) not in self.first:
                self.first[('drs', i)] = self.t
            front = f[D_FRONT_L] + f[D_FRONT_R]
            ref = s['front_ref']
            if ref is None or front < ref:
                s['front_ref'] = front
            elif front - ref >= DMG_STEP:
                self.ev.append((self.t, 'wing', (i, s['lap'], front - ref)))
                s['front_ref'] = front
        self.eng.append((self.t, eng, gb))

    def _session(self, data):
        self.total_laps = data[TOTAL_LAPS_OFF]
        sc = data[SC_OFF]
        if self.sc_prev == 0 and sc in SC_DEPLOY:
            self.ev.append((self.t, 'sc', sc))
        self.sc_prev = sc

    def _event(self, data):
        if data[HDR_SIZE:HDR_SIZE + 4] == b'PENA':
            pt, it, veh, _oth, _tm, lap, _gained = struct.unpack_from('<BBBBBBB', data, HDR_SIZE + 4)
            self.ev.append((self.t, 'pena', (pt, it, veh, lap)))

    # ---- results ---------------------------------------------------------
    def summary(self):
        act = [i for i in range(N_CARS) if i in self.cars and self.active(i)]
        name = lambda i: self.names.get(i, 'car%d' % i)
        kinds = collections.defaultdict(list)
        for _t, k, p in self.ev:
            kinds[k].append(p)

        ai_laps = []
        for i in act:
            for _lap, (_t, ms, pitted) in self.cars[i]['laps'].items():
                if _lap >= 2 and not pitted and ms > 0:
                    ai_laps.append(ms / 1000.0)

        fins = sorted((t, i) for (k, i), t in self.first.items() if k == 'fin')
        rets = sorted((t, i) for (k, i), t in self.first.items() if k == 'ret')
        winner = fins[0][1] if fins else None
        win_total = None
        if winner is not None:
            wl = self.cars[winner]['laps']
            n = self.total_laps or 0
            if n and all(k in wl for k in range(1, n + 1)):
                win_total = sum(wl[k][1] for k in range(1, n + 1)) / 1000.0

        pena = collections.Counter((p[0], p[1]) for p in kinds['pena'])
        return {
            'packets': self.packets, 'bad_size': dict(self.bad_size), 'rewinds': self.rewinds,
            'n_active': len(act), 'total_laps': self.total_laps,
            'cc': sum(self.cars[i]['cc'] for i in act),
            'pit_stops': sum(self.cars[i]['stops'] for i in act),
            'pena': pena, 'pena_total': sum(pena.values()),
            'pena_detail': ['%s %d/%d L%s' % (name(p[2]), p[0], p[1], p[3]) for p in kinds['pena']],
            'offtrack': len(kinds['offtrack']),
            'offtrack_detail': ['%s L%s' % (name(p[0]), p[1]) for p in kinds['offtrack']],
            'retirements': [(name(i), self.cars[i]['ret_lap'], t) for t, i in rets],
            'n_ret': len(rets),
            'drs_cars': sum(1 for k in self.first if k[0] == 'drs'),
            'eng_max': max((e[1] for e in self.eng), default=None),
            'gb_max': max((e[2] for e in self.eng), default=None),
            'wing_n': len(kinds['wing']),
            'wing_detail': ['%s L%s +%d' % (name(p[0]), p[1], p[2]) for p in kinds['wing']],
            'wing_laps': [p[1] for p in kinds['wing']],
            'sc': len(kinds['sc']),
            'ai_laps': len(ai_laps),
            'med': statistics.median(ai_laps) if ai_laps else None,
            'best': min(ai_laps) if ai_laps else None,
            'win': win_total,
            'winner': name(winner) if winner is not None else None,
            'win_finish_t': fins[0][0] if fins else None,
        }


TRACK_NAMES = sorted(set(RL.TRACKS.values()), key=len, reverse=True)


def parse_name(path):
    """<stamp>_<track>_<label>.udp.gz, stamp = YYYYmmdd_HHMMSS. Track names may contain underscores."""
    base = os.path.basename(path)
    if base.endswith('.udp.gz'):
        base = base[:-len('.udp.gz')]
    parts = base.split('_')
    rest = '_'.join(parts[2:]) if len(parts) > 2 else ''
    for t in TRACK_NAMES:
        if rest == t:
            return t, ''
        if rest.startswith(t + '_'):
            return t, rest[len(t) + 1:]
    if len(parts) > 2:
        return parts[2], '_'.join(parts[3:])
    return 'unknown', rest


def analyse(path):
    stream = PacketStream(path)
    race = Race()
    for data in stream:
        race.feed(data)
    res = race.summary()
    track, label = parse_name(path)
    res.update(file=os.path.basename(path), track=track, label=label,
               complete=stream.complete and race.packets > 0)
    return res


# ---- report -------------------------------------------------------------------
def _mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def _num(v, fmt='%.1f'):
    return 'n/a' if v is None else fmt % v


def _clock(s):
    if s is None:
        return 'n/a'
    m, sec = divmod(s, 60.0)
    return '%d:%06.3f' % (int(m), sec)


def _pen_label(pt, it):
    return 'PT %d %s / IT %d' % (pt, PEN_TYPE.get(pt, '?'), it)


def _row_metrics(rs):
    """Per-race scalars used in the means."""
    return {
        'cc': rs['cc'], 'pena_total': rs['pena_total'], 'offtrack': rs['offtrack'], 'pit_stops': rs['pit_stops'],
        'n_ret': rs['n_ret'], 'drs_cars': rs['drs_cars'], 'eng_max': rs['eng_max'], 'gb_max': rs['gb_max'],
        'wing_n': rs['wing_n'], 'sc': rs['sc'], 'med': rs['med'], 'best': rs['best'], 'win': rs['win'],
    }


def render(results, include_partial):
    groups = collections.OrderedDict()
    for r in sorted(results, key=lambda r: (r['track'], r['label'], r['file'])):
        if 'error' in r:
            continue
        if r['complete'] or include_partial:
            groups.setdefault((r['track'], r['label']), []).append(r)
    n_err = sum(1 for r in results if 'error' in r)
    n_part = sum(1 for r in results if 'error' not in r and not r['complete'])
    n_ok = sum(len(v) for v in groups.values())

    out = ['# Raw race measures', '',
           'Files read: %d. Races averaged: %d. Partial (gzip cut short, still being written): %d%s. Unreadable: %d.'
           % (len(results), n_ok, n_part, ' (included)' if include_partial else ' (not averaged)', n_err),
           'All cars counted. Means are over races. AI lap times exclude lap 1 and laps with a pit visit.', '']

    out += ['## Means by track and label', '',
            '| Track | Label | Races | Warnings | Penalties | Off-track excursions | Pit stops | '
            'Retirements | DRS-fault cars | Max engine dmg % | Max gearbox dmg % | Front-wing dmg events | '
            'SC deployments | AI median lap (s) | AI best lap (s) | Winner time |',
            '|' + '---|' * 16]
    pen_keys = set()
    for (track, label), rs in groups.items():
        m = [_row_metrics(r) for r in rs]
        mean = lambda k: _mean([x[k] for x in m])
        out.append('| %s | %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
            track, label or '-', len(rs), _num(mean('cc')), _num(mean('pena_total')), _num(mean('offtrack')),
            _num(mean('pit_stops')), _num(mean('n_ret')), _num(mean('drs_cars')), _num(mean('eng_max')),
            _num(mean('gb_max')), _num(mean('wing_n')), _num(mean('sc')), _num(mean('med'), '%.3f'),
            _num(mean('best'), '%.3f'), _clock(mean('win'))))
        for r in rs:
            pen_keys.update(r['pena'].keys())
    out.append('')

    out += ['## Penalties by (penaltyType, infringementType), mean count per race', '']
    if pen_keys:
        keys = sorted(pen_keys)
        out.append('| Track | Label | ' + ' | '.join(_pen_label(*k) for k in keys) + ' |')
        out.append('|' + '---|' * (2 + len(keys)))
        for (track, label), rs in groups.items():
            cells = [_num(_mean([r['pena'].get(k, 0) for r in rs])) for k in keys]
            out.append('| %s | %s | %s |' % (track, label or '-', ' | '.join(cells)))
    else:
        out.append('No PENA events in the averaged races.')
    out.append('')

    out += ['## Per race', '',
            '| File | Track | Label | Complete | Packets | Bad-size packets | Retirements (car, lap) | '
            'Winner | Winner time / finish t | SC | Front-wing events (lap) | Penalties (car, PT/IT, lap) |',
            '|' + '---|' * 12]
    for r in sorted(results, key=lambda r: (r.get('track', ''), r.get('label', ''), r['file'])):
        if 'error' in r:
            out.append('| %s | | | error: %s | | | | | | | | |' % (r['file'], r['error']))
            continue
        rets = ', '.join('%s (L%s)' % (n, lap) for n, lap, _t in r['retirements']) or '-'
        wing = ', '.join(r['wing_detail']) or '-'
        pen = ', '.join(r['pena_detail']) or '-'
        bad = ', '.join('pid %d: %d' % (k, v) for k, v in sorted(r['bad_size'].items())) or '-'
        win = '%s / %s' % (_clock(r['win']), ('%.1f s' % r['win_finish_t']) if r['win_finish_t'] is not None else 'n/a')
        out.append('| %s | %s | %s | %s | %d | %s | %s | %s | %s | %d | %s | %s |' % (
            r['file'], r['track'], r['label'] or '-', 'yes' if r['complete'] else 'PARTIAL', r['packets'], bad,
            rets, r['winner'] or '-', win, r['sc'], wing, pen))
    out.append('')
    return '\n'.join(out)


def analyse_safe(path):
    try:
        return analyse(path)
    except Exception as e:  # keep going on odd files
        track, label = parse_name(path)
        return {'file': os.path.basename(path), 'track': track, 'label': label, 'error': repr(e),
                'complete': False}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Per-race measures from raw F1 2021 UDP recordings (.udp.gz).')
    ap.add_argument('paths', nargs='+', help='directories (searched recursively) or .udp.gz files')
    ap.add_argument('--include-partial', action='store_true',
                    help='also average races whose gzip stream is cut short (still being written)')
    ap.add_argument('--out', help='report path (default: raw_measures.md in the first directory)')
    a = ap.parse_args(argv)

    files, outdir = [], None
    for p in a.paths:
        if os.path.isdir(p):
            found = sorted(glob.glob(os.path.join(p, '**', '*.udp.gz'), recursive=True))
            files += found
            outdir = outdir or os.path.abspath(p)
        elif os.path.isfile(p):
            files.append(p)
            outdir = outdir or os.path.dirname(os.path.abspath(p))
        else:
            print('not found: %s' % p, file=sys.stderr)
    seen, uniq = set(), []
    for f in files:
        k = os.path.abspath(f)
        if k not in seen:
            seen.add(k)
            uniq.append(k)
    if not uniq:
        print('no .udp.gz files found', file=sys.stderr)
        return 1

    results = []
    for f in uniq:
        print('reading %s' % os.path.basename(f), file=sys.stderr)
        results.append(analyse_safe(f))

    text = render(results, a.include_partial)
    sys.stdout.write(text.encode('ascii', 'backslashreplace').decode('ascii'))
    out = a.out or os.path.join(outdir, 'raw_measures.md')
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(text)
    print('\nwrote %s' % out, file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
