# F1 2021 AI racecraft overhaul (offline, PC)

Research, tools and a first mod for making F1 2021's AI race harder and cleaner in single-player.
Offline only. Never use modified files online.

Full research findings and plan: see docs/PLAN.md and the project doc linked there.

## What works today
- **Per-track AI zone mod (v1).** Each track's `trackmarkup` file has zones where AI blocking or
  overtaking is turned off. `build_zones.py` rebuilds those files from your own install with a preset:
  - `open`: removes the stock "Disable" on blocking/overtaking (blue-flag zones untouched)
  - `balanced`: stock restrictions kept in corners, chicanes and street sections; lifted or trimmed only at real
    overtaking/defending spots at the end of straights (Monza Roggia/Ascari, Montreal final chicane and main straight,
    Abu Dhabi back straight, Suzuka turn 1). Rules and reasons: tools/balanced_rules.json
  - The track's wheel lock-up zones are kept. Their race lock-ups are pressure-based (only when braking near a rival), which the natural-mistakes preset depends on. `--remove-lockups` strips them.
  - `pressure`: experimental, whole-lap `block/overtake=Pressure` copied from the F1 22 Improved AI mod (unconfirmed in F1 2021)
- **Race logger.** Reads the game's UDP telemetry and records contact, overtakes, battles, side-by-side time and retirements.

- **Global racecraft settings (new, experimental).** The ~200 AI settings (awareness, blocking, overtaking,
  drafting, per-driver behaviour) live in one in-memory table loaded from `gamedatabases.bin`. `tools/racecraft/f1_racecraft.py`
  reads and changes them while the game runs (offline, memory only, nothing on disk changes). Findings and format:
  docs/RACECRAFT_SETTINGS.md. Not yet confirmed against the live game.

## Repository layout
| Path | What |
|---|---|
| tools/erp_extract.py | Read and extract resources from EGO `.erp` archives |
| tools/bxml.py | Read/write EGO binary XML (round-trips byte for byte) |
| tools/erp_patch.py | Replace one resource in an ERP (appends data, repoints one entry, updates MD5) |
| tools/build_zones.py | Build modified zone files for a preset from your install |
| tools/install_zones.py | Install with backups + SHA-256, uninstall, status |
| tools/race_logger.py | UDP telemetry logger for test races |
| tools/track_files.tsv | Which archive holds each track's zone file |
| mod/zones_*/ | Per-track change lists (`*_changes.txt`, `manifest.tsv`); built binaries are not committed |
| tools/racecraft/f1_racecraft.py | Read/change the global AI settings in the running game (check, dump, set, apply, restore) |
| tools/gamedb/gamedb.py | Decode, patch, install and restore gamedatabases.bin (all AI and driver data) |
| tools/gamedb/personalities.py | Turns mod/gamedb/personality_traits.csv into mod/gamedb/personalities_v1.txt |
| mod/gamedb/personality_*.txt/.csv | Per-driver personalities (docs/DRIVER_PERSONALITIES.md) |
| mod/gamedb/racecraft_*.txt | Global and car-type racecraft presets (stock values in stock_racecraft_values.txt) |
| docs/TRACK_RESEARCH.md | Real overtaking, contact and mistake spots for all 24 tracks, with sources |
| data/track_spots.tsv | Hand-edited track research (spots tied to game zone anchors) |
| data/track_zones.csv/.json | Same research as numeric lap-fraction zones with suggested block/overtake values |
| data/stock_track_anchors.json | Lap positions of the stock DRS, braking, corner and AI override zones (numbers only) |
| tools/build_track_table.py | Rebuilds track_zones.csv/.json and the track tables in docs/TRACK_RESEARCH.md |
| TESTING.md | Test session guide (scenarios A-J) |
| RESTORE_ORIGINAL_FILES.bat | Puts every backed-up original back |
| START_RACE_LOGGER.bat | Starts the logger on Windows |

No game files, extracted or patched archives, backups or third-party mods are in this repository.
Everything game-derived is rebuilt locally from your own copy of F1 2021 (build 1.18.874931 tested).

## Setup
Python 3 and the `zstd` command line tool on PATH.

## Build and install (example: open preset on three test tracks)
```
python tools/build_zones.py "F:\Games\F1 2021" open mod/zones_open
python tools/install_zones.py install "F:\Games\F1 2021" mod/zones_open bahrain monza hungaroring
```
Originals are copied to `backups/` first. Patched archives keep all original data byte-identical
except the one zone entry.

## One-click (Windows, needs only Python)
- INSTALL_OPEN_ALL_TRACKS.bat / INSTALL_BALANCED_ALL_TRACKS.bat: back up and patch all 24 tracks
- RESTORE_ORIGINAL_FILES.bat: put every original back
- INSTALL_FULL_OVERHAUL.bat: aware racecraft + personalities + natural mistakes in one install
- INSTALL_FULL_OVERHAUL_V2.bat / INSTALL_FULL_OVERHAUL_V3.bat: the v2 and v3 refinements (v3 = v2 + real-form ratings for Tsunoda, Mick Schumacher and Mazepin + bigger in-race pace swings, line variety and exit slides from F1 2020's values; see docs/PRESETS_V3.md)
- INSTALL_RACECRAFT_AWARE.bat: back up gamedatabases.bin and install the aware racecraft preset (game closed); RESTORE_GAME_DATABASE.bat puts the original back
- INSTALL_PERSONALITIES.bat / INSTALL_RACECRAFT_AND_PERSONALITIES.bat: install driver personalities alone or with the aware preset (one install replaces the previous one)
- RACECRAFT_DUMP.bat / RACECRAFT_APPLY.bat / RACECRAFT_RESTORE.bat: read, change, undo the global AI settings in the running game
- COLLECT_DIFFICULTY.bat: AI Difficulty slider test (v2 overhaul at 60/80/100 on Bahrain, plus a stock control), see docs/DIFFICULTY_SLIDER.md
- START_RACE_LOGGER.bat: log one race; COMPARE_RESULTS.bat: stock vs modded table (logs/comparison.md)

`build_zones.py` writes pre-compressed `.zst` files next to each zone file, so installing does not need zstd.

## Restore
```
python tools/install_zones.py uninstall "F:\Games\F1 2021"
```
or double-click RESTORE_ORIGINAL_FILES.bat. Steam/installer file verification also restores everything.

## Test
See TESTING.md.
