# Test session guide

Goal: compare stock and modded AI on the same race, with numbers from the race logger.

## One-time setup
1. Install Python 3 for Windows from python.org (tick "Add python.exe to PATH"). Install zstd only if you want to rebuild the mod yourself.
2. In F1 2021: Settings > Telemetry Settings: UDP Telemetry On, Broadcast Off, IP 127.0.0.1, Port 20777, Send Rate 20Hz, Format 2021.

## Fixed race setup (keep identical for every run)
Grand Prix mode, same team and car, AI difficulty unchanged, damage Simulation, 25% race length,
dry weather (wet only for scenario G), same assists, same grid slot (start P10).
Tracks: Bahrain and Monza (COLLECT_DATA.bat), others by hand.

## Each run
The easy way is COLLECT_DATA.bat: it installs each setup, runs the logger and files the results for you.
For a one-off race by hand:
1. Run `python tools\race_logger.py LABEL` in the project folder, with a label such as `stock` or `overhaul`.
2. Race (or spectate from the pit lane / retire into spectator view for AI-only scenarios).
3. The logger saves when the chequered flag session ends, or press Ctrl+C. Files go to logs/.
4. Save the replay if anything odd happens and note the lap.

Stock runs: run RESTORE.bat first, then INSTALL.bat again after.
Do at least 2 runs per track per configuration.

## What to watch (scenarios)
| | What to look for |
|---|---|
| A | AI passing you: does it hit you or give room? |
| B | You passing: does the defender leave a car width? |
| C | Two AI side by side: contact or clean? |
| D | Lap 1 turn 1 and trains of 3+ cars |
| E | Rear-ending slower cars in traffic |
| F | Lunges from far back: realistic or divebomb? |
| G | One wet race: caution, spins |
| H | Stop on track after a crest (spectate): do others avoid you? |
| I | Battles lasting several corners or laps |
| J | Logger summary: contacts, overtakes, battles, retirements |

Send Claude the logs/ folder contents (or just say "logs are in") plus anything you noticed.
