# 08 — Encounters

Static inventory of every encounter/match format the disc exposes, plus the
opponent and stage tables behind them. No game process, replay, screenshot, or
build tree was used in this work.

## What is here

| File | Contents |
|---|---|
| `encounters.csv` | 64 rows: tournament formats/stages/title cards, 40 VS presets, Match Play options, Stroke, Multiplayer, Training, Mini Game, Network VS, cups |
| `vs-presets.csv` | 40 raw 16-byte VS preset records (20 normal, 20 hard) with character and course names |
| `tournament-stages.csv` | 9 raw 20-byte tournament stage records with featured character IDs |
| `rules.md` | Format rules, mode-ID evidence, reward matrix, confidence, gaps |
| `tools/dump_encounter_tables.py` | Reproduces the three CSVs from the extracted `SYSTEM.BIN`/`OFFMN.BIN` |

Reproduce:

```bash
cd docs/superpowers/re/08-encounters
py -3 tools/dump_encounter_tables.py
```

Expected: `wrote 64 encounter rows`, `VS presets: 40 (20 normal + 20 hard)`,
`tournament stages: 9`, `characters: 24; caddies: 10; named courses: 13`.

## Confirmed

- **Tournament**: 18-hole stroke game (`MENU 0x556C21`). Stage Trial
  progression uses `be9c` (0..9) and a 100-point `bea0` bar
  (`GAME FUN_0067C180`, `FUN_00663B30`); stage 9 clears. The stage-lowering
  password clamps `be9c` to `[0,9]` (`OFFMN FUN_0058F090` type 6).
- **Tournament rewards** are literal strings at `GAME 0x6CB088..0x6CB2B8`:
  rank S/A/B/C/D/E, failed Stage Trial, promotion, new Stage Trial, acquired
  course, mirrored course, back tee, Advanced Mode.
- **128 `Zenkoku_Title` cards**: `GAME 0x6CAE30` formats
  `Zenkoku_Title/sztitle_%03d.tm2`; exactly 128 `GAME/PVMNT*.XB` files exist.
- **VS**: 9-hole match play (`MENU 0x556C61`; `FUN_0056B3A0` sets 9 holes for
  `bc91` 4). Normal wins unlock character use; Hard wins unlock costumes
  (`MENU 0x559F81`, `0x559FE1`); VS-clear/loyalty is on the status screen.
- **VS preset table**: `OFFMN 0x5BE530`, 40 x 16-byte records. `FUN_005782C0`
  uses it for `bc90==2`; `FUN_0056BC60` computes the index as `a + b*20`, and
  `FUN_005782C0` treats index > `0x13` as the hard variant. First byte is a
  character ID; byte 6 indexes a course.
- **Match Play**: 2 players, 9 holes, most holes won (`MENU 0x556DB1`).
  Pairwise match sorting is confirmed by `FUN_0058FE00` cases 1/4. Options:
  points match, betting, HSGF! rules, handicap, Pinch-Hit Coupon
  (`MENU 0x55AB61..0x55AEC1`).
- **Stroke Play**: 18 holes, lowest total (`MENU 0x556D81`); `FUN_005B45E0`
  sets `bc91=0`, 18 holes. Single-player results update status; multiplayer
  (1-4 players) does not (`MENU 0x556A31..0x556AD5`).
- **Training/Mini/Network**: Training Normal/Putter and Mini Game par-3/
  mini-golf descriptions are literal MENU text; network VS has literal
  "Opponent connection error"/"Your opponent has exited" strings.

## Inferred (not asserted as proven)

- The 40-entry `0x5BE530` table is the **VS opponent preset** list. It has 20
  characters and exactly splits into 20 normal + 20 hard records, and it is
  read by the `bc90==2` setup that `FUN_0056B3A0` gives 9 holes; that is strong
  but not a menu-to-table trace.
- `SYSTEM 0x364E7C` is the **tournament stage** table; stage 0 uses record 1,
  stage 8 uses record 9, and stage 9 uses the zero record. The first byte is a
  character ID and `FUN_005787D0` adds it as a participant; the exact role
  (featured rival/field filler/unlock target) is not proven.
- `bc91` mapping: 2 = Tournament stage mode, 4 = VS, 1 = Match Play, 0 =
  Stroke Play, 3/5 = Training/Mini candidates, 7 = unresolved 9-hole stroke
  variant. The formats themselves are confirmed from MENU; the mode-byte
  assignment is inferred from `FUN_005816D0`, `FUN_0056B3A0`, `FUN_0058FE00`,
  `FUN_0067C180`.

## Unresolved gaps

1. **Tournament field size** and the semantics of the 20-byte stage record
   fields (especially `+8`, negative for later stages).
2. **Names on the 128 `Zenkoku_Title` cards**; they are TIM2 textures, not
   inline text. Count is confirmed, names are not.
3. **VS unlock mapping**: which preset unlocks which character/costume, and
   why Phoebe (0), Mike (1), Mel (12), and Tiffany (14) are absent from the
   40-entry table while the roster has 24.
4. **Match Play math**: points-match scoring, betting payout, handicap, and
   HSGF! rule IDs/order. The option strings are confirmed; formulas are not.
5. **Training/Mini mode IDs**: tie `bc91` 3/5/7 to the menu items and the
   `title_tr`/`title_mini` screens.
6. **Cup mapping**: the 54 `GE/CUP` assets are confirmed; which rank/course
   each cup belongs to is inferred only.

## Evidence index

- `MENU 0x556C21` Tournament; `0x556C61` VS; `0x556CB1` Training;
  `0x556D21` Mini; `0x556D81` Stroke; `0x556DB1` Match.
- `MENU 0x559A11` VS opponent select; `0x559A71` icon progression;
  `0x559F81` Normal unlock; `0x559FE1` Hard costume unlock.
- `MENU 0x55AB61..0x55AEC1` round settings/rules; `0x55B811` "Tourney Stage."
- `OFFMN FUN_005816D0` `bc90`→`bc91`; `FUN_0056B3A0` hole counts;
  `FUN_0058FE00` match-vs-stroke sorting; `FUN_005782C0` VS preset use;
  `FUN_005787D0` stage participant; `FUN_00598EF0` stage setup;
  `FUN_0058F090` stage-down password.
- `GAME FUN_0067C180` stage bar; `FUN_00663B30` 100-point advance;
  `FUN_0067B8B0` stage advance/clear; `FUN_0066A1E0` result messages;
  `FUN_00662190` `Zenkoku_Title` path.
- `SYSTEM 0x32BC40` 24 characters; `0x32BCA0` 10 caddies;
  `0x32BCD0` 13 courses; `0x364E7C` stage table; `0x346BD0+` cup paths.
- Assets: `GAME/PVMNT000..127.XB` (128 title cards), `GAME/PVM.XB` (preview
  textures), `GAME/GMMTRN.XB`/`GMMC.XB` (training/message textures),
  `GE/CUP/CUP*.XB` (54 cup/trophy files).

## Gaps owned

GAP-ENC-01 (P1), GAP-ENC-02 (P1), GAP-ENC-03 (P1), GAP-ENC-04 (P2) - register: `../00-index/gaps.md`.
