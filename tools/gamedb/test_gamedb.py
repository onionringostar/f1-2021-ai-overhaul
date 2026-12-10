"""Self-test without game files: builds a tiny database in the real format and patches it."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedb as g


def make_db(path, items):
    db = g.GameDB.__new__(g.GameDB)
    db.records = sorted((g.Record(g.fnv(n), t, v.encode()) for n, t, v in items), key=lambda r: (r.key >> 32))
    db.index = {r.key: r for r in db.records}
    with open(path, "wb") as f:
        f.write(db.encode())


def main():
    tmp = tempfile.mkdtemp()
    src, out, preset = (os.path.join(tmp, x) for x in ("a.bin", "b.bin", "p.txt"))
    items = [("entrants.drivers._driver_instancecount_", 0, "2")]
    for i, d in enumerate(("lewis_hamilton", "max_verstappen")):
        p = "entrants.drivers.driver_%d" % i
        items += [(p + "._metadata_", 4, d), (p + ".ai_driver_config.overtake.oppertunist_overtake_time", 1, "0.3"),
                  (p + ".ai_driver_config.blocking.max_blocking_distance", 1, "16"),
                  (p + ".ai_driver_config.exit_fallibility.throttle_error_practice", 9,
                   "@v2@minx:0,maxx:1,miny:-1,maxy:1,0:0.225,0:0.25,0.5:0.4999999,1:0.75,1:0.775")]
    make_db(src, items)
    db = g.GameDB(src)
    assert db.encode() == db.raw, "round trip"
    assert db.get("entrants.drivers.driver_1._metadata_") == "max_verstappen"
    assert db.expand("@max_verstappen.overtake.oppertunist_overtake_time") == [
        "entrants.drivers.driver_1.ai_driver_config.overtake.oppertunist_overtake_time"]
    assert len(db.expand("entrants.drivers.driver_*.ai_driver_config.blocking.max_blocking_distance")) == 2
    with open(preset, "w") as f:
        f.write("# test\nentrants.drivers.driver_*.ai_driver_config.blocking.max_blocking_distance *= 0.5  # all\n"
                "@max_verstappen.overtake.oppertunist_overtake_time = 0.2\n"
                "@max_verstappen.overtake.oppertunist_overtake_time *= 2\n"
                "@lewis_hamilton.exit_fallibility.throttle_error_practice *= 0.5\n")
    patched, changes = g.apply_presets(db, [preset], verbose=False)
    g.write_checked(patched, out)
    p = g.GameDB(out)
    assert p.get("entrants.drivers.driver_0.ai_driver_config.blocking.max_blocking_distance") == "8.0"
    assert p.get("entrants.drivers.driver_1.ai_driver_config.overtake.oppertunist_overtake_time") == "0.6"  # relative to stock
    assert p.get("entrants.drivers.driver_0.ai_driver_config.exit_fallibility.throttle_error_practice").startswith(
        "@v2@minx:0,maxx:1,miny:-0.5,maxy:0.5,")
    assert p.get("entrants.drivers.driver_0._metadata_") == "lewis_hamilton"
    # a value set to its own stock number keeps the stock text (no format-only change, e.g. "16" -> "16.0")
    with open(preset, "w") as f:
        f.write("@lewis_hamilton.blocking.max_blocking_distance = 16\n@max_verstappen.blocking.max_blocking_distance *= 1\n")
    _, same = g.apply_presets(db, [preset], verbose=False)
    assert same == [], same
    print("gamedb self-test OK (%d changes)" % len(changes))


if __name__ == "__main__":
    main()
