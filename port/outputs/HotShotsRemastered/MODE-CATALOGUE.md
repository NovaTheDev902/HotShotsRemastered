# Mode catalogue

Enumerates every mode and menu flow *Hot Shots Golf Fore!* (SCUS-97401) exposes from the title screen, for the game-completion design's M0. Addresses are guest virtual addresses, following `PINCH-HIT.md`'s convention.

## Dispatch shape

SYSTEM `0x22E380` (`FUN_0022e380`) is a plain 2-way `if`/`else` on `DAT_004f9ba8`:

```c
void FUN_0022e380(void)
{
  FUN_0022e420();
  if (DAT_004f9ba8 == 1) {
    FUN_001002a0(0x331cb0,0x53cd80);
    func_0x00559400();            // mode 1: load GAME, call 0x559400
  }
  else if (DAT_004f9ba8 == 0) {
    FUN_001002a0(0x331ca0,0x53cd80);
    func_0x0053ce00();            // mode 0: load MENU, call 0x53ce00
  }
}
```

It checks only the literals 0 and 1 — no `switch`, no jump table, no other case. **`DAT_004f9ba8` is a binary MENU/GAME overlay switch, not a per-golf-mode selector.** This confirms the plan's Review Focus concern about this exact field.

## Every write to `DAT_004f9ba8`

See `native/mode-select-writers.csv`. Confirmed by `grep -rl DAT_004f9ba8` across the whole `Full Disassembley` tree: the symbol appears **only** inside `SYSTEM/decompiled-all/` (and its duplicate exports under `05-symbols-labels/ghidra-system*`) — never in MENU, GAME, OFFMN, MOVIE, ONMN, the boot ELF, or NTGUI. There are exactly two writers, both inside SYSTEM's own main loop context, and one getter:

