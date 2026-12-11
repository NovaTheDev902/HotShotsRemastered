# Screen → text source map

This maps each text-table block and each UI asset container found on the disc. It is a
static map: no screen was run for this document. The two MENU tables are the
general-purpose menu string tables in the English build; many visible labels are burned into
TM2/BMP textures, so an asset container can be confirmed without every word in it being
decoded as text.

## The two MENU text tables

| Table | Entries | Getter | Shape | What it holds |
|---|---:|---|---|---|
| `MENU 0x555EE0` | 170 | `FUN_00554D30(param_1 & 0xff) % 0xAA` | one pointer per entry | Dialogs, memory-card errors, network/DNAS errors, option help, shop keeper lines, unlock notifications |
| `MENU 0x554E20` | 679 | `FUN_00544910` uses `index % 0x2A7` and loads **three consecutive pointers** into `+0x9c/+0xa0/+0xa4` | three-line help/description triplets | Mode help, item/club/ball/course/caddie/costume descriptions, rules, load/save, status records, network setup |

Both getters and both table bases are confirmed in the decompiled MENU overlay. The
`0x554E20` table is a 679-pointer array (`679 * 4 = 2716` bytes); `0x555EE0` is a
170-pointer array (`680` bytes). The table contents decode as ASCII plus control codes;
see `README.md` for the encoding evidence.

Direct-call evidence:

| Caller | Entries | Screen/use | Confidence |
|---|---|---|---|
| `FUN_0054a060` | `0x555EE0` IDs `0x68/0x69/0x6a` (104–106) | Save/load memory-card status text | Direct caller; the three strings are the memory-card checks (`Checking memory card`, `No memory card`, `Not enough memory`) |
| `FUN_0054dcb0` | 18 literal IDs in `0x554E20` 464–520 | Load / save / format / create play-data flow | Direct caller and matching text |
| `FUN_00545ed0` | `0x554E20` ID `0x20a` (522) | Name play data | Direct caller |
| `FUN_00551fa0` | `0x555EE0` ID `1` | Network adapter error dialog | Direct caller |
| `PINCH-HIT.md` / M1 | `0x555EE0` ID `0x65` (101) | Count-aware Pinch-Hit Coupon prompt | Prior live trace, not re-run here |

Most `0x554E20` entries are not loaded by a literal call site. They are selected by
data tables (course/item/character records) and therefore the block boundaries below are
**Inferred** from the text itself and the matching screen assets, except where the table
above says otherwise. The `messages.csv` column `mapping_confidence` carries the same
distinction per row: 25 rows have a direct caller, 824 are inferred block mappings.

## Screen map

