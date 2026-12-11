# 09 — Tournament layer inventory

Static inventory of the Tournament/Tourney Stage layer of *Hot Shots Golf Fore!*
(SCUS-97401). No game was run for this folder. All addresses are guest virtual
addresses; GAME and MENU load at `0x53CD80`, SYSTEM at `0x22CC80`, OFFMN at
`0x55FB80`.

## Headline counts

| Item | Count | Status |
|---|---:|---|
| Tourney Stages (career ranks) | 10 | Confirmed names/table; gate/rewards Inferred |
| Tournament event-title assets (`GAME/PVMNT###.XB`) | 128 | Confirmed assets; event→course/season/tee mapping Unresolved. `0x51BACC` has readers but no shipped writer (bulk-copy/DMA trace closed). |
| Stage course/season/tee table | 9 explicit rows + sentinel | Confirmed `0x364E7C + n*0x14`; stage 9 has no explicit row |
| Tournament-mode captures in the existing dumps | 0 | **Critical gap** |
| Captured 1P-stroke round states | 2 | Mode `0x51BC91=2` |
| Captured pre-round 3-player board | 1 | Mode `0x51BC91=0` |
| Per-course hole-cup model assets (`GE/CUP`) | 54 | Confirmed asset set; **not** tournament trophies |
| Stage-down passwords | 1 (`XKWGFZ`) | Confirmed table record/effect |
| Result/unlock message cases | 12 | Confirmed strings/call sites |

## Critical correction for M2

See `M2-NOTE.md` for the short handoff. The existing tournament probes are **not Tournament mode**:

| Dump | `0x51BC91` | `0x51BC92` | `0x51BC93` players | `0x51BACC` | `0x51BCD0` course | `0x51BE9C` stage |
|---|---:|---:|---:|---:|---:|---:|
| `tourcshot2.rdram` | 2 | 0 | 1 | 0 | 0 (Mt. Sakura) | 0 (Rookie) |
| `tourdown2.rdram` | 2 | 0 | 1 | 0 | 0 (Mt. Sakura) | 0 (Rookie) |
| `tourtee.rdram` | 0 | 3 | 3 | 0 | 8 (Silk Road) | 0 (Rookie) |

`GAME FUN_00662190` only loads `game/pvmnt%03d.xb` when
`cRam0051bc91 == 6`; the boot preview loader `FUN_0016EDD0` has the same guard.
None of the three dumps has mode 6. Therefore:

- `tourcshot2`/`tourdown2` are **1P stroke rounds**, not Tournament. Their
  `0x51BACC=0` is a default, not proof that `PVMNT000` is the Rookie event.
- `tourtee` is a pre-round **3-player stroke board** (mode 0 at that screen),
  consistent with a Tournament/VS setup but not a post-start mode-6 capture.
- The older `fps-cmsar` baseline has no RDRAM/mode dump. No existing capture
  proves a Tournament (mode 6) swing. The M2 “Tournament” label must be
  re-opened and the event→course/season/tee map captured at mode 6.

This is a conclusion from guest memory, not a live claim.

## Confirmed findings

### 1. Ten Tourney Stages

SYSTEM `0x32BD90` is a 10-entry `char*` table; each entry points at the strings
starting at `0x3657E8`:

| Index | Stage | String address |
|---:|---|---:|
| 0 | Rookie | `0x003657E8` |
| 1 | Student | `0x003657F0` |
| 2 | National Amateur | `0x00365800` |
| 3 | World Amateur | `0x00365818` |
| 4 | Pro | `0x00365828` |
| 5 | Seeded Pro | `0x00365830` |
| 6 | National Champion | `0x00365840` |
| 7 | Major | `0x00365858` |
| 8 | World Star | `0x00365860` |
| 9 | King | `0x00365870` |

