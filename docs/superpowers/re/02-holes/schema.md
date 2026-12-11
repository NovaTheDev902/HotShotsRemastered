# Hole data schema

Scope: static extraction from the locally supplied NTSC disc tree. No game run, no
emulator, no screenshot. Addresses are guest virtual addresses; overlay loads are SYSTEM
`0x22CC80`, MENU/GAME/MOVIE `0x53CD80`, OFFMN/ONMN `0x55FB80`.

## Files and naming

- `Full Disassembly/01-iso-extraction/CRS/SSN<season>/HOL<cc><hh>.XB`
  - `cc` = course ID `01`-`15`.
  - `hh` = hole slot `00`-`18`.
  - `hh = 00` is hole 1 (confirmed by the M1 HUD at `HOL0100`, PAR4 404y).
  - Courses `01`-`12` have slots `00`-`18`: 18 regular holes plus a real 19th
    `HOL<cc>18.XB` asset. The 19th asset has its own HMP, envir, plant and GRD data
    (e.g. course 01 slot 18 is 400 m -> 438 y). It is **excluded from the round**:
    `0x513370` gives 18/9 holes and `FUN_0055B4A0` iterates 1..`0x51BCE1`, never 19/10.
    Its separate-mode role is still **Unresolved** (`GAP-HOLE-04`).
  - Courses `13`-`15` have slots `00`-`09`: 10 holes each. Course 13 exists in all four
    seasons; courses 14 and 15 exist only in `SSN0`.
- `CRS/SSN<season>/GRD<cc><hh>.XB` — the visual terrain mesh for the same slot. It contains
  the plant entry list plus one `.MDL` and its `.MTL`/`.MTI`; it is not a second height table.
- `CRS/CMN<cc>.XB` — course-level resources. Entry 0 is `envir_c<cc>.dat` (lighting/weather),
  not the per-hole table. `entry_c<cc>.txt`, common marker models, flag/cart models and course
  sound/image entries follow.
- `CRS/SSN<season>/CMN<cc>.XB` — season-specific clouds and a message image.

Counts produced by `tools/extract_holes.py`:

| | SSN0 | SSN1 | SSN2 | SSN3 | total |
|---|---:|---:|---:|---:|---:|
| present `HOL` files | 258 | 238 | 238 | 238 | **972** |
| possible rows (15 x 19) | 285 | 285 | 285 | 285 | 1140 |
| valid HMP | 258 | 238 | 238 | 238 | **972** |
| valid per-hole envir | 258 | 238 | 238 | 238 | **972** |
| parsed plant | 258 | 238 | 238 | 238 | **972** |

The 168 absent rows are the 9 nonexistent holes of courses 13-15 in SSN0 and the
11-19 holes / absent 14-15 courses in SSN1-3; `holes.csv` keeps them with `present=0`
so the row count is one per possible course/season/hole. The 972 present rows are 918
regular holes with a confirmed par plus 54 present extra-slot rows (60 possible) without one.

## XB container

All of these files are XB containers, already reverse-engineered in
`Easter Eggs/FINDINGS.md` and `Easter Eggs/tools/xb_extract.py`:

- header `u16 'xe'`, `u16 version`, `u32 entry count`, then
  `{u32 decoded_size; u32 codec<<28 | offset/4}` records and an LZ name table;
- codecs 3 stored, 2 LZ, 1 Huffman, 0 Huffman-then-LZ;
- `xb.parse(data)` and `xb.read_entry(data, entry)` are the reference implementation.

This report does not re-derive the container; it uses the existing decoder.

## HMP — height/material grid

`HOL<cc><hh>.XB` entry `..\database\course<cc>\hole\<name>_h<hh>.HMP`.

Confirmed layout (all 972 present files satisfy the size equation exactly):

| Offset | Type | Meaning | Confidence |
|---:|---|---|---|
| `0x00` | `f32` | grid minimum X (world/document space) | Confirmed field; X axis confirmed by query |
| `0x04` | `f32` | grid minimum Z | Confirmed field; Z axis confirmed by query |
| `0x08` | `u32` | width in cells | Confirmed |
| `0x0C` | `u32` | height in rows | Confirmed |
| `0x10` | `f32[width*height]` | height per cell, row-major | Confirmed layout and query semantic |
| `0x10 + 4*N` | `u8[width*height]` | material/surface attribute byte, row-major | Confirmed layout; semantic mapping **Partial** |
| end | 0-15 bytes | zero padding to a 16-byte boundary | Confirmed |

