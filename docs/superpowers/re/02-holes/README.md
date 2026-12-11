# 02 — Hole data inventory

Static extraction of every `HOL`/`GRD` hole asset on the local NTSC disc. **No game was
run**; no emulator, replay, screenshot or input schedule was used. Outputs are derived
CSV/JSON only; the extracted `*.HMP`/`*.dat` blobs used while probing were deleted. The
par table is a read of pre-existing saved RDRAM dumps, not a new live capture.

## Result

| Item | Count |
|---|---:|
| Courses in `CRS` | 15 |
| Seasons in `CRS/SSN*` | 4 |
| Possible course/season/hole rows | 1140 |
| Present `HOL` files (and valid HMP/envir/plant/GRD) | **972** |
| Absent rows kept with `present=0` | 168 |
| HMP layouts that satisfy the size equation | 972 / 972 |
| HMP loader/query + 1.3 m / 0.5 m transforms | **Confirmed** |
| Cup candidates (first five category-7 targets) | **4,770 across 972 present rows** |
| Green target markers (all category-7 on material 4) | **5,353** |
| Per-hole par rows in the derived table | **243 / 243** |
| Per-hole envir files with magic `0x14A` and size `0xD0` | 972 / 972 |
| Plant files parsed (64-byte records) | 972 / 972 |
| GRD files parsed (one `.MDL` + one `.MTI`) | 972 / 972 |

Per season: `SSN0` 258 present, `SSN1-3` 238 each. Courses 1-12 have **19** hole slots
each (18 regular + one real extra `HOL<cc>18` asset); courses 13-15 have **10** slots each
(9 regular + one real extra `HOL<cc>09` asset). Courses 14 and 15 exist only in `SSN0`;
course 13 exists in all four seasons. Of the 972 present rows, **918 regular rows have a
confirmed par** and the 54 present extra-slot rows (60 possible) have no par entry.

### Course shape (season 0)

| course | slots | regular-hole yards | par | extra hole | min | max |
|---:|---:|---:|---:|---:|---:|---:|
| 01 | 19 | 7296 | 72 | 438 | 334 | 493 |
| 02 | 19 | 8481 | 72 | 514 | 405 | 597 |
| 03 | 19 | 7225 | 72 | 402 | 318 | 510 |
| 04 | 19 | 5694 | 72 | 257 | 257 | 405 |
| 05 | 19 | 7177 | 72 | 357 | 357 | 405 |
| 06 | 19 | 6673 | 72 | 410 | 195 | 524 |
| 07 | 19 | 6052 | 72 | 405 | 181 | 487 |
| 08 | 19 | 5947 | 72 | 333 | 238 | 405 |
| 09 | 19 | 5669 | 72 | 357 | 163 | 435 |
| 10 | 19 | 7951 | 72 | 440 | 340 | 536 |
| 11 | 19 | 9685 | 71 | 569 | 459 | 668 |
| 12 | 19 | 9017 | 71 | 406 | 406 | 607 |
| 13 | 10 | 3798 | 27 | 481 | 311 | 504 |
| 14 | 10 | 3354 | 27 | 364 | 302 | 583 |
| 15 | 10 | 3378 | 27 | 365 | 226 | 629 |

The totals use the inferred per-hole yardage; the only confirmed HUD cross-check is
course 01 hole 1. The par totals are confirmed from the saved RDRAM table below. The final
slot (`HOL<cc>18` for 1–12, `HOL<cc>09` for 13–15) is `hole_kind=extra`; its game role is
inferred, not traced, and it has no par entry. Courses 13-15 being short 9-hole courses
(plus an extra asset) is consistent with their reduced `HOL`/`GLY` sets, not a confirmed
mode label.

## What is confirmed

- **HOL containers**: each `HOL<cc><hh>.XB` carries the HMP, the plant `.dat`/entry text,
  the visual model/MTL/MTI entries and the per-hole `envir_c<cc>_h<hh>.dat`.
- **HMP layout**: 16-byte header (`f32 minX`, `f32 minZ`, `u32 width`, `u32 height`),
  then `w*h` `f32` heights, then `w*h` material bytes, then 0-15 bytes of 16-byte
  padding. The size equation holds for all 972 files: `16 + 5*N + ((-(16+5*N))%16)`.
  Examples: hole 1 `209*257` + 11 pad = 268,592 bytes; hole 2 `213*400` + 0 pad =
  426,016 bytes.
- **HMP consumer and world transform**: GAME `FUN_00575500` (`0x575500`) builds the
  `.HMP` path and calls grid builder   `FUN_0053ED40` (`0x53ED40`) with a **1.3 m** cell
  for courses 1–13, or **0.5 m** for courses 14–15 when `FUN_0056FD90(course)` reads
  the non-zero variant byte at `0x513371`. The builder
  stores `{f32 minX, f32 minZ, u32 width, u32 height}` at `+0x1c`, `1.0/cell` at
  `+0x18`, the height array at `+0x20`, and the material array at `+0x24`. Query
  `FUN_0053F5D0` (`0x53F5D0`) computes `col=(X-minX)/cell`, `row=(Z-minZ)/cell`,
  indexes `col*height + row` (row-major in Z), bilinearly samples height, and returns
  the nearest material byte. This is **Confirmed** in code and cross-checked against
  thousands of plant marker heights.
