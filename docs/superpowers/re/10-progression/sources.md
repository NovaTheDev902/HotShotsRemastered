# Progression sources and evidence (row 10)

This file records where every non-obvious claim in `README.md` and `unlocks.csv`
comes from. All work is static: no game was executed, no replay was started, and no
memory card was modified.

## Address convention

Guest virtual addresses. Overlay load addresses:

- SYSTEM `0x22CC80`
- MENU / GAME / MOVIE `0x53CD80`
- OFFMN / ONMN `0x55FB80`

Decompiled files are under
`Full Disassembly/04-overlays/<OVERLAY>/decompiled-all/`. Function names are the
Ghidra `FUN_<address>` names. A call shown as `func_0x...` in a decompiled file is a
cross-overlay import; the same function is named `FUN_...` in its own overlay.

## Core evidence table

| Function | Overlay / address | What was verified |
|---|---|---|
| `FUN_00546330` | MENU `0x00546330` | Compares the profile name with `0x0055C9A8`; on match calls OFFMN `FUN_0058FE00`. The AFGSHA bytes decode to `20 25 26 32 27 20`. |
| `FUN_0058FE00` | OFFMN `0x0058FE00` | Twelve calls: `F870`, `F8F0(4)`, `F990(4,3)`, `F9F0(4)`, `FA40(4)`, `F7F0`, `F7B0`, `F830`, `F720(4)`, `FA90`, `FD60`, `FD90(1)`. |
| `FUN_0058F870` | OFFMN `0x0058F870` | Loops 24 (`0x18`); calls `FUN_002E5A60(0x51BED0,id,1)` and 300 `FUN_002E3FB0(0x51C050,id)` per id. |
| `FUN_0058F8F0` | OFFMN `0x0058F8F0` | Loops 10; calls `FUN_002E55C0(0x51BED0,id,param)`; if param == 4, 300 `FUN_002E40D0(0x51C050,id)` per id. |
| `FUN_0058F990` | OFFMN `0x0058F990` | Loops 8; calls `FUN_002E5330(0x51BED0,id,4,3)`. |
| `FUN_0058F9F0` | OFFMN `0x0058F9F0` | Loops 8; calls `FUN_002E54B0(0x51BED0,id,4)`. |
| `FUN_0058FA40` | OFFMN `0x0058FA40` | Loops 13 (`0xd`); calls `FUN_002E54F0(0x51BED0,id,4)`. |
| `FUN_0058F7F0` | OFFMN `0x0058F7F0` | Loops 13; calls `FUN_002E5530(0x51BED0,id)`; body missing. |
| `FUN_0058F7B0` | OFFMN `0x0058F7B0` | Loops 13; calls `FUN_002E5560(0x51BED0,id)`; body missing. |
| `FUN_0058F830` | OFFMN `0x0058F830` | Loops 13; calls `FUN_002E5590(0x51BED0,id)`; body missing. |
| `FUN_0058F720` | OFFMN `0x0058F720` | Loops 59 (`0x3b`); id `0x3a` waits for `FUN_002E4EE0(0x51BED0)==0`; every other id gets `FUN_002E52A0(0x51BED0,id,4)`. |
| `FUN_0058FA90` | OFFMN `0x0058FA90` | Sets shop items `0x24`/`0x25` to 4; writes a bit run in `0x51C030` ending at bit `0x52`; also touches `0x51BED0`. |
| `FUN_0058FD60` | OFFMN `0x0058FD60` | `bRam0051C03B = bRam0051C03B \| 7`. |
| `FUN_0058FD90` | OFFMN `0x0058FD90` | Loops 24; calls `FUN_002E5800(0x51BED0,id,0)` and, if arg != 0, `FUN_002E5800(...,id,1)`. |
| `FUN_0058EE00` | OFFMN `0x0058EE00` | Six input letters are converted by `FUN_002E1030` and compared against codes generated from the 8-byte records at `0x005BF4C0`; on a match calls `FUN_0058F090`. |
| `FUN_0058F090` | OFFMN `0x0058F090` | Nine cases (0..8); each writes the field listed in the password table below. |
| `FUN_002E5A60` | SYSTEM `0x002E5A60` | Character byte at `+0xA0+id`; reads/writes low/high nibbles; constants `DAT_0032BB70=2`, `DAT_0032BB78=2`; `param=1` sets both nibbles to `max(2,current low)`. |
| `FUN_002E52A0` | SYSTEM `0x002E52A0` | Shop item `+0x04+id`; value is `max(current,param)`; when the new value is >3 and id is 1..24, calls `FUN_002E5A60(id-1,1)`. |
| `FUN_002E5330` | SYSTEM `0x002E5330` | Club `+0x40+id` availability and `+0x48+id` class; class constant `DAT_0032BB48=1`, with param `3` raising it to 3. |
| `FUN_002E54B0` | SYSTEM `0x002E54B0` | Ball `+0x50+id`; value is `max(current,param)`. |
| `FUN_002E54F0` | SYSTEM `0x002E54F0` | Course `+0x58+id`; value is `max(current,param)`. |
| `FUN_002E55C0` | SYSTEM `0x002E55C0` | Caddie `+0x8C+id`; `+0x96+id` secondary becomes 0 below 4 and 1 at 4 (id range 0..9). |
| `FUN_002E5800` | SYSTEM `0x002E5800` | Character arrays: `+0xB8+id` when arg 0, `+0xD0+id` when arg 1; value is `max(current,1)` (constant `DAT_0032BB58=1`). |
| `FUN_002E5110` | SYSTEM `0x002E5110` | Shop availability test: true when `+0x04+id > 3`. |
| `FUN_002E57A0` | SYSTEM `0x002E57A0` | Character availability test: true when `+0xA0+id != 0`. |
| `FUN_002E4F70` | SYSTEM `0x002E4F70` | Club class/availability read at `+0x48+id`. |
| `FUN_002E41D0` | SYSTEM `0x002E41D0` | Character love read at `0x51C050+0xF7EC+2*id`; `<5` → 0, `<10` → 1, else 2. |
| `FUN_005827E0` | OFFMN `0x005827E0` | Round-completion path calls `FUN_002E43F0(0x51C050,index)` when `bRam0051BC90==0`; exact index mapping unresolved. |
| `FUN_0054F4F0` | MENU `0x0054F4F0` | Copies `0x51BED0` block, `0x51C030` (11 bytes), `0x51C03B`, `0x51C040`, `0x51C050` into a profile structure. |
| `FUN_0054F500` | MENU `0x0054F500` | Writes the same fields back to the globals. |
| `FUN_005543E0` | MENU `0x005543E0` | Reads `0x51C030`; after a selection calls `FUN_00549840(...,index+0xC9)` and sets the corresponding bit; also branches on `bRam0051BE9C` stage 3/6. |
| `FUN_00592600` | OFFMN `0x00592600` | Loops 51 (`0x33`) entries from `DAT_005BBA40`; if the entry's `0x51C030` bit is set, adds it to a menu list. |
| `FUN_005929B0` | OFFMN `0x005929B0` | Tests `bRam0051C03B & 2` and adds menu entry `0x5BBD20`. |
| `FUN_00663B30` | GAME `0x00663B30` | Increments `iRam0051BEA0`; at 100 sets the completion event (`uVar4=0x14`), not the stage advance. |
| `FUN_0067B8B0` | GAME `0x0067B8B0` | Advances `bRam0051BE9C` when the stage completes (next index < 10) and resets `uRam0051BEA0`; sets `uRam0051BC9A` at stage 9. |
| `FUN_00662190` | GAME `0x00662190` | Loads result assets per `bRam0051BE9C` (`result/gr_...`). |
| `FUN_0066AA10` | GAME `0x0066AA10` | Uses `iRam0051BEA0` (progress) in the result/score path. |
| `FUN_0067E2A0` | GAME `0x0067E2A0` | Caddie voice tier = `((rand >> 8) % (love+1)) + 1`; love 0→tier 1, love 2→tiers 1..3. |

