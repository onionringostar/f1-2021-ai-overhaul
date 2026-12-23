#!/usr/bin/env python3
"""Audit a full-overhaul build against the project rules, before it goes near the game.

    python tools/gamedb/check_overhaul.py STOCK.bin PRESET...

Builds the presets on top of the stock database in memory (nothing is written) and checks:
  * the result re-reads cleanly (encode -> decode round trip, byte identical);
  * nothing scripted or lap-gated is switched ON or raised: canned_events Accidents (SpinOut/SideSwipe) and every
    MinimumLapCount must end at their stock value or lower / zero;
  * mechanical failures stay random: no track forces one, and a 25% race can have none, one or more than one;
  * no "peak attraction" curve lands on (or within 0.02 of) another one's height unless stock already has them equal.
    v5 to v10 put the run-off curve on the track-edge curve and the game crashed (endless recursion);
  * the human driver slot (default_driver, entrants.drivers.driver_1 in F1 2021) is untouched;
  * every driver_characteristics value is inside 0..1 and the 20 race drivers of the season do not all share one value
    for any characteristic (driver differences kept);
  * no number outside canned_events changes by more than x3 or below x0.33 of stock (catches typos; canned events
    are covered by the rule above: natural_mistakes deliberately zeroes scripted spin-outs and multiplies lock-up odds);
  * classic_cars.txt (F1 2020) only touches classic cars and the classic tyre table, never a modern car;
  * in-race lap-time variations are between 0.5 and 3 s.
Exit code 0 = all checks passed.
"""
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gamedb as g  # noqa: E402

GRID = g.game.GRID
CHARS = ("aggression", "control", "mistakes", "reaction_speed", "speed_in", "speed_out")


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    stock = g.GameDB(argv[1])
    patched, changes = g.apply_presets(stock, argv[2:], verbose=False)
    names = {g.fnv(n): n for n, _, _, _ in changes}
    problems = []

    data = patched.encode()
    fd, tmp = tempfile.mkstemp(suffix=".bin")  # system temp folder, never next to the game or the backup
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        again = g.GameDB(tmp)
        if again.encode() != data:
            problems.append("round trip of the patched database is not byte identical")
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)

    for name, old, new, src in changes:
        low = name.lower()
        if name.startswith(g.game.HUMAN_SLOT):
            problems.append("human slot changed: %s (%s)" % (name, src))
        if "canned_events" in low and (".accidents." in low or "minimumlapcount" in low):
            try:
                if float(new) > float(old):
                    problems.append("scripted/lap-gated value raised: %s %s -> %s (%s)" % (name, old, new, src))
            except ValueError:
                problems.append("scripted/lap-gated value changed: %s (%s)" % (name, src))
        if "canned_events" not in low and re.fullmatch(r"-?[0-9.]+", old or "") and re.fullmatch(r"-?[0-9.]+", new or ""):
            a, b = float(old), float(new)
            if a != 0 and not (0.33 <= b / a <= 3.0):
                problems.append("big jump %s %s -> %s (%s)" % (name, old, new, src))
        if src.startswith("classic_cars.txt"):
            car = re.match(r"entrants\.vehicles\.vehicle_\d+\.", name)
            table = re.match(r"tyres\.tyre_wear_scales\.TrackTyreWearScaleSet_\d+\.", name)
            ident = stock.get((car or table).group(0) + "_metadata_") if car or table else ""
            if not (ident.startswith("c_") if car else ident == "classic"):
                problems.append("classic setting reaches a modern race: %s (%s)" % (name, src))
        if "lap_time_variations" in name and name.endswith(".value") and not 0.5 <= float(new) <= 3.0:
            problems.append("lap-time variation out of range: %s = %s" % (name, new))

    peaks = [n for n in g.load_names(patched).values()
             if n.startswith("ai.heat_vision_settings.") and n.endswith("_peak_attraction") and stock.get(n) is not None]
    for i, a in enumerate(peaks):
        for b in peaks[i + 1:]:
            was, now = (abs(float(db.get(a)) - float(db.get(b))) for db in (stock, patched))
            if now < 0.02 <= was:
                problems.append("crash risk: %s and %s are now both about %s" % (a, b, patched.get(a)))

    share = float(patched.get("canned_events.Failures.RaceLengthPercentages.25Percent"))
    for name in patched.expand("canned_events.Per-race DNFs.Per-race DNF_*.Failures.maximum"):
        low, high = (int(float(patched.get(n)) * share + 0.5) for n in (name[:-len("maximum")] + "minimum", name))
        if low != 0 or high < 2:
            problems.append("failures at 25%% race length are not random (%d to %d per race): %s" % (low, high, name))

    for c in CHARS:
        vals = []
        for d in GRID:
            slot = patched.element_by_id("entrants.drivers.driver_", d)
            v = float(patched.get("%s.driver_characteristics.%s" % (slot, c)))
            if not 0.0 <= v <= 1.0:
                problems.append("%s %s = %s outside 0..1" % (d, c, v))
            vals.append(v)
        if len(set(vals)) < 5:
            problems.append("characteristic %s has fewer than 5 distinct values on the grid" % c)

    print("%d values changed by %s" % (len(changes), ", ".join(os.path.basename(p) for p in argv[2:])))
    for p in problems:
        print("PROBLEM: " + p)
    print("check_overhaul: %s" % ("OK" if not problems else "%d problem(s)" % len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
