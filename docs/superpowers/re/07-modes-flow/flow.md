# Menu flow graph

**Legend:** solid edge = transition read directly from `FUN_0053F7E0` (Confirmed).
Dashed edge = screen/archive exists but its entry edge is unresolved. `GAME` means
`bc80=1` plus the listed `bc78` value; `MENU` means `bc80=0`.

```mermaid
flowchart TD
    TITLE["0/1 Title / attract<br/>MENU00 title_01"] -->|1| DATA["2 Data / load-save<br/>MENU02 load/save/makedata"]
    TITLE -.->|attract loop| TITLE
    DATA -->|-1 if baa6!=0| GAME1["GAME bc78=1"]
    DATA -->|2| SUB["0xF submenu/dialog"]
    DATA -->|1| SUB
    DATA -->|other| SUB

    SUB -->|0x41| VTR["0x13 VTR / gallery<br/>MENU13"]
    SUB -->|0x30 or 0x31| TOP["3 Top Menu<br/>MAINMENU top_*"]
    SUB -->|0x21| PSEL["5 Player Select<br/>MENU05 playerselect"]
    SUB -->|0x20| PSEL
    SUB -->|0x10/0x11/1| TOP
    SUB -->|0| CONF["0x10 confirm"]
    SUB -->|other| DATA
    CONF -->|1| SUB
    CONF -->|other| SUB

    TOP -->|0x10| SET9["9 1P setup list<br/>bc90=0"]
    TOP -->|0x11| SETB["0xB 1P detail<br/>bc90=2"]
    TOP -->|0x12| SET9B["9 1P setup list<br/>bc90=3"]
    TOP -->|0x13| SET9C["9 1P setup list<br/>bc90=4"]
    TOP -->|0x14| S4["4 unhandled<br/>bc90=7"]
    TOP -->|0x20/0x21/0x22| SET7["7 4P setup<br/>bc90=8/9/10"]
    TOP -->|0x30| ROUND["0xC Round<br/>MENU0C title_round"]
    TOP -->|0x31| OPTENT["0xD option entry"]
    TOP -->|0x32| GUIDE["0xE loop-back/help"]
    TOP -->|3| CSEL["6 Character Select<br/>MENU06 chara_chipset"]
    TOP -->|4| PSEL
    TOP -->|other| DATA

    CSEL -->|any| TOP
    SET7 -->|0| SET9
    SET7 -->|other| TOP
    S4 -->|default| TOP
    S0A["0xA unhandled"] -->|default| TOP
    SET8["8 setup step"] -->|-1/nonzero bc90=7| S4
    SET8 -->|-1/nonzero| SET9
    SET8 -->|0| SET10["10 setup confirm"]
    SET9 -->|-1/nonzero| TOP
    SET9 -->|bc90=2| SETB
    SET9 -->|bc90>=8| SET7
    SET9 -->|0| SET8
    SET10 -->|-1| SET8
    SET10 -->|other| OPT["0x11 Options<br/>MENU11 title_option"]
    SETB -->|0| SET9
    SETB -->|other| TOP
    ROUND -->|1| GAME6["GAME bc78=6"]
    ROUND -->|other| TOP
    OPTENT -->|1| OPT
    OPTENT -->|other| TOP
    GUIDE -->|any| TOP
    OPT -->|1| GAME5["GAME bc78=5"]
    OPT -->|0| GAME4["GAME bc78=4<br/>or bc78=10 if bc90>=0xD"]
    OPT -.->|return code 4| STAT["0x12 Status<br/>MENU12"]
    VTR -->|0| OPT
    VTR -->|-1| SUB
    VTR -->|1| VTRACT["VTR action (unresolved)<br/>func_002a8440 / 0023b7b0 / 0022d650"]
    STAT -->|2| TOP
    STAT -->|1, return code 8| SUB
    STAT -->|other| SUB
    PSEL -->|0/1| SUB
    PSEL -->|2| MENU
    PSEL -->|other| TOP

    TOP -.->|entry unresolved| SHOP["0x14 Shop<br/>MENU14 ShopMenu/ShopGirl"]
    TOP -.->|entry unresolved| ITEMS["0x19 Items<br/>MENU19 item_*"]
    TOP -.->|entry unresolved| VSSEL["0x21 VS Select<br/>MENU21 VSChip*"]
    TOP -.->|entry unresolved| NET["MENU3 NET*<br/>login/lobby/room/game/results"]
```

The `OPT -.-> STAT` edge is the return-state path: `FUN_0053CFF0` case 4 maps
`bc78=4` to `+0x6C=0x12`, while `FUN_0053F7E0` state 0x11 sets that return code. It is
dashed because the exact user action that returns from GAME with code 4 is not fully
traced. There is no direct `TOP -> STAT` edge. The status screen's exit `1` is `bc78=8`,
which `FUN_0053CFF0` case 8 maps to state 0xF/4 (the Data profile block).
Use `menu-nodes.csv` as the authoritative edge list; this diagram groups repeated
branches for readability.

## State-3 selector

| Code | Next | bc90 | Confirmed transition | Inferred label |
|---|---|---|---|---|
| `0x10` | 9 | 0 | yes | 1P |
| `0x11` | 0xB | 2 | yes | VS (opponent table) |
| `0x12` | 9 | 3 | yes | Tournament (13-slot path) |
| `0x13` | 9 | 4 | yes | Mini (2-3 player setup) |
| `0x14` | 4 | 7 | yes | Training (unhandled state 4) |
| `0x20` | 7 | 8 | yes | 4P |
| `0x21` | 7 | 9 | yes | Stroke (ST) |
| `0x22` | 7 | 10 | yes | Match (MT) |
| `0x30` | 0xC | — | yes | Round (MENU0C) |
| `0x31` | 0xD → 0x11 | — | yes | Option (MENU11) |
| `0x32` | 0xE → 3 | — | yes | Guide-like loop |
| `3` | 6 | — | yes | Character Select (MENU06) |
| `4` | 5 | — | yes | Player Select (MENU05) |

