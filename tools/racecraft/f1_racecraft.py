#!/usr/bin/env python3
"""
F1 2021 (PC, build 874931) racecraft settings reader / patcher.

Offline single-player use only. Reads, and on request changes, the game's global
parameter table in memory while the game runs. Nothing on disk is modified:
restarting the game (or the `restore` command) brings back stock values.

How the game stores these settings (found by static analysis of F1_2021_dx12.exe):
  * Every setting ("ai.heat_vision_settings.vehicle_awareness_time", ...) lives in one
    global hash table. Key = FNV-1a 64 hash of the full dotted name.
  * The lookup function is at RVA 0x1E4E160. It reads the table owner from a global
    pointer (RVA 0x2F34160), table = [owner + 0x38], a robin_hood flat map:
        +0x10 entries (16 bytes each: u64 hash, u64 node pointer)
        +0x18 info bytes (non zero = slot used)
        +0x20 element count, +0x28 mask
  * A node holds the value at node+0x08 (float, int or bool). Text values are stored
    XOR-obfuscated (length at node+0x10, bytes at [node+0x18], 4-byte key in the exe).
  * Per-car AI blocks are named
        entrants.vehicles.vehicle_<N>.ai_vehicle_config.<overtake|blocking|...>.<key>
    and arrays have a count key  "<parent>._<child>_instancecount_".
  * Game code caches a pointer to each value slot and reads the float every time, so a
    changed value is used live (some values are copied once at session load; those need
    the change to be made before the session starts).

Commands (run `python f1_racecraft.py -h`):
  check                 find the game, verify the build, show table stats
  dump                  write every setting it can name to racecraft_dump.csv and the
                        AI ones to racecraft_ai_values.txt
  get PATTERN           print matching settings (wildcards * and ? allowed)
  set "SPEC"            change values, e.g. "ai.heat_vision_settings.vehicle_buffer *= 1.2"
  apply PRESET.txt      apply every SPEC line in a preset file
  restore               put back every value changed in this game session
  watch PATTERN         print matching values once a second (Ctrl+C to stop)
"""
import argparse, csv, ctypes, fnmatch, json, math, os, re, struct, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(HERE, "output")
BACKUP_FILE = os.path.join(OUT, "racecraft_backup.json")
EXE_NAME = "F1_2021_dx12.exe"

GETTER_RVA = 0x1E4E160
# first 26 bytes of the lookup function in build 874931, then "mov rdi,[rip+disp32]"
GETTER_SIG = bytes.fromhex("48895c240848896c2410488974241848897c24200fb601488bd1488b3d")
STRKEY_RVA = 0x2A93830
STRKEY_EXPECTED = bytes.fromhex("172d575a")

FNV_OFF = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3
M64 = (1 << 64) - 1

AI_PATTERNS = [
    "ai.*", "*.ai_vehicle_config.*", "*.ai_driver_config.*", "collision_assistance.*",
    "difficulty.*", "rules.car_to_car_collision.*", "rules.flags.ignoring_blue_flag.*",
    "race_starts.*", "drafting.*", "overtake.*", "blocking.*", "alongside.*",
    "allow_to_pass.*", "merge_rates.*", "exit_fallibility.*",
]


def fnv(data, h=FNV_OFF):
    for b in data:
        h = ((h ^ b) * FNV_PRIME) & M64
    return h


def fnv_s(s, h=FNV_OFF):
    return fnv(s.encode("latin1"), h)


