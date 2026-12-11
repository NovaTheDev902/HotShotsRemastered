# Tournament rewards and unlocks

Derived from `GAME FUN_0066a1e0` (result/unlock text builder), `GAME
FUN_00662190` (result screen), the MENU message table, and the SYSTEM item/
character/course tables. No game execution. Addresses are guest virtual
addresses; GAME/MENU load at `0x53CD80`, SYSTEM at `0x22CC80`.

## The result-screen switch

`FUN_0066a1e0` selects a message case at `param_2` and prints it through the
`%s%s%s` formatter at `0x6CB2B8`. The cases that produce rewards are:

| Case | Message source | Reward / unlock | Exact trigger |
|---:|---:|---|---|
| 0 | `0x6CB0C0` `Your round quality` + `0x6CB0D8` `was ` + `0x6CB0E0` ` level.` | Round-quality rank S/A/B/C/D/E | `func_0x002f3c40(*(byte *)(obj+0xE5C))`; exact rank accessor not traced |
| 1 | `0x6CB0E8` `You failed the` + `0x6CB0F8` ` Stage Trial.` | No unlock; failed next stage trial | stage byte/case; name is `cRam0051be9c + 1` |
| 2 | `0x6CB110` `You can now play as ` | Playable character unlocked | `func_0x002f3b30(*(byte *)(obj+0xE5C))` |
| 3 | `0x6CB130` `Your loyalty for` + `0x6CB148` ` has gone up!` | Character/caddie love/loyalty | `*(uint *)(obj+0xE5C)`; <100 = character, ≥100 = caddie (`FUN_002f3b60`) |
| 4 | `0x6CB160` `You have been promoted` + `0x6CB178` `to the ` + `0x6CB0E0` ` level.` | Career promotion | `func_0x002f3c40(uRam0051be99)` |
| 5 | `0x6CB180` `The ` + `0x6CB188` ` Stage Trial` + `0x6CB1A0` `is now available!` | Next stage trial unlocked | name is `cRam0051be9c + 1` |
| 6 | `0x6CB1C0` `You have acquired` + `0x6CB1D8` ` course.` | Course unlocked | `func_0x002f3b90(*(byte *)(obj+0xE5C))` |
| 7 | `0x6CB1E8` ` Stage.` + `0x6CB1F0` `You can now play` | Next Tourney Stage unlocked | name is `cRam0051be9c` |
| 8 | `0x6CB1F0` + `0x6CB210` mirrored / `0x6CB230` back tee / `0x6CB250` Advanced Mode | Course variant / Advanced Mode unlock | `*(char *)(iRam006d1ca8 + *(int *)(obj+0xE5C))`; 0/1/else branch |
| 9 | `0x6CB270` `You can now play against` + `0x6CB290` `hard level ` | Hard-level VS opponent unlocked | `func_0x002f3b30(uRam0051bd24)` |
| 10 | `0x6CB2A0` `Continue playing?` | none (result-screen prompt) | — |
| 11 | `0x6CB0C0` + `PTR_s_S_Rank_006bb9c0[rank]` | Rank/quality banner | `FUN_0066a1e0` case 0xb |

The string table `0x6BB9C0` is six pointers: `S Rank`, `A Rank`, `B Rank`,
`C Rank`, `D Rank`, `E Rank`, followed by sentinel `0x000F423F`. The result
banners are `data/result/rank_ps.tm2` through `rank_pe.tm2` (GAME `0x6BB960`)
and `result/banner/rank_%02d.xb` (GAME `0x6CAD90`).

## Tourney Stage progression

The ten stages are the SYSTEM `0x32BD90` table:

`Rookie`, `Student`, `National Amateur`, `World Amateur`, `Pro`,
`Seeded Pro`, `National Champion`, `Major`, `World Star`, `King`.

The current stage is `0x51BE9C`. The stage-trial messages are named after the
**destination** stage:

- at stage N, “The [N+1] Stage Trial is now available!” (case 5)
- failing it prints “You failed the [N+1] Stage Trial.” (case 1)
- passing it prints “You can now play [N+1] Stage.” (case 7)

The per-stage/per-event reward table was not located. The generic reward path
is points + shop/item availability + character/caddie loyalty + course/course
variant unlocks + stage promotion. The stage itself is a **career rank**, not a
single tournament; the 128 `PVMNT` event-title assets are not mapped to stages.

## Points, shop, and items

MENU status/help text confirms the economy:

- `0x55B831` “Current points.(Use to make purchases in shops.)”
- `0x55B871` “Total number of Tournament/VS/Mini-golf games played.”
- `0x55B8B1` “Total tournament wins.”
- `0x55B8D1` “Best score.”
- `0x55B8E1` “Most points in a round.”
- `0x55B901` “Longest successful putt.”
- `0x55B921` “Longest successful chip-in.”
- `0x55B941` “Longest tee shot.”

