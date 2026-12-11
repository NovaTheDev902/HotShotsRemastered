# Hot Shots Golf Fore! — Project Index (Table of Contents)

Master map of this repository. Nothing is moved by this index; it only points at what
already exists. Start here, then follow the links.

## Root

| Path | What it is |
|---|---|
| `README.md` | Project overview, status, build/verify pointers |
| `LICENSE-PS2Recomp.md` | Upstream PS2Recomp (GPL v3) license text |
| `.gitignore` | Ignores game images, assets, captures, saves, binaries |
| `Hot Shots Golf Fore!.iso` | Retail disc image (local only, not committed) |
| `INDEX.md` | This file |
| `mc0/`, `mc1/` | Empty memory-card host folders; the runtime seeds them at run time |
| `.freebuff/` | Freebuff project metadata |
| `.claude/` | Claude Code worktrees and task lock |

## Documentation

| Path | What it is |
|---|---|
| `docs/_swarm/00-CONSOLIDATION.md` | Whole-repo survey synthesis + organization plan (12 reports beside it) |
| `docs/superpowers/re/00-index/RE-INDEX.md` | Master RE inventory (19 domains, counts, gaps) — **start here for RE data** |
| `docs/superpowers/re/00-index/gaps.md` | Gap register (45 gaps: 2 P0, 29 P1, 14 P2) |
| `docs/superpowers/re/00-index/canonical-data.md` | Which CSV is authoritative per table |
| `docs/superpowers/re/00-index/rebuild-order.md` | Rebuild sequence |
| `docs/superpowers/re/00-index/coverage.csv` | Coverage summary |
| `docs/superpowers/re/00-index/phase0/` | Row-level worklists (characters, holes, equipment, events) |
| `docs/superpowers/re/01-courses/` … `19-simulation/` | Per-domain RE folders (README + CSVs + tools) |
| `docs/superpowers/re/tools/` | Shared harness: `live_capture.py`, `make_no_round_card.py`, `verify_counts.py` |
| `docs/superpowers/plans/` | Plans: port organization, M0/M1/M2, systematic RE |
| `docs/superpowers/specs/` | Design specs (game completion) |
| `docs/superpowers/notes/` | Build/test status, M2 baseline |

## Port and native build

| Path | What it is |
|---|---|
| `port/outputs/HotShotsRemastered/README.md` | Workbench overview |
| `port/outputs/HotShotsRemastered/native/BUILD.md` | Windows build guide (pinned upstream, CMake) |
| `port/outputs/HotShotsRemastered/ROADMAP.md` | Playable milestones |
| `port/outputs/HotShotsRemastered/native/` | Native frontend, engine.patch, collision rebuild, dx11 backend |
| `port/outputs/HotShotsRemastered/tools/` | Java/Python helpers (stage_recompiled, smoke_native, etc.) |
| `port/outputs/HotShotsRemastered/replays/` | Replay JSON + checkpoint PNG |
| `port/outputs/HotShotsRemastered/diagnostics/` | Analyzer/recompiler logs, startup JSON |
| `port/work/PS2Recomp/` | Upstream PS2Recomp clone (nested checkout, not a submodule) |
| `port/work/clean/` | Per-run clean build/trace workspaces (441 entries, 370 dirs) |
| `port/work/live-captures-20261208/` | Live capture outputs (rdram.bin, frame.png, run.log) |
| `port/work/hotshots-generated/` | Staged recompiled C++ snapshot (build input) |
| `port/work/hotshots-prepared/` | ISO-derived prepared inputs (boot ELF, overlays, memory cards) |
| `port/work/*.py` | One-off analysis/patch scripts (decompile, Ghidra, overlays) |

## Disassembly

| Path | What it is |
|---|---|
| `Full Disassembly/README.md` | Disassembly overview |
| `Full Disassembly/01-iso-extraction/` | Extracted disc tree (CRS, MENU, SND, PC, …, ZZBIN) |
| `Full Disassembly/02-boot-SCUS_974.01/` | Boot ELF decompilation |
| `Full Disassembly/03-gui-NTGUI2.ELF/` | GUI ELF decompilation |
| `Full Disassembly/04-overlays/` | GAME, MENU, MOVIE, OFFMN, ONMN, SYSTEM overlays + decompiled-all |
| `Full Disassembly/05-symbols-labels/` | Function CSVs, Ghidra outputs, overlay headers |
| `Full Disassembly/06-analysis-logs/` | Analysis logs |

## Easter Eggs

| Path | What it is |
|---|---|
| `Easter Eggs/FINDINGS.md` | Findings writeup |
| `Easter Eggs/manifest.csv`, `xb_entries.csv`, `placements.csv` | Asset/entry/placement tables |
| `Easter Eggs/passwords.csv`, `string_hits_*.csv` | Password and string-hit scans |
| `Easter Eggs/assets/` | capsule-rare-sightings, debug-menu-strings, douzou-statue, secret-name-unlock-all |
| `Easter Eggs/tools/` | xb_extract, scan_disc, scan_binaries, classify_hits, plant_dump, mti_to_png |

## Claude Code worktree

| Path | What it is |
|---|---|
| `.claude/worktrees/m2-tournament-full-round/` | Parallel worktree (own docs/, port/, Full Disassembly/) |

## Conventions

- RE data lives under `docs/superpowers/re/<domain>/` with a `README.md`, CSVs, and `tools/`.
- Gap IDs are `GAP-<DOMAIN>-<NN>`; see `gaps.md`. Priorities P0/P1/P2.
- Evidence labels: `Confirmed` / `Inferred` / `Unresolved`.
- No disc payloads or bulk decompiled C are committed; derived CSV/JSON/MD only.
- `check_index.py`, `verify_counts.py`, `check_evidence_refs.py` must pass after RE edits.

## Quick navigation

- RE data → `docs/superpowers/re/00-index/RE-INDEX.md`
- Gaps → `docs/superpowers/re/00-index/gaps.md`
- Organization plan → `docs/_swarm/00-CONSOLIDATION.md`
- Build → `port/outputs/HotShotsRemastered/native/BUILD.md`
- Roadmap → `port/outputs/HotShotsRemastered/ROADMAP.md`
- Disassembly → `Full Disassembly/README.md`
- Easter eggs → `Easter Eggs/FINDINGS.md`
