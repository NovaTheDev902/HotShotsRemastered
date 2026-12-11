# 03 — Characters (24 golfers)

**Status:** roster, names, voice folders, model/result/voice asset sets, identity
record layout, and the **24-row gameplay stat table** are backed by static data and
code consumers. Power and Control are Confirmed by their shot consumers; Impact and
Spin are Confirmed as fields by the shot/status consumers and named from the four-stat
order used by the equipment screen. Japanese names, exact love/unlock values, the
`+0x10` curve modifier label, and per-character AI profiles remain **Unresolved**.

**No game run.** Everything below is read from `Full Disassembly/01-iso-extraction`
and the decompiled SYSTEM/GAME/OFFMN/ONMN overlays. No ISO, model, texture, or audio
payload is included here.

## Confirmed anchors

| What | Address / file | Evidence |
|---|---|---|
| 24 English names | SYSTEM `0x32BC40`, 24 pointers | `FUN_002F3B30` returns `(&PTR_s_Phoebe_0032bc40)[index % 0x18]` |
| 24 identity records | SYSTEM `0x3630B0`, 24 pointers | GAME `FUN_005958F0` prints `CHARACTER : %2d %s` from `record + 2` |
| Identity record size | `0x40` bytes each, records `0x32AAC0`–`0x32B0C0` | pointers and fixed stride |
| Default club type | identity record `+0x00` (`u8`, values 0–12) | GAME `FUN_00592AE0` loads `data/club/type_%02d/%s/cl%02d_t%02d_{w,i,p}.mdl`; `FUN_0057ABB0` compares this byte |
| Variant/costume count | identity record `+0x01` (`u8`, 8 or 1) | GAME `FUN_00559400` uses it as an RNG modulus |
| Name | identity record `+0x02`, ASCII | GAME `FUN_005958F0` |
| Voice folder | identity record `+0x12`, 3 lowercase letters | matches `SND/PC_GAME/<ABBR>` and `SND/PC_HONOR/HY_<ABBR>*` |
| Record flags | identity record `+0x34`, 4 bytes | GAME `FUN_00579600` tests byte `+0x34` for an availability/selection branch |
| **24 stat records** | **SYSTEM `0x363110` + id × `0x20`** | GAME consumers below index by participant `+0x1110`, the character id |
| Stat record fields | 5 × `f32` at `+0x00`, `+0x04`, `+0x08`, `+0x0C`, `+0x10` | consumers below; table ends at `0x36340F` |

The same 24 names also exist as a second SYSTEM table at `0x32BC40`, so the name list
and the identity records cross-check byte-for-byte.

## Roster (confirmed)

| ID | Name | Club type | Voice folder | Variant count | PC files | Result costumes |
|---:|---|---:|---|---:|---:|---:|
| 0 | Phoebe | 0 | pho | 8 | 51 | 8 |
| 1 | Mike | 1 | mik | 8 | 51 | 8 |
| 2 | Emma | 7 | emm | 8 | 51 | 8 |
| 3 | Sam | 3 | sam | 8 | 59 | 8 |
| 4 | Misaki | 0 | mis | 8 | 51 | 8 |
| 5 | Brad | 6 | bra | 8 | 51 | 8 |
| 6 | Chaos | 8 | cha | 8 | 51 | 8 |
| 7 | Regis | 9 | reg | 8 | 51 | 8 |
| 8 | Maya | 3 | may | 8 | 51 | 8 |
| 9 | Falcon | 3 | fal | 8 | 51 | 8 |
| 10 | Renee | 2 | ren | 8 | 51 | 8 |
| 11 | Z | 10 | zzz | 8 | 51 | 8 |
| 12 | Mel | 5 | mel | 8 | 59 | 8 |
| 13 | Allan | 3 | all | 8 | 59 | 8 |
| 14 | Tiffany | 0 | tif | 8 | 59 | 8 |
| 15 | Kamala | 0 | kam | 8 | 59 | 8 |
| 16 | Toni | 3 | ton | 8 | 59 | 8 |
| 17 | T-Bone | 4 | tbo | 8 | 59 | 8 |
| 18 | Lin | 0 | lin | 8 | 59 | 8 |
| 19 | Louise | 0 | lou | 8 | 59 | 8 |
| 20 | Zeus | 3 | zeu | 8 | 59 | 8 |
| 21 | Hubert | 12 | hub | 8 | 59 | 8 |
| 22 | Ratchet | 11 | rat | 1 | 59 | 8 |
| 23 | Jak | 3 | jak | 1 | 59 | 8 |