Where `N = width * height`, the exact file size is:

`16 + 4*N + N + ((-(16 + 5*N)) % 16)`

Examples:

| file | size | width | height | expected | pad |
|---|---:|---:|---:|---:|---:|
| `HOL0100` | 268,592 | 209 | 257 | 268,581 | 11 |
| `HOL0101` | 426,016 | 213 | 400 | 426,016 | 0 |
| `HOL0200` | 283,120 | 233 | 243 | 283,120 | 0 |

The first cells are zero (outside the hole); hole 1 has 38,909 nonzero heights of 53,713,
height range -9.98..6.73. The height values are floats (a known 4.0 run starts at cell
offset `0x10`); the material bytes follow the entire height grid.

### Parser and world transform — confirmed

The parser is GAME `FUN_0053ED40` (`0x53ED40`), called by `FUN_00575500` (`0x575500`).
`FUN_00575500` builds the `.HMP` path from the current course/hole name and chooses the
cell size: `1.3` m (`0x3FA66666`) for courses 1–13, or `0.5` m (`0x3F000000`) when
`FUN_0056FD90(course)` reads a non-zero byte at `course*2 + 0x513371`. The four saved
dumps agree on variants `(18,0)` for courses 1–13 and `(9,1)/(9,2)` for 14/15, so
the 0.5 m path is **Confirmed** for the mini-golf courses. The builder stores the
loaded or raycast grid at object `+0x1C` and exposes:

| Object offset | Meaning |
|---:|---|
| `+0x18` | `1.0 / cell_size`; query scale |
| `+0x1C` | grid header pointer: `f32 minX`, `f32 minZ`, `u32 width`, `u32 height` |
| `+0x20` | `f32[width*height]` height array |
| `+0x24` | `u8[width*height]` material array |

Consumers:

- `FUN_0053F210` (`0x53F210`) returns only the bilinear height.
- `FUN_0053F5D0` (`0x53F5D0`) returns bilinear height **and** nearest material.
- `FUN_0053F400` (`0x53F400`) returns only the nearest material.

Both use `col=(X-minX)/cell`, `row=(Z-minZ)/cell`, and index `col*height + row`; the
height sample is bilinear, the material sample is nearest-cell. Therefore the world
mapping is:

`X = minX + col * cell`, `Z = minZ + row * cell`

with `cell = 1.3` for courses 1–13 and `0.5` for courses 14–15. This is
**Confirmed** in code and by the saved `0x513370` tables. It is also cross-checked by
the plant target markers: 4,682 of 5,353 green-material markers sample within 0.05 m
of their stored Y on the bilinear height field (`world-transform.json`). Example:
`HOL0100` target `(-8.3552, 2.9114, -155.9327)` maps to col 117, row 60 and the HMP
returns `2.91145`; the marker Y is `2.9114`.

### Material byte

The material byte is an exact attribute code, not a small human-readable enum and not
proven to be a bitmask. Observed values include `0, 1, 2, 4, 5, 11, 12, 13, 21, 22, 23,
25, 27, 46, 48`; the lie selector compares exact values, so the old bit counts are
descriptive only. Course 1 hole 1:

`2:34177; 0:14765; 27:3072; 12:579; 1:534; 4:405; 11:82; 5:71`

The bit-pattern counts remain in `holes.csv` as a raw fingerprint:

`bit0:3787; bit1:37331; bit2:1083; bit3:3733; bit4:3100; bit5:0; bit6:0; bit7:0`.

### Material byte to surface/lie

The byte is a face/ground attribute, not a compact enum. The lie-result selector is
GAME `FUN_00557510` (`0x557510`); its warning string calls the input `FACE_ATTR %d`.
The raw mapping is **Confirmed** for the values below, but the human surface names are
still **Inferred**:

| HMP byte | `FUN_00557510` result | Inferred surface | Evidence |
|---:|---|---|---|
| `0x00` | `0x14` | void/outside | zero height outside the playable footprint |
| `0x01` | `0x03..0x06` | tee/start/path | compact start cluster at course 01 hole 01 |
| `0x02` | `0x08..0x0b` | rough | dominant playable surface |
| `0x04` | `0x02` | green | all five hole-01 pin candidates sit on it and match height |
| `0x05` | `0x0c..0x0e` | unresolved | small cluster by the green; bunker/water/fringe unknown |
| `0x0b` | `0x01` | unresolved | small green-side cluster; bunker/collar unknown |
| `0x0c` | `0x12` | unresolved | long narrow through-hole strip; cart/OB/water unknown |
| `0x1b` | `0x1a` | fairway | long playable corridor and most aim-target markers |

`surface-map.csv` carries the full-grid cell counts and the target-marker evidence.
The 16 material bytes observed in the corpus now all have raw `FUN_00557510` results:
`0x0d -> 0x10..0x11`, `0x15 -> 0x14`, `0x16 -> 0x15`, `0x17 -> 0x16`, `0x18 -> 0x17`,
`0x19 -> 0x18`, `0x1a -> 0x19`, `0x1c -> 0x1c`, `0x1d -> 0x1d`, `0x1f -> 0x1e`,
`0x20 -> 0x1f`, `0x21 -> 0x20`, `0x22 -> 0x21`, `0x2b -> 0x07`, `0x2e -> 0x1b`,
`0x2f -> 0x22`, `0x30 -> 0x23`. This does not name the surfaces: codes 5/11/12 and
the high result codes still need a string or render/action consumer before they can be
called bunker/water/fringe/OB. Do not turn the inferred labels into a hard enum.

## Per-hole envir — `envir_c<cc>_h<hh>.dat`

Inside each `HOL` file, entry `..\database\plant\envir_c<cc>_h<hh>.dat`, exactly
`0xD0` = 208 bytes.

| Offset | Type | Meaning | Confidence |
|---:|---|---|---|
| `0x00` | `u32` | magic `0x14A` | Confirmed (loader checks it) |
| `0x04` | 3 x `u32` | zero | Confirmed |
| `0x10 + 16*i` | 4 x `f32` | record `i` (i=0..3) | Confirmed layout; semantics partly inferred |
| `0x50` | 4 bytes | `100,100,100,100` on hole 1; varies by hole | **Unresolved** |
| `0x54` | 4 bytes | `99,40,40,40` on hole 1; varies | **Unresolved** |
| `0x58` | `f32` | `111.717` on hole 1; varies | **Unresolved** |
| `0x5C`-`0x6F` | bytes | zero in the sampled holes | **Unresolved** |
| `0x70`-`0xCF` | 24 x `i32` | negative flags/offsets; varies by hole | **Unresolved** |

Loader evidence: GAME `FUN_00542f10` (`0x542F10`) calls `FUN_005452f0`, reads the file,
checks `0x14A` and `0xD0`, copies it to object `+0xC10`, and then copies `+0xC20`/`+0xC2C`
into `+0xC30`/`+0xC3C`, `+0xC40`/`+0xC4C`, `+0xC50`/`+0xC5C`. That proves four 16-byte
records and that record 0's first and fourth floats are used as a pair.

The **fourth float of record 0 is the hole length in metres**:

- `HOL0100` record 0 = `(334, 305, 155, 369)`.
- The game's HUD conversion in GAME `FUN_00613230` (`0x613230`, around line 102) is
  `(int)(fRam0053b058 * 1.0936 + 0.99999)`.
- `369 * 1.0936 + 0.99999 = 404.538` -> `404`, exactly the M1 HUD's `404y` for the first
  hole (PAR4). This is a **Confirmed** cross-check.

For all 972 rows, `holes.csv` stores `envir_length_m` and `yardage_yards` computed with
that formula. The same value appears in all four records of a hole (e.g. hole 1 has 369
in all four); that is consistent with four player/tee records sharing one hole length.
Rows other than Mt. Sakura hole 1 are **Inferred**, because only one HUD value was
available to cross-check.