- **`FUN_0022d730`** (instruction `0022d738: sw zero,-0x6458(at)`) — unconditionally writes `0` (select MENU). Classified `reset-default`: this is SYSTEM's main loop's own idle/title-return branch, not a menu option.
- **`FUN_0022d750`** (instruction `0022d758: sw v1,-0x6458(at)`) — unconditionally writes `1` (select GAME). Classified `launch-trigger` (extending the plan's three-way scheme by one label — see ledger ruling): it's reached only when SYSTEM's main loop (`entry_0022CD00`) sees `DAT_0051bc80 == 1`, so it names "launch GAME" as an *effect*, not a golf mode as a *cause*.
- **`FUN_0022d770`** — getter only (`return DAT_004f9ba8 == 1;`), not a writer.

## Where the real mode choice lives (redirected per ledger ruling)

SYSTEM's main loop (`entry_0022CD00`) calls `FUN_0022d750()` (enter GAME) only when `DAT_0051bc80 == '\x01'`. That field sits immediately before the shared-settings block `PINCH-HIT.md`'s "Round settings and launch" section already documents starting at `0x51bc90` (written by OFFMN `0x57AF80 → 0x5816D0`). **`DAT_0051bc80` is the next field to trace** — it's one hop closer to the actual "which golf mode is about to play" decision than `0x004F9BA8` is, since it's set once OFFMN finishes round setup rather than being SYSTEM's own overlay switch.

| Mode value | Writer address | Loads | Display name | Confirmed in replay |
|---|---|---|---|---|
| 0 (`DAT_004f9ba8`) | `0022d738` | MENU, `0x53ce00` | — (not a golf mode; the title/menu UI itself) | deferred — see plan Task 3 |
| 1 (`DAT_004f9ba8`) | `0022d758` | GAME, `0x559400` | — (not a golf mode; "a round is starting," mode TBD by a field GAME reads after load) | deferred — see plan Task 3 |

This table has no golf-mode rows (Tournament, VS Mode, etc.) because those live behind `DAT_0051bc80` and whatever GAME itself reads once loaded, not behind `DAT_004f9ba8`. The redirected trace below (Task 2) picks that up.

## `DAT_0051bc80`'s real setter: MENU's top-level state machine

`grep -rl 51bc80` across every overlay (not just the symbol name, which Ghidra doesn't resolve identically per-program) finds exactly one writer outside SYSTEM's own main loop: **MENU `FUN_0053f7e0`** (and two OFFMN functions, `FUN_005827e0`/`FUN_0058dd30`, read below). `FUN_0053f7e0(param_1, param_2)` is a `switch` on `*(param_1+0x74)` with **20 cases (`0`–`0x13`)** — this is MENU's top-level screen/flow state machine, not a single menu-option list. Three of its states contain write sites setting `uRam0051bc80 = 1` (launch GAME) — states `2`, `0xc`, and `0x11` (the last has two write sites, both writing 1) — each also setting its own value into `uRam0051bc78`; state `0x12` writes `uRam0051bc80 = 0` (back to MENU). A separate field, `bRam0051bc90`, is read and written across many of these same states and is the strongest candidate for "which menu path got here" — see "Other `bRam0051bc90` writers" below for why its value space is bigger than this state machine alone.

This was a materially larger task than Task 2's one-step "trace writers, join to text table" plan anticipated: it required mapping this state machine's transition graph, not a single lookup.

## Every top-level menu item (structural identity, names unresolved)

Continuing the trace: `FUN_0053f7e0`'s **state 3** is the root menu-item list — a plain `if`/`else` on the literal `param_2` value passed in, with 13 distinct codes, each a separate selectable item:

| Item code (`param_2`) | Next state | Sub-code (`+0x84`) | `bRam0051bc90` set to | Display name | Confirmed in replay |
|---|---|---|---|---|---|
| `0x10` | 9 | 0 | 0 | round-setup wizard, sub-mode A (OFFMN `FUN_00571b00`, `bc90≤7` path) | wizard confirmed live, not isolated to this item — see note below |
| `0x11` | `0xb` | 0 | 2 | round-setup wizard, sub-mode A | wizard confirmed live, not isolated to this item — see note below |
| `0x12` | 9 | 0 | 3 | round-setup wizard, sub-mode A | wizard confirmed live, not isolated to this item — see note below |
| `0x13` | 9 | 0 | 4 | round-setup wizard, sub-mode A | wizard confirmed live, not isolated to this item — see note below |
| `0x14` | 4 | 0 | 7 | round-setup wizard, sub-mode A | wizard confirmed live, not isolated to this item — see note below |
| `0x20` | 7 | — | 8 | round-setup wizard, sub-mode B (OFFMN `FUN_00571b00`, `bc90>7` path) | wizard confirmed live, not isolated to this item — see note below |
| `0x21` | 7 | — | 9 | round-setup wizard, sub-mode B | wizard confirmed live, not isolated to this item — see note below |
| `0x22` | 7 | — | 10 | round-setup wizard, sub-mode B | wizard confirmed live, not isolated to this item — see note below |
| `0x30` | `0xc` | — | — | **direct GAME-launch bypass** (state `0xc`, confirm sets `bc80=1; bc78=6` directly — never reaches the wizard; corrected post-review, was wrongly called "non-gameplay") | not reached by this replay — still open |
| `0x31` | `0xd` | 0 | — | **direct GAME-launch bypass** (state `0xd` → state `0x11` on confirm, which also launches GAME directly; corrected post-review) | not reached by this replay — still open |
| `0x32` | `0xe` | 0 | — | unresolved — needs runtime trace (does not set `bc90`) | not reached by this replay — still open |
| `3` | 6 | 0 | — | unresolved — needs runtime trace (does not set `bc90`) | not reached by this replay — still open |
| `4` | 5 | 0 | — | unresolved — needs runtime trace (does not set `bc90`) | not reached by this replay — still open |
| (any other value) | 2 | 0 | — | ("back" — not a menu item; returns to the earlier cursor screen) | n/a |

**M1 finding, not the clean per-screen mapping this task set out to find:** item codes `0x10`–`0x22` (8 of the 13) don't each lead to a separate top-level screen (Character Select, Course Select, Equipment, Shop as distinct destinations). `FUN_00571b00` contains `if (7 < bRam0051bc90) { uVar1 = 0xd; } else { uVar1 = 0xc; }`, splitting items `0x10`–`0x14` (`bc90` 0–7) from `0x20`–`0x22` (`bc90` 8–10) into two sub-layouts. **Correction (post-review): that these eight items actually call `FUN_00571b00` is inferred, not traced** — no caller of `FUN_00571b00` exists in the decompiled OFFMN output, only the shared `bc90 > 7` test (MENU's own state 9 branches on the same `bc90 < 8` split, so this may just be a game-wide convention rather than evidence of a shared caller). `FUN_00571b00` also shares code with `FUN_00576fa0` case 1 (the character-select controller), so it may be that controller's own init rather than a distinct "wizard." Character/course/equipment/shop being **pages or sub-states** reached this way is a hypothesis this evidence is consistent with, not a confirmed mapping; which specific `bc90` value corresponds to which page is still open (the `0xc`/`0xd` sub-layout split here is not shown to be related to MENU state-3's `0xc`/`0xd`/`0xe` *states* for items `0x30`–`0x32` — kept separate on purpose). **Items `0x30` and `0x31` are not non-gameplay items: both are direct GAME-launch bypasses** that skip this wizard/controller entirely (see the table above) — exactly the kind of shortcut path this milestone's Review Focus asked to check for, and the first pass through this table missed it. Items `0x32`, `3`, and `4` remain genuinely unresolved.

