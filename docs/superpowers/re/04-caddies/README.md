# Caddies — static inventory (10/10)

**Status:** roster, internal abbreviations, voice banks, model/animation sets, shop
entries, unlock coupons, love coupons, and bio text are recovered from static data.
No numeric golf-stat table was found. The default-unlock path for Amy/Bertha/Greg,
the exact love thresholds, and the advice/club-selection effect are open. The
voice-tier selection rule is confirmed: the three `CA_HONOR` banks are love-gated.

This folder is the row-04 deliverable for
`docs/superpowers/plans/2026-12-07-systematic-re-20.md`. It is static-only: nothing
here was run in the game.

## Files

- `caddies.csv` — one row per caddie: ID, name, internal abbreviation, voice banks,
  model/animation/SE assets, shop entry, availability fields, unlock/love coupons,
  bio, stats/advice status, confidence, and exact sources.
- `caddies.json` — same rows as JSON for downstream merging.
- `tools/extract_caddies.py` — regenerates both files from the disc extraction and
  `Easter Eggs/passwords.csv`; it verifies every table/offset it uses.
- `tools/scan_caddie_text.py` — read-only scouting helper for names, MENU messages,
  and nearby binary strings.
- `tools/verify_caddies.py` — independent check of the CSV rows, assets, coupons,
  and shop-table entries.

## Confirmed roster

The SYSTEM name table at `0x32BCA0` (load `0x22CC80`) has ten pointers in exactly this
order; the GAME name/abbreviation table at file `0x188040` (guest `0x6C4DC0`, load
`0x53CD80`) has ten 16-byte records with the same names and the internal abbreviations:

| ID | Name | Internal | Voice banks | Model set | Shop entry | Type-4 unlock | Type-8 love |
|---:|---|---|---|---|---|---|---|
| 0 | Amy | `amy` | `CY_AMY1..3.XB` | `data\cc\cc00\cm_ca00_c00` | `0x6BBCB2` | — | HSNZKP |
| 1 | Bertha | `ber` | `CY_BER1..3.XB` | `data\cc\cc01\cm_ca01_c00` | `0x6BBCB4` | — | FXINDP |
| 2 | Kayla | `kay` | `CY_KAY1..3.XB` | `data\cc\cc02\cm_ca02_c00` | `0x6BBCB6` | MZIMEL | IQKMUE |
| 3 | Greg | `gre` | `CY_GRE1..3.XB` | `data\cc\cc03\cm_ca03_c00` | `0x6BBCB8` | — | LTAIWL |
| 4 | Simon | `sim` | `CY_SIM1..3.XB` | `data\cc\cc04\cm_ca04_c00` | `0x6BBCBA` | WRHZNB | OTNAYP |
| 5 | Sophie | `sop` | `CY_SOP1..3.XB` | `data\cc\cc05\cm_ca05_c00` | `0x6BBCBC` | UTWIVQ | WFSMJQ |
| 6 | Kaz | `kaz` | `CY_KAZ1..3.XB` | `data\cc\cc06\cm_ca06_c00` | `0x6BBCBE` | LNNZJV | QSPFFT |
| 7 | Mochi | `pon` | `CY_PON1..3.XB` | `data\cc\cc07\cm_ca07_c00` | `0x6BBCC0` | MYPWPA | BRIIZN |
| 8 | Clank | `cla` | `CY_CLA1..3.XB` | `data\cc\cc08\cm_ca08_c00` | `0x6BBCC2` | XCQGWJ | — |
| 9 | Daxter | `dax` | `CY_DAX1..3.XB` | `data\cc\cc09\cm_ca09_c00` | `0x6BBCC4` | WSIKIN | — |

`Mochi = pon` is not a guess: the GAME table stores `pon` in Mochi's record, and the
`CY_PON1..3` voice files are the only remaining bank after the other nine names map
by their initials. The model path `data\cc\cc07` and the password arg `0x07` agree.

## Assets

- **Voice:** `SND/CA_HONOR` contains 30 XB containers, three per caddie. The GAME
  loader format strings are at guest `0x6CB7D0` (`snd/ca_honor/cy_%s%d.xb`) and
  `0x6CB7F0` (`data/sound/voice/ca_honor/cy_%s%d`); `%s` is the internal
  abbreviation and `%d` is the 1–3 tier. Players use `SND/PC_HONOR` with only two
  tiers (`hy_%s%d`), so the caddie three-tier set is a real distinction, not a
  naming accident.
- **Tier selection (confirmed in code):** `GAME FUN_0067E2A0` takes the current
  caddie's abbreviation from `PTR_DAT_00690E88`, reads the love level with
  `FUN_002E4230(0x51C050)`, and builds `cy_%s%d` with
  `tier = ((rand >> 8) % (love + 1)) + 1`. Love 0 always uses tier 1; love 1 uses
  1–2; love 2 uses 1–3. The three voice banks are therefore unlocked/selected by
  love, not fixed per caddie.
