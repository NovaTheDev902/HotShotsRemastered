# Encounter rules and formats

This file explains what the encounter tables mean. `encounters.csv` is the
machine-readable inventory. Guest addresses use the overlay load addresses:
SYSTEM `0x22CC80`, MENU/GAME/MOVIE `0x53CD80`, OFFMN/ONMN `0x55FB80`.

Labels: **Confirmed** = read from code/data and cross-checked; **Inferred** =
consistent with several independent reads but not proven; **Unresolved** = a
named gap with the next concrete step.

## 1. Mode IDs behind the encounters

`OFFMN FUN_005816D0` maps the menu/round-setup value `bc90` to the gameplay
mode byte `bc91`:

| `bc90` | `bc91` | Evidence | Best reading |
|---|---|---|---|
| 0, 7 | 2 | `FUN_005816D0` default | Tournament / stage-trial family (strong: `FUN_0067C180` uses `bc91==2` for the Stage Trial bar) |
| 1 | 3 | `FUN_005816D0` case 1 | unresolved 18-hole stroke variant (Tournament candidate) |
| 2 | 4 | `FUN_005816D0` case 2 | VS (strong: `FUN_005782C0` reads the 40-entry VS preset table for `bc90==2`; 9 holes in `FUN_0056B3A0`) |
| 3 | 5 | `FUN_005816D0` case 3 | Training candidate (unresolved) |
| 4, 8, 10 | 0 | `FUN_005816D0` cases 4/8/10 | Stroke Play (strong: 18 holes in `FUN_0056B3A0`; stroke sort in `FUN_0058FE00`) |
| 5, 6, 11, 12 | 7 | `FUN_005816D0` cases 5/6/11/12 | unresolved 9-hole stroke variant (4P/Mini candidate) |
| 9 | 1 | `FUN_005816D0` case 9 | Match Play (strong: pairwise match sort in `FUN_0058FE00`; 9 holes in `FUN_0056B3A0`) |

`bc91` is not a menu label. The menu descriptions are separate strings (see
section 2). The mapping above is enough to associate the tables with encounter
families, not to prove every menu-item code.

`FUN_0056B3A0` confirms the hole counts used by the format: `bc91` 1 and 4 are
9-hole modes (`bRam0051bce1 = 9`), while `bc91` 6 is 18-hole. `FUN_0058FE00`
confirms the result sorting: cases 1 and 4 compare participants pairwise (match
play), while 0/2/3/5/6/7/8 sort by stroke score.

## 2. Confirmed mode formats from MENU text

These are literal strings in `MENU.BIN`; the quoted text is exact.

| Mode | MENU source | Format text |
|---|---|---|
| Tournament | `0x556C21` | "Tournament mode. Play 18 holes in a stroke game." |
| VS | `0x556C61`, `0x559A71` | "Battle the top HSGF! characters in a 9-hole intensive match." / "Character icons will change as the VS Mode progresses." |
| Training | `0x556CB1`, `0x556CF1` | "Practice mode for overcoming your least favorite-courses. Play in Normal Mode or Putter Mode." |
| Mini Game | `0x556D21`, `0x556D61` | "In the Mini Game mode, you can play either a par 3 course or Mini-golf." |
| Stroke Play | `0x556D81` | "Play for the lowest total strokes." |
| Match Play | `0x556DB1` | "A 2 player competition to win the most holes in a match." |
| Results/status | `0x556DF1`, `0x556E21` | "View round results, character loyalty, VS clear status, etc." |
| Multiplayer | `0x556A91`, `0x556AC1` | "Multiplayer mode for 1-4 players" / "Game results will not affect player status" |

The mode title images corroborate the set: `title_tour` (`0x556520`),
`title_vs` (`0x556540`), `title_tr` (`0x556560`), `title_mini` (`0x556580`),
`title_4P` (`0x5565A0`), `title_st` (`0x5565C0`), `title_mt` (`0x5565E0`).
The short names are file names; the full display names above are the MENU text.

## 3. Tournament

### Format

