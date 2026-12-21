# F1 2021 AI engine reference (build 1.18.874931)

What every AI racecraft setting is, where the game keeps it, which code reads it, and what can and cannot be
changed with data alone. Found by static analysis of `F1_2021_dx12.exe` (read only, never modified) and of
`game_package/gamedatabases/gamedatabases.bin`, on 2026-12-05.

Machine-readable versions:
- `data/engine/ai_key_catalogue.csv` / `.json`: the 232 racecraft keys (57 global, 105 per car type, 70 per driver)
  with stock value, slot offset, the functions that read it, units, behaviour, suggested range and confidence.
- `data/engine/ai_other_tables.csv`: 486 other AI-relevant keys (difficulty, characteristics, race-pace variation,
  safety car, flags, collisions, canned events, reset-to-track, weather, DRS and more) with stock examples.
- `data/engine/readers.json`: key -> reader functions and read sites.
- `tools/gamedb/names.txt`: 25,600 decoded database names (gamedb.py `dump` now names almost every game record).
- `tools/engine_analysis/`: the scripts that produced all of this, so the work can be repeated on a new build.

Confidence words used below: **code** = the reader was found and the use matches; **name+value** = meaning taken
from the name, the stock value and the keys next to it (reader not found or not decoded).

---

## 1. How the engine stores and reads AI settings

1. **One database, read once.** At boot the game decodes `gamedatabases.bin` (256k records) into one in-memory
   hash table keyed by FNV-1a 64 of the dotted name. On-disk edits therefore need a game restart; the file is not
   re-read between sessions.
2. **Slot pointers, not copies.** The AI setup code asks the table for each name once and keeps a pointer to the
   record's slot (getter `0x141E4E160` for full names, `0x141E4ED50` for names relative to a parent node). Readers
   then do `slot -> record -> value at +8` every time they run. Consequence: a value changed in memory (live tool)
   is seen by the next tick of every reader below. A few values are copied once (see 6).
3. **Missing key = 0.** Every reader checks for a missing record and then uses **0.0** (e.g. `xorps xmm0,xmm0`). Never
   delete a key in a preset; a missing `fraction_of_follow_speed` would make a blocking car stop.
4. **Each AI car has one 0x3F0-byte block** (built in `0x140226150`, pushed by `0x140242AB0`), holding:

   | Offset in the AI car block | What | Filled from |
   |---|---|---|
   | `+0x198` | pointer to the car type's `ai_vehicle_config` slot table | vehicle entry `+0x2D0` (loader `0x140217610`, called from the vehicle loader `0x140D65C50`) |
   | `+0x1A0 .. +0x3C8` | the driver's 70 `ai_driver_config` slot pointers (a copy) | driver entry `+0x228` (loader `0x1401F6700`, called from the driver loader `0x140D48320`) |
   | `+0x3D0` | pointer to the one global `ai.heat_vision_settings` table | AI manager `+0x1A0` (loader `0x14020AE20`, one copy for all cars) |

5. **Per-driver blocks are really per driver.** `0x140227700` picks the driver's own block
   (`driver +0x228`) unless `0x141080CC0` says the slot is **human-controlled** (it is the same check that labels a
   car `lng_human`); human cars get `default_driver` instead. `default_driver` is **`entrants.drivers.driver_1`**, so a
   personality preset should leave `driver_1` at stock. This answers the open question in the personalities work: the
   game does use each AI driver's own block.
6. **Characteristics are copied once per car.** `entrants.drivers.driver_N.driver_characteristics.{aggression,
   control, mistakes, reaction_speed, speed_in, speed_out}` are read by `0x1401F5770` into six floats inside the AI car
   at creation (missing driver = all 1.0). `preferred_tracks` is kept as a slot. The car's per-track pace variation is
   picked in `0x1401F6230` (hashed track name, falls back to `default`).
7. **Car lengths are real lengths.** The `*_car_lengths*` values are multiplied by a per-car length value (read from
   `[obj+0x40]+0x2C` in `0x1401EF040` / `0x1401EF95C`) before they are compared with the gap.
8. **Dev switches (not in the database).** `ai.exit_fallibility_enabled` and `ai.offset_variation_enabled` are read from
   the developer config system (`0x1417F9960`) with default **on**. Both features are active in the shipped game.

