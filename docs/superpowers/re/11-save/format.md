# Memory-card / play-data format

Status: derived statically from the decompiled MENU overlay and read-only comparison of the
local cards. No game was run and no card was written.

## Where the cards are

The repository-root `mc0/` and `mc1/` are **empty directories**. The runtime's actual cards are
per-run directories such as:

```
port/work/clean/<run>/mc0/BASCUS-97401/
    BASCUS-97401        10 bytes
    icon.sys           964 bytes
    icon_d.ico       118250 bytes
    icon_e.ico        51786 bytes
    save1            127380 bytes
    save2            127380 bytes
    save3            127380 bytes
    save4            127380 bytes
    save5            127380 bytes
```

`127380` = `0x1F194`. The five `saveN` files are the five play-data slots. In the seeded cards
`save1` is populated and `save2`–`save5` are all zero (including their checksum word). The
`mc1` directories in the inspected runs are empty.

The MENU strings at `0x5563C8` (`/BASCUS-97401`), `0x5563D8` (`save%d`), `0x5563E0`
(`BASCUS-97401`), `0x556408`/`0x556418` (icon paths), `0x556428` (`icon.sys`), and
`0x556960`–`0x556980` (`save1`–`save5`) are the path table the save code uses.

## Load/save state machine

`MENU FUN_00542DB0` is the play-data state machine. It receives a work object and uses:

| Case | Action | Evidence |
|---|---|---|
| 1 | Create/open the `BASCUS-97401` directory (`FUN_00541950`, command 1) | `FUN_00542DB0` lines 20-40 |
| 2 | Load the first `0x7C` bytes of `save1`–`save5` into a five-entry slot-header buffer (`FUN_00541A50`, command 5) | lines 43-90 |
| 3 | Format/delete (`FUN_005419A0`, command 2) | lines 93-107 |
| 4 | Load the full `0x1F194`-byte `saveN` (`FUN_005419E0`, command 4), and read `icon_d.ico`/`icon_e.ico` with `FUN_00541D60` | lines 110-160 |
| 5 | Compute the checksum (`FUN_00543F80`), write the full `0x1F194` bytes to `save%d` (`FUN_00541870`), then verify | lines 163-190 |
| 6 | Read the slot back (`FUN_005418E0`) and compare `[+0x1F190]` with a fresh checksum; mismatch reports `-4` | lines 193-215 |

`FUN_00541870`/`FUN_005418E0` build the path with `sprintf(..., "save%d", slot+1)` and set the
async command (`+0x4C` = 4 or 5; the exact read/write polarity is not fully proven) with size
`0x1F194`. `FUN_005419E0` is the full-file operation, `FUN_00541A50` the 0x7C header
operation, `FUN_00541950` the directory create, `FUN_005419A0` the delete/format call.
`FUN_00541AC0` prepares the `PS2D` `icon.sys` buffer (964 bytes) and issues the `icon.sys`
file operation.

The game logic lives in **MENU**. `SYSTEM FUN_00231780` is only the `sceMc` RPC/SIF
initializer (`sceMc_sema_regs`, `sceMc_sema_timer`, RPC id `0x4FA080`); it does not know the
play-data fields. The save-copy routines found are in MENU; the static string/function search
did not identify a play-data writer in BOOT, OFFMN, or GAME. ONMN contains
`mc0:`/`mc1:` strings for network-certificate files, not game saves. GAME's `SAVE` string at
`0x6BFF80` is a leftover debug-menu label, not a save routine.

## Total file layout

```
0x000000 .. 0x1F18F   0x1F190 bytes   play-data payload
0x01F190 .. 0x01F193  4 bytes         checksum (u32 little-endian)
```

### Checksum

`MENU FUN_00543F80`:

```c
u32 sum = 0;
for (i = 0; i < 0x7C64; ++i)
    sum ^= ((u32 *)buffer)[i];
```

`0x7C64 * 4 = 0x1F190`. The result is stored at `+0x1F190` by `FUN_00542DB0` lines 181-182
and checked after the write at lines 199-205. This is a plain XOR, not a CRC.

Verified on the seeded `fps-seeded-check` slot:

