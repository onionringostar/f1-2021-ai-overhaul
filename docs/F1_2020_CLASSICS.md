# F1 2020: classic cars and the tracks they race on

What the game allows, what the real cars did, and what `f1_2020/mod/gamedb/classic_cars.txt` sets. Nothing here has been raced yet.

## What the game allows
| Subject | Own settings for classics? | Basis |
|---|---|---|
| How the AI drives each car (traction help, throttle errors, dirty air, slipstream, wing damage) | **Yes, per car** | every car has its own `ai_vehicle_config` block |
| Tyre life per track | **Yes, one table for all classics** | `TrackTyreWearScaleSet_2` "classic", used only by the classic tyre class |
| Where passing and defending are allowed on a track | No, shared with modern races | one zone file per track; the `<track>_classic` files (Monza and Silverstone opened) hold only garage and scenery models |
| Lock-up odds per track, number of breakdowns per race | No, shared | no car-class key found in `canned_events` |
| Historic track layouts | None exist | only the 2020 circuits and four short layouts |
| Drivers in classic races | Shared pool, probably the 20 invented drivers | the classic list names one car and no drivers; the pick itself was not traced |

The shared settings stay as they are, because changing them for classics would change modern races.
F1 2021 has no drivable classic cars: its database has one leftover entry, `c_classic_car`. Nothing to change there.

Two stock oddities found: the 1994 Benetton is the only classic marked as having DRS, and the four short layouts copy the full circuit's
tyre life in laps. Both are corrected. The four cars added for 2020 (Benettons, Ferrari 2000, Jordan) also have a tyre wear factor of 1.0 where
others of their years have 1.3 to 1.5. It may be deliberate, so it is unchanged.

## The cars
Breakdowns are team starts lost to mechanical trouble.

| Car | Gearbox | Traction control | Breakdowns / starts | Set in the mod |
|---|---|---|---|---|
| McLaren 1988 | manual | none | 2 / 31 | more exit mistakes, easy to follow, uses the tow |
| McLaren 1990 | manual | none | 5 / 32 | same |
| Ferrari 1990 | paddles | none | 11 / 32 | slightly fewer exit mistakes than the manual cars |
| McLaren 1991 | manual | none | 9 / 32 | as 1988 and 1990 |
| Jordan 1991 | manual | none | 10 / 31 | less power (about 650 hp), so fewer exit mistakes than the McLarens |
| Williams 1992 | paddles | **yes** | 5 / 32 | clean exits |
| Benetton 1994 | paddles | banned | 4 / 30 | more exit mistakes, average dirty air |
| Benetton 1995 | paddles | banned | 2 / 34 | same, a little calmer |
| Williams 1996 | paddles | banned | 4 / 32 | hardest to follow |
| McLaren 1998 | paddles | banned | 5 / 32 | narrow car, grooved tyres: more exit mistakes, hard to follow |
| Ferrari 2000 | paddles | banned | 5 / 34 | same direction, milder |
| Williams 2003 | paddles | **yes** | 2 / 32 | clean exits |
| Ferrari 2004 | paddles | **yes** | 0 / 36 | clean exits, hard to follow |
| Renault 2006 | paddles | **yes** | 3 / 36 | cleanest exits |
| Ferrari 2007 | paddles | **yes** | 3 / 33 | cleanest exits, hard to follow |
| McLaren 2008 | paddles | banned again | 3 / 36 | more mistakes, hardest to follow |
| Brawn 2009 | paddles | banned | 1 / 34 | slicks: fewer mistakes than 2008 |
| Red Bull, McLaren, Ferrari 2010 | paddles | banned | 2, 3, 1 / 38 | easier to follow than 2008-09 |

The exact factors are judgement: the direction and order come from the facts below, the sizes are kept moderate (0.70 to 1.45 of stock).
Manual gearboxes cannot be simulated: the AI has no missed-shift setting. They count as a bigger exit mistake.

