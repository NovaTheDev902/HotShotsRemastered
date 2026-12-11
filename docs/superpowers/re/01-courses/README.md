# 01 — Course catalogue

**Owner:** 01-courses. **Scope:** every course slot on the disc, with static evidence only.
No game execution, replay, screenshot, or build was performed for this inventory.

## Result

- **15 course slots** exist under `CRS/` (`CMN01..15`, `SSN0..3`, `BG*`, `GRD*`, `HOL*`).
- **13 named courses** are in SYSTEM `0x32BCD0` (13 pointers, `FUN_002f3b90`). The OFFMN
  password table's type-3 effects reference those same names (8 course entries); there is no
  separate 13-name list in OFFMN. They are `CRS` slots 01–13.
- **12 of the named courses are 18-hole** (19 `HOL` files = holes 01–18 plus one extra
  `HOL<cc>18` asset; `h00` is 0-based hole 1, not a practice hole).
- **Course 13 is the 9-hole Par-3 course** (`HOL1300..1309` = holes 01–09 plus one extra
  `HOL1309` asset; description explicitly says “Par 3 course on the Sea of Japan cliffs”).
- **Slots 14–15 are the two 9-hole mini-golf/putting courses** (`HOL1400..1409` and
  `HOL1500..1509` = holes 01–09 plus one extra asset), not in the 13-name or password
  tables. Their descriptions begin “Practice your putting here…”, the menu says “par 3
  course or Mini-golf”, and SYSTEM’s shop item `Mini-golf 2` names the second.
- **The round hole count is confirmed at runtime:** GAME `0x513370` holds a one-based
  `{u8 count, u8 variant}` table (course 1 at `0x513372`), initialised identically in all
  four saved dumps as `18` for courses 01–12 and `9` for 13–15. The extra
  `HOL<cc>18`/`HOL<cc>09` asset is
  **not included in a round**: `FUN_0055b4a0` loops from `0x51BCE0` through
  `0x51BCE1` inclusive, and mode 6 additionally forces `0x51BCE1=18` in
  `FUN_0056B3A0`. Its separate-mode role remains `Unresolved`.
- **Seasons:** slots 01–13 have all four asset seasons (`SSN0..SSN3`); slots 14–15 exist only
  in `SSN0`. This is a file-tree fact, not a claim that every course exposes all four in its
  select UI.
- **Tee sets:** `Back` and `Regular` are the two named sets (`SYSTEM` `0x137870` `%s Tee`,
  `0x137878` `Back`, `0x137880` `Regular`; MENU `0x1F51A` “Set to back tee”).

## Course table

| ID | Display name | Type | Holes | Par | Seasons | Asset prefix | Select state |
|---|---|---|---|---:|---|---|---|
| 01 | Mt. Sakura C.C. | 18-hole | 18 | 72 | 4 | `hakone` | named course |
| 02 | Aloha Beach Resort | 18-hole | 18 | 72 | 4 | `guam` | named course |
| 03 | Western Valley C.C. | 18-hole | 18 | 72 | 4 | `canyon` | named course |
| 04 | Bagpipe Classic | 18-hole | 18 | 72 | 4 | `british` | named course |
| 05 | United Forest G.C. | 18-hole | 18 | 72 | 4 | `ougusta` | named course |
| 06 | Northern Fox C.C. | 18-hole | 18 | 72 | 4 | `hokkaido` | named course |
| 07 | Day Dream G.C. | 18-hole | 18 | 72 | 4 | `extra` | named course |
| 08 | Wild Green C.C. | 18-hole | 18 | 72 | 4 | `jungle` | named course |
| 09 | Silk Road Classic | 18-hole | 18 | 72 | 4 | `china` | named course |
| 10 | Blue Lagoon C.C. | 18-hole | 18 | 72 | 4 | `guam` | named course |
| 11 | Fujizakura C.C. | 18-hole | 18 | 71 | 4 | `hakone` | named course |
| 12 | Kawana Hotel G.C. | 18-hole | 18 | 71 | 4 | `hakone` | named course |
| 13 | Samurai Golf Club | 9-hole Par-3 | 9 | 27 | 4 | `jap` | named course |
| 14 | Mini-golf *(inferred)* | 9-hole mini-golf/putting | 9 | 27 | `SSN0` | `extra` | mini-game only |
| 15 | Mini-golf 2 *(inferred)* | 9-hole mini-golf/putting | 9 | 27 | `SSN0` | `extra` | mini-game only |

The `Select state` column is deliberately `inferred`, not confirmed: the canonical names are
confirmed, but the exact default-unlocked set and per-course conditions are owner 10/11 work.

The exact descriptions are in `courses.csv` / `courses.json`; they are the two-line MENU
strings, joined. Examples:

