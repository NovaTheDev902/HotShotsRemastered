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