The exact code-to-title order is unresolved; the labels are the strongest reading
from the archive/material order, the help text, and the `bc90` setup functions. The
transitions are not in doubt.

## Screen archive manifest

From `SYSTEM.BIN` file offset `0x11CCD6`:

| Archive | Contents | Use |
|---|---|---|
| `M_MENU1/MENU.XB` | `title_main`, `title_1P`, `title_tour`, `title_vs`, `title_tr`, `title_mini`, `title_4P`, `title_st`, `title_mt`, `title_data`, `title_status`, `title_chr*`, `title_vspc`, `title_play` | Shared title textures |
| `M_MENU1/MENU05.XB` | `playerselect/pl_stand`, `gr_01..04`, `pl_pad` | Player Select |
| `M_MENU1/MENU06.XB` | `chara_chipset1..4` | Character Select |
| `M_MENU1/MENU0C.XB` | `title_round`, `skakuninchip*`, caddie voice | Round |
| `M_MENU1/MENU11.XB` | `optionmenu_chipset`, `optionmenu_view`, `title_option` | Options |
| `M_MENU1/MENU12.XB` | `status_01`, `status_total`, `status_index`, `status_reaf` | Status |
| `M_MENU1/MENU13.XB` | `vtr_01..03`, `vtrchr_*`, `vtr_b*` | VTR / gallery |
| `M_MENU1/MENU14.XB` | `ShopMenu`, `ShopGirl`, `SG_*` | Shop |
| `M_MENU1/MENU19.XB` | `item_01..09`, `title_item` | Items |
| `M_MENU1/MENU19_1.XB`, `MENU19_2.XB` | item backgrounds | Items |
| `M_MENU1/MENU21.XB` | `VSChip1..5`, `VSChip_map*` | VS Select |
| `M_MENU2/MENU00.XB` | `title_01` | Title |
| `M_MENU2/MENU02.XB` | `load_01/02`, `makedata`, `title_load`, `title_save` | Data |

## bc90 families

| bc90 | Next state | Reading | Evidence |
|---|---|---|---|
| 0, 1 | 9 | 1P / single player | SYSTEM `0x364E7C` records; `FUN_005827E0` status update |
| 2 | 0xB | VS / opponent | OFFMN `0x5BE530` 16-byte records, 32 entries, character IDs |
| 3 | 9 | Tournament / 13-slot | `FUN_005787D0` 13-entry path; `FUN_005543E0` `bc90==3` |
| 4 | 9 | Multiplayer mini/VS | 3 player slots; `FUN_005543E0` case 4/0xA |
| 5, 6 | 9 | Multiplayer | 3 player slots; `FUN_00577B90` sets `+0x101=0` |
| 7 | 4 | Single-player Training/Mini | status group; not in 3-player group |
| 8, 9, 10 | 7 | 4P / ST / MT | 3 player slots; `+0x100=2` |
| 0xB, 0xC | 7 | 4P variants | same 3-player setup; state 7 maps to 0x22 |
| 0xD, 0xE | 0x11 | Network/ONMN | SYSTEM/ONMN writers; ONMN `0x56` check; `bc78=10` |

## Unresolved branches

- Root item-code to title binding (`0x10` vs `title_1P`, etc.).
- State 4 and state 0xA: no explicit case; state 4 is item `0x14`'s target.
- State 0x12 entry: no writer of `+0x6C = 0x12` in this controller; the Status
  screen archive exists, but its entry edge is outside this function.
- State 0xF/0x10 screen identity; items `0x20`, `0x21`, `0x30`, `0x31`, `0x41`.
- Shop (`MENU14`), Items (`MENU19`), VS Select (`MENU21`) entry edges.
- Network (`MENU3/NET*`) entry edge; ONMN owns it.
- `bc90` 7 vs 4 exact Training/Mini assignment.
- `0x32` is a loop-back item; whether it is “Guide” or another help screen is
  inferred from `top_guide` and the state-0xE self-return, not from a traced label.
- State 0x13's `1` action calls `func_002a8440`/`func_0023b7b0`/`func_0022d650`; the
  VTR screen confirms a media/gallery context, but the exact play/stop/exit effect
  is not established.

## Evidence commands

```bash
# state machine
sed -n '1,340p' "Full Disassembly/04-overlays/MENU/decompiled-all/FUN_0053f7e0_0053F7E0.c"

# title table (MENU.BIN, load 0x53CD80)
python docs/superpowers/re/07-modes-flow/tools/dump_pointer_table.py \
  "Full Disassembly/01-iso-extraction/ZZBIN/MENU.BIN" 0x53CD80 0x554D90 64

# message table
python docs/superpowers/re/07-modes-flow/tools/dump_menu_text.py \
  "Full Disassembly/01-iso-extraction/ZZBIN/MENU.BIN" 512

# archive manifest
python - <<'PY'
import re
d=open("Full Disassembly/01-iso-extraction/ZZBIN/SYSTEM.BIN","rb").read()
for m in re.finditer(rb'[ -~]{4,}', d[0x11CCD6:0x11D80]):
    print(hex(0x11CCD6+m.start()), m.group().decode('latin-1'))
PY
```
