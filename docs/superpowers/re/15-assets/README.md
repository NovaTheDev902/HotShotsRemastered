# 15 — Assets and containers

Static inventory of the extracted NTSC SCUS-97401 disc. No game, replay, screenshot, build, or
shared file was touched. This folder is the shared asset/container map for the other inventory
owners: it gives the exact file counts, XB codecs, per-directory totals, and the signatures the
deeper parsers start from. It now also has metadata-only parsers for the MTL texture table,
the MTI pixel/CLUT equation, the 0x50 family header, and a deliberately shallow MDL envelope.

## Headline counts

| Quantity | Value |
|---|---:|
| ISO inventory entries | 6,313 (139 directories + 6,174 files) |
| Files | 6,174 |
| XB containers | 6,125 |
| Non-XB files | 49 |
| XB entries | 144,138 |
| XB encoded bytes | 2,300,637,090 |
| XB decoded bytes | 4,312,792,376 |
| Non-XB encoded bytes | 199,192,385 |
| Total encoded bytes | 2,499,829,475 |
| Manifest rows | 6,176 (6,174 files + 2 generated JSON reports) |

The old “6,125 XB files / 144,138 entries” figure is confirmed exactly. The “6,313” ISO
inventory is also correct: it counts 139 directories and 6,174 files, not 6,313 files. The
manifest’s extra two rows are `disc-inventory.json` and `manifest.json`, which the scan wrote
next to the extracted tree and which are not disc files. There are no empty directories and no
path gaps between the inventory and the manifest.

## What dominates the disc

- `CRS` is 2,388 containers, 117,003 entries, and 3,352,422,910 decoded bytes — **77.7%** of all
  decoded XB bytes. The four season trees (`CRS/SSN0..3`) are 2,100 of those containers,
  with `SSN0` the largest at 558 files / 25,848 entries / 854,553,730 decoded bytes.
- `PC` is 1,497 containers / 14,209 entries / 379,949,480 decoded bytes; `MENU` is 283 /
  3,711 / 206,391,313; `RESULT` 279 / 2,504 / 183,621,500; `CY` 227 / 1,000 / 69,933,142;
  `SND` 984 / 1,986 / 48,794,941; `KC` 192 / 2,688 / 52,230,336.
- `A` (three PSS movies) is 186,908,684 encoded bytes but contributes no XB entries; `ZZBIN`
  (six `MWo3` overlays) is 4,416,256 bytes. The 49 non-XB files are those 3 movies, 6 overlays,
  26 IOP `.IRX` modules, `NTGUI2.ELF` plus `SCUS_974.01`, two `.IMG` images, `ICON.SYS` plus
  `SYS_NET.ICO`, `SYSTEM.CNF`, and the 7 `FRES` tables.

## Codecs

| Type | Meaning | Entries | Decoded bytes | Containers |
|---:|---|---:|---:|---:|
| 0 | Huffman then LZ (compound) | 141,795 | 4,261,932,727 | 6,115 |
| 1 | Huffman | 1,174 | 49,272,720 | 89 |
| 2 | LZ | 1,167 | 1,577,137 | 98 |
| 3 | stored | 2 | 9,792 | 2 |

Type 0 is 98.4% of entries and is used by 6,115 of the 6,125 containers. A container can mix
types, so the container counts are not mutually exclusive; the exact per-file mix is in
`containers.csv`. The common path is Huffman → LZ, not a single codec.

## Largest decoded entry families

| Extension | Entries | Decoded bytes | What it is |
|---|---:|---:|---|
| `.mdl` | 28,226 | 1,820,864,656 | model geometry |
| `.mti` | 24,270 | 1,140,992,880 | raw indexed texture image |
| `.hmp` | 972 | 389,929,152 | course height map |
| `.mtl` | 28,449 | 277,049,760 | material list |
| `.bd` | 6,156 | 227,960,576 | sound data |
| `.ani` | 6,550 | 132,790,000 | animation |
| `.bmp` | 18,736 | 115,127,664 | Windows BMP |
| `.dat` | 2,013 | 76,213,776 | plant/environment data |
| `.tm2` | 958 | 38,615,280 | PS2 TIM2 texture |
| `.txt` | 2,388 | 36,086,352 | editor/entry text lists |

The full 22-extension inventory, dominant first-16-byte signatures, and the owner/next step for
each format are in `extensions.csv` and `formats.md`. `.mdl`/`.mtl`/`.mti`/`.hmp` and the
0x50-prefixed animation files have no fixed magic; their prefixes are structural samples, not
format tags. `.mti` also contains text-scan false positives (2,065 “text”, 100 “JSON/text?”)
from raw texture bytes; those are not text assets.

## Files