The result-screen prize path is GAME `FUN_00662190`:

- `0x6CAD10` `result/item/%03d.xb` — per-item result icon.
- `0x6CAD30` `data/result/KItem_%03d.tm2` — per-item texture.
- `0x6CAD50`/`0x6CAD70` `result/banner/get.xb` / `data/result/get.tm2`.
- `0x6CAD90`/`0x6CADB0` `result/banner/rank_%02d.xb` / `data/result/rank_%02d.tm2`.
- `0x6CADF0` `data/result/HyoushouChip7%c.tm2` (prize chip variants).
- `0x6CAC10` `data/result/cup.MDL` — result trophy model.
- `0x6CAC30` `data/result/cursor.MDL`, `0x6CAC70` `data/result/gr_01.MDL`, etc.

The prize-item list is a byte array at `iRam006d1c90` with count
`uRam006d1c8c`; `FUN_00662190` loops it and loads `result/item/%03d.xb` for
each. The item IDs index the 59-entry SYSTEM table at `0x32BDC0`
(`FUN_002f3c40`). The actual per-event prize list is **Unresolved**; no
captured tournament result state exists.

## Character/caddie loyalty

Case 3 prints loyalty increases. The character table is SYSTEM `0x32BC40`
(24 entries); the caddie table is `0x32BCA0` (10 entries). The branch at
`FUN_0066a1e0` case 3 uses `<100` for characters and `>=100` for caddies,
consistent with a combined character/caddie ID space. The love/loyalty values
and thresholds are owned by `10-progression`; this folder records the
tournament-side message path only.

## Course and course-variant unlocks

Case 6 prints a newly acquired course using `FUN_002f3b90(*(byte *)(obj+0xE5C))`,
the 13-entry SYSTEM course table at `0x32BCD0`:

`Mt. Sakura C.C.`, `Aloha Beach Resort`, `Western Valley C.C.`,
`Bagpipe Classic`, `United Forest G.C.`, `Northern Fox C.C.`, `Day Dream G.C.`,
`Wild Green C.C.`, `Silk Road Classic`, `Blue Lagoon C.C.`, `Fujizakura C.C.`,
`Kawana Hotel G.C.`, `Samurai Golf Club`.

Case 8 prints one of three variants for `uRam0051bcd0` (the course setting):

- mirrored course
- back-tee course
- Advanced Mode

The exact per-course unlock order is `Unresolved`; the 128-event table that
would carry it was not found. `GE/CUP/CUPnnS.XB` is the per-course hole-cup
model (season `0..3`), not a tournament trophy; the result trophy is
`data/result/cup.MDL`.

## VS hard-level opponents

Case 9 prints “You can now play against hard level [character]” using
`FUN_002f3b30(uRam0051bd24)`, the 24-entry character table. This is a VS-mode
unlock path (`08-encounters` owns the opponent roster); it is listed here
because the same result screen/message builder is shared.

## Stage-down password

`XKWGFZ` (OFFMN table record `0x5BF7E0`, seed `0x7A9D`, type 6, arg 0)
prints `The Tourney Stage was downed.` (MENU `0x55EB60`, message index 150).
It is a **lower-the-stage** effect, not a specific stage unlock. `10-progression`
owns the full password matrix; this is the only tournament-specific record.

## What is not known

- Per-stage and per-event reward quantities.
- Which events award which character/caddie/course/item.
- The exact round-quality thresholds (S/A/B/C/D/E).
- The exact promotion trigger and whether it is stage-trial completion, rank
  points, or both.
- The full save-field map for the above (owned by `11-save`).
- Any Tournament-mode capture: the existing dumps are mode 2 (1P stroke) and
  mode 0 (pre-round 3-player board), not mode 6.

## Sources

- `GAME FUN_0066a1e0` (result/unlock switch), strings `0x6CB0B8`–`0x6CB2B8`.
- `GAME FUN_00662190` (result screen, prize loop, title/rank/trophy assets).
- SYSTEM `0x32BC40` (characters), `0x32BCA0` (caddies), `0x32BCD0` (courses),
  `0x32BDC0` (items), `0x32BD90` (stages).
- MENU `0x554E48` (mode descriptions), `0x555EE0` (messages),
  `0x55AA91`/`0x55C231`/`0x55C251` (eligibility texts).
- OFFMN `0x5BF4C0` password table and `FUN_0058F090` effect switch.
- Existing dumps: `port/work/clean/tour-shot2-20261207/*.rdram`.
