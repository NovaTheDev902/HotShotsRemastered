# Shop, item, and coupon flow (static)

**Status:** source-backed from the OFFMN/MENU/SYSTEM decompilation and the
extracted `ZZBIN` binaries. No game run, no shop screen capture. Every claim
below is marked **Confirmed** (read directly in a function/data table) or
**Inferred** (consistent with the code, not yet exercised).

## Source map

| Layer | Address / file | Role |
|---|---|---|
| Shop entry | OFFMN `0x5A3940` | Builds the shop object, loads `menu/m_menu1/menu14.xb`, calls the catalog initializer. |
| Catalog loader | OFFMN `0x5A9730` | Wires the catalog into the shop object and reads the wallet. |
| Catalog builder | OFFMN `0x5A8700` | Copies `DAT_005BC1B0` into the 144-slot table and applies unlock gates. |
| Shop renderer | OFFMN `0x5A3E30` | 8 pages x 18 slots (6 rows x 3 columns), item names, descriptions, state text. |
| Purchase state machine | OFFMN `0x5A6740` | Price check, points helper (inferred spend), inventory write, sold-out state. |
| Selection/description update | OFFMN `0x5A4EC0` | Maps a selected slot to its description message and club-set state. |
| Bulk state-2 apply | OFFMN `0x5A9BA0` | Walks all 144 entries; applies state 2 entries to the inventory (**Inferred: bulk owned/unlock apply**). |
| Coupon prompt | OFFMN `0x5A00C0` | Count-aware "Use Pinch-Hit Coupon" prompt (message `0x555EE0[0x65]`). |
| Password check | OFFMN `0x58EE00` | Validates a 6-letter password. |
| Password effects | OFFMN `0x58F090` | Switch on types 0-8; writes the item/club/ball/course/caddie/love/sale state. |
| Unlock-all inventory | OFFMN `0x58F720` | Loops IDs 0-0x3A; coupon count is incremented to the cap. |
| Profile load/save | MENU `0x54F4F0` / `0x54F500` / `0x550DA0` | Moves the 59-byte item table and coupon count between the profile record and live globals. |
| Text tables | MENU `0x555EE0` (170 msgs), `0x554E20` (300-entry window; full table modulo `0x2A7` = 679) | Shop UI strings and item descriptions; shop descriptions stop at `0x11C`. |
| Name tables | SYSTEM `0x32BDC0` (59 items), `0x32BD10` (8 clubs), `0x32BD30` (8 balls), `0x32BCD0` (13 courses), `0x32BCA0` (10 caddies) | Per-type name lookup. |

## 1. Shop entry and catalog build

**Confirmed** — `FUN_005A3940`:

1. Calls `func_0x00234BE0(0x4FF880, 0x5C09E0)`. The path string at OFFMN
   `0x5C09E0` is `menu/m_menu1/menu14.xb` (the shop's 2D/model asset file).
2. Calls `FUN_005A9730`, then frees the path buffer with `0x234D10`.
3. `FUN_005A9730` calls `FUN_005A8700(param+0xE4, param+0xD9)`, reads the
   wallet with `SYSTEM 0x2E4A60(0x51BED0)` into `+0xB8`, and sets:
   `+0xA8 = 8` (pages), `+0x9C = +0xA0 = +0xA4 = 0` (column, row, page),
   `+0xB0 = +0xB4 = 0`, `+0xBC = 0`.

**Confirmed** — `FUN_005A8700`:

- Copies `0x5A` iterations of `0x20` bytes = `0xB40` bytes = **144 records x
  0x14** from `OFFMN DAT_005BC1B0` into `param+0xE4`.
- Loads 24 character-loyalty counters from `0x51C050` via `0x2E41D0`, and 13
  course/round counters from a `0x11A8`-stride table based at `0x51C374`
  (with `0x51CE0C` and `0x51D194` fields). `bRam0051BE9C` is the progress
  value used by many gates; it behaves like a player level, but that meaning is
  **Inferred**, not proven here.
- If `cRam0051BAB0 == 1` (sale active), the price at record `+0x08` is written
  as `(price / 10) * 8` — a **20% reduction**.
- Sets each record's state from the item-status helpers (`0x2E4EA0` for items,
  `0x2E5000` for caddies, `0x2E4FD0` for courses, `0x2E4FA0` for balls,
  `0x2E4F40` for clubs). The initial table state is 0; the builder changes it
  to 1/2/3/4 using the gates in section 7.