| File | Contents |
|---|---|
| `containers.csv` | 6,125 rows: path, encoded bytes, entry count, decoded bytes, codec types/counts, extensions, top signatures, errors |
| `directories.csv` | 140 rows: direct and recursive file/XB/non-XB counts, encoded/decoded bytes, entries, codec types, extensions |
| `codecs.csv` | 4 rows: codec type, label, entries, decoded bytes, container count |
| `extensions.csv` | 22 rows: extension, entries, decoded bytes, containers, top magic/signatures, format, owner |
| `reconciliation.json` | The count/path reconciliation and eleven validation checks |
| `formats.md` | XB header/codec/extractor contract, per-format signatures, non-XB formats, naming, gaps |
| `tools/build_catalog.py` | Reproducible builder; reads the inventory/manifest/entries and writes everything above |
| `tools/parse_asset_formats.py` | Metadata-only MTL/MTI, 0x50-family header, and shallow MDL reader; no payload extraction |
| `tools/test_asset_formats.py` | Representative assertions over 17 decoded entries, including the exact pin/douzou MTI equations |
| `format-samples.csv` | The 17-row parser output used by the regression test; metadata only |

## Parsed formats (metadata only)

`tools/parse_asset_formats.py` now proves the following without writing any decoded payload:

- **MTL texture table.** `u32 texture_count` at `+0x10`; each 0x50-byte descriptor at
  `+0x20 + 0x50*k` carries width, height, allocation exponents, and `u32 pixel_bytes` at
  `+0x10`. All sampled descriptors satisfy `pixel_bytes == width*height/2` (4bpp) or
  `width*height` (8bpp), and the repeat width/height fields agree.
- **MTI pixel/CLUT equation.** Pixels are concatenated in descriptor order, followed by
  one 64-byte (4bpp) or 1024-byte (8bpp) CLUT per texture in reverse order. The equation
  is exact for `pin.MTL`/`pin.MTI` (4160 bytes) and `douzou.MTL`/`douzou.MTI` (6592 bytes).
- **0x50-family header.** `+0x00` is 0x50, `+0x04` is an object/group count, `+0x10` is a
  name length, `+0x14` is a type/hash word, and an ASCII name starts at `+0x20` for the
  camera/material/UV/visibility samples. Payload grammar remains unresolved and is not
  guessed.
- **MDL envelope only.** The first word, size, 16 floats at `+0x10`, and printable strings
  are readable; no vertex/bone/section meaning is claimed. `geometry_layout=unresolved`.
- **Sound envelope only.** HD/SQ expose `SShd`/`SSsq` at `+0x0C`; the HD `+0x04` word equals
  the paired BD size in the sampled cue. SPU/ADPCM/sequence codecs remain row-13 work and
  are reported as `codec=unresolved`.

This does not turn the `.mdl` body, the 0x50 payloads, or the BG texture extra payload into
proven formats. Those remain the row-15 gaps listed below.

## Validation

```
py -3 docs/superpowers/re/15-assets/tools/build_catalog.py
py -3 docs/superpowers/re/15-assets/tools/parse_asset_formats.py
py -3 docs/superpowers/re/15-assets/tools/test_asset_formats.py
```

`build_catalog.py` exits 0 with all eleven checks true: inventory totals; manifest
actual+generated; XB/non-XB split; XB files match entry paths; entry total 144,138; decoded
total 4,312,792,376; container metadata matches the manifest; no inventory/manifest path gap;
directory totals; extension totals; codec totals. The tool also cross-checks every
container’s entry count and decoded size against `manifest.csv`; there are zero mismatches.
The source scan records zero `xb_error` values and zero per-entry errors. `python -m
py_compile` on the tools passes. `test_asset_formats.py` asserts the exact pin (4,160) and
douzou (6,592) MTI equations, descriptor counts, ASCII/non-ASCII 0x50 headers, and the
unresolved MDL body.

## Gaps and handoff

The deeper parsers are owned by:

- **02 holes:** HMP material bitmask, envir/plant semantics, tee/cup transforms.
- **03/04 characters/caddies:** MDL geometry body, palette assignment, and per-model material
  semantics; row 15 now supplies the MTL/MTI structural metadata layer.
- **13 audio:** `.hd`/`.bd`/`.sq` codecs, voice banks, trigger map.
- **14 movies:** PSS decode and handoff.
- **16 overlays:** `MWo3` field names beyond magic/load/name.
- **15 (this row):** the 0x50-prefixed animation family's envelope is parsed, but its
  payload records remain unresolved; the one raw `.bin` remains named, counted, and
  unparsed rather than guessed.

No model, texture, audio, movie, ISO, or raw XB payload is checked in; only paths, counts,
offsets, short signatures, and decoded metadata are.

## Gaps owned

GAP-ASSET-01 (P1), GAP-ASSET-02 (P2) - register: `../00-index/gaps.md`.
