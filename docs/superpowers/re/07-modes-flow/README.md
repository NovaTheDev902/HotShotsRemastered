# 07 — Modes and menu flow

**Status:** static reverse engineering only. No game run, no replay, no build. This
folder owns the menu/flow graph; it does not own the M2 input work or any live evidence.

## Result in one paragraph

`FUN_0053F7E0` is the MENU overlay's top-level controller. It is a 20-case switch on
`*(param_1 + 0x74)`, writing the next state to `+0x6C` and a sub-code to `+0x84`, with
GAME/MENU launch through `0x51BC80`/`0x51BC78`. Its state-3 selector has the 13 item
codes `0x10–0x14`, `0x20–0x22`, `0x30–0x32`, `3`, and `4`. The disc's own archive
manifest and title/help pointer tables resolve most screen identities: state 5 is
Player Select, 6 is Character Select, 0xC is Round, 0x11 is Options, 0x12 is Status,
0x13 is VTR/movie gallery, while screen archives 0x14 (Shop), 0x19 (Items), and 0x21
(VS Select) exist outside this controller. The remaining uncertainty is the binding
of the 13 root item codes to the top-level icon titles, not the transition graph itself.

**2026-12-07 follow-up.** The missing return-state dispatcher is `FUN_0053CFF0`
(`0x53CFF0`): it maps the launch/return code `bc78` to `+0x6C` before the screen-object
factory runs. `bc78=4` writes state 0x12 (Status), `bc78=8` writes state 0xF/4, and
`bc78=10` writes state 0x13 (VTR). `FUN_0053D930` (`0x53D930`) then constructs one
object per state; its case sizes/vtables are in `screen-objects.csv`. Shop, Items, and
VS Select still have no case or writer in either controller, so they remain external-
screen entries, not top-menu transitions.

## Confirmed

### 1. The 20-state controller

Source: `Full Disassembly/04-overlays/MENU/decompiled-all/FUN_0053f7e0_0053F7E0.c`.
The function is 0x8FC bytes (`MENU.BIN` guest `0x0053F7E0`).

- State is `*(param_1 + 0x74)`; next state is `*(param_1 + 0x6C)`; sub-code is
  `*(param_1 + 0x84)`.
- Launch GAME: `uRam0051bc80 = 1`, with `uRam0051bc78` set to `5`, `6`, `4`, `10`, or
  `1` depending on the branch. Return to MENU/exit: `uRam0051bc80 = 0`, with
  `uRam0051bc78` set to `7` or `8`.
- State 2's `param_2 == -1` branch, when `sRam0051baa6 != 0`, clears `0x51BC90`
  for `0x1B4` bytes, sets `0x51BC92 = 3`, then launches GAME (`bc78 = 1`). If
  `sRam0051baa6 == 0`, it instead calls `func_002b7710(0)` and does not launch.
  This is the quick/continue path.
- State 3 is the selector. The exact branches are in `menu-nodes.csv`; the
  authoritative rows are the `source = FUN_0053f7e0_0053F7E0.c case 3` entries.
- State 0xC: confirm (`param_2 == 1`) launches GAME with `bc78 = 6`; any other event
  returns to state 3 with sub-code `0x30`.
- State 0xD: confirm goes to state 0x11 with sub-code 1; other returns to state 3 with
  sub-code `0x31`.
- State 0xE: unconditionally returns to state 3 with sub-code `0x32`. This closes the
  old `0x32` “unresolved” item: it is a loop-back/help-style item, not a GAME launch.
- State 0x11: confirm (`1`) launches GAME with `bc78 = 5`; `0` launches GAME with
  `bc78 = 4` when `bc90 < 0xD`, otherwise `bc78 = 10`, after
  `func_002e1bd0`/`func_0029e820`.
- State 0x12: `2` returns to state 3; `1` returns to MENU (`bc80 = 0`, `bc78 = 8`);
  other returns to state 0xF with sub-code 4. **No branch in this controller writes
  `+0x6C = 0x12`; the Status screen's entry edge is instead the return-state
  dispatcher `FUN_0053CFF0` case 4, not this controller.**
- State 0x13: `1` calls `func_002a8440(uRam00513d10,0)`, `func_0023b7b0`, and
  `func_0022d650` (VTR action; the exact play/stop/exit effect is unresolved); `0`
  goes to state 0x11; `-1` goes to 0xF/0x43.

