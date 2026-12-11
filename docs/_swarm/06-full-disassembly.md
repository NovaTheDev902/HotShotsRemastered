# 06 · Full Disassembley

Scope: `Full Disassembley/` — 30,745 files, ~2.83 GB (2,829 MiB). Read-only survey.

## Purpose

The master reverse-engineering corpus for the retail disc: a complete ISO filesystem
extraction, Ghidra disassembly/decompilation of the boot ELF, GUI ELF and all six
`ZZBIN` overlays, recovered symbol/label tables, PS2Recomp recompiler output, and
headless-analysis logs. Everything in the port (`port/work/hotshots-generated`,
`port/outputs/.../native`) ultimately derives from this folder plus the ISO. It is a
workbench, not a deliverable: 2.4 GB of it is the disc itself, the rest is
machine-generated analysis.

## Inventory

| Directory | Files | Size | Purpose |
|---|---:|---:|---|
| `00-workflow/` | 0 | 0 MB | **Empty.** README calls it "workflow scripts and notes". |
| `01-iso-extraction/` | 6,176 | 2,385.8 MB | Full disc tree + `manifest.json` (SHA-256 of 6,174 payload files) + `disc-inventory.json` (LBA table). |
| `02-boot-SCUS_974.01/` | 2,818 | 9.9 MB | Boot ELF copy, `disassembly.txt` (5.3 MB), `functions.csv`, `overlay-references.txt`, `selected-decompiled.c`, `decompiled-all/` (2,812 `.c`), `decompile-index.csv`. |
| `03-gui-NTGUI2.ELF/` | 3,018 | 9.1 MB | GUI ELF copy, `decompiled-all/` (3,012 `.c`), `decompile-index.csv`, `ghidra-ntgui/` (disassembly 4.1 MB, functions CSV, 2 empty files). |
| `04-overlays/` | 15,792 | 226.3 MB | `GAME`, `MENU`, `MOVIE`, `OFFMN`, `ONMN`, `SYSTEM`: `.BIN` copy + `decompiled-all/` + `decompile-index.csv` + `<NAME>-output/` (PS2Recomp C++) + analysis ELFs (SYSTEM has 6, MENU/MOVIE 1 each). Type mix: `.c`=9,267, `.cpp`=6,493, `.h`=12, `.elf`=8, `.csv`=6, `.BIN`=6. |
| `05-symbols-labels/` | 2,931 | 197.1 MB | Curated per-overlay function CSVs (6), `sdk-labels.csv`, `overlay-headers.json`; plus 10 `ghidra-*` analysis sets (`ghidra-output` alone is 2,813 `.cpp`). |
| `06-analysis-logs/` | 10 | 1.8 MB | Ghidra headless and recompiler logs (10 names, exactly as README lists). |
| **Total** | **30,745** | **~2.83 GB** | |

Second-level notes:
- `01-iso-extraction` top level: `A` (3), `CMN` (5), `CRS` (2,388 files, 1.64 GB), `CY` (227), `FRES` (7), `GAME` (137), `GE` (55), `GLY` (12), `INP` (52), `KC` (192), `MENU` (283), `MENU2` (5), `MENU3` (8), `MODULES` (26), `MODULES2` (4), `PC` (1,497 `.XB`), `RESULT` (279), `SND` (984 `.XB`), `SOFTKB` (1), `ZZBIN` (6 overlay BINs), plus `SCUS_974.01`, `NTGUI2.ELF`, `SYSTEM.CNF`, `manifest.json`, `disc-inventory.json`. By type: `.XB`=6,125, `.IRX`=26, `.BIN`=8, `.PSS`=3, `.RGB`=2, `.json`=2, `.IMG`=2, then singles.
- `decompiled-all/` per binary (the "15,091 functions"): boot 2,812 · NTGUI 3,012 · SYSTEM 4,667 · GAME 1,751 · MENU 185 · MOVIE 222 · OFFMN 344 · ONMN 2,098. Sum = 15,091, matching README.
- `<NAME>-output/` is **PS2Recomp output**, not Ghidra output: `register_functions.cpp` (GAME: 8.2 MB), `ps2_recompiled_functions.h`, `ps2_recompiled_stubs.h`.
- `05-symbols-labels/ghidra-*` sets (`constructors`, `onmn`, `onmn-decoded`, `onmn-second`, `overlays`, `system`, `system-callbacks`, `system-deep`, `system-init`, `output`) each mix `disassembly.txt`, `functions.csv`, `overlay-references.txt`, `selected-decompiled.c` and ad-hoc `.c/.cpp/.toml` analyses.