The first three floats of each record are candidate tee/start values, but they cannot be
the local HMP/plant world coordinates without an unknown transform: hole 01 record 0 is
`(334, 305, 155)` while its HMP spans X `-161.1..109.3` and Z `-234.1..98.7` at 1.3 m.
`holes.csv` labels them `envir_record0..3` and does not claim they are x/y/z; the axis
order is **Unresolved**. The 4th record is all zero on some holes (e.g. hole 5), so
`envir_length_candidates` lists only nonzero values and the first one is used.

Separately, the envir tail at `+0x60/+0x64/+0x68` is copied to object `+0xC70/+0xC74/
+0xC78`. GAME `FUN_00541260:433-449` adds those to per-hole course fields, clamps them,
and tests a modulo-360 result, which is **Inferred** as wind/environment data. No reader
of the first three floats was found; they stay **Unresolved**, not tee coordinates.

## Course-level envir — `envir_c<cc>.dat`

`CRS/CMN<cc>.XB` entry 0, exactly `0x550` = 1360 bytes, magic `0x14A`. This is
**lighting/weather**, not the hole-length table. GAME `FUN_00542310` (`0x542310`)
checks `0x14A` and `0x550` and copies it into object `+0x6C0`.

- Four 48-byte presets at `0x10`, `0x40`, `0x70`, `0xA0`: a `u32` id followed by three
  floats (e.g. course 01: `16, 1.0472, 2.2689, -0.2269`), then zeros. The loader's
  defaults are id `15`, `0.523`, `2.967`, `0.0`, and RGB `255`, scale `1.0`, fog far
  `600.0`; the file overrides them.
