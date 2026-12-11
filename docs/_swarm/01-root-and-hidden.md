# 01 — Repository Root and Hidden/Aux Directories

Scope: root files, `.claude/`, `.freebuff/`, `.tmp-debug/`, `mc0/`, `mc1/`.
Read-only survey; worktree contents were not descended into.

## Purpose

The root is the entry point for a Hot Shots Golf Fore! (SCUS-97401) PS2Recomp port workbench:
project docs (`README.md`, `INDEX.md`), the upstream license, ignore rules, the local retail ISO,
and three local-tooling directories plus two memory-card host folders. The real payload lives in
`docs/`, `port/`, `Full Disassembley/` and `Easter Eggs/` (covered by other reports).

## Inventory

| Item | Type | Size | Contents | Purpose / notes |
|---|---|---|---|---|
| `INDEX.md` | file | 4,987 B | 97 lines | Master table-of-contents. **Untracked in git.** |
| `README.md` | file | 1,694 B | 20 lines | Project overview, status, build pointers. **Modified, uncommitted.** |
| `LICENSE-PS2Recomp.md` | file | 35,497 B | GPL v3 text | Upstream PS2Recomp license. Tracked. |
| `.gitignore` | file | 1,125 B | 51 lines | Ignores ISO, extracted assets, bulk decompile output, build dirs, saves, binaries. Tracked. |
| `Hot Shots Golf Fore!.iso` | file | 2,915,729,408 B (~2.72 GiB) | retail disc image | Local only; matches `*.iso` ignore rule; not tracked. Not read. |
| `.claude/` | dir | 121 files, ~5.1 MB total | `scheduled_tasks.lock` (124 B) + `worktrees/m2-tournament-full-round/` | Live task lock (PID 48564, session `63190866-…`, 2026-12-04). Excluded via `.git/info/exclude`, not `.gitignore`. |
| `.claude/worktrees/m2-tournament-full-round/` | linked worktree | 120 files, ~5.1 MB | own `.git` file, `docs/`, `port/`, `Full Disassembley/`, `AGENTS.md`, `PROJECT.md`, … | Branch `worktree-m2-tournament-full-round` at `c744290`; marked **locked** in `git worktree list`. Not descended. |
| `.freebuff/` | dir | 2 files, 151 B | `project-id` (37 B UUID), `.gitignore` (114 B) | Freebuff Desktop project metadata. Its own `.gitignore` ignores both files, so nothing is committable. |
| `.tmp-debug/` | dir | 1 file, 137,830 B | `dx11-tick5000.png` (2026-12-07) | Ad-hoc debug screenshot. **Not gitignored** (`git status` shows `?? .tmp-debug/`). |
| `mc0/` | dir | 0 files | empty | Memory-card host folder, gitignored (`mc0/`). |
| `mc1/` | dir | 0 files | empty | Memory-card host folder, gitignored (`mc1/`). |

Also registered by git but outside this directory: a linked worktree at
`C:/Users/Brayd/.local/share/kilo/worktree-pool/hotshotsremasterd-53e3f90d6d1f/electric-hamster`
(detached HEAD, `6422b72`).

## Accuracy of existing docs

`INDEX.md`'s "Root" table is mostly accurate: `README.md`, `LICENSE-PS2Recomp.md`, `.gitignore`,
the ISO ("local only, not committed" — confirmed untracked and ignored), `INDEX.md`, `.tmp-debug/`
(exactly `dx11-tick5000.png`), `.freebuff/` and `.claude/` all match reality.

One row is wrong:

- `mc0/`, `mc1/` — documented as "Seeded memory-card images used by the native runtime". Both
  folders are **empty** on disk. They are gitignored host folders that the runtime presumably
  recreates; they do not currently contain seeded images.

`README.md` is consistent with the root layout (ISO and saves are outside version control).

## Issues found

1. **`.tmp-debug/` is not ignored.** A 135 KB ephemeral screenshot sits at the root, untracked and
   unignored; `git add -A` would commit it.
2. **`INDEX.md` is untracked.** The master index exists only locally, and `README.md` has
   uncommitted edits, so the documented map can drift from what is committed.
3. **`.claude/` is excluded only by `.git/info/exclude`** (machine-local), not by `.gitignore`.
   On another clone the nested worktree would appear as a large untracked tree. The lock file is
   live process/session state (PID, timestamp) and should never be committed.
4. **Two linked worktrees are registered**, one outside the repo (`electric-hamster`, detached) and
   the in-repo `m2-tournament-full-round` marked "locked". Stale registrations can confuse tooling
   and `git worktree` commands.
5. `mc0/` and `mc1/` are empty root clutter, though harmless because they are ignored.
6. `.freebuff/` is fine — self-ignoring metadata; nothing to clean up.

## Organization recommendations

| Action | Risk |
|---|---|
| Add `.tmp-debug/` to `.gitignore` (or move the PNG under the already-ignored `port/outputs/HotShotsRemastered/diagnostics/`, or delete it) | Low |
| Add `.claude/` (or `.claude/worktrees/` + `scheduled_tasks.lock`) to `.gitignore`'s local-tooling section so the rule is shared, not machine-local | Low |
| Commit `INDEX.md` and the `README.md` edits once the docs swarm consolidates them | Low |
| Remove the empty `mc0/`/`mc1/` from the root (runtime recreates them) or leave as-is; they are ignored either way | Low |
| Keep `.freebuff/` untouched; leave the ISO where it is (ignored) unless disk pressure argues for moving it outside the workbench | Low |
| After confirming no unpushed work, prune the stale `electric-hamster` worktree registration and unlock/remove the `m2` worktree when finished | Medium (could discard unmerged work) |

## Open questions

- Is `INDEX.md` intended to be committed, or is it a local working map?
- Is the `electric-hamster` worktree still active, or a leftover registration safe to prune?
- Are `mc0/`/`mc1/` expected to be seeded with saves at runtime, or are they just empty host dirs?
- Should the `m2-tournament-full-round` worktree's docs/port changes be merged back into `main`?
