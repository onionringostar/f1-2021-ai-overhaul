# AI Difficulty slider and the racecraft / personality mod

Status: **plan plus read-only database facts. No difficulty races have been run yet.** The code that turns the slider into
driving behaviour is protected (Denuvo) and is not touched here; everything about how it works is either read straight from
the game database (FACT) or an inference to be checked by the test races (INFERENCE).

## What the database says (FACT, read-only from the original `gamedatabases.bin`)

* `difficulty.slider_to_level_conversion.*` places the named levels on the 0-110 slider:
  very easy 19, easy 39, medium 59, hard 79, expert 89, master 94, legend 100, ultimate 110.
  So the test values 60 / 80 / 100 are about Medium, Hard and Legend.
* `ai.difficulty.driver_data.parameter_maps.driver_parameter_mapping_0..9` are ten maps. Each has four corner values
  (low or high difficulty, crossed with low or high value of one driver characteristic). Stock corners
  (low/low, low/high, high/low, high/high):

  | Factor (characteristic that drives it) | Stock corners | Meaning |
  |---|---|---|
  | follow_speed_factor (aggression) | 1.4, 1.3, 1.05, 1.0 | gap kept when following |
  | alongside_space_factor (aggression) | 1.5, 1.25, 1.15, 1.0 | room given side by side |
  | braking_distance_factor (speed_in) | 3.575, 3.41, 1.25, 1.0 | braking distance scale |
  | corner_curvature_factor (speed_out) | 0.604, 0.67, 0.92, 1.0 | corner speed scale |
  | throttle_on_time (control) | 6.82, 6.6, 0.15, 0.0 | delay before full throttle on exit |
  | throttle_exit_fallibility (control) | 1.0, 0.75, 1.0, 0.75 | exit throttle error |
  | wet_weather_ability, slide_confidence, throttle_confidence (control) | 1 everywhere | flat in stock |
  | brake_off_time (control) | 0 everywhere | unused |

* `difficulty.settings_N.aiStrength` (110 on the hardcore preset, -1 on the others) suggests the slider value is
  passed on as a plain number, not as a named level (INFERENCE).
* `ai.driver_variation.in_race.graphs.*` (68 graphs) are per-driver pace-over-race-distance curves (multiplier around 0.8 to 1.0).
  They are chosen per driver and not tied to the slider in the data.
* Separately, AI car pace curves live in `vehicle_performance.erp` per team **and difficulty tier** (see DRIVER_PERSONALITIES.md).
  The tier choice is protected code.

## What the mod already changes in those maps (FACT, from the preset files)

* `racecraft.txt` (was racecraft_aware_v2.txt): raises the four `alongside_space_factor` corners to 1.30 / 1.22 / 1.08 / 1.55 (all four slider-dependent corners).
* `variety.txt`: lowers the *low characteristic* corners of wet_weather_ability, slide_confidence and throttle_confidence
  (0.94 / 0.90 / 0.92) at both low and high difficulty, so weak drivers are a bit worse at every slider value.
* `personalities_v2.txt`: rewrites 176 `driver_characteristics.*` values (aggression, speed_in, speed_out, control, ...). Those are the
  *inputs* to the maps, so they shift how the slider treats each driver.
* None of these presets change the pace curves, the slider conversion table or any difficulty-tier file.

## What the slider plausibly scales (INFERENCE, to be tested)

H1. The slider blends each map between its low-difficulty and high-difficulty corners, per driver characteristic. Because
   braking distance (3.4-3.6 down to 1.0-1.25) and corner speed (0.60-0.67 up to 0.92-1.0) have the largest spread, **AI lap time
   should fall clearly as the slider rises**, most steeply between 60 and 80, flattening towards 100.
H2. The same blend makes low difficulty AI follow farther back (1.3-1.4 vs 1.0-1.05) and give more room side by side, so
   **low sliders should show fewer AI-AI side-by-side seconds and overtakes per lap** than high ones, mainly through pace and
   following gap rather than through different racecraft rules.
H3. Because the mod's maps and driver characteristics feed the same blend, **the mod's personality spread and its extra room
   should survive at every slider value**; the stock-vs-mod difference at slider 80 (race D4) shows how much of the effect is the mod.
H4. The slider does not enable or disable the mod's per-driver `ai_driver_config` values (they are separate keys); if mod effects
   (e.g. AI-AI contacts, natural mistakes) vanish at one level, that would contradict this.

Not claimed: the exact blend formula, whether 100 is the top of the blend (110 "ultimate" may extrapolate), or how the pace tier
is picked. Those stay unknown unless the races show them.

## The test (finished 2026-12-12; results in `collected_difficulty\`; COLLECT_DATA.bat now runs a different test)

Everything is the same in every race: Bahrain, Grand Prix, same team, start P10, 5 laps, Clear weather, Damage Simulation on, same
assists. Only the AI Difficulty slider changes. The v2 full overhaul is installed (the test started on v2 and stays on it: `racecraft.txt`, `variety.txt`,
`natural_mistakes.txt` and personalities regenerated without the v3 real-form ratings, written to `collected_difficulty\personalities_v2.txt`), the original track files are in place, and the kit restores the original database when it stops.

