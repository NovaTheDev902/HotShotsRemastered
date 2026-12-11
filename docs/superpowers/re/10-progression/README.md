# Progression and unlocks — static inventory (row 10)

**Status:** static-only. No game was run, no replay was started, and no shared build
tree was touched. This folder inventories every unlock/reward mechanism that can be
read from the disc and the decompiled overlays.

**Counts:** 199 unlock rows in `unlocks.csv`; 102/102 passwords in `passwords.csv`;
24/24 character names; 10/10 caddie names; 13/13 named selectable courses; 8/8 club
slots; 8/8 ball slots; 59/59 shop-item names indexed in `shop_items.csv`; 24/24 VS
roster IDs; 12/12 calls in the AFGSHA unlock-all routine mapped.

## Files

- `unlocks.csv` — 199 rows. Columns: `unlock_id`, `category`, `target`, `trigger`,
  `effect`, `persistent_field`, `source`, `confidence`, `detail_owner`.
- `passwords.csv` — the 102 Options passwords regenerated from the OFFMN table, with
  the canonical table address, seed, type, arg, in-game message, and the owner that
  holds the detailed row. This is the progression view; the canonical 102-row effect
  table is `06-shop-items/coupons.csv` (`00-index/canonical-data.md`).
- `shop_items.csv` — all 59 shop-item names in ID order, with category, password,
  AFGSHA treatment, and the detailed-row owner. Prices/purchase flow stay in row 06.
- `sources.md` — function/address evidence, the 12-call AFGSHA map, the password type
  map, the persistent-field map, and the missing-body list.
- `tools/build_inventory.py` — regenerates both CSVs from
  `Full Disassembly/01-iso-extraction/ZZBIN/` and the existing password tool.
- `tools/verify_inventory.py` — independent verification (199-row shape, 102 codes,
  table terminator, name order, 26 decompiled-source checks).

## What is actually confirmed

### 1. AFGSHA is a real unlock-all path

MENU `FUN_00546330` compares the entered profile name with the string at
`0x0055C9A8`; on a match it calls OFFMN `FUN_0058FE00`. The name bytes are
`20 25 26 32 27 20` (`ＡＦＧＳＨＡ`). The call is code-confirmed, not a web claim.
`FUN_0058FE00` runs exactly twelve loops:

| Loop | Target | Field written |
|---|---|---|
| `FUN_0058F870` | 24 characters + love | `+0xA0+id` nibbles, 300 love increments |
| `FUN_0058F8F0(4)` | 10 caddies + love | `+0x8C+id = 4`, `+0x96+id`, 300 love increments |
| `FUN_0058F990(4,3)` | 8 clubs | `+0x40+id = 4`, `+0x48+id class = 3` |
| `FUN_0058F9F0(4)` | 8 balls | `+0x50+id = 4` |
| `FUN_0058FA40(4)` | 13 courses | `+0x58+id = 4` |
| `FUN_0058F7F0` | 13 courses | `FUN_002E5530` (body missing; flag unresolved) |
| `FUN_0058F7B0` | 13 courses | `FUN_002E5560` (body missing; flag unresolved) |
| `FUN_0058F830` | 13 courses | `FUN_002E5590` (body missing; flag unresolved) |
| `FUN_0058F720(4)` | 59 shop items | `+0x04+id = 4`, except item 58 |
| `FUN_0058FA90` | Wallpaper Set 1/2 + bitmap | items `0x24/0x25 = 4`; bits 0..0x52 in `0x51C030` |
| `FUN_0058FD60` | three progress bits | `0x51C03B |= 7` |
| `FUN_0058FD90(1)` | two 24-byte character arrays | `+0xB8+id`, `+0xD0+id = max(1,current)` |

`FUN_0058F720` special-cases item 58 (`Pinch-hit Coupon`): instead of setting it to
4, it waits while `FUN_002E4EE0(0x51BED0) != 0`. That is the only shop item AFGSHA
does not force-set.

### 2. Passwords reveal; they do not grant most content

`FUN_0058EE00` checks the six-letter code against 102 eight-byte records at
`0x005BF4C0`, terminated by a zero seed at `0x005BF7F0`. `FUN_0058F090` switches on
the record type:

| Type | Count | Effect field | What the password does |
|---|---:|---|---|
| 0 | 32 | shop item `+0x04+id` | `max(current,2)` (2 = displayed/revealed; an owned 4 stays 4) |
| 1 | 14 | club `+0x40+id`, class `+0x48+id` | `max(current,2)`; field inferred because `FUN_002E53F0` is missing |
| 2 | 6 | ball `+0x50+id` | `max(current,2)` |
| 3 | 8 | course `+0x58+id` | `max(current,2)` |
| 4 | 7 | caddie `+0x8C+id` | `max(current,2)` (displayed) |
| 5 | 1 | `+0xB8+id` | sets the first 24-byte VS array; the `+0xD0` array is not set |
| 6 | 1 | `0x51BE9C`, `0x51BEA0` | lowers the tournament stage and resets progress |
| 7 | 1 | `0x51BAB0` | sets the shop-sale flag |
| 8 | 32 | `0x51C050` love | raises love until the character/caddie cap |

This distinction matters: a type-0/1/2/3/4 password makes an item appear in the
store; it does not make it free. The AFGSHA path writes **4** (owned/unlocked) for
the same fields. The caddie availability code confirms the two levels: below 4 the
secondary byte is cleared; at 4 it becomes 1. The “4 = owned/unlocked” reading is
inferred from the AFGSHA name and the shop checks, not from a live purchase.

### 3. Love is a separate, capped progression value

- Characters: `FUN_002E41D0(0x51C050,id)` reads the value at
  `0x51C050+0xF7EC+2*id` and maps `<5` to 0, `5..9` to 1, `>=10` to 2. Type-8
  character codes loop until it returns 2, so the cap is 10.
- Caddies: `FUN_002E4230`/`FUN_002E5270` (bodies missing) drive a cap of 2; the
  type-8 caddie loop stops at 2. GAME `FUN_0067E2A0` selects the `CA_HONOR` voice
  tier as `1..love+1`, so the three banks are love-gated. The type-8 case first
  checks target availability; a locked character/caddie sets status 2 instead of
  gaining love.
- Normal gain: OFFMN `FUN_005827E0` calls `FUN_002E43F0(0x51C050,index)` when the
  mode byte is 0. The exact index/character mapping and the increment amount are
  unresolved; the 32 type-8 passwords and AFGSHA are the confirmed fast paths.
- Love itself does not unlock a character; the 24 characters are a separate
  availability byte at `+0xA0+id`. Buying a costume (shop item IDs 1..24) calls
  `FUN_002E5A60(id-1,1)` through `FUN_002E52A0`, which is the confirmed
  costume-to-character path.

### 4. Tournament progression is stage + progress, not a trophy counter

`0x51BE9C` is the stage index and `0x51BEA0` is a 0..100 progress value. GAME
`FUN_00663B30` increments progress and flags the 100% completion event;
`FUN_0067B8B0` performs the stage advance (next index < 10) and resets progress.
`FUN_00662190` loads result assets per stage. The type-6 password
decrements the stage and resets progress. `0x51C03B` is a separate three-bit field;
AFGSHA sets all three, and `FUN_005929B0` tests bit 1 to add a menu entry. The exact
cup/trophy mapping is **not** in this folder: `GE/CUP` has 54 cup containers
(`CUP010.XB`..) and row 09 must supply the mapping. `PC_HONOR`/`CA_HONOR` are voice
banks, not a rank table.

### 5. The course/gallery bitmap is real but not fully decoded

`0x51C030` is an 11-byte / 83-bit field. `FUN_005543E0` sets one bit after a
course/selection; `FUN_00592600` filters a 51-entry table at `0x5BBA40` by these
bits; MENU `FUN_0054F4F0`/`FUN_0054F500` copy it to and from the profile. AFGSHA sets
bits 0..0x52. The exact per-bit list (and whether a bit means cleared, available, or
seen) is unresolved; do not invent it. The 51-entry table is the next concrete step.

## Counts and gaps by roster