### 2. Screen identity from the archive manifest

`SYSTEM.BIN` at file offset `0x11CCD6` contains the MENU archive names in load order.
The entries that matter here are:

```
\MENU\M_MENU1\MENU.XB;1
\MENU\M_MENU1\MENU05.XB;1
\MENU\M_MENU1\MENU06.XB;1
\MENU\M_MENU1\MENU0C.XB;1
\MENU\M_MENU1\MENU11.XB;1
\MENU\M_MENU1\MENU12.XB;1
\MENU\M_MENU1\MENU13.XB;1
\MENU\M_MENU1\MENU14.XB;1
\MENU\M_MENU1\MENU19.XB;1
\MENU\M_MENU1\MENU19_1.XB;1
\MENU\M_MENU1\MENU19_2.XB;1
\MENU\M_MENU1\MENU21.XB;1
\MENU\M_MENU2\MENU00.XB;1
\MENU\M_MENU2\MENU02.XB;1
```

The archive numbers match the controller's `+0x6C` values for 5, 6, 0xC, 0x11, 0x12,
and 0x13; 0x14, 0x19, and 0x21 are extra screen archives outside this controller. The
matching is structural evidence, not a traced load call, so the state→screen names
below are marked `Inferred`.

| State or screen ID / archive | Screen evidence inside the XB | Inferred name |
|---|---|---|
| 0 / `MENU00.XB` | `data/menu/bmp/title_01.tm2` | Title |
| 2 / `MENU02.XB` | `load_01`, `load_02`, `word`, `makedata`, `title_load`, `title_save` | Data / load-save / memory card |
| 3 / `MAINMENU.XB` | `top_1p`, `top_4p`, `top_data`, `top_shop`, `top_option`, `top_tour`, `top_vs`, `top_tr`, `top_mini`, `top_guide`, `top_st`, `top_mt` | Top menu |
| 5 / `MENU05.XB` | `data/menu/smf/playerselect/pl_stand`, `gr_01..04`, `pl_pad` | Player Select |
| 6 / `MENU06.XB` | `data/menu/bmp/chara_chipset1..4.tm2` | Character Select |
| 0xC / `MENU0C.XB` | `data/menu2/title_round.tm2`, `skakuninchip01..04`, `me_ca` caddie voice | Round |
| 0x11 / `MENU11.XB` | `optionmenu_chipset`, `optionmenu_view`, `title_option` | Options |
| 0x12 / `MENU12.XB` | `status_01`, `status_total`, `status_index`, `status_total02`, `status_reaf` | Status |
| 0x13 / `MENU13.XB` | `vtr_01..03`, `vtrchr_01..03`, `vtr_b00..` | VTR / movie gallery |
| screen 0x14 / `MENU14.XB` | `ShopMenu` chipsets, `ShopGirl` model, `SG_YesNo` | Shop |
| screen 0x19 / `MENU19.XB` | `item_01..09`, `title_item` | Items / inventory |
| screen 0x21 / `MENU21.XB` | `VSChip1..5`, `VSChip_map*` | VS Select |

Supporting text: `MENU.BIN` guest `0x554D90` is a 36-entry pointer table beginning
`title_main`, `title_1P`, `title_tour`, `title_vs`, `title_tr`, `title_mini`,
`title_4P`, `title_st`, `title_mt`, `title_data`, `title_status`, `title_chr`, …,
`title_shop`, `title_course`, `title_round`, `title_select`. The adjacent table at
guest `0x554E20` (0x2A7 entries) starts with the mode help text:

- “This mode is for single player only.”
- “Game results will update player status.”
- “Multiplayer mode for 1-4 players.”
- “Game results will not affect player status.”
- “View player status and good shot videos. Also, see what items you have in your inventory.”
- “Purchase various items using points obtained through gameplay.”
- “Change various game settings. Also save/load data.”
- “Tournament mode. Play 18 holes in a stroke game.”
- “Battle the top HSGF! characters in a 9-hole intensive match.”
- “Practice mode for overcoming your least favorite courses. Play in Normal Mode or Putter Mode.”
- “In the Mini Game mode, you can play either a par 3 course or Mini-golf.”
- “Play for the lowest total strokes.”
- “A 2 player competition to win the most holes in a match.”

