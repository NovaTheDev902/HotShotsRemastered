# M0 — Mode Catalogue Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a concrete, enumerated list of every mode SYSTEM `0x22E380`'s overlay-select dispatch can reach, replacing the game-completion design's assumed mode list with a verified checklist M1 onward can be planned against.

**Architecture:** Static cross-reference analysis (a new Ghidra script finds every write to the mode-select field `0x004F9BA8`) joined against the existing menu string-table findings in `PINCH-HIT.md` (to name each mode), then cross-checked against one live menu-sweep replay so the catalogue isn't purely static-analysis guesswork.

**Tech Stack:** Ghidra headless scripting (Java, following this project's existing `tools/*.java` style), Markdown, `tools/smoke_native.py` for the replay.

**Spec:** `docs/superpowers/specs/2026-12-04-game-completion-design.md` (M0). Background: `port/outputs/HotShotsRemastered/PINCH-HIT.md` (the only existing lead: SYSTEM `0x22E380` reads `0x004F9BA8`; mode 0 → MENU `0x53CE00`, mode 1 → GAME `0x559400`), `port/outputs/HotShotsRemastered/PORT-MAP.md` (pipeline stage names used below).

## Global Constraints

- No copyrighted disc-derived asset (raw binaries, bulk decompiled `.c` output) gets committed — analysis runs against a locally supplied disc and only small, derived findings (CSVs, catalogues) are tracked, matching `AUDIT.md`'s existing discipline.
- Every existing passing test (`ps2x_tests`, the four IOP suites) stays passing; this plan doesn't touch runtime code, so this should hold trivially, but the final task's replay step still confirms the build it runs against is the one with all tests green.
- "Matching the original's behavior" for anything discovered here means exact deterministic comparison (the menu's own displayed string, the mode-select field's actual written value) — not a feel judgment, per the design doc's Constraints.
- `MODE-CATALOGUE.md` and its supporting CSV are the only new tracked files besides the one Ghidra script; this plan does not create a new `replays/` convention casually — see Task 3 for why one file there is justified.

## Review Focus

- **A menu option that's conditionally hidden under the current save state** (locked content, a mode that only appears with certain profile data) could make Task 3's replay under-count modes Task 1/2 found statically. Task 3's step 3 treats a static/replay mismatch as an open item, never as silent resolution in either direction.
- **A write to `0x004F9BA8` that's a reset/default (e.g., zeroing it on boot or on returning to the title) rather than a genuine menu selection** could inflate Task 1's writer count with a non-mode entry. Task 1's step 4 requires classifying each writer as "menu selection" or "reset/default" before it counts toward the catalogue.
- **A mode reachable by a mechanism other than `0x004F9BA8` entirely** (VS Mode is already called out in `PINCH-HIT.md` as distinct from Tournament, with no confirmed link to this field) would be invisible to this plan's whole approach. Task 1's step 1 explicitly checks whether the dispatch at `0x22E380` is the only overlay-select mechanism before treating its field as the complete picture.
- **Visual menu order not matching the internal mode-value order** (a UI reorder layer between the enum and the displayed list) could mismatch Task 2's label-to-value join if done by position instead of by traced value. Task 2's step 2 requires tracing each writer's containing function back to its menu-option callback, not assuming display order.
- **A writer whose written value is computed (not a literal immediate)** — e.g., an index copied from a loop variable — isn't resolvable to one mode value by static reading alone. Task 1's step 4 requires marking these "computed — needs runtime trace" rather than guessing a value.

---

## Task 1: Enumerate every write to the mode-select field

**Files:**
- Create: `port/outputs/HotShotsRemastered/tools/CollectModeSelectWriters.java`
- Create: `port/outputs/HotShotsRemastered/native/mode-select-writers.csv`
- Create: `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md` (started; filled further in Tasks 2–3)

**Interfaces:**
- Produces: `mode-select-writers.csv` with columns `Overlay,WriterAddress,ContainingFunction,WrittenValue,Classification` — Task 2 reads this file by those exact column names.

- [ ] **Step 1: Decompile and read SYSTEM `0x22E380` in full**

Use `tools/DecompileAtAddress.java` against the SYSTEM overlay program (per `PORT-MAP.md`'s SYSTEM entry) to get a complete decompilation of `0x22E380`, beyond the partial read already recorded in `PINCH-HIT.md`. Record in `MODE-CATALOGUE.md`'s new "Dispatch shape" section whether it's a bounded `if`/`else` chain, a `switch`, or a jump table, and what the maximum literal value it checks against `0x004F9BA8` is — this answers the Review Focus question of whether this one field is the complete overlay-select mechanism, or whether the function also branches on something else for some modes.

- [ ] **Step 2: Write `CollectModeSelectWriters.java`**

A Ghidra script, `-scriptPath`-compatible like the existing `tools/*.java` scripts, taking one argument: the target address (hex string, e.g. `0x004F9BA8`). For the current program, find every reference to that address where the reference type is a write (Ghidra's reference analysis already resolves most `lui`/`addiu` address-construction pairs to a direct reference on this kind of code, per how the existing `CollectMissingOverlayTargets.java` leans on Ghidra's own flow/reference analysis rather than decoding operands by hand). For each write reference, record: the containing function's entry address (or "none" if it's at top level), and, where the written value is a literal constant Ghidra's analysis can determine, that value. Print one CSV line per writer to stdout in the column order given above, leaving `WrittenValue` blank and `Classification` as `unclassified` when the value isn't statically determinable.

- [ ] **Step 3: Run the script against SYSTEM, MENU, GAME, and OFFMN**

Run `CollectModeSelectWriters.java` with `0x004F9BA8` against each of the four overlay programs already analyzed in `Full Disassembley/04-overlays/`. Concatenate the output into `port/outputs/HotShotsRemastered/native/mode-select-writers.csv`, prefixing each row with its source overlay in the `Overlay` column.

- [ ] **Step 4: Classify every writer**

For each row, read its containing function and fill in `Classification` as one of: `menu-selection` (the write sits in a menu-option callback reached by a visible UI choice), `reset-default` (the write is a zero/default on boot, title return, or similar — not a mode choice), or `computed` (the written value isn't one literal — per the Review Focus item, these need a runtime trace, not a guess, and are carried into Task 3 rather than resolved here). Update `mode-select-writers.csv` in place.

- [ ] **Step 5: Start `MODE-CATALOGUE.md`**

Create the file with a "Dispatch shape" section (Step 1's finding), and a table seeded from every `menu-selection`-classified row in the CSV: `Mode value | Writer address | Overlay+function it loads (from `0x22E380`'s own cases where known) | Display name (blank — Task 2) | Confirmed in replay (blank — Task 3)`.

- [ ] **Step 6: Commit**

```bash
git add port/outputs/HotShotsRemastered/tools/CollectModeSelectWriters.java port/outputs/HotShotsRemastered/native/mode-select-writers.csv port/outputs/HotShotsRemastered/MODE-CATALOGUE.md
git commit -m "Enumerate every write to the mode-select field"
```

---

## Task 2: Name each discovered mode from the menu string tables

**Files:**
- Modify: `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md`

**Interfaces:**
- Consumes: `mode-select-writers.csv`'s `menu-selection` rows from Task 1, and the two menu text-table findings already in `PINCH-HIT.md` ("Menu text and confirmation": MENU `0x544910` indexing table `0x554E20`, MENU `0x554D30` indexing table `0x555EE0`).

- [ ] **Step 1: Read both menu text tables in full**

Using `tools/DecompileAtAddress.java` and the raw MENU overlay data, list every string entry in both tables (`0x554E20` and `0x555EE0`), not just the two entries `PINCH-HIT.md` already names (the coupon-related `0x1AC`/`0x1CC` and `0x65`). Record the full list in a new `MODE-CATALOGUE.md` appendix, "Menu string tables."

- [ ] **Step 2: Trace each `menu-selection` writer to its menu-option callback**

For each `menu-selection` row from Task 1, follow its containing function's callers until reaching the menu dispatch that registers it as a specific option (the same kind of caller-tracing `PINCH-HIT.md`'s "OFFMN `0x576FA0`" entry already does), and read which text-table index that option displays. This is a by-value trace, not a by-position guess — the Review Focus item this step closes.

- [ ] **Step 3: Fill in the catalogue's Display name column**

For every mode value successfully traced to a text index, write the matching string from Step 1's appendix into `MODE-CATALOGUE.md`'s Display name column. For any mode value that can't be traced this way, write `unresolved — needs runtime trace` rather than leaving it blank, so Task 3 knows which rows still need work.

- [ ] **Step 4: Commit**

```bash
git add port/outputs/HotShotsRemastered/MODE-CATALOGUE.md
git commit -m "Name each discovered mode from the menu string tables"
```

---

## Task 3: Cross-check the catalogue against a live menu-sweep replay

**Status: deferred, by explicit decision (not attempted to completion).** Every locally-available built executable reaches only a black screen after the title under `HOTSHOTS_SKIP_MOVIES=1`, regardless of `start`-press timing. The underlying cause is a known build/staging reproducibility gap (`BUILD.md`, `ADR-001`): no current, working staged translation + fresh build is available locally, and producing one requires building the `ps2xRecomp` tool and retranslating BOOT from scratch (no translated boot C++ exists locally at all) — a multi-hour effort in its own right. Decided to merge M0 with Tasks 1-2's structural catalogue as the deliverable and open a separate, dedicated follow-up plan for "produce a current, working staged build" rather than absorb that scope here. See the session ledger (`'.superpowers/sdd/2026-12-04-m0-mode-catalogue/progress.md'`) for the full investigation trail.

**Files:**
- Create: `port/outputs/HotShotsRemastered/replays/m0-menu-sweep.txt` (the `--input-script` schedule)
- Modify: `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md`

**Interfaces:**
- Consumes: the catalogue table from Tasks 1–2 (every row, including `unresolved` and `computed` ones).

This is the plan's one piece of the "checked-in, repeatable replay" the design doc requires per milestone — committing `replays/m0-menu-sweep.txt` here establishes that directory as the convention every later milestone's plan should reuse, rather than each inventing its own location.

- [ ] **Step 1: Write the menu-sweep input script**

An `--input-script`-format schedule (per `tools/smoke_native.py`'s existing syntax, e.g. `"t=40:cross;t=45:start"`) that, from the title screen, navigates into the main menu and presses the directional input needed to visit every option the catalogue lists, pausing on each long enough for `HOTSHOTS_TRACE_MENU_TICK` to log it, then backs out (Circle) before committing to any mode — this sweep only observes, it never actually enters a mode.

- [ ] **Step 2: Run the replay**

```bash
python tools/smoke_native.py <executable> <boot> --log <path> --input-script "$(cat replays/m0-menu-sweep.txt)"
```

With `HOTSHOTS_TRACE_MENU_TICK` set in the environment per `native/BUILD.md`'s existing usage, against a current Release build with all `ps2x_tests` passing.

- [ ] **Step 3: Compare the replay's distinct options against the catalogue**

Read the resulting trace log. For each option the trace passed through, confirm its displayed text matches a `Display name` in `MODE-CATALOGUE.md`. Record three outcomes in a new "Confirmed in replay" column: `yes` (text matched a catalogue row), `mismatch` (a traced option's text doesn't match anything in the catalogue — an open item, never silently resolved either way per the Review Focus item on hidden/conditional options), or `not reached` (a catalogue row, especially an `unresolved` or `computed` one from Tasks 1–2, that the sweep didn't pass through at all — also an open item, since it may be conditionally hidden under the current save state).

- [ ] **Step 4: Commit**

```bash
git add port/outputs/HotShotsRemastered/replays/m0-menu-sweep.txt port/outputs/HotShotsRemastered/MODE-CATALOGUE.md
git commit -m "Cross-check the mode catalogue against a live menu-sweep replay"
```
