# 08 — Cleanup Candidates

Workspace: `C:\Users\Brayd\OneDrive\Desktop\HotShotsRemasterd` · measured 2026-12-10.
All numbers are aggregates from PowerShell walks; `.git/` and `.claude/worktrees/` were excluded from every scan.

## Method

- `Get-ChildItem -Recurse -Force -File -ErrorAction SilentlyContinue` per top-level dir / per `port` sub-tree, grouped by extension and by "run dir", summing `Length`.
- `port/work/clean` was additionally bucketed per top-level run dir by content signature (contains `CMakeCache.txt` / `ps2_log.txt` / capture ext / `.exe` / other).
- Junk patterns were matched by name (`__pycache__`, `*.pyc`, `*.bak*`, `*.tmp*`, `Thumbs.db`, `.DS_Store`, `*.partial`, `~$*`, `*.crdownload`, `*conflict*`, `*(1)*`), plus empty-dir and zero-byte counts.
- Nothing was read from or written outside this report; `.git/` and `.claude/worktrees/` were never descended into.

## Concentrations

Workspace total ≈ **52 GB** (port 46.5, Full Disassembley 2.8, ISO 2.8, rest <0.1). `port/work/clean` alone is **45.0 GB / 69,828 files / 370 top-level run dirs** (6,332 sub-dirs), i.e. ~86% of the repo.

| Area | Files | Size |
|---|---|---|
| `port/work/clean` (all run dirs) | 69,828 | 45.02 GB |
| `Full Disassembley` (extracted disc + decompiled) | 30,746 | 2.76 GB |
| `Hot Shots Golf Fore!.iso` (root) | 1 | 2.78 GB |
| `port/work/live-captures-20261208` | 542 | 1.13 GB |
| `port/work/hotshots-generated` | 9,769 | 0.22 GB |
| `port/work/PS2Recomp` + `native-runtime-candidate` | 704 | 0.05 GB |
| `Easter Eggs` / `docs` | 26 / 274 | 0.03 / 0.01 GB |

Extension concentration (all inside `port/work/clean` except as noted):

| Ext | Count | Size | Where |
|---|---|---|---|
| `.txt` (16 × `ps2_log.txt`) | 467 | 11.46 GB | trace run dirs |
| `.hsgs` | 2 | 8.53 GB | `fps-gs-pcsx2-comparison/swing.hsgs` (8.5 GB alone) |
| `.bin` (incl. 158 × `rdram.bin` = 4.94 GB) | 690 | 6.9 GB | run dirs |
| `.exe` | 102 | 4.64 GB | run dirs (`boo.exe` ×24, `HotShotsRemastered*.exe`) |
| `.obj` | 1,919 | 2.69 GB | 5 CMake build trees |
| `.pch` | 15 | 2.45 GB | build trees |
| `.cpp` | 59,639 | 1.59 GB | generated translations (workbench) + decompiled (Full Disassembley) |
| `.map` / `.lib` | 11 / 187 | 1.27 / 1.22 GB | build trees |
| `.spd` | 1 | 1.09 GB | `build-slot-callback/Release` |
| `.rdram` | 32 | 1.02 GB | 3 run dirs |
| `.iobj` / `.dll` / `.pdb` | 32 / 290 / 79 | 0.60 / 0.58 / 0.17 GB | build trees |
| `.log` | 824 | 0.47 GB | mostly run dirs |
| `.tlog` / `.lastbuildstate` / `.stamp` / `.recipe` | 1,585 / 206 / 86 / 213 | <0.01 GB each | build trees |

`port/work/clean` bucket split (disjoint, per run dir):

| Bucket | Dirs | Files | Size |
|---|---|---|---|
| CMake build trees | 5 | 9,332 | 12.00 GB |
| Trace logs (`ps2_log.txt`) | 16 | 154 | 11.52 GB |
| Capture payloads (`.hsgs/.spd/.rdram/.rdc`) | 5 | 334 | 9.95 GB |
| Probe runs (`.exe` + dumps) | 12 | 2,447 | 3.73 GB |
| Other run dirs (rdram.bin, cards, png, logs) | 332 | 57,591 | 7.85 GB |

## Junk patterns found

- **`__pycache__` / `.pyc`**: 13 dirs, 56 `.pyc` files, 0.6 MB (docs/superpowers RE tools, Easter Eggs tools).
- **`*.bak`**: 26 files, ~0 MB (Ghidra `~index.bak`). **`*.bak-m2task3`**: 2 files, **233.4 MB** (`build-slot-callback/Release/HotShotsRemastered.exe.bak-m2task3`, `restaged-baseline/hotshots_dispatch.cpp.bak-m2task3`).
- **`.tmp-debug/`**: one PNG (138 KB). No other `*.tmp`.
- **Empty directories**: 2,234 total — 2,191 inside `port/work/clean` (CMake internals + ~7 empty run dirs), 34 in live-captures, root `mc0/`, `mc1/`, `Full Disassembley/00-workflow`, plus `mc0/mc1` under prepared/PS2Recomp.
- **Zero-byte files**: 79 (48 extensionless, 12 `.gpr`, 3 `.log`, 3 `.cmake`, 2 `.idx`, 2 `.bin`, …) — negligible.
- **OneDrive temp/partial/conflict files**: none found (no `*.partial`, `~$*`, `*.crdownload`, “conflicted copy”). Note the whole repo is OneDrive-synced, so large deletions also sync.
- **`Thumbs.db` / `.DS_Store`**: none found.

