# Disc and container formats — row 15

**Status:** static catalogue, 2026-12-07. No game or replay was run. Every number below is
reproduced by `tools/build_catalog.py` from the extracted disc inventory and the existing XB
scan; `reconciliation.json` records the checks. Derived metadata only — no disc payload is
copied into the repository.

**Sources:** `Full Disassembly/01-iso-extraction/disc-inventory.json`,
`Easter Eggs/manifest.csv`, `Easter Eggs/xb_entries.csv`, `Easter Eggs/FINDINGS.md`, and the
decoder `Easter Eggs/tools/xb_extract.py`. Deep geometry/palette and audio/movie codecs are
owned by rows 02 (course/hole), 03–04 (models/characters), 13 (audio), 14 (movies), and 16
(overlays); this row supplies the shared container layer plus the MTL/MTI, 0x50-header,
sound-envelope, and MDL-envelope metadata parsers.

## 1. Counts and reconciliation

| Quantity | Value |
|---|---:|
| ISO inventory entries | 6,313 |
| — directories | 139 |
| — files | 6,174 |
| Files split into XB containers | 6,125 |
| Files split into non-XB files | 49 |
| Manifest rows (includes two generated JSON reports) | 6,176 |
| XB entries (decoded records) | 144,138 |
| XB encoded bytes | 2,300,637,090 |
| XB decoded bytes | 4,312,792,376 |
| Non-XB encoded bytes | 199,192,385 |
| Total encoded bytes (inventory = manifest) | 2,499,829,475 |
| Decoded / encoded XB ratio | 1.875× |

The manifest's 6,176 rows are the 6,174 actual files plus the two reports it wrote beside the
disc tree: `disc-inventory.json` (903,721 bytes) and `manifest.json` (1,005,430 bytes). They are
not disc files and are excluded from the 49 non-XB count. The 6,125 / 144,138 figures are exact:
the 6,125 manifest XB rows and the 6,125 distinct `xb_path` values in `xb_entries.csv` are the
same set; no inventory path is absent from the manifest and no manifest path is absent from the
inventory. There are no empty inventory directories. `containers.csv` has one row per container
and its per-file entry/decoded totals match the manifest for every file.

### Per-top-level directory

| Directory | Files | XB | Non-XB | Encoded bytes | XB entries | Decoded bytes |
|---|---:|---:|---:|---:|---:|---:|
| `CRS` | 2,388 | 2,388 | 0 | 1,716,211,071 | 117,003 | 3,352,422,910 |
| `PC` | 1,497 | 1,497 | 0 | 225,659,635 | 14,209 | 379,949,480 |
| `A` | 3 | 0 | 3 | 186,908,684 | 0 | 0 |
| `MENU` | 283 | 283 | 0 | 128,757,479 | 3,711 | 206,391,313 |
| `RESULT` | 279 | 279 | 0 | 99,859,503 | 2,504 | 183,621,500 |
| `CY` | 227 | 227 | 0 | 52,528,858 | 1,000 | 69,933,142 |
| `SND` | 984 | 984 | 0 | 41,094,078 | 1,986 | 48,794,941 |
| `KC` | 192 | 192 | 0 | 28,821,747 | 2,688 | 52,230,336 |
| `ZZBIN` | 6 | 0 | 6 | 4,416,256 | 0 | 0 |
| `.` (root files) | 3 | 0 | 3 | 3,359,193 | 0 | 0 |
| `FRES` | 7 | 0 | 7 | 3,054,576 | 0 | 0 |
| `MENU2` | 5 | 5 | 0 | 2,766,926 | 115 | 5,679,769 |
| `GE` | 55 | 55 | 0 | 1,612,366 | 269 | 2,647,105 |
| `MODULES` | 26 | 0 | 26 | 1,414,684 | 0 | 0 |
| `GLY` | 12 | 12 | 0 | 1,087,378 | 24 | 1,257,550 |
| `GAME` | 137 | 137 | 0 | 910,669 | 323 | 2,876,074 |
| `MENU3` | 8 | 8 | 0 | 691,671 | 45 | 5,600,956 |
| `INP` | 52 | 52 | 0 | 529,276 | 232 | 1,120,448 |
| `CMN` | 5 | 5 | 0 | 98,447 | 27 | 231,844 |
| `MODULES2` | 4 | 0 | 4 | 38,992 | 0 | 0 |
| `SOFTKB` | 1 | 1 | 0 | 7,986 | 2 | 35,008 |

