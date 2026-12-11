# 00 - Consolidation: what the swarm found and what to do

Synthesis of the 12 swarm reports in this folder (`01`-`12`). Read-only survey, 2026-12-10.
Workspace: 112,890 files, ~53 GB (port 46.5 GB incl. `port/work`, Full Disassembley 2.8 GB,
ISO 2.8 GB, `.git` 98 MB, `.claude` worktree 5 MB, rest < 0.1 GB). Sizes are approximate and
mix GB/GiB as reported.

## Executive summary

The repository is **well-structured and honestly documented**, with a handful of real drift:
`INDEX.md` is largely accurate but has 3 concrete errors; the Full Disassembley README has
several wrong numbers; git holds nothing harmful but ~9 unpushed commits and ~90 MB of dead
objects; and 86% of the disk is `port/work/clean`, where **25-35 GB is reclaimable** without
losing unique work if traces/captures are archived first.

- **Healthy:** RE data tree (19 domains, 89 CSVs, all validators pass), Easter Eggs research
  (all headline counts verified), the tracked port core (102 tracked files, no binaries/ISO in
  git history), naming hygiene (max path 217 chars, no unicode, no OneDrive conflicts).
- **Needs attention:** unpushed commits (9 on `main`, 13 on the m2 branch), stale doc numbers,
  duplicated milestone status, ~45 GB collector space with heavy per-run duplication.

## Execution log (2026-12-10)

Applied in the same session as this survey:

- **Phase A:** all corrections in the table above applied (`INDEX.md`, `Full Disassembly/README.md`,
  `RE-INDEX.md`, `verification.txt`, `00-index/README.md`, root `README.md`, `AUDIT.md`,
  the m2-baseline note, the RE-wave status, the dispatch board, `canonical-data.md`,
  "Gaps owned" cross-references in 19 domain READMEs, `Easter Eggs/tools/README.md` and a
  FINDINGS wording fix).
- **Phase E:** `Full Disassembley` renamed to `Full Disassembly` (86 text files updated; all RE
  validators pass afterwards). Notes renamed to dated filenames. The executed port-organization
  plan stayed in place because another document references it.
- **Junk:** 13 `__pycache__` dirs, 56 `.pyc`, 22 Ghidra `~index.bak`, `.tmp-debug/`, the empty
  `00-workflow/` and 2 superseded `.bak-m2task3` files (233 MB) removed.
- **Phase B:** `.gitignore` now covers `.tmp-debug/` and `.claude/`; snapshot committed
  (`4fc12d6`); `main` and `worktree-m2-tournament-full-round` pushed to origin; `git gc`
  shrank the pack from 96.6 MiB to 2.35 MiB.
- **Phase C:** 11.78 GB of build trees, 4.92 GB of uncited run payloads and 0.44 GB of duplicate
  code copies deleted; 11.5 GB of trace logs archived to ~115 MB; `swing.hsgs` compressed
  8.5 GB -> 3.1 GB. Workspace went from ~53 GB / 112,890 files to **18.32 GB / 83,326 files**
  (`port/work` 46.5 -> 12.79 GB, of which 3.18 GB is `port/work/archive-20261210`).
- **Phase D (partial):** 2 of the 4 redundant code generations removed. Promoting the newer
  generation into `hotshots-generated` was deferred: it changes the build input and needs a
  build test first.

Still open: promoting the newer code generation, RAM dumps in the 72 cited run dirs,
compressing `live-captures-20261208`, the detached external worktree, the `mc0/mc1` policy,
and whether to track `Easter Eggs/` selectively.

## Cross-cutting findings

1. **`port/work/clean` dominates everything** (report 08): 45.0 GB / 69,828 files /
   370 run dirs. CMake build trees 12.0 GB, `ps2_log.txt` traces 11.5 GB, capture payloads
   ~10 GB (`swing.hsgs` alone 8.5 GB), per-run exe/RAM/card dumps ~11.6 GB.
2. **Byte-identical duplication is ~1.77 GiB** (report 12): 4 redundant copies of the
   recompiled C++ generation (~0.9 GiB), 367 duplicate `SCUS_974.01` (~375 MB), vendor
   DLLs/zips, one duplicate exe. Up to ~4.1 GiB if the ISO extraction is treated as
   regenerable. The 32 MiB RDRAM dumps and PCH files hashed **unique** - not dedupable.
3. **Git is safe but leaking value** (report 10): `main` is 9 commits ahead of `origin/main`;
   `worktree-m2-tournament-full-round` has 13 (5 not in `main`, no upstream). `.git` is
   ~97 MiB, of which ~265 MB uncompressed is unreachable garbage from rewritten history.
   Only 102 files tracked; nothing bad is tracked.