- 01: “Course located by natural hot springs. Easy course makes for fun play.”
- 09: “Set in the wildlands of China. A captivating sight with 4000 years of history.”
- 13: “Par 3 course on the Sea of Japan cliffs. Don't take it lightly just because it's a short course.”
- 14: “Practice your putting here. Beginners course with Japanese motifs.”
- 15: “Practice your putting here. Advanced course with motifs from around the world added.”

## Evidence

### Names (13 confirmed)

`Full Disassembly/04-overlays/SYSTEM/decompiled-all/FUN_002f3b90_002F3B90.c`:

```c
return (&PTR_s_Mt__Sakura_C_C__0032bcd0)[(param_1 & 0xff) % 0xd];
```

The table is `SYSTEM` `0x32BCD0`, 13 absolute pointers (`0x365510`, `0x365520`, `0x365540`,
`0x365560`, `0x365570`, `0x365590`, `0x3655A8`, `0x3655C0`, `0x3655D0`, `0x3655F0`,
`0x365610`, `0x365620`, `0x365640`). The names are confirmed verbatim. The table’s `% 0xd`
is why `FUN_002f3b90(13)` wraps to Mt. Sakura; there is no 14th name in this table.

### Descriptions (30 pointers = 15 × 2 lines; order match inferred)

MENU file offset `0x18248..0x182BC` (guest `0x554FC8..0x55503C`) holds 30 absolute pointers,
in course order, two display lines per course. The target strings are MENU guest `0x557880`
onward, prefixed with the menu’s `0x07 0x5A` format lead-in. The 15 pairs match the 13 known
names plus the two practice/mini-golf slots semantically:

| Slot | First line pointer | Second line pointer |
|---|---|---|
| 01 | `0x557880` | `0x5578B0` |
| 02 | `0x5578E0` | `0x557910` |
| 03 | `0x557940` | `0x557970` |
| 04 | `0x5579A0` | `0x5579D0` |
| 05 | `0x557A00` | `0x557A40` |
| 06 | `0x557A70` | `0x557AB0` |
| 07 | `0x557AF0` | `0x557B30` |
| 08 | `0x557B70` | `0x557BA0` |
| 09 | `0x557BD0` | `0x557C00` |
| 10 | `0x557C40` | `0x557C80` |
| 11 | `0x557CB0` | `0x557CE0` |
| 12 | `0x557D10` | `0x557D40` |
| 13 | `0x557D70` | `0x557DB0` |
| 14 | `0x557DE0` | `0x557E00` |
| 15 | `0x557E30` | `0x557E70` |

**Confidence:** the text is confirmed byte-for-byte; the slot→course mapping is `inferred`
from the perfect semantic/order match. No explicit course-ID index into this pointer array was
found in the decompiled MENU functions, so the mapping is not overstated as confirmed. Every
row therefore carries `description_confidence=inferred`; the description text itself is exact.

### Holes and seasons (file counts and round counts confirmed)

`CRS/SSN0..3` contain `HOL{cc}{00..18}.XB` for `cc=01..12` (19 files) and
`HOL{cc}{00..09}.XB` for `cc=13..15` (10 files). `HOL0100` contains
`database/course01/hole/hakone_h00.HMP`; the `00` suffix is 0-based hole 1, confirmed by
its 369 m → 404 yd value matching the known HUD hole 1/404y, so it is **not** a
practice/range hole. The playable holes are therefore 18 for courses 1–12 (files 00–17)
and 9 for courses 13–15 (files 00–08). This is not just a file-count inference:
GAME `0x513370` is a one-based `{u8 count, u8 variant}` runtime table: pair 0 is a sentinel
and course 1 starts at `0x513372`. All four saved dumps (`tourtee`, `tourcshot2`,
`tourdown2`, `systematic-shot2-20261207/tee`) contain the same initialised values,
`18,0` for courses 01–12 and `9,0`/`9,1`/`9,2` for 13–15. The
round-start loop `FUN_0055b4a0` runs `for (first = 0x51BCE0; first <= 0x51BCE1; first++)`,
so the count is inclusive and the final asset (`HOL<cc>18` for 1–12, `HOL<cc>09` for
13–15) is outside it. `FUN_0056B3A0` forces `0x51BCE1=18` for tournament mode 6; no mode
sets 19 or 10. Every `HOL` set exists in all four seasons for 01–13; 14–15 have only
`SSN0`. Counts are in `season_hol_counts` in `courses.json` and `round-structure.csv`.

The extra asset is real and has its own HMP/envir/plant/GRD; what separate mode loads it
is still **Unresolved**. This inventory makes no claim that it is a bonus hole.

### Assets