`directories.csv` has all 140 direct/recursive rows, including the course-season split. The
largest subdirectories are the season trees: `CRS/SSN0` 558 files / 25,848 entries /
854,553,730 decoded bytes; `CRS/SSN1` 514 / 24,388 / 809,812,722; `CRS/SSN2` 514 / 24,432 /
809,471,502; `CRS/SSN3` 514 / 23,309 / 798,631,978. `CRS/GLY` holds 273 files / 18,621 entries.
`SND/PC_GAME` holds 840 files / 1,728 entries; `SND/BGM` 65 / 100; `SND/PC_HONOR` 48 / 96;
`SND/CA_HONOR` 30 / 60. `PC/PC00` alone has 58 files / 540 entries.

## 2. XB container layout

The format is reverse-engineered in `Easter Eggs/FINDINGS.md` and implemented in
`Easter Eggs/tools/xb_extract.py`. All offsets are little-endian.

| Offset | Size | Meaning |
|---:|---:|---|
| `0x00` | 2 | `u16` magic `'xe'` (`0x6578`) |
| `0x02` | 2 | `u16` version; observed `1` (the game never checks it) |
| `0x04` | 4 | `u32` entry count `N` |
| `0x08` | `8×N` | entry table: `u32 decoded_size`; `u32 (codec_type << 28) | (block_offset / 4)` |
| `0x08 + 8N` | variable | name-table block: `u32 out_size`, `u32 packed_size` (0 = stored), payload |
| entry block | variable | `u32 out_size`, `u32 packed_size` (0 = stored), payload (or codec chain) |

Entry block offset is the stored word offset multiplied by four. The name table decodes to
records of `{u8 name_len, u8 name_hash, name[name_len], 0}`. The hash is the SYSTEM name-lookup
hash: rotate-left-1 XOR each byte, masked to 8 bits (`name_hash()` in `xb_extract.py`).

### Codec types

| Type | Meaning | Entries | Decoded bytes | Containers using it |
|---:|---|---:|---:|---:|
| 0 | Huffman then LZ (compound) | 141,795 | 4,261,932,727 | 6,115 |
| 1 | Huffman | 1,174 | 49,272,720 | 89 |
| 2 | LZ | 1,167 | 1,577,137 | 98 |
| 3 | stored | 2 | 9,792 | 2 |

Type 0 is the normal case: the outer Huffman block decodes to a second block that is then LZ
decoded. Types 1–3 are direct Huffman, direct LZ, and stored. A container can use more than one
type; `containers.csv` records each file's `codec_types` and `codec_counts`.

LZ control byte `b` (from `xb_extract.py`):

- `b & 3 == 0`: copy `(b >> 2) + 1` literal bytes.
- `b & 1 != 0`: 16-bit `v = b | next<<8`; `length = ((v >> 1) & 7) + 3`, `distance = v >> 4`.
- `b & 3 == 2`: 24-bit `v`; `length = ((v >> 2) & 0x3FF) + 3`, `distance = v >> 12`.

Huffman is canonical and bit-reversed, looked up in a 10-bit (1,024-entry) table; a table entry
with length ≥ 11 is an escape (skip 10 bits, then read an 8-bit literal). The payload is
aligned to two bytes relative to the block start. `read_block()` implements the shared
`u32 out_size, u32 packed_size` wrapper and validates the decoded length against the entry
header.

## 3. Extractor contract

`Easter Eggs/tools/xb_extract.py` is the shared decoder used by the existing scan and by the
other inventory owners. It must be imported, not reimplemented, so every owner gets the same
codec behavior.

```
xb = import xb_extract
data = open(path, "rb").read()
if xb.is_xb(data):
    version, entries = xb.parse(data)       # entries: index, size, type, offset, name, hash
    blob = xb.read_entry(data, entries[i])  # validates len(blob) == entries[i]["size"]
```

CLI:

```
python xb_extract.py --list file.XB          # entry table, codec, offset, size, hash
python xb_extract.py file.XB out_dir         # extract every entry
```