4. **Docs have drifted from reality** (reports 02, 03, 04, 06, 09): `INDEX.md`,
   `Full Disassembley/README.md`, `RE-INDEX.md`, `verification.txt`, `AUDIT.md` and the root
   `README.md` each contain stale or wrong claims (details below). Milestone status is
   duplicated across 3-4 documents that already disagree (e.g. M2 "active" vs paused).
5. **Several "canonical" sources are ambiguous** (reports 02, 05, 12): 3 divergent runtime
   sources (dirty PS2Recomp, `clean/src`, God-of-War clone); 5+ staged-code snapshots with
   different dispatch hashes - and the 4 `clean/` copies are **newer** than
   `hotshots-generated` (they contain a signed-compare fix); character stats exist in 3 files;
   tournament stage records in 2.
6. **Evidence lives only on this disk** (reports 01, 07, 10): `Easter Eggs/` is entirely
   gitignored (0 tracked files), `port/work` is gitignored, and PS2Recomp's 18 uncommitted
   changes exist in exactly one copy.

## Action plan

### Phase A - documentation corrections (text only, no moves)

| # | Fix | Where |
|---|---|---|
| A1 | Quick-nav link `docs/superpowers/re/RE-INDEX.md` -> `00-index/RE-INDEX.md`; "441 dirs" -> "441 entries (370 dirs)"; `mc0/mc1` are empty host folders seeded at runtime | `INDEX.md` |
| A2 | "Zero failures" is false (SYSTEM has 1 FAILED: `FUN_002eb560`); TOTAL 7,473,216 -> 7,775,392; remove nonexistent `MOT/`+`TEX/`; point 03 artifacts at `ghidra-ntgui/` (2 are 0 bytes); `functions.csv` 3,007 not 3,012; drop stale "455/455 tests / VDEC blocked / gameplay remaining" block; `*-output/` is PS2Recomp output, not Ghidra | `Full Disassembley/README.md` |
| A3 | State confidence 62/31/2 -> 64/31/0 and refresh date; reword the static-only scope note (live captures are cited, not run) | `docs/superpowers/re/00-index/RE-INDEX.md` |
| A4 | Retitle `verification.txt` "historical snapshot (superseded)" and drop its contradictory "current counts" header | `docs/superpowers/re/00-index/` |
| A5 | `verify_counts.py` is in `tools/`, not 00-index; delete `__pycache__` | `docs/superpowers/re/00-index/README.md` |
| A6 | Tick rate 11-12 -> 11.33 (latest valid; 9.04 for Dec 2; 11.6 sample unsuitable); reconcile "Tournament setup" and "advanced to attract movie" with `RE-INDEX`/`GAP-M2-01`/`GAP-MOVIE-02` or mark superseded | `README.md` |
| A7 | Tool counts 29 (19 Py/10 Java) -> 31 (20 Py/11 Java); git-clean claim is stale | `port/outputs/HotShotsRemastered/AUDIT.md` |
| A8 | Correct PINCH-HIT "not in main tree" sentence (it is merged); add status headers to plans; rename notes to dated filenames; archive executed plans; refresh RE-wave status line | `docs/superpowers/{notes,plans,specs}` |
| A9 | Add one-line "Gaps owned" cross-reference to each domain README; extend `canonical-data.md` (character stats, stage records, stage password, 06 message slice) | `docs/superpowers/re/` |
| A10 | Note `placements.csv` is SSN0-only/gallery-excluded; add `tools/README.md` (pipeline order, Pillow dependency) | `Easter Eggs/` |

### Phase B - repo hygiene (small, reversible)

1. Add `/.tmp-debug/` and `.claude/` to `.gitignore` (currently only in `.git/info/exclude`).
2. Commit `INDEX.md` + the consolidated docs; commit or discard the 14 modified / 16 untracked files.
3. Push `main` (9 commits) and `worktree-m2-tournament-full-round` (13 commits) - **prevents real loss**.
4. After confirming nothing unreachable is needed: `git gc --prune=now` reclaims ~90 MB.
5. Prune the detached `electric-hamster` worktree registration after checking it has no unpushed work.
6. Delete `__pycache__`/`.pyc`, `.tmp-debug/`, `.bak-m2task3` (233 MB, after rollback check), empty dirs.

### Phase C - storage pruning in `port/work` (needs a keep-list first)

Order matters: keep-list -> archive -> delete.

