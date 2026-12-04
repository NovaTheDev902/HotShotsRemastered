# Port Project Organization & Documentation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reconcile the local checkout with what's pushed to GitHub, then give the Hot Shots Golf Fore! decompilation/recompilation project the organization it's missing: a map of which decompiled part feeds which rebuilt part, a reference for the 29 undocumented tool scripts, and one verbose, sourced TODO list.

**Architecture:** Five sequential documentation/audit tasks, each producing one new Markdown file under `port/outputs/HotShotsRemastered/` (plus small link edits to existing READMEs). No application code changes. Verification is by reading tracked file listings and by resolving every path a new doc cites, not by a test runner.

**Tech Stack:** Git, GitHub CLI (`gh`), Markdown. The existing codebase is C++ (PS2Recomp-derived runtime) and Python/Java tooling (Ghidra scripts, staging scripts) — this plan does not touch any of it.

**Spec:** None exists as a separate document. The spec is the user's request — "review it again locally and the github, organize the game rebuild and decompilation so we know what parts go with what, add documentation, and a verbose TODO list" — read against the current repo state captured below.

## Global Constraints

- Never add to version control anything derived from the retail disc: the ISO, extracted filesystem contents, raw overlay `.BIN`s, or bulk `decompiled-all/*.c` output. `.gitignore` already excludes these (`*.iso`, `Full Disassembley/01-iso-extraction/`, `Full Disassembley/**/decompiled-all/`, `port/work/`, `Easter Eggs/`, `mc0/`, `mc1/`). Every new doc must say, wherever it names such a path, that the path is local-only and regenerable — never imply a fresh clone contains it.
- Every new Markdown file must be linked from at least one already-discoverable entry point (root `README.md` or `port/outputs/HotShotsRemastered/README.md`), in the same change that adds the file.
- Use this exact canonical list of pipeline stages everywhere a task classifies a tool or a file by stage (do not invent synonyms in one doc and not another):
  1. **Extraction** — pulling files off the retail ISO.
  2. **Decompilation** — Ghidra analysis/decompile of the boot ELF, `NTGUI2.ELF`, and the six `ZZBIN` overlays.
  3. **Seed & recover** — recovering call targets, overlay constructors, and function gaps Ghidra's first pass missed.
  4. **Translate & stage** — turning recovered decompilation into compilable C++ and assembling it into the generated source tree.
  5. **Patch & fix-up** — correctness patches applied to staged output before it compiles.
  6. **Native runtime** — the PS2Recomp-derived runtime library and the Hot-Shots-specific patch it runs under.
  7. **Build** — the CMake wiring that turns staged + native sources into the executable and its optional diagnostic tools.
  8. **Replay, probe & test** — tools that run or exercise the built game for verification.
- Every claim a new doc makes about what is or isn't tracked in git must be backed by an actual `git ls-files` / `git status` check run during that task, not assumed from memory of an earlier task.
- Match the existing docs' register: dense sourced prose (see `PINCH-HIT.md`, `native/PERFORMANCE.md`), not marketing copy. Checklists are fine only in `TODO.md`, which is a new document type for this project.

## Review Focus

- A new doc links to a path that doesn't exist, or that exists locally but isn't tracked, without saying so — the single most likely defect across all four doc-writing tasks, and the one a future contributor on a fresh clone will hit first.
- `PORT-MAP.md` or `TODO.md` describes decompiled source or generated C++ as something a fresh clone contains, when it's actually local-only and must be regenerated — this is the most damaging mistake, since it would send a new contributor looking for files that were never pushed.
- `tools/README.md` (Task 3) and `PORT-MAP.md` (Task 4) disagree about which pipeline stage a given tool belongs to, because they classified it independently instead of Task 4 reusing Task 3's answer.
- `TODO.md` silently drops one of `PINCH-HIT.md`'s explicitly-unresolved items (there are five: the coupon confirmation action, the inventory write, the `MENU 0x51BEA8` coupon link, the live opponent control-flag identity, and the `+0x114` producer) during manual extraction from a long prose document.
- Task 1's `git add` picks up a file that isn't actually one of the nine already-reviewed pending changes, because it was staged with a wildcard instead of being checked against the known list from `git status --short`.

---

## Task 1: Commit and push the already-reviewed pending changes

