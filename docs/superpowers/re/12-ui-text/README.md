# 12 — UI text and localization inventory

Static reverse-engineering of every text table and UI text asset this build exposes.
**No game, emulator, replay, input schedule, or screenshot was run.** The source is the
locally extracted disc tree and the decompiled overlays.

## What was decoded

| Source | Address / path | Rows | What it is |
|---|---|---:|---|
| MENU dialog table | `MENU 0x555EE0` (170 pointers; getter `FUN_00554D30`, `index % 0xAA`) | 170 | Memory-card and network/DNAS errors, prompts, option help, shop keeper lines, unlock notices |
| MENU help table | `MENU 0x554E20` (679 pointers; getter `FUN_00544910`, `index % 0x2A7`, three consecutive lines) | 679 | Mode help, equipment/course/caddie/costume descriptions, rules, load/save, status records, network setup |
| SYSTEM name tables | `0x32BC40` (24), `0x32BCA0` (10), `0x32BCD0` (13), `0x32BD10` (8), `0x32BD30` (8), `0x32BDC0` (59) | 122 | Character, caddie, password-course, club, ball, and shop-item names |
| GAME strings | `0x6C71C0–0x6C7529` score/HUD events; `0x6BF9C8–0x6C05B0` developer menu; whole-rodata term scan | 331 | 29 score names, 171 debug labels, 131 short HUD candidates |
| UI asset containers | `MENU/M_CHAR`, `MENU/M_MENU1`, `MENU/M_MENU2`, `MENU/M_WALL`, `MENU/RANKING`, `MENU/SC_*`, `MENU/SKBD`, `MENU2`, `MENU3`, `RESULT`, `SOFTKB` | 4,004 entries / 489 containers | Character menus, title/mode screens, load/save, shop, items, VS, status, replay, options, result/rank, keyboard, network |
| Fonts / encoding | `CMN/GFFONT.XB`, `GAME/FNT.XB`, `FRES/JIS2UCS.BIN`, `FRES/UCS2JIS.BIN`, SYSTEM `0x32B860` | 5 records | Font atlases and JIS X 0208 ↔ Unicode conversion |

The MENU rows are classified into 40 screen/blocks. 25 rows have a direct caller
(`FUN_0054a060`, `FUN_0054dcb0`, `FUN_00545ed0`, `FUN_00551fa0`, or the previously
traced coupon prompt); the other 824 screen assignments are inferred from the decoded
text and the matching asset container. `messages.csv` carries that distinction in
`mapping_confidence` and `mapping_evidence`.

## Confirmed findings

1. **The two tables are different systems, not duplicates.** `0x555EE0` is a 170-entry
   dialog/error/shop string table. `0x554E20` is a 679-entry help/description table whose
   consumer loads **three consecutive pointers** (`FUN_00544910` writes `+0x9c/+0xa0/+0xa4`),
   so most entries are two-line descriptions plus a blank/third line.
2. **The English build's MENU text is ASCII plus control codes.** All 849 rows decoded
   without `cp932`; the control bytes are `0x07` (format/color switch), `0x1E` (the
   "PlayStation 2" special space/logo), and `0x0B` (button-glyph prefix). The exact color
   palette and glyph mapping are inferred from context and preserved in `messages.csv`.
3. **Character, caddie, and course names are real English strings, not glyph codes.**
   `names.csv` resolves 24 characters (Phoebe … Jak), 10 caddies (Amy … Daxter), 13
   password courses (Mt. Sakura C.C. … Samurai Golf Club), 8 clubs, 8 balls, and 59 shop
   items. The addresses are the pointer-table entries in SYSTEM, not copied asset blobs.
4. **Font resources are identifiable.** `GAME/FNT.XB` contains BMP font atlases
   `font10c.bmp` (128×128, 4bpp) and `font10b.bmp` (192×192, 4bpp). `CMN/GFFONT.XB`
   contains a 16,384-byte raw `data\common\ascii.bin` atlas (no header; likely 128×128
   8bpp, inferred). `FRES/UCS2JIS.BIN` maps U+3042 to JIS `0x2422`, proving the conversion
   tables are JIS X 0208, not raw Shift-JIS.
