# What F1 2020 tells us about F1 2021's AI

Read-only study of the user's F1 2020 install (`F:\Games\f1 2020`), done 2026-12-10. Nothing in the F1 2020 folder was
changed, the game was not started, and the F1 2021 exe was not touched.

Every finding carries a label:

* **[2020 confirmed]**: read directly in F1 2020's code or data.
* **[2021 confirmed]**: read directly in F1 2021's data (`gamedatabases.bin`, stock backup).
* **[2021 likely]**: confirmed in F1 2020 and the F1 2021 data has the same layout, but the F1 2021 code that uses
  it is protected and could not be read. Treat as a strong working assumption, to be checked with test races.

Files added with this note:

* `tools/f1_2020/slider_model.py`: the slider formula below as a script. Give it a `gamedb.py dump` CSV of either game.
* `tools/f1_2020/diff_2020_2021.py`: AI value diff between the two games' databases.
* `data/f1_2020/ai_diff_2020_vs_2021.csv`: its output (2,895 differences: global AI, car configs matched by team,
  driver configs and characteristics matched by driver id, canned events, difficulty settings).

## 1. The F1 2020 exe is readable

**[2020 confirmed]** `F1_2020_dx12.exe` (40 MB, built 2021-05-17) has a normal section layout (`.text`, `.rdata`,
`.data`, `.pdata`, ...) and no `.trace` section. It is not Denuvo-protected, so all 115,982 functions can be
disassembled. The 2021 analysis scripts (`tools/engine_analysis/`) work on it with two changes: the exception table is
at RVA `0x2F04000` (size `0x153CA8`) and code ends at `0x141CEC000`.

**[2020 confirmed]** F1 2020 uses the same parameter system as F1 2021: one table keyed by the FNV-1a 64 hash of the
full dotted name, owner pointer at `0x1425E2E68`, table at `[owner+0x38]`, value at `node+8`, names built with
`"%s.%s.%s"`. Unlike 2021, the code passes the key names as plain strings, so it says which code loads which key.

## 2. The database: same format, same cipher

**[2020 confirmed]** `game_package/gamedatabases/gamedatabases.bin` (4.7 MB, 180,328 records) uses exactly the
F1 2021 format and the same 30-byte running cipher. `tools/gamedb/gamedb.py verify` round-trips it byte for byte
(sha256 `3c140ef3...9a7f`), and `dump` names 33,111 of its records with the existing name list.

## 3. How the difficulty slider works

This is the biggest result. The 2021 reference could only guess at it because the 2021 code is protected.

### 3a. Slider to target lap time to difficulty ratio

**[2020 confirmed]** Each track has a table `tracks.Track_N.ai_difficulty_modifiers` (and a `_story_mode` copy) with
10 points. Each point has a `time` (target AI lap time, seconds), a `difficulty_ratio` (0-1) and a `mass_ratio`, plus
`max_dificulty_no_balast_slider_position` (100) and `max_slider_position` (110). At session start the game
(function `0x1401BA310`) sorts the 10 points by lap time and keeps three times: the slowest, the fastest, and the
fastest point that still has `difficulty_ratio` 1 and `mass_ratio` 1 (the "full" point).

For slider position S (function `0x1401BA890`):

* S from 0 to 100: target lap time moves in a straight line from the slowest time (S = 0) to the full time (S = 100).
* S from 100 to 110: target lap time moves from the full time to the fastest time.