## AFGSHA call map

`FUN_0058FE00` is 12 calls, in this order. The field column is what the callee writes,
not a guess from the name.

| # | Call | Loop / argument | Field effect | Confidence |
|---:|---|---|---|---|
| 1 | `FUN_0058F870()` | 24 chars | `+0xA0+id` nibbles; 300 love increments | Confirmed |
| 2 | `FUN_0058F8F0(4)` | 10 caddies | `+0x8C+id=4`, `+0x96+id`; 300 love increments | Confirmed |
| 3 | `FUN_0058F990(4,3)` | 8 clubs | `+0x40+id=4`, `+0x48+id=3` | Confirmed |
| 4 | `FUN_0058F9F0(4)` | 8 balls | `+0x50+id=4` | Confirmed |
| 5 | `FUN_0058FA40(4)` | 13 courses | `+0x58+id=4` | Confirmed |
| 6 | `FUN_0058F7F0()` | 13 courses | `FUN_002E5530` unknown field | Unresolved |
| 7 | `FUN_0058F7B0()` | 13 courses | `FUN_002E5560` unknown field | Unresolved |
| 8 | `FUN_0058F830()` | 13 courses | `FUN_002E5590` unknown field | Unresolved |
| 9 | `FUN_0058F720(4)` | 59 items | `+0x04+id=4`; item 58 special | Confirmed |
| 10 | `FUN_0058FA90()` | items 36/37 + bits | `0x24/0x25=4`; `0x51C030` bits | Confirmed writes |
| 11 | `FUN_0058FD60()` | — | `0x51C03B \|= 7` | Confirmed |
| 12 | `FUN_0058FD90(1)` | 24 chars | `+0xB8+id`, `+0xD0+id = max(1,current)` | Confirmed writes |

