# F1 2021 AI racecraft overhaul (beta)

A mod for **F1 2021 (PC, offline single-player only)** that makes the AI race more like real drivers: aware of other
cars, with distinct personalities, natural mistakes, occasional contact and mechanical trouble, and no cheating.
It edits the game's own AI database (and a few per-track AI zone files). It is a **beta**: it has been built and
checked by script, but only partly raced in the game, so expect rough edges and please report what feels wrong.
**Never use modified files online.**

**F1 2020** has its own version of this mod in [`f1_2020/`](f1_2020/README.md), with its own release zip, installer and backups.

## Requirements
- F1 2021 for PC, build **1.18.874931** (any install folder: the tools ask where yours is).
- Windows 10 or 11. Nothing else to install: Python 3.12 (in `tools/python`) and zstd (in `tools/bin`) come with the release zip and are used only from the mod's own folder. Nothing is installed on Windows.
- Cloning this repo does not include `tools/python` (a git-ignored binary): use the release zip to run the mod.

## Install (about two minutes)
1. Close F1 2021.
2. Download and unzip the release (or clone this repo) somewhere, for example `F:\Projects\F1 Mod`. Make sure the folder is not read-only.
3. Double-click **`INSTALL.bat`**. It asks for your F1 2021 folder (the one that holds `F1_2021_dx12.exe`): type or paste it and press Enter. The folder is saved in `mod_config.json` (never committed) and offered as the default next time, and RESTORE and COLLECT use the same one. Wait for `check_overhaul: OK` and the final status. The first run backs up your original game database and any track file it changes into a `backups` folder next to the scripts (about 5 GB, because the track files are big).
4. Start the game and race. Use an AI Difficulty slider of **100 or lower** (see below). Race length 25% was the tuning target.
5. To undo everything, close the game and double-click **`RESTORE.bat`** (it asks for the same folder). Verifying the game files in Steam also restores the originals. To remove the mod completely, run `RESTORE.bat` and then delete the mod's folder: nothing else was installed.

Installing again never stacks: every install starts from the backed-up original. To update, unzip the new version over the old folder. A new folder works too: `INSTALL.bat` finds the earlier copy next to it (or asks where it is), puts your original files back from there and then installs.

## What it does (v1 to v12.2)
**Awareness and racing room**
- AI looks further ahead, keeps a bigger safety bubble, leaves a car's width when defending, and gives more room side by side and when pulling out.
- v11: AI checks more carefully for a car beside or behind before it pulls out to pass or defend (earlier versions had this setting the wrong way round).
- AI gives way to faster cars earlier (lapped cars, and you on a flying lap in practice and qualifying).
- v10.1: fixes a random game crash introduced in v5 (run-off setting returned to stock).
- v10: AI tyre wear 1.3, distinct pit strategy and safety-car stop windows for the 2021 newcomers, damaged wings cost the AI more pace, slipperier marbles off the racing line.
- **v12.1 fixes a mistake in v9 to v12: those versions stopped the AI from passing at the main overtaking spots** (Bahrain T1 and T4, Monza T1 and so on). Passing is open there again.
- Researched zones: walled and blind sections where nobody passes are kept closed. v12: every spot checked against measured corner positions and real passing rates.
- v8: AI brakes earlier when it closes on a slower car (fewer rear-end hits), gives more room to a car diving alongside, and a car forced off line gives up slides sooner and can lock up more often.

**Drivers and variety**
- 114 drivers have personalities (attack, risk, defend, consistency, starts, ERS use, wet skill) based on real form. It also covers legends and F2 drivers, and replaces placeholder ratings for Tsunoda, Schumacher and Mazepin.
- v12.2: attack and defence re-checked against who each driver passed, so big overtake totals from slower cars no longer count in full (Vettel, Ricciardo, Stroll and others toned down; Norris and Gasly up).
- Wet, slide and throttle confidence scale with each driver's control; drivers pounce on a rival's mistake at different speeds.
- Bigger in-race pace swings, more varied lines and corner-exit slides. No two races are the same.