The current stage is the byte at `0x51BE9C` (`cRam0051be9c`). MENU copies it
between the profile and the status screen at `+0x9C`
(`FUN_0054F4F0`), writes it back (`FUN_0054F500`), and uses it in the
`FUN_0054F4F0`/`FUN_0054F500`/`FUN_00550100`/`FUN_00550DA0` profile copies.
The status label is MENU `0x55B811` “Tourney Stage.”.

### 2. Tournament format and entry description

- MENU `0x556C20`: `Tournament mode. Play 18 holes in a stroke game.`
  This is entry 10 of the help table at `0x554E48`; it is the first entry of
  the mode-description block.
- MENU `0x55AA91`: `This character cannot be used because it does not meet
  the criteria required for this tournament.`
- MENU `0x55C231`: `You can take a Stage Trial.`
- MENU `0x55C251`: `This course is not available yet.`
- MENU `0x55B811`/`0x55B831`/`0x55B871`/`0x55B8B1`: status fields “Tourney
  Stage.”, “Current points.”, “Total number of Tournament/VS/Mini-golf games
  played.”, “Total tournament wins.”.
- The 18-hole count is also visible in the 1P dump as
  `0x51BCE1=18`.

The exact eligibility predicate for the character/course criteria is not in a
single named table; it is `Unresolved`.

### 3. Stage Trial gate and result-message cases

`GAME FUN_0066a1e0` builds the result/unlock text by a switch on a case byte.
The relevant cases are:

| Case | String address | Text | Meaning |
|---:|---:|---|---|
| 1 | `0x006CB0E8` | `You failed the` + `[stage]` + ` Stage Trial.` | next stage's trial failed |
| 5 | `0x006CB180` | `The [stage] Stage Trial is now available!` | next trial unlocked |
| 7 | `0x006CB1E8` | `[stage] Stage.` / `You can now play [stage] Stage.` | next stage unlocked |
| 4 | `0x006CB160` | `You have been promoted to the [rank]` | promotion |
| 6 | `0x006CB1C0` | `You have acquired [course] course.` | course unlock |
| 8 | `0x006CB1F0` | `You can now play [course] mirrored course.` / back tee / Advanced Mode | course variant unlock |
| 9 | `0x006CB270` | `You can now play against hard level [character]` | VS hard opponent |
| 2 | `0x006CB110` | `You can now play as [character]` | character unlock |
| 3 | `0x006CB130` | `Your loyalty for [character] has gone up!` | love/loyalty |
| 0 | `0x006CB0C0` | `Your round quality was [rank] level.` | round quality |
| 11 | `0x006CB160` | rank/quality banner path | result banner |

`FUN_0066a1e0` cases 1/5/7 pass `cRam0051be9c + 1` to the stage-name accessor
(`func_0x002f3c80`), so the trial is named after the **destination** stage:
at Rookie, the Student Stage Trial becomes available; passing it unlocks
Student. The CSV marks the gate `Inferred` because the trigger that sets the
case byte was not traced.

The stage-name accessor table is the same 10-entry table at SYSTEM
`0x32BD90`; the missing Ghidra body (`func_0x002f3c80`) is consistent with
`(&PTR_s_Rookie_0032bd90)[index % 10]`, the pattern used by the recovered
`FUN_002f3b30`/`FUN_002f3b90` accessors.

### 4. 128 event-title assets, not 128 confirmed tournaments

`GAME/PVMNT000.XB` through `GAME/PVMNT127.XB` each contain one XB entry:

```
data\msg\prvw\Zenkoku_Title\sztitle_%03d.tm2
```

The index is `uRam0051bacc` (`0x51BACC`). The format strings are:

- GAME `0x6CAE10`: `game/pvmnt%03d.xb`
- GAME `0x6CAE30`: `data/msg/prvw/Zenkoku_Title/sztitle_%03d.tm2`