## Password table

- Table start: OFFMN `0x005BF4C0`.
- Record: 8 bytes `{u32 seed, u8 type, u8 pad, u16 arg}`.
- Terminator: seed 0 at `0x005BF7F0`.
- Code generation: MSVC LCG `s = s*0x343FD + 0x269EC3`, `((seed>>3)&3)+2` advances per
  letter, letter = `'A' + ((s>>16)&0x7FFF) % 26`.
- Check routine: `FUN_0058EE00`; effect switch: `FUN_0058F090`.
- The 102 codes, table addresses, types, args, and in-game messages are in
  `passwords.csv`. `dump_passwords.py` regenerates them; the verifier checks all 102
  addresses and the terminator.
- The 59 item names in ID order, their category, type-0 password (if any), and
  AFGSHA treatment are in `shop_items.csv`; the verifier checks the 0..58 IDs and the
  name order against SYSTEM `0x32BDC0`.

### Password type → field

| Type | Count | Case write | Field |
|---|---:|---|---|
| 0 | 32 | `FUN_002E52A0(0x51BED0,arg&0xFF,2)` | shop item `+0x04+id = max(current,2)` |
| 1 | 14 | `FUN_002E53F0(0x51BED0,arg&0xFF,2)` | club `+0x40+id`; class from `arg>>8` (field inferred; `FUN_002E53F0` body missing) |
| 2 | 6 | `FUN_002E54B0(0x51BED0,arg&0xFF,2)` | ball `+0x50+id` |
| 3 | 8 | `FUN_002E54F0(0x51BED0,arg&0xFF,2)` | course `+0x58+id` |
| 4 | 7 | `FUN_002E55C0(0x51BED0,arg&0xFF,2)` | caddie `+0x8C+id` |
| 5 | 1 | `FUN_0058FD90(0)` | first character array `+0xB8+id` only |
| 6 | 1 | direct | `0x51BE9C = stage-1` clamped to [0,9]; `0x51BEA0=0` |
| 7 | 1 | direct | `0x51BAB0=1` |
| 8 | 32 | `FUN_002E57A0`/`FUN_002E41D0` (chars) or `FUN_002E5270`/`FUN_002E4230` (caddies) | availability check first; love loop until level 2 |

The type-5 distinction is code-confirmed: `FUN_0058F090` case 5 calls
`FUN_0058FD90(0)`, and `FUN_0058FD90` only calls `FUN_002E5800(...,1)` when its
argument is non-zero. AFGSHA calls `FUN_0058FD90(1)`, so it sets both arrays.

## Persistent fields

All offsets are relative to the `0x51BED0` block unless stated otherwise.

| Field | Meaning | Written by | Confidence |
|---|---|---|---|
| `+0x04+id` (id 0..58) | shop-item availability | `FUN_002E52A0`, `FUN_0058F720` | Confirmed |
| `+0x40+id` (0..7) | club availability | `FUN_002E5330` | Confirmed |
| `+0x48+id` (0..7) | club class | `FUN_002E5330` | Confirmed |
| `+0x50+id` (0..7) | ball availability | `FUN_002E54B0` | Confirmed |
| `+0x58+id` (0..12) | course availability | `FUN_002E54F0` | Confirmed |
| `+0x8C+id` (0..9) | caddie availability | `FUN_002E55C0` | Confirmed |
| `+0x96+id` (0..9) | caddie secondary (0 below 4, 1 at 4) | `FUN_002E55C0` | Confirmed |
| `+0xA0+id` (0..23) | character availability/costume nibbles | `FUN_002E5A60` | Confirmed writes; nibble roles inferred |
| `+0xB8+id` (0..23) | first character array | `FUN_002E5800` | Confirmed writes; semantics unresolved |
| `+0xD0+id` (0..23) | second character array | `FUN_002E5800` | Confirmed writes; semantics unresolved |
| `0x51BAB0` | shop-sale flag | type 7 password | Confirmed write |
| `0x51BE9C` | tournament stage | type 6 password; GAME result code | Confirmed field; exact rewards row 09 |
| `0x51BEA0` | tournament progress 0..100 | GAME result code; type 6 reset | Confirmed field |
| `0x51C030` | 83-bit course/gallery bitmap | `FUN_0058FA90`, `FUN_005543E0` | Confirmed field; per-bit map unresolved |
| `0x51C03B` | three progress bits | `FUN_0058FD60` | Confirmed write; meaning unresolved |
| `0x51C050` | love array | `FUN_002E3FB0`, `FUN_002E40D0`, `FUN_002E43F0` | Confirmed array; exact normal gain unresolved |

