#!/usr/bin/env python3
"""Read, change and install F1 2021's game_package/gamedatabases/gamedatabases.bin.

This one file holds the game's whole parameter table: global AI racecraft (ai.heat_vision_settings.*),
per car type (entrants.vehicles.vehicle_N.ai_vehicle_config.*), per driver
(entrants.drivers.driver_N.ai_driver_config.*), driver ratings (driver_statistics.*), rules, career data...

File format (build 1.18.874931, reverse engineered 2026-12-05):
  u32 record count
  per record: u32 key_lo, u32 key_hi, u8 type, u32 length, <length> bytes text, 0x00
  key = (key_hi << 32) | key_lo = FNV-1a 64 of the full dotted name, e.g.
        "entrants.drivers.driver_8.ai_driver_config.overtake.close_range_car_lengths_to_start_overtake"
  Records are sorted by key_hi. Arrays: count in "<parent>._<child>_instancecount_", elements "<parent>.<child>_<N>".
  Every value is stored as text, enciphered by a running additive key over the whole file:
        plain[i] = stored[i] - KEY[(pos + i) % 30],  KEY = "01AA2A44c7PxA6v23AL0INY7sA1Ab7",
        pos = 10 + total length of all earlier values (terminators not counted).
  Types seen: 0 int, 1 float, 2 string, 3 text, 4 id, 5/6 bool, 8 number list, 9 graph "@v2@...",
              11 int, 12 int, 13 string list, 14 vector, 17/18 other lists.

Preset files (applied in order, later lines win):
    name = value          set (text written as given; numbers re-formatted for the type)
    name *= 1.2           multiply the STOCK value (graphs: scales every point)
    name += 0.1           add to the STOCK value
    # comment             whole-line or trailing comments are ignored
  Name patterns:
    *                     in a segment matches any number: entrants.drivers.driver_*.ai_driver_config.x
    {driver_id}           an array element picked by its id: entrants.drivers.driver_{lewis_hamilton}.x
    @driver_id            shorthand for entrants.drivers.driver_{driver_id}.ai_driver_config
                          e.g. "@max_verstappen.overtake.oppertunist_overtake_time *= 0.8"
  Relative operators always use the value in the ORIGINAL file, so re-applying a preset never stacks.

Commands:
    gamedb.py verify   DB                         decode + re-encode, must be byte identical
    gamedb.py get      DB NAME...                 print values (patterns allowed)
    gamedb.py drivers  DB                         list driver slots, ids, team, numbers, ratings
    gamedb.py dump     DB OUT.csv [NAMES.txt]     every record; names from NAMES.txt (default: names.txt beside this file)
    gamedb.py build    DB OUT PRESET...           write a patched copy, print every change
    gamedb.py diff     DB_A DB_B [NAMES.txt]      list values that differ
    gamedb.py install  GAME_DIR PRESET...         back up the original once, then install a patched file
    gamedb.py restore  GAME_DIR                   put the original back (checked by SHA-256)
    gamedb.py status   GAME_DIR                   stock, patched or unknown

Backups go to <project>/backups/gamedb/ (project = two folders above this file). Python 3.8+, standard library only.
"""
import hashlib
import json
import os
import re
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import game  # noqa: E402  (F1 2021 unless F1_MOD_GAME=2020)

KEY = b"01AA2A44c7PxA6v23AL0INY7sA1Ab7"
KEY_START = 10
FNV_BASIS = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3
MASK64 = (1 << 64) - 1
DB_REL = os.path.join("game_package", "gamedatabases", "gamedatabases.bin")
STOCK_SHA256 = game.STOCK_DB
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = game.HOME
BACKUP_DIR = os.path.join(PROJECT, "backups", "gamedb")
TYPE_NAMES = {0: "int", 1: "float", 2: "string", 3: "text", 4: "id", 5: "bool", 6: "bool", 8: "numlist",
              9: "graph", 11: "int", 12: "int", 13: "strlist", 14: "vector", 17: "list", 18: "list"}
INT_TYPES = (0, 11, 12)


def fnv(text, h=FNV_BASIS):
    for c in text.encode("utf-8") if isinstance(text, str) else text:
        h = ((h ^ c) * FNV_PRIME) & MASK64
    return h


