# Driver personalities

Status (2026-12-05): v3 built and checked offline (round trip, all names resolve). **Not yet tested in a race.**

## v3 additions (engine findings in docs/ENGINE_AI_REFERENCE.md)
- Confirmed from the code: every AI car reads its own driver's block; a human-driven car uses `default_driver`
  (`driver_1`), which is never changed here.
- **Ratings that drive behaviour.** `personalities.py` now also writes each driver's `driver_characteristics`
  (values 0.3-1.0, from the stock value): `aggression` +0.08 x attack +0.04 x defend (following gap and side-by-side
  room), `control` +0.06 x wet +0.03 x consist (exit throttle delay and error, wet and slide skill), `reaction_speed`
  +0.08 x starts. `speed_in`/`speed_out` (pace) and `mistakes` (direction unknown) are never touched. Many top drivers
  are already at 1.0, so for them only lowering is possible.
- **Wet skill** (`mod/gamedb/variety.txt`): the stock wet, slide and throttle-confidence maps are flat 1.0. Now
  a low-control driver gets 0.94 wet ability, 0.90 slide and 0.92 throttle confidence, a high-control driver keeps 1.0.
  Combined with the new `wet` trait (2021 wet results and reputation, sources 12-13), Verstappen, Hamilton, Norris,
  Russell and Alonso are strongest in the rain; Mazepin, Latifi, Tsunoda and Mick Schumacher weakest.
- **Race-pace shapes** (`variety.txt`): every AI driver draws one of the developers' pace shapes at random each
  race. 3 of the 5 flat shapes leave the race pool and 5 unused shapes join it (late peak, mid-race peak,
  poor start/better end, great start/drop-off, mid-race slump). Random per driver per race, never tied to a lap.
  The pool is global; the game has no per-driver pool.

## What the game has per driver
All in `game_package/gamedatabases/gamedatabases.bin` (format and tool: `tools/gamedb/gamedb.py`).

| Data | Key | Per driver? | Used for |
|---|---|---|---|
| Racecraft behaviour, 70 values | `entrants.drivers.driver_N.ai_driver_config.*` | yes, 120 slots | overtaking, blocking, alongside, ceding, ERS, line variation, exit errors, starts |
| Ratings (experience, racecraft, awareness, pace, focus) | `driver_statistics.driver_statistics.DriverStatisticsHolder_N.Statistic_M.evolution` | yes, 71 drivers | graph of the 0-100 rating over the career years |
| Rating to behaviour mapping | `driver_statistics.driver_statistics.driver_characteristic_overrides.*` | no (global) | racecraft -> aggression and reaction_speed, awareness -> control and mistakes, pace -> speed_in and speed_out |
| Identity | `entrants.drivers.driver_N.*` (`_metadata_` id, car_number, nationality, stat_id...) | yes | |
| AI pace curves | `2021_asset_groups/f1_2021_vehicle_package/ai/<team>/<tier>/vehicle_performance.erp` | **no**, per team and difficulty tier | acceleration, braking, cornering, cruising, throttle |

In the stock file **all 120 drivers have identical `ai_driver_config` values**. Today the only per-driver
differences are the ratings (through the characteristic mapping) and the car. That is why the field feels uniform.

## The personality model
`mod/gamedb/personality_traits.csv` gives every driver in the game six traits from -1 to +1 (0 = stock): the 2021 grid,
other F1 drivers in the database, the legends and the F2 field (v2, 114 drivers). Fictional career drivers get small
fixed traits drawn from their name so the field is not identical.

| Trait | Settings moved (stock value) | Max change at +/-1 |
|---|---|---|
| attack | `overtake.close_range_car_lengths_to_start_overtake` (1.5), `overtake.attacker_close_enough_car_lengths` (3), `overtake.oppertunist_overtake_track_speed_difference` (12), `ers_use.push_to_overtake_battery_level` (0.25), `ers_use.push_to_overtake_speed_differential` (6) | 15-30 % |
| risk | `overtake.braking_zone_abort_overtake_time` (0.5 s), `overtake.close_range_car_lengths_to_continue_overtake` (2) | 20-35 % |
| defend | `blocking.max_blocking_distance` (16), `blocking.max_blocking_distance_at_race_start` (16), `blocking.start_blocking_maximum_time_to_corner` (8 s), `ers_use.push_to_defend_battery_level` (0.3) | 20-30 % |
| consist | `exit_fallibility.throttle_error_practice` and `_qualifying_race` (graphs, scaled), `offset_variation.max_offset` (1.25) | 15-30 % |
| starts | the eight `race_start.*reaction_time*` and `*bad_start*` bounds | 25 % |
| ers | `ers_use.push_to_close_gap_battery_level`, `push_to_build_gap_battery_level` (0.6667) | 20 % |

`tools/gamedb/personalities.py` turns the table into `mod/gamedb/personalities.txt` (all changes are `*=` on the
stock value, every factor clamped to 0.6-1.4 so nobody becomes a caricature). Drivers not in the table stay stock.
Each row cites its sources (numbers below). Examples: Raikkonen gained 46 places at starts in 2021, 20 more than anyone,
so he has the best `starts`; Gasly lost the most places on lap 1 (31), so his `starts` is negative even though his racecraft
is good; Mick Schumacher and Leclerc had the highest crash bills, so their `consist` is lower; Alonso and Ocon had the
lowest, and Alonso's Hungary defence gives him the top `defend`. Edit the CSV and re-run the install bat to change them.