| Screen / flow node | Text source | UI assets on disc | Evidence / confidence |
|---|---|---|---|
| Title and main menu | `0x554E20[0–9]` mode help; `0x555EE0[0]` exit prompt | `MENU2/MAINMENU.XB` and `MAINMEN2.XB` (`top_1p`, `top_4p`, `top_tour`, `top_vs`, `top_tr`, `top_mini`, `top_st`, `top_mt`, `top_data`, `top_shop`, `top_option`, `top_status`, `top_vtr`, `top_item`, `top_help`, `top_guide`); `MENU/M_MENU1/MENU.XB` (`title_main`, `title_1P`, `title_4P`, `title_play`, `title_data`, ...) | Asset names confirmed in the XB entry tables; text block inferred |
| Mode select / mode help | `0x554E20[0–19]` | `title_tour`, `title_vs`, `title_tr`, `title_mini`, `title_st`, `title_mt`; `top_tour`/`top_vs`/`top_mini` icons | Text names Tournament, VS, Practice, Mini Game explicitly; inferred |
| Character select | `0x554E20[158–205]` costumes, `[338–357]` VS bios, `[362–409]` stats/bios, `[410–419]` constraints | `MENU/M_CHAR/COL0/MC00–MC33`, `COL4/MC00–MC21`, `MMCHAR/MC00–MC03`; `MENU/M_MENU1/MENU05.XB` player select, `MENU06.XB` character chipset, `MENU21.XB` VS chipsets | 24 names at SYSTEM `0x32BC40`; 34+22+4 character containers; stat/bio block is 48 lines (24 × 2) |
| Caddie select | `0x554E20[136–155]`, `[416]` | `MENU/M_CHAR/*`; `SND/CA_HONOR` banks (not text) | 10 caddie names at SYSTEM `0x32BCA0`; 20 bio lines = 10 × 2; inferred |
| Course select | `0x554E20[106–135]`, `[545–568]`, `[578–637]` | `MENU2/COURSE.XB` and `COURSE2.XB` (`title_course`, `course_01…05`, `course_bk`); `MENU/M_MENU1/MENU0C.XB` (`title_round`); `MENU/M_WALL/WALL122–136.XB` (`crs01…crs15`) | 13 names in SYSTEM `0x32BCD0`; 15 course directories and 15 `crs01…crs15` wallpaper assets; inferred |
| Equipment / clubs / balls | `0x554E20[56–58]`, `[74–105]`, `[274–293]` | `MENU/M_MENU1/MENU19.XB` (`title_item`, `item_01…09`); club/ball models under `PC`/`CY` | 8 club names at `0x32BD10`, 8 ball names at `0x32BD30`; descriptions match the A/B-class item text; inferred |
| Shop | `0x554E20[42–55]`; `0x555EE0[101–102, 153–165]` | `MENU/M_MENU1/MENU14.XB` (`title_shop`, `shopmenu_chipset`, `ShopMenu_ItemChipSet`, `ShopGirl` models, `SG_*` animations) | 59 shop-item names at `0x32BDC0`; shop keeper lines ("Welcome to the shop!", "Out of stock."); inferred, coupon prompt confirmed by prior trace |
| Round settings / rules | `0x554E20[20–29, 420–463, 590–607]` | `MENU/M_MENU1/MENU0C.XB` (`title_round`); `MENU2/COURSE.XB`; `MENU/M_MENU1/MENU19.XB` | Explicit handicap/points/rules/coupon/easy/standard text; inferred |
| Load / save / play data | `0x554E20[464–525]`; `0x555EE0[104–106, 138–145]` | `MENU/M_MENU2/MENU02.XB` (`title_load`, `title_save`, `title_newfile`, `title_name`, `load_01/02`, `makedata`, `word.tm2`) | Direct callers `FUN_0054dcb0` and `FUN_00545ed0`; memory-card text matches |
| Status / records | `0x554E20[30–34, 526–577]` | `MENU/M_MENU1/MENU12.XB` (`title_status`, `status_01`, `status_total`, `status_index`, `status_total02`, `status_reaf`); `MENU/M_WALL/WALL121/156.XB` (`status_bg`, `status_bg02`); `MENU/RANKING.XB`; `MENU/SC_*.XB` | 12 course score strings + 12 putt-rate strings + overall records; inferred |
| Replay / VTR | `0x554E20[30–34, 242–265]`; `0x555EE0[103]` | `MENU/M_MENU1/MENU13.XB` (`title_vtr`, `vtr_01…03`, `vtrchr_01…03`, `vtr_b00…15`); `M_MENU1/MENU19.XB` | "View previously seen loading messages", delete-video prompt; inferred |
| VS mode / opponents | `0x554E20[12–13, 22–23, 272–273, 326–361, 638–642]`; `0x555EE0[166–169]` | `MENU/M_MENU1/MENU21.XB` (`VSChip1…7`, `VSChip_map1…4`, `chara_chipset*`) | 20 opponent-bio lines at `[338–357]`; the roster has 24 names, so the 20-line VS block is an open mapping (see gaps) |
| Tournament | `0x554E20[10–11, 20–21, 358–361, 620–625]` | `MENU2/COURSE.XB`; `MENU2/GOVER.XB` (`gameover_01`); `GE/CUP` data (not text) | "Tournament mode. Play 18 holes", Normal/Hard unlock lines; GAME score strings; inferred |
| Training / mini-golf | `0x554E20[14–17, 24–25, 156–157, 328–331, 632–637]` | `MENU2/COURSE.XB`; `MENU/M_MENU1/MENU19.XB` | Practice mode, par-3 course, Mini-golf text; `[156–157]` repeat the practice-course description; inferred |
| Network menus | `0x554E20[578–607, 643–678]`; `0x555EE0[1–99]` | `MENU3/NETCHAR`, `NETGAME`, `NETLOBBY`, `NETLOGI2`, `NETLOGIN`, `NETMAIN`, `NETROOM`, `NETSWIN` (`net_info`, `net_login*`, `net_room*`, `net_robby`, `net_Pulldown*`, DNAS logo) | Network/DNAS/universe strings; 8 containers, 45 entries; catalogue only |
| Options | `0x555EE0[107–143]` | `MENU/M_MENU1/MENU11.XB` (`title_option`, `optionmenu_chipset`, `optionmenu_view`); `MENU/M_WALL/WALL*.XB` wallpaper set; `MENU/M_SND`, `MENU/M_VOICE` | Music/SFX/gimme/gallery/guide/wallpaper/loading/music/voice/movie/password/load/save help; inferred |
| Password | `0x555EE0[135–137, 144–145]`; `0x554E20[590]` | `MENU/M_MENU1/MENU11.XB` option screen; `MENU/SKBD.XB` and `SOFTKB/SOFTKB.XB` on-screen keyboards | "If you have a secret password", "password entered is incorrect"; inferred |
| HUD / scorecard | GAME strings `0x6C71C0–0x6C7529`: `Par`, `Birdie`, `Eagle`, `Hole-in-One`, `Double Eagle`, `Chip-in`, `Long Putt`, `O.B.`, `Unplayable`, `Water Hazard`, `Sand Trap`, `Water Bounce`, `Bounce Failed...`, `Hit the Flag`, `Rising Ball`, `Homing Ball`, `Spiral Shot`, `Spiral Putt`, plus `Fairway Hit`, `Par Pace`, `Under-par Opp`, `Hit the Pin` | `GAME/FNT.XB` (`font10c.bmp` 128×128 4bpp, `font10b.bmp` 192×192 4bpp); `GAME/EFCT*.XB`, `GAME/FNT.XB` | Event/score names confirmed by raw strings; ordinary HUD labels are not ASCII in GAME and are likely bitmap/texture text, so they are Unresolved as strings |
| Result / game over | GAME score strings above; `0x554E20[358–361, 638–642]` | `MENU2/GOVER.XB` (`gameover_01.tm2`); `RESULT/COMMON.XB`, `RESULT/PC*`, `RESULT/BANNER`, `RESULT/ITEM`; `MENU/RANKING.XB`; `MENU/SC_*.XB` | Game-over/result/rank assets confirmed; result banner text is texture/asset text, not decoded here |
| Loading | `0x555EE0[100]` ("Now Loading"); `0x555EE0[133–134]` previously seen loading messages | `MENU/M_MENU1/MENU*.XB` loading screens; `MENU/M_MENU2/MENU02.XB` | Loading message table confirmed; asset mapping inferred |
| Movies | no MENU strings | `A/OPEN.PSS`, `A/HANZ.PSS`, `A/ED01.PSS`; `MOVIE` overlay | Movie text is video, not a text table; handled by the movie owner |