class Record:
    __slots__ = ("key", "type", "value")

    def __init__(self, key, typ, value):
        self.key, self.type, self.value = key, typ, value


class GameDB:
    def __init__(self, path):
        self.path = path
        with open(path, "rb") as f:
            data = f.read()
        self.raw = data
        self.records = []
        count = struct.unpack_from("<I", data, 0)[0]
        p, pos = 4, KEY_START
        for _ in range(count):
            lo, hi = struct.unpack_from("<II", data, p)
            typ = data[p + 8]
            n = struct.unpack_from("<I", data, p + 9)[0]
            enc = data[p + 13:p + 13 + n]
            if data[p + 13 + n] != 0:
                raise ValueError("record at 0x%x is not 0-terminated: unknown file layout" % p)
            plain = bytes((enc[i] - KEY[(pos + i) % 30]) & 0xFF for i in range(n))
            pos += n
            self.records.append(Record((hi << 32) | lo, typ, plain))
            p += 14 + n
        if p != len(data):
            raise ValueError("decoded %d of %d bytes: unknown file layout" % (p, len(data)))
        self.index = {r.key: r for r in self.records}
        if len(self.index) != len(self.records):
            raise ValueError("duplicate keys")

    def encode(self):
        out = [struct.pack("<I", len(self.records))]
        pos = KEY_START
        for r in self.records:
            v = r.value
            n = len(v)
            enc = bytes((v[i] + KEY[(pos + i) % 30]) & 0xFF for i in range(n))
            pos += n
            out.append(struct.pack("<IIBI", r.key & 0xFFFFFFFF, r.key >> 32, r.type, n))
            out.append(enc)
            out.append(b"\0")
        return b"".join(out)

    def rec(self, name):
        return self.index.get(fnv(name))

    def get(self, name):
        r = self.rec(name)
        return None if r is None else r.value.decode("utf-8", "replace")

    # ----- name patterns -------------------------------------------------------------------
    def element_by_id(self, array_prefix, ident):
        """array_prefix like 'entrants.drivers.driver_' -> 'entrants.drivers.driver_8' whose _metadata_ is ident."""
        misses = 0
        for n in range(5000):
            v = self.get("%s%d._metadata_" % (array_prefix, n))
            if v is None:
                misses += 1
                if misses > 20:
                    break
                continue
            misses = 0
            if v == ident:
                return "%s%d" % (array_prefix, n)
        return None

    def expand(self, pattern):
        """Return the existing names that match a pattern (see module help)."""
        if pattern.startswith("@"):
            ident, _, rest = pattern[1:].partition(".")
            pattern = "entrants.drivers.driver_{%s}.ai_driver_config" % ident + ("." + rest if rest else "")
        m = re.search(r"\{([^}]+)\}", pattern)
        while m:
            el = self.element_by_id(pattern[:m.start()], m.group(1))
            if el is None:
                raise KeyError("no element with id %r for %s" % (m.group(1), pattern[:m.start()]))
            pattern = el + pattern[m.end():]
            m = re.search(r"\{([^}]+)\}", pattern)
        if "*" not in pattern:
            return [pattern] if fnv(pattern) in self.index else []
        names = [""]
        parts = re.split(r"(\*)", pattern)
        for part in parts:
            if part == "*":
                names = [n + str(i) for n in names for i in range(500)]
            else:
                names = [n + part for n in names]
            if len(names) > 2000000:
                raise ValueError("pattern too broad: " + pattern)
        return [n for n in names if fnv(n) in self.index]


# ----- value formatting ------------------------------------------------------------------------
def fmt_number(x, typ):
    if typ in INT_TYPES:
        return str(int(round(x)))
    s = ("%.6f" % x).rstrip("0")
    return s + "0" if s.endswith(".") else s