# --------------------------------------------------------------------------- memory access
class WinProcess:
    """Minimal ReadProcessMemory/WriteProcessMemory wrapper (Windows only, no installs)."""

    def __init__(self, exe=EXE_NAME, write=False):
        from ctypes import wintypes as wt
        self.k = k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = wt.HANDLE
        k.CreateToolhelp32Snapshot.restype = wt.HANDLE
        k.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t,
                                        ctypes.POINTER(ctypes.c_size_t)]
        k.WriteProcessMemory.argtypes = k.ReadProcessMemory.argtypes

        class PE32(ctypes.Structure):
            _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                        ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wt.DWORD),
                        ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD),
                        ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                        ("szExeFile", ctypes.c_wchar * 260)]

        class ME32(ctypes.Structure):
            _fields_ = [("dwSize", wt.DWORD), ("th32ModuleID", wt.DWORD), ("th32ProcessID", wt.DWORD),
                        ("GlblcntUsage", wt.DWORD), ("ProccntUsage", wt.DWORD),
                        ("modBaseAddr", ctypes.c_void_p), ("modBaseSize", wt.DWORD),
                        ("hModule", wt.HMODULE), ("szModule", ctypes.c_wchar * 256),
                        ("szExePath", ctypes.c_wchar * 260)]

        INVALID = ctypes.c_void_p(-1).value
        snap = k.CreateToolhelp32Snapshot(0x2, 0)
        pe = PE32(); pe.dwSize = ctypes.sizeof(PE32)
        pid = None
        ok = k.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            if pe.szExeFile.lower() == exe.lower():
                pid = pe.th32ProcessID
                break
            ok = k.Process32NextW(snap, ctypes.byref(pe))
        k.CloseHandle(snap)
        if pid is None:
            raise SystemExit("F1 2021 is not running. Start the game first (%s)." % exe)
        self.pid = pid
        snap = k.CreateToolhelp32Snapshot(0x8 | 0x10, pid)
        if snap == INVALID:
            raise SystemExit("Could not list the game's modules (error %d). Try running as administrator."
                             % ctypes.get_last_error())
        me = ME32(); me.dwSize = ctypes.sizeof(ME32)
        ok = k.Module32FirstW(snap, ctypes.byref(me))
        self.base = None
        while ok:
            if me.szModule.lower() == exe.lower():
                self.base = me.modBaseAddr; self.exe_path = me.szExePath
                break
            ok = k.Module32NextW(snap, ctypes.byref(me))
        k.CloseHandle(snap)
        if self.base is None:
            raise SystemExit("Found the process but not its main module.")
        access = 0x0010 | 0x0400  # VM_READ | QUERY_INFORMATION
        if write:
            access |= 0x0020 | 0x0008  # VM_WRITE | VM_OPERATION
        self.h = k.OpenProcess(access, False, pid)
        if not self.h:
            raise SystemExit("Could not open the game process (error %d). Try running as administrator."
                             % ctypes.get_last_error())

    def read(self, addr, n):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        if not self.k.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)) or got.value != n:
            return None
        return buf.raw

    def write(self, addr, data):
        got = ctypes.c_size_t(0)
        ok = self.k.WriteProcessMemory(self.h, ctypes.c_void_p(addr), data, len(data), ctypes.byref(got))
        return bool(ok) and got.value == len(data)


