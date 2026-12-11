# 05 — `port/work/` (recompiler clone, clean runs, captures, generated code, scripts)

Swarm report, read-only survey. Totals: **~81,000 files, ~46.5 GB** across 9 non-empty
directories plus loose root files. Everything here is gitignored collector space
(see `port/outputs/HotShotsRemastered/AUDIT.md`); the tracked deliverables live in
`port/outputs/HotShotsRemastered/`.

## Purpose

`port/work/` is the untracked scratch and evidence area behind the PS2→Windows port:
upstream recompiler checkouts, ISO-prepared inputs, staged recompiled C++, per-investigation
build/trace workspaces, live captures, and the one-off Python scripts that produced them.
It is not a deliverable tree; it is where the build inputs and the evidence trails live.

## Inventory

| Path | Files | Size | Purpose | Keep or disposable |
|---|---|---|---|---|
| `PS2Recomp/` | 316 (excl. `.git`) | 20.3 MB | Upstream PS2Recomp clone (git repo; see below) | **Keep** — commit local changes |
| `native-runtime-candidate/` | 388 | 33.5 MB | Pristine clone of `Waffle565/God-Of-War-Native-Port` (PS2Recomp-derived runtime), HEAD `ba16c8d`, 2026-10-18, clean tree | Archive/disposable — re-clonable |
| `clean/` | 69,825 in 370 dirs | 45.0 GB | Per-run workspaces: builds, source copy, staged C++ snapshots, traces, RAM dumps | Mostly disposable — keep evidence subset |
| `hotshots-generated/` | 9,769 | 222.9 MB | Staged recompiled C++ per module (`boot`, `game`, `menu`, `movie`, `offmn`, `onmn`, `system` + `*_init`/`*_callbacks`), `hotshots_dispatch.cpp`, headers | **Keep** — regenerable but expensive |
| `hotshots-prepared/` | 11 | 8.3 MB | ISO-extracted inputs: `SCUS_974.01`, `NTGUI2.ELF`, `ZZBIN/*.BIN`, `SYSTEM.CNF`, `mc0/`, `mc1/`, `manifest.json`, `disc-inventory.json` | **Keep** — regenerable from ISO |
| `live-captures-20261208/` | 542 | 1,159.5 MB | 34 capture dirs (2026-12-08): boot ELF, `mc0/mc1`, 32 MB `rdram.bin`, `frame.png`, `fields.json`, `run.json`, `run.log`; plus batch logs and `manifest.json` | Archive latest; RAM dumps disposable |
| `vu1-captures/` | 32 | 0.5 MB | 16 VU1 code/data 16 KB pairs | **Keep** |
| `local-notes/` | 2 | 0.1 MB | Nov-30 snapshots of project status + roadmap (`checkpoint-history.md`, `roadmap-history.md`) | **Keep** |
| `stage-recovery-audit/` | 2 | ~13 KB | `caller_probe.py` + `caller-probe.csv` | **Keep** |
| `course-validation/` | 0 | 0 | Empty leftover (`game_dir` of a course-profile run) | Delete candidate |
| Root `*.py` | 82 | ~0.5 MB | One-off analysis/patch/Ghidra scripts (catalogue below) | Archive |
| Root `*.png`/`*.log`/`*.json`, 2 `*.cmd` | 23 | 15.6 MB | Native-probe screenshots/logs/receipts, IPU build helpers | Mostly disposable |

### `PS2Recomp/` revision

- **What:** upstream PS2Recomp (ran-j/PS2Recomp) — PS2 static recompiler + runtime
  (`ps2xAnalyzer`, `ps2xRecomp`, `ps2xRuntime`, `ps2xIOP`, `ps2xStudio`, `ps2xTest`, `android`, `vita`).
  A full nested git checkout, not a git submodule (no `.gitmodules`).
