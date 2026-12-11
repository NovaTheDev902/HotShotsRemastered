# 04 — `port/outputs/HotShotsRemastered/` (Windows recompilation workbench)

Swarm report, read-only survey. Totals: **92 files, ~3.79 MB, 5 directories** (counted recursively, including ignored files).

## Purpose

This is the tracked, human-facing output of the PS2→Windows port effort: the runtime patch (`native/engine.patch`), CMake wiring (`native/port.cmake`), host/diagnostic C++ sources, the staging/recovery toolchain (`tools/`), narrative docs (build guide, roadmap, performance/testing/RE maps), plus two small evidence/artifact folders (`replays/`, `diagnostics/`). It is not a build tree: generated C++, builds and captured state live under `port/work/` (see root `.gitignore`).

## Inventory

| Path (level) | Files | Size | Purpose |
|---|---|---|---|
| `*.md` (workbench root) | 9 | 93 KB | README, ROADMAP, TODO (untracked), AUDIT, PINCH-HIT, PORT-MAP, MODE-CATALOGUE, TESTING, ADR-001 |
| `native/` | 21 | 1.18 MB | Runtime patch, CMake, host frontend, DX11 bridge, GS/VU replay probes, build/performance docs, small CSV/data files |
| `native/engine.patch` | 1 | 999 KB | Patch against pinned PS2Recomp `eb8688b2`; 85% of `native/`'s size |
| `native/port.cmake` | 1 | 12 KB | Globs staged tree, defines component object libraries and targets |
| `native/*.cpp/.h` | 12 | ~78 KB | `win32_frontend`, `dx11_live` (+null backend), `gs_replay`, `gs_gpu_probe`, `vu_replay`, `gs_trace.h`, collision-rebuild shim (3 files, untracked) |
| `native/BUILD.md`, `PERFORMANCE.md` | 2 | 73 KB | Windows build guide + historical run log; performance analysis |
| `native/*.csv/.txt/.example/.patch` | 5 | 7 KB | `offmn-recovered.csv`, `mode-select-writers.csv`, `vu_replay_golden.txt` (untracked), `HotShotsRemastered.ini.example`, `pcsx2gs-accurate-alpha.patch` |
| `tools/` (scripts + README) | 32 | 278 KB | 11 Java Ghidra scripts + 20 Python staging/patch/probe scripts + reference README |
| `tools/__pycache__/` | 19 | 273 KB | Generated `.pyc` bytecode (gitignored) |
| `replays/` | 2 | 256 KB | `m1-character-course-shop.json` receipt (1.5 KB) + `m1-confirmation-checkpoint.png` 640×224 (254 KB) |
| `diagnostics/` | 9 | 1.8 MB | Analyzer/recompiler/boot/system logs, native startup log+JSON, thread stacks, disc manifest JSON (all gitignored) |

Largest files: `diagnostics/analyzer.log` (1.15 MB), `native/engine.patch` (0.98 MB), `diagnostics/recompiler.log` (0.44 MB), replay PNG (0.25 MB).

## Workflow (build → run → replay → diagnose)

1. **Extract** a locally supplied ISO with `tools/prepare_disc.py`; **decompile** with the Ghidra Java scripts (`LoadRawBin`, `SeedHotShots`, `DecompileAll`, …); **recover** missed code (`SeedOverlay*`, `recover_overlay_gaps.py`); **stage** with `recompile_overlay.py` → `stage_recompiled.py`; **patch** staged C++ (`apply_display_patches.py`, `fix_fpu_sqrt.py`, `upgrade_signed_branches.py`, `install_native_movie.py`).
2. **Build**: apply `native/engine.patch` to the pinned PS2Recomp checkout, configure with `HOTSHOTS_PORT_CMAKE=native/port.cmake` and `HOTSHOTS_GENERATED_DIR=<staged>`, link `HotShotsRemastered.exe` plus `hotshots_gs_replay`, `hotshots_gs_gpu_probe`, `hotshots_vu_replay` (EXCLUDE_FROM_ALL).
3. **Run**: `win32_frontend.cpp` owns the window/input/pacer; `dx11_live.cpp` bridges GIF/FIFO to the PCSX2 GS plugin; `engine.patch` supplies the runtime behavior.
4. **Replay**: `tools/smoke_native.py` drives the executable with `--input-script`/`--input-ticks`, isolated game dir and save card, and writes a JSON receipt (hashes, schedule, outcome). The committed `replays/m1-*.json` + checkpoint PNG are the kept evidence of one such run.
5. **Diagnose**: `gs_replay`/`gs_gpu_probe`/`vu_replay` replay captured GS/VU state (golden digests in `native/vu_replay_golden.txt`); analyzer/recompiler/native logs accumulate in `diagnostics/`; findings are written up in `PERFORMANCE.md`, `TESTING.md`, `BUILD.md`.