1. **Build a keep-list** of `clean/` run dirs cited in `BUILD.md`, `PINCH-HIT.md`,
   `PERFORMANCE.md` and RE notes (not done yet - medium/high risk if skipped).
2. **Archive first:** gzip the 16 `ps2_log.txt` traces (11.5 GB, typically 10-20x compressible)
   and compress `swing.hsgs` (8.5 GB).
3. **Delete rebuildable:** `clean/build*` CMake trees (12.0 GB) - low risk, rebuild from `clean/src`.
4. **Prune RAM dumps** (`rdram.bin`/`.rdram`, ~6-7 GB) except those tied to open investigations.
   They are unique snapshots, not duplicates.
5. **Live captures:** keep `manifest.json`/`run.json`/`frame.png`; the 1.09 GB of `rdram.bin`
   is compressible first.
6. Dispose of the empty `course-validation/` and stale probe artifacts at `port/work` root.
   Archive the 82 loose scripts (most only run against the old external Codex workspace).

Expected: **~25-35 GB reclaimed** at high/medium confidence; ~12 GB trivially.

### Phase D - deduplication (~1.8 GiB, medium risk)

1. Diff the two code generations fully, promote the newer `clean/` output into
   `hotshots-generated`, then drop the 4 `clean/` copies (~0.9 GiB).
2. Keep `01-iso-extraction/SCUS_974.01`; delete the 367 per-run copies (~375 MB).
3. Keep one vendor binary set; remove release-folder copies.
4. `hotshots-prepared/` is a byte-identical subset of the extraction - remove only after
   repointing Easter Eggs tooling.

### Phase E - structural decisions (need the user's call)

| Decision | Options | Risk |
|---|---|---|
| Folder typo | Rename `Full Disassembley` -> `Full Disassembly` (git mv the 37 tracked files + doc updates) | Low data, medium link churn |
| Canonical runtime source | Commit PS2Recomp's 18 changes (or prove they are in `engine.patch`); decide between PS2Recomp / `clean/src` / God-of-War clone | Medium-high if lost |
| Canonical staged code | `hotshots-generated` vs the newer `clean/` generation | Medium |
| Canonical character stats | `character-stats.csv` (recommended) vs `characters.csv` vs `ai-profiles.csv` | Low |
| Canonical stage records | 08-encounters or 09-tournament, other generated | Low |
| Ghidra sets | Consolidate 10 `ghidra-*` sets into `ghidra/<target>/<pass>` with a supersession manifest | Low-medium |
| `00-workflow/` | Fill it (decompile runners + note) or drop it from the documented structure | Low |
| `mc0/mc1` | Keep as empty runtime mounts (documented) or seed | Low |
| Easter Eggs tracking | Selectively track `FINDINGS.md`, `tools/*.py`, `assets/` (keep CSVs ignored) | Medium (policy) |
| Bulk decompiled C | Keep out of git (current convention is correct); optionally move to ignored workspace | Low-medium |

## Risks to respect before deleting anything

- `port/work` is gitignored: **no VCS recovery**. OneDrive may keep cloud copies, but confirm
  before 10+ GB removals (local delete may not reduce cloud storage).
- Some `clean/` runs are cited as evidence in tracked docs - build the keep-list first.
- The newer recompiled-code generation differs semantically (signed-compare fix): promote
  before deleting.
- `Easter Eggs/` and `docs/superpowers/re/` are irreplaceable analysis - never prune as "generated".

## Report index

| Report | Topic |
|---|---|
| `01-root-and-hidden.md` | Root files, `.claude/`, `.freebuff/`, `.tmp-debug/`, `mc0/mc1` |
| `02-docs-re.md` | RE knowledge base (19 domains, 89 CSVs) |
| `03-docs-plans.md` | Plans, specs, notes |
| `04-port-outputs.md` | Tracked workbench (`port/outputs/HotShotsRemastered`) |
| `05-port-work.md` | Collector space (`port/work`: 46.5 GB, 82 scripts) |
| `06-full-disassembly.md` | ISO extraction + decompilation corpus (30,745 files) |
| `07-easter-eggs.md` | Easter Eggs research bundle |
| `08-cleanup-candidates.md` | Junk patterns + ranked cleanup table |
| `09-doc-consistency.md` | Broken links, stale claims, contradictions |
| `10-git-hygiene.md` | Git state, tracked inventory, dead objects |
| `11-naming-inventory.md` | Path length, names, duplicates, case hazards |
| `12-duplicates.md` | Hashed duplicate sets + reclaimable estimate |