The previous session's code review already fixed two bugs in files that are sitting uncommitted. Clear this before adding new docs on top, so the audit in Task 2 describes a clean, pushed state instead of a stale one.

**Files:**
- No content changes. Stages and commits exactly the files `git status --short` already lists (9 modified + 8 new, all under `port/outputs/HotShotsRemastered/`).

**Interfaces:**
- Produces: a clean working tree and a pushed `main` that Task 2's audit can describe accurately.

- [ ] **Step 1: Confirm the pending set**

Run: `git status --short`
Expected: exactly these 17 lines (9 ` M`, 8 `??`), all under `port/outputs/HotShotsRemastered/` — no other paths:
```
 M port/outputs/HotShotsRemastered/README.md
 M port/outputs/HotShotsRemastered/ROADMAP.md
 M port/outputs/HotShotsRemastered/native/BUILD.md
 M port/outputs/HotShotsRemastered/native/engine.patch
 M port/outputs/HotShotsRemastered/native/gs_gpu_probe.cpp
 M port/outputs/HotShotsRemastered/native/port.cmake
 M port/outputs/HotShotsRemastered/tools/recover_overlay_gaps.py
 M port/outputs/HotShotsRemastered/tools/smoke_native.py
 M port/outputs/HotShotsRemastered/tools/stage_recompiled.py
?? port/outputs/HotShotsRemastered/PINCH-HIT.md
?? port/outputs/HotShotsRemastered/native/PERFORMANCE.md
?? port/outputs/HotShotsRemastered/native/dx11_live.cpp
?? port/outputs/HotShotsRemastered/native/dx11_live.h
?? port/outputs/HotShotsRemastered/native/gs_replay.cpp
?? port/outputs/HotShotsRemastered/native/gs_trace.h
?? port/outputs/HotShotsRemastered/native/pcsx2gs-accurate-alpha.patch
?? port/outputs/HotShotsRemastered/native/vu_replay.cpp
```
If anything else appears, stop and ask the user whether to include it before continuing — do not fold unrelated work into this commit.

- [ ] **Step 2: Stage exactly that set**

```bash
git add port/outputs/HotShotsRemastered/README.md port/outputs/HotShotsRemastered/ROADMAP.md port/outputs/HotShotsRemastered/native/BUILD.md port/outputs/HotShotsRemastered/native/engine.patch port/outputs/HotShotsRemastered/native/gs_gpu_probe.cpp port/outputs/HotShotsRemastered/native/port.cmake port/outputs/HotShotsRemastered/tools/recover_overlay_gaps.py port/outputs/HotShotsRemastered/tools/smoke_native.py port/outputs/HotShotsRemastered/tools/stage_recompiled.py port/outputs/HotShotsRemastered/PINCH-HIT.md port/outputs/HotShotsRemastered/native/PERFORMANCE.md port/outputs/HotShotsRemastered/native/dx11_live.cpp port/outputs/HotShotsRemastered/native/dx11_live.h port/outputs/HotShotsRemastered/native/gs_replay.cpp port/outputs/HotShotsRemastered/native/gs_trace.h port/outputs/HotShotsRemastered/native/pcsx2gs-accurate-alpha.patch port/outputs/HotShotsRemastered/native/vu_replay.cpp
```

- [ ] **Step 3: Commit**

```bash
git commit -m "Add live DX11 bridge, GS/VU replay tools, and verification docs"
```

- [ ] **Step 4: Verify the commit**

Run: `git status --short` (expect empty) and `git show --stat HEAD` (expect the 17 paths above).

- [ ] **Step 5: Confirm push with the user, then push**

`origin` is a **public** GitHub repo (`NovaTheDev902/HotShotsRemastered`). Ask the user to confirm before pushing. On confirmation: `git push origin main`.

- [ ] **Step 6: Verify the push**

Run: `git log origin/main..HEAD` — expect no output (nothing left unpushed).

---

## Task 2: Local/GitHub tracked-file audit

**Files:**
- Create: `port/outputs/HotShotsRemastered/AUDIT.md`
- Modify: `port/outputs/HotShotsRemastered/README.md` (add one link to the new doc)

**Interfaces:**
- Consumes: the clean, pushed state Task 1 produced.
- Produces: `AUDIT.md`'s "Known gaps" section, which Task 5 (`TODO.md`) must fold in verbatim.

- [ ] **Step 1: Gather the raw facts**

