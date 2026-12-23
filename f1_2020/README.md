# F1 2020 AI overhaul v1.1 (beta)

The F1 2021 mod's idea, rebuilt for **F1 2020 (PC, offline single-player only)**: AI drivers that see each other, race hard
but leave room, make mistakes under pressure, and break down now and then. Nothing is scripted. Every value was checked
against F1 2020's own database and program code. **It has not been raced yet.** Never use modified files online.

## Install
1. Close F1 2020. Unzip the release into a folder that is not read-only. It needs about 2.5 GB free for the saved originals.
2. Double-click `INSTALL.bat`, then type or paste your F1 2020 folder (the one that holds `F1_2020_dx12.exe` or `F1_2020.exe`).
3. Wait for `check_overhaul: OK` and `Installed: overhaul v1.1`. Keep the AI difficulty slider at 100 or lower: above that the
   game makes AI cars lighter. 25% races were the tuning target.
4. To undo everything, close the game and double-click `RESTORE.bat`.

Nothing is installed on Windows. F1 2021 and its mod are not touched. Installing twice never stacks.

## What it changes (3763 database values, 11 track files)
**Awareness and room**
- The space the AI keeps around other cars was smallest in tight corners (0.25 of a car's width, 0.30 on straights), so cars
  turned in on each other at hairpins. It is now 0.40 and 0.33. F1 2021 made the same turn-around.
- Cars are noticed sooner, remembered longer, and checked more carefully before pulling out. More room side by side.
- Defending: the AI reacts to a car that is really closing, moves across more calmly and leaves more space.
- Following gaps grow with closing speed, so fewer rear-end hits, without hurting the slipstream.

**Drivers: the real 2020 grid**
- Traits for the 20 full-time drivers come from the 2020 season: places won and lost on lap 1 (Giovinazzi and Magnussen best,
  Bottas worst), passes made and suffered in the lap charts, retirements, penalty points, and season reviews. Turkey's
  wet race weighs in the wet trait. The other 82 driver slots (F2, former F1, invented drivers) have smaller differences.
- Pit strategy: Norris, Russell, Latifi and Albon had one shared placeholder; six more stopped at exactly the same tyre wear under a
  safety car, and Giovinazzi had a copy of Verstappen's numbers. All eleven now differ.

**Mistakes and failures**
- Lock-ups come from braking close to a rival, with odds per track. F1 2020 has no scripted AI spin-outs, so none to remove.
- Mechanical retirements are random: 0 to 2 in a 25% or 50% race, 0 to 3 in a full one. The real season had 29 in 17 races.
  Stock forced at least one at many tracks. A race can also have one random slow puncture or burst; stock has none.
- Damaged wings cost the AI more pace. Off the racing line there is a little less grip, for you too.

**Classic cars (new in v1.1)**
- Each of the 20 classic cars has its own AI settings, based on its season. Cars with real traction control (1992, 2003-07) leave corners
  cleanly. The others make more mistakes on the throttle, most of all the manual-gearbox McLarens of 1988-91.
- Following closely is easiest in the 1988-92 cars and hardest in 1996-98 and 2008, in the order of real passes per race.
- Tyres on the four short layouts now last the right number of laps for classics (yours too), and the 1994 Benetton loses the DRS it never had.
- Passing zones, lock-up odds and the number of breakdowns are shared by all cars in this game, so they are the same as in modern races.
  Modern cars are exactly as in v1. Facts and sources: `docs/F1_2020_CLASSICS.md` in the repository.

**Tracks**
- F1 2020 bans passing or defending at real passing spots on six circuits, exactly like F1 2021: Monza Roggia and Ascari, Montreal's final
  chicane and turn 1, Suzuka turn 1 (also on Suzuka East), Shanghai turn 1, Monaco's Nouvelle chicane and Abu Dhabi's back
  straight. Those are open where real drivers go for it.
- Seven walled or blind places are closed to passing: Baku castle, Melbourne T11-T12, Monaco swimming pool, Singapore T10,
  Pouhon, Blanchimont and the Degners.
- The other 15 layouts have nothing to correct and their files are left alone. Hanoi never held a race, so there is nothing to
  base zones on; the AI may pass anywhere there, as in the original.

## What F1 2020 does not have
The yield-to-a-flying-lap setting, the traction fallibility settings and Imola, Portimao and Jeddah exist only in F1 2021.
F1 2020 already has wider lines, bigger exit slides and bigger pace swings, so `organic.txt` is not needed.
What the zone values Left and Right do, and whether the AI holds back in practice, is not known. They are not used.
How this copy of F1 2020 starts is also not checked; try it before installing.

## Sources
- Season data: [formula1-world-championship-history](https://huggingface.co/datasets/open-data-benchmarks/formula1-world-championship-history)
  (lap charts, pit stops) and [formula1-race-results](https://huggingface.co/datasets/EduDevCommons/formula1-race-results) (retirement causes).
  Position changes count only when neither car was in a pit window, so they are close to, not equal to, passes on track.
- [First-lap places 2020](https://www.gpblog.com/en/news/red-bull-honda-had-bad-starts-in-f1-2020-but-some-did-even-worse.html),
  [penalty points 2020](https://www.autosport.com/f1/news/154405/how-drivers-fared-in-f1-2020-penalty-points-ranking),
  [class of 2020](https://www.espn.co.uk/f1/story/_/id/30518094/ranking-f1-class-2020),
  [each driver's low point](https://www.the-race.com/formula-1/every-f1-drivers-2020-low-point).
- Track spots: `docs/TRACK_RESEARCH.md` in the repository. Every braking, corner and DRS zone shared by both games sits at the same lap position
  (one Sochi DRS start differs), so the F1 2021 research applies directly.

## Files
`mod/gamedb/` holds the settings (each line says why), `personality_traits.csv` is the driver table you can edit, `data/` holds the track
tables. The scripts are the F1 2021 mod's, in `tools/`; `tools/game.py` holds what differs between the games.
