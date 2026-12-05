"""Offline self-test: builds a fake game memory laid out like build 874931 and runs the tool on it.
Run: python test_f1_racecraft.py"""
import os, struct, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f1_racecraft as R


class FakeMem:
    def __init__(self):
        self.regions = []  # (start, bytearray)

    def map(self, addr, data):
        self.regions.append((addr, bytearray(data)))

    def _find(self, addr, n):
        for a, b in self.regions:
            if a <= addr and addr + n <= a + len(b):
                return a, b
        return None, None

    def read(self, addr, n):
        a, b = self._find(addr, n)
        return bytes(b[addr - a:addr - a + n]) if b is not None else None

    def write(self, addr, data):
        a, b = self._find(addr, len(data))
        if b is None:
            return False
        b[addr - a:addr - a + len(data)] = data
        return True


def build():
    base = 0x140000000
    m = FakeMem()
    getter = base + R.GETTER_RVA
    owner_ptr = base + 0x2F34160
    disp = owner_ptr - (getter + 0x1A + 7)
    m.map(getter, R.GETTER_SIG + struct.pack("<i", disp))
    m.map(base + R.STRKEY_RVA, R.STRKEY_EXPECTED)
    owner, tbl, kv, info, heap = 0x10000000, 0x10001000, 0x10002000, 0x10010000, 0x20000000
    m.map(owner_ptr, struct.pack("<Q", owner))
    m.map(owner, b"\0" * 0x38 + struct.pack("<Q", tbl))
    mask = 63
    total = 64 + min(64 * 80 // 100, 255)
    entries = {}
    nodes = bytearray(0x10000)
    nxt = [0]

    def node(raw8, s=None):
        off = nxt[0]; nxt[0] += 0x40
        nodes[off + 8:off + 16] = raw8
        if s is not None:
            enc = bytes(c ^ R.STRKEY_EXPECTED[(i - 1) & 3] for i, c in enumerate(s.encode() + b"\0"))
            soff = 0x8000 + off
            nodes[soff:soff + len(enc)] = enc
            nodes[off + 0x10:off + 0x20] = struct.pack("<QQ", len(enc), heap + soff)
        return heap + off

    def add(name, raw8, s=None):
        entries[R.fnv_s(name)] = node(raw8, s)

    f = lambda x: struct.pack("<f", x) + b"\xcd" * 4
    i = lambda x: struct.pack("<i", x) + b"\xcd" * 4
    add("ai.heat_vision_settings.vehicle_awareness_time", f(1.5))
    add("ai.heat_vision_settings.vehicle_danger_space", f(2.0))
    add("ai.heat_vision_settings.do_not_cross_avoidance_level", i(3))
    add("entrants.vehicles._vehicle_instancecount_", i(2))
    add("entrants.vehicles.vehicle_0.ai_vehicle_config.overtake.divebomb_turned_in_radius", f(40.0))
    add("entrants.vehicles.vehicle_1.ai_vehicle_config.overtake.divebomb_turned_in_radius", f(50.0))
    add("entrants.vehicles.vehicle_1.ai_vehicle_config.blocking.safe_blocking_distance", f(12.5))
    add("entrants.vehicles.vehicle_1.name", b"\0" * 8, "f1_2021_mercedes")
    kvb = bytearray(total * 16); infob = bytearray(total)
    for h, n in entries.items():
        idx = h & mask
        while infob[idx]:
            idx += 1
        infob[idx] = 0x20
        kvb[idx * 16:idx * 16 + 16] = struct.pack("<QQ", h, n)
    m.map(tbl, b"\0" * 0x10 + struct.pack("<QQQQQII", kv, info, len(entries), mask, 51, 32, 0))
    m.map(kv, kvb); m.map(info, infob); m.map(heap, nodes)
    m.pid, m.base, m.exe_path = 1234, base, None
    return m


def main():
    tmp = tempfile.mkdtemp()
    R.OUT = tmp; R.BACKUP_FILE = os.path.join(tmp, "b.json")
    open(os.path.join(tmp, "exe_strings.txt"), "w").write("entrants.vehicles\nentrants.vehicles.vehicle_1.name\n")
    mem = build()
    R.connect = lambda write=False: (mem, R.ParamTable(mem, mem.base))
    p, t = R.connect()
    assert len(t.nodes) == 8, len(t.nodes)
    names = R.resolve_names(t, None)
    assert len(names) == 8, sorted(names.values())
    v = t.read_node(t.nodes[R.fnv_s("entrants.vehicles.vehicle_1.name")][1])
    assert v["value"] == "f1_2021_mercedes", v
    R.main(["dump"])
    R.main(["set", "ai.heat_vision_settings.vehicle_awareness_time *= 2"])
    v = t.read_node(t.nodes[R.fnv_s("ai.heat_vision_settings.vehicle_awareness_time")][1])
    assert abs(v["f32"] - 3.0) < 1e-6, v
    # applying twice must scale from stock, not compound
    R.main(["set", "ai.heat_vision_settings.vehicle_awareness_time *= 2"])
    v = t.read_node(t.nodes[R.fnv_s("ai.heat_vision_settings.vehicle_awareness_time")][1])
    assert abs(v["f32"] - 3.0) < 1e-6, v
    R.main(["set", "entrants.vehicles.vehicle_*.ai_vehicle_config.overtake.divebomb_turned_in_radius *= 0.5"])
    v = t.read_node(t.nodes[R.fnv_s("entrants.vehicles.vehicle_0.ai_vehicle_config.overtake.divebomb_turned_in_radius")][1])
    assert abs(v["f32"] - 20.0) < 1e-6, v
    R.main(["set", "ai.heat_vision_settings.do_not_cross_avoidance_level = 5"])  # refused: int
    v = t.read_node(t.nodes[R.fnv_s("ai.heat_vision_settings.do_not_cross_avoidance_level")][1])
    assert v["i32"] == 3
    R.main(["set", "ai.heat_vision_settings.do_not_cross_avoidance_level = 5", "--as", "int"])
    v = t.read_node(t.nodes[R.fnv_s("ai.heat_vision_settings.do_not_cross_avoidance_level")][1])
    assert v["i32"] == 5
    R.main(["restore"])
    for n, want in [("ai.heat_vision_settings.vehicle_awareness_time", 1.5),
                    ("entrants.vehicles.vehicle_0.ai_vehicle_config.overtake.divebomb_turned_in_radius", 40.0)]:
        v = t.read_node(t.nodes[R.fnv_s(n)][1]); assert abs(v["f32"] - want) < 1e-6, (n, v)
    v = t.read_node(t.nodes[R.fnv_s("ai.heat_vision_settings.do_not_cross_avoidance_level")][1]); assert v["i32"] == 3
    assert R.fnv_s("") == 0xCBF29CE484222325 and R.fnv_s("a") == 0xAF63DC4C8601EC8C
    shutil.rmtree(tmp)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