Extraction writes `NNN_<safe_name>` per entry, with backslashes converted to directory
separators and unsafe characters replaced. It never modifies the disc tree. Entry names are
not guaranteed unique across a container; use the index. Codec 0 must be read through
`read_entry()` (it performs the two-stage Huffman→LZ decode); do not assume the first block is
the final payload. `scan_disc.py` uses the same module, decodes every entry in memory, and
validates it against the header size before writing `manifest.csv`/`xb_entries.csv`.

## 4. Decoded entry formats and signatures

The table gives the dominant first-16-byte signature or prefix per extension from
`extensions.csv`; the full top-five signature distribution, occurrence counts, and decoded-byte
totals are in that CSV. A signature is **not** a format proof: these are the observed prefixes
that the next parser should start from.

| Extension | Entries | Decoded bytes | Format | Dominant first-16 signature or prefix | Owner / next step |
|---|---:|---:|---|---|---|
| `.ani` | 6,550 | 132,790,000 | animation | `50000000010000000000000000000000` | 0x50 header/version; animation owner |
| `.bd` | 6,156 | 227,960,576 | sound data | `00000000000000000000000000000000` | paired with `.hd`; row 13 |
| `.bin` | 1 | 16,384 | raw binary | `00000000000000000000000000000000` | `data/common/ascii.bin`; inspect |
| `.bmp` | 18,736 | 115,127,664 | Windows BMP | `424d...` (`BM`) | BMP reader; row 15 assets; row 12 UI |
| `.cam` | 1,073 | 33,527,184 | camera path | `50000000020000000000000000000000` | 0x50 header/type 2 |
| `.dat` | 2,013 | 76,213,776 | plant/environment | `4a010000...` (0x14A envir) | 64-byte plant / 208-byte envir; row 02 |
| `.hd` | 6,156 | 7,088,848 | sound header | `...53536864` (`SShd` at +12) | paired with `.bd`; row 13 |
| `.hmp` | 972 | 389,929,152 | height map | `c01821c3...` (float minX) | 16-byte minX/minZ/w/h; row 02 |
| `.ico` | 2 | 170,036 | menu icon | `00000100...` | Windows ICO |
| `.mdl` | 28,226 | 1,820,864,656 | model | `dc000000...` | first word varies (0xDC/0x0C/0x00/0xFC…); shallow header only; body Unresolved |
| `.mor` | 14,624 | 9,702,704 | motion | `50000000080000000000000000000000` | 0x50 header/version |
| `.mta` | 338 | 118,784 | motion/animation table | `50000000010000000000000000000000` | 0x50 header/type 1 |
| `.mti` | 24,270 | 1,140,992,880 | texture image | `00000000...` | pixel blocks + reverse CLUTs; exact for pin/douzou samples |
| `.mtl` | 28,449 | 277,049,760 | material list | `03000000...` | texture table at +0x10/+0x20; companion to `.mdl` |
| `.noi` | 1,162 | 102,912 | noise/effect | `01000000...` | first u32 1 |
| `.sq` | 92 | 711,636 | BGM sequence | `6400e001...53537371` (`SSsq` at +12) | row 13 |
| `.taf` | 197 | 154,512 | texture animation frame | `0100000006000000...` | first u32s 1, 6 |
| `.tai` | 197 | 4,788,096 | texture animation info | `d7d26960...` | raw index/pixel data |
| `.tm2` | 958 | 38,615,280 | PS2 TIM2 texture | `54494d32...` (`TIM2`) | TIM2 reader |
| `.txt` | 2,388 | 36,086,352 | editor text list | `673a5c656469746f7232...` (`g:\editor2...`) | ASCII path/list; row 02 |
| `.uva` | 1,537 | 773,392 | UV animation | `50000000010000000000000000000000` | 0x50 header/type 3 |
| `.vca` | 41 | 7,792 | voice/camera animation | `50000000010000000000000000000000` | 0x50 header/type 1; row 13 |

Notes that prevent over-reading the table:

- `.mdl`, `.mtl`, `.mti`, `.hmp`, and the 0x50-prefixed animation files have **no fixed
  magic**. Their first bytes are counts/floats/versions; the “dominant” column is only the
  most common sample. A parser must validate structure, not match the prefix.
- `.mti` contains 2,065 entries whose text scan says `text` and 100 whose scan says
  `JSON/text?`; these are false positives from raw texture bytes, not text assets. The same
  caveat applies to any magic guess based on a 16-byte prefix.