`GAME FUN_00662190` loads the title in its mode-6 result path; boot
`FUN_0016EDD0` also loads it when `cRam0051bc91 == 6`. A sampled TM2
(`PVMNT000`) decodes as a 224×40 4bpp Japanese title image; it is an image,
not a text-table entry. The title text was not OCR'd. The 128 assets are
confirmed; the mapping from each event index to a course, season, tee, stage,
and field is **Unresolved**.

The write to `0x51BACC` is not present in any shipped image. A MIPS64/R5900
literal-address scan of SYSTEM, MENU, GAME, MOVIE, OFFMN and ONMN (`tools/scan_event_index.py`)
finds **14 reads and 2 writes** in `0x51BAC0..0x51BB20`; both writes target the separate
`0x51BB20` init field, not `0x51BAC8` or `0x51BACC`. `0x51BACC` itself has two readers
(GAME `0x006634B0`, SYSTEM `0x002C0E38`) and no store.

The remaining bulk-copy/DMA hypothesis is now closed by
[`tools/trace_event_record.py`](tools/trace_event_record.py), which decodes all eight shipped
images (the six overlays plus `SCUS_974.01` and `NTGUI2.ELF`) and checks every window store,
index-relative store, call argument and DMA register write:
`record_stores=0` over 3,398 stores in `0x51B000..0x51BC00`. The only instructions that form the
record base are two identical `memset(&DAT_0051BAC0, 0, 0x58)` resetters — SYSTEM `FUN_002E1A30`
and SYSTEM `0x0036B2F0` in the un-decompiled tail. The only stores that overlap the record by
address are OFFMN `FUN_0059b070`'s unreachable eight-wide board fill at `+2`/`+0x14` (value 7,
never `+0xC`). The save serializer maps `0x51BE50..0x53AFE0`, which excludes the record, and no
DMA or file-read destination is a static `0x51B…` address. **No shipped path writes `0x51BACC` or
`0x51BAC8`**, so no static event table can be joined to the 128 titles. Full listing:
[`tools/trace-event-record-report.txt`](tools/trace-event-record-report.txt).

`events.csv` keeps every event field blank with an explicit status column. Do not assign
a title to a course/season/tee from the Japanese image. `0x51BAC8`, the byte before the
index, is a separate numeric result field, not a substitute title index. The only proven
tournament mapping is the separate ten-row **stage configuration** table below; it is not
an event table and must not be copied into 128 event rows.

### 5. Ten-row stage configuration table

OFFMN `FUN_005816D0` reads `0x364E7C + n*0x14`; `n` is the one-based stage index
(stage 0 = table index 1 at `0x364E90`). The first three bytes are the course,
season and tee settings copied to `0x51BCD0`/`0x51BCD2`/`0x51BCD3`.
`tools/extract_stage_config.py` requires the 0x14-byte table to be byte-identical
in `tourcshot2.rdram`, `tourdown2.rdram` and `tourtee.rdram` and writes
`stage-config.csv`:

| Stage | Course setting | Season | Tee |
|---|---:|---:|---:|
| Rookie | 10 (Fujizakura C.C.) | 0 | 0 |
| Student | 1 (Aloha Beach Resort) | 1 | 0 |
| National Amateur | 8 (Silk Road Classic) | 2 | 0 |
| World Amateur | 2 (Western Valley C.C.) | 3 | 0 |
| Pro | 9 (Blue Lagoon C.C.) | 1 | 1 |
| Seeded Pro | 3 (Bagpipe Classic) | 2 | 1 |
| National Champion | 7 (Wild Green C.C.) | 0 | 1 |
| Major | 4 (United Forest G.C.) | 1 | 1 |
| World Star | 6 (Day Dream G.C.) | 3 | 1 |
| King | no explicit row (`0x364F44` is table-end/sentinel) | — | — |

The course names are projected from `01-courses/courses.csv` using the same zero-based
course-setting index (`0` = Mt. Sakura). The table is **stage-level**, not event-level.
This is why it cannot be used to fill the 128 `PVMNT` rows.

### 6. `GE/CUP` is the hole-cup model set, not tournament trophies