Run, and keep the output to quote from:
- `git ls-files | sed 's#/[^/]*$##' | sort -u` (every tracked directory)
- `git status --short` (expect empty after Task 1)
- `cat .gitignore`

- [ ] **Step 2: Check every relative link in the project's tracked Markdown for a resolvable target**

For each tracked `.md` file (`git ls-files '*.md'`), extract every `](relative/path)` link and confirm the target exists on disk (tracked or not — a link to a local-only path is allowed, but must be labeled as such per Global Constraints). List any link whose target doesn't exist anywhere on disk at all.

- [ ] **Step 3: Write `AUDIT.md`**

Sections, in this order:
1. **What's on GitHub** — one entry per top-level tracked directory from Step 1 (`Full Disassembley/`, `port/outputs/HotShotsRemastered/`, root files), one line each saying what it holds.
2. **What's local-only and why** — one entry per `.gitignore` pattern group from Step 1 (disc image and derived extraction; bulk Ghidra decompiler output; the `port/work/` workbench; `Easter Eggs/`; memory-card folders; build/log output), citing the exact pattern and the reason (copyright, regenerable, or machine-specific).
3. **Known gaps** — every broken or unlabeled link found in Step 2, plus anything else this task noticed that's inconsistent (e.g., a doc describing a tool that no longer exists, or vice versa).

- [ ] **Step 4: Link it**

Add one line to `port/outputs/HotShotsRemastered/README.md` pointing to `AUDIT.md`.

- [ ] **Step 5: Re-verify the link check**

Repeat Step 2 against the now-current set of tracked Markdown files (including the edited README). Expect zero unlabeled broken links.

- [ ] **Step 6: Commit**

```bash
git add port/outputs/HotShotsRemastered/AUDIT.md port/outputs/HotShotsRemastered/README.md
git commit -m "Add local/GitHub tracked-file audit"
```

---

## Task 3: Tool-by-tool reference

**Files:**
- Create: `port/outputs/HotShotsRemastered/tools/README.md`
- Modify: `port/outputs/HotShotsRemastered/README.md` (add one link)

**Interfaces:**
- Consumes: the Global Constraints' 8-stage list (use those exact names).
- Produces: a `tool name → pipeline stage` classification that Task 4 (`PORT-MAP.md`) must read and reuse rather than re-derive.

- [ ] **Step 1: Enumerate every tracked tool file**

Run: `git ls-files port/outputs/HotShotsRemastered/tools` — this is the authoritative file list for this task; don't hand-count from memory.

- [ ] **Step 2: Read each file's own stated purpose**

For each `.py` file, read its module docstring and (if present) its `argparse.ArgumentParser(description=...)` string. For each `.java` file, read its class-level comment and `run()`/`main` method to see what it does to which binary. Do not guess from the filename alone.

- [ ] **Step 3: Write `tools/README.md`**

One entry per file, in the order `git ls-files` printed them, each with: the file name as a heading or bold lead-in, a one-line purpose taken from Step 2, the pipeline stage (exactly one of the 8 Global Constraints names), and — when the tool is specific to one binary or overlay (BOOT, NTGUI, SYSTEM, GAME, MENU, MOVIE, OFFMN, or ONMN) rather than general-purpose — which one.

- [ ] **Step 4: Link it**

Add one line to `port/outputs/HotShotsRemastered/README.md` pointing to `tools/README.md`.

- [ ] **Step 5: Verify completeness**

Diff the file list from Step 1 against the set of headings/entries actually written in `tools/README.md`. Expect a 1:1 match with no omissions and no entries for files that aren't in Step 1's list.

- [ ] **Step 6: Commit**

```bash
git add port/outputs/HotShotsRemastered/tools/README.md port/outputs/HotShotsRemastered/README.md
git commit -m "Document every tracked tool script and its pipeline stage"
```

---

## Task 4: Decompilation-to-rebuild component map

**Files:**
- Create: `port/outputs/HotShotsRemastered/PORT-MAP.md`
- Modify: `port/outputs/HotShotsRemastered/README.md` (add one link)

**Interfaces:**
- Consumes: `tools/README.md`'s stage classification (Task 3) — read it, don't reclassify independently. `AUDIT.md`'s tracked/untracked breakdown (Task 2) for the "what's local-only" callouts.
- Produces: the per-binary/overlay mapping that `TODO.md` (Task 5) cites when an open item names a specific overlay.