- **Cup candidates and selector — confirmed**: the game keeps category-7
  `marker:target` records in encounter order. GAME `FUN_0055B4A0` (`0x55B4A0`) fills
  `0x6CDDF0[hole]` with one value in **0..4** from an LCG seeded by `0x51BCD8`:
  `seed = seed * 0x343FD + 0x269EC3`, `index = ((seed >> 16 & 0x7FFF) * 5) >> 15`.
  `FUN_0055BB50` copies the current hole's value to `0x6CDABC`; SYSTEM
  `FUN_002E9CD0` (`0x2E9CD0`) clamps it to the category-7 count and writes the pin
  transform at `pinNode+0x110..0x11C` after a ground raycast at the record's
  `+0x40/+0x44/+0x48` position. The first five targets are therefore the five cup
  positions, indexed 0..4; `pin-candidates.csv` now carries those 4,770 rows across
  all 972 present holes (945 holes have five, 27 have 1/2/4). A **selected cup index
  is random per round**, so a static file must not claim one fixed cup. The flag model
  `data/ge/flag/crs%d/pin.mdl` is loaded by GAME `FUN_00541260` (`0x541260`). The
  earlier 5,346-row material-4 set was a superset: it included extra green aim
  markers beyond the five selectable indices.
- **Per-hole envir**: 208 bytes, magic `0x14A`, four 16-byte records at `0x10`, `0x20`,
  `0x30`, `0x40`. GAME `FUN_00542f10` checks the magic/size and uses record 0's first
  and fourth floats. The fourth float is the hole length in metres.
- **Per-hole par**: four saved dumps (`tourtee`, `tourcshot2`, `tourdown2`,
  `systematic-shot2-20261207/tee`) at `0x513390` hold a **16-row table (row 0 plus 15
  course rows) of 19 slots**, stride `0x98`. Slot 0 is a sentinel; slots 1–18 are
  `{int32 hole_number at +0, int32 par at +4}`. Slots are not stored in hole order
  (course 1 hole 1 is slot 8); consumers must match on `+0`. Real rows use hole numbers
  1–18 for courses 1–12 and 1–9 for courses 13–15. The four dumps are identical across the whole
  16-row table. This is the table returned by GAME `FUN_002e9b70(0x53b040, course, slot)`
  and consumed at `+4` by `FUN_00587f10`/`FUN_00613230`. Cross-check: course 1 hole 1 is
  PAR4, matching the M1 HUD; course 1 sums to 72; courses 13–15 sum to 27.
- **Hole 1 yardage**: `envir` 369 m -> `int(369*1.0936+0.99999)` = **404**, exactly the
  M1 HUD's `404y`. The conversion is the game's own expression in GAME `FUN_00613230`.
  This holds for all four seasons of hole 1.
- **Plant records**: 64-byte records, categories 0x11 tree, 0x12 prop, 0x13 structure,
  0x14 billboard, 0x15 gallery, 0x16 dmy, 0x17 creature, plus target/direct/drop/kart/
  obpile/undulation markers. The counts per hole are in `holes.csv`.
- **GRD**: visual terrain archive with one `.MDL` and one `.MTI` per hole; it is separate
  from the HMP height/material grid and carries no par/cup data.
- **Season geometry**: for courses 1-12, the HMP dimensions, height range, material
  histogram, envir records, length and plant record/category counts are identical in
  SSN0-3. The XB archives still carry season-specific models/backgrounds; the hole
  geometry/plant data is shared.

## What is inferred (not confirmed)

- **Yardage for every hole except course 01 hole 1.** The per-hole envir fourth float
  and the game's `*1.0936 + 0.99999` conversion are confirmed by the one HUD value;
  applying the same field to 968 other present rows is a format inference. `yardage_confidence`
  is `Confirmed` only for hole 1, `Inferred` everywhere else.
- **The four envir records are candidate tee/player records.** The loader proves four
  records and uses record 0; the first three floats are outside the local HMP/plant
  coordinate ranges (hole 01 record 0 is `(334,305,155)`), so an unknown transform or
  another coordinate space is required. `tee_status` says Candidate.
- **Material labels**: HMP code 4 is green (all course 01 hole 01 pin markers sit on
  it and their sampled heights match); code 27 is fairway (target markers and a long
  playable corridor); code 2 is rough (dominant surface); code 1 is the tee/start/path
  area. These labels are **Inferred**, not string-table names. The raw byte-to-lie-code
  mapping is independently **Confirmed** by GAME `FUN_00557510` (`0x557510`).
- **The 19th hole is an extra/bonus asset, excluded from the round.** The asset is real
  (HMP, envir, plant, GRD, length), but `0x513370` gives 18/9 round holes and
  `FUN_0055B4A0` iterates only 1..`0x51BCE1`; no mode writes 19/10. Its separate-mode
  role remains `GAP-HOLE-04`.

## What is unresolved (explicit gaps)