- 18 holes, stroke play; one human plus a CPU field. **Confirmed** format text;
  field size **Unresolved**.
- Stage Trial progression: `bRam0051be9c` is the stage (0..9), `uRam0051bea0`
  is the stage-point counter. `FUN_0067C180` shows the stage bar when
  `bc91==2 && be9c < 9 && bea0 < 100`; `FUN_00663B30` advances `bea0` and
  fires the `0x14` event at 100. When the stage advances, `FUN_0067B8B0`
  increments `be9c` up to 9 and sets `bc9a=1` at stage 9.
- Rank strings: `S Rank`..`E Rank` at GAME `0x6CB088`..`0x6CB0B0`;
  "Your round quality" at `0x6CB0C0`.
- The stage-lowering password is OFFMN `FUN_0058F090` type 6: it decrements
  `bRam0051be9c`, clamps it to `[DAT_005bbac8, DAT_005bbad0]` = `[0, 9]`, and
  clears `uRam0051bea0`. The password table labels this effect "tourney stage
  lowered" (`dump_passwords.py`).

### Stage table

`SYSTEM 0x364E7C` holds 20-byte records. The stage code reads record
`be9c + 1`, so stage 0 uses record 1. The first byte of each record is a
character ID. The remaining fields are documented raw in
`tournament-stages.csv`; their meaning is **Unresolved**.

| Stage | Record | Featured character | Record +8 |
|---|---|---|---|
| 0 | 1 | Renee (10) | 4 |
| 1 | 2 | Mike (1) | 1 |
| 2 | 3 | Maya (8) | 1 |
| 3 | 4 | Emma (2) | -3 |
| 4 | 5 | Falcon (9) | 0 |
| 5 | 6 | Sam (3) | -3 |
| 6 | 7 | Regis (7) | -3 |
| 7 | 8 | Misaki (4) | -4 |
| 8 | 9 | Chaos (6) | -3 |
| 9 | 10 | none (zero record) | 0 |

The table is used by `FUN_005787D0` to add a stage participant, and by
`FUN_00598EF0` for stage setup. The "featured character" reading is
**Inferred**: the byte is a character ID and the code adds it as a participant,
but the exact field role (featured rival, field filler, or unlock target) is not
proven.

### 128 `Zenkoku_Title` cards

`GAME 0x6CAE30` formats
`data/msg/prvw/Zenkoku_Title/sztitle_%03d.tm2`. There are exactly 128 files
`GAME/PVMNT000.XB`..`PVMNT127.XB`, each holding one TIM2 title image. The
count is **Confirmed**; the event names are texture-rendered and are
**Unresolved** (no text table found). `PVM.XB` is the preview texture set, and
`GMMTRN.XB`/`GMMC.XB` are training/message textures, not encounter data.

### Rewards

`GAME FUN_0066A1E0` and its string table (`0x6CB0C0`..`0x6CB2B8`) define the
result messages:

| Case | Message / effect |
|---|---|
| 0 | round quality rank (`S`..`E`) |
| 1 | "You failed the Stage Trial." |
| 2 | "You can now play as `<character>`." |
| 3 | "Your loyalty for `<character>` has gone up!" |
| 4 | "You have been promoted to the `<rank>` level." |
| 5 | "The `<stage>` Stage Trial is now available!" |
| 6 | "You have acquired `<course>` course." |
| 7 | "You have been promoted to the `<stage>` Stage." |
| 8 | mirrored course / back tee / Advanced Mode |
| 9 | "You can now play against hard level `<character>`" |
| 10 | "Continue playing?" |
| 0xB | round quality rank (alternate result path) |

Cases 1/5/7 and the GAME strings are the tournament stage-trial/reward path.
Cases 2/3/9 are also used by the character-progression/VS path; the shared
result screen does not by itself prove which mode is active. The 54
`GE/CUP/CUP*.XB` files (13 courses x 4 variants, plus one each for courses 14
and 15) are the cup/trophy assets; `SYSTEM 0x346BD0+` lists their load paths.

## 4. VS

### Format