| Step | Setup | Slider | Races |
|---|---|---|---|
| D1_v2_d060 | v2 full overhaul | 60 | 2 |
| D2_v2_d080 | v2 full overhaul | 80 | 2 |
| D3_v2_d100 | v2 full overhaul | 100 | 2 |
| D4_stock_d080 | original game (control) | 80 | 1 |

About 8-10 minutes per race plus restarts, around 1.5 hours total. Two runs per level because one 5-lap race is noisy; D4 can be
skipped if time is short, but then the mod-vs-slider effects cannot be separated.

The kit asks for the slider value actually set before each race and files the race as `v2_d060` / `v2_d080` / `v2_d100` /
`stock_d080` (the number is what you typed), and stores it in `meta/*.json` as `ai_difficulty_slider`.

### What gets measured

The race logger (now version 4) also records every completed lap time from the telemetry lap packet. It keeps AI laps 2 onwards that
had no pit visit and reports: `ai_lap_median_s`, `ai_lap_best_s`, `ai_driver_median_spread_s` (slowest minus fastest AI driver) and
`ai_driver_median_stdev_s`, plus the player's own median lap for reference. Existing counters (overtakes, AI-AI contacts, side-by-side
seconds, battles, solo damage, penalties, retirements) are unchanged, so levels can be compared on pace and on racecraft.
`compare_runs.py` groups by label and prints them side by side.

### How to read the result

* H1 holds if the AI median lap time drops monotonically 60 > 80 > 100. A gap of more than about 1 s per lap between levels is a
  large effect; under 0.3 s is within race-to-race noise (the two runs per level give a feel for the noise).
* H2 holds if AI-AI side-by-side seconds and overtakes after lap 1 rise with the slider.
* H3 compares v2_d080 against stock_d080 on contacts, side-by-side and pace spread.
* Caveat: AI laps include traffic and the lap-1 shuffle is excluded, but a few cars can still be held up behind the player. Pace spread
  is therefore best read as relative between levels, not as an absolute pace measure.
* The player's feeling is part of the data: the notes file asks which level felt best.

## Offline checks done without the game

* `tools/test_logger_pace.py` feeds synthetic telemetry packets through the logger and checks the lap-time summary, pit-lap
  exclusion and flashback handling.
* `collect_data.py --dry-run` walks the whole campaign without touching the game or database.
* The v2 database build (personalities generated with the v2 biases, then installed list) was reproduced against a copy of the
  original database; the generated personalities file is byte-identical to the old committed `personalities_v2.txt` (re-checked 2026-12-11 after the file clean-up).

## Results (run on the PC 2026-12-10/11, Bahrain, 6 laps logged, v3 overhaul unless stock)

**Data error:** `D3_v2_d100` run 1 was actually run at slider **110**, not 100 (set by accident). Its meta file still says 100. It is
treated here as 110. The `D3` average below uses run 2 only for slider 100.

| Setup (slider) | Races | AI median lap (s) | AI-AI contacts | AI-you contacts | AI-AI overtakes after lap 1 | AI-AI side-by-side s |
|---|---|---|---|---|---|---|
| v3, 60 | 2 | 95.4 (95.4, 95.3) | 0, 0 | 1, 4 | 16, 21 | 141, 89 |
| v3, 80 | 2 | 92.9 (93.1, 92.7) | 0, 1 | 7, 3 | 29, 8 | 123, 114 |
| v3, 100 | 1 (run 2) | 90.3 | 0 | 2 | 25 | 100 |
| v3, 110 (by accident) | 1 (run 1) | 88.8 | 4 | 1 | 18 | 179 |
| stock, 80 (control) | 1 | 93.2 | 1 | 4 | 13 | 161 |

What this says (still small samples, 1-2 races per cell):

* **H1 supported.** AI median lap falls with the slider: about 95.4 s at 60, 92.9 at 80, 90.3 at 100, 88.8 at 110. Roughly 1 s per
  10 slider points at the top end. The spread between AI drivers stays around 3-6 s at every level.
* **Mod vs stock at 80:** AI pace is almost the same (92.9 vs 93.2). So the mod does not change pace; the slider does.
* **H2 partly supported.** AI-AI contacts rise at the top end (4 at 110, 0 at 60-80 on average 0.5), and the AI's overtakes after lap 1
  rise with slider. Side-by-side seconds did not fall clearly with the slider (noisy).
* **Feedback from the user (v3, at 100/110):** a late-braking dive on the inside at speed got no yield from the AI, which kept its line and turned in.

### Fix applied in v4

**Undone in v11:** the game only reads this setting while a car is letting another one by, so it did nothing for dives.

`too_fast_closing_speed_to_yield` (stock 11.176 m/s): above this closing speed the AI holds its line instead of yielding. A dive on the
inside at speed is above it, so the AI turns in. Raised by 1.3x to 14.5 m/s, still inside the 8-15 range in `tools/engine_analysis/ai_key_notes.py`.
**Inference, not tested in game.** It should make the AI give room to fast dives. It may also make the AI give way too easily
when it is the one attacking. The next races must check both.
