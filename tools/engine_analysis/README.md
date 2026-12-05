# Engine analysis scripts (static, read only)

These produced `docs/ENGINE_AI_REFERENCE.md` and `data/engine/*`. They never modify the game.
Needs Python 3 with `capstone` and `numpy`, and gcc for `fnvs.c`. Run them in a scratch folder.

1. `F1_EXE=path\to\F1_2021_dx12.exe` (the 465 MB exe; only the readable code and data sections are used, the
   Denuvo `.trace` section can be zeroed to save space).
2. `python dump_all.py K 4` for K = 0..3, then concatenate `asm_*.txt` into `asm.txt` (linear disassembly of all
   125,077 functions from the exception table, RIP-relative targets resolved).
3. `python getters.py` -> `sites.pkl`: every place a dotted key name is passed to a lookup function.
4. `python stores.py` -> where each looked-up slot pointer is stored (loader layouts, `offs.pkl`).
5. `python derefs2.py` -> every `slot -> record -> value(+8)` read in the code.
6. `python attrib2.py` -> which key each read belongs to (via the AI car block offsets `+0x198` car, `+0x1A0..+0x3C8`
   driver, `+0x3D0` global) -> `readers.json`.
7. Names: `F1_GAMEDB=...gamedatabases.bin python names.py` then `python resolve.py` (needs `gcc -O2 -o fnvs fnvs.c`):
   brute-forces FNV-1a 64 names from exe strings, prefixes and array indices. Output went to `tools/gamedb/names.txt`.
8. `python build_catalogue.py path\to\gamedatabases.bin` -> `data/engine/ai_key_catalogue.csv/.json`,
   `ai_other_tables.csv` (uses `ai_key_notes.py`, `slot_offsets.json`, `data/engine/readers.json`).

Addresses are for build 1.18.874931 (fixed image base 0x140000000).