- The 0x50-prefixed family (`.ani`, `.mor`, `.cam`, `.mta`, `.uva`, `.vca`) is grouped by
  observation only. Whether 0x50 is a header size, a version, or both is **Unresolved**; the
  type word differs (`1`, `2`, `3`, `8`, `0xc`, …).
- `.hd`/`.bd` and `.sq` are sound containers, not general data. `SShd`/`SSsq` are markers at
  offset 12 in the samples; the actual audio payload decode belongs to row 13.

### Offset anchors for the deeper formats

| Format | Anchor | Meaning | Confidence / owner |
|---|---|---|---|
| BMP | `0x00` `42 4D`; `0x0A` u32 pixel offset; `0x0E` u32 DIB size | standard Windows BMP file/DIB headers | standard; row 15 |
| TIM2 | `0x00` `54 49 4D 32`; `0x04` version; `0x08` format | PS2 TIM2 image/palette header | standard; row 15 |
| HMP | `0x00` f32 minX; `0x04` f32 minZ; `0x08` u32 width; `0x0C` u32 height; heights then material bytes, 16-byte pad | course height map | confirmed by size equation on all 972 entries; row 02 |
| DAT (envir) | `0x00` u32 `0x14A`; four 16-byte records; record 0's fourth float is hole length in metres | hole environment | row 02; GAME `FUN_00613230` converts metres to yards |
| DAT (plant) | 64-byte records: `+0x00` u16 id, `+0x02` s8 category, `+0x03` u8 sub, `+0x04` f32 x/y/z, flags at `+0x28` | object placement | row 02 / `plant_dump.py` |
| HD / BD / SQ | `0x0C` ASCII `SShd` / `SSsq` in the samples | sound header/data and BGM sequence markers | observed; row 13 |
| PSS | `0x00` `00 00 01 BA` | MPEG-PS program stream | observed; row 14 |
| MWo3 | `0x00` `4D 57 6F 33`; `0x04` overlay ID; `0x08` load address; `0x20` name | overlay container | `overlay-headers.json`; row 16 |
| MDL | first word varies; no fixed magic | model envelope; geometry body Unresolved | row 15 shallow parser; body not claimed |
| MTL / MTI | no fixed magic | texture descriptors + pixel/CLUT equation | row 15 parser; exact for representative pin/douzou |

### 4.1 Proven metadata parsers (row 15)

`tools/parse_asset_formats.py` decodes selected XB entries in memory and emits metadata
only. It imports the shared `xb_extract.py`; it does not dump payloads.

**MTL texture table**

| Offset | Type | Meaning | Confidence |
|---:|---|---|---|
| `+0x00` | `u32` | material count; relation to descriptors not claimed | Observed |
| `+0x10` | `u32` | texture count `n` | Confirmed by descriptor extent |
| `+0x20 + 0x50*k` | descriptor | texture `k` | Confirmed for sampled tables |
| `+0x02`/`+0x04` | `u16` | width/height | Confirmed by repeat fields and pixel size |
| `+0x0A`/`+0x0B` | `u8` | allocation exponents (ceil to next power of two; 64x56 uses 6) | Inferred |
| `+0x10` | `u32` | pixel bytes | Confirmed by `w*h` or `w*h/2` |
| `+0x14`/`+0x16` | `u16` | repeated width/height | Confirmed |

The descriptor is 0x50 bytes; the parser validates the repeated dimensions, allocation
exponents, and pixel-size equation before accepting a table.

**MTI pixel + CLUT layout**

For `n` descriptors, `pixels = sum(pixel_bytes)` in descriptor order. Texture `k` is
followed by a CLUT whose size is 64 bytes for 4bpp (`pixel_bytes*2 == w*h`) or 1024 bytes
for 8bpp; CLUTs are stored in reverse texture order at the end of the entry. The exact
size equation is `sum(pixel_bytes) + sum(clut_bytes) == len(MTI)`.

Representative exact pairs:

| pair | textures | pixels | CLUTs | MTI bytes | equation |
|---|---:|---:|---:|---:|---|
| `pin.MTL` / `pin.MTI` | 3 | 3968 | 192 | 4160 | exact |
| `douzou.MTL` / `douzou.MTI` | 3 | 6400 | 192 | 6592 | exact |

A 16-texture course-BG pair (`hakone_bg_s1000_p01`) has 630,336 bytes predicted by the same
equation but an 834,336-byte MTI. The 204,000-byte extra payload is **Unresolved**; the
parser reports `extra_payload` and does not pretend the pair is exact.