## Pipeline

1. **Extraction** — `prepare_disc.py --all-files` → `01-iso-extraction/` (6,174 files, SHA-256 manifest, LBA inventory). Verified: the ISO on disk is 2,915,729,408 bytes, matching both README and `manifest.json`; payload file count matches the manifest exactly.
2. **Decompilation** — Ghidra 12.1.4 headless, `r5900:LE:32:default`, `SeedHotShots.java <sdk-labels.csv>` pre-script, `DecompileAll.java` post-script → per-binary `decompiled-all/*.c` + `decompile-index.csv` (Address, Name, Size, Status, File).
3. **Symbols/labels** — `05-symbols-labels`: per-overlay `*-functions.csv`, SDK labels, `overlay-headers.json` (`MWo3` magic, load addresses, payload-size check), plus repeated targeted Ghidra passes (system init/deep/callbacks, ONMN variants, constructors).
4. **Recompilation** — PS2Recomp consumes the ELF/overlay analyses; C++ output lands in `04-overlays/*-output/`; logs in `06-analysis-logs/`.
5. **Logs** — 10 Ghidra/analyzer/recompiler logs in `06-analysis-logs/`.

Reproducibility: step 1 is fully reproducible from the ISO (present locally, gitignored). Steps 2–3 are reproducible with Ghidra 12.1.4 + JDK 21 + `port/work/run_decompile_*.py` (all 8 runners exist there; `DecompileAll.java` was not found under `port/work`). Only the curated CSVs/JSON (the 37 git-tracked files) are irreplaceable analysis; everything else is regenerable.

## Accuracy of existing docs

`INDEX.md` (lines 53–64) matches reality structurally: all seven children exist and the described content types are present. The one exception is `00-workflow/`, described as "workflow notes" but empty.

`Full Disassembley/README.md` is largely accurate but has specific errors:
- ISO size, boot ELF size/entry, `ZZBIN` overlay list, per-binary sizes and the 15,091 function total all check out.
- **"Zero failures"** is false: `04-overlays/SYSTEM/decompile-index.csv` contains 1 `FAILED` row (`FUN_002eb560`, `0x002EB560`, 9,112 B); the other 15,090 are `OK`.
- **TOTAL size** row says 7,473,216 B, but its own per-binary sizes sum to 7,775,392 B (off by 302,176 B).
- It claims `03-gui-NTGUI2.ELF/` holds `disassembly.txt`, `functions.csv`, `overlay-references.txt`, `selected-decompiled.c` at top level. They actually live in `ghidra-ntgui/`, and the latter two are 0 bytes. It says the CSV exports 3,012 functions; it has 3,007 data rows (the 3,012 count matches `decompiled-all/`).
- Boot `functions.csv` has 2,828 data rows, not the 2,812 "functions" quoted.
- It claims `01-iso-extraction` includes `MOT/` and `TEX/` directories. No such directories exist anywhere in the extraction.
- It calls the overlay subdirectories "Ghidra project output directories"; `*-output/` is PS2Recomp C++ output.
- Re-run instructions point at `work\run_decompile_*.py`; those scripts are in `port/work/` (gitignored), not in this folder.

## Issues found

