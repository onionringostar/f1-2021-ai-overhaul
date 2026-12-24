# The AI overhaul (current version: v12.2, 2026-12-24)

There is one overhaul and one set of files. `INSTALL.bat` installs it, `RESTORE.bat` puts the original game files back.
A new version changes the files below in place and updates this page; old versions live only in git history
(v1 and v2 files were removed on 2026-12-11). The recipe is in `tools/overhaul.py`.

Install (game closed): `INSTALL.bat`. Every install starts again from the backed-up stock `gamedatabases.bin`, so
installing twice never stacks. It regenerates `personalities.txt` from `personality_traits.csv` and
`driver_base_ratings.csv`, runs the rules check `tools/gamedb/check_overhaul.py` on the whole build, then installs:

The table and sections 1 to 4 describe v3; each later version has its own section below, and v11 corrects a few earlier claims.

| File (`mod/gamedb/`) | What | Changed in v3 |
|---|---|---|
| `racecraft.txt` | awareness, room when defending and alongside | no (same as v2) |
| `personalities.txt` | per-driver traits (traits table, risk -0.2, defend +0.3) | real-form ratings for 3 drivers |
| `variety.txt` | wet/slide spread by control, more race-pace shapes | no |
| `natural_mistakes.txt` | scripted spin-outs off, pressure lock-ups up by track | no |
| `organic.txt` | bigger in-race swings, line variety, exit slides | new |
| `tyres_pit_damage.txt` | AI tyre wear, per-driver pit strategy, wing-damage response, off-line grip | new in v10 |

v3 against v2: 314 values (sha256 of the stock-built v3 database `3200e188...e867`; v2 `c6cd1893...9610`).

## 1. Placeholder drivers get real-form ratings

Stock F1 2021 gives Yuki Tsunoda 1.0 on all six `driver_characteristics` (rated like the best driver on the grid) and
Mick Schumacher and Nikita Mazepin 0.5 on all six. These ratings feed the difficulty maps at every slider value
(following gap, room alongside, braking point, corner speed, throttle timing, exit errors), so in stock Tsunoda
brakes and corners like Hamilton. v2 could only nudge the placeholder.

`mod/gamedb/driver_base_ratings.csv` sets absolute values next to comparable drivers' stock ratings, then the
personality traits are added on top as for everyone else (`personalities.py --base`):

| Driver | aggression | control | mistakes | reaction | speed_in | speed_out | stock |
|---|---|---|---|---|---|---|---|
| yuki_tsunoda | 0.874 | 0.661 | 0.55 | 0.75 | 0.76 | 0.75 | all 1.0 |
| mick_schumacher | 0.65 | 0.65 | 0.60 | 0.70 | 0.62 | 0.66 | all 0.5 |
| nikita_mazepin | 0.708 | 0.46 | 0.40 | 0.576 | 0.50 | 0.55 | all 0.5 |

For comparison (stock): Gasly 0.85/0.77/0.70/0.65/0.87/0.82, Latifi 0.70/0.60/0.70/0.70/0.57/0.67,
Stroll 0.50/0.62/0.60/0.60/0.55/0.70. Tsunoda is now quick but behind Gasly, brave, and the least tidy of the
AlphaTauri pair; Mick is clearly quicker and steadier than Mazepin; Mazepin is the slowest and least in control,
with aggressive, unpredictable defending. All other drivers are exactly as in v2.

## 2. Organic variety (organic.txt)

Three values that F1 2021 narrowed compared with F1 2020, moved back toward F1 2020's shipped values. Each one only
widens a random spread the game already rolls; none is tied to a lap or an event.

1. **In-race lap-time variation, 2.0 s on every track** (stock 2021: 1.0 Austria to 1.9 Abu Dhabi on 18 tracks;
   F1 2020: 2.0 everywhere). Each AI car's race-pace shape times this value moves its target lap time, and the game
   turns that into a new difficulty ratio for that car alone, live. A car in a bad spell is slower and also races
   more cautiously; a car in a good spell closes in and attacks. Largest swing is about 0.4 s a lap.