## Racing by year
Passes per race ([Autosport](https://www.autosport.com/f1/news/how-drs-has-skewed-formula-1s-overtaking-records-5026023/5026023/)):
1990 30.9, 1991 30.9, 1992 25.4, 1994 18.1, 1995 17.5, 1996 11.6, 1998 12.9, 2000 16.4, 2003 18.9, 2004 16.2, 2006 16.2, 2007 15.9, 2008 14.8, 2009 13.2, 2010 23.8.
There is no figure for 1988; it uses 1990's. These numbers also depend on grid size, refuelling (1994-2009) and reliability, so they are used only as an order.

Retirements per 20 starters (computed from race results; mechanical / accident): 1988 8.1/1.8, 1990 7.3/2.7, 1992 6.7/3.5, 1994 6.1/4.4, 1996 5.6/4.3, 2000 5.0/3.1,
2004 3.4/2.0, 2008 1.9/2.8, 2010 3.2/1.9, 2020 1.8/1.4. The mod's shared limit of 0 to 2 breakdowns in a 25% race is close to a quarter of a 1988 race.
In a full-length race with the older cars the shared limit of 3 is too low.

## Track by track
Place changes per race away from the pits, from lap charts, for 1996-2004, 2005-10 and 2017-20. No lap charts exist before 1996. They count position swaps, not
only clean passes. Tracks without a history with these cars say so.

| Track | 1996-2004 | 2005-10 | 2017-20 | With classic cars |
|---|---|---|---|---|
| Melbourne | 13 | 21 | 6 | Easier than today: T1, T3 and T13 all work |
| Bahrain | 12 | 16 | 36 | T1 and T4 only; today's extra passes come from DRS |
| Shanghai | 13 | 53 | 50 | Hairpin at the end of the long straight; several of these races were wet |
| Barcelona | 9 | 9 | 16 | Following through the fast corners kills it; T1 or nothing |
| Monaco | 4 | 12 | 3 | Same as today; pressure and errors decide it |
| Montreal | 14 | 23 | 23 | Hairpin and last chicane; hard on brakes |
| Paul Ricard | - | - | - | Last classic-era race 1990; no comparable data |
| Austria | 31 | - | 34 | T3 and T4 were passing spots before DRS too |
| Silverstone | 33 | 17 | 26 | Today's Arena section and Loop came in 2010-11 |
| Hungary | 9 | 12 | 21 | Classic train: T1 is the only place |
| Spa | 22 | 40 | 37 | Slipstream to Les Combes; suits the tow setting |
| Monza | 15 | 11 | 51 | Big change: without DRS far fewer passes |
| Singapore | - | 46 | 26 | From 2008 only |
| Suzuka | 11 | 13 | 37 | Last chicane first, T1 second |
| Interlagos | 33 | 18 | 37 | T1 and T4 in every era |
| Abu Dhabi | - | 8 | 26 | Two races, almost no passing without DRS |
| Zandvoort, Mexico | - | - | - | Raced on older layouts (to 1985, and 1986-92) |
| Austin, Sochi, Baku, Hanoi | - | - | - | No classic-era race; passes go to the longest straight's braking zone |

The passing places are the same braking zones in both eras, so the open zones from the main mod fit classics as well. What differs is how close a car can follow,
and that is set per car.

## Sources
- [Traction control history](https://racingnews365.com/traction-control-in-f1-a-short-history), [return at Spain 2001, ban from 2008](https://www.racefans.net/?p=3592),
  [1994 ban and the Benetton case](https://en.wikipedia.org/wiki/Allegations_of_cheating_during_the_1994_Formula_One_World_Championship)
- [McLaren MP4/6 manual gearbox](https://en.wikipedia.org/wiki/McLaren_MP4/6), [MP4/7A first semi-automatic McLaren](https://en.wikipedia.org/wiki/McLaren_MP4/7A),
  [Jordan 191](https://en.wikipedia.org/wiki/Jordan_191), [Williams FW14B](https://en.wikipedia.org/wiki/Williams_FW14)
- [2009 rules, slicks and wakes](https://www.formula1.com/en/latest/article/re-writing-the-f1-rulebook-part-4-cleaner-cars-kers-and-the-return-of-slicks.1NUrjfG83a6aE0QSuAkGK8)
- Results 1950-2020: [formula1-race-results](https://huggingface.co/datasets/EduDevCommons/formula1-race-results); lap charts:
  [formula1-world-championship-history](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history)
- Not looked up car by car, general knowledge: paddle gearboxes on the 1990 Ferrari and the 1994-2010 cars, layout history, and the remarks in the last column.