- 9 holes, match play; one human versus one CPU. **Confirmed** MENU text and
  `FUN_0056B3A0` (`bc91` 4 -> 9 holes).
- Normal mode wins unlock the character's use; Hard mode wins unlock costumes
  (`MENU 0x559F81`, `0x559FE1`). Loyalty/VS-clear status is shown on the status
  screen (`MENU 0x556E21`).
- "Select opponent using directional buttons" (`MENU 0x559A11`); "Character
  icons will change as the VS Mode progresses" (`MENU 0x559A71`).
- The 24-character roster is in SYSTEM `0x32BC40`. The VS preset table covers
  20 of them; Phoebe (0), Mike (1), Mel (12) and Tiffany (14) are absent from
  both the normal and hard halves. Whether they are default characters,
  human-only characters, or another unlock path is **Unresolved**.

### 40-entry preset table

`OFFMN 0x5BE530` holds 16-byte records. `FUN_005782C0` uses the table when
`bc90==2`; `FUN_0056BC60` computes the index as `a + b*20`, and
`FUN_005782C0` treats `index > 0x13` as the hard variant. The first byte is a
character ID; byte 6 indexes a course; the meaning of the `24,8,8` fields and
the remaining flag bytes is **Unresolved**.

| Index | Char (id) | Course (id) |
|---|---|---|
| 0 | Sam (3) | Kawana Hotel G.C. (11) |
| 1 | Lin (18) | Silk Road Classic (8) |
| 2 | Misaki (4) | course 13 (unresolved) |
| 3 | Kamala (15) | course 13 |
| 4 | Brad (5) | course 13 |
| 5 | Allan (13) | course 13 |
| 6 | T-Bone (17) | Blue Lagoon C.C. (9) |
| 7 | Falcon (9) | Aloha Beach Resort (1) |
| 8 | Jak (23) | course 13 |
| 9 | Ratchet (22) | course 13 |
| 10 | Chaos (6) | course 13 |
| 11 | Z (11) | course 13 |
| 12 | Maya (8) | course 13 |
| 13 | Regis (7) | course 13 |
| 14 | Renee (10) | course 13 |
| 15 | Zeus (20) | course 13 |
| 16 | Toni (16) | course 13 |
| 17 | Emma (2) | course 13 |
| 18 | Louise (19) | course 13 |
| 19 | Hubert (21) | course 13 |

Indices 20-39 repeat the same 20 characters as the hard variants; their
costume byte is usually 2 and their course is usually 13. `vs-presets.csv`
contains the full raw records and flags.

Course 13 is outside the 13-entry named-course table (`0x32BCD0`, indices
0..12). It may be one of the hidden courses 14/15; that mapping is
**Unresolved**.

### Hard-level result

GAME `0x6CB270` reads "You can now play against hard level `<character>`".
This confirms a hard-level opponent unlock path; the exact table index/order
that maps a preset to that message is **Inferred** from the 20/20 split.

## 5. Match Play

- 9 holes, 2 players, most holes won (`MENU 0x556DB1`; 9 holes from
  `FUN_0056B3A0` when `bc91==1`). Pairwise match sorting is confirmed by
  `FUN_0058FE00` cases 1/4.
- Round settings visible in MENU:
  - Wind strength (`0x55AB61`).
  - Handicap (`0x55ABB1`, `0x55AEF1`).
  - Points Match ON/OFF (`0x55ABF7`).
  - Betting (`0x55AC41`): "Betting applied. Multiple selections allowed."
  - HSGF! Rule (`0x55AC71`): "Set HSGF! Rule. Multiple rules allowed."
  - Pinch-Hit Coupon (`0x55ACA1`).
  - Easy Mode / Standard Mode (`0x55ACC1`, `0x55AD28`, `0x55AD61`).
- HSGF! rule strings: +2 for rough (`0x55ADC1`), a penalty is issued
  (`0x55ADF1`), +2 for sand (`0x55AE11`), +2 for tree (`0x55AE41`), backspins
  ineffective (`0x55AE61`), cup larger than normal (`0x55AE91`), handicap
  calculated using a hidden hole (`0x55AEC1`). The exact rule IDs, order, and
  scoring math are **Unresolved**.