```
save1 stored=0x4BD5C61C computed=0x4BD5C61C OK
save2 stored=0x00000000 computed=0x00000000 OK
```

The `pinch-hitter-profile-load-confirm-20261204` variant (1000 at `+0x7C`) has
`stored=0x4BD5C61C` but `computed=0x4BD5C5F4`: it is a directly-edited test profile with a
**stale checksum**, not a naturally saved card.

## Serializer: global profile → card bytes

`MENU FUN_00550DA0` is the card serializer. It copies the global profile block (initialized by
`SYSTEM FUN_002E10E0` at `0x51BE50`–`0x53AFE0`) into the `0x1F194` card buffer at these exact
offsets. The reverse direction is `FUN_0054F500`: it copies a loaded work/card buffer starting
at `+0x50` back to the same globals (`+0x50` maps to global `0x51BE50`). `FUN_0054CD40` calls
`FUN_0054F500` on the successful load path (state 0x10); `FUN_0054F4F0` is the global→work
writer. The `+0x50` header is the in-memory work-buffer header, not part of the saved file.

| Card offset | Size | Source global | What the copy is | Confidence |
|---|---|---|---|---|
| `0x0000` | 1 | `0x51BE50` then overwritten with 1 | version/marker | Confirmed |
| `0x0001` | 12 | `0x51BE51` | profile name (glyph/blank-padded) | Inferred |
| `0x000D` | 1 | not copied | gap | Unresolved |
| `0x000E` | 13 | `0x51BE5E` | header block B | Inferred |
| `0x001B` | 13 | `0x51BE6B` | header block C | Inferred |
| `0x0028` | 33 | `0x51BE78` | header block D | Inferred |
| `0x0049` | 1 | `0x51BE99` | header byte | Unresolved |
| `0x004A` | 2 | `0x51BE9A` | header word | Unresolved |
| `0x004C` | 1 | `0x51BE9C` | header byte | Unresolved |
| `0x0050` | 4 | `0x51BEA0` | header dword | Unresolved |
| `0x0054` | 4 | `0x51BEA4` | header dword | Unresolved |
| `0x0058` | 2 | `0x51BEA8` | header word | Unresolved |
| `0x005A` | 24 | `0x51BED0` via `FUN_002E5980`/`FUN_002E5110` | 24 character relation/love levels | Inferred (count confirmed) |
| `0x0072` | 8 | `0x51BEC2` + `FUN_002B77E0` | settings/date candidate | Unresolved |
| `0x007C` | 4 | `0x51BED0` | points/currency | Inferred (value confirmed) |
| `0x0080` | 59 | `0x51BED4` | 59 shop-item flags | Inferred |
| `0x00BB` | 1 | `0x51BF0F` | flag | Unresolved |
| `0x00BC` | 8 | `0x51BF10` | 4 × u16 | Unresolved |
| `0x00C4` | 8 | `0x51BF18` | 4 × u16 | Unresolved |
| `0x00CC` | 8 | `0x51BF20` | 4 × u16 | Unresolved |
| `0x00D4` | 13 | `0x51BF28` | block | Unresolved |
| `0x00E1` | 13 | `0x51BF35` | block | Unresolved |
| `0x00EE` | 13 | `0x51BF42` | block | Unresolved |
| `0x00FB` | 13 | `0x51BF4F` | block | Unresolved |
| `0x0108` | 10 | `0x51BF5C` | 5 × u16 | Unresolved |
| `0x0112` | 10 | `0x51BF66` | 5 × u16 | Unresolved |
| `0x011C` | 24 | `0x51BF70` | 12 × u16 | Inferred course table |
| `0x0134` | 48 | `0x51BF88` | 24 × u16 | Inferred character table |
| `0x0164` | 24 | `0x51BFB8` | 12 × u16 | Inferred course table |
| `0x017C` | 48 | `0x51BFD0` | 24 × u16 | Inferred character table |
| `0x01AC` | 48 | `0x51C000` | 24 × u16 | Inferred character table |
| `0x01DC` | 11 | `0x51C030` | block | Unresolved |
| `0x01E7` | 1 | `0x51C03B` | byte | Unresolved |
| `0x01E8` | 1 | `0x51C03C` | byte | Unresolved |
| `0x01EC` | 12 | `0x51C040` | 6 × u16 flags; initializer sets 1,1,1,1,0,1 | Confirmed |
| `0x01F8` | `0xF730` | `0x51C050` | 5 × 14 records of `0x388` | Inferred |
| `0x0F928` | 8 | `0x52B780`/`0x52B784` | 2 × u32 | Unresolved |
| `0x0F930` | 18 | `0x52B788` | 9 × u16 | Unresolved |
| `0x0F942` | 18 | `0x52B79A` | 9 × u16 | Unresolved |
| `0x0F954` | 72 | `0x52B7AC` | 9 × 2 u32 | Unresolved |
| `0x0F99C` | 72 | `0x52B7F4` | 9 × 2 u32 | Unresolved |
| `0x0F9E4` | 24 | `0x52B83C` | 12 × u16 | Unresolved |
| `0x0FA14` | 12 | `0x52B86C` | 6 × u16 | Unresolved |
| `0x0FA28` | 22 | `0x52B880` | 11 × u16 | Unresolved |
| `0x0FA40` | 8 | `0x52B8A0`/`0x52B8A4` | 2 × u32 (initializer writes two -1.0 floats) | Unresolved |
| `0x0FA48` | `0x4204` | `0x52B8A8` | 13 course scorecards × `0x514` | Confirmed mapping; per-hole fields Inferred |
| `0x13C4C` | `0x210` | `0x52FAB0` | one current-round record | Save/load Confirmed; live writer Inferred/Unresolved |
| `0x13E5C` | `0x9060` | `0x52FCC0` | 70 × `0x210` | Inferred character/caddie table |
| `0x1CEBC` | `0x19CC` | `0x538D20` | 13 × 4 × `0x7F` | Inferred season/course progress |
| `0x1E888` | `0x8F0` | `0x53A6F0` | block | Inferred shop/inventory/settings |
| `0x1F178` | `0x18` | `0x53AFE0` | block | Inferred options |
| `0x1F190` | 4 | computed | XOR checksum | Confirmed |

