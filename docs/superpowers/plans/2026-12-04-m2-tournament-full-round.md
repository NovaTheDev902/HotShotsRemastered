# M2 — Tournament Mode, Full Round Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the existing, proven tee-and-first-shot replay through putting, hole completion, multi-hole progression, and the scorecard — the first time this project has gone past one stroke of one hole.

**Architecture:** Static tracing of the still-open gameplay-state fields `PINCH-HIT.md` already named (the active-gameplay-object pointer, the stroke-progression byte, the input-state machine), paired with live-replay verification that extends an already-proven `--input-ticks` schedule and seeded memory card one shot/putt at a time, screenshotting after each extension rather than guessing a long schedule in one shot.

**Tech Stack:** `tools/smoke_native.py` (`--input-ticks`), the seeded `mc0`/`mc1` memory-card pair from `port/work/clean/fps-seeded-check` (or `fps-cmsar-swing-attribution`, which already extends one shot further), Ghidra-decompiled GAME overlay source.

**Spec:** `docs/superpowers/specs/2026-12-04-game-completion-design.md` (M2). Background: `port/outputs/HotShotsRemastered/PINCH-HIT.md` ("Gameplay state" and "Live control candidates" sections — the open fields this plan resolves), `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md` and the M1 commits (the mode-select chain and round-settings transfer this round already went through to reach the tee).

## Global Constraints

- No copyrighted disc-derived asset gets committed; only derived findings (markdown, CSVs, small reference screenshots) are tracked — matches `AUDIT.md`'s existing discipline and the precedent M1 set by committing `replays/m1-confirmation-checkpoint.png` with the user's explicit sign-off. Committing a new gameplay screenshot under `replays/` needs the same sign-off, not an assumed yes.
- **Reuse the proven baseline, don't re-derive it.** `port/work/clean/fps-cmsar-swing-attribution` (same `build-slot-callback` executable, same `cd_image`/`cd_root` as M1) already proves the tick schedule `t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1560:cross;t=1720:cross;t=1860:cross;t=2000:cross;t=2150:cross;t=2400:cross;t=3850:cross;t=3895:cross;t=3940:cross` reaches the first tee and completes one full 3-click swing (confirmed by its own `frame.png`: HUD advances from "1st Stroke"/404y/driver to "2nd Stroke"/366y/5-wood). Its `mc0`/`mc1` are a seeded save (character, course, and round already set up) — copy them into this plan's own replay directories rather than starting from a blank card, which `PINCH-HIT.md` already warns opens "Create Data" and needs a different input sequence entirely.
> **Mode caveat (2026-12-07):** no existing capture is Tournament mode 6. The
> `tour-shot2` dumps are 1P stroke (mode 2) or menu (mode 0), and `fps-cmsar` has no
> mode dump. The tick schedule is a swing/menu baseline only; do not call a
> Tournament tee/shot proven until a mode-6 dump is captured
> (`docs/superpowers/re/09-tournament/M2-NOTE.md`).