`CRS/SSN0/BG{cc}0.XB` entry names expose `database/course{cc}/bg/<prefix>_*`; the derived
`asset_prefix` is the token before the first `_`. This is confirmed for all 15 slots. The
`CMN`/`SSN` files also expose `database/course{cc}` and `plant/envir_c{cc}.dat`.

### Select/unlock boundary

- 01–13 are in the 13-name SYSTEM table, and the OFFMN password table’s type-3 effects
  (`0x5BF4C0`; 8 course entries, `dump_passwords.py`) reference those names. Exact default unlocked set and
  per-course purchase/prize conditions are save/progression work, not in this static table.
- 14–15 are not in the 13-name table and not in the type-3 password list. The Mini Game menu
  text (`MENU 0x19FA1`/`0x1F473`/`0x1F5A1`: “play either a par 3 course or Mini-golf”) and
  SYSTEM item `Mini-golf 2` (`0x32BDC0[0]`) identify them as the two mini-golf/putting
  courses; the slot-level entry condition is inferred and left to mode-flow/progression.

## Resolution: why 15 slots but 13 names

The 13 names are the **normal-play course list** (Tournament/VS/Stroke). Course 13 is the
Par-3 course used by Mini Game. Slots 14–15 are the two Mini-golf/putting layouts, which is
why they have no normal name-table entry and no seasonal variants. This is consistent with:
the 10-file sets (9 playable + one extra), the putting descriptions, the Mini Game menu
string, the `Mini-golf 2` shop item, and courses 14/15 existing only in `SSN0`.

## Gaps and the one next action per unresolved row

| Rows | Gap | Next action |
|---|---|---|
| 01–12 | `par_total` now comes from 02's confirmed RDRAM table (`0x513390`), not from the name/description/password data. Courses 1–10 total 72; courses 11–12 total 71. `yardage_total` remains **inferred** by summing 02's regular-hole yardage. | Owner 02 owns the par table; `yardage_total` comes from `02-holes/course-summary.csv`. |
| 13 | Par total 27 is **confirmed** by the 02 table (9 holes × par 3); yardage 3798 is inferred from 02's regular-hole sum (the extra 481-yard slot is excluded). | No par follow-up; owner 02 owns the table. |
| 14–15 | Display names “Mini-golf”/“Mini-golf 2” are inferred; exact entry/unlock condition is not in the name or password tables. | Owner 07 (mode flow) confirms the Mini Game course entry; owner 10 confirms the `Mini-golf 2` shop unlock. |
| 01–15 | Exact default-unlocked set and per-course prize conditions. | Owner 10/11 reads the unlock loops and save flags; add a `default_unlocked` column. |
| 01–15 | Per-course season-select mask (data exists for 4 seasons, but UI may restrict some). | Owner 07/11 reads the course-select state and save flags; do not infer from file presence alone. |
| 01–15 | The extra hole asset has no par row and is outside the confirmed round count; what separate mode (if any) loads it is still unnamed. | Trace direct `HOL<cc>18`/`HOL<cc>09` name construction outside the normal round loader. |

No value in the CSV is filled by guess. Every `par_total` is copied from
`02-holes/par-table.csv` and marked `confirmed`; the 243-row table is read from
`0x513390` in four identical saved dumps. All 15 `yardage_total` values are summed from
`02-holes/course-summary.csv` regular holes and marked `inferred`; the cup remains
`Unresolved`.

## Verification

```
py -3 tools/extract_courses.py
py -3 tools/validate_courses.py
```

Both exit 0. The validator checks 15 unique IDs/names, the 13 confirmed names against
SYSTEM `0x32BCD0`, 12×18 + 3×9 holes, 4 seasons for 01–13 and `SSN0` for 14–15, 15 unique
descriptions, non-empty asset prefixes, `Back,Regular` tees, the confirmed par totals
(72×10, 71×2, 27×3), and that yardage remains explicitly inferred.
It also checks `round-structure.csv`: all 15 runtime counts are 12×18 + 3×9, each extra
asset is the named `HOL<cc>18`/`HOL<cc>09`, and the extra role is explicitly outside the
round count.

## Files

- `courses.csv` — 15 rows, one per course, with source and confidence columns.
- `courses.json` — the same rows plus season counts and description addresses.
- `round-structure.csv` — 15 rows proving the runtime round count and naming the one extra
  HOL asset excluded from it.
- `tools/xb_scan.py` — read-only XB entry/string/dump helper.
- `tools/extract_courses.py` — reproducible catalogue extractor.
- `tools/validate_courses.py` — invariant check (exit 0).

## Gaps owned

GAP-COURSE-02 (P1), GAP-COURSE-03 (P1) - register: `../00-index/gaps.md`.
