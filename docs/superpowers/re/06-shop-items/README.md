# 06 — Shop, items, and coupons

**Status:** static inventory complete for names, prices, descriptions, catalog
slots, and password effects. Runtime gates and one ambiguous catalog field are
called out below. No game run was performed.

## Result

- **59 item names** in SYSTEM `0x32BDC0`: **57 are sold** in the shop; two
  (Ratchet's costume, Jak's costume, ids 23/24) have no catalog slot and blank
  descriptions — likely cut/secret.
- **144 shop slots** in OFFMN `DAT_005BC1B0`: 5 clubs, 7 balls, 8 courses,
  7 caddies, 57 items, and 60 empty slots. Prices range from 1,000 to 45,000
  points.
- **102 passwords** in OFFMN `0x5BF4C0`, all regenerated and mapped:
  32 shop items, 14 club sets, 6 balls, 8 courses, 7 caddies, 32 love-ups,
  1 VS-all, 1 tournament-stage-down, 1 sale.
- **Purchase and save flow** traced through OFFMN `0x5A6740`, `0x5A8700`,
  `0x5A9730`, `0x5A3E30`, and MENU `0x54F4F0`/`0x54F500`; see
  [flow.md](flow.md).

The full 59-row table is [items-table.md](items-table.md); the machine-readable
forms are [items.csv](items.csv), [catalog.csv](catalog.csv), and
[coupons.csv](coupons.csv).

## Confirmed findings

### Catalog

`FUN_005A3940` loads the shop path `menu/m_menu1/menu14.xb` (string at OFFMN
`0x5C09E0`) and calls `FUN_005A9730`. `FUN_005A9730` calls
`FUN_005A8700(param+0xE4, param+0xD9)`, reads the wallet with
`SYSTEM 0x2E4A60(0x51BED0)` into `+0xB8`, and sets 8 pages of 18 slots.

`FUN_005A8700` copies `0x5A * 0x20 = 0xB40` bytes = **144 records x 0x14**
from `DAT_005BC1B0` into the shop object. Record layout:

| Offset | Field |
|---:|---|
| `+0x00` | type: 0 club, 1 ball, 2 course, 3 caddie, 4 item, 5 empty |
| `+0x01` | state (0 initial; runtime sets 1/2/3/4) |
| `+0x04` | inventory/target id (character index for costumes, item id otherwise) |
| `+0x08` | price in points |
| `+0x0C` | count/stack field; **99** is the coupon marker |
| `+0x10` | name/display id into the per-type SYSTEM table |

The sale flag `uRam0051BAB0` makes the loader write `(price/10)*8` — 20% off.
The catalog is 8 pages x 18 slots; `FUN_005A3E30` selects
`(column + row*6 + page*0x12)*0x14 + obj+0xE4`.

The catalog does not list every per-type name: it sells 5 of the 8 club names,
7 of the 8 ball names, 8 of the 13 course names, and 7 of the 10 caddie names.
The remaining names are not shop slots; their password/VS/progression paths
are outside this owner.

### Prices and descriptions

The catalog prices are real static values, not guesses: for example Mini-golf 2
is 12,000; Phoebe's costume 8,000; the Pinch-hit Coupon 1,000; United Forest
40,000; Day Dream 45,000. Descriptions use the `0x554E20` table with these
type-specific bases from `FUN_005A4EC0`:

- club `0x4A + 2*id`, ball `0x5A + 2*id`, course `0x6A + 2*id`,
  caddie `0x88 + 2*id`, item `0x9C + 2*id`.

Every sold row has non-empty text generated from that message table;
`items.csv` and `catalog.csv` carry the resulting text.

### Purchase and inventory

`FUN_005A6740` state 2 recomputes the slot, reads the price at `+0x08`, calls
`SYSTEM 0x2E4A70(0x51BED0, price)` — the points helper paired with the
`0x2E4A60` read; both are SYSTEM gaps, so the subtract is **Inferred** — and
decrements the wallet animation at `+0xB8`, marks non-99 entries state 4 (sold
out), and dispatches:

- item -> `0x2E52A0`; coupon -> `0x2E4EE0`/`0x2E4ED0` count increment;
- caddie -> `0x2E55C0`; course -> `0x2E54F0`; ball -> `0x2E54B0`;
- club -> `0x2E4F70` count, `0x2E53F0`, `0x2E5410(count+1)`.