- Use `--input-ticks`, never `--input-script` (M0/M1 both found the latter unreliable on this build).
- "Matching the original's behavior" means exact deterministic comparison for state/values (per the game-completion design's Constraints) — a resolved field's value gets checked against a real captured HUD/memory value, not assumed from a plausible-looking write.
- Every existing passing test (`ps2x_tests`, the four IOP suites) stays passing — this plan is investigation/documentation only and shouldn't touch runtime code.

## Review Focus

- **Assuming the swing-completion tick spacing from shot 1 (3850/3895/3940, ~45-tick gaps) transfers unchanged to every later shot and to putting** — a different club, lie, or the putting-specific input mode could need different timing or even a different button. Each new swing/putt task must confirm its own HUD state before and after, not assume the same deltas keep working.
- **Treating "stroke advanced" as "shot succeeded"** — the HUD advancing from "1st Stroke" to "2nd Stroke" with a shorter remaining distance doesn't by itself rule out a penalty (out-of-bounds, water) being *why* the stroke count went up with little distance gained. Check the HUD's own penalty/distance indicators at each step, not just the stroke counter.
- **Assuming putting uses the identical 3-click power/accuracy/impact meter as a full swing** — PS2 golf games often give putting a separate, finer-grained meter or a different control scheme once on the green. Verify this by screenshot before assuming the tee-shot input pattern applies.
- **Conflating the GAME overlay's `+0x1CD` stroke-progression byte (already found: 1 at the tee, 3 after a penalty) with a simple "shots taken" counter** — the gap between values 1 and 3 for a single stroke advance (not 1→2) is exactly the kind of surprising jump that deserves direct verification against the HUD's own stroke number before this plan assumes what the byte means.
- **Running a long blind tick extension to "see what happens"** — exactly the mistake the Review Focus warned M1 about and M1 avoided. Every task that adds ticks screenshots after the addition before adding more.

---

## Task 1: Reproduce the proven one-shot baseline and establish the seeded save

**Files:**
- Create: `port/outputs/HotShotsRemastered/replays/m2-hole1-shot1.json` (receipt once reproduced)

**Interfaces:**
- Produces: a local game-directory with the seeded `mc0`/`mc1` in place and a confirmed-working one-shot replay, that every later task in this plan extends.

- [ ] **Step 1: Copy the seeded memory card and boot file**

Copy `port/work/clean/fps-cmsar-swing-attribution`'s `mc0`, `mc1`, and `SCUS_974.01` into a fresh scratch game directory for this plan's replays.

- [ ] **Step 2: Reproduce the baseline exactly**

Run `tools/smoke_native.py` with `build-slot-callback/Release/HotShotsRemastered.exe`, the copied boot file, `HOTSHOTS_SKIP_MOVIES=1`, `--cd-image` + `--cd-root` (the `hotshots-disc` path from M1, or a fresh `--all-files` extraction if that path is gone), and the exact tick schedule from Global Constraints. Screenshot at a delay past the last tick.

- [ ] **Step 3: Confirm the screenshot matches the known checkpoint**

Compare against `fps-cmsar-swing-attribution/frame.png`: HUD shows "2nd Stroke", `366y` remaining, club `5W`. If it doesn't match, stop and debug before extending anything (per Review Focus: don't build on an unconfirmed baseline).

- [ ] **Step 4: Save the receipt**

Write the run's JSON receipt to `port/outputs/HotShotsRemastered/replays/m2-hole1-shot1.json`.

- [ ] **Step 5: Commit**

```bash
git add port/outputs/HotShotsRemastered/replays/m2-hole1-shot1.json
git commit -m "M2: reproduce the proven one-shot baseline"
```

> **Verification note (2026-12-07):** the worktree run's screenshot matches the known
> HUD, but its receipt is tied to executable SHA-256 `8bfd6f…`, not the known baseline
> `62faea…` or the current `f3b45…`, and its scratch game directory lacks `mc1`. The
> receipt was not copied; this task stays open until a current-build run reproduces it
> with matching provenance.

---

## Task 2: Trace the stroke-progression and active-gameplay-object fields

**Files:**
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` ("Gameplay state" section)

**Interfaces:**
- Consumes: Task 1's confirmed baseline (a screenshot to cross-check findings against).
- Produces: a confirmed meaning for `GAME 0x6CDCD0` and `GAME 0x55DF50`, which Task 4 (hole completion) needs to detect "hole finished" programmatically rather than by eyeballing every screenshot.

- [x] **Step 1: Trace callers of `GAME 0x55DF50`**

`PINCH-HIT.md` already records this writes the active-gameplay object's `+0x1CD` byte (1 at the tee, 3 after an out-of-bounds penalty in an old capture) but doesn't establish its exact meaning. Find every caller and what triggers each call — a stroke-count increment, a penalty flag, or something else.

- [ ] **Step 2: Cross-check against Task 1's baseline**

If `+0x1CD` is a simple stroke counter, it should read `2` after Task 1's confirmed "2nd Stroke" state (if a live memory dump is feasible via `HOTSHOTS_RDRAM_DUMP`); if it jumps further (matching the old capture's 1→3), that confirms it encodes something beyond a plain stroke count (e.g., it may combine stroke number with a penalty flag) — record whichever is actually observed, don't assume either reading.

> Blocked on Task 1: no current-build "2nd Stroke" dump exists yet. The phase-setter
> meaning in Step 1 is static-only until one is captured.

- [x] **Step 3: Record the finding**

Update `PINCH-HIT.md`'s "Gameplay state" section with the confirmed meaning (or the honest open state if it can't be pinned down from static tracing alone).

- [ ] **Step 4: Commit**

```bash
git add port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M2: trace the stroke-progression field"
```

> Not committed in the main tree; the change is staged in the working copy only.

> **Verification note (2026-12-07):** the phase-setter store and the `0/1/2/3` call
> sites in `FUN_00560C70` are verified in the decompiled source. State `2`'s "ball in
> flight" label is inferred, not proven. The updated `PINCH-HIT.md` paragraph from
> worktree commit `9491b0e` is now merged into the main working copy. The live `+0x1CD`
> value at the "2nd Stroke" checkpoint is still not captured, so Step 2 stays open.

---

## Task 3: Extend to hole completion (putting)

**Files:**
- Modify: `port/outputs/HotShotsRemastered/replays/m2-hole1-shot1.json` → superseded by a new `m2-hole1-complete.json`
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` ("Live control candidates")