- **Par for the 54 present extra-slot rows.** The par table stores only the playable course
  holes; the extra asset has no par entry. Every regular present row (918 = 12 courses × 4
  seasons × 18 + 3 short slots: course 13 × 4 seasons × 9 + courses 14–15 × 9) is confirmed;
  the 54 present extra rows (60 possible including absent rows) remain blank with
  `par_confidence=Unresolved`. The table is per course, so every seasonal copy that exists
  (SSN0–3 for 01–13, SSN0 for 14–15) receives the same confirmed par.
- **Cup index per round.** The selector is confirmed, but `0x51BCD8` is seeded from
  the round RNG (`FUN_00559400`, `func_0x00121BC0`) or a save value, so which of the
  five candidate indices is used is **not statically fixed**. This is intentional
  randomness, not an unresolved code path. `pin-candidates.csv` lists all five
  possible indices per hole; the debug HUD prints `CUP: index+1` at `0x6BFC60`.
- **Handicap.** No static per-hole handicap table found; `handicap_status=Unresolved`.
- **Surface/hazard/water/green/OB names.** Code 4 (green), 27 (fairway), 2 (rough)
  and 1 (tee/start/path) are inferred from marker placement and geometry. Codes 5,
  11 and 12 remain unresolved (bunker vs water vs fringe/cart path). The byte-to-lie
  result mapping from `FUN_00557510` is in `surface-map.csv`; it is not a string table.
- **Envir world transform.** The first three floats of each envir record are still
  candidate coordinates; only the fourth float (hole length) and the four-record layout
  are proven. `envir-records.csv` preserves all four records without inventing axes.
- **Cell size for mini/extra geometry.** `FUN_00575500` selects 0.5 m when
  `FUN_0056FD90(course)` is true; the current static table at `0x513371` is zero-filled,
  so the runtime condition that sets the flag is still unproven.

## Cross-check

The known checkpoint is `port/work/clean/fps-cmsar-swing-attribution/frame.png`:
`1st Stroke`, PAR4, `404y`, club `1W`; after the scripted swing it shows `2nd Stroke`,
`366y`, `5W`. This workstream only uses the first frame's **PAR4 404y** to validate the
HUD-to-envir conversion. `HOL0100` gives 369 m -> 404 yd, and `FUN_00613230` uses exactly
`*1.0936 + 0.99999`; all four `HOL0100` season copies agree. The 2nd-stroke/366y value is
not used as a hole-definition check.

## Files

| File | Contents |
|---|---|
| `holes.csv` | 1140 rows (972 present) with course/season/hole, source, HMP dimensions/material, envir records/length/yards, plant counts, GRD counts, par/yardage confidence and explicit status columns |
| `pin-candidates.csv` | 4,770 selectable category-7 cup candidates (indices 0–4 per hole) with X/Y/Z, material, bilinear height, height error and source |
| `surface-map.csv` | full-grid material census and target-marker evidence; raw material byte, inferred label/confidence, `FUN_00557510` lie code |
| `envir-records.csv` | all 3,888 envir records (4 per present hole) with raw X/Y/Z, length and yards; axis order remains unresolved |
| `world-transform.json` | HMP loader/query addresses, per-course 1.3/0.5 m cells, cup selector, and the candidate-height cross-check |
| `par-table.csv` | 243 confirmed playable-hole par rows (12×18 + 3×9), with table row/slot and source |
| `presence.csv` | one row per possible course/season/hole with `present` and source |
| `course-summary.csv` | season-0 per-course slot count, regular-hole count/total, par count/total, extra-hole yardage, min/max |
| `summary.json` | counts by season/course, missing list, confirmed par/yardage rows |
| `tools/extract_par_table.py` | reads and cross-checks `0x513390`, writes `par-table.csv` |
| `tools/extract_holes.py` | scans `CRS/SSN*`, decodes HMP/envir/plant/GRD, applies the derived par table, writes the CSV/JSON |
| `tools/extract_surfaces.py` | derives `pin-candidates.csv`, `surface-map.csv`, `envir-records.csv` and `world-transform.json`; static only |
| `tools/check_surfaces.py` | validates 4,770 cup candidates, 3,888 envir records, the material labels and `holes.csv` statuses |
| `tools/xb_inspect.py` | lists/extracts XB entries for spot checks (no disc writes) |
| `tools/summarize_courses.py` | regenerates `course-summary.csv` from `holes.csv` |

## Reproduce

```bash
cd docs/superpowers/re/02-holes
py -3 tools/extract_par_table.py
py -3 tools/extract_holes.py
py -3 tools/extract_surfaces.py
py -3 tools/check_surfaces.py
py -3 tools/summarize_courses.py
```

The extractor reads `Full Disassembly/01-iso-extraction` and the existing
`Easter Eggs/tools/xb_extract.py` / `plant_dump.py`; it does not run the game and does not
write into the extracted tree. The temporary `hakone_h00.HMP` and `envir_*.dat` probes
were removed; only derived CSV/JSON/Markdown remain here.

## Gaps owned

GAP-HOLE-03 (P1), GAP-HOLE-04 (P2), GAP-HOLE-05 (P2) - register: `../00-index/gaps.md`.