The target time is then looked up in the 10-point table with straight-line interpolation (function `0x1401BA610`)
to give the **difficulty ratio d**, and the same lookup on the third column gives the **mass ratio** (`0x1401BA720`;
the game's own log text calls it "ballast reduction").

**[2021 confirmed]** F1 2021's database has the same tables for every track, with the same fields.
**[2021 likely]** The same chain runs in F1 2021. What it means, using F1 2021's own tables
(`python tools/f1_2020/slider_model.py dump_2021.csv bahrain`):

| Slider | Bahrain d | Monza d | Hungaroring d | AI mass ratio (Bahrain) |
|---|---|---|---|---|
| 0 | 0.22 | 0.07 | 0.39 | 1.00 |
| 40 | 0.51 | 0.38 | 0.61 | 1.00 |
| 60 | 0.64 | 0.57 | 0.73 | 1.00 |
| 80 | 0.80 | 0.76 | 0.86 | 1.00 |
| 90 | 0.89 | 0.87 | 0.93 | 1.00 |
| 100 | 1.00 | 1.00 | 1.00 | 1.00 |
| 110 | 1.00 | 1.00 | 1.00 | 0.95 |

Consequences for the mod:

1. **Above 100 the AI's behaviour no longer changes.** d is already 1. From 100 to 110 the only change is that the
   AI cars get lighter (about 5% at Bahrain, 6% at Monza, 3.5% at Hungaroring). So 100 is the highest slider at
   which the AI's racecraft still matches what our presets were tuned for, and anything above 100 is pure extra
   speed from weight.
2. **Below 100 every behaviour map is in play.** At slider 80, d is about 0.8, so the AI keeps a bigger gap
   when following, leaves more room side by side and brakes earlier than at 100 (see 3b). The mod's racecraft
   presets act on top of that, so test races must always use the same slider value.
3. **The same slider gives a different d on each track**, because each track has its own table. Monza at 60 has
   lower d than Hungaroring at 60.

### 3b. Difficulty ratio and characteristic to behaviour factors

**[2020 confirmed]** Function `0x1401BB400` computes the 10 `ai.difficulty.driver_data.parameter_maps` factors for
each AI driver. With c = the driver's characteristic named by the map (0-1) and d from 3a:

```
high = HL + (HH - HL) * c        (clamped between HL and HH)
low  = LL + (LH - LL) * c        (clamped between LL and LH)
out  = low + (high - low) * d    (clamped between low and high)
```

HH = `high_difficulty_high_characteristic_mapping`, HL = `high_difficulty_low_...`, LH = `low_difficulty_high_...`,
LL = `low_difficulty_low_...`. Because of the clamps, setting a characteristic above 1 or below 0 does nothing beyond
1 or 0. The 10 results are stored in the per-driver record (`+0xB8`..`+0xDC`) and recomputed whenever d changes.
**[2021 likely]** same in 2021 (same 10 maps, same four corners, same characteristic names).

Sample F1 2021 values at d = 1 (slider 100): a driver with `speed_in` 0.5 gets `braking_distance_factor` 1.125 (brakes
12.5% earlier) while one with 1.0 gets 1.0. A driver with `aggression` 0.5 gets `alongside_space_factor` 1.075 and
`follow_speed_factor` 1.025. So **driver characteristics still matter at slider 100**, and the personality presets that
set them do change behaviour at every slider value.

### 3c. Effective characteristics and overrides

**[2020 confirmed]** At car creation (`0x1401BA950`) the six characteristics are read in this order: aggression,
control, mistakes, reaction_speed, speed_in, speed_out (missing driver: all 1.0). Function `0x1401BADE0` then builds the
values the maps use, with three overrides:

* a per-car override value per characteristic (its source was not traced);
* in one session mode (a flag on the session record), **control, speed_in and speed_out** are replaced by one
  session-wide value for every AI. This looks like an "equal AI" or online rule; the mode was not identified;
* a per-driver flag that forces all six to 1.0.

The difficulty d has the same kind of overrides (a per-car value, which the in-race variation in 3d writes; a
session-wide value; or 1.0) at `0x1401E8C6E`.

### 3d. In-race variation changes the difficulty live

**[2020 confirmed]** `GameAIDriverVariationInRaceComponent::update` (`0x14025817C`; the game's own log strings name it)
runs during the race for each AI car:

1. reads the car's assigned `ai.driver_variation.in_race.graphs` curve at the current race progress;
2. target lap time = slider lap time + (graph offset) x `ai.driver_variation.in_race.lap_time_variations.<track>.value`
   (seconds, default 2.0);
3. looks that time up in the track table (3a) to get a **new difficulty d for that car alone** and a new mass ratio
   ("newDifficulty", "newBallastReduction" in its log text);
4. writes it into the per-car override, so the behaviour maps (3b) are recomputed for that car.

So in-race variation changes not only an AI car's pace but also, live, how big a gap it keeps, how much room it leaves
and how early it brakes. This is exactly the organic "good spell / bad spell" lever the project wants: nothing is
scripted or tied to a lap number.

**[2021 confirmed]** F1 2021 *reduced* the swing per track: `lap_time_variations` is 1.0 (Austria) to 1.9 (Abu Dhabi)
s, against 2.0 s everywhere in F1 2020. Bahrain 1.64, Monza 1.19, Hungaroring 1.32.
**[2021 likely]** raising these values (for example back to 2.0, or higher on tracks where real races spread out) gives
bigger organic swings in pace and racecraft within a race. Too high would let an AI's d fall well below the slider's
value for spells of the race, so change in small steps and check with the logger.

## 4. Racecraft keys: what F1 2020 shows

**[2020 confirmed]** Of the 232 keys in `data/engine/ai_key_catalogue.csv`, every key except the 25 below is looked up
by name in F1 2020's code. The 25 are **new in F1 2021** (not in F1 2020's exe or database), so any F1 2020 behaviour
cannot tell us about them:

* global: `vehicle_buffer` and `track_edge_buffer` (both graphs), and four `celebration_*` keys;
* per car: `merge_rates.*.max_merge_rate_for_Side_Swipe`, `merge_rates.*.celebration_merge_rate`,
  `pedal_controller.traction_*` (4), `physics_settings.turning_circle_speed_scalar`, `race_start.random_to_traction_scalar_mod`,
  `race_start.poor_traction_max_speed`, `race_start.gear_change_speed_multi_high/low`,
  `traction_control.throttle_fallibility_scalar`;
* per driver: all five `cede_position.*` keys.

**[2020 confirmed]** In F1 2020, the car-to-car buffer came from four heat-vision keys (`min/max_vehicle_buffer_space`,
`min/max_vehicle_buffer_radius`). Function `0x1401C2A30` blends space between min and max by the current corner radius,
then scales it. None of the four is in F1 2020's database, so every one reads as 0, and **F1 2020's AI ran with no extra
vehicle buffer at all**. F1 2021 replaced them with the speed-based `vehicle_buffer` graph (0.4 at low speed to 0.3 at
high speed). **[2021 likely]** that graph is the main car-to-car spacing value for awareness, which supports the
racecraft preset's use of it.

### Which code reads each key (F1 2020)

**[2020 confirmed]** `data/f1_2020/key_readers_2020.csv` lists all 211 racecraft keys F1 2020 has (207 shared with
2021 plus the four 2020-only buffer keys): the loader, the block and offset of its slot, and the functions that read
it. The F1 2020 AI car is laid out like F1 2021's, which was verified in the set-up loop at `0x1401E84F6`:
`+0x198` points to the car config block, `+0x1A0..+0x3A7` holds a copy of the driver's 65 config slots, and `+0x3A8`
points to the heat-vision block. 2021 has the same scheme with 70 driver slots and heat vision at `+0x3D0`.
`data/f1_2020/loader_slots_2020.csv` has every loader's key-to-offset table (722 rows, not only AI) and
`strings_2020_keys.tsv` has the 4,078 dotted key strings in the exe with the functions that use them.

| Group | Keys | Read (traced) | Unverified candidates | No static reader |
|---|---|---|---|---|
| global (heat vision) | 55 | 30 | 0 | 25 |
| per car | 91 | 45 | 0 | 46 |
| per driver | 65 | 11 | 29 | 25 |

"No static reader" usually means the value goes through a helper (graphs are often passed by pointer) or through a
copy, not that it is unused. The per-driver candidates match by offset only, and some are certainly wrong (for example
hits inside the characteristic set-up function), so treat them as leads.

**[2020 confirmed, 2021 likely]** 16 keys that the F1 2021 catalogue lists without a reader are read in F1 2020, so
they are very likely live in 2021 too:
all ten `merge_rates.*` `blocking_starting/ending_merge_rate`, `max_merge_rate` and `max_merge_rate_for_drafting_ai/human`
keys (one reader, `0x140194C40`, the heat-map merge step), `under_safety_car.large/small_follow_gap`,
`merge_to_racing_line.safty_car_pull_out_time`, `overtake.side_switch_time_requirement_graph`,
`traction_control.peak_slip_factor` and `downforce_loss.aero_reduction_scalar`. This matters because the racecraft
presets touch the blocking merge rates.

**[2020 confirmed]** The canned events code (`0x140256080`, `0x140256167`) and its keys are readable in F1 2020
(`LockUps.<weather>.Pressure.Chance/Distance/FirstLapChance`, `Random.*`, `Min/MaxDuration`, `Faults`, `Failures`).
F1 2020 has `canned_events.Faults.MinimumLapCount` = 10 but **no** `canned_events.Accidents.MinimumLapCount`; that
lap gate on accidents is new in F1 2021 (value 10).

## 5. What F1 2021 changed in the AI data (2020 vs 2021)

All **[2021 confirmed]** from the two databases (full list in `data/f1_2020/ai_diff_2020_vs_2021.csv`). Values are the
same for every F1 team in both games unless stated.

Global heat vision: unchanged apart from the new keys in section 4.

Difficulty maps: only the low-difficulty corners changed. `braking_distance_factor` low corners x1.1 (3.1/3.25 to
3.41/3.575), `throttle_on_time` low corners x1.1 (6/6.2 to 6.6/6.82), `corner_curvature_factor` low corners lower
(0.70/0.64 to 0.67/0.604). So low sliders got slower in 2021; high sliders are unchanged.

Per car (`ai_vehicle_config`, same for all ten teams):

| Key | F1 2020 | F1 2021 |
|---|---|---|
| `blocking.safe_blocking_distance` | 2 | 1.75 |
| `blocking.radius_for_sharp_corner_blocking` | 86 | 99 |
| `merge_rates.vehicle_heat_map.blocking_starting/ending_merge_rate` | 1.5 / 2.5 (fixed) | graphs 0.1-0.2 / 0.2-0.3 |
| `merge_rates.steering_heat_map.blocking_starting/ending_merge_rate` | 1.5 / 3 (fixed) | graphs 0.1-0.2 / 0.25-0.35 |
| `exit_fallibility.max_throttle_error_by_grip_dry/wet` | rises to 0.48 / 0.3 | peaks 0.325 mid-grip, 0.15 at full grip |
| `exit_fallibility.max_throttle_error_by_mass` | 0.25-0.44 | flat 0.4 |
| `traction_control.grip_atc_strength` | 0.68 | 0.53 |
| `allow_to_pass.time_behind_start` | peak 0.73 | peak 0.90 |

Per driver (`ai_driver_config`, same for every driver):

| Key | F1 2020 | F1 2021 |
|---|---|---|
| `blocking.blocking_offset_from_car_behind` | 1.2 (fixed) | speed graph 0.7 at low speed to 0.05 at high speed |
| `blocking.blocking_speed_differential` | 0 | 0.5 |
| `blocking.blocking_threat_time_modifier` | 0 | 0.05 |
| `blocking.blocking_variable_offset_fraction` | 0.8 | 0.75 |
| `offset_variation.offset_limit_at_corner_start` | 0.25 | 0.16 |
| `offset_variation.offset_limit_blend_distance` | 200 | 300 |
| `offset_variation.blend_rate_inside/outside_of_curve` | up to 1.0 | up to 0.55 / 0.85 (slower) |
| `exit_fallibility.throttle_error_qualifying_race` | 0 to 1 over the graph | 0.33 to 0.68 (narrower) |
| `ers_use.*` battery levels | 0.2-0.6 | 0.25-0.67, defend at 2 m/s speed difference |

Reading of these changes **[2021 likely]**: F1 2021's AI blocks later and more softly (much slower merge rates, a
smaller offset at speed, and a new 0.5 speed-difference threshold for blocking), wanders less from the racing line, and has
narrower, more uniform throttle mistakes on exit. That fits the common complaint that F1 2021 AI is "on rails". The
F1 2020 values are a known-good, shipped set to borrow from when making the AI less uniform (for example
`offset_variation` and `exit_fallibility` closer to 2020).