## Organic, not scripted
Nothing in this preset triggers an event. Every value is a tendency or a range that the game samples at random each time:
- launch reaction and bad-start size are drawn between the `race_start` lower and upper bounds every start;
- corner-exit throttle errors are drawn from the `exit_fallibility` graphs every exit;
- the racing line wanders within `offset_variation` every lap;
- attack and risk change *when* a driver commits to a move and how late he gives up on it. A late lunge under braking
  is what produces a lock-up, a missed apex or contact, through the game's normal physics and collision handling.
So the same driver behaves differently from race to race, and incidents come from situations rather than from a script.
Note: the per-track zone files contain the game's own canned lock-up zones (see the zone mod); those are scripted
by the developers and are separate from this preset.

## Honest limits
- The names of the settings tell us what they touch, not exactly how the game uses them. The direction of each
  change is the natural reading of its name; a race test must confirm it.
- Not proven yet that the game reads each slot's own block (the loader reads `driver_N.ai_driver_config` per
  driver according to the code, but this was never visible because all slots were identical).
- Wet skill per driver works through the `control` rating (see v3); there is no separate per-driver wet value, and the
  map formula is in protected code, so the size of the effect needs the race test. Composure under pressure has no
  setting; `consist` approximates it. Changing the awareness rating would also change mistakes, but it changes the UI and career
  ratings too, so v1 leaves ratings alone.
- Error rate: `consist` scales the size of corner-exit throttle errors and line wander; the game's lock-ups and
  spins are driven elsewhere (track zones, car-type `lost_control`/`spinning_out`, awareness rating).
- Pace is untouched: no driver gets faster or slower from this preset.

## Sources
1. Edd Straw's 2021 F1 season driver ratings, The Race: https://the-race.com/formula-1/edd-straws-2021-f1-season-driver-ratings
2. RaceFans, 2021 start and lap-1 statistics: https://www.racefans.net/?p=469635
3. The secrets of Alonso's "second to none" F1 racecraft, The Race: https://the-race.com/formula-1/the-secrets-of-alonsos-second-to-none-f1-racecraft/
4. Driver crash damage costs 2021 (Sky Germany figures), PlanetF1: https://www.planetf1.com/news/driver-crash-damage-costs-2021
5. Alonso explains why race starts have been his strongest point for 20 years, Formula1.com: https://www.formula1.com/en/latest/article/alonso-explains-why-race-starts-have-been-his-strongest-point-for-20-years.601gWqraLfU92PYpK5SDLF
7. Compilation of all crashes and spins in the 2021 season, Sportskeeda: https://sportskeeda.com/f1/news-every-f1-crash-spin-2021-one-place
8. Drivers not racing in 2021 (Magnussen, Grosjean, Hulkenberg, Kvyat, Albon...): general reputation from earlier seasons, no single source; treat as a starting point.
9. Legends: general reputation; background reading: Autosport, F1 driving styles compared: https://www.autosport.com/general/news/formula-1-driving-styles-hamilton-vettel-button-and-more-compared-5105026/5105026/ and The Race on Rosberg's style: https://www.the-race.com/formula-1/nico-rosberg-bullying-f1-driving-style-explained/
10. RaceFans, 2021 F2 season review: https://www.racefans.net/?p=469625
11. Formula Scout, top 10 Formula 2 drivers of 2021: https://formulascout.com/?p=87692
12. Sportskeeda, the 5 best drivers in wet conditions in 2021: https://sportskeeda.com/f1/ranking-5-best-f1-drivers-wet-conditions-2021
13. Formula1.com, Hamilton's best wet-weather drives: https://www.formula1.com/en/latest/article/ranking-hamiltons-best-wet-weather-drives-from-10-to-1.7Ib6rElvGCrMTgcApdnnA5
14. Lap-by-lap 2021 race data (FastF1 export, https://huggingface.co/datasets/SeanKuo2006/F1-Telemetry-Data): places gained or lost on lap 1 against the grid, and lap-time scatter in clean running.
15. Overtake Award 2021, on-track overtakes (Vettel 132, Alonso 128, Raikkonen 127, Stroll 118, Sainz 116, Perez 115, Ricciardo 112, Tsunoda 110): https://en.wikipedia.org/wiki/Overtake_Award
16. RacingNews365, 2021 penalty points (Tsunoda 8, Perez and Verstappen 7, Vettel, Latifi and Mazepin 6; none for Ricciardo, Leclerc, Sainz and Schumacher): https://racingnews365.com/who-scored-the-most-penalty-points-during-the-2021-f1-season
17. Lap-by-lap 2021 positions, lap times and pit stops (Jolpica F1 API, https://api.jolpi.ca/ergast/f1/2021/), analysed by opponent car strength; see OVERHAUL.md, v12.2.
Wet values for legends and drivers outside 2021 are general reputation (Senna, Schumacher, Button strongest; Prost weakest).

## Possible v2 levers
- Ratings: `DriverStatisticsHolder_N.Statistic_M.evolution` graphs (e.g. a lower awareness for an error-prone
  driver) and the global characteristic mapping graphs.
- Per-driver `alongside.*` and `blocking.blocking_offset_from_car_behind` graphs for wheel-to-wheel spacing.