**0x50-prefixed animation/motion family**

| Offset | Type | Meaning | Confidence |
|---:|---|---|---|
| `+0x00` | `u32` | 0x50 | Confirmed for all sampled files |
| `+0x04` | `u32` | object/group count | Inferred from one-per-object files (flag05=3, UVA=3) |
| `+0x10` | `u32` | name length including NUL | Confirmed for ASCII-named samples |
| `+0x14` | `u32` | type/hash word; CAM carries `0x1B2CD601`, not a small enum | Inferred/Unresolved |
| `+0x20` | bytes | ASCII name, zero-padded, for CAM/MTA/UVA/VCA | Confirmed |
| `+0x50` | bytes | payload start | Confirmed; payload grammar Unresolved |

ANI files have the same 0x50 envelope but no ASCII name at `+0x20`; the parser marks
`name_is_ascii=false` instead of treating the binary bytes as text.

**Sound envelope (metadata only)**

HD files carry `SShd` at `+0x0C`; SQ files carry `SSsq` at `+0x0C`. For the sampled
`cp_01.hd`/`cp_01.bd` pair the HD word at `+0x04` is 19,712, exactly the BD entry size.
BD itself has no ASCII marker and starts with sixteen zero bytes. The parser reports these
envelope fields and leaves the SPU/ADPCM/sequence codec to row 13 (`codec=unresolved`).

**MDL envelope**

The MDL body has no proven section table. The parser reports the first `u32`, file size,
16 floats at `+0x10` when finite, and printable strings. It deliberately reports
`geometry_layout=unresolved`; no vertex, bone, index, or material count is claimed.

## 5. Non-XB files

The 49 non-XB files split as follows (exact paths and sizes are in `manifest.csv`):

| Group | Count | Bytes | Format / evidence |
|---|---:|---:|---|
| `A/*.PSS` | 3 | 186,908,684 | MPEG-PS program stream (`00 00 01 BA`); `OPEN`, `HANZ`, `ED01`; row 14 |
| `ZZBIN/*.BIN` | 6 | 4,416,256 | `MWo3` overlay containers (`0x336F574D`), load addresses in `overlay-headers.json`; row 16 |
| `.IRX` modules | 26 | 865,038 | PS2 IOP relocatable modules; `MODULES`/`MODULES2` |
| `NTGUI2.ELF` | 1 | 2,338,608 | PS2 ELF GUI library |
| `SCUS_974.01` | 1 | 1,020,528 | PS2 boot ELF |
| `.IMG` modules | 2 | 553,986 | `DNAS300.IMG`, `IOPRP300.IMG`; IOP images |
| `.SYS` / `.ICO` | 2 | 34,652 | `ICON.SYS`, `SYS_NET.ICO`; menu/system icons |
| `FRES` tables | 7 | 3,054,576 | `BG.RGB`, `BG2.RGB`, `EFF.HD`/`EFF.BD`, `EUROPEAN.PF`, `JIS2UCS.BIN`, `UCS2JIS.BIN`; background RGB, sound HD/BD, font/encoding tables |
| `SYSTEM.CNF` | 1 | 57 | ASCII boot configuration |

`MWo3` header words (from `overlay-headers.json`) start `0x336F574D`, then an overlay ID
(`SYSTEM=1`, `MENU=3`, `GAME=4`, `MOVIE=5`, `OFFMN=7`, `ONMN=8`), the load address
(`SYSTEM 0x22CC80`, `MENU/GAME/MOVIE 0x53CD80`, `OFFMN/ONMN 0x55FB80`), and a name string at
words 8–10. The remaining size words are recorded in the JSON; the exact field names are
**Inferred**, not proven here.

## 5.1 HMP material join schema (schema only)

Row 15 does not assign surface names. It exposes only the join keys the row-02 owner can
populate after tracing `FUN_0054B370` and the HMP consumer:

| Field | Type | Source |
|---|---|---|
| `course` | integer 1–15 | `HOL<cc><hh>.XB` path |
| `season` | integer 0–3 | `CRS/SSN<s>` path |
| `slot` | integer 0–24 | `hh` in `HOL<cc><hh>.XB` |
| `cell_x` | integer 0..width-1 | HMP row-major cell index `i % width` |
| `cell_y` | integer 0..height-1 | HMP row-major cell index `i // width` |
| `material_byte` | integer 0–255 | HMP material byte at `0x10 + 4*width*height + i` |
| `height` | float32 | HMP height at `0x10 + 4*i` |
| `surface_label` | string or blank | **Row 02 only**, after code→surface is proven |
| `surface_confidence` | Confirmed/Inferred/Unresolved | **Row 02 only** |
| `evidence` | string | loader/consumer address or saved-dump path |

The byte is a bitmask, not an enum; do not expand it into overlapping hazard labels here.
The HMP file size equation and the material offset are already confirmed in `02-holes`.

## 6. Naming and layout conventions

- `CRS/CMN01..15.XB` and `CRS/SSN0..3/CMN01..15.XB`: per-course common/season containers.
- `CRS/SSN{0..3}/HOL{course:02}{hole:02}.XB`: hole containers; `GRD...` ground; `BG...`
  background. Courses 1–12 have 18 regular holes plus an extra 19th asset; courses 13–15 have
  10 holes, and 14–15 exist only in `SSN0` (row 02 counts 972 present hole/ground assets).
- `CRS/GLY/GLY{course:02}{hole:02}.XB` and `...R.XB`: course glyph/texture sets (273 files).
- `PC/PC{00..23}`: player costume/model sets; `KC/KC{00..23}C{00..07}`: caddie/character
  variants; `RESULT/PC{00..23}`: result-screen assets; `MENU/M_CHAR`: menu models.
- `SND/BGM`, `SND/SE`, `SND/PC_GAME`, `SND/PC_HONOR`, `SND/CA_HONOR`: music, effects, and
  per-character/caddie voice banks (1,986 entries across 984 containers).
- `GAME/PVMNT000..127.XB`: 128 per-event title images (row 09).
- `MENU/M_MENU*`, `MENU2/MAINMENU.XB`, `MENU2/COURSE*.XB`, `MENU3/NET*.XB`: menu, course-select,
  and network screens (row 07/12).
- `data/common`, `data/menu`, `data/sound`, `data/pc`, `data/kc`, `..\database\...`: the
  internal path names stored in the XB name table; they are data paths, not host filesystem
  paths.

## 7. Validation and open formats

Reproduce with:

```
py -3 docs/superpowers/re/15-assets/tools/build_catalog.py
```

The tool must print all eleven `checks` as `true` and exit 0. It writes `containers.csv`,
`directories.csv`, `codecs.csv`, `extensions.csv`, and `reconciliation.json`. The scan it
depends on (`Easter Eggs/tools/scan_disc.py`) already validated every decoded entry against its
header size; this tool additionally proves the manifest entry/decoded totals and the
inventory/manifest path sets.

Asset-format checks:

```
py -3 docs/superpowers/re/15-assets/tools/parse_asset_formats.py
py -3 docs/superpowers/re/15-assets/tools/test_asset_formats.py
py -3 -m py_compile docs/superpowers/re/15-assets/tools/parse_asset_formats.py
py -3 -m py_compile docs/superpowers/re/15-assets/tools/test_asset_formats.py
```

The parser's representative set covers MTL/MTI, MDL envelopes, and the 0x50 family. The test
asserts exact 4160-byte and 6592-byte MTI equations, descriptor counts, ASCII names, the
non-ASCII ANI case, and the explicit MDL `geometry_layout=unresolved` marker.

Still open, by owner:

- **Models/materials:** MTL descriptor and MTI pixel/CLUT equations are proven for exact
  samples, but the MDL geometry body and the BG extra payload remain Unresolved. Palette
  assignment for the extra-BG payload and 8bpp cases still needs the row 03/04 texture path.
- **Animation:** the 0x50 family header is proven; its payload record grammar and the exact
  `+0x14` type/hash meaning remain Unresolved.
- **Audio:** `.hd`/`.bd`/`.sq` codec and trigger mapping (row 13).
- **Movies:** PSS decode and handoff beyond the MPEG-PS signature (row 14).
- **Holes:** HMP material bitmask and exact tee/cup transforms (row 02).
- **Overlays:** MWo3 field names beyond magic/load/name (row 16).
- **Unidentified extensions:** `.bin` (one), `.ico` (two), and the text false positives in
  `.mti` are listed rather than guessed.