- **Models:** `CY/MDL0i*` has four variants for IDs 0–8 and one for Daxter (ID 9):
  37 files total. The first entry is
  `data\cc\cc0i\cm_ca0i_c00\ca0i_t??_c00.mdl`; the exact `t` numbers are 00, 00,
  01, 02, 03, 00, 04, 05, 06, 07. `CY/ANI0i.XB` is the matching animation set
  (`cm_ca0i_stand_p0.ani` and others). `CY/SE0i*` has 18 sound-effect containers per
  caddie (180 total). `CY` totals 227 files: 37 MDL + 10 ANI + 180 SE.
- **Do not confuse `KC`/`PC` with caddies.** `KC` is the 24-set player-character
  costume/model directory (`data\kc\...`, `ku00...`) and `PC`/`RESULT` are player
  character assets. Caddie models are `CY` / `data\cc\cc0i`.

## Shop, unlock, and love

The GAME shop table starts at guest `0x6BBC60`; its type-3 records are at
`0x6BBCB2 + 2*id` for IDs 0–9 and hold `{type=3, id}`. `FUN_0067DC10` handles type 3
by calling `SYSTEM FUN_002E55C0(0x51BED0, id)`. All ten caddies therefore have a
shop entry, including the three without a type-4 coupon.

`SYSTEM FUN_002E55C0` stores availability at `0x51BED0 + 0x8C + id` and a secondary
byte at `0x51BED0 + 0x96 + id`:

- value `2` = **displayed in the store** (confirmed by the type-4 message);
- value `4` = the unlock-all state (what AFGSHA sets; the "owned" reading is
  inferred);
- the secondary byte becomes `0` below 4 and `1` at 4.

The seven type-4 passwords only *reveal* the caddie in the store; they do not
necessarily make it free. The shop price/purchase path belongs to the shop owner
(row 06), not this inventory.

The two unlock paths are:

- **Individual type-4 coupon** (`OFFMN FUN_0058F090` case 4): Kayla, Simon, Sophie,
  Kaz, Mochi, Clank, Daxter. Message 0x94 is
  `Caddie"%s" was displayed in the store.`
- **Unlock-all** (`AFGSHA` name → `OFFMN FUN_0058FE00` → `FUN_0058F8F0(4)`): loops
  IDs 0–9 and calls `FUN_002E55C0(0x51BED0, id, 4)`. It also runs 300 love
  increments on `0x51C050` for indices 0–9; that is the same caddie love array used
  by case 8, so AFGSHA also maxes caddie love.

Amy, Bertha, and Greg have no type-4 coupon. They still have type-3 shop records.
That is consistent with them being default shop stock or another progression reward,
but the trigger is **Unresolved** (likely in the shop/round setup, not in the
password table).

The eight love coupons are type 8, args `0x18 + id` for IDs 0–7 (Amy through Mochi).
`FUN_0058F090` case 8 branches on caddie IDs `>= 0x18`, checks the caddie through
`FUN_002E5270(0x51BED0, id-0x18)`, and reads/increments the love value at
`0x51C050 + (id-0x18)` through `FUN_002E4230`/`FUN_002E40D0`. The loop calls
`FUN_002E40D0` until `FUN_002E4230` returns 2, so **the caddie love cap is 2**.
Message 0x98 is `The love to %s becomes deep.` Clank and Daxter have no love coupon.
`FUN_0067E2A0` uses `FUN_002E4230(0x51C050)` and selects voice tier
`1..love+1`, so the three `CA_HONOR` banks are 1–3 and are love-gated. The
character-side analog `FUN_002E41D0` reads love as 0 (<5), 1 (5–9), or 2 (≥10);
the bodies of `FUN_002E4230`/`FUN_002E5270` are missing from the decompiled folder,
so the exact caddie thresholds remain **Unresolved** (the character <5/<10 is a
reasonable inference, not a confirmed caddie rule).

## Bio / advice profile

The MENU bio block is a contiguous text region at file `0x1B181`–`0x1B521`; each
string is preceded by a `Z` text-control byte. The block has no name field, so the
name assignment below is **Inferred by content**; the quoted text itself is
Confirmed at the listed file offset (guest = `0x53CD80 + offset`).

| Caddie | Bio (text at MENU offset) |
|---|---|
| Bertha | "You can count on this big momma for great advice." (`0x1B182`) |
| Kayla | "Returning favorite from Hot Shots 3." (`0x1B1C2`) |
| Amy | "7-year old who loves to help out as a caddie." / "She will give you sweet and honest advice." (`0x1B1F2`, `0x1B222`) |
| Simon | "50-year old pro with a trademark mustache." / "The man golfers can count on." (`0x1B252`, `0x1B282`) |
| Greg | "68-year old butler with a handlebar mustache." / "Gentleman manners bring maturity." (`0x1B2A2`, `0x1B2D2`) |
| Sophie | "27-year old returning caddie from Hot Shots 3." / "Don't let her costume distract you!" (`0x1B302`, `0x1B342`) |
| Kaz | "A 55-year old veteran sushi chef." / "Might seem like a grouch but loves the game." (`0x1B372`, `0x1B3A2`) |
| Mochi | "A 2-year old Boston Terrier caddie." / "Wanders the courses looking for a golf-loving master." (`0x1B3D2`, `0x1B402`) |
| Clank | "The perfect robot side-kick for golfers looking to" / "get a technological edge over the competition!" (`0x1B442`, `0x1B482`) |
| Daxter | "Professional side-kick and fur meister." / "Loves jokes, animals, and hair conditioner." (`0x1B4C2`, `0x1B4F2`) |