- [ ] **Step 1: Get the authoritative component/overlay names**

Read `port/outputs/HotShotsRemastered/native/port.cmake`'s `HOTSHOTS_COMPONENT` `foreach` list and run `python tools/stage_recompiled.py --help` to read the batch names it accepts. Use these exact names for the per-binary sections in Step 3 — don't invent new ones.

- [ ] **Step 2: Draw the pipeline**

At the top of `PORT-MAP.md`, write one short paragraph or ASCII flow walking the 8 Global Constraints stages in order, naming which tracked file(s) implement each stage (pull this from `tools/README.md`, Task 3's output — read it, don't re-derive).

- [ ] **Step 3: Write one section per binary/overlay**

For each of BOOT (`SCUS_974.01`), `NTGUI2.ELF`, SYSTEM, GAME, MENU, MOVIE, OFFMN, and ONMN: where its decompiled source lives (citing the local-only `Full Disassembley/0X-.../decompiled-all/` path and noting per Global Constraints that it's regenerable, not tracked), which generated-C++ directory it becomes (`port/work/hotshots-generated/<name>/` — also local-only), and which native build target ultimately consumes it (per `port.cmake`'s component wiring from Step 1).

- [ ] **Step 4: Link it**

Add one line to `port/outputs/HotShotsRemastered/README.md` pointing to `PORT-MAP.md`.

- [ ] **Step 5: Verify every cited path**

For each path `PORT-MAP.md` names: if it claims the path is tracked, confirm with `git ls-files <path>`; if it claims the path is local-only, confirm it exists on disk with `ls <path>` (or that the pattern matches `.gitignore`). Fix any path that resolves to neither.

- [ ] **Step 6: Commit**

```bash
git add port/outputs/HotShotsRemastered/PORT-MAP.md port/outputs/HotShotsRemastered/README.md
git commit -m "Map each decompiled overlay/binary to its rebuilt output"
```

---

## Task 5: Verbose, sourced TODO list

**Files:**
- Create: `port/outputs/HotShotsRemastered/TODO.md`
- Modify: `port/outputs/HotShotsRemastered/README.md` and root `README.md` (one link each)

**Interfaces:**
- Consumes: `ROADMAP.md`, `PINCH-HIT.md`, `native/PERFORMANCE.md` (existing), and `AUDIT.md`'s "Known gaps" section (Task 2) — every open item in all four must appear in `TODO.md`.

- [ ] **Step 1: Extract every open item**

Read `ROADMAP.md`, `PINCH-HIT.md`, `native/PERFORMANCE.md`, and `AUDIT.md` in full. List, in a scratch note (not yet `TODO.md`), every item each document leaves open — including, at minimum, `PINCH-HIT.md`'s five explicitly-unresolved items (coupon confirmation action, inventory write, the `MENU 0x51BEA8` coupon link, the live opponent control-flag identity, and the `+0x114` producer) and `PERFORMANCE.md`'s stated next steps (the VIF/VU batched-pipeline decision, translation-coverage extension for the two classified VU hotspot images, and shared-texture presentation).

- [ ] **Step 2: Write `TODO.md`**

Organize under the 8 Global Constraints pipeline stages plus two extra sections, "Gameplay verification" and "Documentation & organization". Each item is a `- [ ]` checkbox followed on the same bullet by: a one-line statement of what "done" looks like, and a citation of which source document and section it came from (e.g. "(PINCH-HIT.md, Coupon catalog)"). Every item from Step 1's scratch list must appear exactly once.

- [ ] **Step 3: Link it**

Add one line each to `port/outputs/HotShotsRemastered/README.md` and the root `README.md`'s Status section.

- [ ] **Step 4: Verify nothing was dropped**

Re-read the Step 1 scratch list against the written `TODO.md` line by line. Confirm a 1:1 match, and confirm every checkbox has both a "done" clause and a source citation (grep for lines starting with `- [ ]` and check each one isn't bare).

- [ ] **Step 5: Commit**

```bash
git add port/outputs/HotShotsRemastered/TODO.md port/outputs/HotShotsRemastered/README.md README.md
git commit -m "Add a verbose, sourced project TODO list"
```

- [ ] **Step 6: Confirm push with the user, then push**

Same public-repo confirmation as Task 1, Step 5: `git push origin main` once the user agrees.
