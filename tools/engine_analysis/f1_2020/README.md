# F1 2020 exe analysis (static, read only)

Scripts that produced `data/f1_2020/key_readers_2020.csv`, `loader_slots_2020.csv` and `strings_2020_keys.tsv`
from `F1_2020_dx12.exe` (built 2021-05-17, no Denuvo). They never modify the game. Python 3 with `capstone`.
They reuse `egodis.py`, `load.py`, `getters.py` and `derefs2.py` from `tools/engine_analysis/`: copy those next to these
files and run everything in a scratch folder with `F1_EXE=path\to\F1_2020_dx12.exe`.

1. `python dump_all.py K 4` for K = 0..3, then concatenate `asm_*.txt` into `asm.txt` (115,982 functions; `funcs.py`
   reads the 2020 exception table at RVA 0x2F04000).
2. `python xref.py` -> `refs.pkl`, `strs.pkl` (every referenced string and the functions that use it).
3. `python loaders3.py` -> `loaders3.pkl`: for every loader, which key's slot goes to which struct offset
   (lookup functions 0x14137F900, 0x1418E6D40, 0x1418E78C0).
4. `python attrib20.py` builds the three blocks (car config, driver config, heat vision) from the loaders, then
   `python derefs2.py` (from the 2021 folder), `python attrib21.py`, `python attrib24.py`, `python build_table.py`.

AI car layout in 2020 (verified in the AI car set-up loop at 0x1401E84F6): `+0x198` pointer to the car config block
(vehicle `+0x230`), `+0x1A0..+0x3A7` copy of the driver's 65 config slots (driver record `+0xC310`), `+0x3A8` pointer
to the heat vision block (AI manager `+0x1A0`). Same scheme as F1 2021, which has 70 driver slots and heat vision at `+0x3D0`.
A read counts as traced only when it goes through one of those pointers inside the AI code (0x140190000-0x140262000);
per-driver reads also need the function to use the AI car's `+0x198` or `+0x3A8`. Other matches are listed as unverified candidates.
