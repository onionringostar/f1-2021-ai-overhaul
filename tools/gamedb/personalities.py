#!/usr/bin/env python3
"""Turn a driver traits table into a gamedb preset of per-driver AI settings.

    python tools/gamedb/personalities.py mod/gamedb/personality_traits.csv mod/gamedb/personalities.txt [GAME_DIR]

With GAME_DIR (or the backup in backups/gamedb), the driver_characteristics ratings are also written: they need the
stock values to stay inside 0..1. Without it only the ai_driver_config lines are produced.

Options (after the positional arguments):
    --bias TRAIT=SHIFT   add SHIFT to every driver's trait (keeps the differences, moves the whole field)
    --base FILE.csv      absolute driver_characteristics for drivers whose stock ratings are placeholders
                         (columns: driver, aggression, control, mistakes, reaction_speed, speed_in, speed_out, note).
                         For those drivers all six ratings are written: the trait changes are added on top of the
                         base values instead of the stock ones. Every other driver is unchanged.

Each trait (-1..+1) moves a few of the driver's own entrants.drivers.driver_N.ai_driver_config.* values by a
bounded factor of the STOCK value: factor = product over traits of (1 + weight * trait), clamped to
[MIN_FACTOR, MAX_FACTOR]. All 120 stock drivers share identical values, so any difference you see between
drivers in a race comes from this table (plus the existing pace/rating differences).
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedb  # noqa: E402

MIN_FACTOR, MAX_FACTOR = 0.6, 1.4

# trait -> [(setting under ai_driver_config, weight)]. Positive weight: higher trait -> bigger value.
MAP = {
    "attack": [
        ("overtake.close_range_car_lengths_to_start_overtake", +0.25),    # starts a move from further back (1.5 car lengths)
        ("overtake.attacker_close_enough_car_lengths", +0.15),            # counts as close enough to attack (3)
        ("overtake.oppertunist_overtake_track_speed_difference", -0.25),  # smaller speed advantage needed for an opportunist pass (12)
        ("overtake.oppertunist_overtake_time", +0.5),                     # longer window to pounce when the car ahead runs wide or locks up (0.3 s; v6)
        ("ers_use.push_to_overtake_battery_level", -0.3),                 # will spend battery to pass with less in store (0.25)
        ("ers_use.push_to_overtake_speed_differential", -0.2),            # (6)
    ],
    "risk": [
        ("overtake.braking_zone_abort_overtake_time", -0.35),             # aborts later in the braking zone (0.5 s)
        ("overtake.close_range_car_lengths_to_continue_overtake", +0.2),  # keeps a move going from further back (2)
    ],
    "defend": [
        ("blocking.max_blocking_distance", +0.25),                        # reacts to threats further behind (16)
        ("blocking.max_blocking_distance_at_race_start", +0.2),           # (16)
        ("blocking.start_blocking_maximum_time_to_corner", +0.2),         # starts covering earlier before a corner (8 s)
        ("ers_use.push_to_defend_battery_level", -0.3),                   # spends battery to defend with less in store (0.3)
    ],
    "consist": [
        ("exit_fallibility.throttle_error_practice", -0.3),               # graph: size of corner-exit throttle errors
        ("exit_fallibility.throttle_error_qualifying_race", -0.3),
        ("offset_variation.max_offset", -0.15),                           # how far the line wanders lap to lap (1.25)
    ],
    "starts": [
        ("race_start.min_reaction_time_lower_bound", -0.25),              # launch reaction time window (0.1-0.35 s)
        ("race_start.min_reaction_time_upper_bound", -0.25),
        ("race_start.max_reaction_time_lower_bound", -0.25),
        ("race_start.max_reaction_time_upper_bound", -0.25),
        ("race_start.min_bad_start_lower_bound", -0.25),                  # chance/size of a poor launch
        ("race_start.min_bad_start_upper_bound", -0.25),
        ("race_start.max_bad_start_lower_bound", -0.25),
        ("race_start.max_bad_start_upper_bound", -0.25),
    ],
    "ers": [
        ("ers_use.push_to_close_gap_battery_level", -0.2),                # (0.6667)
        ("ers_use.push_to_build_gap_battery_level", -0.2),                # (0.6667)
    ],
}


# trait -> [(driver_characteristics.<name>, absolute change at trait +1)]. These ratings feed the global difficulty
# maps: aggression -> following gap and side-by-side room; control -> exit throttle delay, exit errors and (with
# difficulty_variety_v1) wet ability, slide and throttle confidence; reaction_speed -> read by protected code
# (probably launch). speed_in/speed_out (pace) and mistakes (direction unknown) are never touched.
CHAR_MAP = {
    "attack": [("aggression", 0.08)],
    "defend": [("aggression", 0.04)],
    "wet": [("control", 0.06)],
    "consist": [("control", 0.03)],
    "starts": [("reaction_speed", 0.08)],
}
CHAR_MIN, CHAR_MAX = 0.3, 1.0
CHAR_NAMES = ("aggression", "control", "mistakes", "reaction_speed", "speed_in", "speed_out")


def read_base(path):
    """Absolute ratings table -> {driver: {characteristic: value}}."""
    if not path:
        return {}
    with open(path, encoding="utf-8") as f:
        lines = [l for l in f if not l.lstrip().startswith("#") and l.strip()]
    out = {}
    for r in csv.DictReader(lines):
        vals = {}
        for n in CHAR_NAMES:
            v = float(r[n])
            if not 0.0 <= v <= 1.0:
                raise ValueError("%s %s = %s is outside 0..1" % (r["driver"], n, v))
            vals[n] = v
        out[r["driver"].strip()] = vals
    return out
HUMAN_SLOT_ID = "default_driver"  # entrants.drivers.driver_1: used by human-driven cars, always left stock


def find_db(game_dir):
    if not game_dir:
        return None
    backup = os.path.join(gamedb.BACKUP_DIR, "gamedatabases.bin.original")
    if os.path.exists(backup):
        return gamedb.GameDB(backup)
    return gamedb.GameDB(os.path.join(game_dir, gamedb.DB_REL))


def build(traits_csv, out_txt, game_dir=None, bias=None, base_csv=None):
    """bias: optional {trait: shift} added to EVERY driver's trait before the factors are computed (clamped to
    -1..+1). It keeps the differences between drivers and moves the whole field, e.g. {"risk": -0.2}."""
    bias = bias or {}
    base = read_base(base_csv)
    stock = find_db(game_dir)
    if base and stock is None:
        raise SystemExit("--base needs GAME_DIR (or the stock backup) to find the driver slots")
    rows = []
    with open(traits_csv, encoding="utf-8") as f:
        lines = [l for l in f if not l.lstrip().startswith("#") and l.strip()]
    for r in csv.DictReader(lines):
        rows.append(r)
    out = ["# Driver personalities, generated by tools/gamedb/personalities.py from %s" % traits_csv.replace("\\", "/"),
           "# Per-driver AI settings only. Every value is relative to stock (*=), so this never stacks.",
           "# Apply with tools/gamedb/gamedb.py build/install together with any other presets.", ""]
    for r in rows:
        drv = r["driver"].strip()
        if drv == HUMAN_SLOT_ID:
            continue
        factors = {}
        for trait, pairs in MAP.items():
            t = max(-1.0, min(1.0, float(r.get(trait) or 0) + bias.get(trait, 0.0)))
            for setting, w in pairs:
                factors[setting] = factors.get(setting, 1.0) * (1 + w * t)
        out.append("# %s: %s" % (drv, (r.get("note") or "").strip()))
        out.append("#   " + ", ".join("%s %+.1f" % (k, float(r.get(k) or 0)) for k in list(MAP) + ["wet"]))
        for setting in sorted(factors):
            fct = max(MIN_FACTOR, min(MAX_FACTOR, factors[setting]))
            if abs(fct - 1) >= 0.005:
                out.append("@%s.%s *= %.3f" % (drv, setting, fct))
        if stock is not None:
            slot = stock.element_by_id("entrants.drivers.driver_", drv)
            deltas = {}
            for trait, pairs in CHAR_MAP.items():
                t = max(-1.0, min(1.0, float(r.get(trait) or 0)))
                for name, w in pairs:
                    deltas[name] = deltas.get(name, 0.0) + w * t
            names = CHAR_NAMES if drv in base else sorted(deltas)
            for name in names:
                key = "%s.driver_characteristics.%s" % (slot, name)
                cur = stock.get(key)
                if cur is None:
                    continue
                start = base[drv][name] if drv in base else float(cur)
                new = max(CHAR_MIN, min(CHAR_MAX, start + deltas.get(name, 0.0)))
                if drv in base:
                    out.append("entrants.drivers.driver_{%s}.driver_characteristics.%s = %.3f   # stock %s "
                               "(placeholder), real-form base %.2f" % (drv, name, new, cur, start))
                elif abs(new - float(cur)) >= 0.005:
                    out.append("entrants.drivers.driver_{%s}.driver_characteristics.%s = %.3f   # stock %s" % (
                        drv, name, new, cur))
        out.append("")
    with open(out_txt, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out))
    print("wrote %s for %d drivers" % (out_txt, len(rows)))


if __name__ == "__main__":
    # optional trailing --bias trait=shift options, e.g. --bias risk=-0.2 --bias defend=0.3
    args, bias, base_csv, i = [], {}, None, 1
    while i < len(sys.argv):
        if sys.argv[i] == "--base" and i + 1 < len(sys.argv):
            base_csv = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--bias" and i + 1 < len(sys.argv):
            k, v = sys.argv[i + 1].split("=")
            bias[k] = float(v)
            i += 2
        else:
            args.append(sys.argv[i])
            i += 1
    if len(args) not in (2, 3):
        print(__doc__)
        sys.exit(2)
    build(args[0], args[1], args[2] if len(args) > 2 else None, bias, base_csv)