The live inventory is the 59-byte table at `0x51BED4` (base `0x51BED0`), with
the coupon item byte at `0x51BF0E` (prior `PINCH-HIT.md` trace) and count at
`0x51BF0F` (re-read in `FUN_0054F4F0`). MENU
`FUN_0054F4F0`/`FUN_0054F500` move that block to/from the profile object at
`+0xCC`, `+0xD0` (59 bytes), and `+0x10B`.

### Coupons

`FUN_0058EE00` validates the 6-letter code; `FUN_0058F090` applies types 0-8.
The full table is at `0x5BF4C0`, 8 bytes per record, terminated by seed 0.
`FUN_0058F720` is the unlock-all path; `0x2E4ED0`/`0x2E4EE0`/`0x2E4F10` read,
increment, and spend the coupon count. `FUN_0059B070` is the round-settings
spend trigger recorded in `PINCH-HIT.md`; `0x555EE0[0x65]` is the count-aware
prompt.

## Unresolved / next evidence

1. **Record `+0x0C` (called `stack_or_gate`)** — 99 is the coupon's
   repeatable/stack marker. Other values (28-96) are not store stock; a
   non-99 purchase always marks the slot sold out. They may be a max-owned
   count or an unlock counter; the static code only tests `!= 99`.
2. **Ratchet/Jak costumes** — names at SYSTEM `0x32BDC0` ids 23/24, no shop
   slot, blank descriptions (`0xCA`-`0xCD`). Likely cut/secret; confirm against
   the character roster owner.
3. **Gate stat names** — the `iStack_*`/`aiStack_*` values are 13 course/round
   counters loaded from `0x51C374`/`0x51CE0C`/`0x51D194`; their HUD meaning is
   not assigned here. The thresholds themselves are in `flow.md` section 7.
4. **Club class variants** — the catalog has five base club sets; the 14
   club-set passwords include A/Special classes. The class branch and its
   `0x112`/`0x11C` descriptions exist, but every class variant is not a
   separate catalog slot.
5. **No live validation** — the shop screen, wallet deduction, sold-out state,
   and save/reload were not exercised. All conclusions are static.

## Files

| File | Contents |
|---|---|
| `items.csv` | 59 item names, catalog slot(s), price, count field, state, description, gate, source, confidence |
| `items-table.md` | Readable 59-row table |
| `catalog.csv` | All 144 shop slots with type, price, count, name, description, raw bytes |
| `coupons.csv` | 102 passwords with type, arg, target, effect API, catalog price, and in-game message |
| `messages.csv` | The 170 `0x555EE0` messages and a 300-entry window at `0x554E20` (the full table is indexed modulo `0x2A7` = 679; the shop's descriptions stop at `0x11C`) |
| `tables.json` | Raw SYSTEM/MENU pointer-table dump |
| `flow.md` | Load, render, purchase, save, coupon, sale, and gate flow |
| `item_names.csv` | The raw 59-name SYSTEM table before catalog mapping |
| `tools/extract_shop.py` | SYSTEM/MENU table and message extractor |
| `tools/dump_catalog.py` | Catalog/items generator from `DAT_005BC1B0` |
| `tools/enrich_coupons.py` | Coupon effect/price enrichment |
| `tools/render_items_table.py` | Markdown table renderer |
| `tools/validate_shop.py` | Count/price/effect assertions |
| `tools/dump_paths.py` | Evidence for the `menu/m_menu1/menu14.xb` path |

## Checks run

All static, from the repository root:

```text
py -3 docs/superpowers/re/06-shop-items/tools/extract_shop.py docs/superpowers/re/06-shop-items
  -> exit 0; 59 items, 170 messages (0x555EE0), 300 messages (0x554E20)

py -3 docs/superpowers/re/06-shop-items/tools/dump_catalog.py
  -> exit 0; 144 catalog rows; 59 item rows, 57 matched to slots, 2 unresolved

py -3 "Easter Eggs/tools/dump_passwords.py" "Full Disassembly/01-iso-extraction/ZZBIN" "docs/superpowers/re/06-shop-items/coupons.csv"
  -> exit 0; 102 passwords

py -3 docs/superpowers/re/06-shop-items/tools/enrich_coupons.py
  -> exit 0; 102 rows; 9 effect categories

py -3 docs/superpowers/re/06-shop-items/tools/render_items_table.py
  -> exit 0; 59-row Markdown table

py -3 docs/superpowers/re/06-shop-items/tools/validate_shop.py
  -> PASS: items=59 sold=57 unresolved=2; catalog=144; coupons=102
```

No game, replay, screenshot, or shared-file edit was performed.

## Gaps owned

GAP-EQUIP-02 (P1), GAP-SHOP-01 (P1) - register: `../00-index/gaps.md`.