### The AI code module
Almost every reader lives in one region, `0x1401D0000 – 0x140250000`. 118 of the 232 racecraft keys were tied to
their readers there (table in section 3). The rest are either read through helpers that the pattern search does not
follow (most graph-type values), or by code in the Denuvo-protected `.trace` section (415 MB of mutated code that
cannot be followed statically). **The difficulty mapping (`ai.difficulty.driver_data.parameter_maps`) and the
characteristic-to-behaviour code are in that protected part**: their names have no reference from readable code.
Their data is still fully editable; only the exact formula is unseen.

---

## 2. The layers that decide an AI driver's behaviour

From most global to most specific. Everything here is data in `gamedatabases.bin` unless noted.

| Layer | Keys | Scope | Lever for |
|---|---|---|---|
| Heat vision | `ai.heat_vision_settings.*` (57) | all AI | awareness, clearance, following gaps, attraction strengths, yielding |
| Car type | `entrants.vehicles.vehicle_N.ai_vehicle_config.*` (105) | each car type (F1 2021 = vehicle_12, 14-27; all identical except TC) | blocking geometry, merge (lateral move) rates, tow, dirty air, exit errors, lost control, launch |
| Driver behaviour block | `entrants.drivers.driver_N.ai_driver_config.*` (70) | each driver (stock: all 120 identical) | overtake timing and distances, defending timing, ceding, ERS, line variation, start reaction |
| Driver characteristics | `entrants.drivers.driver_N.driver_characteristics.*` (7) | each driver, **different in stock** (e.g. Hamilton 1/1/0.9/1/1/0.95, Mazepin 0.5 all) | the six ratings fed into the difficulty maps, plus preferred tracks |
| Difficulty maps | `ai.difficulty.driver_data.parameter_maps.driver_parameter_mapping_0..9` | global | turns (difficulty, characteristic) into 10 driving factors |
| Race-pace variation | `ai.driver_variation.in_race.graphs.driver_variation_in_race_0..67`, `lap_time_variations_0..18` | global, picked at random per driver per race | pace shape over the race (inconsistent, fuel saving, bad day, late peak, mid-race mistake...) |
| Track zones | `<track>_common.trackmarkup` `ai_override` zones (not in the database) | per track section | where blocking/overtaking is allowed, pressure zones, lock-up zones |
| Canned events | `canned_events.*` | per track | scripted spins, lock-ups, faults, failures |

### Difficulty maps (stock)
> **Update 2026-12-10 (from F1 2020, whose exe is not protected):** the blend formula, the slider -> target lap time ->
> difficulty ratio chain (per-track `tracks.Track_N.ai_difficulty_modifiers`), the AI weight cut above slider 100 and the
> live per-car difficulty changes from in-race variation are traced in `docs/F1_2020_FINDINGS.md`
> (confirmed in F1 2020, very likely the same in F1 2021).

Each map turns the driver's characteristic and the difficulty into a factor, by blending four corners (inferred from the key names; the blend code is protected)
(low/high difficulty x low/high characteristic). Stock corners (low-diff-low-char, low-diff-high-char,
high-diff-low-char, high-diff-high-char):

| Factor | Driven by characteristic | Stock corners | What it means |
|---|---|---|---|
| `follow_speed_factor` | aggression | 1.4, 1.3, 1.05, 1.0 | gap kept when following (timid/low difficulty = bigger gap) |
| `alongside_space_factor` | aggression | 1.5, 1.25, 1.15, 1.0 | room given when side by side |
| `braking_distance_factor` | speed_in | 3.575, 3.41, 1.25, 1.0 | braking distance scale (the main pace lever on entry) |
| `corner_curvature_factor` | speed_out | 0.604, 0.67, 0.92, 1.0 | corner speed scale |
| `throttle_on_time` | control | 6.82, 6.6, 0.15, 0.0 | delay before full throttle on exit |
| `brake_off_time` | control | 0 everywhere | unused |
| `wet_weather_ability` | control | 1 everywhere | **flat: no wet skill difference between drivers in stock** |
| `slide_confidence` | control | 1 everywhere | flat |
| `throttle_confidence` | control | 1 everywhere | flat |
| `throttle_exit_fallibility` | control | 1.0, 0.75, 1.0, 0.75 | exit throttle error: low control = full error, high control = 75% |

`mistakes` and `reaction_speed` are not used by any map; they are read into the car (section 1.6) and used by
protected code (probably start reaction and canned-event chances). `difficulty.slider_to_level_conversion` places the
named levels on the 0-110 slider (very easy 19 ... legend 100, ultimate 110).