The MENU message table at guest `0x555EE0` independently confirms the same screens:
“Go to character select?”, “Exit game?”, “Return to title screen without saving?”,
“Welcome to the shop!”, “The Tourney Stage was downed.”, “during tournaments.”, and
the network/DNAS errors. `menu-text-evidence.txt` keeps the selected menu/shop/status
labels; `tools/dump_menu_text.py` regenerates the full 211-message table locally
without checking the bulk game text into the inventory.

### 3. The state-3 selector codes

| Code | Next | bc90 | Family | Candidate label |
|---|---|---|---|---|
| `0x10` | state 9 | 0 | 1P | 1P / single player |
| `0x11` | state 0xB | 2 | 1P | VS (bc90=2 reads the OFFMN opponent table) |
| `0x12` | state 9 | 3 | 1P | Tournament (13-slot path) |
| `0x13` | state 9 | 4 | 1P | Mini (2-3 player setup) |
| `0x14` | state 4 | 7 | 1P | Training (state 4 has no case; direct/other overlay) |
| `0x20` | state 7 | 8 | 4P | 4P |
| `0x21` | state 7 | 9 | 4P | Stroke (ST) |
| `0x22` | state 7 | 10 | 4P | Match (MT) |
| `0x30` | state 0xC | — | direct | Round (`MENU0C/title_round`) |
| `0x31` | state 0xD → 0x11 | — | direct | Option (`MENU11/title_option`) |
| `0x32` | state 0xE → 3 | — | loop | Guide/help-style loop-back (`top_guide`) |
| `3` | state 6 | — | screen | Character Select (`MENU06`) |
| `4` | state 5 | — | screen | Player Select (`MENU05`) |

The **transition** column is Confirmed. The **candidate label** column is Inferred:
the controller proves the branch, not the icon text. The 1P/4P family split is
Confirmed by the code's `0x10–0x14` / `0x20–0x22` ranges and by the shared `bc90`
families; the exact code-to-title order is the main open item.

## Inferred: bc90 families

`FUN_005787D0` (OFFMN) reads `bc90` to build the round setup. `FUN_00577B90` reads it
to choose the character/club/ball lists and the `+0x101` control flag. `FUN_005827E0`
reads it for player-status updates, and `FUN_005816D0` folds it into three families.

| bc90 | Evidence | Best reading |
|---|---|---|
| 0, 1 | `FUN_005787D0` reads a 0x14-byte record from SYSTEM `0x364E7C`; `FUN_005827E0` case 0/1 updates status | 1P / single-player |
| 2 | `FUN_005787D0` reads OFFMN `0x5BE530` 16-byte records indexed by `bRam0051bab8`; 32 records whose first bytes are character IDs | VS / opponent selection |
| 3 | `FUN_005787D0` sets `+0x80=0` and a 13-entry path; `FUN_005543E0` has a `bc90 == 3` branch | Tournament / 13-stage path |
| 4 | `FUN_005787D0` builds 3 player slots and sets `+0x12D=1`; `FUN_005543E0` case 4/0xA | multiplayer mini/VS |
| 5, 6 | `FUN_005787D0` builds 3 player slots; `FUN_00577B90` case 5/6/0xB/0xC sets `+0x101=0` | multiplayer |
| 7 | `FUN_005827E0` includes 7 in the status-update group; `FUN_005787D0` not in the 3-player group | single-player Training or Mini-golf |
| 8, 9, 10 | `FUN_005787D0` builds 3 player slots and `+0x100=2`; `FUN_005827E0` returns 2 for `bc90 > 7` | 4P family |
| 0xB, 0xC | same 3-player setup; state 7 maps them to root sub-code `0x22` | 4P variants |
| 0xD, 0xE | written by SYSTEM `FUN_002e22e0` and ONMN `FUN_00579b00`; ONMN `FUN_00565680` checks `0xD`; state 0x11 launches `bc78=10` | network / ONMN path |

## Confirmed external screens (entry edges unresolved)

These archives exist and their contents identify the screens, but the entry edge is
not in `FUN_0053F7E0`:

- **Shop** — `MENU/M_MENU1/MENU14.XB`: `ShopMenu` chipsets, `ShopGirl` model,
  `SG_YesNo`/`SG_Byebye`/`SG_Sorry`; message table “Welcome to the shop!”. The
  controller has no `state 0x14`; the archive number and the state number are
  different namespaces.
- **Items** — `MENU/M_MENU1/MENU19.XB`: `item_01..09`, `title_item`; `MENU19_1/2`
  carry item backgrounds.