**Interfaces:**
- Consumes: Task 1's working replay and game directory.

- [ ] **Step 1: Extend the tick schedule by one shot at a time**

Starting from Task 1's confirmed state, add the next swing's three ticks (spaced similarly to the first, per the Review Focus caveat that this spacing is a starting guess, not a rule), screenshot, and confirm the HUD advances (stroke number up, distance down, or a transition to a putting-specific screen if the ball is now on the green).

- [ ] **Step 2: Identify and confirm the putting control scheme**

Once the HUD shows the ball on the green (or close to it), screenshot before guessing further input — per the Review Focus caveat, don't assume the tee-shot's 3-click meter applies unchanged. Adjust the schedule to match whatever control the screen actually shows.

- [ ] **Step 3: Reach hole completion**

Continue extending, one screenshotted step at a time, until the HUD shows the hole as complete (a scorecard entry, a "hole complete" banner, or the transition to hole 2 — whichever actually appears first).

- [ ] **Step 4: Record the finding and save the final schedule**

Update `PINCH-HIT.md`'s "Live control candidates" section with what was confirmed about the swing/putt input state machine (resolving or narrowing the open `GAME 0x647180`/`0x59DF20`/`0x59FE10` candidates `PINCH-HIT.md` already names, to whatever extent this live trace actually pins down). Save the final working tick schedule and its receipt as `port/outputs/HotShotsRemastered/replays/m2-hole1-complete.json`.

- [ ] **Step 5: Commit**

```bash
git add port/outputs/HotShotsRemastered/replays/m2-hole1-complete.json port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M2: extend to hole 1 completion (putting)"
```

---

## Task 4: Advance to hole 2 and reach the scorecard

**Files:**
- Create: `port/outputs/HotShotsRemastered/replays/m2-round-progress.json`
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` (new "Hole and round progression" section)

**Interfaces:**
- Consumes: Task 3's hole-1-complete schedule and save state.

- [ ] **Step 1: Extend past hole 1's completion into hole 2**

Continue the schedule past whatever Task 3 found marks hole completion; confirm the HUD shows hole 2's par/yardage/tee, screenshotting to verify rather than assuming the transition happened cleanly.

- [ ] **Step 2: Locate and confirm the scorecard screen**

Trace or replay toward whatever shows the running score across holes (ROADMAP.md's own target: "character and course confirmation through putting, hole completion, and the scorecard"). Screenshot it directly.

- [ ] **Step 3: Verify the round's save captures this progress**

The design doc's M2 scope explicitly includes "a full round's save" — after reaching hole 2 (or the scorecard), let the replay reach a natural save point (or trigger one, if the game autosaves between holes) and confirm the saved `mc0`/`mc1` reflects the in-progress round (hole number, score, or whatever fields Task 2/3's tracing already identified) when reloaded, not just that the live HUD shows it.

- [ ] **Step 4: Record findings**

Add a "Hole and round progression" section to `PINCH-HIT.md` documenting what was found: how the game signals hole completion, what the hole-2 transition looks like, what the scorecard shows, and whether/how the round's save was confirmed.

- [ ] **Step 5: Commit**

```bash
git add port/outputs/HotShotsRemastered/replays/m2-round-progress.json port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M2: advance to hole 2 and reach the scorecard"
```
