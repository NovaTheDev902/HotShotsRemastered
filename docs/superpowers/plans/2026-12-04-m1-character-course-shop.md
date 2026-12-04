# M1 — Character/Course/Equipment Select and Shop/Coupon Flow Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Resolve PINCH-HIT.md's three open items (the coupon confirmation action, the inventory write, and MENU `0x51BEA8`'s real purpose), map MODE-CATALOGUE.md's unnamed state-3 item codes to the actual character/course/equipment/shop screens, and verify the whole chain with a live replay — finishing the flows every other mode (Tournament, VS, etc.) depends on.

**Architecture:** Static reverse-engineering (reading decompiled C, disassembly, and an existing Ghidra project) to resolve each open field, followed by a live replay that extends a already-proven working input recipe past Character Select into course/equipment/shop screens to confirm the static findings and read real on-screen names (now known to be actual readable text, not glyph-encoded — see the M0 correction in `MODE-CATALOGUE.md`).

**Tech Stack:** Ghidra (a working `.gpr` project for MENU already exists locally), `tools/smoke_native.py` (`--input-ticks`, not `--input-script` — see Global Constraints), Markdown/CSV deliverables matching M0's style.

**Spec:** `docs/superpowers/specs/2026-12-04-game-completion-design.md` (M1). Background: `port/outputs/HotShotsRemastered/PINCH-HIT.md` (the three open items this plan resolves), `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md` (M0's findings: the mode-select chain and state-3's 13 unnamed item codes), `port/work/clean/pinch-hitter/static-verification.md` (a prior session's deeper trace — read this before re-deriving anything it already covers, including its own "Required evidence before wiring autoplay" checklist).

## Global Constraints

- No copyrighted disc-derived asset gets committed; only derived findings (CSVs, catalogues, markdown) are tracked — matches `AUDIT.md`'s existing discipline.
- "Matching the original's behavior" means exact deterministic comparison for state/values (per the game-completion design's Constraints) — a resolved field's value gets verified against a real save/memory dump, not assumed from a plausible-looking write.
- **Use `--input-ticks`, not `--input-script`, for any live replay in this plan.** M0 found `--input-script` (wall-clock `start` presses) never got past a black screen on the same executable; `port/work/clean/character-tick-replay/input.json` proves `--input-ticks` with the schedule `t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;t=1624:cross;t=1910:cross;t=2244:cross;t=2630:down;t=2893:cross;t=3188:cross;t=3477:start;t=3712:cross` (plus `HOTSHOTS_SKIP_MOVIES=1`) reaches Character Select with a fully readable screen, on the exact same `build-slot-callback` executable M0 tested. Start every live-replay task in this plan from that known-working recipe, extending the tick schedule forward rather than guessing a new one from scratch.
- Use `cd_root` = `C:\Users\Brayd\Documents\Codex\2026-10-20\i-w\work\hotshots-disc` (confirmed still present locally, and more complete than a fresh `--all-files` extraction — it has course/common asset directories a bare `prepare_disc.py` output doesn't need for boot alone) for any live replay, unless it's gone by execution time, in which case fall back to a fresh `--all-files` extraction as M0 did.
- A Ghidra project for MENU already exists at `port/work/clean/pinch-hitter/PinchHitter.gpr` (with `MENU.elf`) — try opening and using it in headless mode before assuming a `.gpr` has to be built from scratch, unlike M0's `CollectModeSelectWriters.java` which had none available.
- Every existing passing test (`ps2x_tests`, the four IOP suites) stays passing — this plan is investigation/documentation only and shouldn't touch runtime code, so this should hold trivially; the live-replay task still confirms it's running the build with all tests green.

## Review Focus

- **Confusing the coupon's catalog ID (`0x3A`) with MENU `0x51BEA8` because they're structurally similar** — `PINCH-HIT.md` already states there's no evidence linking them. Task 2 (resolving `0x51BEA8`) must trace it independently, not assume a relationship because the two fields look alike.
- **Treating a character-select state as the only path, the way M0's catalogue wrongly treated state 3 as the complete mode list** — M0 found MENU state 2 bypasses state 3 entirely for a direct GAME launch; character/course/equipment select may have its own bypass or shortcut paths. Task 3's mapping must note explicitly if a screen is reachable only via the 13 cataloged items or also some other way, not assume completeness.
- **Conflating MENU state identifiers (`0xc`/`0xd`/`0xe`, M0's state-3 transition targets) with `bRam0051bc90`'s *values* `0xd`/`0xe` (different numeric domain, found by M0 in SYSTEM/ONMN writers)** — these look alike but aren't shown to be the same thing. Task 3 must verify any claimed link between them with an actual trace, not note the numeric coincidence as if it were evidence.
- **Relying on stale saved dumps** (`static-verification.md`'s and `PINCH-HIT.md`'s cited hub/Tournament memory-card dumps are from earlier sessions) **without confirming the coupon/inventory state they show is still representative** — Task 2's inventory-write finding should be checked against a fresh dump from this plan's own replay, not only the old cited ones.
- **Assuming the live replay (Task 4) will "just work" from a guessed input schedule**, the way M0's deferred Task 3 failed repeatedly — Task 4 must start from the proven tick schedule above and extend it incrementally (screenshot after each new addition), never attempt a long blind schedule to an unverified screen in one shot.

---

## Task 1: Survey existing evidence and establish the open-items baseline

**Files:**
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` (add a short "M1 baseline" note, not a rewrite)

**Interfaces:**
- Produces: a confirmed list of what's already known vs. still open, that Tasks 2–4 cite instead of re-deriving.

- [ ] **Step 1: Read every source this plan is grounded in, in full**

`PINCH-HIT.md`, `port/work/clean/pinch-hitter/static-verification.md`, `port/work/clean/character-tick-replay/input.json` and `checkpoint.png`, `port/work/clean/character-confirmation-trace/input.json`, and `MODE-CATALOGUE.md`'s state-3 table and "Other `bRam0051bc90` writers" section.

- [ ] **Step 2: Write the baseline note**

In `PINCH-HIT.md`, add one short section listing: what's already confirmed (cite the source file for each), and the exact three open items this plan resolves (coupon confirmation action, inventory write, `0x51BEA8`'s purpose) plus the state-3 → screen mapping gap from `MODE-CATALOGUE.md`. This is the list Tasks 2–4 check off, not a new investigation.

- [ ] **Step 3: Commit**

```bash
git add port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M1: survey existing evidence and set the open-items baseline"
```

---

## Task 2: Resolve the coupon confirmation action and inventory write

**Files:**
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` ("Coupon catalog" section)

**Interfaces:**
- Consumes: Task 1's baseline list.
- Produces: the confirmed confirmation-callback address and inventory-write address, which Task 4's live replay checks against a fresh dump.

- [ ] **Step 1: Resolve the caller that selects coupon help and its confirmation callback**

Per `static-verification.md`'s "Required evidence" item 1: trace from MENU `0x554D30`'s entry `0x65` (the count-aware coupon prompt) to the actual input handler that confirms a selection, using the `PinchHitter.gpr` project if it opens, or the decompiled MENU `.c` output otherwise.

- [ ] **Step 2: Trace the confirmation into the inventory write**

Follow the confirmed callback into SYSTEM `0x2E4ED0`/`0x2E4EE0`/`0x2E4F10` (read/increment/spend the coupon count at `record + 0x3F`) and OFFMN `0x58F720` (the increment router for catalog ID `0x3A`) — `PINCH-HIT.md` already names these; confirm the actual call chain reaches them from the resolved confirmation callback, not just that they exist.

- [ ] **Step 3: Record the finding**

Update `PINCH-HIT.md`'s "Coupon catalog" section: replace "the confirmation action and inventory write remain unresolved" with the actual resolved chain (addresses, and what each step does), or, if a step can't be resolved statically, mark it `unresolved — needs runtime trace` per the same convention `MODE-CATALOGUE.md` uses, rather than leaving the old "remain unresolved" sentence standing unchanged.

- [ ] **Step 4: Commit**

```bash
git add port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M1: resolve the coupon confirmation action and inventory write"
```

---

## Task 3: Resolve MENU `0x51BEA8`'s actual purpose

**Files:**
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` ("Coupon catalog" section)

**Interfaces:**
- Consumes: Task 1's baseline list.

- [ ] **Step 1: Trace the three copy routines PINCH-HIT.md already names**

Read MENU `0x54F610`, `0x550344`, and `0x550EC4` (the routines that already copy `0x51BEA8` between records) in full, and identify what record/structure each belongs to and what else is stored alongside it in that structure — that context is usually enough to name a field even without a direct text reference.

- [ ] **Step 2: Record the finding**

Update `PINCH-HIT.md`: replace "there is currently no evidence tying this field to the coupon" with what the field actually is (or, if it genuinely can't be resolved statically, say so explicitly and name what a live trace would need to check, per the Review Focus item on not assuming a coupon link).

- [ ] **Step 3: Commit**

```bash
git add port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M1: resolve MENU 0x51BEA8's purpose"
```

---

## Task 4: Map state-3 item codes to character/course/equipment/shop screens

**Files:**
- Modify: `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md` (fill in `Display name` for the items this task resolves)
- Modify: `port/outputs/HotShotsRemastered/PINCH-HIT.md` (cross-link)

**Interfaces:**
- Consumes: `MODE-CATALOGUE.md`'s state-3 table (13 item codes) and "Other `bRam0051bc90` writers" section from M0.
- Produces: `Display name` values Task 5's replay checks against the real rendered screen.

- [ ] **Step 1: Trace each state-3 item code toward GAME/OFFMN's character/course/equipment/shop screens**

Using OFFMN `0x576FA0` (the character-confirmation state dispatcher `PINCH-HIT.md` and `static-verification.md` both already partly trace) and the shared-settings transfer (OFFMN `0x57AF80 → 0x5816D0`, writing `0x51BC90`/`0x51BC91` onward — `static-verification.md` calls this "a better candidate for a field-by-field audit than the overlay mode flag"), identify which of state 3's 13 item codes lead toward character select, course select, equipment, and the shop, and which lead elsewhere (menu/options/other). Per the Review Focus item, explicitly check whether MENU state 2's direct-launch bypass (found in M0) also applies to any of these screens, and note it if so.

- [ ] **Step 2: Fill in `MODE-CATALOGUE.md`'s Display name column for the resolved items**

For each item code resolved to a specific screen, replace `unresolved — needs runtime trace` with the screen's identity (e.g. "Character Select", pending Task 5's on-screen confirmation of the exact wording) and a one-line citation of the trace that established it.

- [ ] **Step 3: Commit**

```bash
git add port/outputs/HotShotsRemastered/MODE-CATALOGUE.md port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M1: map state-3 item codes to character/course/equipment/shop screens"
```

---

## Task 5: Verify with a live replay, extending the proven tick schedule

**Files:**
- Create: `port/outputs/HotShotsRemastered/replays/m1-character-course-shop.json` (the working `--input-ticks` schedule and its receipt, committed this time — unlike M0's deferred Task 3, this one is expected to succeed)
- Modify: `port/outputs/HotShotsRemastered/MODE-CATALOGUE.md` and `PINCH-HIT.md` (fill in "Confirmed in replay" / resolve any remaining `unresolved` marks Tasks 2–4 left)

**Interfaces:**
- Consumes: Tasks 2–4's findings, to be confirmed or corrected against the real rendered screens.

- [ ] **Step 1: Reproduce the known-working checkpoint first**

Run `tools/smoke_native.py` with the exact recipe from Global Constraints (same executable, same `--input-ticks` schedule, `cd_root` pointed at the `hotshots-disc` path or a fresh `--all-files` extraction if that's gone) and confirm the screenshot matches `character-tick-replay/checkpoint.png` (Character Select, readable text) before changing anything — this is the baseline the rest of this task extends.

- [ ] **Step 2: Extend the tick schedule toward course/equipment/shop screens**

Add further ticks one screen at a time (per the Review Focus item: incrementally, with a screenshot after each addition, never a long blind extension), using Task 4's state-3 mapping to guess which button advances toward which screen next.

- [ ] **Step 3: Confirm or correct Task 2–4's findings against the real screens**

For each screen reached, compare its actual on-screen text/values against what Tasks 2–4 resolved statically (the coupon prompt, any inventory count shown, the screen names filled into `MODE-CATALOGUE.md`). Fix any mismatch in those tasks' files rather than letting the static and replay-confirmed versions disagree.

- [ ] **Step 4: Commit the final working schedule and receipt**

```bash
git add port/outputs/HotShotsRemastered/replays/m1-character-course-shop.json port/outputs/HotShotsRemastered/MODE-CATALOGUE.md port/outputs/HotShotsRemastered/PINCH-HIT.md
git commit -m "M1: verify character/course/equipment/shop flow with a live replay"
```