def scale_graph(text, op, k):
    m = re.match(r"@v2@minx:([^,]+),maxx:([^,]+),miny:([^,]+),maxy:([^,]+),(.*)$", text)
    if not m:
        raise ValueError("unknown graph format: " + text[:40])
    minx, maxx, miny, maxy, pts = m.groups()
    lo, hi = float(miny), float(maxy)
    if op == "*=":
        lo, hi = lo * k, hi * k
        if lo > hi:
            raise ValueError("negative factor on a graph is not supported")
    else:
        lo, hi = lo + k, hi + k
    return "@v2@minx:%s,maxx:%s,miny:%s,maxy:%s,%s" % (minx, maxx, fmt_number(lo, 1), fmt_number(hi, 1), pts)


def same_number(text, stock):
    """Keep the stock text when a number keeps its value (e.g. "2" and "2.0"): no format-only changes."""
    try:
        return stock if float(text) == float(stock) else text
    except ValueError:
        return text


def new_value(stock_rec, op, arg):
    typ, stock = stock_rec.type, stock_rec.value.decode("utf-8")
    if op == "=":
        if typ in INT_TYPES + (1,):
            return same_number(fmt_number(float(arg), typ), stock)
        if typ in (5, 6):
            if arg.lower() not in ("true", "false"):
                raise ValueError("bool value must be True or False")
            return arg.capitalize() if stock[:1].isupper() else arg.lower()
        return arg
    k = float(arg)
    if typ == 9:
        return scale_graph(stock, op, k)
    if typ not in INT_TYPES + (1,):
        raise ValueError("%s needs a number, but the value type is %s" % (op, TYPE_NAMES.get(typ, typ)))
    x = float(stock)
    return same_number(fmt_number(x * k if op == "*=" else x + k, typ), stock)


LINE_RE = re.compile(r"^\s*(\S.*?)\s*(\*=|\+=|=)\s*(.*?)\s*$")  # names may contain spaces ("Per-race DNF")


