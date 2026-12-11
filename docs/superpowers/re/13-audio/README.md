# 13 — Audio inventory

Static inventory of every audio container in the extracted NTSC `SCUS-97401` tree. No game was
run; no audio payload is copied into this repository.

## Result in one table

| Group | Banks | XB files | Entries | `.hd` | `.sq` | `.bd` | Body bytes | Owners |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `BGM` (course/system tracks) | 34 | 65 | 100 | 33 | 33 | 34 | 11,735,616 | 16 |
| `MENU_BGM` (`MENU/M_SND`) | 39 | 39 | 117 | 39 | 39 | 39 | 13,619,824 | 15 |
| `SE` (`MESE1`) | 1 | 1 | 2 | 1 | 0 | 1 | 381,680 | 1 |
| `PC_GAME` (character gameplay) | 840 | 840 | 1,728 | 864 | 0 | 864 | 26,098,688 | 24 |
| `PC_HONOR` (character honor) | 48 | 48 | 96 | 48 | 0 | 48 | 4,280,480 | 24 |
| `CA_HONOR` (caddie) | 30 | 30 | 60 | 30 | 0 | 30 | 4,925,312 | 10 |
| `MENU_VOICE` (`MEPC`/`TST`) | 48 | 48 | 2,256 | 1,128 | 0 | 1,128 | 34,794,208 | 24 |
| **Total** | **1,040** | **1,071** | **4,359** | **2,143** | **72** | **2,144** | **95,835,808** | — |

`1,039` paired banks have an `.hd` header whose declared body size equals the matching `.bd`
entry size exactly; **0 mismatches**. `1,040` bank rows are in `audio.csv`; the only body-only
bank is `BGM/J_ALL` (the jingle). Every `.hd` entry starts with `SShd` at `+0x0C` (2,143/2,143);
every `.sq` entry starts with `SSsq` at `+0x0C` (72/72).

## Files

| File | What it is |
|---|---|
| `audio.csv` | One row per bank/track with group, files, entry counts, format, owner, variant, trigger, trigger confidence, and the body-size match check. |
| `audio-summary.csv` | The group totals above. |
| `audio-entries.csv` | One row per XB entry (4,359 rows): bank, path, index, entry name, codec type, size, suffix, and `SShd`/`SSsq` magic. |
| `triggers.md` | Static trigger evidence: every path template, its GAME address and referencing function, plus the audio stack/module list and the unresolved gaps. |
| `tools/inventory_audio.py` | Reproducible inventory. It imports `Easter Eggs/tools/xb_extract.py`; it writes metadata only. |
| `tools/validate_audio.py` | Independent count/magic/owner/course-coverage checks over the generated CSVs and the disc tree. |

Run it from the repository root or this folder:

```bash
py -3 docs/superpowers/re/13-audio/tools/inventory_audio.py
```

It exits 0 and rewrites `audio.csv`, `audio-summary.csv`, and `audio-entries.csv`.

## Confirmed

- **1,071 audio XB files** in seven groups, all parsed with the existing XB decoder:
  `SND/BGM` (65), `SND/SE` (1), `SND/PC_GAME` (840), `SND/PC_HONOR` (48),
  `SND/CA_HONOR` (30), `MENU/M_SND` (39), `MENU/M_VOICE` (48).
- **24 character owners** and **10 caddie owners**, using the existing character/caddie
  inventories. `PC_GAME/ALL` is Allan and `PC_GAME/ZZZ` is Z; all 24 directory codes map to a
  character, so no bank is unowned.
- **24 × 35 `PC_GAME` files**: one `CO_`, one `JY_`, one `YA_`, 24 `SC_00..23`, and 8
  `VS_00..07` per character directory.
- **24 × 2 `PC_HONOR`** files (`HY_<code>1/2`) and **10 × 3 `CA_HONOR`** files
  (`CY_<code>1/2/3`). The caddie tier rule is confirmed in `FUN_0067E2A0`: tier
  `1..love+1`, love cap 2.
- **24 `MEPC` menu character banks** and **24 `TST` per-character bundles** (90 XB entries each,
  i.e. 45 `.hd`/`.bd` clips). A `TST` bundle is a complete per-character voice set, not a
  separate recording: 2 `MEPC` + 7 `JY` + 1 `YA` + 1 `CO` + 24 `SC` + 8 `VS` + 2 `HY` clips
  (Phoebe example: `TST00`).
