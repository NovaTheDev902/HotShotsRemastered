# Equipment inventory (workstream 05)

**Status:** names, model directories, descriptions, coupon mappings, shop prices,
and the **numeric club/ball stat records** are now backed by static data and code
consumers. `equipment-stats.csv` carries 24 club-set/class records and 8 ball records,
including the four base items with no sold-catalog slot. No game was run for this
folder.

## Confirmed items

| Group | Count | Evidence |
|---|---:|---|
| Club sets | 8 | SYSTEM `0x32BD10` pointer table: `Standard`, `Beginners`, `Big Air`, `Pin Hole`, `Turbo Spin`, `Infinity`, `100t Hammer`, `Everybody's` |
| Balls | 8 | SYSTEM `0x32BD30`: `Standard`, `Beginners`, `Big Air`, `Pin Hole`, `Turbo Spin`, `Infinity`, `Sidespin`, `Straight` |
| Club model directories | 8 | MENU `0x555EA0`; GAME `0x6BF820`: `standard`, `beginners`, `bigair`, `pinhole`, `turbospin`, `infinity`, `100t`, `minna` |
| Ball model directories | 8 | GAME `0x6BFC00`: `standard`, `beginners`, `bigair`, `pinhole`, `turbospin`, `infinity`, `sidespin`, `straight` |
| Club model records | 8 | MENU `0x555D80`, 12 bytes each: float scale + 8 flag bytes (`club-model-records.csv`) |
| Club descriptions | 15 | MENU pointer table `0x554F48` + descriptions at `0x557230`–`0x5574F0` |
| Ball descriptions | 17 | MENU pointer table `0x554F84` + descriptions at `0x557520`–`0x5578xx` |
| Club-set coupons | 14 | OFFMN `0x5BF4C0` password table, type 1 (`coupons.csv`) |
| Ball coupons | 6 | OFFMN `0x5BF4C0`, type 2 (`coupons.csv`) |
| Shop item names | 59 | SYSTEM `0x32BDC0` (`shop-items-crossref.csv`) |
| **Club stat records** | **24** | SYSTEM `0x363470` + `club_id*0x60 + class_id*0x20`; three class records per set |
| **Ball stat records** | **8** | SYSTEM `0x363770` + `ball_id*0x20` |

## What each table is

- **Names.** SYSTEM `0x32BD10` and `0x32BD30` are arrays of eight string pointers.
  They are the canonical display names. The same eight names are reused by the
  club/ball model-directory tables at MENU `0x555EA0` and GAME
  `0x6BF820`/`0x6BFC00`.
- **Club model path.** GAME `0x6BF840`, `0x6BF870`, `0x6BF8A0` format
  `data/club/type_%02d/%s/cl%02d_t%02d_w.mdl`, `..._i.mdl`, `..._p.mdl`. The `%s`
  is the directory from the eight-entry table; the three suffixes are the three
  model components loaded by `FUN_00592AE0`. Balls use
  `data/ball/ball1.mdl`–`ball3.mdl` (GAME `0x6BC810`).
- **Club model records.** MENU `0x555D80` is eight 12-byte records. The first float
  is a model scale; the remaining bytes are component/visibility flags.
  `FUN_005538A0` reads this table to build the club preview and scales the model by
  `fRam0055fb30 * record_scale`. These are **presentation** values, not gameplay
  stats.
- **Descriptions.** MENU `0x554F48` points to 15 club strings; `0x554F84` points to
  17 ball strings. They are the shop's qualitative descriptions ("A club with no
  weaknesses", "Improves spin control", etc.). The table order is confirmed; which
  description belongs to which named set is **not** confirmed. They may cover class
  variants (B/A/Special), not the eight base names.
- **Coupons.** `Easter Eggs/tools/dump_passwords.py` regenerates the 102 passwords
  from OFFMN `0x5BF4C0`. The canonical 102-row effect table is
  `06-shop-items/coupons.csv`; `05-equipment/coupons.csv` is the equipment view of
  it (`00-index/canonical-data.md`). The equipment subset is exact:
  - Club sets (14): Big Air (B/A/Special), Pin Hole (B/A/Special), Turbo Spin
    (A/Special), Infinity (B/A/Special), 100t Hammer (B/A/Special).
  - Balls (6): Beginners, Big Air, Pin Hole, Turbo Spin, Infinity, Sidespin.
  - No coupon exists for Standard, Beginners clubs, Everybody's clubs, Standard
    balls, or Straight balls.
  - The `arg` low byte is the catalog index passed to SYSTEM `FUN_002F3BC0` (clubs)
    or `FUN_002F3C00` (balls). The high byte selects the class: 1 B-class, 2 A-class,
    3 Special (`FUN_002F3D40`, class strings at SYSTEM `0x32BEB8`).