`GE/CUP` has 54 files:

- courses 1–13: four files each (`CUPnn0`–`CUPnn3`)
- course 14: `CUP140` only
- course 15: `CUP150` only

Each file contains `data\ge\cup\crsN\{sp|su|au|wi}\cup.mdl`
(e.g. `CUP010` → `crs1/sp`, `CUP011` → `crs1/su`, `CUP012` → `crs1/au`,
`CUP013` → `crs1/wi`). These are the per-course, per-season **hole cup**
models used on the green, not tournament trophies. The result-screen trophy is
a different asset: GAME `0x6CAC10` `data/result/cup.MDL`, plus
`data/result/cursor.MDL`, `result/banner/p%d.xb`, `result/item/%03d.xb`,
`data/result/rank_%02d.tm2`, and `data/result/HyoushouChip*.tm2`.

### 7. Stage-down password

The Options password table at OFFMN `0x5BF4C0` contains one type-6 record:

```
password XKWGFZ  table 0x005BF7E0  seed 0x7A9D  type 6  arg 0
category: tourney stage down
message:  The Tourney Stage was downed.  (MENU 0x55EB60, table index 150)
```

The password generator and effect switch are the existing
`Easter Eggs/tools/dump_passwords.py` (`OFFMN FUN_0058EE00` /
`FUN_0058F090`). This is a **lower-the-stage** effect; it is not an unlock of a
specific stage and its exact effect on the stage index is `Unresolved`.

### 8. Save-progress fields

The tournament-relevant shared fields are in guest memory:

| Field | Meaning | Evidence |
|---|---|---|
| `0x51BE9C` | current Tourney Stage index (0–9) | rank table access in `FUN_0066a1e0`; MENU profile copy |
| `0x51BACC` | current event-title index (0–127) | `FUN_00662190` / boot title loader |
| `0x51BCD0` | course setting (0–12) | `FUN_00559400` round setup; 1P dump = 0 |
| `0x51BCD1` | setting 1 (tee/other) | not yet named |
| `0x51BCD2` | season setting (0–3) | `FUN_00559400` and 3P dump = 3 |
| `0x51BCD3` | setting 3 | not yet named |
| `0x51BCD4` | setting 4 (wind/handicap?) | not yet named |
| `0x51BCE1` | hole count (18) | 1P dump = 18 |
| `0x51BC93` | player count in the current round | 1P dump = 1; 3P board = 3 |

The memory-card side (`save1`–`save5`, 127,380 bytes each in the seeded
`BASCUS-97401` card) is owned by `11-save`; this folder does not duplicate its
offset map. The tournament fields above are the guest-side fields that a save
map must cover.

## Inferred, not confirmed

- Each stage is reached by passing the Stage Trial **named after that stage**,
  available at the previous stage. This follows the `+1` accessor pattern and
  the three message cases, but the case-byte trigger was not traced.
- The Tournament field is 1 human + CPU opponents; `cRam0051bc93` is 1 in the
  1P dump and 3 in the 3P board. The exact Tournament field size per event is
  not captured.
- Rewards are points, shop/item unlocks, character/caddie loyalty, course
  acquisition, course variants (mirrored/back tee/Advanced), and stage
  promotion. The per-stage/per-event reward table was not found; the generic
  paths are documented in `rewards.md`.
- `0x51BC91 == 6` is the Tournament mode because `FUN_00662190` and boot
  `FUN_0016EDD0` gate the `PVMNT` title load on 6. The full mode-value table is
  owned by `07-modes-flow`.

## Unresolved gaps (with next static action)

1. **No Tournament-mode capture.** All existing `tour-shot2` dumps are mode 2
   or mode 0. A later live wave must reach `0x51BC91=6`; this inventory cannot
   claim the earlier swing baseline was Tournament.
