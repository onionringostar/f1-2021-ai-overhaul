# Global AI racecraft settings: where they are and how to change them

Status (2026-12-05): location and format found by static analysis of `F1_2021_dx12.exe` (build 874931).
Reader/patcher written and self-tested on a simulated memory layout. Not yet run against the live game.

## How the game stores them
- All game parameters (about 1,000 names used directly by the code, plus per-car and per-driver blocks)
  sit in **one global hash table** built in memory at start-up from
  `game_package/gamedatabases/gamedatabases.bin` (decoded by the personalities thread: records keyed by the same
  FNV-1a 64 hash, values stored as enciphered text; see tools/gamedb/gamedb.py on branch driver-personalities).
  So stock values can be read offline, and a persistent change can be an on-disk edit of that file (with backup).
  This live tool stays useful for trying values mid-session without restarting.
- Lookup function: RVA `0x1E4E160` (`F1_2021_dx12.exe` loads at its fixed base `0x140000000`, no ASLR).
  It hashes the full dotted name with **FNV-1a 64-bit** and searches a robin_hood flat map:
  - table owner pointer at RVA `0x2F34160`; table = `[owner + 0x38]`
  - table `+0x10` entries (16 bytes: u64 hash, u64 node pointer), `+0x18` info bytes, `+0x20` count, `+0x28` mask
- A node keeps its value at `node + 0x08` (float, int or bool). Text values are XOR-obfuscated with a
  4-byte key at RVA `0x2A93830` (length at `node+0x10`, data pointer at `node+0x18`).
- Code caches a pointer to each value slot (for example the heat-vision settings object built at
  `0x14020AE20`, the per-car block at `0x140217610`, the per-driver block at `0x1401F6700`) and reads
  the float each time it needs it. So a changed value takes effect live, at least for the values read that way.
- Arrays: count in `<parent>._<child>_instancecount_`, elements `<parent>.<child>_<N>`.

## The three groups that matter for racecraft
| Group | Key pattern | Read by |
|---|---|---|
| Global heat vision (awareness, buffers, attraction weights, yielding, swerving) | `ai.heat_vision_settings.*` (57 keys) | `0x14020AE20` |
| Per car type | `entrants.vehicles.vehicle_N.ai_vehicle_config.*` (98 keys: allow_to_pass, blocking safe distance / need_to_leave_space_offset, drafting, merge_rates, merge_to_racing_line, overtake.divebomb_turned_in_radius, lost_control, spinning_out, traction_control, exit_fallibility by grip/mass, race_start, under_safety_car) | `0x140217610`, called from the vehicle loader `0x140D65C50` |
| Per driver | `entrants.drivers.driver_N.ai_driver_config.*` (70 keys: overtake timing and car-length thresholds, blocking start/stop timing and offsets, alongside, cede_position, ERS use, offset_variation, race_start reaction/bad start, exit_fallibility practice/race) | `0x1401F6700`, called from the driver loader `0x140D48320` |

The per-driver block is the lever for personalities: each driver can get different overtaking,
defending, ERS and start behaviour. Full key lists are in `tools/racecraft/data/` and the research
dump `research/exe_analysis/aigroups.txt` on the PC.

## Tool
`tools/racecraft/f1_racecraft.py` (Python 3, standard library only, Windows):
- `check`, `dump`: read only. `dump` writes `tools/racecraft/output/racecraft_dump.csv` (all settings) and
  `racecraft_ai_values.txt` (AI ones).
- `set "NAME *= 1.2"`, `apply PRESET`: change values in memory. `*=` and `+=` are relative to the stock value, so
  repeating them does not stack. Wildcards work (`entrants.vehicles.vehicle_*...`).
- `restore`: puts back every changed value. Restarting the game also restores everything.
- Only floats are changed unless `--as int/float` is given; text values are never touched.
- Refuses to run if the lookup code is not where build 874931 has it.

Commands (run in the project folder): `python tools\racecraft\f1_racecraft.py check|dump|apply mod\gamedb\racecraft.txt|restore`.

## Open questions (need the game running)
1. Which vehicle index the F1 2021 cars use (naming `vehicle_N` / `driver_N` confirmed in gamedatabases.bin:
   41 vehicles, 120 drivers).
2. Which values are copied once at session load (change them in the menu before the session) and which are
   read live (can be changed mid-race).
3. Stock values, to choose sensible presets instead of the guesses; stock values now in mod/gamedb/stock_racecraft_values.txt.
4. Whether difficulty or driver ratings scale these values afterwards.

## Next steps
1. Dump stock values (read only).
2. Apply `aware_v1` in the menu, run the standard test race with the logger, compare with stock.
3. Make it persistent by editing gamedatabases.bin (gamedb.py), once the changes are shown to work in a race.

## Wet, blue flag and incident settings (checked 2026-12-05)
- **Scripted AI accidents and lock-ups are per track:** `canned_events.Per-race DNFs.Per-race DNF_N.*` (27 tracks,
  `_metadata_` = track id, so presets can write `Per-race DNF_{bahrain}`). Each has `Accidents.SpinOut/SideSwipe.minimum/maximum`
  (stock 0-2 scripted spin-outs per race, none on Monaco, Singapore, Baku, Jeddah), `LockUps.<Dry|Intermediate|Wet>.Pressure.Chance /
  FirstLapChance / Distance` (lock-ups when braking within Distance metres of a rival, only in the track's lock-up zones,
  trackmarkup `canned_event_wheel_lockup` race_type Pressure), `Random.Race/Practice/QualifyingChance`, `Min/MaxDuration`,
  plus `Failures.minimum/maximum` and `Faults.<Engine|Tyre|ERS|DRS|Gearbox|GearJammed|MissingGear>.minimum/maximum/
  minimumDuration/maximumDuration` (stock uses only Engine and Tyre). `canned_events.Accidents/Faults/Failures.MinimumLapCount
  = 10` is the shortest race that can have them.
  Preset `mod/gamedb/natural_mistakes.txt` turns scripted spin-outs off and moves mistakes to pressure lock-ups with
  per-track factors (see the file). The person does not want scripted crashes or lap gates.
- **Wet:** per car type, `exit_fallibility.max_throttle_error_by_grip_wet` is identical to the dry curve;
  `ai.heat_vision_settings.heat_vision_swerve_settings.swerve_speed_cap_wet = 0` (no weaving in the wet). No separate
  wet awareness or buffer values exist; the global ones apply in all conditions.
- **Blue flags:** `rules.flags.ignoring_blue_flag.*` are penalty rules (distance 40 m, raise after 1.2 s delta, AI allowed
  to pass 3 s after the flag). AI yielding itself is `ai.heat_vision_settings.yielding.*` and the car-type
  `allow_to_pass.*` block. Left at stock for now.
- **Incident avoidance:** no separate "avoid crashed car" block found. It is covered by the heat-vision awareness and
  danger-space values that aware_v1 already raises.

## Full engine reference
Every AI key's reader, units and suggested range, the per-driver characteristics, difficulty maps and race-pace
variation tables: see `docs/ENGINE_AI_REFERENCE.md` and `data/engine/ai_key_catalogue.csv` (2026-12-05).