## 2. Catalog record layout

**Confirmed** — the record at `obj+0xE4 + slot*0x14`:

| Offset | Size | Meaning |
|---:|---:|---|
| `+0x00` | u8 | type: `0` club, `1` ball, `2` course, `3` caddie, `4` item, `5` empty |
| `+0x01` | u8 | initial state (0 in the static table; replaced at runtime) |
| `+0x04` | u32 | inventory/target id (character index for costumes, item id otherwise) |
| `+0x08` | u32 | price in points (sale writes `(price/10)*8`) |
| `+0x0C` | u32 | stack/gate count; **99** is the coupon's repeatable marker, non-99 entries are marked sold out after one purchase |
| `+0x10` | u32 | name/display id, indexing the per-type SYSTEM table |

The `0x5A * 0x20` copy and the 144 x `0x14` record size are both confirmed:
`0x5A * 0x20 = 0xB40 = 0x90 * 0x14`.

**Confirmed** — `FUN_005A3E30` selection index:

```
slot = (column + row * 6 + page * 0x12) * 0x14
       + obj + 0xE4
```

`column = +0x9C`, `row = +0xA0`, `page = +0xA4`; 6 rows x 3 columns per page,
8 pages = 144 slots. The renderer calls `FUN_005A78E0` for each visible slot.

**Confirmed** — name lookup by type:
`0x2F3CB0` (items), `0x2F3BC0` (clubs), `0x2F3C00` (balls), `0x2F3B90`
(courses), `0x2F3B60` (caddies). The shop's prompt/state text comes from
`FUN_00554D30`:

- `0x9B` = "I'm sorry", `0x9C` = "Out of stock.", `0x9D` = "Sold out.",
  `0x9E` = "Interested?", `0x9F` = "See you soon!", `0xA1`/`0xA2` = item name /
  "item name (You have %d)", `0xA3`/`0xA4`/`0xA5` = club/ball/caddie forms.

**Confirmed** — item/costume description message ids from `FUN_005A4EC0`:

| Type | Message base | Formula |
|---|---:|---|
| club | `0x4A` | `0x4A + 2*inv_id` (base class; class-upgrade branches use `0x112`/`0x11C`) |
| ball | `0x5A` | `0x5A + 2*inv_id` |
| course | `0x6A` | `0x6A + 2*inv_id` |
| caddie | `0x88` | `0x88 + 2*inv_id` |
| item | `0x9C` | `0x9C + 2*inv_id` |