The new-save initializer `MENU FUN_00543390` allocates the same `0x1F194` buffer and initializes
the same regions: `0x1EC` six u16 flags, `0x1F8` the `0xF730` table (5 × 14 × `0x388`), the
`0xF928`/`0xFA48` areas, the 13 × `0x514` course records, the one `0x210` record, the 70 ×
`0x210` table, the 13 × 4 × `0x7F` table, and the `0x8F0`/`0x18` blocks; the checksum word is
left to the save path. Its field defaults (e.g. `+0x3E = 300`, `+0x40 = 1.0f`, `+0x59 = 0x12`, `+0x5A = 0xFF`) are
record defaults, not play-data values; the exact record semantics are owned by the
characters/caddies/courses/progression workstreams.

## Profile, inventory, unlocks, stats, round, scorecard

- **Profile / points**: `0x0000`–`0x007B` is the 124-byte slot header the load menu reads.
  `+0x0001`–`+0x000C` is the 12-byte profile name copied from `0x51BE51`; the name-entry
  function `FUN_00546330` writes the entered name there. The seeded save's name is blank/
  space-padded and is not ASCII, so the glyph-table encoding still needs a non-blank sample.
  `+0x7C` is a u32 points/currency value (0 in the baseline, 1000 in the edited variant).
  The 24 one-byte character relation/love levels at `+0x5A` are inside the header.
- **Inventory / unlocks**: `+0x80`–`+0xBA` is exactly 59 bytes, matching the 59 shop items.
  The seeded save is all `0x01` there. The 24-entry u16 arrays at `+0x11C`/`+0x134`/`+0x164`/
  `+0x17C`/`+0x1AC` are candidate character/course unlock/stat tables (24 characters,
  12/13 courses). Bit-level meanings belong to `03-characters`, `05-equipment`,
  `06-shop-items`, and `10-progression`.
- **Stats**: `+0x13E5C` is 70 records of `0x210`; each is initialized with flags/defaults and
  looks like a per-character/caddie/opponent record. `+0x1F8` is 5 × 14 records of `0x388`
  (candidate course/tee/equipment table).
