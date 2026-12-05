# Driver personalities

Status (2026-12-05): data decoded, preset built and checked offline. **Not yet tested in a race.**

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
`mod/gamedb/personality_traits.csv` gives each 2021 driver six traits from -1 to +1 (0 = stock):

| Trait | Settings moved (stock value) | Max change at +/-1 |
|---|---|---|
| attack | `overtake.close_range_car_lengths_to_start_overtake` (1.5), `overtake.attacker_close_enough_car_lengths` (3), `overtake.oppertunist_overtake_track_speed_difference` (12), `ers_use.push_to_overtake_battery_level` (0.25), `ers_use.push_to_overtake_speed_differential` (6) | 15-30 % |
| risk | `overtake.braking_zone_abort_overtake_time` (0.5 s), `overtake.close_range_car_lengths_to_continue_overtake` (2) | 20-35 % |
| defend | `blocking.max_blocking_distance` (16), `blocking.max_blocking_distance_at_race_start` (16), `blocking.start_blocking_maximum_time_to_corner` (8 s), `ers_use.push_to_defend_battery_level` (0.3) | 20-30 % |
| consist | `exit_fallibility.throttle_error_practice` and `_qualifying_race` (graphs, scaled), `offset_variation.max_offset` (1.25) | 15-30 % |
| starts | the eight `race_start.*reaction_time*` and `*bad_start*` bounds | 25 % |
| ers | `ers_use.push_to_close_gap_battery_level`, `push_to_build_gap_battery_level` (0.6667) | 20 % |

`tools/gamedb/personalities.py` turns the table into `mod/gamedb/personalities_v1.txt` (all changes are `*=` on the
stock value, every factor clamped to 0.6-1.4 so nobody becomes a caricature). Drivers not in the table stay stock.
The grid choices are a judgement call from 2021 reputations (Alonso's defending and starts, Ricciardo's late lunges,
Tsunoda's rookie errors, Raikkonen's lap-one gains...); edit the CSV and re-run the install bat to change them.

## Honest limits
- The names of the settings tell us what they touch, not exactly how the game uses them. The direction of each
  change is the natural reading of its name; a race test must confirm it.
- Not proven yet that the game reads each slot's own block (the loader reads `driver_N.ai_driver_config` per
  driver according to the code, but this was never visible because all slots were identical).
- **No per-driver setting exists for wet-weather confidence or composure under pressure.** Wet behaviour is per car
  type (`ai_vehicle_config`, e.g. swerve speed caps) or global. Composure can only be approximated by the
  `consist` trait. Changing the awareness rating would also change mistakes, but it changes the UI and career
  ratings too, so v1 leaves ratings alone.
- Error rate: `consist` scales the size of corner-exit throttle errors and line wander; the game's lock-ups and
  spins are driven elsewhere (track zones, car-type `lost_control`/`spinning_out`, awareness rating).
- Pace is untouched: no driver gets faster or slower from this preset.

## Possible v2 levers
- Ratings: `DriverStatisticsHolder_N.Statistic_M.evolution` graphs (e.g. a lower awareness for an error-prone
  driver) and the global characteristic mapping graphs.
- Per-driver `alongside.*` and `blocking.blocking_offset_from_car_behind` graphs for wheel-to-wheel spacing.