The caddie-select UI text confirms the surrounding flow: "List of Caddies available
for play." (`MENU 0x1A3E2`), "Choose your caddie using" and
`%s(Caddie)` (message 0xA5), plus the store/love messages above.

## Stats: what exists and what does not

No numeric caddie golf-stat table was found in the searched data: the SYSTEM table is
names only, the GAME name table is name/abbreviation only, the GAME shop records are
`{type=3, id}` only, and the MENU data found is bios/UI text. The only progression
stat recovered is **love level 0–2** (`FUN_002E4230(0x51C050)`), whose cap of 2 is
confirmed by the case-8 coupon loop; it selects the voice tier. The GAME table at
`0x690E88` that `FUN_0067E2A0` indexes contains the
abbreviation pointer plus display scale/flags (1.0/0.75, 10/20), not
golf stats. The other progression data is **availability (shop/owned)**. That is
consistent with the game's own text: "Frequent use of a character or caddie will
strengthen..." and "The love to %s becomes deep."

**Unresolved:** whether a hidden caddie skill/advice table exists outside the tables
searched; the exact love thresholds inside `FUN_002E4230`; and whether the caddie
affects club selection/advice mechanically or only through voice lines. The
tier-selection rule itself is confirmed: `FUN_0067E2A0` uses `1..love+1`.

## Evidence index

| What | Where |
|---|---|
| Ten names, order | SYSTEM file `0x32BCA0` (load `0x22CC80`), pointers to `0x3654B8..0x365500` |
| Name/abbreviation pairs | GAME file `0x188040` (guest `0x6C4DC0`, load `0x53CD80`), 16-byte records: name at +0, abbrev at +8 |
| Voice paths and tiers | GAME guest `0x6CB7D0`, `0x6CB7F0`; `SND/CA_HONOR/CY_<ABBR>1..3.XB` |
| Models / anims / SE | `CY/MDL0i*` (37), `CY/ANI0i.XB` (10), `CY/SE0i*` (180) |
| Shop type-3 records | GAME guest `0x6BBC60` table, records `0x6BBCB2 + 2*id`; handler `FUN_0067DC10` |
| Caddie availability | SYSTEM `FUN_002E55C0`, fields `0x51BED0+0x8C+id`, `+0x96+id` |
| Type-4 unlock | OFFMN `FUN_0058F090` case 4; `FUN_0058FE00`/`FUN_0058F8F0(4)` for unlock-all |
| Type-8 love | OFFMN `FUN_0058F090` case 8; password table OFFMN `0x5BF4C0`; `Easter Eggs/passwords.csv` |
| Voice tier selection | GAME `FUN_0067E2A0`; abbreviation table `0x690E88`; love level `FUN_002E4230(0x51C050)`; tier `1..love+1` |
| Caddie love value | `0x51C050 + (id-0x18)`; `FUN_002E4230`/`FUN_002E40D0`; cap 2 in `FUN_0058F090` case 8 |
| Store/love messages | MENU message table `0x555EE0`, entries 0x94, 0x98, 0xA5 |
| Bios | MENU file `0x1B181..0x1B521` (text offsets listed above; `Z` control precedes each) |

## Open actions (for the verifier / rebuild)

1. **Amy/Bertha/Greg default unlock:** trace the round-setup/shop initialization that
   sets `0x51BED0+0x8C+id` before any coupon; all ten shop entries exist.
2. **Love thresholds:** the voice-tier rule is confirmed in `FUN_0067E2A0`
   (`tier = 1..love+1`); recover the missing `FUN_002E4230`/`FUN_002E5270` bodies to
   pin the exact love thresholds and separate the shop-availability path
   (`FUN_002E55C0`) from the love path (`FUN_002E4230`).
3. **Numeric stats:** search the caddie select/advice path in GAME for a per-caddie
   stat block; if none exists, record the negative and implement the loyalty/voice
   model instead of inventing stats.
4. **Advice effect:** determine whether caddie advice changes club/aim selection or
   is voice-only; this is the only "behavior" not yet pinned.
5. **Bio order:** confirm the bio→ID mapping against the actual select-screen index
   table (current mapping is content-based and marked Inferred).
6. **Audio cues:** hand the 30 `CA_HONOR` banks and 180 `CY/SE` containers to the
   audio owner (13) for cue-level mapping; this inventory only proves the bank/tier
   layout.

## Gaps owned

GAP-AI-02 (P2), GAP-CADDIE-01 (P1), GAP-CADDIE-02 (P1), GAP-CADDIE-03 (P2) - register: `../00-index/gaps.md`.
