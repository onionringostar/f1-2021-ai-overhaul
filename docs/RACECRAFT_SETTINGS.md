# Global AI racecraft settings: where they are and how to change them

Status (2026-12-05): location and format found by static analysis of `F1_2021_dx12.exe` (build 874931).
Reader/patcher written and self-tested on a simulated memory layout. Not yet run against the live game.

## How the game stores them
- All game parameters (about 1,000 names used directly by the code, plus per-car and per-driver blocks)
  sit in **one global hash table** that is built in memory from `game.dat` at start-up.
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

One-click: `RACECRAFT_DUMP.bat`, `RACECRAFT_APPLY.bat` (default preset `mod/racecraft/aware_v1.txt`),
`RACECRAFT_RESTORE.bat`.

## Open questions (need the game running)
1. Exact element names (`vehicle_N`, `driver_N`) and which vehicle index the F1 2021 cars use.
2. Which values are copied once at session load (change them in the menu before the session) and which are
   read live (can be changed mid-race).
3. Stock values, to choose sensible presets instead of the first-guess multipliers in `aware_v1.txt`.
4. Whether difficulty or driver ratings scale these values afterwards.

## Next steps
1. Dump stock values (read only).
2. Apply `aware_v1` in the menu, run the standard test race with the logger, compare with stock.
3. Make it persistent: a small loader (for example an ASI/DLL proxy) that applies the preset at start-up,
   once the in-memory changes are shown to work.
