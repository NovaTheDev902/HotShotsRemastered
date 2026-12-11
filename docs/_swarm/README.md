# Documentation Swarm

A parallel survey of this repository (112,890 files, ~53 GB), run to document each
area and produce an organization plan. Each subagent is read-only and writes exactly
one report here. Nothing in the repository is moved or deleted by the swarm.

**Start with [`00-CONSOLIDATION.md`](00-CONSOLIDATION.md)** - the synthesis: cross-cutting
findings, a phased action plan, and the decisions that need the owner's call.

| # | Report | Scope |
|---|---|---|
| 01 | `01-root-and-hidden.md` | Root files, `.claude/`, `.freebuff/`, `.tmp-debug/`, `mc0/`, `mc1/` |
| 02 | `02-docs-re.md` | `docs/superpowers/re/` (19 RE domains + index) |
| 03 | `03-docs-plans.md` | `docs/superpowers/plans/`, `specs/`, `notes/`, `docs/README.md` |
| 04 | `04-port-outputs.md` | `port/outputs/HotShotsRemastered/` (native build, tools, replays, diagnostics) |
| 05 | `05-port-work.md` | `port/work/` (PS2Recomp clone, clean runs, captures, generated code, scripts) |
| 06 | `06-full-disassembly.md` | `Full Disassembley/` (ISO tree, boot/GUI ELFs, overlays, symbols, logs) |
| 07 | `07-easter-eggs.md` | `Easter Eggs/` (findings, CSVs, assets, tools) |
| 08 | `08-cleanup-candidates.md` | Build artifacts, temp files, stale/duplicated trees across the repo |
| 09 | `09-doc-consistency.md` | Cross-check the root docs and their links against reality |
| 10 | `10-git-hygiene.md` | Git status, tracked vs ignored, large objects, submodules |
| 11 | `11-naming-inventory.md` | Naming problems: spaces, conflicts, odd extensions, long paths |
| 12 | `12-duplicates.md` | Duplicated content across build/generated trees |

Consolidation (updated root `INDEX.md`, organization plan) happens after all reports land.