## Accuracy of existing docs

- `native/BUILD.md`: **checked** — every in-tree file it names exists (`port.cmake`, `engine.patch`, `vu_replay_golden.txt`, `collision_rebuild_math.cpp`, `offmn-recovered.csv`, `HotShotsRemastered.ini.example`, `PERFORMANCE.md`) and every `tools/*.py` it names exists. Its relative link `../../../../README.md` resolves. Its `port/work/clean/...` evidence paths are outside this tree by design (local-only, per `AUDIT.md`).
- `tools/README.md`: **checked** — all 30 tracked scripts (11 Java + 19 Python) are documented with stage + specificity. The one undocumented script, `test_pad_packet_order.py`, is untracked, so the "every tracked file" claim technically holds.
- `README.md`: accurate; all relative links resolve. `PORT-MAP.md` and `PINCH-HIT.md`: consistent with the actual replay evidence and tools.
- `AUDIT.md`: mostly accurate but **stale counts** — claims "29 Python/Java tools (19 Python, 10 Java)"; actual directory has 31 (20 Python, 11 Java), 30 tracked. It also says `git status` was clean on 2026-12-04; now 14 tracked files here are modified and 5 are untracked.
- `INDEX.md` (root): lists only README/ROADMAP/TODO + the four subdirs for this tree; it omits six root docs (ADR-001, AUDIT, MODE-CATALOGUE, PINCH-HIT, PORT-MAP, TESTING).

## Issues found

1. **Referenced files exist only locally (untracked):** `TODO.md`, `native/collision_rebuild.cpp`, `native/collision_rebuild_math.cpp/.h`, `native/vu_replay_golden.txt`, `tools/test_pad_packet_order.py`. `BUILD.md` tells a reader to build `hotshots_collision_rebuild_logic` and run the VU golden check; a clean clone cannot. `README.md` links `TODO.md`, which would 404 on GitHub.
2. **Modified-but-uncommitted tracked files** (14 in this tree, incl. `BUILD.md`, `engine.patch`, `port.cmake`, `smoke_native.py`) → docs and HEAD drift.
3. **`tools/__pycache__/`** (19 `.pyc`, 273 KB) sits inside the source tree; gitignored but noise.
4. **`diagnostics/`** (1.8 MB, 9 files, gitignored) is machine-specific generated output inside the outputs tree, including `disc-manifest.json` with per-file hashes and overlay header words from the retail disc.
5. **`replays/m1-character-course-shop.json`** is tracked evidence but embeds absolute machine paths (`C:\Users\Brayd\...`, temp scratchpad), a pid, and `"outcome": "timed_out"`; reusable only as a receipt, not as a portable replay.
6. **`native/BUILD.md`** mixes the current build guide with ~200 lines of dated run history, making the actionable instructions hard to find.

## Organization recommendations (risk level)

- **Commit or deliberately ignore the five untracked-but-referenced files** (update `.gitignore` + `AUDIT.md` if local-only). Losing them breaks documented build/test paths. **Risk: medium if lost; low to fix.**
- **Clean `tools/__pycache__/`** (already ignored) and keep caches out of the tree. **Risk: low.**
- **Keep `diagnostics/` out of git** (already) and prefer `port/work/` for future captures; if kept, note in its own README that it is disposable. **Risk: low.**
- **Normalize the replay receipt** (strip pid/absolute paths, keep hashes + tick schedule) or add a note in `replays/` that it is a machine receipt. **Risk: low.**
- **Refresh `AUDIT.md` counts and the root `INDEX.md` entry**; optionally split historical run logs out of `BUILD.md`. **Risk: low.**
- **Do not move `engine.patch`/`port.cmake`**: they are the tracked core of the port. **Risk: high if relocated.**

## Open questions

- Are the untracked native sources and golden file pending commit, or intentionally local-only?
- Should `diagnostics/` live in the repo tree at all, given it is gitignored and regenerable?
- Is `test_pad_packet_order.py` still used, and should it be tracked/documented?
- Should replay receipts be treated as versioned evidence or regenerated on demand?