- **Course BGM**: `C01_1`…`C14_2` (two tracks per course 01–14), `J_ALL` jingle, and the
  `S_04`/`S_05`/`S_06`/`S_09`/`S_11` system tracks. `MENU/M_SND` has `s_00..s_10` plus
  re-containered copies of all 28 course tracks; `s_04`, `s_05`, `s_06`, and `s_09` also appear
  in `M_SND` (`SND04/05/06/09`), while `s_11` is only in `SND/BGM`.
- **Course 15 uses `c14_2`**: `FUN_0055BB50` compares the course index to `0xF` and loads the
  literal `c14_2` at GAME `0x6BD170`; other courses use the `c%02d_%d` format at `0x6BD178`.
  `C14_2` remains course 14's second track by filename; the branch proves course 15 shares it.
  This closes the previous “course 15 has no BGM file” gap.
- **Static path templates** for character `jy`/`g`/generic voice, honor voice, caddie voice/SE,
  course BGM, menu BGM, `mese1`/`j_all`, `plse`/`mese2`, and `cp`/`co`/`sw`/`gaya` are quoted
  with addresses in `triggers.md`.

## Inferred

- The `_1`/`_2` suffix on course BGM is a two-variant course theme (front/back or normal/alternate);
  the exact counter is not named. The files and the format string are confirmed.
- `s_06` is the default/pre-round track loaded by `FUN_0055BB50` when `iRam006cd7b4 == 0`;
  `s_11` is loaded in a special branch. Their screen/state names are not proven.
- `s_04`/`s_05` are the mode/menu tracks selected by `FUN_00565890` (`uVar10` 4 or 5); the
  screen mapping is not proven.
- `CO`/`JY`/`YA` are character course/commentary, joy/celebration, and reaction banks; `SC` and
  `VS` are shot/result and VS-mode cue sets. The prefixes and files are confirmed; the event
  index is not.
- `TST00..23` are per-character sound-test/debug bundles (90 entries each); the runtime trigger
  is not proven.
- The `.bd` bodies are probably SPU2 ADPCM; the leading 16 zero bytes and the `SShd` body-size
  pairing are noted, but the codec is not decoded or proven.

## Unresolved (with next action)

1. **Exact event → cue mapping** for `SC_00..23`, `VS_00..07`, `CO/JY/YA`, and `plse`/`mese2`/
   `cp`/`co`/`sw`/`gaya`. Next: trace the index argument through `FUN_0058EA80`/
   `FUN_0058EB40`/`FUN_0055BB50`, or use one live breakpoint on the voice-channel call.
2. **Menu screen → `s_00..s_10`**: next is the `07-modes-flow` screen graph cross-reference and
   one focused `FUN_00565890` trace; no long replay.
3. **SE archive semantics**: `SND/SE` contains only `MESE1.XB`, while the code references
   `cp_%02d`, `co_%02d`, `sw_%02d`, `gaya/ga_%02d` paths with no matching top-level files. Next:
   inspect the `SShd` bank table/entry names inside `MESE1` and the `gaya`/`cad` directories in
   the extracted tree; do not assume the paths are files.
4. **`SShd` fields beyond size**: sample rate, loop points, ADPCM flags. Next: read the
   `FUN_002a8180`/`FUN_002a8240`/`FUN_002a8600` implementations and map the header offsets; the
   size words are already confirmed.
5. **Audio initialization chain**: boot loads `libsd.irx`, `sdrdrv.irx`, `sndn2drv.irx`; SYSTEM
   names `LIBSD.IRX`/`MODHSYN.IRX`/`MODMIDI.IRX`/`EZMIDI.IRX`/`SNDN2DRV.IRX`. The exact
   `sceSdInit`/RPC caller is not identified. Note: `_sceSDC` at `0x104670` is a cache-operation
   stub, not the audio init.

## Verification

- `py -3 tools/inventory_audio.py` → exit 0; **1,040** bank rows, **4,359** entry rows,
  **1,071** files.
- `py -3 tools/validate_audio.py` → exit 0. Its PASS line is
  `PASS audio inventory: 1040 banks, 4359 entries, 1071 files, 1039 paired banks, 0 mismatches`.
- Magic audit: **2,143/2,143** `SShd`, **72/72** `SSsq`, **2,144** `.bd` entries.
- Body-size audit: **1,039** paired banks match exactly; **0** mismatches; one body-only
  `J_ALL`.
- No game, replay, build, shared-file edit, or commit was performed. Audio payloads were not
  extracted into the repository; the tool reads them in memory and writes names/sizes only.

## Gaps owned

GAP-AUDIO-01 (P1), GAP-AUDIO-02 (P1), GAP-AUDIO-03 (P2) - register: `../00-index/gaps.md`.