`FUN_00544910` indexes `0x554E20` with `id % 0x2A7` and fills the two-line
description widget; the full table has 679 entries, and the saved 300-entry
window covers the shop's highest id (`0x11C`). `items.csv`/`catalog.csv` use
this mapping; the text was cross-checked against the extracted messages (for
example item 1, Phoebe's costume, uses `0x9E` and reads "Add Phoebe's costume
to your selection.").

## 3. Purchase flow

**Confirmed** — `FUN_005A6740`, state `+0x40 == 2`, confirm flag `+0x108 == 1`:

1. Recompute the selected slot with the formula above.
2. `price = *(u32*)(slot + 0xE4 + 0x08)`; store it at `obj+0xBC`.
3. **Inferred wallet spend:** `SYSTEM 0x2E4A70(0x51BED0, price)` is the points
   helper paired with the `0x2E4A60` read; both are SYSTEM gaps in the saved
   decompilation, so the subtract itself is inferred. `obj+0xB8` (the points
   value read at shop entry) is decremented in the same animation loop.
4. If `*(u32*)(slot + 0xE4 + 0x0C) != 99`, write `state = 4` at `+0xE5`.
5. Dispatch on the type at `+0xE4`:

| Type | Inventory write |
|---:|---|
| `4` item | `0x2E52A0(0x51BED0, inv_id)`; if `count == 99`, instead `0x2E4EE0` increments the coupon count, `0x2E4ED0` reads it, and at 99 the slot becomes state 4 and the item byte is set |
| `3` caddie | `0x2E55C0(0x51BED0, inv_id)` |
| `2` course | `0x2E54F0(0x51BED0, inv_id)` |
| `1` ball | `0x2E54B0(0x51BED0, inv_id)` |
| `0` club | `0x2E4F70` reads the current set count, `0x2E53F0(...,4)`, `0x2E5410(..., count+1)` |

6. `FUN_005A4EC0` updates the selected slot's description/club state;
   `FUN_005A9BA0` later walks all 144 entries and applies state 2 entries
   (`Inferred`: bulk owned/unlock application).

The `+0x40` state machine also has `0` (entry), `1` (scroll animation),
`3`/`4` (confirmation/exit animations), and `5`-`9` (post-purchase messages);
only state 2 performs the transaction.

## 4. Inventory and profile storage

**Confirmed** — live globals:

- `0x51BED0`: catalog base/pointer used by all `0x2E4xxx` helpers.
- `0x51BED4`: 59-byte item table, one byte per item id 0-58.
- `0x51BF0E`: coupon item byte (id `0x3A`); prior `PINCH-HIT.md` trace, and
  saved hub/Tournament dumps had value 2 there. Not independently re-read here.
- `0x51BF0F`: coupon count (cap 99); read by `FUN_0054F4F0`; saved dumps had 0.

**Confirmed** — MENU profile copy:

- `FUN_0054F4F0` copies live globals into the profile object:
  `obj+0xCC = uRam0051BED0`, `obj+0xD0[0..58] = 0x51BED4[0..58]`,
  `obj+0x10B = uRam0051BF0F`.
- `FUN_0054F500` is the reverse (profile object -> live globals).
- `FUN_00550DA0` is the save-back mirror (`PINCH-HIT.md` already records the
  same offsets: `0x4C` -> `0x51BE9C`, `0x58` -> `0x51BEA8`, and the item/coupon
  block at `0xCC`/`0xD0`/`0x10B`).

The exact memory-card record checksum is outside this owner's scope; the
59-byte table and count offsets are the shop's save contract.

## 5. Coupon chain

**Confirmed** — the 102-entry table at OFFMN `0x5BF4C0`, 8-byte records
`{u32 seed, u8 type, u8 pad, u16 arg}`, terminated by `seed == 0`.

- `FUN_0058EE00` validates a typed 6-letter code; `FUN_0058F090(param_1,
  param_2)` applies the effect.
- Effect types:
  - `0`: `0x2E52A0(0x51BED0, arg&0xFF, 2)` — display a shop item.
  - `1`: `0x2E53F0(...,2)`; high byte 2/3 selects the A/Special class in the
    message (confirmed by the generated `Big Air (A-class)` / `Big Air
    (Special)` rows); `0x2E4F70` checks the current club-set count.
  - `2`: `0x2E54B0` (ball); `3`: `0x2E54F0` (course); `4`: `0x2E55C0` (caddie).
  - `5`: `FUN_0058FD90(0)` — all VS characters confrontable.
  - `6`: `0x51BE9C = clamp(0x51BE9C-1, DAT_005BBAC8, DAT_005BBAD0)`;
    `0x51BEA0 = 0` — tournament stage down.
  - `7`: `uRam0051BAB0 = 1` — 20% shop sale.
  - `8`: love loop (`0x2E3FB0`/`0x2E40D0`) until the character/caddie count is
    at least 2.
- `FUN_0058F720` is the unlock-all helper: for IDs `0..0x3A`, writes item
  inventory with `0x2E52A0`; for `0x3A` it increments the coupon count with
  `0x2E4EE0` until the cap.
- Coupon count readers/spenders: `0x2E4ED0` (read), `0x2E4EE0` (increment),
  `0x2E4F10` (spend). `FUN_0059B070` is the round-settings widget-read spend
  path recorded in `PINCH-HIT.md`; `FUN_005A00C0` builds the count-aware prompt
  from `0x555EE0[0x65]`.

`coupons.csv` contains all 102 codes, table addresses, seeds, types, args,
effect APIs, target names, and catalog prices where applicable. Counts:
32 shop items, 14 club sets, 6 balls, 8 courses, 7 caddies, 32 love-ups,
1 VS-all, 1 tournament-stage-down, 1 sale.

## 6. Sale

**Confirmed** — `FUN_0058F090` type 7 sets `uRam0051BAB0 = 1`. The catalog
builder `FUN_005A8700` checks that flag and writes `(price/10)*8` at `+0x08`
(20% off). The catalog's base prices are the non-sale values in
`catalog.csv`; a sale run would show the reduced values.

## 7. Unlock gates

**Confirmed** — `FUN_005A8700` only promotes a record to state 2 when the
item-status helper returns 1 (available) **and** the switch condition for its
inventory id is met. The exact stat names behind the `iStack_*` counters are
not yet mapped; the thresholds below are read from the decompiled switch. In
this list, "level" means `bRam0051BE9C`, a progress value that behaves like a
player level; that label is **Inferred**.

- Items/type 4:
  - `0x00` Mini-golf 2: player level > 6.
  - `0x01` Phoebe's costume: > 3; `0x02` Mike's: > 7.
  - `0x03`-`0x16` (most costumes): character loyalty count == 2.
  - `0x0D` Mel: level > 1; `0x13` Toni: > 2.
  - `0x19` Capsule 01: course/round counter `iStack_b9c` > 4; `0x1A`-`0x23`
    capsules: their respective counters > 9 or > 4.
  - `0x20`-`0x31` feature items: level or counter thresholds (for example
    `0x28` requires level != 0; `0x2D` Replay Cam A > 2).
  - `0x32` Hot Tip 1: no level gate. `0x33`-`0x36` Hot Tip 2-5 require the
    previous Hot Tip's status == 4.
  - `0x37`/`0x38`/`0x39` menu characters: level > 0/> 2/> 4.
  - `0x3A` coupon: coupon count < 99; at 99 state 4.
- Caddies/type 3: `0x02` level > 5, `0x04` > 4, `0x05` > 3, `0x06` > 8,
  `0x07` > 6, `0x08` > 5, `0x09` > 8.
- Courses/type 2: `0x01` > 4, `0x02` > 4, `0x03` > 9, `0x04` > 9, `0x06` > 9,
  `0x07` > 9, `0x08` > 4, `0x09` > 4 (course/round counters, not the same
  variable as the player level).
- Balls/type 1: `0x01` level != 0, `0x02` > 1, `0x03`/`0x04` > 3, `0x05` > 7,
  `0x06` > 2, `0x07` always.
- Clubs/type 0: a four-step ladder on the club-set count (`0x2E4F70`) and the
  player level; for example `inv 6` count 0 -> level > 1, count 1 -> > 6,
  count 2 -> > 8, count 3 -> state 4. The five club entries use the same
  pattern with different thresholds.

## 8. Unresolved

- **`stack_or_gate` (record `+0x0C`)**: 99 is confirmed as the coupon's
  repeatable/stack marker (`FUN_005A6740` and `FUN_005A3E30` special-case it).
  Values 28-96 on the other records are **not** store stock: a non-99 purchase
  always writes state 4. They may be a max-owned count or an unlock/count
  field; the static code gives no read other than the `!=99` test.
- **Ratchet's costume / Jak's costume** (item ids 23/24): names exist in
  SYSTEM `0x32BDC0`, but there is no catalog slot; their description messages
  `0xCA`-`0xCD` are blank. Likely cut/secret content, not sold in this shop.
- **Gate stat names**: the `iStack_*`/`aiStack_*` counters are 13 course/round
  values; their HUD meaning is not assigned in this owner's evidence.
- **Club class upgrades**: the catalog contains five base club sets, while the
  14 club-set passwords include A/Special variants. The class branch and its
  `0x112`/`0x11C` descriptions are present, but the shop's catalog slots for
  every class variant are not separately enumerated.
- **No live run**: no shop screen, purchase confirmation, wallet deduction,
  or save/reload was exercised. The flow above is static.

## Reproduction

From the repository root:

```bash
py -3 docs/superpowers/re/06-shop-items/tools/extract_shop.py docs/superpowers/re/06-shop-items
py -3 docs/superpowers/re/06-shop-items/tools/dump_catalog.py
py -3 "Easter Eggs/tools/dump_passwords.py" "Full Disassembly/01-iso-extraction/ZZBIN" "docs/superpowers/re/06-shop-items/coupons.csv"
py -3 docs/superpowers/re/06-shop-items/tools/enrich_coupons.py
py -3 docs/superpowers/re/06-shop-items/tools/render_items_table.py
py -3 docs/superpowers/re/06-shop-items/tools/validate_shop.py
```

All commands are static; none start the game.