1. **Folder-name typo:** `Full Disassembley` → should be `Disassembly`. Repeated in the README title/structure block and `INDEX.md`.
2. **Empty documented directory:** `00-workflow/` has zero files, yet is advertised in both README and INDEX.
3. **Bulk decompiled source in the working tree:** ~18,573 generated source files (9,267 `.c`, 6,493 `.cpp` in overlays, 2,813 `.cpp` in symbols, plus more in ghidra sets). INDEX's convention "No disc payloads or bulk decompiled C are committed" is *upheld in git* (only 37 CSV/JSON/TXT/MD files are tracked; `.gitignore` excludes `decompiled-all/`, `*-output/`, `*.c`, `*.cpp`, BIN/ELF/ISO), but the checkout carries all of it locally.
4. **Duplicate payloads:** `SCUS_974.01`, `NTGUI2.ELF` and all six overlay `.BIN` files are byte-identical SHA-256 copies of the extraction (verified). ~12 MB redundant.
5. **Duplicate decompilation formats:** the same functions exist as Ghidra-style `.c` (`decompiled-all/`) and C++-named `.cpp` (`*-output/`, `ghidra-output/`).
6. **One failed decompilation** contradicts the README's 100% claim.
7. **Two 0-byte files:** `03-gui-NTGUI2.ELF/ghidra-ntgui/overlay-references.txt` and `selected-decompiled.c`.
8. **Naming inconsistencies:** `ghidra-ntgui` vs `NTGUI2`; `02-boot-SCUS_974.01` (named after the ELF) vs `03-gui-NTGUI2.ELF` (named after the binary) vs overlay names; space in `Full Disassembley` causes path-quoting friction; `Menu` overlay exists both as `04-overlays/MENU` and as disc dir `01-iso-extraction/MENU`.
9. **SYSTEM ELF variants:** six `SYSTEM*.elf` files, five exactly 2,328,352 B and `SYSTEM.elf` 2,328,256 B (96 B smaller) — unclear which is authoritative.

## Organization recommendations (with risk)

- **Rename `Full Disassembley` → `Full Disassembly`** and update README/INDEX references (use `git mv` for the 37 tracked files). Risk: low for data, medium for stale links in docs and external notes.
- **Keep the tracked set as is** (curated CSVs/JSON only) and treat everything else as regenerable scratch. Optionally relocate bulk output to an ignored workspace (e.g. `port/work/ghidra-output`) and leave only indexes here. Risk: low–medium (README paths and muscle-memory break; reinstalling Ghidra is the only real cost).
- **Remove the duplicated BIN/ELF copies** (or replace with pointers to `01-iso-extraction`/the ISO). Risk: low; they are exact copies and the ISO is local.
- **Fill or drop `00-workflow`:** copy the `port/work/run_decompile_*.py` runners and a short note in, or remove it from the documented structure. Risk: low.
- **Fix the README numbers/claims** (TOTAL size, zero-failures, NTGUI top-level files, `MOT/TEX`, CSV row counts) and re-decompile or annotate the one FAILED function. Risk: low.
- **Consolidate the ten `ghidra-*` sets** into `05-symbols-labels/ghidra/<target>/<pass>/` with a manifest saying which pass supersedes which. Risk: low–medium (path references in notes/scripts).
- **Do not commit decompiled C.** Keep the current convention and `.gitignore` coverage.

## Open questions

- Which count is authoritative per binary: `functions.csv` rows (boot 2,828, NTGUI 3,007) or `decompiled-all/` files (2,812 / 3,012)? They disagree.
- Where did the README's TOTAL 7,473,216 B come from — an older, smaller binary set?
- Is `05-symbols-labels/ghidra-output/` (2,813 `.cpp`) deliberately a boot-only re-export, and does anything consume it?
- Are the six `SYSTEM*.elf` variants distinct entry-point analyses or just renamed copies, and why does `SYSTEM.elf` differ by 96 bytes?
- Why is `00-workflow/` empty, and is `DecompileAll.java` preserved anywhere outside this folder?
- Should the ~1.6 GB `CRS` course tree stay extracted locally, or be re-extracted on demand from the ISO?
