# F1 2021 AI racecraft overhaul (offline, PC)

Research, tools and a first mod for making F1 2021's AI race harder and cleaner in single-player.
Offline only. Never use modified files online.

Full research findings and plan: see docs/PLAN.md and the project doc linked there.

## What it changes
- **The AI overhaul** (game database): AI awareness and room when racing side by side, per-driver personalities based
  on real 2021 form, more race-to-race variety, and mistakes that come from racing pressure instead of scripts or lap
  counters. Details: docs/OVERHAUL.md, docs/DRIVER_PERSONALITIES.md, docs/RACECRAFT_SETTINGS.md.
- **Track zone mod** (optional): lifts the stock per-track "no overtaking / no blocking" zones where real racing happens.
- **Race logger**: reads the game's UDP telemetry and records contact, overtakes, battles, side-by-side time,
  retirements and AI lap pace.

## What you double-click (Windows, needs only Python 3)
| File | What it does |
|---|---|
| `INSTALL.bat` | Installs the AI overhaul (the current version, see docs/OVERHAUL.md). Backs up the original game database first. |
| `RESTORE.bat` | Puts the original game files back: the game database and any track files this project changed. |
| `COLLECT_DATA.bat` | The AI Difficulty slider test on Bahrain: guides you race by race, logs each race, restores the originals when it stops (docs/DIFFICULTY_SLIDER.md). |

Close F1 2021 before any of them. That is the whole set: there is only ever one version of the overhaul here. A new
version replaces the files in `mod/gamedb/` in place (old versions stay in git history), so no new installers appear.

## Repository layout
| Path | What |
|---|---|
| tools/overhaul.py | The one install / restore / status recipe (INSTALL.bat and RESTORE.bat call it) |
| mod/gamedb/ | The overhaul: racecraft.txt, personality_traits.csv + driver_base_ratings.csv (-> personalities.txt), variety.txt, natural_mistakes.txt, organic.txt; stock_racecraft_values.txt for reference |
| tools/gamedb/gamedb.py | Decode, patch, install and restore gamedatabases.bin (all AI and driver data) |
| tools/gamedb/personalities.py | Turns the traits table into mod/gamedb/personalities.txt |
| tools/gamedb/check_overhaul.py | Rules check on a full build (nothing scripted or lap-gated, human slot untouched, values in range) |
| tools/collect_data.py | The guided test kit behind COLLECT_DATA.bat |
| tools/race_logger.py, tools/compare_runs.py | UDP telemetry logger for test races, and the comparison table |
| tools/autorace/ | Unattended AI-only test races (`python tools\autorace\autorace.py run --presets stock,overhaul`), needs Pillow and psutil |
| tools/racecraft/f1_racecraft.py | Read/change the global AI settings in the running game (check, dump, apply, restore; memory only) |
| tools/erp_extract.py, bxml.py, erp_patch.py | Read and patch EGO `.erp` archives and binary XML |
| tools/build_zones.py, install_zones.py | Per-track AI zone files: build a preset from your install, install with backups + SHA-256, uninstall |
| mod/zones_*/ | Per-track zone change lists (`*_changes.txt`, `manifest.tsv`); built binaries are not committed |
| tools/engine_analysis/, tools/f1_2020/ | Research scripts (what code reads each AI key; F1 2020 comparison) |
| data/, docs/ | Research data and write-ups (docs/TESTING.md: test scenarios A-J) |

No game files, extracted or patched archives, backups or third-party mods are in this repository.
Everything game-derived is rebuilt locally from your own copy of F1 2021 (build 1.18.874931 tested).

## Track zone mod (optional, not part of INSTALL.bat)
Each track's `trackmarkup` file has zones where AI blocking or overtaking is turned off. Presets: `open` (removes the
stock "Disable" zones), `balanced` (lifted only at real overtaking spots, rules in tools/balanced_rules.json),
`pressure` (experimental). Needs the `zstd` tool to build.
```
python tools/build_zones.py "F:\Games\F1 2021" balanced mod/zones_balanced
python tools/install_zones.py install "F:\Games\F1 2021" mod/zones_balanced all
```
RESTORE.bat puts the original track files back (Steam file verification also restores everything).