2. **Line variety into corners** (per driver, live reader `0x14023A8CF`): `offset_limit_at_corner_start` 0.16 -> 0.22 m
   and `offset_limit_blend_distance` 300 -> 250 m (F1 2020: 0.25 / 200). Cars reach corners on slightly different
   lines, so side-by-side moments and switchbacks start on their own. The human-car slot is left stock.
3. **Corner-exit throttle errors at high grip** (per car type, live reader `0x140217610`): the dry graph's
   high-grip end 0.275/0.175/0.15 -> 0.30/0.25/0.22 (F1 2020 reaches 0.36-0.48). Who slides is still decided per
   driver by the control rating and the consistency trait; the size of each error is a random roll.

Considered and left out: F1 2020's `blocking_offset_from_car_behind` (fixed 1.2 vs 2021's speed graph) and the 2020
blocking merge rates. 2021 has no confirmed reader for the merge rates, and the blocking offset changes how defenders
place the car on straights, which the v2 tests flagged as already weak; it needs its own test.

## 3. Checks done (no game launched)

* Built from the backed-up stock database (sha256 `f14e5178...`, build 1.18.874931); stock round trip byte identical.
* v3 build re-reads byte identical (`gamedb.py verify`).
* `check_overhaul.py`: OK for v2 and v3 (nothing scripted or lap-gated raised, human slot untouched, all ratings in
  0..1, grid ratings still spread, no accidental big jumps, lap-time variations 0.5-3 s).
* `test_gamedb.py`: OK, including the new rule that a value set to its own stock number keeps the stock text.
* v2's build is unchanged by the tool changes (same sha256 as before).

## 4. What to look for in test races

Compare with v2 on the same track and slider: lap-time spread between AI cars over the race (logger), how often AI
cars run side by side into corners, number of solo exit slides and the incidents they cause, and where Tsunoda,
Mick Schumacher and Mazepin finish relative to their team-mates.

## v5 (25% races, incidents, no corner cutting)
- `runoff_extent_peak_attraction` 0.2 -> 0.3 (reverted in v10.1: equal to `track_extent_peak_attraction` it crashed the game).
- Pressure lock-ups x1.35 and unforced ones x0.8 (short races have few braking duels). Contact only comes from physics after a lock-up.
- Faults/Failures `MinimumLapCount` 10 -> 2 (a 25% race is often 10-15 laps) and per-race retirements 0-1 (stock 2-3). **Wrong, corrected in v11:** the gate is a minimum race length, not a first lap, and 0-1 rounds down to none at 25%.

## v6 (researched zones, opportunists)
- **Track zones:** INSTALL.bat now also installs the researched passing/defending zones (`mod/zones_balanced`, rules in `tools/balanced_rules.json`) on Monza (Roggia, Ascari), Montreal (final chicane, T1), Suzuka (T1), Shanghai (T1-T3), Monaco (nouvelle chicane) and Abu Dhabi (hairpin). Other tracks keep their stock zones, which don't ban passing at real spots. RESTORE.bat puts the original track files back.
- **Wet and slide skill per driver:** already in place since v3 (driver `control` and `wet` traits feed the wet/slide/throttle-confidence maps); unchanged.
- **Opportunist after a mistake:** the window to pounce when the car ahead runs wide or locks up (`oppertunist_overtake_time`, stock 0.3 s) now scales with each driver's `attack` trait (about 0.15 s for cautious drivers up to 0.45 s for aggressive ones), on top of the existing speed-advantage spread. Engine limit: the game decides what counts as a mistake; we only change how quickly each driver reacts.

## v7 (traffic, traction, honest limits)
Changed: AI gives way to faster cars earlier (lapped cars, and the player on a flying lap: `allow_to_pass_gap` x1.25, `time_behind_end` x1.3, look-ahead x1.25, `flying_lap_yield_to_human_track_speed_diff` 12 -> 8); AI traction control 10% weaker (`grip_atc_strength`, `throttle_fallibility_scalar` x0.9, slip ratio x1.04); launches 20% more varied.

Already covered by earlier versions: overtake start distance / abort time / early defending (per-driver attack, risk, defend traits), lap-1 caution (safe distance at race start, lap-1 lock-up odds), kerb and line variety (consist trait, offset_variation), wet and slide skill (control and wet traits).