## Fonts and encoding

| Asset | Size / shape | Evidence | Status |
|---|---|---|---|
| `CMN/GFFONT.XB` entry `data\common\ascii.bin` | 16,384 bytes; first 32 bytes zero | XB header says one entry, codec 0; decoded entry has no header | Raw font atlas; likely 128×128 8bpp, **Inferred**; exact glyph layout Unresolved |
| `GAME/FNT.XB` entry `data\font10c.bmp` | BMP 128×128, 4bpp | BMP header, confirmed | HUD font 1 |
| `GAME/FNT.XB` entry `data\font10b.bmp` | BMP 192×192, 4bpp | BMP header, confirmed | HUD font 2 |
| `FRES/JIS2UCS.BIN` | 131,072 bytes = 65,536 u16 entries | Identity for 0x0000–0x0007; U+3042 maps to JIS `0x2422` through `UCS2JIS.BIN` | JIS X 0208 ↔ Unicode table, **Confirmed**; not raw Shift-JIS |
| `FRES/UCS2JIS.BIN` | 131,072 bytes = 65,536 u16 entries | U+3042 → 0x2422; U+30A2 → 0x2522; U+4E00 → 0x306C | Reverse JIS X 0208 table, **Confirmed** |
| `SYSTEM 0x32B860` glyph map | 64 u16 little-endian entries (first 128 bytes inspected) | Index 1=`!`, 2=`?`, 15=ideographic space, 16=`0`, 32=`A`, 33=`B`, …; entries are fullwidth Shift-JIS codes | Name/glyph table, **Confirmed** for the dump; exact name-entry use Unresolved |
| `MENU 0x555EE0` / `0x554E20` text | ASCII + control bytes | 849 rows decoded; 0 rows required `cp932` | English build tables are ASCII; Japanese is not present in these two tables |