- **Shop items.** SYSTEM `0x32BDC0` has 59 entries: 24 costumes, 11 capsules,
  wallpapers, CDs, hot tips, menu characters and the Pinch-hit Coupon. This is the
  non-equipment shop catalog and is included only as a cross-reference; the equipment
  owner is 05, the full item flow owner is 06.

## Numeric stats — SYSTEM `0x363470` / `0x363770`

The four gameplay fields are read by GAME shot code and by the OFFMN equipment
screen, which draws four bars from exactly these offsets:

| Offset | Club address for id 0 | Ball address for id 0 | Meaning | Confidence |
|---:|---:|---:|---|---|
| `+0x00` | `0x363470` | `0x363770` | Power / distance | **Confirmed** by `FUN_00581800` and `FUN_00582D50` |
| `+0x04` | `0x363474` | `0x363774` | Control / dispersion, **lower is better** | **Confirmed** by `FUN_00582A20` and the inverted bar scaling in `FUN_00588A50` |
| `+0x08` | `0x363478` | `0x363778` | Impact / timing-deviation field | **Confirmed field; label Inferred** by `FUN_00581960`, `FUN_002A6E10`, `FUN_00584160` |
| `+0x0C` | `0x36347C` | `0x36377C` | Spin / sidespin scale | **Confirmed field; label Inferred** by `FUN_00584160` |
| `+0x10` | `0x363480` | `0x363780` | Extra sidespin/curve modifier | **Inferred**; read by `FUN_00584160` |
| `+0x14` | `0x363484` | `0x363784` | Straight-ball flag (ball 7 = 1) | **Confirmed** by `FUN_00584160` |

Each club record is `0x20` bytes, but the 8 sets are stored as three consecutive
class records of `0x20`, so the set stride is `0x60`:

```text
club_address = 0x363470 + club_id*0x60 + class_id*0x20
ball_address = 0x363770 + ball_id*0x20
```

`class_id` 0/1/2 maps to **B-class / A-class / Special**. This is the same class
order used by `FUN_002BAD40` (`param_2 - 1`) and by the coupon high byte
(1 B, 2 A, 3 Special). The strings are at SYSTEM `0x32BEB8` → `0x365D00`,
`0x365D08`, `0x365D10`.

### Club stat records

| Set | Class | Power | Control | Impact | Spin | Curve |
|---|---|---:|---:|---:|---:|---:|
| Standard | B/A/Special | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Beginners | B/A/Special | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Big Air | B / A / Special | 0.04 / 0.05 / 0.06 | 0.00 | -0.15 | 0.00 | 0.00 |
| Pin Hole | B / A / Special | 0.00 | -0.20 / -0.23 / -0.25 | -0.15 | 0.00 | 0.00 |
| Turbo Spin | B / A / Special | 0.00 | 0.00 | -0.15 | 0.15 / 0.18 / 0.20 | 0.00 |
| Infinity | B / A / Special | 0.02 / 0.03 / 0.04 | -0.10 / -0.13 / -0.15 | -0.15 | 0.05 / 0.08 / 0.10 | 0.00 |
| 100t Hammer | B / A / Special | 0.06 / 0.07 / 0.08 | 0.20 | -0.07 | -0.10 | 0.00 |
| Everybody's | B/A/Special | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |

### Ball stat records

| Ball | Power | Control | Impact | Spin | Curve | Straight flag |
|---|---:|---:|---:|---:|---:|---:|
| Standard | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0 |
| Beginners | -0.02 | 0.00 | 0.07 | 0.00 | 0.00 | 0 |
| Big Air | 0.03 | 0.15 | 0.00 | 0.00 | 0.00 | 0 |
| Pin Hole | 0.00 | -0.15 | 0.00 | 0.00 | -0.20 | 0 |
| Turbo Spin | 0.00 | 0.15 | 0.00 | 0.10 | 0.00 | 0 |
| Infinity | 0.02 | -0.10 | 0.00 | 0.05 | -0.20 | 0 |
| Sidespin | 0.00 | 0.15 | 0.00 | 0.00 | 0.20 | 0 |
| Straight | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 1 |