Not reachable (no key in the database; the logic is in protected code): switching attacking off in practice and qualifying, dirty air and slipstream strength (physics in the team .vtf files, not edited), pit strategy and safety-car restart variety (`strategy.config` only drives the player's engineer advice), true AI "wet pace".

"No cheating AI": AI pace comes from a target lap time set by the difficulty slider (see F1_2020_FINDINGS.md). At slider 100 or below the AI weight ratio is exactly 1.0 on every track, so there is no weight bonus; above 100 the AI gets lighter (3-6%). No rubber-band or catch-up key exists among the ~720 AI and difficulty keys searched. Keep the slider at 100 or below. Whether AI ERS is unlimited is decided in code and can't be checked or changed.

## v8 (contact fixes, review-doc personality and zone edits)
**Driving, from player feedback (all in `mod/gamedb/racecraft.txt` section 7 and `natural_mistakes.txt`):**
- *AI hits you from behind when you are slow in a corner:* gap to a slower car ahead raised (it depends on the closing speed, see v11) (`minimum_follow_buffer_distance` 0.5 -> 0.8 m, `maximum` 10 -> 12 m, speed term 0.05 -> 0.065). The AI's follow logic brakes earlier for a bigger gap. Engine limit: there is no separate "much slower car ahead" key.
- *AI turns in on your dive:* other cars' space counts as a wall sooner (`do_not_cross_avoidance_level` 0.99 -> 0.97), more room kept for a wide exit when alongside (`steering_understeer_offset` 0.3 -> 0.4), and the keep-station limit starts earlier. (v4's `too_fast_closing_speed_to_yield` does not affect this, see v11.)
- *AI forced off line brakes perfectly:* no key exists for off-line or dirty-track braking; tyre grip there is the game's physics and the AI's brake point ignores it. Levers used: pressure lock-up range x1.5 (was x1.3) so a car braking close to a rival is in the lock-up window more often, and `lost_control.angle` 0.4 -> 0.36 so a slide is given up sooner. Lock-ups stay random rolls; nothing is scripted.

**Personalities (review docs):** Alonso defend 0.8 and starts 0.7, Raikkonen starts 0.7, Gasly starts -0.3, Russell wet 0.35, Ricciardo risk 0.35, Stroll starts 0.45, Leclerc consist 0.0, Schumacher consist -0.2, Mazepin consist -0.6 and wet -0.3. The CSV has a new `population` column (f1_2021, f1_2021_standin, historical, f2_2021, synthetic). Other review suggestions (Norris wet, Sainz starts, Tsunoda) were left for in-game testing, as the reviews advised.

**Track research (`data/track_spots.tsv`, rebuilt tables):** Bahrain T8 is a downhill left-hander, Jeddah T13 a banked left-hander, Jeddah T22 note clarifies T22 loss of control and T23 impact; ratings Hungaroring T4 overtake 2, Zandvoort T1 overtake 2, Zandvoort T3 incident 2, Monaco T1 overtake 1, Singapore T7 overtake 2. Coordinates untouched. Abu Dhabi and Melbourne keep their game layouts. Mexico/Catalunya DRS flags and Hungary T6 numbering were checked in v10 (see the v10 section). None of these rating changes alters an installed zone file (the installed zone set only covers Monza, Montreal, Suzuka, Shanghai, Monaco chicane, Abu Dhabi).

## v9 (researched zones on all 24 tracks)
**Corrected in v12.1:** the `Pressure` zones described here banned passing instead of encouraging it. They are gone.

**Corrected in v11:** the build skipped the eight tracks that have no stock `ai_override` zone (Imola, Jeddah, Paul Ricard, Portimao, Sochi, Spa, Austin, Zandvoort), so v9 to v10.1 changed 16 tracks.