Control codes seen in the decoded strings:

- `0x07` followed by a letter is a formatting/color switch. `Z` is the default, `]` marks
  highlighted words, `\` appears on status/neutral lines, `Y` on warning lines, `[` on
  red/disabled lines, `C` on shop-keeper lines, `B` on bracketed name lines. The exact
  palette is **Inferred** from context; the byte values are confirmed.
- `0x1E` appears before the `2` in "PlayStation 2" (for example `PlayStation\x1E2`). It is a
  special space/logo control, not an ASCII space; exact glyph is **Unresolved**.
- `0x0B` appears before button glyph letters (`\x0BC` cross, `\x0BE` triangle/cursor,
  `\x0BD` d-pad, `\x0BG` shoulder, `\x0BF` directions). The control byte is confirmed; the
  glyph-to-button mapping is **Inferred** from the surrounding sentence.

## Gaps

1. **Texture text is not decoded.** The screen assets are TM2/BMP atlases; many visible
   labels (menu captions, scorecard headings, HUD words) are pixels, not strings. This
   inventory confirms their containers but does not OCR them.
2. **15 courses vs 13 names.** `CRS/CMN01…15` and `WALL122–136` (`crs01…crs15`) give 15
   courses, but SYSTEM `0x32BCD0` and the password table have 13 names. The two extra
   course slots and their names are Unresolved; they may be hidden/unselectable or share a
   name table with a different screen.
3. **Ball table overlap.** SYSTEM `0x32BD30` rows 0–5 resolve to the same strings as the
   club table `0x32BD10` (Standard, Beginners, Big Air, Pin Hole, Turbo Spin, Infinity);
   only rows 6–7 (Sidespin, Straight) are unique. Whether this is a shared display table or
   a misidentified base is Unresolved and belongs with the equipment owner.
4. **VS bios 20 vs 24 names.** `0x554E20[338–357]` has 20 opponent-bio lines; SYSTEM
   `0x32BC40` has 24 character names. Which four characters are excluded from the VS
   intro/opponent screen is Unresolved.
5. **Secret-name mapping.** `Easter Eggs/FINDINGS.md` reports the AFGSHA byte sequence
   `20 25 26 32 27 20` as indices into the glyph table at `0x32B860`. Indexing that u16
   table directly gives `４９％Ａ±４`, not `ＡＦＧＳＨＡ`. `FUN_00546330` compares the
   entered name with NTGUI string functions, not that table. The AFGSHA encoding is
   therefore **Unresolved** here and should be re-traced before relying on the Easter Egg
   finding.
6. **HUD labels.** GAME exposes score-event names and a developer menu as ASCII, but the
   normal "Stroke / Remaining / yards / club" HUD words were not found as ASCII strings;
   they are likely texture or font-atlas text. Score-event strings are confirmed; the
   ordinary HUD labels are Unresolved as text.
7. **Localization.** `JIS2UCS.BIN`/`UCS2JIS.BIN` and the fullwidth glyph map show the font
   path supports Japanese, but the shipped English MENU tables contain no Shift-JIS rows.
   A Japanese table set (if one exists in another overlay) was not found in this pass.

## Reproduction

```bash
cd docs/superpowers/re/12-ui-text
py -3 tools/dump_text.py       # exit 0; writes data/*.csv
py -3 tools/classify_text.py   # exit 0; writes messages.csv, names.csv, data/blocks.csv
```

No game, emulator, replay, or screenshot was run for this document.
