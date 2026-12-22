# Track research: where real F1 passes, contact and mistakes happen

This is the research behind the next zone preset. For each of the 24 tracks in F1 2021 it lists the real overtaking spots, how the passes are made, where contact and accidents happen and why, and how risky lap 1 and wet running are there. Every spot is tied to a position on the lap in the same units the game's own zone file uses, so the zone presets can read it directly.

- Machine-readable table: `data/track_zones.csv` and `data/track_zones.json` (one row per spot).
- Hand-edited source: `data/track_spots.tsv`. Rebuild with `python tools/build_track_table.py`.
- Game positions: `data/stock_track_anchors.json`, read from the untouched track files (DRS zones, the game's own heavy-braking "lock-up" zones, suggested-gear corner zones, stock AI override zones). Nothing was installed or changed in the game.

## 1. What real races tell us (all tracks)

**Most passes happen in a few braking zones.** About 27 proper overtakes per race in 2021 (599 across the season, [Pirelli via Motorsport.com](https://www.motorsport.com/f1/news/pirelli-reveals-30-increase-in-f1-overtakes-from-2021-to-2022/10403864/)). Almost all of them happen at the end of a DRS or slipstream straight into a slow corner. Each track has one or two main spots (weight 3 in the table) and a handful of occasional ones. Fast corners, blind sections and walled sections see almost no real passes.

**How a pass is made:**
- **Late braking at the end of a DRS or slipstream straight.** The attacker pulls out of the tow, gets alongside and brakes later on the inside. This is the large majority of passes (Bahrain T1, Monza T1, Baku T1, Shanghai T14, Montreal final chicane).
- **Switchback.** The defender covers the inside, the attacker goes round the outside or cuts back under on the exit and wins the next corner (Bahrain T1 to T2-T3, Austria T3 to T4, Hungaroring T1 to T2, Abu Dhabi T8 to T11 on the old layout the game uses).
- **Outside line.** Only works where the corner is wide and has run-off (Bahrain T4, Jeddah T1, Suzuka T1, Zandvoort Tarzan, 130R in 2005). The outside car is the one that usually ends up off the track.
- **Exit and slipstream through flat corners.** A better exit from the corner before a straight is what really makes the pass (Hungaroring final corner, Brazil Juncao, Silverstone Club).

**Where contact happens, and why:**
- **Lap 1 and restarts, first two corners.** In a study of 117 first-lap incidents, 63% happened in the first two corners and about 36% at corner 1 alone; almost none happened after corner 10 ([Dartmouth sports analytics](https://sites.dartmouth.edu/sportsanalytics/2024/01/30/lights-out-and-away-we-go-how-race-factors-and-track-conditions-impact-first-lap-incidents-in-formula-1)). The longer the run to T1 (Mexico, Sochi, Baku), the more cars arrive side by side. Restarts behave the same way, with cold tyres and brakes added (Jeddah 2021, Imola 2021, Baku 2021).
- **Lock-ups when attacking or defending.** A driver brakes later than normal, locks a front wheel and either runs wide (handing the place over, Alonso into Hungaroring T1 in 2021) or hits the car in front (Bottas and Stroll into Hungaroring T1 in 2021, Hulkenberg into La Source in 2018).
- **Squeezing the outside car.** The inside car runs wide on exit and takes the outside car with it (Monza Roggia 2021, Interlagos T4 2021, Austria T4 2021). This is the most common cause of two-car contact in the middle of a race.
- **Moving under braking and late defensive moves.** The defender moves at the last moment, the attacker has nowhere to go (Baku 2018 team-mate crash into T1, Jeddah T27 2021).
- **Running across the track on the exit of a corner on lap 1**, not seeing a car alongside (Grosjean, Bahrain 2020).
- **Rejoining after going off** (Monza T5 2021, Montreal T3-T4 2019).
- **Merging out of the pit lane** into a car on track (Monza T1-T2 2021).
- **Kerbs and walls.** Street and semi-street tracks punish small errors on kerbs next to walls (Monaco Piscine, Montreal Wall of Champions, Baku castle, Jeddah T22). These mistakes are single-car and do not need another car nearby.
- **Wet and drying tracks.** Rain is over-represented in lap-1 incidents (Dartmouth). Specific places hold water (Interlagos Curva do Sol, Imola Tamburello grass and Acque Minerali, Spa Eau Rouge and Pouhon). Mixed conditions cause offs for drivers on the wrong tyre (Sochi 2021).
- **Backmarkers and blue flags** (Mazepin and Perez, Portimao 2021).

**When drivers take risks or make mistakes:**
- **Lap 1 and restarts**: the most places are available, everyone is close together, tyres and brakes are cold.
- **A faster car stuck behind for several laps**: frustration and tyre advantage push the attacker to try a move further from the ideal spot (Hamilton behind Alonso, Hungary 2021: 12 laps, then the defender cracks).
- **Big tyre-age difference late in a race**: fresher tyres make late-braking moves possible (Verstappen into the Mistral chicane, France 2021).
- **Last laps and championship pressure**: drivers accept contact (Abu Dhabi 2021 T5, Austria 2019 T3).
- **Defending hard for many laps**: the defender's tyres overheat and the lock-up or run-wide follows.
- **Tiredness late in long, hot races** (Singapore, walls everywhere).
- **Qualifying-style laps** (fastest-lap attempts) cause track-limit errors (Verstappen at Portimao T14, 2021).

## 2. What this means for the mod (honest version)

The game gives us one per-track lever: zones on the lap that set AI `block` and `overtake` to `Default`, `Disable`, `Pressure` or `Both` (plus blue flags). It also has its own heavy-braking zones where a scripted lock-up can play. The table maps each real spot to those zones:

- `suggested_overtake = Pressure` only at each track's top passing spots (weight 3). `Default` at regular and occasional spots. What `Pressure` does exactly is not documented; F1 22's "Improved AI" uses it to make the AI attack and defend harder, so it should be tested before relying on it.
- `suggested_block = Default` around every real passing spot, so the AI defends where real drivers defend. `defend_window_start` marks roughly where a real driver makes their one defensive move (about 0.03 of a lap before braking).
- `Disable` only for blind, walled or flat-out sections where real drivers essentially never attack or weave (Jeddah esses, Jeddah T22, Baku castle, Monaco Piscine, Pouhon, Blanchimont and similar). This matches what the game already does at Baku's castle and Monaco's tunnel.
- Nothing in the table makes an incident happen at a place or lap. Contact should come from cars being side by side in the right places (lap-1 funnels, long DRS straights) and from the racecraft and personality settings (braking errors under pressure, exit mistakes). `incident_weight`, `lap1_risk` and `wet_risk` are there so a preset can loosen the AI where real cars do touch, never to script a crash. This follows the project rule that mistakes must emerge naturally.
- The game's own scripted lock-up zones line up with the main braking zones on every track (that is what the `L` anchors are). They are a sign of where the game expects mistakes; the researched weights tell us which of them really matter.

Limits: the game cannot know if it is a restart, how old the tyres are or how long a driver has been stuck behind, so the "when" findings above can only be approximated through global and per-driver racecraft settings, not through the track zones. Position confidence is `high` where a researched corner sits on one of the game's own braking zones in the right order, `med` where the corner order agrees, and `low` where the position is estimated. In v12 every spot was checked against measured corner positions (2018-2021 F1 positioning data, source `mv_corners`), which moved eleven spots that sat on the wrong corner, including Copse, Eau Rouge, 130R, Jeddah T22 and Monaco's hairpin. Weights for how easy a track is to pass on were checked against lap-by-lap positions from 2017-2021 (source `pass_rate`).

## 3. Reading the table

| Column | Meaning |
|---|---|
| start, end | Lap fraction from the start line, game units. A zone that crosses the line has start > end. |
| overtake_weight | 0 none, 1 occasional, 2 regular, 3 a main pass spot |
| incident_weight | 0 none, 1 occasional, 2 regular, 3 a known crash spot |
| lap1_risk, wet_risk | Extra risk on lap 1 and restarts, and in rain or on a drying track (0-3) |
| pass_styles | late_brake, drs, slipstream, switchback, outside, cutback_exit, restart |
| incident_causes | lap1_funnel, lockup, defending_move, squeeze_outside, kerb, track_limits, wall, gravel, blind, wet_patch, rejoin, restart_concertina, cold_tyres, pit_exit_merge, high_speed, downhill_braking, tailwind |
| suggested_block, suggested_overtake | Proposed ai_override values for a "researched" preset |
| defend_window_start | Where a defensive move would start (spots with overtake_weight 2 or more) |
| after_drs_zone | True when the braking zone is right at the end of a game DRS zone |
| position_confidence | high, med or low (see above) |

## 4. Tracks

<!-- BEGIN GENERATED TRACKS -->

### Abu Dhabi

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 left-hander**  | 0.031-0.077 | 1 | 2 | 3 | 0 | late_brake | lap1 funnel | - |
| **T5-T6 chicane before the T7 hairpin (old layout)**  | 0.202-0.250 | 1 | 2 | 1 | 0 | late_brake | lockup, kerb | [mv_corners](https://api.multiviewer.app/api/v1/circuits), [abu_layout](https://en.wikipedia.org/wiki/2021_Abu_Dhabi_Grand_Prix) |
| **T8-T9 chicane (end of DRS 1, old layout)**  | 0.459-0.517 | 3 | 2 | 2 | 0 | drs, late_brake, outside | track limits, squeeze outside | [mv_corners](https://api.multiviewer.app/api/v1/circuits), [abu_layout](https://en.wikipedia.org/wiki/2021_Abu_Dhabi_Grand_Prix) |
| **T11-T13 chicane (end of DRS 2, old layout)**  | 0.640-0.710 | 2 | 1 | 0 | 0 | drs, late_brake, switchback | lockup | [mv_corners](https://api.multiviewer.app/api/v1/circuits), [abu_layout](https://en.wikipedia.org/wiki/2021_Abu_Dhabi_Grand_Prix), [pass_rate](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history) |
| **Hotel section (T16-T17)** (med conf.) | 0.798-0.836 | 1 | 1 | 0 | 0 | late_brake | lockup | - |
| **Final corners (T20-T21)** (med conf.) | 0.892-0.979 | 0 | 1 | 0 | 0 | - | track limits, wall | - |

- **T1 left-hander**: Short run from the grid; lap-1 contact.
- **T5-T6 chicane before the T7 hairpin (old layout)**: F1 2021 has the pre-2021 layout, where a tight chicane fed the hairpin and passing was rare. The 2021 last-lap pass was at the new T5 hairpin, which this game does not have.
- **T8-T9 chicane (end of DRS 1, old layout)**: Main pass spot on the old layout, at the end of the long back straight (T6-T7 on the new layout, scene of the 2021 lap-1 dive).
- **T11-T13 chicane (end of DRS 2, old layout)**: Second pass spot; answers a move made into T8. The old layout was hard to pass on (about 16 on-track position changes a race).
- **Hotel section (T16-T17)**: Occasional dive.
- **Final corners (T20-T21)**: Walls close on exit.

### Austria

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 uphill right**  | 0.057-0.115 | 2 | 2 | 3 | 0 | drs, late_brake, outside | lap1 funnel, track limits | [aut_2021](https://en.wikipedia.org/wiki/2021_Austrian_Grand_Prix) |
| **T3 uphill hairpin**  | 0.279-0.337 | 3 | 3 | 3 | 0 | drs, late_brake, switchback | defending move, squeeze outside, lap1 funnel | [aut_2021](https://en.wikipedia.org/wiki/2021_Austrian_Grand_Prix), [aut_2019](https://en.wikipedia.org/wiki/2019_Austrian_Grand_Prix) |
| **T4 downhill right**  | 0.460-0.525 | 2 | 2 | 2 | 0 | drs, late_brake, outside | squeeze outside, gravel | [aut_2021](https://en.wikipedia.org/wiki/2021_Austrian_Grand_Prix) |
| **T6-T7 fast sweeps** (med conf.) | 0.570-0.730 | 1 | 2 | 1 | 1 | outside | squeeze outside, gravel | [aut_2021](https://en.wikipedia.org/wiki/2021_Austrian_Grand_Prix) |
| **T9-T10 final corners**  | 0.815-0.933 | 1 | 2 | 0 | 1 | late_brake | track limits, gravel, lockup | - |

- **T1 uphill right**: Lap-1 funnel uphill; outside line possible.
- **T3 uphill hairpin**: Main pass spot. Contact on exit when the inside car runs wide (2019 last-lap pass, 2021 lap-1 contact).
- **T4 downhill right**: Cars arrive side by side from T3; 2021 penalties for forcing others off here.
- **T6-T7 fast sweeps**: Leclerc was forced onto the gravel here in 2021.
- **T9-T10 final corners**: Track limits and gravel on exit.

### Bahrain

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 hairpin (end of main straight)**  | 0.095-0.141 | 3 | 2 | 3 | 1 | drs, late_brake, slipstream | lap1 funnel, lockup, defending move | [bhr_2021](https://en.wikipedia.org/wiki/2021_Bahrain_Grand_Prix) |
| **T2-T3 and the run to T4** (med conf.) | 0.141-0.185 | 1 | 2 | 3 | 0 | switchback, cutback_exit | lap1 funnel, squeeze outside | [bhr_2020](https://en.wikipedia.org/wiki/2020_Bahrain_Grand_Prix) |
| **T4 right-hander**  | 0.245-0.300 | 3 | 2 | 2 | 0 | drs, late_brake, outside | track limits, squeeze outside, kerb | [bhr_2021](https://en.wikipedia.org/wiki/2021_Bahrain_Grand_Prix) |
| **T8 right-hand hairpin**  | 0.390-0.432 | 1 | 1 | 1 | 0 | late_brake | lockup | - |
| **T9-T10 downhill left**  | 0.475-0.517 | 2 | 2 | 1 | 0 | late_brake | lockup, downhill braking, tailwind | - |
| **T11 (end of DRS 3)** (med conf.) | 0.610-0.660 | 2 | 1 | 0 | 0 | drs, late_brake | defending move | - |
| **T13 right-hander** (med conf.) | 0.720-0.781 | 1 | 1 | 0 | 0 | slipstream, late_brake | - | - |
| **T14-T15 final corners**  | 0.880-0.928 | 1 | 1 | 0 | 0 | late_brake, cutback_exit | track limits, lockup | - |

- **T1 hairpin (end of main straight)**: Main passing spot. A pass that fails into T1 often sets up a switchback into T2-T3.
- **T2-T3 and the run to T4**: Lap-1 cars spread across the track; a driver moving across on the run to T4 caused Grosjean's 2020 crash.
- **T4 right-hander**: Second DRS zone. Wide entry allows the outside line; exit kerbs and track limits tempt drivers to run wide.
- **T8 right-hand hairpin**: Occasional dive after a good exit from T7.
- **T9-T10 downhill left**: Braking while turning downhill; front-left lock-ups and running wide are common.
- **T11 (end of DRS 3)**: DRS 3 ends into T11; passes here are often set up from T10.
- **T13 right-hander**: Rare; mostly sets up a run into T14.
- **T14-T15 final corners**: Positioning for the main-straight slipstream into T1.

### Baku

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 left (end of main straight)**  | 0.011-0.056 | 3 | 3 | 3 | 0 | drs, slipstream, late_brake | lap1 funnel, restart concertina, lockup, defending move | [aze_2018](https://en.wikipedia.org/wiki/2018_Azerbaijan_Grand_Prix), [aze_2021](https://en.wikipedia.org/wiki/2021_Azerbaijan_Grand_Prix) |
| **T2 left**  | 0.080-0.115 | 1 | 1 | 2 | 0 | late_brake | lockup | - |
| **T3 left (end of DRS 1)**  | 0.224-0.262 | 3 | 2 | 2 | 0 | drs, late_brake | lockup, wall | [aze_2018](https://en.wikipedia.org/wiki/2018_Azerbaijan_Grand_Prix) |
| **T8-T10 castle section**  | 0.430-0.489 | 0 | 3 | 1 | 0 | - | wall, blind | [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) |
| **T15 downhill left**  | 0.597-0.632 | 1 | 2 | 0 | 0 | late_brake | downhill braking, lockup, wall | - |
| **T16 onto the long straight**  | 0.655-0.692 | 1 | 1 | 0 | 0 | late_brake | wall | - |

- **T1 left (end of main straight)**: Very long flat run with tow; drivers moving under braking caused the 2018 team-mate crash; restart lock-up in 2021.
- **T2 left**: Lap-1 congestion.
- **T3 left (end of DRS 1)**: Second main pass spot.
- **T8-T10 castle section**: 7.6 m wide; barrier hits and escape-road visits. AI already bans everything here.
- **T15 downhill left**: Downhill braking onto a wall; lock-ups into the run-off.
- **T16 onto the long straight**: Exit speed sets up the run to T1.

### Brazil

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Senna S (T1-T2)**  | 0.025-0.084 | 3 | 3 | 3 | 2 | drs, late_brake, switchback | lap1 funnel, defending move | - |
| **Curva do Sol (T3)** (low conf.) | 0.084-0.134 | 0 | 1 | 1 | 3 | - | wet patch | [bra_2003](https://en.wikipedia.org/wiki/2003_Brazilian_Grand_Prix) |
| **Descida do Lago (T4)**  | 0.255-0.311 | 3 | 2 | 1 | 1 | drs, late_brake, outside | squeeze outside, track limits, defending move | [bra_2021](https://en.wikipedia.org/wiki/2021_S%C3%A3o_Paulo_Grand_Prix) |
| **Ferradura and Laranjinha** (med conf.) | 0.395-0.480 | 1 | 1 | 0 | 1 | outside | gravel | - |
| **Pinheirinho, Bico de Pato, Mergulho** (low conf.) | 0.483-0.635 | 1 | 1 | 0 | 2 | late_brake | lockup | - |
| **Juncao (T12)** (med conf.) | 0.695-0.755 | 0 | 1 | 0 | 1 | - | track limits | - |

- **Senna S (T1-T2)**: Downhill braking into a left; frequent lap-1 contact.
- **Curva do Sol (T3)**: Water runs across here in rain; many cars aquaplaned off in 2003.
- **Descida do Lago (T4)**: Second pass spot; in 2021 the defender braked late and both cars ran off.
- **Ferradura and Laranjinha**: Occasional brave moves.
- **Pinheirinho, Bico de Pato, Mergulho**: Tight infield; occasional dives.
- **Juncao (T12)**: Exit speed onto the long uphill run.

### Catalunya

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2**  | 0.127-0.193 | 3 | 2 | 3 | 0 | drs, late_brake, outside | lap1 funnel, defending move | [esp_2021](https://en.wikipedia.org/wiki/2021_Spanish_Grand_Prix) |
| **T3-T4 (Repsol)** (med conf.) | 0.318-0.385 | 1 | 2 | 2 | 0 | outside | squeeze outside, gravel | [esp_2016](https://en.wikipedia.org/wiki/2016_Spanish_Grand_Prix) |
| **T5 downhill left**  | 0.412-0.471 | 1 | 1 | 1 | 0 | late_brake | lockup, gravel | - |
| **T10 (end of DRS 1)**  | 0.700-0.762 | 2 | 1 | 0 | 0 | drs, late_brake | lockup | - |
| **Final chicane (T14-T15)**  | 0.868-0.901 | 0 | 1 | 0 | 0 | - | kerb, track limits | [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |

- **T1-T2**: Main pass spot; 2021 lap-1 dive past the pole-sitter.
- **T3-T4 (Repsol)**: 2016 team-mate crash after a car closed the door on lap 1.
- **T5 downhill left**: Rare dives.
- **T10 (end of DRS 1)**: Second pass spot.
- **Final chicane (T14-T15)**: Exit sets up the T1 slipstream.

### Hungaroring

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 downhill right**  | 0.085-0.155 | 3 | 3 | 3 | 3 | drs, late_brake, slipstream | lap1 funnel, lockup, wet patch | [hun_2021](https://en.wikipedia.org/wiki/2021_Hungarian_Grand_Prix), [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) |
| **T2 left-hander**  | 0.208-0.275 | 2 | 2 | 2 | 1 | switchback, outside, drs | squeeze outside, track limits | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) |
| **T3-T4 fast section** (med conf.) | 0.350-0.484 | 2 | 1 | 1 | 1 | outside | track limits, high speed | - |
| **T6-T7 chicane**  | 0.500-0.596 | 1 | 2 | 1 | 1 | late_brake | kerb, lockup | - |
| **T12 right-hander**  | 0.765-0.815 | 1 | 1 | 0 | 1 | late_brake | lockup | - |
| **T14 final corner** (med conf.) | 0.884-0.947 | 0 | 1 | 0 | 1 | - | track limits | - |

- **T1 downhill right**: The main pass spot. 2021 wet start: Bottas and Stroll braked too late and put five cars out.
- **T2 left-hander**: Second DRS zone ends here; cars alongside from T1 fight on.
- **T3-T4 fast section**: Occasional brave outside moves; off-track passes.
- **T6-T7 chicane**: Late dive at the chicane; kerb strikes.
- **T12 right-hander**: Rare dives.
- **T14 final corner**: Exit speed sets up T1; no passes.

### Imola

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Tamburello chicane**  | 0.154-0.196 | 2 | 3 | 3 | 3 | drs, late_brake, slipstream | lap1 funnel, wet patch, squeeze outside, kerb | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG), [pass_rate](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history) |
| **Villeneuve chicane** (med conf.) | 0.280-0.343 | 1 | 1 | 1 | 2 | late_brake | kerb, wet patch | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) |
| **Tosa hairpin** (med conf.) | 0.345-0.407 | 2 | 2 | 1 | 2 | late_brake | lockup, gravel | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) |
| **Acque Minerali** (med conf.) | 0.487-0.631 | 1 | 2 | 1 | 3 | late_brake | downhill braking, wet patch, wall | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) |
| **Variante Alta**  | 0.694-0.738 | 1 | 3 | 1 | 2 | late_brake | kerb, lockup | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) |
| **Rivazza**  | 0.853-0.889 | 1 | 1 | 1 | 2 | late_brake | cold tyres, restart concertina | [imola_2021](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) |

- **Tamburello chicane**: Only DRS zone. 2021: start contact here, and Russell/Bottas crashed on the wet grass on the approach.
- **Villeneuve chicane**: Kerbs; Perez spun here in the wet in 2021.
- **Tosa hairpin**: Second-best pass spot; Hamilton locked up and went into the gravel here in 2021.
- **Acque Minerali**: Downhill braking onto a damp kerb; Latifi ran wide here on lap 1 in 2021 before his crash.
- **Variante Alta**: Big kerbs unsettle the car. 2021: Latifi was tagged by Mazepin approaching here on lap 1 and hit the wall; Tsunoda crashed here in qualifying.
- **Rivazza**: Restart spot; Verstappen nearly lost the lead here on the 2021 restart.

### Jeddah

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2 chicane**  | 0.045-0.093 | 3 | 3 | 3 | 0 | drs, late_brake, outside | lap1 funnel, restart concertina, track limits, defending move | [sau_2021](https://en.wikipedia.org/wiki/2021_Saudi_Arabian_Grand_Prix) |
| **Run to T3** (med conf.) | 0.093-0.170 | 1 | 2 | 3 | 0 | - | restart concertina, wall | [sau_2021](https://en.wikipedia.org/wiki/2021_Saudi_Arabian_Grand_Prix) |
| **T4-T12 blind esses** (low conf.) | 0.170-0.315 | 0 | 2 | 1 | 0 | - | blind, wall, high speed | [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) |
| **T13 banked left-hander**  | 0.315-0.397 | 1 | 1 | 0 | 0 | late_brake | lockup | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **T21-T22 fast blind left**  | 0.640-0.720 | 0 | 3 | 0 | 0 | - | blind, wall, high speed | [sau_2021](https://en.wikipedia.org/wiki/2021_Saudi_Arabian_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **T27 final corner**  | 0.865-0.913 | 3 | 2 | 1 | 0 | drs, late_brake | defending move, lockup | [sau_2021](https://en.wikipedia.org/wiki/2021_Saudi_Arabian_Grand_Prix) |

- **T1-T2 chicane**: 2021: inside dive, outside pass, both cars off track; most restarts decided here.
- **Run to T3**: 2021 restart pile-up approaching T3 (Leclerc/Perez, Mazepin/Russell).
- **T4-T12 blind esses**: Flat-out between walls; no realistic passes.
- **T13 banked left-hander**: Occasional dive.
- **T21-T22 fast blind left**: Schumacher lost control at T22 and hit the wall at T23 in the 2021 race; a top-ranked dangerous corner.
- **T27 final corner**: End of DRS 2; 2021 contact at T26/27 when the leader braked hard.

### Melbourne

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2**  | 0.025-0.090 | 2 | 3 | 3 | 1 | drs, late_brake, switchback | lap1 funnel, squeeze outside | [f1_melb_t1](https://formula1.com/en/video/top-10-turn-1-melees-in-melbourne.1762445157788978190) |
| **T3 right (end of DRS 1)**  | 0.165-0.221 | 2 | 2 | 2 | 1 | drs, late_brake | lockup, gravel | [aus_2016](https://en.wikipedia.org/wiki/2016_Australian_Grand_Prix), [pass_rate](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history) |
| **T6** (med conf.) | 0.323-0.375 | 1 | 2 | 1 | 1 | late_brake | wall, high speed | - |
| **T9-T10** (med conf.) | 0.451-0.500 | 1 | 1 | 0 | 1 | late_brake | gravel | - |
| **T11-T12 fast chicane** (med conf.) | 0.570-0.668 | 0 | 2 | 0 | 1 | - | kerb, high speed, gravel | - |
| **T13 (end of DRS 2)**  | 0.745-0.799 | 2 | 1 | 0 | 1 | drs, late_brake | lockup | - |

- **T1-T2**: Famous for lap-1 melees.
- **T3 right (end of DRS 1)**: Main pass spot; 2016 high-speed crash on the approach after a rear-end hit.
- **T6**: Fast corner, walls close.
- **T9-T10**: Occasional dives.
- **T11-T12 fast chicane**: Kerb strikes at speed.
- **T13 (end of DRS 2)**: Second pass spot.

### Mexico

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T3 (end of the 1.2 km straight)**  | 0.230-0.286 | 3 | 3 | 3 | 0 | slipstream, drs, late_brake, outside | lap1 funnel, squeeze outside, track limits | [mex_2021](https://en.wikipedia.org/wiki/2021_Mexico_City_Grand_Prix) |
| **T4 (end of DRS 2)**  | 0.435-0.480 | 2 | 1 | 1 | 0 | drs, late_brake | lockup | - |
| **T7-T11 esses** (med conf.) | 0.564-0.699 | 0 | 1 | 0 | 0 | - | track limits | - |
| **Stadium T12 (end of DRS 3)**  | 0.805-0.860 | 1 | 1 | 0 | 0 | drs, late_brake | lockup | - |

- **T1-T3 (end of the 1.2 km straight)**: Longest run to T1 of the year: 3-wide, contact and cut corners on lap 1.
- **T4 (end of DRS 2)**: Second pass spot.
- **T7-T11 esses**: Follow-only section.
- **Stadium T12 (end of DRS 3)**: Occasional dive.

### Monaco

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Ste Devote (T1)**  | 0.020-0.077 | 1 | 3 | 3 | 2 | late_brake | lap1 funnel, wall | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) |
| **Mirabeau (T5)**  | 0.303-0.350 | 1 | 1 | 1 | 1 | late_brake | lockup, wall | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Fairmont/Loews hairpin (T6)**  | 0.357-0.387 | 1 | 1 | 2 | 0 | late_brake | lap1 funnel | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Nouvelle chicane (after the tunnel)**  | 0.585-0.646 | 2 | 2 | 1 | 1 | late_brake | lockup, kerb | - |
| **Tabac and Swimming Pool entry (T12-T14)**  | 0.672-0.762 | 0 | 3 | 0 | 2 | - | wall, kerb | [mon_2021](https://en.wikipedia.org/wiki/2021_Monaco_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Swimming Pool exit (T15-T16)**  | 0.762-0.822 | 0 | 3 | 0 | 2 | - | wall, kerb | [mon_2021](https://en.wikipedia.org/wiki/2021_Monaco_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **La Rascasse (T17-T18)**  | 0.835-0.892 | 1 | 1 | 0 | 1 | late_brake | wall | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |

- **Ste Devote (T1)**: Lap-1 congestion; walls.
- **Mirabeau (T5)**: Occasional lunge.
- **Fairmont/Loews hairpin (T6)**: Lap-1 queue; slow contact.
- **Nouvelle chicane (after the tunnel)**: Only real braking zone after a straight.
- **Tabac and Swimming Pool entry (T12-T14)**: Millimetres from barriers; early turn-in hits the wall.
- **Swimming Pool exit (T15-T16)**: Leclerc hit the inside barrier here in 2021 qualifying. Nobody passes here.
- **La Rascasse (T17-T18)**: Rare dive.

### Montreal

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2**  | 0.015-0.088 | 2 | 3 | 3 | 1 | drs, late_brake, switchback | lap1 funnel, squeeze outside | - |
| **T3-T4 chicane** (med conf.) | 0.115-0.180 | 1 | 2 | 1 | 1 | late_brake | rejoin, wall, track limits | [can_2019](https://en.wikipedia.org/wiki/2019_Canadian_Grand_Prix) |
| **T6-T7**  | 0.247-0.308 | 1 | 1 | 0 | 1 | late_brake | wall | - |
| **T8-T9 (end of DRS 1)**  | 0.420-0.470 | 2 | 1 | 0 | 1 | drs, late_brake | kerb | - |
| **T10 hairpin**  | 0.572-0.639 | 3 | 2 | 1 | 1 | late_brake | lockup | - |
| **Final chicane (Wall of Champions)**  | 0.855-0.910 | 3 | 3 | 0 | 2 | drs, slipstream, late_brake | lockup, wall, kerb | [can_1999](https://en.wikipedia.org/wiki/1999_Canadian_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) |

- **T1-T2**: Lap-1 contact through the T1-T2 hairpin.
- **T3-T4 chicane**: Running across the grass and rejoining unsafely (2019 penalty).
- **T6-T7**: Walls on exit.
- **T8-T9 (end of DRS 1)**: Pass spot after a short straight.
- **T10 hairpin**: Heavy braking hairpin; classic place to dive.
- **Final chicane (Wall of Champions)**: Main pass spot at the end of the back-straight DRS; exit wall punishes the smallest error.

### Monza

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Rettifilo chicane (T1-T2)**  | 0.122-0.175 | 3 | 3 | 3 | 1 | slipstream, drs, late_brake | lap1 funnel, lockup, kerb, defending move, pit exit merge | [ita_2021](https://en.wikipedia.org/wiki/2021_Italian_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) |
| **Curva Grande (flat, side-by-side)** (med conf.) | 0.175-0.318 | 1 | 2 | 3 | 0 | slipstream, outside | squeeze outside, high speed | [ita_2021](https://en.wikipedia.org/wiki/2021_Italian_Grand_Prix) |
| **Variante della Roggia (T4-T5)**  | 0.350-0.388 | 3 | 2 | 2 | 0 | slipstream, late_brake | squeeze outside, track limits, rejoin | [ita_2021](https://en.wikipedia.org/wiki/2021_Italian_Grand_Prix) |
| **Lesmo 1** (med conf.) | 0.412-0.467 | 1 | 1 | 0 | 1 | outside | gravel | - |
| **Lesmo 2** (med conf.) | 0.475-0.527 | 1 | 1 | 0 | 1 | late_brake | gravel | - |
| **Variante Ascari (T8-T10)**  | 0.672-0.713 | 2 | 2 | 1 | 0 | drs, slipstream, late_brake | kerb, gravel | - |
| **Parabolica (Curva Alboreto)**  | 0.848-0.900 | 1 | 2 | 0 | 0 | late_brake, outside | track limits, high speed | [ita_2020](https://en.wikipedia.org/wiki/2020_Italian_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) |

- **Rettifilo chicane (T1-T2)**: The busiest pass and crash spot: lap-1 funnel, cut chicanes, sausage-kerb launch in 2021 after a pit-exit side-by-side.
- **Curva Grande (flat, side-by-side)**: Cars stay side by side out of T1; Gasly crashed here after contact on lap 1 of the 2021 sprint.
- **Variante della Roggia (T4-T5)**: Slipstream down Curva Grande. Outside car gets pushed onto the run-off; off-track passes and contact on the rejoin (Giovinazzi/Sainz at T5 in 2021).
- **Lesmo 1**: Gravel on exit; few passes.
- **Lesmo 2**: Exit gravel punishes running wide.
- **Variante Ascari (T8-T10)**: DRS 2 ends here; aggressive kerb use and gravel on exit.
- **Parabolica (Curva Alboreto)**: Leclerc crashed here in 2020; track-limits deletions.

### Paul Ricard

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2 esses**  | 0.040-0.089 | 2 | 2 | 2 | 0 | drs, late_brake | lap1 funnel, track limits | [fra_2021](https://en.wikipedia.org/wiki/2021_French_Grand_Prix) |
| **T3-T5 complex** (med conf.) | 0.159-0.237 | 1 | 1 | 1 | 0 | late_brake | track limits | - |
| **Mistral chicane (T8-T9)**  | 0.438-0.498 | 3 | 1 | 0 | 0 | drs, slipstream, late_brake | lockup, track limits | [fra_2021](https://en.wikipedia.org/wiki/2021_French_Grand_Prix) |
| **Beausset (T11-T12)** (med conf.) | 0.664-0.804 | 0 | 1 | 0 | 0 | - | track limits | - |
| **T13-T15 final corners**  | 0.842-0.920 | 1 | 1 | 0 | 0 | late_brake | track limits | - |

- **T1-T2 esses**: Lap-1 run-wide in 2021.
- **T3-T5 complex**: Occasional moves.
- **Mistral chicane (T8-T9)**: Main pass spot; 2021 race-winning pass with fresher tyres.
- **Beausset (T11-T12)**: Long corner, run-off everywhere.
- **T13-T15 final corners**: Positioning for the main straight.

### Portimao

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 right**  | 0.079-0.117 | 3 | 2 | 3 | 0 | drs, slipstream, late_brake, restart | lap1 funnel, defending move | [por_2021_wiki](https://en.wikipedia.org/wiki/2021_Portuguese_Grand_Prix), [por_2021](https://www.motorsport.com/f1/news/10-things-we-learned-2021-portuguese-gp/6502025/) |
| **T3 right**  | 0.155-0.190 | 2 | 2 | 2 | 0 | late_brake, switchback | lap1 funnel, lockup | - |
| **T5 hairpin (end of DRS 2)**  | 0.312-0.350 | 3 | 1 | 1 | 0 | drs, late_brake | lockup | - |
| **T6-T8 blind crests** (med conf.) | 0.395-0.493 | 0 | 1 | 0 | 1 | - | blind | - |
| **T14-T15 final corners**  | 0.757-0.892 | 0 | 1 | 0 | 0 | - | track limits | [por_2021](https://www.motorsport.com/f1/news/10-things-we-learned-2021-portuguese-gp/6502025/), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |

- **T1 right**: Main pass spot; restarts lost by looking in the mirrors.
- **T3 right**: Cars alongside from T1 fight on into T3.
- **T5 hairpin (end of DRS 2)**: Second pass spot.
- **T6-T8 blind crests**: Follow-only section.
- **T14-T15 final corners**: Track limits enforced at T14.

### Shanghai

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T3 snail** (med conf.) | 0.034-0.168 | 2 | 2 | 3 | 1 | late_brake, outside, switchback | lap1 funnel, squeeze outside | - |
| **T6 hairpin**  | 0.245-0.300 | 2 | 2 | 1 | 1 | late_brake | lockup | - |
| **T11-T12**  | 0.535-0.581 | 1 | 1 | 0 | 1 | late_brake | lockup | - |
| **T14 hairpin (end of the 1.2 km back straight)**  | 0.825-0.888 | 3 | 2 | 1 | 1 | drs, slipstream, late_brake | lockup, defending move | [chn_2018](https://en.wikipedia.org/wiki/2018_Chinese_Grand_Prix) |
| **T16 final corner** (med conf.) | 0.907-0.955 | 0 | 1 | 0 | 1 | - | track limits | - |

- **T1-T3 snail**: Very wide entry; cars side by side all the way round.
- **T6 hairpin**: Late-braking dive.
- **T11-T12**: Occasional dive.
- **T14 hairpin (end of the 1.2 km back straight)**: Main pass spot; an over-ambitious lunge spun a rival here in 2018.
- **T16 final corner**: Exit sets up the main straight.

### Silverstone

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Abbey and Farm** (med conf.) | 0.024-0.115 | 1 | 2 | 3 | 1 | outside | lap1 funnel, high speed | - |
| **Village (T3)**  | 0.112-0.162 | 2 | 2 | 2 | 1 | late_brake, outside | lap1 funnel, lockup | - |
| **The Loop (T4)** (med conf.) | 0.165-0.189 | 1 | 1 | 1 | 1 | switchback | squeeze outside | - |
| **Brooklands (end of DRS 1)**  | 0.292-0.351 | 3 | 2 | 1 | 1 | drs, late_brake, outside | lockup, squeeze outside | - |
| **Luffield** (med conf.) | 0.352-0.378 | 1 | 1 | 0 | 1 | switchback | - | - |
| **Copse (flat-out right)**  | 0.489-0.538 | 1 | 3 | 3 | 1 | outside | high speed, squeeze outside | [gbr_2021](https://en.wikipedia.org/wiki/2021_British_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Maggots-Becketts-Chapel**  | 0.585-0.700 | 0 | 1 | 0 | 1 | - | high speed | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Stowe (end of DRS 2)**  | 0.810-0.866 | 3 | 2 | 0 | 1 | drs, slipstream, late_brake | lockup | - |
| **Vale and Club**  | 0.898-0.943 | 2 | 2 | 0 | 1 | late_brake | lockup, track limits | - |

- **Abbey and Farm**: Fast lap-1 sorting.
- **Village (T3)**: Second-best pass spot.
- **The Loop (T4)**: Switchback from Village.
- **Brooklands (end of DRS 1)**: Main pass spot after Wellington Straight.
- **Luffield**: Switchback from Brooklands.
- **Copse (flat-out right)**: 2021 lap-1 collision; side-by-side at full speed.
- **Maggots-Becketts-Chapel**: Follow-only.
- **Stowe (end of DRS 2)**: Main pass spot.
- **Vale and Club**: Late-braking chicane.

### Singapore

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T3**  | 0.045-0.125 | 2 | 3 | 3 | 3 | drs, late_brake | lap1 funnel, wet patch, wall | [sgp_2017](https://en.wikipedia.org/wiki/2017_Singapore_Grand_Prix) |
| **T5** (med conf.) | 0.152-0.205 | 1 | 1 | 1 | 1 | late_brake | wall | - |
| **T7 (end of Raffles Boulevard)**  | 0.320-0.363 | 2 | 2 | 1 | 1 | drs, late_brake | lockup, wall | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) |
| **T8-T9**  | 0.368-0.451 | 1 | 1 | 0 | 1 | late_brake | wall | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **T10 (old Singapore Sling)**  | 0.480-0.530 | 0 | 2 | 0 | 1 | - | wall, kerb | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **T14 (end of DRS 2)**  | 0.680-0.719 | 2 | 2 | 0 | 1 | drs, late_brake | lockup, wall | - |
| **Bay section and final corners** (med conf.) | 0.744-0.970 | 0 | 2 | 0 | 1 | - | wall | - |

- **T1-T3**: 2017 wet start crash before T1.
- **T5**: Occasional dive.
- **T7 (end of Raffles Boulevard)**: The one clear pass spot.
- **T8-T9**: Two slow right-angle corners; the odd dive when a car runs wide at T7.
- **T10 (old Singapore Sling)**: Walls; kerb strikes.
- **T14 (end of DRS 2)**: Second pass spot.
- **Bay section and final corners**: Walls everywhere; mistakes caused by fatigue late in the race.

### Sochi

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T2 (end of the long first straight)**  | 0.165-0.212 | 3 | 3 | 3 | 1 | slipstream, drs, late_brake | lap1 funnel, track limits | [rus_2021](https://en.wikipedia.org/wiki/2021_Russian_Grand_Prix) |
| **T4**  | 0.320-0.364 | 1 | 1 | 1 | 1 | late_brake | lockup | - |
| **T5-T10** (low conf.) | 0.390-0.627 | 0 | 1 | 0 | 2 | - | wall | [rus_2021](https://en.wikipedia.org/wiki/2021_Russian_Grand_Prix) |
| **T13 (end of DRS 2)**  | 0.770-0.816 | 3 | 2 | 0 | 2 | drs, late_brake | lockup, wet patch | [rus_2021](https://en.wikipedia.org/wiki/2021_Russian_Grand_Prix) |
| **T14-T18** (med conf.) | 0.816-0.993 | 0 | 1 | 0 | 2 | - | wall | - |

- **T2 (end of the long first straight)**: Longest run to the first braking zone; cars 3-wide, run-off cutting.
- **T4**: Occasional dive.
- **T5-T10**: Follow-only; slippery in rain.
- **T13 (end of DRS 2)**: Second pass spot; late rain in 2021.
- **T14-T18**: Walls; tricky when damp.

### Spa Francorchamps

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **La Source hairpin**  | 0.020-0.062 | 2 | 3 | 3 | 2 | drs, late_brake | lap1 funnel, lockup | [bel_2012](https://en.wikipedia.org/wiki/2012_Belgian_Grand_Prix), [bel_2018](https://en.wikipedia.org/wiki/2018_Belgian_Grand_Prix) |
| **Eau Rouge-Raidillon**  | 0.145-0.195 | 1 | 3 | 2 | 3 | slipstream, outside | blind, high speed, wet patch | [bel_2021](https://en.wikipedia.org/wiki/2021_Belgian_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Les Combes (end of Kemmel straight)**  | 0.305-0.352 | 3 | 2 | 2 | 2 | slipstream, drs, late_brake, outside | lockup, squeeze outside | - |
| **Bruxelles (Rivage)** (med conf.) | 0.398-0.446 | 1 | 1 | 0 | 2 | late_brake | lockup | - |
| **Pouhon** (med conf.) | 0.506-0.559 | 0 | 2 | 0 | 3 | - | high speed, wet patch | - |
| **Fagnes (T12-T13)** (med conf.) | 0.608-0.655 | 1 | 1 | 0 | 2 | late_brake | lockup | - |
| **Blanchimont**  | 0.840-0.890 | 0 | 2 | 0 | 3 | - | high speed, wet patch | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Bus Stop chicane**  | 0.925-0.968 | 2 | 2 | 0 | 2 | slipstream, late_brake | lockup, kerb, track limits | - |

- **La Source hairpin**: Lap-1 pile-ups: 2012 and 2018 both started here.
- **Eau Rouge-Raidillon**: Blind uphill compression; heavy crashes in the wet.
- **Les Combes (end of Kemmel straight)**: Main pass spot.
- **Bruxelles (Rivage)**: Downhill hairpin.
- **Pouhon**: Fast double-left; wet off-camber.
- **Fagnes (T12-T13)**: Occasional dive.
- **Blanchimont**: Flat-out; heavy crashes if a car runs wide.
- **Bus Stop chicane**: Second pass spot; chicane cuts.

### Suzuka

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1-T2**  | 0.102-0.157 | 3 | 2 | 3 | 1 | drs, slipstream, outside | lap1 funnel, gravel | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar), [jpn_2005](https://en.wikipedia.org/wiki/2005_Japanese_Grand_Prix) |
| **S-curves (T3-T7)** (med conf.) | 0.165-0.312 | 0 | 1 | 1 | 2 | - | high speed, gravel | - |
| **Degner 1 and 2** (med conf.) | 0.369-0.432 | 0 | 2 | 0 | 2 | - | gravel, kerb | - |
| **Hairpin (T11)**  | 0.474-0.514 | 1 | 2 | 0 | 1 | late_brake | lockup, gravel | [pf1_overtaking](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) |
| **Spoon** (med conf.) | 0.620-0.700 | 0 | 1 | 0 | 2 | - | gravel | - |
| **130R**  | 0.810-0.870 | 1 | 2 | 0 | 2 | outside | high speed, squeeze outside | [jpn_2005](https://en.wikipedia.org/wiki/2005_Japanese_Grand_Prix), [pf1_corners](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Casio triangle chicane**  | 0.895-0.941 | 2 | 2 | 0 | 1 | slipstream, late_brake | defending move, lockup, kerb | [jpn_1989](https://en.wikipedia.org/wiki/1989_Japanese_Grand_Prix) |

- **T1-T2**: Main pass spot; last-lap outside pass in 2005.
- **S-curves (T3-T7)**: Follow-only.
- **Degner 1 and 2**: Gravel immediately on exit.
- **Hairpin (T11)**: Risky dive.
- **Spoon**: Long double-apex.
- **130R**: Flat-out; outside pass in 2005.
- **Casio triangle chicane**: Famous collision in 1989; late-braking pass spot.

### Texas

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **T1 uphill hairpin**  | 0.075-0.125 | 3 | 3 | 3 | 0 | drs, late_brake, switchback, outside | lap1 funnel, squeeze outside | [usa_2021](https://en.wikipedia.org/wiki/2021_United_States_Grand_Prix) |
| **T3-T9 esses** (med conf.) | 0.220-0.350 | 0 | 1 | 1 | 0 | - | track limits | - |
| **T11 hairpin**  | 0.425-0.480 | 1 | 1 | 0 | 0 | late_brake | lockup | - |
| **T12 (end of the back straight)**  | 0.640-0.695 | 3 | 2 | 0 | 0 | drs, slipstream, late_brake | lockup, defending move | [usa_2021](https://en.wikipedia.org/wiki/2021_United_States_Grand_Prix) |
| **Stadium T13-T15** (med conf.) | 0.700-0.788 | 1 | 1 | 0 | 0 | switchback | track limits | - |
| **T19-T20**  | 0.935-0.980 | 1 | 1 | 0 | 0 | late_brake | track limits | - |

- **T1 uphill hairpin**: Very wide: multiple lines, switchbacks into T2.
- **T3-T9 esses**: Follow-only.
- **T11 hairpin**: Sets up the back straight.
- **T12 (end of the back straight)**: Main pass spot.
- **Stadium T13-T15**: Switchbacks from T12.
- **T19-T20**: Positioning for the T1 slipstream.

### Zandvoort

| Spot | Lap position | Passes | Incidents | Lap 1 | Wet | How passes happen | What goes wrong | Sources |
|---|---|---|---|---|---|---|---|---|
| **Tarzan (T1)**  | 0.043-0.093 | 3 | 2 | 3 | 1 | drs, late_brake, outside | lap1 funnel, lockup | [ned_2021](https://en.wikipedia.org/wiki/2021_Dutch_Grand_Prix), [pass_rate](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history), [mv_corners](https://api.multiviewer.app/api/v1/circuits) |
| **Hugenholtz banked (T3)** (med conf.) | 0.121-0.200 | 1 | 2 | 2 | 1 | outside | squeeze outside | - |
| **Scheivlak and the middle sector** (low conf.) | 0.323-0.595 | 0 | 2 | 0 | 2 | - | blind, gravel | - |
| **T11 (end of DRS 1)**  | 0.692-0.723 | 2 | 1 | 0 | 1 | drs, late_brake | lockup | - |
| **Arie Luyendyk banked final corner (T14)**  | 0.850-0.920 | 0 | 1 | 0 | 1 | - | high speed | [mv_corners](https://api.multiviewer.app/api/v1/circuits) |

- **Tarzan (T1)**: Main pass spot; outside line works too.
- **Hugenholtz banked (T3)**: Banking allows two lines.
- **Scheivlak and the middle sector**: Fast, narrow, gravel; follow-only.
- **T11 (end of DRS 1)**: Second pass spot.
- **Arie Luyendyk banked final corner (T14)**: Flat-out banking onto the DRS straight.

### Where the stock game disagrees with real racing

Stock AI override zones that ban blocking or overtaking in the braking half of a real passing spot (overtake weight 2 or more). These are the first candidates to change in a researched preset.

| Track | Stock zone | Lap position | Stock setting | Real spot it covers |
|---|---|---|---|---|
| monaco | ai_override_03 | 0.530-0.710 | block disabled | Nouvelle chicane (after the tunnel) |
| montreal | ai_override_01 | 0.867-0.902 | overtake disabled | Final chicane (Wall of Champions) |
| montreal | ai_override_03 | 0.918-0.050 | block disabled | T1-T2 |
| monza | ai_override_04 | 0.362-0.393 | overtake disabled | Variante della Roggia (T4-T5) |
| shanghai | ai_override_01 | 0.880-0.100 | block disabled | T1-T3 snail |
| suzuka | ai_override_01 | 0.093-0.124 | overtake disabled | T1-T2 |

### Sources

- `pf1_corners`: [www.planetf1.com](https://www.planetf1.com/features/f1-most-dangerous-corners-ranked) - Most dangerous corners: Jeddah T21/22, Eau Rouge, Copse, Piscine, Wall of Champions, Baku T8-10, 130R, Parabolica, Barcelona T14
- `pf1_overtaking`: [www.planetf1.com](https://www.planetf1.com/features/worst-f1-tracks-overtaking-calendar) - Hard-to-pass tracks: Monaco, Hungaroring (passes limited to T1-T2), Marina Bay (T7 the one clear chance), Suzuka (T1, risky hairpin)
- `dartmouth_lap1`: [sites.dartmouth.edu](https://sites.dartmouth.edu/sportsanalytics/2024/01/30/lights-out-and-away-we-go-how-race-factors-and-track-conditions-impact-first-lap-incidents-in-formula-1) - 117 first-lap incidents: 63% in the first two corners, ~36% at corner 1, almost none after corner 10; rain over-represented; street-circuit incidents less severe
- `pirelli_2021`: [www.motorsport.com](https://www.motorsport.com/f1/news/pirelli-reveals-30-increase-in-f1-overtakes-from-2021-to-2022/10403864/) - 599 proper overtakes in 2021 (about 27 per race), 785 in 2022
- `f1_melb_t1`: [formula1.com](https://formula1.com/en/video/top-10-turn-1-melees-in-melbourne.1762445157788978190) - Melbourne turn 1 melees (lap-1 funnel)
- `bhr_2020`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2020_Bahrain_Grand_Prix) - Grosjean lap-1 crash after T3 on the run to T4 after moving across into Kvyat
- `bhr_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Bahrain_Grand_Prix) - Verstappen passes Hamilton off track at T4 and gives it back; T4 track-limits policing
- `imola_2021`: [www.formula1.com](https://www.formula1.com/en/latest/article/verstappen-takes-victory-from-hamilton-and-norris-in-action-packed-grand.4skUwE9rxHf7BE1xI2M1AG) - Start contact at Tamburello, Latifi wide at Acque Minerali then hit by Mazepin, Hamilton lock-up at Tosa, Russell/Bottas wet-grass crash at Tamburello, restart spins, Perez spin at Villeneuve
- `por_2021`: [www.motorsport.com](https://www.motorsport.com/f1/news/10-things-we-learned-2021-portuguese-gp/6502025/) - T14 track limits, restart lost by looking in mirrors, Mazepin ignoring blue flags
- `por_2021_wiki`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Portuguese_Grand_Prix) - Hamilton passes Verstappen and Bottas into T1
- `sau_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Saudi_Arabian_Grand_Prix) - Schumacher T22 crash, restart pile-up approaching T3, Verstappen dive and Hamilton outside move at T1, contact at T26/27
- `hun_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Hungarian_Grand_Prix) - Wet lap-1 T1 pile-up (Bottas and Stroll braking too late), Alonso defends Hamilton for 12 laps then locks up into T1
- `ita_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Italian_Grand_Prix) - Lap-1 T4 squeeze (Verstappen/Hamilton), Giovinazzi rejoin contact at T5, Verstappen/Hamilton T1-2 crash after pit-exit side-by-side, Perez off-track pass at T4, sprint lap-1 Gasly at Curva Grande
- `ita_2020`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2020_Italian_Grand_Prix) - Leclerc crash at Parabolica
- `aut_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Austrian_Grand_Prix) - Lap-1 contact at T3/T4, Norris pushes Perez off at T4, Perez forces Leclerc off at T4 and T6
- `aut_2019`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2019_Austrian_Grand_Prix) - Verstappen passes Leclerc at T3 with contact in the last laps
- `aze_2018`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2018_Azerbaijan_Grand_Prix) - Ricciardo hits Verstappen into T1 after repeated defensive moves; lap-1 contact at T2/T3
- `aze_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Azerbaijan_Grand_Prix) - Two-lap restart: Hamilton locks up and runs straight on at T1
- `bra_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_S%C3%A3o_Paulo_Grand_Prix) - Verstappen and Hamilton both off at T4 (outside line squeezed)
- `bra_2003`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2003_Brazilian_Grand_Prix) - Wet race: many cars aquaplane off at Curva do Sol (T3) where water runs across the track
- `esp_2016`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2016_Spanish_Grand_Prix) - Hamilton and Rosberg crash on lap 1 at T4 after a closing-the-door move with an energy-mode mistake
- `esp_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Spanish_Grand_Prix) - Verstappen dives up the inside of Hamilton into T1 on lap 1
- `aus_2016`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2016_Australian_Grand_Prix) - Alonso hits Gutierrez on the approach to T3 and flips
- `mex_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Mexico_City_Grand_Prix) - Long run to T1: three-wide, Ricciardo hits Bottas at T1 on lap 1
- `mon_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Monaco_Grand_Prix) - Leclerc crashes at the Swimming Pool exit in qualifying
- `can_1999`: [en.wikipedia.org](https://en.wikipedia.org/wiki/1999_Canadian_Grand_Prix) - Three world champions crash into the final-chicane exit wall (Wall of Champions)
- `can_2019`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2019_Canadian_Grand_Prix) - Vettel runs across the grass at T3-T4 under pressure and rejoins in front of Hamilton
- `fra_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_French_Grand_Prix) - Verstappen runs wide at T1-2 on lap 1; passes Hamilton into the Mistral chicane with fresher tyres late in the race
- `chn_2018`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2018_Chinese_Grand_Prix) - Verstappen lunges at Vettel into the T14 hairpin and spins him
- `gbr_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_British_Grand_Prix) - Hamilton and Verstappen collide at Copse on lap 1
- `sgp_2017`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2017_Singapore_Grand_Prix) - Wet start: Vettel, Raikkonen and Verstappen collide before T1
- `rus_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Russian_Grand_Prix) - Late rain: leader Norris stays on slicks and slides off; drivers who pitted for intermediates gain
- `bel_2012`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2012_Belgian_Grand_Prix) - Grosjean triggers a lap-1 pile-up at La Source after moving across
- `bel_2018`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2018_Belgian_Grand_Prix) - Hulkenberg misjudges braking into La Source on lap 1 and launches Alonso over Leclerc
- `bel_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Belgian_Grand_Prix) - Norris crashes at Eau Rouge/Raidillon in wet qualifying; race held behind the safety car
- `jpn_1989`: [en.wikipedia.org](https://en.wikipedia.org/wiki/1989_Japanese_Grand_Prix) - Senna and Prost collide at the Casio chicane
- `jpn_2005`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2005_Japanese_Grand_Prix) - Alonso passes Schumacher round the outside of 130R; Raikkonen passes Fisichella into T1 on the last lap
- `usa_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_United_States_Grand_Prix) - Hamilton takes the lead into the wide uphill T1 at the start; late DRS chase into T12
- `ned_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Dutch_Grand_Prix) - Tarzan (T1) is the main overtaking spot; banked corners make passing hard elsewhere
- `abu_2021`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Abu_Dhabi_Grand_Prix) - New layout: lap-1 dive into T6 and cut chicane, last-lap pass into T5 hairpin
- `mv_corners`: [api.multiviewer.app](https://api.multiviewer.app/api/v1/circuits) - Measured corner positions and directions for every layout in the game (2018-2021 F1 car positioning data); every spot was checked against it
- `pass_rate`: [huggingface.co](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history) - Lap-by-lap positions 2017-2021: on-track position changes per race away from pit stops, lap 1-2 and slow laps (Monaco 2, old Melbourne 5, Imola 9, old Abu Dhabi 16, Zandvoort 21, Monza 27, Bahrain 31, Interlagos 35)
- `abu_layout`: [en.wikipedia.org](https://en.wikipedia.org/wiki/2021_Abu_Dhabi_Grand_Prix) - What changed at Yas Marina for 2021; the F1 2021 track file still has the 21-corner layout
<!-- END GENERATED TRACKS -->