INSTALL.bat now builds and installs zone files for every track (it used to do six). I checked every stock `ai_override` zone on all 24 tracks against the research table: the only places where stock bans real passing or defending are the six already handled in `tools/balanced_rules.json` (Monza, Montreal, Suzuka, Shanghai, Monaco, Abu Dhabi), so no other stock bans needed lifting. What the other 18 tracks (and the six) get instead, from `data/track_zones.csv`, which holds the review-doc fixes (Hungaroring T4, Zandvoort T1/T3, Monaco T1, Singapore T7):
- **Main passing spots** (overtake weight 3, 24 spots such as Bahrain T1/T4, Imola Tamburello, Baku T1/T3, Spa Les Combes, Silverstone Brooklands/Stowe): a new zone over the braking area with overtake = `Pressure`, block left at `Default` (removed in v12.1).
- **Walled or blind no-pass sections** (overtake 0, incident 2+, up to 0.1 of a lap, not low confidence: Melbourne T11, Monaco Piscine, Singapore T10, Spa Pouhon, Suzuka Degner, Baku Castle remainder): block and overtake = `Disable`.
Game geometry is not changed; positions come from the game's own braking and corner zones. If a track fails to load, run `RESTORE.bat`. Each install rebuilds the zone files from the original game files, so old built files never linger.

## v10.1 (crash fix)
`runoff_extent_peak_attraction` is back to the stock 0.2. At 0.3 it equalled `track_extent_peak_attraction`; the game merges those curves and, when rounding leaves them a hair apart, recurses until the stack overflows (exe RVA 0x1f9780; seen as a crash in F1_2021_dx12.exe or in the NVIDIA driver). Keep it below 0.3.

## v10 (tyres, pit strategy, damage response, grip; findings on what cannot be changed)
New file `mod/gamedb/tyres_pit_damage.txt` (90 values, all in the game database, nothing scripted). All effects are untested in the game.

