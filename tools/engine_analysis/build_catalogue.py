"""Build data/engine/ai_key_catalogue.csv/.json and ai_other_tables.csv.

usage: python build_catalogue.py PATH\\TO\\gamedatabases.bin
Reads the stock values from the game database, the hand-written notes (ai_key_notes.py), the code readers found
by static analysis (data/engine/readers.json) and the slot layout below (from the loaders in the exe).
"""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "gamedb"))
sys.path.insert(0, HERE)
import gamedb
from ai_key_notes import NOTES, ROLES, HV, CAR, DRV

# slot layout: loader function, block base inside the AI driver object ("desc", 0x3f0 bytes)
GROUPS = {
    "global": dict(prefix=HV, loader="0x14020ae20", where="AI manager +0x1a0 -> AI car +0x3d0 (pointer to one shared block)",
                   sample="", scope="global (all AI cars)"),
    "car": dict(prefix=CAR, loader="0x140217610 (+0x140217090 for vehicle_heat_map)", where="vehicle +0x2d0 block -> AI car +0x198 (pointer)",
                sample="entrants.vehicles.vehicle_18.ai_vehicle_config.", scope="per car type (vehicle_N; F1 2021 = 12, 14-27)"),
    "driver": dict(prefix=DRV, loader="0x1401f6700", where="driver +0x228 block, copied into AI car +0x1a0..+0x3c8",
                   sample="entrants.drivers.driver_0.ai_driver_config.", scope="per driver (driver_N)"),
}

def main(dbpath):
    db = gamedb.GameDB(dbpath)
    readers = json.load(open(os.path.join(ROOT, "data", "engine", "readers.json")))
    offs = json.load(open(os.path.join(HERE, "slot_offsets.json")))
    rows = []
    for gname, g in GROUPS.items():
        for key, (units, what, rng, conf) in NOTES.items():
            if not key.startswith(g["prefix"]):
                continue
            rel = key[len(g["prefix"]):]
            real = (g["sample"] + rel) if g["sample"] else key
            r = db.rec(real)
            typ = gamedb.TYPE_NAMES.get(r.type, r.type) if r else "missing"
            val = r.value.decode("utf-8", "replace") if r else ""
            # variation across elements
            varies = ""
            if gname == "car":
                vals = {db.get("entrants.vehicles.vehicle_%d.ai_vehicle_config.%s" % (i, rel)) for i in (12, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27)}
                varies = "same for all F1 2021 cars" if len(vals) == 1 else "differs between F1 2021 cars"
            elif gname == "driver":
                vals = {db.get("entrants.drivers.driver_%d.ai_driver_config.%s" % (i, rel)) for i in range(120)}
                varies = "same for all 120 drivers" if len(vals) == 1 else "%d distinct values" % len(vals)
            rd = readers.get(key, {})
            fns = rd.get("readers", [])
            rows.append({
                "key": key, "group": gname, "scope": g["scope"], "type": typ, "stock": val, "stock_note": varies,
                "slot_offset": offs.get(key, ""), "loader": g["loader"], "block_location": g["where"],
                "readers": " ".join(fns), "reader_roles": "; ".join(sorted({ROLES.get(f, "?") for f in fns})) if fns else "",
                "read_sites": rd.get("sites", 0), "units": units, "behaviour": what, "suggested_range": rng,
                "meaning_confidence": conf if fns or conf != "code" else "name+value",
                "takes_effect": "next game start (database is read once at boot); live in memory: read through the slot every time the reader runs",
            })
    out = os.path.join(ROOT, "data", "engine")
    with open(os.path.join(out, "ai_key_catalogue.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    json.dump(rows, open(os.path.join(out, "ai_key_catalogue.json"), "w"), indent=1)
    print("racecraft keys:", len(rows), "with code readers:", sum(1 for r in rows if r["readers"]))

    # other AI-relevant tables, one row per generic key (array index -> N), stock value of the first element
    names = [l.strip() for l in open(os.path.join(HERE, "..", "gamedb", "names.txt")) if l.strip()]
    pat = re.compile(r"^(ai\.(?!heat_vision)|entrants\.drivers\.driver_0\.driver_characteristics|rules\.(safety_car|flags|car_to_car_collision|illegal_blocking|corner_cutting|formation_lap)|collision_assistance|difficulty\.|race_starts|terminal_damage|reset_to_track|weather\.|canned_events\.|drs\.|repair_times|pit_lane\.pit_times|strategy\.config)")
    seen, other = set(), []
    for n in sorted(names):
        if not pat.search(n):
            continue
        g = re.sub(r"_\d+(?=\.|$)", "_N", n)
        if g in seen:
            continue
        seen.add(g)
        r = db.rec(n)
        if r is None:
            continue
        other.append({"key": g, "example": n, "type": gamedb.TYPE_NAMES.get(r.type, r.type), "stock_example": r.value.decode("utf-8", "replace")[:200]})
    with open(os.path.join(out, "ai_other_tables.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(other[0]))
        w.writeheader(); w.writerows(other)
    print("other table keys:", len(other))

if __name__ == "__main__":
    main(sys.argv[1])