These are **additive modifiers**, not display bars. `equipment-stats.csv` stores the
raw values with the exact address for every row. `equipment.csv` keeps the base item
rows with a compact B/A/Special `P/C/I/S` summary; the full records are in
`equipment-stats.csv`.

The four base items with no sold-catalog slot are **Standard**, **Beginners** and
**Everybody's** clubs and the **Standard** ball. They still have complete stat
records here (all zero), so the missing shop slot does not mean missing gameplay
data.

## Prices and stock

There is no eight- or fifteen-entry float/int stat table next to the name/description
tables. The shop keeps a **runtime array of 20-byte records** at `param_1 + 0xe4`:

| Offset | Meaning | Evidence |
|---|---|---|
| `+0x00` | item type (0 club, 1 ball, 2 course, 3 caddie, 4 other item, 5 coupon/empty) | `FUN_005A3E30`, `FUN_005A4EC0`, `FUN_005A6740` |
| `+0x01` | state (0/1/2/3, 4 owned, 5 empty) | same |
| `+0x04` | item ID | `FUN_005A9BA0`, `FUN_005A6740` |
| `+0x08` | **price in points** | `FUN_005A82B0` compares player points `+0xB8` with `+0xEC`; `FUN_005A6740` reads `+0xEC` |
| `+0x0C` | stock/count, capped at 99 | `FUN_005A6740`, `FUN_005A3E30` |
| `+0x10` | catalog/display ID used by `FUN_002F3B..`/`FUN_002F3CB0` | `FUN_005A3E30` (`+0xF4`) |

The record index is `(page*0x12 + row*6 + column) * 0x14`. `FUN_005A82B0` is the
"can I afford this?" check; `FUN_005A6740` is the purchase/stock mutation. The
function that **fills** the runtime record array from a static source has not been
located, so the runtime record is not itself a static price table. The static
sold-catalog prices are owned by `06-shop-items/catalog.csv`: 5 clubs (Big Air 8000,
Pin Hole 10000, Turbo Spin 6000, Infinity 11000, 100t Hammer 8500) and 7 balls
(Beginners 5000, Big Air 8000, Pin Hole 7000, Turbo Spin 6000, Infinity 10000,
Sidespin 5000, Straight 4500). Standard, Beginners and Everybody's clubs and the
Standard ball have no sold slot (`Not sold`).

## Files

- `equipment.csv` — 16 base items: 8 club sets and 8 balls, with 06 catalog prices
  where the item is sold and a compact B/A/Special `P/C/I/S` summary.
- `equipment-stats.csv` — 32 numeric records: 24 club-set/class rows and 8 balls,
  with exact addresses and confidence.
- `equipment-descriptions.csv` — 32 rows: 15 club and 17 ball descriptions.
- `equipment-coupons.csv` — 20 rows: 14 club and 6 ball coupons.
- `club-model-records.csv` — eight scale/flag records at MENU `0x555D80`.
- `shop-items-crossref.csv` — 59 SYSTEM item names with their coupon codes.
- `coupons.csv` — all 102 regenerated passwords, including the 20 equipment entries.
- `price-evidence.md` — runtime record layout, purchase functions, and the 06 catalog price resolution.
- `tools/extract_equipment.py` — regenerates the three CSVs and `equipment-stats.csv`;
  coupon input is the canonical `06-shop-items/coupons.csv`.
- `tools/dump_tables.py` — small table/string dumper used to inspect the name tables.

## Reproduce

```bash
cd docs/superpowers/re/05-equipment
py -3 tools/extract_equipment.py
py -3 tools/validate_stats.py
py -3 ../../../../Easter%20Eggs/tools/dump_passwords.py ../../../../Full%20Disassembley/01-iso-extraction/ZZBIN coupons.csv
```

The extractor asserts 32 stat records, 24 club rows, 8 ball rows, the B/A/Special
class order, the Pin Hole control values, and the Straight-ball flag. It exited 0 on
this checkout.

## Gaps owned

GAP-EQUIP-02 (P1) - register: `../00-index/gaps.md`.