**What changed**
- `tyres.tyre_wear_scales.ai_wear_modifier` exists in F1 2021 (stock 1.2, so AI tyres already wear 20% faster than the player's). Now 1.3. In F1 2020's code the value is read once per session into every car's tyre data (`0x140D7C39D`), the same key as in 2021. It scales all AI cars the same, so it moves stop windows earlier; it does not make strategies differ by itself.
- Per-driver pit keys (`driver_strategy.*`). The veterans (Hamilton, Alonso, Vettel, Perez, Raikkonen and so on) already have authored values, but the 2021 newcomers still had the game's placeholders: 0.7 / 7 s and a safety-car pit wear window with min = max = 0.25, so they all wanted the same stop under a safety car. Eleven drivers (Leclerc, Sainz, Norris, Gasly, Tsunoda, Ocon, Stroll, Russell, Latifi, Schumacher, Mazepin) now have their own values: front-runners keep the optimal plan (chance about 0.8), backmarkers gamble more (0.6 to 0.66, alternatives up to 14 s slower allowed), and each has a distinct safety-car pit window. The key meanings are read from their names (chance to keep the fastest plan, time limit for an alternative plan, tyre wear window for a safety-car stop); the code that reads them was not traced, so check stop counts and timing in AI-only races.
- Damage: contacts already cause damage in the game (AI-only logs show +30 to +200). The wing and suspension damage scales in the car physics files are identical to F1 2020's, which is why they were left alone. What was changed is the AI's response to a damaged wing: how much corner speed it loses, how much earlier it brakes and how wide its lines get, x1.35 on the 15 F1 2021 car records (stock 0.1875 / 0.125 / 0.125). Puncture values untouched. F1 2021 detaches wings less readily than 2020 (`ChassisDamageMultiple` 0.3 vs 0.8, `FullDetachScale` 0.5 vs 0.99, `SideDetachScale` 1 vs 0.5); the direction of each value is not known, so they are not edited blind.
- Off-line grip: `time_of_day.marbles_grip` -0.02 -> -0.04. The game has one grip model for all cars (session grip plus a rubbering ramp plus marbles off the line); the AI has no off-line-grip input for its braking points. The AI does read grip in its throttle-error and traction graphs, so a slipperier off line also raises its exit errors there. It applies to the player too.

**What the F1 2020 exe shows about the missing levers**
- *Rubber-banding:* none. Neither game has a key that changes AI pace by the gap to the player or the leader. The only distance-based difficulty is story-mode event modifiers (`EventModifierDistanceBasedAIDifficulty`, `...Mass`), which the grand prix mode never loads. The tow behind the player (`drafting_a_human.draft_max_correction` 0.095) is slipstream, not catch-up. The safety car tether has `adjust_ai_difficulty` but its adjustment value is 0.
- *Dirty or off-line grip for AI braking:* no. The marbles term is the only handle (above).
- *Safety car restarts:* the keys are deployment rules, follow gaps and park distances; none of them changes how the AI behaves at a restart. Stock safety-car pit wear windows differ per driver and were re-spread for the 11 drivers above.
- The 2020 and 2021 AI racecraft keys are largely the same (2020 lacks some heat-vision buffer keys), so `data/f1_2020/key_readers_2020.csv` is a good guide to 2021 readers but not proof.

**AI pace tables (`vehicle_performance.erp`)** The five files per team and level (`.acpd` acceleration, `.brpd` braking, `.copd` cornering, `.crpd` cruising, `.thpd` throttle) are a serialised object graph (`!pkg` header, `!idi` objects, `!ili` offset lists) whose data region is plain float32 (offsets from the header word at +0x0C): cornering and cruising hold speed axes (13 to 61 m/s) and per-speed rows. Every team at every one of the four levels has its own data and a slightly different length, so the tables are per-team tuning and could be edited in place if the length is kept. What is not known is which row means what and which level a car is given (that index is set by code we cannot read), so pace is not touched. The slider already sets pace and the user wants no alien AI.

**Zone flags (`data/track_zones.csv`)** `after_drs_zone` is now also true when a game DRS zone ends inside the spot's window: Mexico T1 (DRS ends at 0.27, window 0.23-0.2865), Catalunya T10 (0.74, window 0.70-0.7625), plus Shanghai T1 and T14, which were also missed. The flag is descriptive only; no installed zone depends on it. The game's track data has no corner numbers, only lap-fraction zones: Hungaroring's chicane is two gear zones (0.50-0.55 and 0.554-0.596), about 0.55 of a lap in, which is where real T6-T7 sits, so the T6 label stands.

## v11 (audit fixes: failures, pulling out, skipped tracks, installer)
Goal set by the user: realism first, above all spatial awareness and competitive racing. The number of passes is not a target. Failures are random or come from damage, and several can happen in one race. "Read in code" below means the F1 2020 exe, which has the same keys and no protection; F1 2021 is assumed to work the same way.

**Mechanical failures** (`natural_mistakes.txt` section 5)
- Read in code: at the start of a session the game draws the number of failures between minimum and maximum, each first multiplied by `RaceLengthPercentages` and rounded, then gives each one a random car (weighted by engine and gearbox wear) and a random lap. `MinimumLapCount` is the shortest race that can have them. It is not a first lap: both failures in the stock AI-only test races were on lap 7 of 14-15.
- So v5's "0 to 1 per race" became 0 at 25% length (1 x 0.4 rounds to 0). There were no mechanical retirements at all in 25% races from v5 to v10.1.
- Now minimum 0 and maximum 3 on every track, and the 25% factor is 0.6: 0, 1 or 2 at 25% and 50%, 0 to 3 at full length. Stock forces 1 or 2 on many tracks at full length; nothing is forced any more. `MinimumLapCount` is back to stock (10).
- `PlayerSelectChanceMultiplier` 2 -> 1: by its name the player's car was twice as likely to be picked.
- Mild faults: the per-track counts exist under `Faults.Engine` (power loss of 2 to 10 s) and `Faults.Tyre` (puncture), names found in this version. Stock has exactly one tyre fault per race on most tracks; now 0 to 2 (0 or 1 at 25%). Monaco and Singapore have none in stock and keep it that way.
- Damage: retirements from contact are the game's own physics. The mod does not add or script any.

**Spatial awareness** (`racecraft.txt`)
- `pull_out_avoidance_level` 0.55 -> 0.45 (stock 0.5). Read in code: a neighbour's space blocks the pull-out when its heat is at or above this level, so lower is more careful. v2 to v10.1 had moved it the wrong way.
- `too_fast_closing_speed_to_yield` back to stock. Read in code: it is only used while a car is letting another by, so v4's change did nothing for a dive in a fight. v8's levers (`do_not_cross_avoidance_level`, understeer offset, side room) are the ones that act there.
- The v8 follow gap stays. Read in code: gap = clamp(share x closing speed, minimum, maximum). Cars at equal speed only see the 0.8 m minimum, so it acts when closing on a slower car and does not hold back slipstreaming.

**Lap 1**
- Almost all contact between AI cars in the modded test races was on lap 1, so the lap-1 lock-up odds are halved (extra over stock) and launch traction spread is back to stock. Later laps are unchanged.

**Track zones:** `build_zones.py` now writes a new zone itself instead of copying a stock one, so Imola, Jeddah, Paul Ricard, Portimao, Sochi, Spa and Austin get their researched zones too. Zandvoort has no spot that meets the rules and stays stock.

**Installer and restore**
- A new version in a new folder now works: install and restore find the earlier copy (or ask for it), put its saved originals back, checked by checksum, and go on from there.
- Track files that already hold this mod's zones are never saved as originals (`tools/stock_tracks.tsv` holds the known checksums).
- The rules check also runs on the first install, and has two new rules: no `*_peak_attraction` value may land on another one (the v5 to v10 crash), and failures must stay random at 25%.
- If only the track zones fail, the installer says so and puts the original track files back.

**Test tools:** `COLLECT_DATA.bat` compares the original game with the overhaul at 25% length. The logger counts passes that are not just pit-stop position changes (`overtakes_real_AI_AI`) and lap-1 contact separately.

Not raced yet. Database build: 3991 values, sha256 `bc064645...5e8d`.

## v12 (everything checked against real data)
Every track spot, driver trait and failure number was compared with outside data. Nothing here has been raced yet.

**Track positions.** Measured corner positions for all 24 layouts (F1 car positioning data, 2018-2021) were lined up with the game's own corner zones. Most spots were right. These were on the wrong corner or had the wrong description:
- Silverstone Copse (was on Woodcote) and Becketts (was on Copse); Spa Eau Rouge (was on the straight before it); Suzuka 130R; Jeddah T13 and T22; Zandvoort's final corner (was on T13); Monaco Mirabeau, hairpin and Rascasse (each one corner early); Singapore T10 (was on T8-T9).
- Bahrain T8 and T13 are right-handers. v8 had "corrected" T8 to a left-hander, which was wrong.
- Abu Dhabi: the game has the pre-2021 layout with 21 corners, but the research described the new one. The main spot is the T8-T9 chicane.
- Imola 2021: Latifi's crash was at Variante Alta after running wide at Acque Minerali.

**What that changes in the game's zones**
- New no-pass sections: Jeddah T22, Spa Blanchimont, Monaco Swimming Pool exit. Singapore's moves from T8-T9 to T10.
- Pressure removed where real passing is rare: Imola Tamburello (about 9 on-track position changes a race), Melbourne T3 on the old layout (5), Abu Dhabi T11 (16 for the whole track; T8 keeps it). AI can still pass there normally.
- Pressure added at Zandvoort Tarzan (21 a race, more than Hungary or Barcelona). Zandvoort gets a zone for the first time; Imola has no spot that qualifies any more and keeps its stock file. 41 zones in total (v11: 40), checked with the zone builder on the stock zone positions.

**Lap 1.** First-lap lock-up odds now follow real lap-1 retirements per circuit (2010-2023). Hungaroring went from the highest to near the lowest: its 2021 pile-up is the exception, not the rule. Sochi, Spa, Suzuka and Silverstone are highest. The average over all tracks is about the same (2.31 to 2.27 times stock).

**Drivers** (16 changed). Vettel made the most overtakes of 2021 (132) but had almost no attack trait: 0.1 to 0.4. Raikkonen (127) goes from -0.1 to 0.2, Sainz and Stroll to 0.3. Lap-1 data: Leclerc, Perez and Vettel start better than the mod had them, Alonso and Norris less well. Leclerc's race laps were the steadiest on the grid, so his consistency goes up; Schumacher's scatter was second worst, so his goes down. Ricciardo and Leclerc had no penalty points, so slightly less risk.

**Failures.** 2021 had about one mechanical retirement a race (roughly 1.9 a race over 2018-2022), with up to four in one race. v11's random 0 to 3 at full length (1.5 on average) and 0 to 2 at 25% fits that, so the counts stay. `GearboxChance` 0.5 -> 0.25: gearboxes are about one in five of real engine and gearbox failures. What the key does is read from its name.

**Rejected.** One public corner list (an npm package) was dropped because it gave Bahrain 20 corners. Penalty points and overtakes also depend on the car and grid position, so traits only moved part of the way.

## v12.1 (passing zones fixed)
**What was wrong.** v9 to v12 put a zone with overtake = `Pressure` on every track's main passing spots, expecting harder attacks. The game does not know that word. Read in F1 2021's own code (the zone reader at `0x141E7C3B0`, and a second copy at `0x141E82430`; F1 2020 has the same code): for `overtake` and `blue_flag`, only `Default`, `No` and `Yes` mean allowed, and any other text means not allowed. So `Pressure` did exactly what `Disable` does: it banned passing in 30 zones on 20 tracks, at almost every main passing spot (Imola, Melbourne, Monaco and Singapore had none). For `block` the known words are `Default`, `Left`, `Right`, `Disable` and `No`; anything else makes the game drop the zone.

**What changed.**
- The `Pressure` zones are gone. A spot without a zone allows passing, as in the original game. No zone value makes the AI attack harder; that is what the racecraft and personality settings are for.
- The `pressure` preset is removed from `build_zones.py` (its one whole-lap zone was dropped by the game, because `Pressure` is not a `block` value).
- Kept: the no-pass sections (walls, blind corners) and the lifted stock bans in `tools/balanced_rules.json`.
- `build_zones.py` now checks every file it builds and stops if a value is one the game does not know, or if passing is banned anywhere the research does not call a no-pass section. `tools/test_build_zones.py` tests that check.

**Checked.** Built all 24 tracks from the saved original files: no unknown values, and the only passing bans added are 11 zones on no-pass sections (Baku castle, Jeddah T22, Melbourne T11, Monaco Swimming Pool, Singapore T10, Pouhon, Blanchimont, Degner). Everything else is allowed or is the original game's own ban. Monza's Ascari keeps its ban inside the chicane, after the braking zone.

Test results from v9 to v12 say nothing useful about passing. The database part of the mod is the same as v12.

## v12.2 (attack and defence checked against who was passed)
Raw overtake totals reward starting low and passing slower cars. All 22 races of 2021 were re-checked lap by lap (source 17): every change of order that was not a pit stop, lap 1 or a safety car lap, split by how strong the other car was (Mercedes and Red Bull; McLaren and Ferrari; Alpine, AlphaTauri and Aston Martin; Williams, Alfa Romeo and Haas). Passes on a car that had just lost a lot of time were set aside. The main measure: when a driver ended a lap within 1.2 s of a car from another team, how often they got past on the next lap, against the field average for the same strength of opponent (1.0 = average). Defence is measured the same way from the other side.

- Vettel: 35 such passes, 22 of them on weaker cars, 4 on stronger ones; 0.77 on the main measure. Attack 0.4 -> 0.1.
- Ricciardo 0.72 (attack 0.7 -> 0.35, defend up, 2.24), Stroll 0.93 (0.3 -> 0.15), Ocon 0.80 (0.1 -> 0.0, defend 0.7 -> 0.6), Tsunoda 0.90 (0.4 -> 0.25), Perez 0.97 (0.5 -> 0.35).
- Norris 1.74 and Gasly 1.46: attack and defend up. Raikkonen 1.32: attack and defend up a little. Giovinazzi 1.30: attack 0.0 -> 0.1.
- Smaller trims: Verstappen attack 0.9 -> 0.8, Alonso 0.6 -> 0.5, Leclerc 0.6 -> 0.5 (defend 0.3 -> 0.2), Sainz defend 0.2 -> 0.1.
- Unchanged: Hamilton, Bottas, Russell, Latifi, Mick Schumacher, Mazepin. The slowest cars have too few chances to judge, and Haas was far slower than the other two cars in its group.

Limits: car speed still differs inside a group, and tyres and strategy are not separated out, so traits moved only part of the way. Not raced.