- `0xD0` onward holds lighting/colour entries, and `0x2A8` onward holds four 96-byte
  lighting/fog records. Course 01's records contain RGB/alpha `244.8, 204.0, 229.5,
  239.7` and fog near/far `20.0, 500.0`, `56.0, 380.0`, `100.0, 404.0`, `10.0, 300.0`.
- **The `404.0` at `0x38C` is fog far, not the first-hole yardage.** The hole yardage
  comes from the per-hole envir above. This is the trap the `holes.csv` generator avoids.

## Plant — object placement records

Each `HOL` file also carries `..\database\plant\plant_c<cc>_h<hh>_0.dat` and
`entry_c<cc>.txt`. The record format is already documented in `Easter Eggs/FINDINGS.md`
and `Easter Eggs/tools/plant_dump.py`:

- 64-byte record: `u16 id`, `s8 category-0x11`, `u8 sub`, `f32 x,y,z`, 9 more floats,
  `u32 flags`, category-specific tail;
- categories `0x11` tree, `0x12` prop, `0x13` structure, `0x14` billboard, `0x15` gallery,
  `0x16` dmy, `0x17` creature; markers 7/8/14 target, 9/12 direct, 10/11 drop, 13 kart,
  15 obpile, 16 undulation;
- loader evidence: GAME `FUN_00544480` (`0x544480`) and `FUN_00545950` (`0x545950`).

`holes.csv` stores the total record count and the category histogram per hole. Every
category-7 `marker:target` record is sampled against the HMP. The game's selectable cup
positions are the **first five category-7 records in encounter order**, not every green
marker: 4,770 rows across all 972 present holes (945 holes have five; 27 have 1/2/4).
The 5,353 material-4 markers are a wider green-aim set. `pin-candidates.csv` carries
`cup_index` 0–4, X/Y/Z, nearest material, bilinear height and height error.

The selector is **Confirmed**: GAME `FUN_0055B4A0` (`0x55B4A0`) seeds an LCG from
`0x51BCD8`, advances `seed = seed * 0x343FD + 0x269EC3` per hole, and stores
`((seed >> 16 & 0x7FFF) * 5) >> 15` in `0x6CDDF0[hole]`. `FUN_0055BB50` copies the
current hole's value to `0x6CDABC`; SYSTEM `FUN_002E9CD0` (`0x2E9CD0`) clamps it to
the category-7 count, selects the record, raycasts the ground at `+0x40/+0x44/+0x48`,
and writes `pinNode+0x110..0x11C`. The seed is randomized at round setup
(`FUN_00559400`) or restored from a save, so the selected index is random per round;
the five possible positions are static. The flag model `data/ge/flag/crs%d/pin.mdl` is
loaded by GAME `FUN_00541260` (`0x541260`) into a `Pin1` node. The debug HUD prints
`CUP: index+1` at `0x6BFC60`. Do not mark one candidate as the cup for every round.

## GRD — visual terrain

`GRD<cc><hh>.XB` contains four entries for hole 1:

`entry_c01.txt`, `hakone_h00.MDL`, `hakone_h00_s1000.mtl`, `hakone_h00_s1000.MTI`.

The 972 present holes each have one `.MDL` and one `.MTI`. This is the rendered terrain
mesh/texture, separate from the HMP collision/height grid. No par, cup or yardage field
was found in it; `holes.csv` records `grd_entries`, `grd_mdl`, `grd_mti` only.

## Par table — confirmed

GAME `FUN_002e9b70(0x53b040, course, slot)` returns
`&DAT_00513390 + course*0x98 + slot*8`. Each real slot is two little-endian `int32` values:
`+0` is the hole number, `+4` is the par. Slot 0 is a sentinel; the caller uses slots 1–18.
Slots are not stored in hole order (course 1 hole 1 is slot 8), so `par-table.csv` matches on
`+0`, not on the slot number. Rows 1–15 are courses 1–15; row 0 is the range/practice row and
is excluded.

`tools/extract_par_table.py` reads four pre-existing saved dumps (`tourtee.rdram`,
`tourcshot2.rdram`, `tourdown2.rdram`, `systematic-shot2-20261207/tee.rdram`), requires
all four 16-row tables to be byte-identical, rejects holes outside
1–18 / 1–9, and writes `par-table.csv`:

| course | holes | par total |
|---|---:|---:|
| 01–10 | 18 | 72 |
| 11–12 | 18 | 71 |
| 13–15 | 9 | 27 |

The unusual 71 for courses 11–12 is read from the table, not assumed. Cross-checks:
course 1 hole 1 = PAR4 (matches the M1 HUD) and course 1 total = 72. `holes.csv` projects the
243 course holes onto all seasonal copies that exist (SSN0–3 for courses 01–13, SSN0 for
14–15), giving 918 regular present rows. The 54 present extra-slot rows (60 possible
including absent rows) have no par entry and stay `Unresolved`.

## Handicap, cup and surface mapping — explicit gaps

- **Handicap.** No per-hole handicap table found; `handicap_status=Unresolved`.
- **Cup.** The first five category-7 records are indices 0–4; `FUN_0055B4A0` generates
  the index from the round RNG, `FUN_0055BB50` copies it, and SYSTEM `FUN_002E9CD0`
  writes the pin transform. `cup_status=Confirmed` for the selector and candidate set;
  the selected index is intentionally random per round, not a missing code path.
  27 holes have fewer than five records because their category-7 array is shorter;
  the selector clamps to the last available record.
- **Tee.** Four envir records per hole are real; the fourth float is length. The first
  three floats remain candidate positions because no consumer/axis transform is proven.
  `envir-records.csv` preserves all four records; `tee_status=Candidate`.
- **Surface/hazard/water/green/OB.** Codes 1, 2, 4 and 27 have inferred labels; 4 is
  green and 27 is fairway with strong marker evidence. Codes 5, 11 and 12 remain
  unresolved. The raw byte-to-lie result mapping is confirmed in `FUN_00557510`.
  `hazard_status=Partial`.
- **HMP world transform.** Resolved for both cells: 1.3 m for courses 1–13 and 0.5 m
  for courses 14–15, from `FUN_0053ED40`/`FUN_0053F5D0`, `FUN_0056FD90`, and the
  identical `0x513370` tables in the four saved dumps.

## Reproduce

```bash
cd docs/superpowers/re/02-holes
py -3 tools/extract_par_table.py
py -3 tools/extract_holes.py
py -3 tools/extract_surfaces.py
py -3 tools/check_surfaces.py
py -3 tools/summarize_courses.py
```

Outputs: `par-table.csv` (243 rows), `holes.csv` (1140 possible rows, 972 present),
`pin-candidates.csv` (4,770 rows), `surface-map.csv`, `envir-records.csv` (3,888 rows),
`world-transform.json`, `presence.csv`, `summary.json`, `course-summary.csv`. The extractors read only
`Full Disassembly/01-iso-extraction`, the saved dumps under `port/work/clean`, and
`Easter Eggs/tools`; they do not run the game or write into the extracted tree.
