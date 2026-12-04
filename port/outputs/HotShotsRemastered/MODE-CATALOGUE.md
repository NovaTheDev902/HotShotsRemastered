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
| 0 (`DAT_004f9ba8`) | `0022d738` | MENU, `0x53ce00` | — (not a golf mode; the title/menu UI itself) | not yet run |
| 1 (`DAT_004f9ba8`) | `0022d758` | GAME, `0x559400` | — (not a golf mode; "a round is starting," mode TBD by a field GAME reads after load) | not yet run |

This table intentionally has no golf-mode rows yet (Tournament, VS Mode, etc.) — those live behind `DAT_0051bc80` and whatever GAME itself reads once loaded, not behind `DAT_004f9ba8`. Finding them is the next investigative step before Task 2's menu-string-table join can actually name anything.

## `DAT_0051bc80`'s real setter: MENU's top-level state machine (open — bigger than this plan scoped)

`grep -rl 51bc80` across every overlay (not just the symbol name, which Ghidra doesn't resolve identically per-program) finds exactly one writer outside SYSTEM's own main loop: **MENU `FUN_0053f7e0`** (and two OFFMN functions, `FUN_005827e0`/`FUN_0058dd30`, not yet read). `FUN_0053f7e0(param_1, param_2)` is a `switch` on `*(param_1+0x74)` with **20 cases (`0`–`0x13`)** — this is MENU's top-level screen/flow state machine, not a single menu-option list. At least five of its states write `uRam0051bc80 = 1` (launch GAME) under different conditions (states `2`, `0xc`, `0x11`, plus others), each also setting a different value into `uRam0051bc78` (6, 4, 5, 10 — a secondary field SYSTEM's own loop also writes, per Task 1's finding, as a UI/error-code of some kind per `PINCH-HIT.md`'s `0x51bc78`? — unconfirmed, needs checking). A separate field, `bRam0051bc90`, is read and written across many of these same states and is the strongest remaining candidate for "which menu path got here," but its value space hasn't been mapped.

**This is a materially larger task than Task 2's one-step "trace writers, join to text table" plan anticipated**: it requires mapping all 20 states' transition graph (which states are screens, which are confirmations, which five+ launch paths correspond to which visible menu choice), not a single lookup.

## Every top-level menu item (structural identity, names unresolved)

Continuing the trace: `FUN_0053f7e0`'s **state 3** is the root menu-item list — a plain `if`/`else` on the literal `param_2` value passed in, with 13 distinct codes, each a separate selectable item:

| Item code (`param_2`) | Next state | Sub-code (`+0x84`) | `bRam0051bc90` set to | Display name |
|---|---|---|---|---|
| `0x10` | 9 | 0 | 0 | unresolved — needs runtime trace |
| `0x11` | `0xb` | 0 | 2 | unresolved — needs runtime trace |
| `0x12` | 9 | 0 | 3 | unresolved — needs runtime trace |
| `0x13` | 9 | 0 | 4 | unresolved — needs runtime trace |
| `0x14` | 4 | 0 | 7 | unresolved — needs runtime trace |
| `0x20` | 7 | — | 8 | unresolved — needs runtime trace |
| `0x21` | 7 | — | 9 | unresolved — needs runtime trace |
| `0x22` | 7 | — | 10 | unresolved — needs runtime trace |
| `0x30` | `0xc` | — | — | unresolved — needs runtime trace |
| `0x31` | `0xd` | 0 | — | unresolved — needs runtime trace |
| `0x32` | `0xe` | 0 | — | unresolved — needs runtime trace |
| `3` | 5 | 0 | — | unresolved — needs runtime trace |
| `4` | 6 | 0 | — | unresolved — needs runtime trace |
| (any other value) | 2 | 0 | — | ("back" — not a menu item; returns to the 3-option cursor screen read earlier) |

**Every `Display name` is `unresolved — needs runtime trace`, and that's the honest, plan-anticipated outcome, not a gap in this task:** `strings` across the entirety of `MENU.BIN` finds no plausible mode names ("tournament", "training", "vs", "practice", etc.) at all — this game's UI text almost certainly renders through a glyph/font-index table rather than stored ASCII, the same way `tools/decode_onmn.py`'s existence already tells us ONMN's code is non-trivially encoded. Static text search cannot recover these names; only watching the actual rendered screen (Task 3's live replay) can.

**The two OFFMN functions that also reference `0x51bc80`** (`FUN_005827e0`, `FUN_0058dd30`) were read and are a dead end for *this* purpose: both are deep in-round hole-progression/camera state machines (per-participant stat tracking, hole-transition cutscenes), downstream of mode selection, not a second mode-select entry point. `FUN_0058dd30`'s case `0xc` is the round-exit path (`uRam0051bc80 = 0`, back to MENU) — consistent with, not contradicting, everything found above.

Stopping the structural trace here rather than continuing further downstream (into GAME's own per-mode behavior) — state 3's 13 items are the actual title-screen-level mode list M0 set out to catalogue. See the session's final report for the recommended next step (a live replay to read the real names off-screen).
