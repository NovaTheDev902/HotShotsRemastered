# 11 — Save format

Static reverse engineering of the Hot Shots Golf Fore! play-data/memory-card format. No game
was run, no card was written, and no raw card blob is checked in.

## Result in one paragraph

The game saves a **127,380-byte (`0x1F194`) play-data file** per slot (`save1`–`save5`) under
`BASCUS-97401`. The first `0x1F190` bytes are the payload; the last four bytes are a **u32 XOR
checksum over `0x7C64` little-endian words** (`FUN_00543F80`). MENU `FUN_00542DB0` loads the
first `0x7C` bytes of all five slots for the slot list, loads the full file for the selected
slot, writes the full file on save, and verifies the checksum by reading it back. The card
serializer `FUN_00550DA0` maps the global profile block (`0x51BE50`–`0x53AFE0`, initialized by
SYSTEM `FUN_002E10E0`) onto the file in exact regions, including 24 character relation bytes,
59 shop-item bytes, six flags, a `5 × 14 × 0x388` table, 13 course scorecards of `0x514`,
one `0x210` current-round record, a 70 × `0x210` table, a 13 × 4 × `0x7F` table, and two
smaller blocks. The reverse direction is `FUN_0054F500` (card/work buffer `+0x50` → global),
called by the save/load controller `FUN_0054CD40` (state 0x10); `FUN_0054F4F0` is the
global → work-buffer writer.
The local `fps-seeded-check` `save1` checksum is valid (`0x4BD5C61C`); the only differing
profile (`pinch-hitter-profile-load-confirm-20261204`, `+0x7C` = 1000) has a **stale checksum**
and is a directly-edited test artifact.

## Files

| File | Purpose |
|---|---|
| `format.md` | Full format, load/save routines, region map, profile/inventory/stats/round/scorecard mapping, gaps |
| `fields.csv` | Machine-readable offset/size/type/field/source/confidence map |
| `tools/analyze_saves.py` | Read-only comparison of all local `saveN` slots (sizes, hashes, ranges) |
| `tools/summarize_saves.py` | Groups unique slot contents and diffs each variant against the baseline |
| `tools/diff_two_saves.py` | Byte/field diff between two specific slots |
| `tools/inspect_save1.py` | Header hex and known-name/ASCII/UTF-16/Shift-JIS search |
| `tools/scan_binary_strings.py` | Static save/load string scan across the overlays |
| `tools/verify_checksum.py` | Recomputes and compares the `0x1F190` XOR checksum |
| `tools/check_fields.py` | Checks field ordering, overlaps, bounds, and gap coverage; defaults to this folder's `fields.csv` |
| `tools/verify_round_layout.py` | Checks the confirmed `0xFA48=13×0x514` region, the `0x13C4C` adjacency, and the inverse `FUN_0054F500` evidence |
| `save-summary.txt` | Output of `summarize_saves.py` (3 unique contents, 2-byte profile diff) |
| `diff-profile.txt` | Baseline vs 1000-point profile: only `+0x7C` differs |
| `save1-inspect.txt` | Derived header/name-field values (no raw blob) |
| `binary-strings.txt` | Save/load/MENU path strings with guest addresses |

`save-analysis.txt` (the very verbose all-slot diff) was removed after the compact summary was
written; it is regenerable with `analyze_saves.py`.

## Key evidence

- MENU strings: `0x5563C8` `/BASCUS-97401`, `0x5563D8` `save%d`, `0x5563E0`
  `BASCUS-97401`, `0x556408`/`0x556418` icon paths, `0x556428` `icon.sys`,
  `0x556960`–`0x556980` `save1`–`save5`.
- `FUN_00542DB0`: slot-header load (case 2), full load (case 4), save+checksum (case 5),
  read-back verify (case 6).
- `FUN_00550DA0`: global profile → card serializer with the exact offsets in `fields.csv`.
- `FUN_00543390`: new-save buffer initializer; same region sizes/defaults.
- `FUN_00543F80`: XOR checksum; `FUN_00542DB0` stores it at `+0x1F190`.
- `FUN_002E10E0`: global profile initializer at `0x51BE50`; the serializer's source addresses.
- `SYSTEM FUN_00231780`: only `sceMc` RPC/SIF init, not play-data logic.
- No play-data writer identified in BOOT/OFFMN/GAME by the static search. ONMN's `mc0:`/`mc1:`
  strings are network-certificate paths, not game saves. GAME's `SAVE` at `0x6BFF80` is a
  leftover debug label.

## How to reproduce

```
py -3 docs/superpowers/re/11-save/tools/verify_checksum.py \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save1 \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save2 \
  port/work/clean/pinch-hitter-profile-load-confirm-20261204/mc0/BASCUS-97401/save1

py -3 docs/superpowers/re/11-save/tools/diff_two_saves.py \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save1 \
  port/work/clean/pinch-hitter-profile-load-confirm-20261204/mc0/BASCUS-97401/save1
```

Expected:

```
fps-seeded-check .../save1: stored=0x4BD5C61C computed=0x4BD5C61C OK
fps-seeded-check .../save2: stored=0x00000000 computed=0x00000000 OK
pinch-hitter .../save1: stored=0x4BD5C61C computed=0x4BD5C5F4 MISMATCH
```

## Confidence and gaps

Confirmed: file size, five slots, `save%d` path, load/save/verify state machine, XOR checksum,
baseline checksum validity, exact serializer offsets, 24-character and 59-shop-item counts.

Inferred: `+0x7C` points/currency, shop-item ownership at `+0x80`, character relation levels at
`+0x5A`, current-round semantics at `+0x13C4C`, character/caddie table at `+0x13E5C`,
season/course table at `+0x1CEBC`.

Confirmed: the `+0xFA48` region is exactly 13 course records of `0x514` (`0x4204` bytes);
`OFFMN FUN_005827E0` copies the live `0x511FC0` result block into
`0x52B8A8 + course*0x514`, and `SYSTEM FUN_002E1BD0` copies it back before a round. Each
record has 19 × `0x1C` hole/summary entries at +0, a timestamp at +0x214, a `u16` at
+0x218, and 10 × `0x4C` player rows at +0x21A (ending at +0x512). The inverse serializer
`FUN_0054F500` covers the same fields and is called on the successful load path.

Unresolved: profile-name glyph encoding (the field is `+0x0001`–`+0x000C`, copied from
`0x51BE51`; the baseline is blank/space-padded), exact per-record field meanings, a natural
in-progress round/scorecard save, and the writer of the live current-round record.
The `pinch-hitter` 1000-point profile is checksum-stale and must not be used as a valid-save
reference. The repository-root `mc0`/`mc1` are empty; the evidence cards are the per-run
`port/work/clean/*/mc0/BASCUS-97401` directories.

Field-level owners: `03-characters` (24-character arrays/love), `05-equipment` and
`06-shop-items` (`+0x80` and points), `09-tournament`/`10-progression` (course/season tables),
and `17-state-machines` (current-round record). This workstream supplies the container map;
those owners supply the semantic bit/field names.

## Gaps owned

GAP-CHAR-03 (P1), GAP-COURSE-02 (P1), GAP-SAVE-01 (P1) - register: `../00-index/gaps.md`.