def read_preset(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for no, line in enumerate(f, 1):
            line = "" if line.lstrip().startswith("#") else re.sub(r"\s+#.*$", "", line).strip()
            if not line:
                continue
            m = LINE_RE.match(line)
            if not m:
                raise ValueError("%s:%d: cannot read %r" % (path, no, line))
            out.append((path, no) + m.groups())
    return out


def apply_presets(stock, presets, verbose=True):
    """Apply preset files to a copy of stock. Returns (patched GameDB, list of changes)."""
    patched = GameDB(stock.path)
    final = {}
    for path in presets:
        for src, no, pat, op, arg in read_preset(path):
            names = stock.expand(pat)
            if not names:
                raise KeyError("%s:%d: no setting matches %s" % (src, no, pat))
            for name in names:
                r = stock.rec(name)
                final[name] = (new_value(r, op, arg), "%s:%d" % (os.path.basename(src), no))
    changes = []
    for name, (val, src) in sorted(final.items()):
        r = patched.rec(name)
        old = r.value.decode("utf-8")
        if val != old:
            r.value = val.encode("utf-8")
            changes.append((name, old, val, src))
    if verbose:
        for name, old, val, src in changes:
            print("%-95s %s -> %s   (%s)" % (name, short(old), short(val), src))
        print("%d values changed" % len(changes))
    return patched, changes


def short(s, n=40):
    return s if len(s) <= n else s[:n - 3] + "..."


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_checked(db, out):
    data = db.encode()
    tmp = out + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    check = GameDB(tmp)  # must decode cleanly
    for a, b in zip(db.records, check.records):
        if a.key != b.key or a.value != b.value or a.type != b.type:
            os.remove(tmp)
            raise RuntimeError("re-read check failed, nothing written")
    os.replace(tmp, out)
    return sha256(out)


# ----- names catalogue for dump/diff -------------------------------------------------------------
def load_names(db, path=None):
    names = {}
    path = path or os.path.join(HERE, "names.txt")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                n = line.strip()
                if n and not n.startswith("#"):
                    names[fnv(n)] = n
    # per-driver and per-vehicle blocks are generated from the templates in element 0
    for arr, count in (("entrants.drivers.driver_", "entrants.drivers._driver_instancecount_"),
                       ("entrants.vehicles.vehicle_", "entrants.vehicles._vehicle_instancecount_")):
        try:
            n = int(db.get(count) or 0)
        except ValueError:
            n = 0
        rels = [nm[len(arr) + 2:] for nm in list(names.values()) if nm.startswith(arr + "0.")]
        for i in range(n):
            for rel in rels:
                nm = "%s%d.%s" % (arr, i, rel)
                names.setdefault(fnv(nm), nm)
    return names


# ----- commands ----------------------------------------------------------------------------------
def cmd_verify(path):
    db = GameDB(path)
    ok = db.encode() == db.raw
    print("%s: %d records, round trip %s, sha256 %s (%s)" % (
        path, len(db.records), "OK (byte identical)" if ok else "FAILED", sha256(path),
        STOCK_SHA256.get(sha256(path), "not a known stock file")))
    return 0 if ok else 1


def cmd_get(path, pats):
    db = GameDB(path)
    for pat in pats:
        names = db.expand(pat)
        if not names:
            print("%s: not found" % pat)
        for n in names:
            r = db.rec(n)
            print("%s [%s] = %s" % (n, TYPE_NAMES.get(r.type, r.type), r.value.decode("utf-8", "replace")))
    return 0


def driver_table(db):
    rows = []
    count = int(db.get("entrants.drivers._driver_instancecount_"))
    stats = {}
    for h in range(int(db.get("driver_statistics.driver_statistics._DriverStatisticsHolder_instancecount_") or 0)):
        p = "driver_statistics.driver_statistics.DriverStatisticsHolder_%d" % h
        d = db.get(p + ".driver")
        st = {}
        for j in range(5):
            info = db.get("%s.Statistic_%d.info" % (p, j))
            ev = db.get("%s.Statistic_%d.evolution" % (p, j)) or ""
            st[info] = graph_start(ev)
        stats[d] = st
    for i in range(count):
        p = "entrants.drivers.driver_%d" % i
        did = db.get(p + "._metadata_")
        rows.append((i, did, db.get(p + ".car_number"), stats.get(did, {})))
    return rows


def graph_start(text):
    """Value of a 0..100 stat evolution graph at its start (x = 0)."""
    m = re.match(r"@v2@minx:[^,]+,maxx:[^,]+,miny:([^,]+),maxy:([^,]+),(.*)$", text or "")
    if not m:
        return None
    lo, hi = float(m.group(1)), float(m.group(2))
    pts = [p.split(":") for p in m.group(3).split(",")]
    y = float(pts[1][1]) if len(pts) > 1 else float(pts[0][1])
    return round(lo + y * (hi - lo))


def cmd_drivers(path):
    db = GameDB(path)
    print("%-5s %-28s %-4s %s" % ("slot", "driver id", "no.", "experience/racecraft/awareness/pace (start of graph)"))
    for i, did, num, st in driver_table(db):
        s = "/".join(str(st.get(k, "-")) for k in ("experience", "racecraft", "awareness", "pace")) if st else ""
        print("%-5s %-28s %-4s %s" % ("%d" % i, did, num or "", s))
    return 0


def cmd_dump(path, out, names_path=None):
    import csv
    db = GameDB(path)
    names = load_names(db, names_path)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "key", "type", "value"])
        rows = []
        for r in db.records:
            rows.append((names.get(r.key, ""), "%016x" % r.key, TYPE_NAMES.get(r.type, str(r.type)),
                         r.value.decode("utf-8", "replace")))
        rows.sort(key=lambda x: (x[0] == "", x[0], x[1]))
        w.writerows(rows)
    known = sum(1 for r in db.records if r.key in names)
    print("wrote %s: %d records, %d with a known name" % (out, len(db.records), known))
    return 0


def cmd_build(path, out, presets):
    stock = GameDB(path)
    patched, changes = apply_presets(stock, presets)
    digest = write_checked(patched, out)
    print("wrote %s (sha256 %s)" % (out, digest))
    return 0


def cmd_diff(a, b, names_path=None):
    da, dbb = GameDB(a), GameDB(b)
    names = load_names(da, names_path)
    n = 0
    for r in da.records:
        r2 = dbb.index.get(r.key)
        if r2 is None or r2.value != r.value:
            n += 1
            print("%s: %s -> %s" % (names.get(r.key, "%016x" % r.key), short(r.value.decode("utf-8", "replace")),
                                    "(missing)" if r2 is None else short(r2.value.decode("utf-8", "replace"))))
    print("%d differences" % n)
    return 0