# --------------------------------------------------------------------------- the table
class ParamTable:
    def __init__(self, mem, base):
        self.mem, self.base = mem, base
        sig = mem.read(base + GETTER_RVA, len(GETTER_SIG) + 4)
        if not sig or sig[:len(GETTER_SIG)] != GETTER_SIG:
            raise SystemExit("Unexpected game build: the settings lookup code is not where build 874931 has it.\n"
                             "This tool only supports F1 2021 build 1.18 / 874931.")
        disp = struct.unpack("<i", sig[-4:])[0]
        self.owner_ptr = base + GETTER_RVA + 0x1A + 7 + disp
        key = mem.read(base + STRKEY_RVA, 4)
        self.strkey = key if key else STRKEY_EXPECTED
        self.reload()

    def u64(self, a):
        b = self.mem.read(a, 8)
        return struct.unpack("<Q", b)[0] if b else None

    def reload(self):
        owner = self.u64(self.owner_ptr)
        if not owner:
            raise SystemExit("The settings table is not created yet. Wait for the main menu, then try again.")
        self.tbl = self.u64(owner + 0x38)
        hdr = self.mem.read(self.tbl, 0x40)
        if not hdr:
            raise SystemExit("Could not read the settings table header.")
        self.keyvals, self.info, self.count, self.mask = struct.unpack_from("<QQQQ", hdr, 0x10)
        nslots = self.mask + 1
        total = nslots + min(nslots * 80 // 100, 0xFF)
        info = self.mem.read(self.info, total) or b""
        kv = self.mem.read(self.keyvals, total * 16) or b""
        self.nodes = {}  # hash -> (slot address, node address)
        for i in range(min(len(info), len(kv) // 16)):
            if info[i]:
                h, node = struct.unpack_from("<QQ", kv, i * 16)
                self.nodes[h] = (self.keyvals + i * 16 + 8, node)

    # -- values
    def read_node(self, node):
        raw = self.mem.read(node, 0x20)
        if not raw:
            return None
        v = {"node": node, "raw8": raw[8:16]}
        v["f32"] = struct.unpack_from("<f", raw, 8)[0]
        v["i32"] = struct.unpack_from("<i", raw, 8)[0]
        n, p = struct.unpack_from("<QQ", raw, 0x10)
        v["str"] = None
        if 1 < n <= 512 and p > 0x10000:
            enc = self.mem.read(p, n)
            if enc:
                s = bytes(enc[i] ^ self.strkey[(i - 1) & 3] for i in range(n - 1))
                if s and all(32 <= c < 127 for c in s):
                    v["str"] = s.decode("ascii")
        v["type"], v["value"] = guess_type(v)
        return v


def guess_type(v):
    """Best guess from the 4 value bytes. The table has no type tag that we know of."""
    if v["str"] is not None:
        return "text", v["str"]
    f, i = v["f32"], v["i32"]
    if i == 0 or v["raw8"][:4] == b"\0\0\0\x80":
        return "zero", 0          # 0.0 and 0 look the same; pass --as float or --as int to change
    if i == 1:
        return "int/bool", 1
    if math.isfinite(f) and 1e-6 <= abs(f) <= 1e9:
        return "float", round(f, 6)
    if abs(i) < 10000000:
        return "int", i
    return "other", v["raw8"].hex()


# --------------------------------------------------------------------------- names
def read_lines(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="latin1") as f:
        return [l.strip() for l in f if l.strip()]


def exe_strings(exe_path):
    """Every identifier-like string in the game exe (cached after the first run)."""
    cache = os.path.join(OUT, "exe_strings.txt")
    if os.path.exists(cache):
        return read_lines(cache)
    if not exe_path or not os.path.exists(exe_path):
        return []
    print("First run: reading names from the game exe (about a minute, cached afterwards)...")
    pat = re.compile(rb"[A-Za-z_][A-Za-z0-9_.]{2,150}(?=\x00)")
    seen = set()
    with open(exe_path, "rb") as f:
        tail = b""
        while True:
            chunk = f.read(1 << 24)
            if not chunk:
                break
            buf = tail + chunk
            for m in pat.finditer(buf):
                seen.add(m.group().decode("ascii"))
            tail = buf[-160:]
    os.makedirs(OUT, exist_ok=True)
    with open(cache, "w") as f:
        f.write("\n".join(sorted(seen)))
    return sorted(seen)


# child blocks whose keys we brute force against every known relative key name
DEEP_SUBS = ["ai_vehicle_config", "ai_driver_config"]


def resolve_names(table, exe_path=None, log=print):
    """Map table hashes to names by hashing every name the exe can build."""
    have = table.nodes
    names = {}

    def tryname(s):
        h = fnv_s(s)
        if h in have and h not in names:
            names[h] = s
            return True
        return False

    full = set(read_lines(os.path.join(DATA, "fullnames.txt"))) | set(exe_strings(exe_path))
    rel = read_lines(os.path.join(DATA, "relnames.txt"))
    subs = read_lines(os.path.join(DATA, "subnames.txt"))
    for s in full:
        tryname(s)
    # arrays: "<A>._<B>_instancecount_" holds the element count; elements are "<A>.<B>_<i>"
    prefixes = set()
    frontier = set(n for n in full if "." in n) | set(names.values())

    def expand_arrays(cands):
        found = []
        for s in cands:
            a, _, b = s.rpartition(".")
            if not a:
                continue
            ck = a + "._" + b + "_instancecount_"
            h = fnv_s(ck)
            if h in have:
                names.setdefault(h, ck)
                v = table.read_node(have[h][1])
                n = v["i32"] if v else 0
                if 0 < n < 1000:
                    for i in range(n):
                        found.append("%s.%s_%d" % (a, b, i))
        return found

    def singular(w):
        out = {w}
        if w.endswith("ies"): out.add(w[:-3] + "y")
        if w.endswith("es"): out.add(w[:-2])
        if w.endswith("s"): out.add(w[:-1])
        return out

    # arrays are usually "<group>.<things>" + "<thing>", e.g. entrants.vehicles + vehicle
    frontier |= set(a + "." + b for a in full if "." in a for b in singular(a.rpartition(".")[2]))
    new = expand_arrays(frontier)
    rounds = 0
    while new and rounds < 3:
        rounds += 1
        prefixes.update(new)
        nxt = []
        for p in new:
            hp = fnv_s(p + ".")
            for r in rel:
                h = fnv_s(r, hp)
                if h in have and h not in names:
                    names[h] = p + "." + r
            cand_children = []
            for c in subs + rel:
                cand_children.append(p + "." + c)
            nxt += expand_arrays(cand_children)
            for c in DEEP_SUBS:
                hc = fnv_s(c + ".", hp)
                for r in rel:
                    h = fnv_s(r, hc)
                    if h in have and h not in names:
                        names[h] = p + "." + c + "." + r
        new = [p for p in nxt if p not in prefixes]
    log("Named %d of %d settings (%d array elements found)." % (len(names), len(have), len(prefixes)))
    return names


# --------------------------------------------------------------------------- commands
def connect(write=False):
    if os.name != "nt":
        raise SystemExit("Run this on the Windows PC where F1 2021 is running.")
    p = WinProcess(write=write)
    t = ParamTable(p, p.base)
    return p, t


def load_names(t, p):
    cache = os.path.join(OUT, "names_cache.json")
    names = {}
    if os.path.exists(cache):
        with open(cache) as f:
            names = {int(k): v for k, v in json.load(f).items()}
        if sum(1 for h in names if h in t.nodes) < 0.8 * len(names) or len(t.nodes) > 1.1 * max(1, len(names)) + 100:
            names = {}  # stale, or the table has grown since (a session loaded more keys)
    if not names:
        names = resolve_names(t, getattr(p, "exe_path", None))
        os.makedirs(OUT, exist_ok=True)
        with open(cache, "w") as f:
            json.dump({str(k): v for k, v in names.items()}, f)
    return names


def is_ai(name):
    return any(fnmatch.fnmatchcase(name, pat) for pat in AI_PATTERNS)


def cmd_check(a):
    p, t = connect()
    print("Game found: pid %d, base 0x%X" % (p.pid, p.base))
    print("Settings table: %d entries (mask 0x%X)" % (len(t.nodes), t.mask))
    k = fnv_s("ai.heat_vision_settings.vehicle_awareness_time")
    if k in t.nodes:
        v = t.read_node(t.nodes[k][1])
        print("ai.heat_vision_settings.vehicle_awareness_time =", v["value"], "(%s)" % v["type"])
    else:
        print("Key ai.heat_vision_settings.vehicle_awareness_time not in table yet (load a session).")


def cmd_dump(a):
    p, t = connect()
    names = load_names(t, p)
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for h, (slot, node) in t.nodes.items():
        v = t.read_node(node)
        if not v:
            continue
        rows.append((names.get(h, ""), "%016x" % h, "0x%X" % node, v["type"], v["value"],
                     v["f32"], v["i32"], v["raw8"].hex()))
    rows.sort(key=lambda r: (r[0] == "", r[0], r[1]))
    path = os.path.join(OUT, a.out or "racecraft_dump.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "hash", "node", "type", "value", "as_float", "as_int", "raw_hex"])
        w.writerows(rows)
    ai = [r for r in rows if r[0] and is_ai(r[0])]
    path2 = os.path.join(OUT, "racecraft_ai_values.txt")
    with open(path2, "w") as f:
        for r in ai:
            f.write("%s = %s   # %s\n" % (r[0], r[4], r[3]))
    print("Wrote %d settings to %s" % (len(rows), path))
    print("Wrote %d AI settings to %s" % (len(ai), path2))
    print("Unnamed settings: %d (listed at the end of the csv by hash)" % sum(1 for r in rows if not r[0]))


def match(names, t, pattern):
    if any(c in pattern for c in "*?["):
        return sorted((n, h) for h, n in names.items() if fnmatch.fnmatchcase(n, pattern) and h in t.nodes)
    h = fnv_s(pattern)
    return [(pattern, h)] if h in t.nodes else []


def cmd_get(a):
    p, t = connect()
    names = load_names(t, p) if any(c in a.pattern for c in "*?[") else {}
    hits = match(names, t, a.pattern)
    if not hits:
        print("No setting matches", a.pattern)
    for n, h in hits:
        v = t.read_node(t.nodes[h][1])
        if v is None:
            print("%s = (unreadable, the game may be loading)" % n); continue
        print("%s = %s   (%s)" % (n, v["value"], v["type"]))


SPEC = re.compile(r"^\s*(\S.*?)\s*(\*=|\+=|=)\s*(\S+)\s*$")


def load_backup(pid):
    if os.path.exists(BACKUP_FILE):
        with open(BACKUP_FILE) as f:
            b = json.load(f)
        if b.get("pid") == pid:
            return b
    return {"pid": pid, "entries": {}}


def save_backup(b):
    os.makedirs(OUT, exist_ok=True)
    with open(BACKUP_FILE, "w") as f:
        json.dump(b, f, indent=1)


def apply_specs(lines, as_type=None, dry=False):
    p, t = connect(write=not dry)
    need_names = any(c in l for l in lines for c in "*?[")
    names = load_names(t, p) if need_names else {}
    backup = load_backup(p.pid)
    changed = 0
    for line in lines:
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        m = SPEC.match(line)
        if not m:
            print("  skip (not understood):", line)
            continue
        pat, op, val = m.groups()
        hits = match(names, t, pat)
        if not hits:
            print("  no match:", pat)
            continue
        for n, h in hits:
            node = t.nodes[h][1]
            v = t.read_node(node)
            if v is None:
                print("  skip %s: unreadable (game loading?)" % n); continue
            hexkey = "%016x" % h
            orig = backup["entries"].get(hexkey)
            if orig is None:
                orig = {"name": n, "node": node, "raw8": v["raw8"].hex(), "type": v["type"], "value": v["value"]}
            base_v = orig["value"]
            kind = orig["type"]
            if as_type:
                kind = as_type
            elif kind != "float":
                print("  refuse %s: stored value %s looks like %s; add --as float or --as int if you are sure"
                      % (n, base_v, kind))
                continue
            if kind not in ("float", "int"):
                print("  refuse %s: it is a %s value" % (n, kind))
                continue
            base_v = struct.unpack("<f" if kind == "float" else "<i", bytes.fromhex(orig["raw8"])[:4])[0]
            num = float(val)
            new = base_v * num if op == "*=" else base_v + num if op == "+=" else num
            if kind == "float":
                data = struct.pack("<f", new)
            else:
                new = int(round(new)); data = struct.pack("<i", new)
            print("  %s: %s -> %s   (stock %s)" % (n, v["value"], round(new, 6) if kind == "float" else new,
                                                round(base_v, 6)))
            if dry:
                continue
            if not p.write(node + 8, data):
                print("    write failed")
                continue
            backup["entries"][hexkey] = orig
            save_backup(backup)
            changed += 1
    if not dry:
        save_backup(backup)
    print("Changed %d value(s). Undo with: restore (or restart the game)." % changed)


def cmd_set(a):
    apply_specs([a.spec], a.as_type, a.dry_run)


def cmd_apply(a):
    with open(a.preset, encoding="utf-8") as f:
        apply_specs(f.read().splitlines(), a.as_type, a.dry_run)


def cmd_restore(a):
    p, t = connect(write=True)
    b = load_backup(p.pid)
    if not b["entries"]:
        print("Nothing to restore for this game session.")
        return
    n = 0
    for hexkey, e in b["entries"].items():
        node = t.nodes.get(int(hexkey, 16), (0, e["node"]))[1]
        if p.write(node + 8, bytes.fromhex(e["raw8"])):
            n += 1
    b["entries"] = {}
    save_backup(b)
    print("Restored %d value(s) to stock." % n)


def cmd_watch(a):
    p, t = connect()
    names = load_names(t, p) if any(c in a.pattern for c in "*?[") else {}
    hits = match(names, t, a.pattern)[:20]
    if not hits:
        print("No setting matches", a.pattern); return
    try:
        while True:
            vals = []
            for n, h in hits:
                v = t.read_node(t.nodes[h][1])
                vals.append("%s=%s" % (n.split(".")[-1], v["value"] if v else "?"))
            print(time.strftime("%H:%M:%S"), "  ".join(vals))
            time.sleep(1)
    except KeyboardInterrupt:
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("check").set_defaults(f=cmd_check)
    d = sp.add_parser("dump"); d.add_argument("--out"); d.set_defaults(f=cmd_dump)
    g = sp.add_parser("get"); g.add_argument("pattern"); g.set_defaults(f=cmd_get)
    s = sp.add_parser("set"); s.add_argument("spec"); s.add_argument("--as", dest="as_type", choices=["float", "int"])
    s.add_argument("--dry-run", action="store_true"); s.set_defaults(f=cmd_set)
    p = sp.add_parser("apply"); p.add_argument("preset"); p.add_argument("--as", dest="as_type", choices=["float", "int"])
    p.add_argument("--dry-run", action="store_true"); p.set_defaults(f=cmd_apply)
    sp.add_parser("restore").set_defaults(f=cmd_restore)
    w = sp.add_parser("watch"); w.add_argument("pattern"); w.set_defaults(f=cmd_watch)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