`characters.csv` carries the identity record and asset fields. `character-stats.csv`
is the clean 24-row stat table with one address per row.

## Gameplay stats — SYSTEM `0x363110`

The old candidate at SYSTEM `0x32B780` is a separate 13 × 4 float table. No code
consumer was found for it, and it does **not** match the 24 character ids. It remains
in `club-type-table.csv` only as an untraced candidate; do not use it as character
stats.

The real table is 24 records of `0x20` bytes. The character id from participant
`+0x1110` selects the record directly.

| Offset | Address for id 0 | Meaning | Confidence | Consumer |
|---:|---:|---|---|---|
| `+0x00` | `0x363110` | Power / distance factor | **Confirmed** | GAME `FUN_00581800` adds it to club `+0x00` and ball `+0x00`, then `FUN_00582D50` multiplies the club carry distance by the result |
| `+0x04` | `0x363114` | Control / angular dispersion, **lower is better** | **Confirmed** | GAME `FUN_00582A20` adds it to club `+0x04` and ball `+0x04`, then `FUN_00584160` multiplies by a random signed miss angle |
| `+0x08` | `0x363118` | Impact / timing-deviation field | **Confirmed field; label Inferred** | GAME `FUN_00581960` sums it with club `+0x08` and ball `+0x08`; SYSTEM `FUN_002A6E10` finds its min/max for the stat bars; `FUN_00584160` uses it in the impact/miss branch |
| `+0x0C` | `0x36311C` | Spin / sidespin scale | **Confirmed field; label Inferred** | GAME `FUN_00584160` multiplies the sidespin result by character `+0x0C` plus club `+0x0C` and ball `+0x0C` |
| `+0x10` | `0x363120` | Extra sidespin/curve multiplier | **Inferred** | GAME `FUN_00584160` adds it to the same sidespin multiplier; no independent UI label found |
| `+0x14..+0x1B` | `0x363124` | Shot-tendency/flag bytes | **Unresolved** | read by `FUN_00581A00`, `FUN_00581FE0`, `FUN_00582260` as signed per-club-type modifiers |

The parallel equipment records use the same `+0x00`, `+0x04`, `+0x08`, `+0x0C`
order in OFFMN `FUN_00588A50`, whose four bars supply the Power/Control/Impact/Spin
order. Power and Control are named directly by their character consumers; Impact
and Spin use that four-bar order as an Inferred label. Examples:

- Z (id 11): Power `1.17`, Control `0.60`, Impact `0.75`, Spin `0.95`.
- Phoebe (id 0): Power `1.01`, Control `0.90`, Impact `1.20`, Spin `1.05`.
- Chaos (id 6): Power `1.16`, Control `1.30`, Impact `0.95`, Spin `0.90`.

Power is confirmed by distance: Z's `1.17` versus Phoebe's `1.01` is the same
~1.16 ratio as the two characters' club-carry values through `FUN_00582D50`.
Control is confirmed as a dispersion term by the random signed angle in
`FUN_00584160`; higher values make the miss larger, so the sign is inverted in the
equipment bar drawing (`FUN_00588A50` uses `/-2.0 + 0.5` for that field). Impact
and Spin are the third and fourth bar fields; keep those two labels Inferred until
the status-screen label or font atlas is found.

`character-stats.csv` keeps the raw values and a `control_direction` column. Do not
turn a raw Control value into a letter grade without the game's grade thresholds;
those thresholds are not in this table.

## Asset and voice sets (confirmed)

- **Models:** `PC/PC00` … `PC/PC23`. Each has eight `PCxx00…PCxx07` costume models,
  `PCxxSW00`/`PCxxSW04`, a `CLUB` set, and animation files. Eleven directories have
  51 files and thirteen have 59. The 59-file set has six animation files per costume;
  the 51-file set has five. The split is exactly identity record `+0x34` first-byte
  split (1 → 59 files, 0 → 51 files); the flag's semantic is still Unresolved.
- **Result models:** `RESULT/PC00` … `RESULT/PC23` each have eight `COL00…COL07`
  models. Total 192 result costume models across the roster.