**Organic-variety levers found here (new):** `wet_weather_ability`, `slide_confidence` and `throttle_confidence` are
switched off (all corners 1). Giving them a spread by `control` would make low-control drivers measurably worse in the
wet and on slides without any scripting. This is the highest-value unexplored lever (needs a test).

### Race-pace variation (stock)
68 graphs, each a pace multiplier over race distance (x 0-1 = race progress, y about 0.8-1.0), flagged for which
session types they can be picked in at random: 9 `no_variation`, 5 `practice_steady`, 4 `inconsistent`,
4 `almost_perfect_race`, 3 `fuel_saving`, 3 `end_race_peak`, 2 each of `gradual_rise`, `gradual_fall`,
`bad_race_day`, `start/mid_race_peak`, `poor_start_better_end`, `great_start_then_drops_off`, `consistent_54/67/87/95`,
qualifying shapes, and one each of `mid_race_slump`, `mid_race_mistake`, `bad_start_then_recovery` and others.
`lap_time_variations` scales the spread per track (default 2, Baku 1.18, Abu Dhabi 1.9). These are random picks, not
lap gates, so they fit the "no two races the same" rule; the pool and weights are editable.

---

## 3. Racecraft keys: what reads them

Function roles come from which keys each function reads together. Full per-key detail (units, ranges) is in the CSV.