2. **128-event → course/season/tee/stage mapping.** The writer question is closed:
   no shipped path writes `0x51BACC`, including bulk copies, save-card loads and DMA.
   The record only receives two `memset(...,0,0x58)` clears and one unreachable
   board-fill pair at `+2`/`+0x14`. No static action remains; the mapping would need
   a non-code source. Do not infer an event table from the stage table.
3. **Per-event field composition and rewards.** `FUN_00662190` has prize-item
   count/list pointers (`0x6D1C8C`, `0x6D1C90`) and result participant loops;
   the per-event values were not captured.
4. **Exact tournament eligibility predicate.** The character/course criteria
   strings exist; the predicate behind the “cannot be used” check is untraced.
5. **Japanese title text.** 128 TM2 title images are confirmed; OCR/text-table
   mapping is not done.
6. **`0x51BCD1/3/4` names.** Course and season are strong; the other three
   settings need a named consumer.

## Evidence index

| Finding | Source |
|---|---|
| 10 stage names | SYSTEM `0x32BD90` table, strings `0x3657E8`–`0x365870` |
| Current stage | `0x51BE9C`; MENU `FUN_0054F4F0`/`FUN_0054F500` |
| Tournament description | MENU `0x554E48[0]`, string `0x556C20` |
| Entry criteria strings | MENU `0x55AA91`, `0x55C231`, `0x55C251` |
| Stage Trial / result cases | GAME `FUN_0066a1e0`, strings `0x6CB0B8`–`0x6CB2B8` |
| 128 title assets | `GAME/PVMNT000..127.XB`; format strings `0x6CAE10`, `0x6CAE30` |
| Title loader | GAME `FUN_00662190`; boot `FUN_0016EDD0` (mode 6 guard) |
| Event index | `0x51BACC` (readers only; no store in any of the eight shipped images after the bulk-copy/DMA trace; default 0 in dumps) |
| Stage config table | RDRAM `0x364E7C + n*0x14`; OFFMN `FUN_005816D0`; `stage-config.csv` |
| Result trophy/prizes | GAME `0x6CAC10`, `0x6CAD10`, `0x6CAD90`, `0x6CADF0` |
| Stage-down password | OFFMN table `0x5BF4C0` record `0x5BF7E0`; MENU `0x55EB60` |
| Cup assets | `GE/CUP/CUP*.XB`; entries `data\ge\cup\crsN\{sp,su,au,wi}\cup.mdl` |
| Dump mode proof | `tourcshot2.rdram`/`tourdown2.rdram` `0x51BC91=2`; `tourtee.rdram` `=0` |

## Files

- `tournaments.csv` — 10 Tourney Stages with entry/reward/field fields and evidence.
- `events.csv` — 128 `PVMNT` title assets; every mapping is explicitly Unresolved.
- `stage-config.csv` — ten stage records, course/season/tee fields only.
- `event-index.md` — the `0x51BACC` read/store trace and the exact remaining writer gap.
- `event-index-access.csv` — machine-readable read/write trace across all six images.
- `dump-states.csv` — the three saved dumps' mode/event/stage/settings.
- `result-messages.csv` — 12 result/unlock cases.
- `cup-assets.csv` — 54 per-course hole-cup model assets.
- `stage-password.csv` — the one type-6 stage-down password.
- `rewards.md` — reward/unlock inventory and result-screen paths.
- `tools/inventory.py` — reproduces the tournament CSVs from the extracted tree and dumps.
- `tools/scan_event_index.py` — reproduces the MIPS64 access trace.
- `tools/trace_event_record.py` — the eight-image writer/bulk-copy/DMA trace; writes
  `tools/trace-event-record-report.txt`.
- `tools/extract_stage_config.py` — validates the dump table hash and writes `stage-config.csv`.

## Gaps owned

GAP-ENC-03 (P1), GAP-M2-01 (P0), GAP-PROG-02 (P1), GAP-TOUR-01 (P0), GAP-TOUR-02 (P1), GAP-TOUR-03 (P2) - register: `../00-index/gaps.md`.