def state_path():
    return os.path.join(BACKUP_DIR, "state.json")


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def save_state(st):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    with open(state_path(), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=2)


def ensure_backup(game_dir):
    live = os.path.join(game_dir, DB_REL)
    st = load_state()
    orig = os.path.join(BACKUP_DIR, "gamedatabases.bin.original")
    if os.path.exists(orig):
        if sha256(orig) != st.get("original_sha256"):
            raise RuntimeError("backup %s does not match its recorded SHA-256; not touching anything" % orig)
        return orig, st
    cur = sha256(live)
    if cur not in STOCK_SHA256:
        raise RuntimeError("the game's gamedatabases.bin is not a known stock file (sha256 %s). Verify the game "
                           "files in Steam first, or copy a stock file into %s yourself." % (cur, orig))
    os.makedirs(BACKUP_DIR, exist_ok=True)
    shutil.copy2(live, orig)
    if sha256(orig) != cur:
        raise RuntimeError("backup copy is not identical; stopping")
    st["original_sha256"] = cur
    save_state(st)
    print("backed up original to %s" % orig)
    return orig, st


def cmd_install(game_dir, presets):
    live = os.path.join(game_dir, DB_REL)
    orig, st = ensure_backup(game_dir)
    cur = sha256(live)
    if cur not in (st["original_sha256"], st.get("installed_sha256")):
        raise RuntimeError("the game's file changed since the last install (game update or another mod?). "
                           "Run 'restore' or verify game files, then install again.")
    stock = GameDB(orig)
    patched, changes = apply_presets(stock, presets)
    digest = write_checked(patched, live)
    st["installed_sha256"] = digest
    st["installed_presets"] = [os.path.basename(p) for p in presets]
    st["installed_changes"] = len(changes)
    save_state(st)
    print("installed into %s (sha256 %s)" % (live, digest))
    return 0


def cmd_restore(game_dir):
    live = os.path.join(game_dir, DB_REL)
    st = load_state()
    orig = os.path.join(BACKUP_DIR, "gamedatabases.bin.original")
    if not os.path.exists(orig):
        print("no backup in %s: nothing was installed by this tool" % BACKUP_DIR)
        return 1
    if sha256(orig) != st.get("original_sha256"):
        print("backup does not match its recorded SHA-256; use Steam 'Verify integrity of game files' instead")
        return 1
    shutil.copy2(orig, live)
    ok = sha256(live) == st["original_sha256"]
    st.pop("installed_sha256", None)
    st.pop("installed_presets", None)
    save_state(st)
    print("restored original gamedatabases.bin: %s" % ("OK, SHA-256 matches" if ok else "COPY MISMATCH"))
    return 0 if ok else 1


def cmd_status(game_dir):
    live = os.path.join(game_dir, DB_REL)
    cur = sha256(live)
    st = load_state()
    if cur in STOCK_SHA256 or cur == st.get("original_sha256"):
        print("stock (sha256 %s)" % cur)
    elif cur == st.get("installed_sha256"):
        print("patched by gamedb.py with %s (%s values changed)" % (
            ", ".join(st.get("installed_presets", [])), st.get("installed_changes")))
    else:
        print("unknown file (sha256 %s): not stock and not installed by this tool" % cur)
    return 0


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    cmd, args = argv[1], argv[2:]
    try:
        if cmd == "verify":
            return cmd_verify(args[0])
        if cmd == "get":
            return cmd_get(args[0], args[1:])
        if cmd == "drivers":
            return cmd_drivers(args[0])
        if cmd == "dump":
            return cmd_dump(args[0], args[1], args[2] if len(args) > 2 else None)
        if cmd == "build":
            return cmd_build(args[0], args[1], args[2:])
        if cmd == "diff":
            return cmd_diff(args[0], args[1], args[2] if len(args) > 2 else None)
        if cmd == "install":
            return cmd_install(args[0], args[1:])
        if cmd == "restore":
            return cmd_restore(args[0])
        if cmd == "status":
            return cmd_status(args[0])
    except (KeyError, ValueError, RuntimeError, OSError) as e:
        print("ERROR: %s" % e)
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