## Ranked cleanup candidates

Confidence = how sure we are it is regenerable/expendable. Sizes overlap between rows where noted.

| # | Path / pattern | Est. size | Est. files | Confidence safe-to-remove | Reason | Risk |
|---|---|---|---|---|---|---|
| 1 | `port/work/clean/{build, build-slot-callback, test-build, build-kzvu-reference, build-pcsx2gs-reference}` | 12.0 GB | 9,332 | **High** | Pure MSVC/CMake outputs (`.obj/.tlog/.pch/.pdb/.lib/.exe/.map/.spd`); gitignored; rebuildable from source | Only rebuild time; `build-slot-callback` is the current reference build |
| 2 | `port/work/clean/*/ps2_log.txt` (16 files) | 11.5 GB | 16 | **High if archived first** | One-off text traces; gzip typically shrinks 10–20× | Loss of past-run evidence unless compressed/archived; check docs citations first |
| 3 | `port/work/clean/**/rdram.bin` | 4.9 GB | 158 | **High** | 32 MB guest-RAM snapshots at a fixed tick; reproducible by re-running the same probe | Needs the exact build + inputs to reproduce; may be identical duplicates |
| 4 | Capture payloads: `fps-gs-pcsx2-comparison/swing.hsgs` (8.5 GB), `build-slot-callback/Release/*.spd` (1.1 GB), 32 × `.rdram`, `.rdc` | ~10.4 GB | ~370 | **Medium** | GS capture + linker symbols + RAM dumps are run outputs | `swing.hsgs` is an expensive one-off PCSX2/OpenGL comparison capture — archive (compress) rather than delete |
| 5 | Remaining run-dir payloads in `port/work/clean` (`.exe`, `.bin`, PNGs, 346 memory-card trees, `.log`) | ~7.9 GB | ~57,600 | **Medium** | Per-run binaries and dumps; each dir ≈ 33 MB (`rdram.bin` + `SCUS_974.01` copy + card tree) | Some runs are cited as evidence; 368 duplicated `SCUS_974.01` copies (358 MB) are trivially regenerable from the ISO |
| 6 | `port/work/live-captures-20261208/` (136 dirs) | 1.13 GB | 542 | **Medium-high** | Live capture outputs (`rdram.bin`, `frame.png`, `run.log`) reproducible from the ISO + runtime | Same evidence caveat; 34 of the dirs are already empty |
| 7 | `Full Disassembley/01-iso-extraction` (`.xb` assets etc.) | ~2.2 GB | ~6,200 | **Archive-worthy, not delete** | Extracted straight from the retail ISO; regenerable with the documented extractor | Decompiled `.cpp/.c` and symbol CSVs in sibling dirs are effortful to regenerate — keep |
| 8 | `port/work/hotshots-generated` | 0.22 GB | 9,769 | **Low** | Generated translation snapshot, gitignored | It is the current build input; regenerating costs a full recompile pass |
| 9 | `*.bak-m2task3` | 233 MB | 2 | **Medium** | Superseded exe + old cpp from the m2 task | Verify no rollback needed before removing |
| 10 | `__pycache__` / `*.pyc` | 0.6 MB | 56 | **High** | Python bytecode caches | None |
| 11 | Ghidra `~index.bak` | ~0 MB | 26 | **High** | Ghidra project backups | None |
| 12 | `.tmp-debug/` | 0.14 MB | 1 | **High** | Ad-hoc screenshot | None |
| 13 | Empty dirs / zero-byte files | ~0 | 2,234 / 79 | **Low value** | Mostly disappear with #1; some run dirs are empty shells | `mc0/`, `mc1/` are runtime mount points — keep |

Aggregate: roughly **25–35 GB** is reclaimable with high-to-medium confidence if traces/captures are compressed to an archive first; ~12 GB is trivially safe.

## Must-not-touch

- `Hot Shots Golf Fore!.iso` (2.78 GB) — retail disc image, single source of everything derived.
- `port/outputs/HotShotsRemastered/` — native source, tools, replays, diagnostics, build docs.
- `port/work/hotshots-prepared/` — disc-derived inputs.
- `port/work/PS2Recomp/`, `port/work/native-runtime-candidate/` and every nested `.git` (6 found) — working clones with their own history.
- Root `mc0/`, `mc1/` (and their copies) — runtime memory-card mounts, currently empty.
- `docs/superpowers/` (RE CSVs, specs, tools), `Easter Eggs/` research, `README.md`, `INDEX.md`, `LICENSE-PS2Recomp.md`, `.gitignore`.
- `Full Disassembley` decompiled code, symbols/labels and analysis logs (only the ISO-extracted assets are regenerable).
- `.claude/worktrees/` and `.git/` — never entered, never touched.

## Open questions

- `.claude/worktrees/m2-tournament-full-round/` is unmeasured by rule; it may hold a second multi-GB copy of the repo.
- Which `port/work/clean` run dirs are cited as evidence in `docs/superpowers` or notes? Not checked by name; do that before deleting any run dir.
- Is `swing.hsgs` still needed for the GS comparison work, or can it be compressed and archived?
- Are the 158 `rdram.bin` dumps distinct? (No hashing done; many are likely identical at the same tick.)
- Does OneDrive version history / Recycle Bin cover deletions of 10+ GB trees in this folder? Confirm before big removals.
- `.freebuff/` metadata and `.claude/scheduled_tasks.lock` are trivial but unclassified.