| Roster | Total | Password-covered | AFGSHA | Default/other trigger not located |
|---|---:|---:|---:|---|
| Characters | 24 | 0 base; 24 love codes | all | 24 base availability paths |
| Caddies | 10 | 7 type-4; 8 love codes | all | Amy, Bertha, Greg (type-3 shop records only) |
| Clubs | 8 | 14 class variants across 5 clubs | all 8 | Standard, Beginners, Everybody’s |
| Balls | 8 | 6 | all 8 | Standard, Straight |
| Courses | 13 named | 8 | all 13 | Mt. Sakura, Northern Fox, Fujizakura, Kawana, Samurai |
| Shop items | 59 | 32 type-0 (subset) | 58, item 58 special | 27 non-password items |
| VS roster | 24 | 1 (REZTWS) | all 24 via both arrays | exact pairings/difficulty in row 08 |

The disc has 15 `CRS` directories but 13 names in the SYSTEM course table. Courses
14/15 exist only in `SSN0` per the existing placement work; row 01 owns resolving
whether they are hidden/unselectable. This inventory covers the 13 named selectable
entries and does not pretend the two extra directories are named courses.

## Cross-owner handoff (do not duplicate these rows)

- **01-courses:** the 13 + 2 course resolution, three missing course-flag bodies,
  and the 51-entry `0x5BBA40` bitmap list.
- **03-characters:** per-character stats/costumes/model IDs, the 24 base-availability
  paths, and the character love source.
- **04-caddies:** caddie stats/models/voices, the three default unlocks, and the
  missing `FUN_002E4230`/`FUN_002E5270` bodies.
- **05-equipment:** club/ball stats, prices, and the 14/6 password variants.
- **06-shop-items:** all 59 item rows, prices, purchase flow, the 32 type-0 reveals,
  the sale flag, and the Pinch-hit Coupon special case.
- **08-encounters:** the `+0xB8`/`+0xD0` VS arrays and opponent pairings.
- **09-tournament:** stages, cuts/rewards, `GE/CUP`, and the three `0x51C03B` bits.
- **11-save:** exact memory-card offsets for the persistent block; this folder only
  proves that MENU `FUN_0054F4F0`/`FUN_0054F500` copy the globals to/from a profile.
- **12-ui-text:** the in-game messages and screen labels for these unlocks.
- **14-movies:** the Extra Video item and movie gallery.

## Open gaps (explicit, not guesses)

1. Default triggers for the 24 characters, Amy/Bertha/Greg, the three default clubs,
   the two default balls, and the five non-password courses.
2. Exact meaning of the three `FUN_002E5530/5560/5590` course flags; bodies are
   missing from `decompiled-all`.
3. Per-bit mapping of `0x51C030` (83 bits) and the 51-entry table at `0x5BBA40`.
4. Meaning of `0x51C03B` bits 0..2 (bit 1 adds a menu entry, exact label unknown).
5. Meaning of the two 24-byte arrays at `+0xB8`/`+0xD0`; type-5 password sets only
   the first, AFGSHA sets both.
6. Cup/trophy-to-stage mapping (`GE/CUP`); no rank table was found.
7. Actual gameplay effect of the 11 capsule items (the descriptions are rare-sighting
   text; no flag write was found).
8. Exact effect of item 58, the Pinch-hit Coupon, which AFGSHA deliberately skips.
9. Whether hidden courses 14/15 are selectable, cut content, or debug-only.

## Verification

```text
py -3 docs/superpowers/re/10-progression/tools/verify_inventory.py
PASS
unlocks=199 passwords=102 shop_items=59
categories=afgsha:12, ball:8, caddie:10, capsule:1, character:24, club:8, course:13,
love:2, password-type-0:32, password-type-1:14, password-type-2:6,
password-type-3:8, password-type-4:7, password-type-5:1, password-type-6:1,
password-type-7:1, password-type-8:32, progress:2, rank:1, secret-name:1, shop:2,
shop-item:10, tournament:2, vs:1
password_types=0:32, 1:14, 2:6, 3:8, 4:7, 5:1, 6:1, 7:1, 8:32
AFGSHA calls=12
decompiled checks=26
```

The verifier checks the password terminator, all 102 table addresses, name order
against SYSTEM `0x32BC40`/`0x32BCA0`/`0x32BCD0`/`0x32BD10`/`0x32BD30`, the 12 AFGSHA
calls, the loop bounds in each sub-function, the type switch, the progress fields,
the save-copy routines, and the MENU name check.

## Gaps owned

GAP-COURSE-02 (P1), GAP-PROG-01 (P1), GAP-PROG-02 (P1), GAP-PROG-03 (P2) - register: `../00-index/gaps.md`.