**Mistakes, contact and failures (nothing scripted)**
- Scripted AI spin-outs are off. Instead, braking close to a rival can cause a lock-up, with odds set per track and higher on lap 1. What happens next (running wide, contact) is left to the physics.
- Mechanical failures are random: none, one or two cars in a 25% race, up to three in a full race, on a random lap. Contact damage can add more. Races under 10 laps have none (stock rule).
- Slow punctures and short power losses are random too. Stock gives nearly every race exactly one slow puncture.
- AI traction control is 10% weaker so exits show some wheelspin.

**Track zones** (installed by INSTALL.bat)
- The original game's bans are lifted at real overtaking spots: Monza (Roggia, Ascari), Montreal (final chicane, T1), Suzuka (T1), Shanghai (T1 to T3), Monaco (chicane after the tunnel), Abu Dhabi (hairpin).

**Tools**: a UDP race logger and comparison scripts, a guided comparison of the original game against the overhaul (`COLLECT_DATA.bat`), unattended AI-only test races, and the research and engine analysis behind it (see `docs/`).

## About "no cheating AI" and the slider
AI pace in this game comes from a target lap time set by the AI Difficulty slider, not from raw car and driver stats. At slider **100 or lower** AI cars get no weight bonus on any track; above 100 they get 3 to 6% lighter, so keep it at 100 or below. No catch-up (rubber-band) setting was found in the AI or difficulty data, and the AI-only help that exists (traction control) is reduced. Whether AI ERS is unlimited is decided in game code and cannot be checked or changed.

## Known limits
- No setting exists to stop the AI attacking in practice and qualifying; only the earlier yielding above.
- Dirty air and slipstream strength live in the car physics files and are not edited.
- Pit strategy and safety-car restart variety are not reachable (the strategy settings only drive your race engineer's advice).
- Which car fails and when is a random draw inside the game; the mod sets how many there can be.
- v8 to v12.2 have not been raced in a measured test yet. Report anything odd, including a crash on a track load (then run `RESTORE.bat`).

## Files
| File | What it does |
|---|---|
| `INSTALL.bat` | Asks for your F1 2021 folder (remembered in `mod_config.json`), then installs the overhaul (database changes and track zones), with backups |
| `RESTORE.bat` | Puts the original game database and track files back |
| `COLLECT_DATA.bat` | Guided test: original game against the overhaul on Bahrain and Monza at 25% length, with the race logger. Leaves the game as it found it |

| Path | What |
|---|---|
| tools/overhaul.py | The one install / restore / status recipe |
| tools/gamefolder.py | Asks for the F1 2021 folder (checks `F1_2021_dx12.exe`), saves it in `mod_config.json` (gitignored) |
| mod/gamedb/ | The overhaul: racecraft.txt, personality_traits.csv + driver_base_ratings.csv (-> personalities.txt), variety.txt, natural_mistakes.txt, organic.txt, tyres_pit_damage.txt |
| tools/gamedb/ | Decode, patch, install and restore the game database; personalities generator; rules check |
| tools/build_zones.py, install_zones.py, balanced_rules.json | Track zone files: build, install with backups and SHA-256, uninstall (pass your F1 2021 folder as the first argument) |
| tools/race_logger.py, compare_runs.py, raw_measures.py, collect_data.py, autorace/ | Telemetry logger and test kits |
| tools/racecraft/, engine_analysis/, f1_2020/ | Live AI settings tool and research scripts |
| docs/ | OVERHAUL.md (what each version changed), DRIVER_PERSONALITIES.md, RACECRAFT_SETTINGS.md, ENGINE_AI_REFERENCE.md, TRACK_RESEARCH.md, TESTING.md |

No game files, extracted or patched archives, backups or third-party mods are in this repository. Everything game-derived is built locally from your own copy of F1 2021.