**Display names were mostly still `unresolved — needs runtime trace` as of M0**, and a `strings` search across all of `MENU.BIN` found no plausible mode names ("tournament", "training", "vs", "practice", etc.). **Correction (found after merge, while preparing M1): the glyph/font-indexed theory this section originally proposed is wrong.** `port/work/clean/character-tick-replay/checkpoint.png` (a working replay against the same `build-slot-callback` executable, using `--input-ticks` rather than `--input-script`) shows a fully readable English "Character Select" screen — real text, not glyph codes. The `strings` search simply didn't find it because the text isn't stored as plain ASCII in `MENU.BIN` the way a C string would be (it may be packed, compressed, or texture/bitmap-rendered) — absence from a naive `strings` pass is not evidence either way about *how* it's encoded, only that it isn't inline 7-bit ASCII.

**M1's live replay (`replays/m1-character-course-shop.json`, `replays/m1-confirmation-checkpoint.png`) confirms real text is on screen**, reaching a "Confirmation" screen with real on-screen text: course `Mt.Sakura C.C.` (`Fall`, 18 holes, `Regular Tee`), character `Phoebe`, a `Caddie` selector, `Easy Mode`/`Go Play` buttons, and `Standard Mode` named explicitly. **Correction (post-review): this is one run, through one path, and doesn't confirm the wizard theory or both sub-modes** — a single replay exercises at most one item code's path, and no trace shows `FUN_00571b00` executed at all during it. What it does confirm: a real screen exists where character, course, and a named difficulty/mode all appear together, consistent with (not proof of) the sub-mode-A/B hypothesis above. The tick schedule makes several selections in sequence, so **none of the 8 item-code rows above can yet be individually credited** with a specific one of these names; that finer isolation (which exact item code shows "Course Select" versus "Character Select" versus the caddie picker) is still open, and was run only once (not the ≥3 matched-run bar the game-completion design sets for performance claims; a single-run on/off confirmation like this one is a weaker standard this document doesn't claim to meet). A static index-level trace of the `0x554E20`/`0x555EE0` text tables (never carried out) remains the other open path for resolving that.

**Not reached by this or any replay: Shop, Equipment, and the coupon prompt specifically.** The truncated schedule stops at the Confirmation screen above; the shop/equipment screens and the count-aware coupon prompt (MENU `0x554D30` entry `0x65`) were never shown on screen this milestone, and the coupon inventory write (see `PINCH-HIT.md`'s "Coupon catalog") was checked only against the pre-existing hub/Tournament memory-card dumps, not a fresh dump from this milestone's own replay.

**This table is a structural identity list for state 3 only — it is *not* a complete list of every mode the game has.** Confirmed by reading further: `bRam0051bc90` (the field this table treats as the strongest mode candidate) has writers outside MENU's state 3 entirely:

## Other `bRam0051bc90` writers / open items (not yet catalogued)

- **SYSTEM `FUN_002e22e0`** writes `DAT_0051bc90 = 0xd` or `= 0xe` (along with `bc91`, `bc93`, `bc94`, `bc99` and other fields), gated on a flag at a resolved object's `+0x44` byte — a path with no connection shown to MENU's state 3.
- **ONMN `FUN_00579b00`** also writes `0xd`/`0xe` into the same field, independently of MENU.
- **OFFMN `FUN_005816d0`** *rewrites* `cRam0051bc90` after the fact, folding whatever value got in (via state 3 or otherwise) into one of three families: `0`/`1`, `4`/`5`/`6`, or `10`/`11`/`12`, chosen by its own object's `+0x74` field.
- **MENU state 2's `param_2 == -1` path** (the launch read earlier in this document) clears `0x51bc90` entirely and sets `uRam0051bc80 = 1` directly — a launch path that never goes through state 3's 13 items at all.
- MENU state `0x11` (one of the 13 items above) separately branches on whether `bc90 >= 0xd`, confirming the `0xd`/`0xe` family is a real, reachable value space MENU itself knows about even though nothing in state 3 writes it directly.

None of these five sites are catalogued by item code the way state 3's 13 are. Closing this is necessary before this document can honestly claim "every mode" — it is the next open item, not state 3 alone.

**The two OFFMN functions that also reference `0x51bc80`** (`FUN_005827e0`, `FUN_0058dd30`) were read and are a dead end for *that* field specifically: both are deep in-round hole-progression/camera state machines (per-participant stat tracking, hole-transition cutscenes), downstream of mode selection for `0x51bc80`'s purposes. `FUN_0058dd30`'s case `0xc` is the round-exit path (`uRam0051bc80 = 0`, back to MENU) — consistent with, not contradicting, everything found above. (`FUN_005816d0`, read separately above for `bRam0051bc90`, is a different OFFMN function from these two.)

See `docs/superpowers/plans/2026-12-04-m0-mode-catalogue.md` and this branch's git history for the full investigation trail and the decision to defer Task 3 (live replay) rather than continue this trace further in-session.
