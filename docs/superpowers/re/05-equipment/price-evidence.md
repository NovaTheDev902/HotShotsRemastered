# Price and stock evidence

**Conclusion:** prices are real fields in the shop screen's 20-byte runtime record array,
and the separate 144-slot static catalog at OFFMN `0x5BC1B0` supplies the sold prices. 05's
`equipment.csv` now carries those catalog prices for the 12 sold base items (5 clubs + 7
balls); the four base items with no sold slot are `Not sold`. The runtime fill function is
still the next trace for the purchase path, but it is no longer the only price evidence.

## Confirmed runtime record

`FUN_005A3E30` (OFFMN load `0x55FB80`) and `FUN_005A4EC0` compute the selected record as:

```
record = param_1 + 0xE4 + (page*0x12 + row*6 + column) * 0x14
```

| Record offset | Size | Use | Confirming code |
|---|---|---|---|
| `+0x00` | u8 | item type (0 club, 1 ball, 2 course, 3 caddie, 4 other, 5 coupon/empty) | `FUN_005A4EC0` switch, `FUN_005A3E30` |
| `+0x01` | u8 | state (0/1/2/3, 4 owned, 5 empty) | `FUN_005A82B0`, `FUN_005A3E30` |
| `+0x04` | u32 | item ID | `FUN_005A9BA0`, `FUN_005A6740` |
| `+0x08` | u32 | **price in points** | `FUN_005A82B0`: `if (*(uint*)(param_1+0xB8) < *(uint*)(record+0xEC))`; `FUN_005A6740` reads `record+0xEC` |
| `+0x0C` | u32 | stock/count, 99 cap | `FUN_005A6740`: `if (*(int*)(record+0xF0) == 99)`; `FUN_005A3E30` |
| `+0x10` | u32 | catalog/display ID for `FUN_002F3B..` | `FUN_005A3E30` uses `record+0xF4` |

`FUN_005A82B0` is the affordability branch: if the player's points are below the price it
plays the "not enough points" path; if above, it opens the purchase confirmation.
`FUN_005A6740` is the transaction: it reads the price field, decrements the displayed
counter, and calls the catalog update function (`FUN_002E52A0`/`FUN_002E53F0`/
`FUN_002E54B0`/`FUN_002E54F0`/`FUN_002E55C0`) based on the item type.

## What is not confirmed

The record array is in the shop screen object, not a static global. The code that copies
static shop definitions into it was not located in the MENU or OFFMN decompilation during
this pass. Candidate static blocks in OFFMN at `0x5BC3C8` and `0x5BC51C` contain plausible
values (6500, 5500, 4500, 8500 and stock 31–40), but their field layout is
`type, item, catalog, price, stock`, which does **not** match the runtime record's
`type, state, item, price, stock, catalog` layout. They may be a different table
(stock by shop/character or a test table). They are recorded here only as a lead; they are
not used as prices.

## Exact next step

Trace writes to `param_1 + 0xE4` (or the source of the record array copied into it) in the
OFFMN shop screen, starting from `FUN_005A3E30`'s caller and the shop screen constructor.
The first array of 20-byte records whose `+0x08` fields lie in the game's point range and
whose `+0x10` fields resolve to the 59 SYSTEM item IDs or the 8 club/8 ball names is the
runtime price table. Until that copy is traced, the runtime purchase path remains
`Unresolved`; `equipment.csv` uses the confirmed 06 static catalog prices for the 12 sold
base items, and `Not sold` for the four items with no catalog slot.