Save persistence is proven at the block level: `FUN_0054F4F0` copies `0x51BED0`
through the profile fields and `FUN_0054F500` writes them back, including
`0x51C030` (11 bytes), `0x51C03B`, `0x51C040`, and `0x51C050`. The exact memory-card
byte offsets belong to row 11 (`11-save`), not this file.

## Roster/count sources

| Roster | Source | Count |
|---|---|---:|
| Characters | SYSTEM `0x32BC40` pointer table | 24 |
| Caddies | SYSTEM `0x32BCA0` | 10 |
| Named selectable courses | SYSTEM `0x32BCD0` | 13 |
| Clubs | SYSTEM `0x32BD10` | 8 |
| Balls | SYSTEM `0x32BD30` | 8 |
| Shop items | SYSTEM `0x32BDC0` | 59 |
| Classes | SYSTEM `0x32BEB8` | 3 (B/A/Special) |
| Cup/trophy containers | `GE/CUP` | 54 XB files (`CUP010.XB`..); mapping to stages unresolved |

The table extraction is reproducible with `tools/build_inventory.py`; the verifier
compares the CSV target order to these five pointer tables.

## Missing bodies / unresolved code

No `.c` file exists in `decompiled-all` for these functions used by the unlock
paths. The symbol/address may exist in the CSV maps, but the behavior cannot be
quoted from decompiled source:

- SYSTEM `FUN_002E3FB0` (character love increment; called 300× in AFGSHA)
- SYSTEM `FUN_002E40D0` (caddie love increment; called 300× in AFGSHA)
- SYSTEM `FUN_002E4230` (caddie love read; used by the type-8 caddie loop)
- SYSTEM `FUN_002E43F0` (normal love gain; called from `FUN_005827E0`)
- SYSTEM `FUN_002E4EE0` (shop-item 58 wait)
- SYSTEM `FUN_002E5240` (13-entry course check used by `FUN_005543E0`)
- SYSTEM `FUN_002E5270` (caddie availability read for type 8)
- SYSTEM `FUN_002E5530`, `FUN_002E5560`, `FUN_002E5590` (three 13-course flags in
  AFGSHA)
- SYSTEM `FUN_002E53F0` (club availability for type 1; the AFGSHA path uses
  `FUN_002E5330`, which is present)

The caddie README independently records that `FUN_002E4230`/`FUN_002E5270` are
missing. Treat the exact caddie thresholds and the three course flags as open, not
as inferred numbers.

## What is not claimed

- No live purchase, no live AFGSHA entry, no live password entry, no live love gain.
- No exact cup/trophy mapping; `GE/CUP` is only referenced.
- No per-bit `0x51C030` table; the 51-entry table at `0x005BBA40` is named, not
  decoded into a per-course list here.
- No rank table. `PC_HONOR`/`CA_HONOR` are voice banks, not rank.
- No claim that courses 14/15 are selectable; that is row 01's resolution.
- No claim that the 11 capsule items unlock gameplay; only their shop-item presence
  and rare-sighting descriptions are confirmed.

## Verification

```text
py -3 docs/superpowers/re/10-progression/tools/verify_inventory.py
PASS
```

The verifier is independent of the builder. It checks:

1. 199 unlock rows, 102 password rows, 59 shop-item index rows, exact columns, unique ids.
2. Exact category counts, exact password-type counts.
3. Every password table address is `0x5BF4C0 + 8*i`; the terminator at
   `0x5BF7F0` has seed 0.
4. All 102 password codes in `unlocks.csv` match `passwords.csv`.
5. Character/caddie/course/club/ball target order matches SYSTEM tables.
6. `FUN_0058FE00` contains all 12 calls.
7. The loop bounds/field writes in the AFGSHA sub-functions, `FUN_0058F090`'s
   cases 0..8, the progress fields, the MENU save-copy routines, the name check,
   and the SYSTEM field functions.
8. `GE/CUP`, `SND/PC_HONOR`, `SND/CA_HONOR`, and representative `CRS` files exist.