- **Revision:** `main` at `d323160bfa28fbc537db18242b2cf8da59aacc89` —
  “HotShots port: local working tree snapshot (runtime, IOP, tools changes)”, 2026-10-22.
  One commit ahead of `origin/main` (upstream `eb8688b`, “Emulate PS2 float semantics… (#272)”).
  No tags.
- **Modified:** yes. 18 working-tree entries: 17 modified files (EE scheduler, MPEG stubs,
  Sync syscalls, GS backends/frontend, `ps2_memory`, `ps2_runtime`, VIF1 interpreter,
  VU1 core/lower, several tests) plus untracked `guest_call_profile.h`. This is the only
  copy of those uncommitted runtime changes.

### `clean/` — one run's structure

A typical capture run directory contains:

- `mc0/`, `mc1/` — memory-card trees (`BASCUS-97401/save1..5`, icons), identical across runs.
- `SCUS_974.01` — a 1 MB copy of the boot ELF (present in 202 of 370 dirs).
- `run.json` — executable/boot/ISO hashes, `cd_root`, timeout, `input_ticks`,
  `runtime_settings`, pid, outcome.
- `run.log` (stdout/stderr trace), optionally `rdram.bin` (32 MB), `frame.png`/`checkpoint.png`,
  DX11 snapshot BMPs, `input.json`.

Other dirs are work products, not runs: CMake build trees (`build` 2.2 GB,
`build-slot-callback` 9.3 GB, `build-pcsx2gs-reference` 240 MB, `build-kzvu-reference` 20 MB),
`src/` (324-file runtime source snapshot used by those builds), `restaged-baseline`
(9,803 files / 251 MB staged C++), `reproduce-callback` / `plan-regenerated` /
`restaged-callback` / `review-no-game` (each ~4.6k–10.5k `.cpp`, 86–250 MB),
`ghidra-*` work dirs, `*-gaps` recompiler configs, `movie-*` trace dirs with multi-GB
`ps2_log.txt`, and `vu1-*` captures.

Why 370 (INDEX says 441): each investigation, retry and experiment got a fresh
directory and was never reused; names encode feature + date + retry. Per-run duplication
is heavy: ~202 boot-ELF copies, repeated memory cards, 219 RAM dumps (6.8 GB),
~1.2 GB of near-duplicate staged C++ trees, 11.5 GB of `.txt` logs (largest 3.9 GB),
one 8.5 GB `swing.hsgs` shader capture, ~11.8 GB of build trees, and 49.6k `.cpp` files (1.35 GB).

## Scripts catalogue

All 82 loose scripts were read briefly. Most are one-off launchers for the old external
workspace (`work/hot-shots-fore`, `work/toolchain`), which exists at
`C:\Users\Brayd\Documents\Codex\2026-10-20\i-w\work` but not inside this repo.

| Script(s) | Count | Purpose | Still useful? | Notes |
|---|---|---|---|---|
| `run_ghidra*.py` (base, inspect, ntgui, onmn, onmn_decoded, onmn_decoded_full, onmn_helpers, onmn_inverse, onmn_ops, onmn_second, onmn_second_helpers, overlays, overlay_constructors, system, system_callbacks, system_deep, system_init, system_pointers, decompile_many, decompile_target, import_decompile) | 21 | Headless Ghidra `AnalyzeHeadless` on the boot ELF / overlay ELFs | No as-is | Superseded by `clean/ghidra-*` runs; differ only in input, target addresses, project/log |
| `run_decompile_*.py` (boot, game, menu, movie, ntgui, offmn, onmn, system) | 8 | Per-module Ghidra decompile runs | No as-is | Same fixed paths; old workspace only |
| `create_*.py` (inspect, onmn, overlay, system) | 4 | Generate the Ghidra launchers by string substitution | No | One-off generators of other one-offs |
| `onmn_*.py` (decoded_analysis, error_ranges, inverse, operations, second_crypto) | 5 | ONMN crypto decode/record analysis; generate launcher variants | No | Research complete; findings belong in RE docs |
| `_patch_*.py` (dc60, dc60b, dc60c, entry, entry2, entry_init, entry_init2, timer_wait) | 8 | Exact-string edits to `clean/restaged-baseline` generated C++ (diagnostics guards, entry/timer patches) | No | Applied once; fragile; edits already in that tree |
| `_apply_patches.py` | 1 | Applies `stage_recompiled` patches to `hotshots-generated` + `restaged-baseline` | Maybe | Real pipeline step; depends on tracked tools |
| `_imggrid.py` | 1 | Contact-sheet grid of checkpoint PNGs | Maybe | Needs PIL/numpy |
| `audit_*.py` (core_calls, menu_callbacks, system_calls, system_vtables) | 4 | Static audits of dispatch tables / call targets / vtables | Maybe | Read old `work/` paths and RAM dumps |
| `inspect_*.py` (crossing, crypto_records, crypto_table, decoded_words, elf, hotshots, missing_crypto) | 7 | ELF/overlay/ONMN crypto inspection | No | Small self-contained probes |
| `prepare_*_supplement.py` (boot, menu, movie, system) | 4 | Merge recovered functions into staged components | Maybe | Part of the generation pipeline |
| `config_ghidra.py`, `config_system.py`, `sdk_labels.py` | 3 | Write Ghidra/TOML configs and SDK label CSV | Maybe | Tied to old workspace |
| `download_toolchain.py`, `resume_toolchain.py`, `get_releases.py` | 3 | Fetch Ghidra/JDK toolchain; list release assets | Maybe | Reproducible but pins old versions |
| `elf_flags.py`, `elf_startup.py` | 2 | ELF header/segment/startup inspection | No | `inspect_elf.py` overlaps |
| `extract_overlays.py`, `find_overlays.py`, `overlay_headers.py`, `system_header.py`, `check_overlay_sections.py` | 5 | ISO overlay extraction, header decode, ELF wrapping checks | Maybe | Superseded by tracked `prepare_disc.py` / `wrap_overlay.py` |
| `merge_system_init_extra.py`, `stage_movie_ipu.py` | 2 | Merge/stage recovered components into generated tree | Maybe | Pipeline-adjacent |
| `missing_crypto_record.py` | 1 | ONMN crypto record lookup | No | One-off |
| `build_ipu_incremental.py` + `build_ipu_incremental.cmd` + `relink_ipu.cmd` | 1 + 2 cmd | Incremental MSVC build/link of the IPU runtime | Rare | Hard-coded VS 18 path; machine-specific |
| `vu1dis.py` | 1 | Minimal VU1 lower-instruction disassembler | **Yes** | Small reusable analysis tool |
| `wire_sif_syscall.py` | 1 | Rewrites `sceSifSendCmd` in PS2Recomp `RPC.cpp` | No | One-off runtime patch |

## Accuracy of existing docs

- `INDEX.md` (root): main subdirectory list is right, but **“441 dirs” is wrong** (370), and
  `hotshots-prepared/` is described as a “staged/generated code snapshot” — it is actually
  ISO-derived prepared inputs (boot ELF, NTGUI2, overlays, memory cards, manifest). Its
  ~81,000 files / ~47 GB totals are accurate (~81k / ~46.5 GB).
- `port/outputs/HotShotsRemastered/AUDIT.md`: correct on why `port/work/` is gitignored and
  regenerable. But it lists five `port/work/` subdirs that are not here any more
  (`hot-shots-fore/`, `hotshots-disc/`, `hotshots-native-build/`, `ps2recomp-build/`,
  `ghidra-projects/`) — they live in the old external Codex workspace. It also omits
  `live-captures-20261208/`, `local-notes/`, `stage-recovery-audit/`, and
  `native-runtime-candidate/`'s God-of-War origin.
- `INDEX.md` says `PS2Recomp/` is “submodule-ish”; it is a full nested checkout with no submodule.

## Issues found

1. **Count drift:** `INDEX.md` claims 441 clean dirs; 370 exist.
2. **Scripts are not runnable from this checkout:** they use `work/hot-shots-fore`,
   `work/toolchain`, `work/hotshots-generated` relative paths from the old Codex workspace.
   The probe JSON/PNG receipts also point at an executable under that old workspace.
3. **Uncommitted PS2Recomp changes** (18 entries) sit on a local-only commit — single copy, high loss risk.
4. **No canonical runtime source:** `PS2Recomp` (dirty working tree), `clean/src`
   (no `.git`, different `CMakeLists.txt` hash) and `native-runtime-candidate`
   (God-of-War fork) are three divergent copies.
5. **Several staged-code snapshots** of ~10k files each (`hotshots-generated`,
   `clean/restaged-baseline`, `plan-regenerated`, `reproduce-callback`, `restaged-callback`,
   `review-no-game`) with different dispatch hashes; none is marked canonical.
6. **Storage bloat:** 45 GB under `clean/`, dominated by build trees (~11.8 GB),
   logs (11.5 GB), an 8.5 GB shader capture, RAM dumps (6.8 GB), a 1.1 GB `.spd`,
   and duplicated staged C++.
7. **Empty `course-validation/`.**
8. **`hotshots-prepared/` duplicates** `Full Disassembley/01-iso-extraction/` (identical
   hashes, e.g. `ZZBIN/GAME.BIN`) — a useful cache, but redundant.
9. **Stale probe artifacts** at root: screenshots/logs/receipts whose runs all ended `timed_out`
   against the old workspace executable.

## Organization recommendations (risk level)

- **Keep:** `PS2Recomp/` after committing its 18 changes or confirming they are in
  `native/engine.patch` (**medium risk if lost**); `hotshots-generated/` and
  `hotshots-prepared/` (**medium risk if deleted** — regeneration needs the old workspace
  configs and toolchain); `vu1-captures/`, `local-notes/`, `stage-recovery-audit/` (**low**).
- **Archive:** bundle the 82 loose scripts and root probe artifacts into one dated zip (or
  move them back to the old workspace where they run) before pruning; keep `vu1dis.py` and
  `_apply_patches.py` visible. **Risk: low.**
- **Delete candidates** (verify first):
  - `clean/build*` CMake trees — ~11.8 GB, rebuildable from `clean/src`. **Low risk.**
  - Multi-GB `ps2_log.txt` files and `swing.hsgs` — ~11+ GB, reproducible by rerunning. **Low risk.**
  - `clean/*.rdram`/`rdram*.bin` dumps (219 files, 6.8 GB) except those tied to open investigations. **Low–medium.**
  - Duplicated `SCUS_974.01` and `mc0`/`mc1` copies. **Low.**
  - `course-validation/` (empty). **No risk.**
  - `live-captures-20261208/*/rdram.bin` (1.09 GB) — compress first; current evidence set. **Medium.**
- **Do not prune `clean/` blindly:** several run dirs are cited as evidence in `BUILD.md`,
  `PINCH-HIT.md` and `PERFORMANCE.md`. Build a keep-list from those docs first
  (**medium–high risk** otherwise).

## Open questions

- Which `clean/` runs are actually cited by the tracked docs (canonical evidence set)?
- Are the 18 PS2Recomp working-tree changes fully represented in `native/engine.patch`?
- Which staged-code snapshot is canonical: `hotshots-generated` vs `clean/restaged-baseline` vs `plan-regenerated`?
- Can `hotshots-generated` be regenerated without the external Codex workspace (the recompiler TOMLs live there)?
- Is `live-captures-20261208/` the authoritative latest capture set, and are its RAM dumps still needed now that `manifest.json` records the state?
- What upstream revision is `clean/src` at? (no `.git`; `CMakeLists.txt` differs from both other copies)
- Can the loose scripts be retired now that `port/outputs/HotShotsRemastered/tools/` holds the tracked equivalents?