## 6. Placeholder driver ratings in F1 2021

**[2021 confirmed]** Several F1 2021 race drivers ship with placeholder `driver_characteristics` (all six the same):
`yuki_tsunoda` 1.0 on everything (the same as Hamilton or better), and `mick_schumacher` and `nikita_mazepin` 0.5 on
everything. About 20 F2 and F3 drivers are 1.0 and about a dozen others 0.5. F1 2020 had the same 0.5 placeholders, so it
offers no real values to copy.

Because characteristics feed the maps at every slider value (3b), Tsunoda in stock F1 2021 brakes and corners like
the best driver on the grid. `personalities_v2` only nudges these placeholders (for example Tsunoda control 0.961,
Mazepin control 0.44), so **these three should get absolute values based on real form**, not small multipliers of
the placeholder.

## 7. Limits

* F1 2020 is a different build. The F1 2021 code that uses these tables is protected and was not read or touched, so
  every "[2021 likely]" item stays a hypothesis until a test race backs it.
* The F1 2020 exe and databases are not copied into the repo (game files); only scripts, notes and tables are. A private
  archive of what was used (the exe, `gamedatabases.bin`, its decoded dump and the full string table) is kept in the
  project's shared files under `f1_2020/archive/`, so the F1 2020 install itself is no longer needed for this work.
  Not archived: F1 2020's ERP assets (track AI zone markups, AI pace curves) and the encrypted `game.dat`; F1 2021 has
  its own versions of the ERP data, which the mod already uses.