- **VS Select** — `MENU/M_MENU1/MENU21.XB`: `VSChip1..5`, `VSChip_map1..4`.

## Network menus (catalogue only)

`MENU3/` contains eight network archives: `NETLOGIN`, `NETLOGI2`, `NETMAIN`,
`NETLOBBY`, `NETROOM`, `NETCHAR`, `NETGAME`, `NETSWIN`. Their textures show DNAS
login, lobby, room, character, game, and results screens. The message table contains
the corresponding network/DNAS strings. The entry is owned by ONMN/network code, not
by `FUN_0053F7E0`; no local netplay implementation is in scope.

## Counts

- 20-case controller (`0`–`0x13`); states 4 and 0xA have no explicit case and are
  handled by the generic `FUN_0053D930` default object, not a dead state.
- 13 state-3 item codes.
- 14 MENU screen archives (12 `M_MENU1` + 2 `M_MENU2`).
- 8 network archives.
- 36 title pointers at `0x554D90`; 0x2A7 help/message pointers at `0x554E20`; 211
  messages at `0x555EE0`.
- 15 top-icon material names in `MAINMENU.XB` / `MAINMEN2.XB`.
- `menu-nodes.csv`: 82 rows; 71 Confirmed transitions, 11 Unresolved (3 external
  screens + 8 network screens). The former state-0x12 entry row is now Confirmed via
  `FUN_0053CFF0` case 4.
- `screen-objects.csv`: 20 state/default objects (states 0–0x13) with allocation size,
  vtable, and archive candidate.

## Gaps and next actions

1. **Root item-code → title binding.** `FUN_0053F7E0` state 3 receives `param_2`; the
   list that pairs `0x10`/`0x11`/… with `title_1P`/`title_tour`/… was not found. The
   candidate labels above come from the archive/material order and the `bc90`
   evidence, not from that list. Find the caller/table that builds the state-3 item
   list; this is the single highest-value next step.
2. **State → screen-object loader.** `FUN_0053D930` is now traced as the per-state
   object factory, and `screen-objects.csv` records each case's allocation size and
   vtable. The archive name is still inferred from the SYSTEM manifest, not read from
   a traced `MENUxx.XB` open call; the class methods are outside the curated MENU
   decompile.
3. **External entry edges.** Status is resolved through `FUN_0053CFF0` case 4
   (`bc78=4`). Shop (`MENU14`), Items (`MENU19`), and VS Select (`MENU21`) have no
   case or writer in `FUN_0053F7E0` or `FUN_0053D930`; find their other state machine.
4. **State 0xF/0x10.** `FUN_0053D930` case 0xF allocates `0x1FCF0` and initializes the
   profile/save/scorecard block; case 0x10 allocates the 0x70-byte confirmation object.
   State 0xF is reached from `FUN_0053CFF0` case 8 (`bc78=8`), not from a direct top-menu
   item. The exact screen archive remains inferred.
5. **State 4 and state 0xA.** Neither has an explicit `FUN_0053F7E0` case. They are not
   dead: `FUN_0053D930` has a default case that allocates the generic 0x1E0-byte object
   (vtable `0x1F8170`). They remain unmodeled aliases.
6. **`bc90` 0x7 vs 0x4.** The single-player Training/Mini assignment and the
   multiplayer mini/VS assignment are still the weakest labels in this folder; the
   character/course owners can cross-check them against their inventories.

## Files

- `screen-objects.csv` — state→`FUN_0053D930` allocation size, vtable/constructor,
  switch case, and inferred archive candidate.
- `menu-nodes.csv` — every transition, screen asset, confidence, and source.
- `flow.md` — Mermaid graph plus the state/item/bc90 tables.
- `menu-text-evidence.txt` — selected menu/shop/status messages from `0x555EE0`;
  regenerate the full table with the tool.
- `tools/build_menu_nodes.py` — regenerates both CSVs.
- `tools/check_screen_objects.py` — checks all 20 states, the S12 return-code edge,
  and the absence of the stale unresolved entry row.
- `tools/dump_menu_text.py` — dumps the `0x555EE0` message table.
- `tools/dump_pointer_table.py` — dumps the `0x554D90` title table.

## Gaps owned

GAP-COURSE-03 (P1), GAP-MODE-01 (P1), GAP-MODE-02 (P1), GAP-MODE-03 (P1), GAP-MODE-04 (P2) - register: `../00-index/gaps.md`.
