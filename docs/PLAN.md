# Plan summary

Full write-up (findings, parameter tables, test plan): https://claude.ai/artifact/PgReVBmchY8PSD9ABKaTxM

## Levers found in F1 2021
| Lever | Where | Status |
|---|---|---|
| Per-track AI blocking/overtaking zones | environment_package/tracks/<track>/..._common.erp > trackmarkup | Editable. v1 mod built and installed on 3 tracks |
| Scripted wheel lock-up zones | same trackmarkup (canned_event_wheel_lockup) | Editable |
| AI pace curves | f1_2021_vehicle_package/ai/<team>/<tier>/vehicle_performance.erp | Editable container, undocumented binary |
| Slipstream, dirty air, DRS, damage | team .vtf in teams/<team>/wep/<team>.erp | Editable (proven by community mods) |
| Driver stats (aggression, control, mistakes...) | game_package/gamedatabases/gamedatabases.bin | Editor for F1 2021 not confirmed |
| Global racecraft settings (~200 keys, plus per-car and per-driver blocks) | loaded from game.dat into one in-memory hash table | Found (docs/RACECRAFT_SETTINGS.md); runtime patcher built, live test pending |

## Phases
0. Baseline races with the logger (stock)
1. Reach global racecraft values (runtime memory)
2. Collision avoidance without timidity (awareness, danger space, leave-space, divebomb limits)
3. Grid-wide battles (zones, slipstream/dirty air, AI drafting)
4. Driver personalities (database stats)
5. Believable mistakes and incidents (lock-up zones, exit fallibility)
6. Optional exe-level hook for per-driver racecraft