5. **The SYSTEM glyph map at `0x32B860` is a fullwidth character table.** Its first 64
   u16 entries include index 1=`!`, 2=`?`, 15=ideographic space, 16=`0`, 32=`A`, 33=`B`,
   and so on through `Z`. It is not the same table as the name-input comparator used by
   `FUN_00546330`.

## Files

| File | Contents |
|---|---|
| `messages.csv` | 849 rows: table, index, pointer addresses, block, screen, text (truncated at 160 chars; `text_len` is exact), encoding, mapping confidence/evidence |
| `names.csv` | 122 SYSTEM name-table rows with source addresses |
| `data/menu-messages.csv` | Raw decoded table rows before classification |
| `data/blocks.csv` | 40 block/screen groups and counts |
| `data/system-names.csv` | Raw SYSTEM table dump |
| `data/game-strings.csv` | 331 GAME strings: 29 score/HUD events, 171 developer-menu labels, 131 HUD term candidates |
| `data/screen-assets.csv` | 4,004 XB entry records across 489 UI containers |
| `data/fonts.csv` | 5 font/encoding records |
| `screens.md` | Screen → text-source → asset map, direct-caller evidence, fonts/encoding, gaps |
| `tools/dump_text.py` | Static table/asset dumper (XB via `Easter Eggs/tools/xb_extract.py`) |
| `tools/classify_text.py` | Block/screen classifier and CSV writer |

## Reproduction

```bash
cd docs/superpowers/re/12-ui-text
py -3 tools/dump_text.py
py -3 tools/classify_text.py
```

Both exited 0. `dump_text.py` wrote 849 MENU rows, 122 SYSTEM names, 331 GAME strings,
4,004 screen-asset entries, and 5 font records. `classify_text.py` wrote 849 classified
messages and 122 names.

## Gaps and caveats

- **Long text is truncated at 160 characters** in `messages.csv` to keep the inventory
  readable; `text_len` is the exact decoded length. The first 470 entries (170 + 300) have
  a full-text dump in the sibling `06-shop-items/messages.csv`; the remaining `0x554E20`
  descriptions are item/course/character prose and are indexed here by table/ID.
- **Texture text is not decoded.** Menu captions, scorecard headings, and HUD words may be
  burned into TM2/BMP atlases; this inventory identifies the containers, not their pixels.
- **13 course names vs 15 course directories.** `CRS/CMN01…15` and
  `MENU/M_WALL/WALL122–136` (`crs01…crs15`) imply 15 courses; SYSTEM `0x32BCD0` has 13
  names. The two extra slots are Unresolved.
- **Ball table overlap.** SYSTEM `0x32BD30` rows 0–5 point at the same strings as the club
  table `0x32BD10`; only Sidespin/Straight are unique. Whether this is a shared display
  table or a misidentified table is Unresolved.
- **VS bios 20 vs 24 characters.** `0x554E20[338–357]` has 20 opponent-bio lines for a
  24-name roster; the excluded four are Unresolved.
- **Secret-name mapping.** The `Easter Eggs/FINDINGS.md` AFGSHA byte sequence does not
  match the raw `0x32B860` u16 table when indexed directly (it yields `４９％Ａ±４`,
  not `ＡＦＧＳＨＡ`). `FUN_00546330` uses NTGUI string functions for the name compare.
  Treat the AFGSHA glyph encoding as Unresolved until a fresh trace.
- **No Japanese MENU table.** The JIS/Unicode conversion and fullwidth glyph table exist,
  but these English MENU tables contain no Shift-JIS text. A Japanese table set in another
  overlay was not found in this pass.
- **HUD labels.** GAME exposes score-event names and a developer menu as ASCII, but normal
  "Stroke / Remaining / yards / club" HUD labels were not found as ASCII; they are likely
  bitmap/font-atlas text and remain Unresolved as strings.

See `screens.md` for the screen-by-screen map and the exact asset evidence.

## Gaps owned

GAP-CHAR-02 (P1), GAP-TOUR-03 (P2), GAP-UI-01 (P1), GAP-UI-02 (P1), GAP-UI-03 (P2) - register: `../00-index/gaps.md`.