- Points Match and betting are transactions/score modifiers; their payout
  formulas are **Unresolved**.

## 6. Stroke Play and multiplayer

- Stroke Play: 18 holes, lowest total (`MENU 0x556D81`); single-player results
  update status (`MENU 0x556A31`, `0x556A61`). `FUN_005B45E0` sets `bc91=0`,
  18 holes, and copies 24 character records.
- Multiplayer: 1-4 players (`MENU 0x556A91`), results do not affect player
  status (`MENU 0x556AC1`, `0x556AD5`). `title_4P`, `title_st`, and `title_mt`
  indicate Stroke/Match sub-modes. Which menu item/code selects which sub-mode
  is **Unresolved**.

## 7. Training, Mini Game, Network

- Training: practice on least-favorite courses; Normal or Putter Mode
  (`MENU 0x556CB1`, `0x556CF1`). No CPU opponent; reward/status effect
  **Unresolved**.
- Mini Game: par 3 course or Mini-golf (`MENU 0x556D21`, `0x556D61`). No CPU
  opponent; mode-ID mapping and reward **Unresolved**.
- Network VS: GAME `0x6BD1B0` "Opponent connection error." and
  `0x6BD200` "Your opponent has exited. Ending game."; MENU3 `NET*` assets.
  Catalogue only; the local rebuild is not implementing netplay.

## 8. Encounter/reward matrix

| Encounter | Opponent/slots | Reward evidence | Confidence |
|---|---|---|---|
| Tournament Stage Trial | CPU field + featured stage character | rank, promotion, course, mirror/back tee, Advanced Mode, next trial | Format Confirmed; field/table Inferred |
| Tournament final (stage 9) | human + field, no featured record | stage clear/tournament result | Inferred |
| Tournament title cards | 128 `Zenkoku_Title` images | event presentation | Count Confirmed; names Unresolved |
| VS normal preset | 20 CPU presets | character use, loyalty, points | Table Confirmed; VS role Inferred |
| VS hard preset | 20 CPU presets | costume, hard-level opponent | Table Confirmed; hard role Inferred |
| Match Play 2P | 2 human players | match result; points/betting | Format Confirmed; math Unresolved |
| Stroke Play 1P/4P | 1 human or 1-4 humans | points/status (1P); no status (4P) | Format Confirmed; mapping Inferred |
| Training/Mini | 1 human, no opponent | practice/records | Description Confirmed; mode IDs Unresolved |
| Network VS | 2 network players | out of scope | Strings Confirmed; rules Unresolved |

## 9. Gaps and next actions

1. **Tournament field size and stage-record semantics** — read the callers of
   `FUN_005787D0`/`FUN_00598EF0` and decode the 20-byte stage record fields
   (especially `+8`, which is negative for later stages). Next: static
   decompile of the stage setup path, no live run.
2. **Tournament event names** — the 128 `Zenkoku_Title` cards are TIM2
   textures. Next: decode a TIM2 to an image and OCR/compare; do not guess
   names from filenames.
3. **VS preset role and unlock mapping** — prove that `0x5BE530` is the VS
   opponent list (not a generic match preset) by tracing the screen that
   writes `0x5C1A90`/`0x5C1A98`, and map each preset to the character/costume
   unlock. Next: static trace of `FUN_0056BC60` callers.
4. **Missing four roster characters** — explain Phoebe/Mike/Mel/Tiffany absence
   from the 40-entry preset table.
5. **Match Play formulas** — points-match, betting, handicap, and the HSGF!
   rules need their scoring functions and field offsets.
6. **Training/Mini mode IDs** — tie `bc91` 3/5/7 to the menu items and the
   `GMMTRN`/`title_tr`/`title_mini` screens.
7. **Cup mapping** — map the 54 `GE/CUP` assets to tournament ranks/courses;
   the load paths are confirmed, the encounter role is inferred.