### Global heat vision (`ai.heat_vision_settings.*`)
| Key | Stock | Read by | Behaviour |
|---|---|---|---|
| `vehicle_awareness_time` | 4 s | `0x1401EF490`, `0x1401FD5C0` (predict other cars' paths) | look-ahead time for other cars: the main awareness lever |
| `vehicle_danger_space` | 0.25 | `0x1401FB004` | extra no-go zone painted round other cars |
| `vehicle_buffer` (graph) | 0.4 -> 0.3 | `0x1401FBBE0` | side clearance wanted to other cars |
| `track_edge_buffer` (graph) | 0.55 -> 0.13 | `0x1401FBC80` | clearance to the track edge |
| `pull_out_avoidance_level` | 0.5 | `0x1401F8860`, `0x1401F8B90`, `0x1401F8D87`, `0x1401FD5C0` | "is it safe to pull out" threshold: heat at or above it blocks the move, so lower = more careful |
| `min/maximum_follow_buffer_distance`, `follow_buffer_speed_percentage` | 0.5 m, 10 m, 0.05 | `0x1401FB8C0` | following gap = clamp(min, closing speed x pct, max) |
| `draft_time_to_move`, `draft_time_before_braking_zone_to_start/stop_drafting` | 1.15, 3.5, 2.5 s | `0x1401ECD2A`, `0x1401ECA79`, `0x1401EC970` | when to take, hold and leave a tow |
| `alongside.offset_limiter_to_vehicle_blend_graph` | ramp 0.4-0.6 | `0x1401FCDF4` | how much a car alongside limits your line |
| `too_fast_closing_speed_to_yield`, `yielding.*` | 11.2 m/s ... | `0x1401F415F`, `0x14020BB43` | only used while letting a faster car by (blue-flag style yielding), not in a fight |
| `heat_vision_swerve_settings.*` | | `0x1401F30C0` | weaving; values (speed cap 160, never in the wet, 4-6 weaves) point to tyre-warming, not defending (inferred) |
| `race_start_time` | 4 s | `0x1401F0BA2`, `0x1401F0C50` | lap-1 start phase |
| `not_racing_settings.*`, `time_before_look_for_retirement_gate` | | `0x1401F39BC`, `0x1401F3B73`, `0x1401DF163`, `0x1401F1CFF` | slow/retiring/punctured cars |
| attraction weights (`*_peak_attraction`, `attraction_degredation`, `do_not_cross_avoidance_level`, `dangerous_overtake_speed`) | | not found (graph/heat-map code) | heat-map blend weights (name+value) |

### Per car type (`ai_vehicle_config.*`)
| Key group | Read by | Behaviour |
|---|---|---|
| `blocking.block_pulled_out_factor`, `radius_for_sharp_corner_blocking`, `safe_blocking_distance_at_race_start` | `0x1401EADDB` | defensive move geometry |
| `allow_to_pass.*` (14 keys) | `0x1401F3D20`, `0x1401F353A`, `0x1401F415F`, `0x1401F6E47`, `0x1401FC740`, `0x14022EE56` | letting faster cars by |
| `merge_to_racing_line.min/post_apex/max_merge_dist`, `end_offset` | `0x1401EE52B` | rejoining the line after a move |
| `lost_control.angle` | `0x1401ECEBE` | slide angle that becomes "lost control" |
| `spinning_out.*` | `0x1401F2E30` | spin recovery |
| `race_start.*` (launch revs, gear change) | `0x1401F0C50`; `poor_traction_max_speed` in `0x140234891` | launch |
| `pedal_controller.traction_*` | `0x140234891` | throttle/traction controller |
| `limits.max_test_speed` | 15 functions | speed search ceiling, leave alone |
| `trailbraking.braking_effectiveness_start_radius` | `0x14023316B` | braking model |
| `merge_rates.*`, `drafting.*`, `downforce_loss.*`, `exit_fallibility.*`, `traction_control.*`, `damage_settings.*`, `overtake.divebomb_turned_in_radius` | not followed (graphs / helpers) | name+value; see CSV |

### Per driver (`ai_driver_config.*`)
| Key group | Read by | Behaviour |
|---|---|---|
| `overtake.attacker_close_enough_car_lengths`, `regular/danger_overtake_*` | `0x1401EF040`, `0x1401FC8E0` | when a move starts, commits fully and is given up |
| `overtake.close_range_car_lengths_to_start/continue_overtake`, `oppertunist_overtake_time` | `0x1401EF95C` | close-range attack checks (car lengths x real car length) |
| `overtake.oppertunist_overtake_track_speed_difference` | `0x1401EF1F0` | opportunist move when the car ahead is slow (e.g. after a lock-up or running wide) |
| `blocking.*` (9 of 15 keys: start minimum time, merge-rate times, end vs offset, offset from car behind, fraction of follow speed, max blocking distance, each also at race start) | `0x1401E2819` | defence start/end timing, offsets, distances, speed given up |
| `blocking.start_blocking_intersection_time`, `start_blocking_maximum_time_to_corner`, `blocking_speed_differential`, `blocking_threat_time_modifier`, `blocking_variable_offset_fraction`, `avoidance_decrease_rate`, `merge_back_to_racing_line` | not found | name+value |
| `cede_position.ceding_radius`, `ignore_ceding_over_speed`, `flying_lap_yield_to_human_track_speed_diff` | `0x1401EBD20`, `0x1401EE632`, `0x1401EC1B3`, `0x14022EE56` | giving a place up instead of crashing |
| `ers_use.*` (all 15) | `0x14022B541` (+ `0x1401F5C20`, `0x1402281C5`, `0x14022B320`) | when to use overtake/defend/build-gap ERS |
| `offset_variation.*` | `0x14023A8CF`, `0x14023A600`, `0x14023B39C` | random line offset (line variety) |
| `race_start.*_reaction_time_*`, `*_bad_start_*` | `0x1401F0C50` | launch reaction and bad-start ranges |
| `alongside.steering_understeer_offset` | `0x1402343A0` | room for understeer when alongside |

---

## 4. Other AI-relevant tables (all in `ai_other_tables.csv`)

| Area | Keys | Notes |
|---|---|---|
| Blue flags | `rules.flags.ignoring_blue_flag.*` | penalty logic for ignoring blue flags (40 m, raise after 1.2 s, AI allowed to pass 3 s after). Yielding itself is heat vision + `allow_to_pass` |
| Yellow flags, hazards | `rules.flags.overtaking_under_yellow_flag.*`, `vehicle_hazards.*`, `loose_parts_hazards.*` | loose parts can cause safety cars (`causeSafetyCars` true, 4 parts) |
| Safety car | `rules.safety_car.*` (104 keys: deploy logic, conditions, tether, allowed pace) | `tether.adjust_ai_difficulty` true with adjustment 0: AI pace under SC not changed. Deployment is driven by incidents, not laps |
| Car-to-car collision penalties | `rules.car_to_car_collision.factors.*` | angle from racing line, impact speed, progress round circuit, time lost; points to penalty |
| Illegal blocking | `rules.illegal_blocking.*` | 5 s blocking, 25 mph slow-speed definition |
| Collision physics assist | `collision_assistance.*` | `collisionMassModifier_ai` 45 vs human 50, wheel-to-wheel friction/impulse off |
| Reset to track | `reset_to_track.new_logic_properties.*` | 5 s to trigger, AI control 4 s after a reset |
| Race starts | `race_starts.*` | light at which cars may go, assist on bad start |
| Difficulty | `difficulty.*` | slider levels, collision impact modifiers (all 1), medium TC grip |
| Canned events | `canned_events.*` | scripted spin/side-swipe/lock-up/fault/failure per track (see RACECRAFT_SETTINGS.md); the person wants scripted ones off |
| Weather | `weather.*` | wetness thresholds and drying; no AI-specific wet behaviour beyond the car-type wet graphs and the flat `wet_weather_ability` map |
| Pit | `pit_lane.pit_times.*`, `strategy.*` | stop times and strategy windows |
| Low-level driving | `ai.steering_pid_settings.*`, `ai.throttle_pid_settings.*`, `ai.pedal_controller_settings.*`, `ai.look_ahead_settings.*` | steering/throttle controllers; leave alone |
| Behaviour states | `ai.behaviour_system.behaviours` | 5 states: Race, Retire, LostControl, Recovery, DoughnutCelebration |

---

## 5. Hard limits (what data cannot change)

1. **No new behaviours.** The behaviour set is fixed (5 states). Data can only tune the existing race behaviour.
2. **Formulas are fixed.** Thresholds, weights and graphs are data; how they combine is code. The difficulty and
   characteristic formula is in protected code we cannot read.
3. **Per-track decisions are zone-based.** Where blocking/overtaking is allowed comes from the trackmarkup zones,
   not from these keys. Keys decide how, zones decide where.
4. **One global awareness.** Heat-vision values are shared by every AI car: no per-driver awareness or clearance.
   Per-driver differences must come from `ai_driver_config` and the characteristics.
5. **No per-driver wet skill in stock data**, but the hook exists (`wet_weather_ability` map). Whether the protected
   code applies it fully is unconfirmed until tested.
6. **Restart needed** for database edits; the live tool can change slot values mid-session.
7. **Missing keys read as 0** (section 1.3).
8. **Human cars use `default_driver` (driver_1)** settings when the AI drives them (assists, auto-pilot in pits).

---

## 6. Presets checked against this reference (2026-12-05 audit)

| Preset | Verdict |
|---|---|
| `racecraft_aware_v1.txt` (now v1.1) | Kept awareness, danger space and blocking room. **Removed** `max_merge_rate_for_Side_Swipe` (only used by the scripted side-swipe event, already off) and `collision_assistance.alongsideBufferDist` (contact physics, not AI decisions). **Added** `safe_blocking_distance_at_race_start` x1.15 and `vehicle_buffer` x1.1 (both have confirmed readers). |
| `natural_mistakes_v1.txt` | OK. Final pressure lock-up chances 0.4-2% per pressure event, lap-1 chance 0.3-0.5%, no value above 1. Spin-outs and side-swipes are 0. Lock-ups have no lap gate (FirstLapChance applies from lap 1). |
| `personalities_v1.txt` (v3) | OK. Every changed per-driver value stays inside the suggested ranges, `driver_1` (default_driver) is untouched, characteristics stay in 0-1, nothing deleted. Note: `control` also feeds `throttle_on_time` (exit throttle delay), so it is a small pace lever at high difficulty (0 to 0.15). |
| `variety_v1.txt` | OK. Wet/slide/throttle-confidence spread by control; race pace pool 40 -> 42 shapes with 2 flat ones left. Random per race, no lap gates. |
| Zone presets | Installed Bahrain/Monza/Hungaroring files match the current build and keep their lock-up zones (needed by natural mistakes). The repo's `*_changes.txt` and manifests were stale (said lock-up zones were removed); now synced from the PC. |

`canned_events.Faults/Failures.MinimumLapCount = 10` (stock) is the shortest race that can have faults or failures, so a
5-lap race never has any. It is not a first lap: the lap of each one is drawn at random over the whole race. How the count
is worked out: docs/OVERHAUL.md, v11.

## 7. Suggested next presets

1. **Awareness pass 2** after the first test results: `pull_out_avoidance_level`, `follow_buffer_*`, `alongside.offset_limiter_to_vehicle_blend_graph` (all confirmed readers).
2. **Opportunist passes after mistakes**: `overtake.oppertunist_overtake_track_speed_difference` and `oppertunist_overtake_time` (personalities v3 already spreads the first per driver).
3. Faults and failures: done in v11.

Each needs the usual A/B test against stock (logger, same setup). Values are starting points, not tuned results.