- **Round-in-progress**: `+0x13C4C` is a single `0x210` record; `FUN_00550DA0` saves it and
  `FUN_0054F500` restores it. No captured save has a non-baseline value here and no live
  writer was located, so its field semantics remain inferred.
- **Scorecard/hole history**: `+0xFA48` is **Confirmed** as 13 course records of `0x514`
  (exactly `0x4204` bytes). `OFFMN FUN_005827E0` copies the live `0x511FC0` result block into
  `0x52B8A8 + course*0x514` after a round; `SYSTEM FUN_002E1BD0` copies it back before a
  round. Each record contains 19 × `0x1C` hole/summary entries at +0, a `u32` timestamp at
  `+0x214`, a `u16` at `+0x218`, 10 × `0x4C` player rows at `+0x21A` (ending at +0x512),
  and a final `u16` at +0x512.
- **Season/course progress**: `+0x1CEBC` is 13 × 4 records of `0x7F`, matching 13 courses ×
  4 seasons.
- **Shop/inventory/settings**: `+0x1E888` (`0x8F0`) and `+0x1F178` (`0x18`) are zero-initialized
  blocks; their exact fields are unresolved.

## Observed save variants

Only three distinct `saveN` contents exist across the inspected run directories:

| SHA-256 prefix | Count | Content |
|---|---|---|
| `61572c00…` | 856 | all-zero empty slot (`save2`–`save5`) |
| `cbdfdcc7…` | 207 | seeded profile (`save1`) |
| `044a0723…` | 7 | seeded profile with `0x7C` = 1000 and a stale checksum |

`fps-seeded-check`, `fps-cmsar-swing-attribution`, `tour-shot2-20261207`, and
`systematic-shot2-20261207` all have the same `save1` hash `cbdfdcc7…`. The tournament/shot runs
did **not** write a new save, so no naturally-saved in-progress round or scorecard exists in
these artifacts.

## Verification commands

```
py -3 docs/superpowers/re/11-save/tools/verify_checksum.py \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save1 \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save2 \
  port/work/clean/pinch-hitter-profile-load-confirm-20261204/mc0/BASCUS-97401/save1

py -3 docs/superpowers/re/11-save/tools/diff_two_saves.py \
  port/work/clean/fps-seeded-check/mc0/BASCUS-97401/save1 \
  port/work/clean/pinch-hitter-profile-load-confirm-20261204/mc0/BASCUS-97401/save1
```

## Open gaps

1. **Profile name encoding**: the name field is `+0x0001`–`+0x000C`, copied from `0x51BE51`
   (the target of name-entry `FUN_00546330`). The baseline is blank/space-padded and no ASCII,
   UTF-16LE, Shift-JIS, or default-glyph-name sequence matched it. A natural save with an
   entered name is needed to decode the game's glyph-table encoding; the field location is no
   longer a gap, the encoding is.
2. **Record semantics**: the region boundaries are confirmed, but the exact fields inside the
   5 × 14 × `0x388` table, the 70 × `0x210` table, the 13 × `0x514` course records, and the
   `0x8F0` block need the owning content workstreams (characters, caddies, courses, equipment,
   progression).
3. **Round/scorecard persistence**: `+0xFA48` is now confirmed as the 13-course scorecard
   store and the `+0x13C4C` save/load mapping is confirmed, but no save was written after a
   round started and no live writer of `+0x13C4C` was located. A natural in-progress save
   (or a controlled save + reload from a game run) is required to verify field values.
4. **Checksum edit discipline**: the 1000-point variant is checksum-stale; any future edit tool
   must recompute `FUN_00543F80` before treating a card as valid.
5. **Card deserializer**: resolved as `FUN_0054F500`, called by the save/load controller
   `FUN_0054CD40` after a successful slot read. It is the inverse of the `FUN_0054F4F0`
   global/work-buffer serializer; `FUN_00550DA0` is the file-format serializer. The remaining
   uncertainty is the `+0x50` work-buffer header and the exact load-buffer pointer wiring,
   not the field mapping.