- **Menu models:** `MENU/M_CHAR/COL0/MC00…MC33` has 34 models. The natural split is
  `MC00…MC23` for the 24 golfers and `MC24…MC33` for the ten caddies (Inferred;
  the caddie owner should confirm). `COL4` has 22 files, `MC00…MC21` (no Ratchet/Jak
  variants). `MMCHAR` has four top-menu models (`MC00…MC03`); their character
  mapping is unresolved.
- **Voice:** `MENU/M_VOICE/MEPC00…MEPC23` (24 character voice banks) and
  `TST00…TST23` (24 test banks). `SND/PC_GAME/<ABBR>` has 35 files per character;
  `SND/PC_HONOR/HY_<ABBR>1` and `2` give 48 honor banks. The identity record `+0x12`
  folder is the exact three-letter key.
- **Total:** 24 PC directories, 24 RESULT directories, 24 MEPC banks, 24 TST banks,
  24 PC_GAME directories, 192 PC costume models, 192 result costume models.

## Love, unlock, and AI

- **Unlock:** `MENU.BIN` has the real text “Winning in Normal Mode with a character
  gives you the right to use that character” at file `0x1D201` (guest `0x559F81`),
  plus “You have not defeated this character yet” at `0x1F6A1` (guest `0x55C421`)
  and “You can challenge this character in Hard Mode now” at `0x1F6D1` (guest
  `0x55C451`). The static identity records do not expose a clear initial roster bit;
  record `+0x34` is the only candidate flag and is also the animation-variant
  correlation above. Treat unlock state as **Unresolved** until the save/profile
  table is mapped.
- **Love:** the menu says frequent use strengthens a character/caddie at
  `MENU.BIN` file `0x1C9B1` (guest `0x559731`), and the status help text “Player’s
  Overall Status.” is at `0x1E981` (guest `0x55B701`). No static per-character love
  table was found. Love is a save/profile value, not part of these 0x40-byte
  identity records. **Unresolved.**
- **AI:** `GAME FUN_00559400` selects an opponent from IDs 0–21 with a special case
  for 11 (Z) and uses identity record `+0x01` as a random variant count. GAME
  `FUN_002EAFA0` calls `FUN_002F3A50`, which jitters floats at `object+0x498`
  (count `+0x494`) by ±0.05 and clamps them to 0.25–1.0. No per-character AI
  profile table was found; these are candidate routines, not a recovered profile.
  **Unresolved.**

## Japanese names

The NTSC/U SYSTEM name table is ASCII English only. No Japanese name table was found
in SYSTEM, MENU, or the decoded XB text. Mark every `name_japanese` empty rather than
inventing a transliteration. **Unresolved.**

## Gaps and exact next steps

1. **Stat labels:** Power and Control are confirmed; Impact and Spin are confirmed
   fields with a four-bar/equipment order. Find the status-screen art or font atlas
   that labels those two bars before relabeling them as fully Confirmed names.
2. **Curve field `+0x10`:** it scales sidespin but has no independent UI label.
   Trace the character-select help text binding before naming it.
3. **Flags `+0x14..+0x1B`:** these gate per-club-type shot tendencies. Trace
   `FUN_00581A00`/`FUN_00582260` to map the four signed bytes to draw/fade/high/low.
4. **Unlock/love:** map the save/profile fields and the identity record `+0x34`
   flags; use the save-format owner’s field map.
5. **AI profile:** trace the `FUN_002EAFA0` object at `+0x1a8` and the
   `+0x494/+0x498` array; that is the strongest AI-skill candidate.
6. **Menu model mapping:** identify the four `MMCHAR/MC00…MC03` top-menu characters
   and the caddie boundary `MC24…MC33`.
7. **Japanese names:** check a Japanese-region executable/overlay if one is obtained;
   this NTSC/U disc does not contain them in the inspected tables.

## Reproduce

```bash
cd docs/superpowers/re/03-characters
py -3 tools/extract_characters.py
py -3 tools/validate_stats.py
```

The scripts assert 24 names, 24 identity records, 24 stat records, the known
Phoebe/Chaos values, all 24 PC/RESULT directories, and all 24 MEPC voice banks.
Output: `characters.csv`, `character-stats.csv`, `characters.json`,
`club-type-table.csv`. It exited 0 on this checkout.

## Gaps owned

GAP-CHAR-02 (P1), GAP-CHAR-03 (P1) - register: `../00-index/gaps.md`.
