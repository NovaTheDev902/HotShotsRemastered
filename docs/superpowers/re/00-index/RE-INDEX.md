# RE-INDEX — master inventory (SCUS-97401)

**Date:** 2026-12-07, refreshed 2026-12-10. **Scope:** static reverse engineering of the NTSC disc.
**No game, replay, screenshot, emulator, or build was run for this index or for owners 01–19.**
Live captures cited as evidence (e.g. `live-captures-20261208.md`) were produced in separate sessions.

## Executive status

- **19/19 owner folders exist**, each with a README and data. The 24 checked CSVs all parse
  with a consistent column count and the owners' reported rows; `tools/verify_counts.py`
  exits 0 (`checked=24 errors=0`). The second-wave validators also exit 0:
  `check_surfaces.py`, `check_screen_objects.py`, `verify_round_layout.py`,
  `verify_staging_manifest.py`, `audit_putt_fields.py`, `validate_ai.py`,
  `verify_scoring.py`, `verify_states.py`, `check_phase0.py`, `check_index.py`, and
  `scan_event_index.py`.
- **Canonical/Phase 0:** `canonical-data.md` names `06-shop-items/coupons.csv` as the
  authoritative 102-row coupon table and `02-holes/course-summary.csv` as the yardage
  source. `phase0/` contains the five row-level worklists (15/972/24/16/128 rows); they
  are checklists, not completed truth, until the P0 gaps close.
- **Content is broadly reversed:** all 15 course slots, 972 present hole assets and 4,770
  selectable cup candidates, 24 golfers, 10 caddies, 8 club sets and 8 balls with 32 stat
  records, 59 shop items, 144 catalog slots, 102 coupons, 82 menu nodes, 64 encounter rows,
  10 tournament stage names, 199 unlock rows, 58 save fields, 849 messages, 1,040 audio
  banks, 3 present movies, 6,125 XB containers, 15,091 functions, 95 state rows, 24
  AI/character records, and 98 simulation fields are inventoried with addresses.
- **Par is now a confirmed table:** `02-holes/par-table.csv` has 243 rows read from
  `0x513390` (four identical saved dumps); 918 regular present hole rows are filled, with
  totals 72×10, 71×2, 27×3. The 54 present extra-slot rows (60 possible) have no par entry.
- **Content is not finished:** residual HMP materials 5/11/12, per-hole handicap and the envir
  tee transform (`GAP-HOLE-03` P1, `GAP-HOLE-05` P2); the 128 tournament event mappings, the
  meter-object identity and its missing 16-bit writer, the extra-slot separate-mode role, the
  root menu icon binding, a natural in-progress save, texture-rendered text, audio cue
  indices, movie handoff, and the MDL/0x50 payload parsers remain open. Cup selection,
  character/equipment stats, score/penalty, the save inverse serializer, tournament stage
  configuration, AI profile layout, and SYSTEM boundary classification are closed. The
  register has **45 gaps: 2 P0, 29 P1, 14 P2**. The full register is `gaps.md`; the rebuild
  sequence is `rebuild-order.md`.
- **No live claim is Tournament evidence.** The saved `tourcshot2`/`tourdown2` dumps are
  mode `0x51BC91=2` (1P stroke) and `tourtee` is mode 0 at a pre-round 3-player board. No
  existing capture has mode 6. The old “Tournament” M2 label is re-opened; see the warning
  below and `09-tournament/M2-NOTE.md`.

## Master inventory

| # | Domain | Folder | Confirmed contents | Key counts | Primary evidence | Confidence | Gaps |
|---:|---|---|---|---|---|---|---|
| 01 | Courses | `01-courses` | 15 slots; 13 named; 12 18-hole; 13–15 short; 14/15 SSN0-only; descriptions/prefixes | 15 slots, 13 names | SYSTEM `0x32BCD0`; `CRS/CMN01..15`; MENU descriptions | High names / Medium counts | `GAP-COURSE-02..03` |
| 02 | Holes | `02-holes` | HMP parser/query, 1.3 m and 0.5 m transforms, category-7 cup selector; envir/plant/GRD; 972 present assets; 243-row par table | 1,140 rows / 972 present / 4,770 cups / 243 par rows | `CRS/SSN*/HOL*.XB`; GAME `FUN_0053ED40`/`FUN_0053F5D0`/`FUN_0055B4A0`; SYSTEM `FUN_002E9CD0`; `FUN_002e9b70`/`0x513390` | High geometry/cup / Medium labels | `GAP-HOLE-03..05` |
| 03 | Characters | `03-characters` | 24 names, 0x40 identity records, voice folders, PC/result costumes, 24 gameplay stat records | 24 / 24 stat rows | SYSTEM `0x32BC40`/`0x3630B0`/`0x363110`; GAME `FUN_00581800`/`FUN_00582A20`/`FUN_00584160` | High roster/stats | `GAP-CHAR-02..03` |
| 04 | Caddies | `04-caddies` | 10 names/abbreviations, 30 voice banks, 37 models, 180 SE, love tiers, coupons | 10 | SYSTEM `0x32BCA0`; GAME `0x6C4DC0`; `FUN_0067E2A0` | High roster / Medium stats | `GAP-CADDIE-01..03` |
| 05 | Equipment | `05-equipment` | 8 club sets, 8 balls, models, descriptions, 20 coupons, 32 numeric stat records | 16 base / 32 stats / 20 coupons | SYSTEM `0x32BD10`/`0x32BD30`/`0x363470`/`0x363770`; GAME `FUN_00581800`/`FUN_00588A50` | High stats / Medium text map | `GAP-EQUIP-02` |
| 06 | Shop/items | `06-shop-items` | 59 items, 144 slots, 57 priced, 102 coupons, purchase flow | 59 items / 144 slots / 102 coupons | OFFMN `0x5BC1B0`, `0x5BF4C0`; `FUN_005A6740` | High | `GAP-SHOP-01` |
| 07 | Modes/flow | `07-modes-flow` | 20-state MENU controller, 13 item codes, screen archive map, network catalog | 82 nodes | MENU `0x53F7E0`/`0x53CFF0`/`0x53D930`; SYSTEM archive manifest | Medium | `GAP-MODE-01..04` |
| 08 | Encounters | `08-encounters` | Tournament/VS/Match/Stroke/Training/Mini rules; 40 VS presets; 9 active stage records | 64 rows | MENU `0x556C21..`; OFFMN `0x5BE530`; SYSTEM `0x364E7C` | Medium | `GAP-ENC-01..04` |
| 09 | Tournament | `09-tournament` | 10 stage names, 9 confirmed stage course/season/tee records, 128 title assets, 54 cup assets, rewards | 10 stages / 128 events | SYSTEM `0x32BD90`; `0x364E7C`; GAME `0x6CAE30`; `event-index-access.csv`; `trace-event-record-report.txt` | High names/stage config / Event map open (no shipped writer) | `GAP-M2-01`, `GAP-TOUR-01..03` |
| 10 | Progression | `10-progression` | 199 unlock rows, AFGSHA 12-call map, 102 passwords, love/stage fields | 199 unlocks / 102 passwords | OFFMN `0x58FE00`, `0x5BF4C0`; MENU `0x546330` | High | `GAP-PROG-01..03` |
| 11 | Save | `11-save` | 0x1F194 slot, XOR checksum, 58 fields, inverse serializer, 13×0x514 course region | 58 fields | MENU `0x542DB0`/`0x550DA0`/`0x543F80`/`0x54F4F0`/`0x54F500` | High container/serializer / Medium round semantics | `GAP-SAVE-01` |
| 12 | UI/text | `12-ui-text` | 849 MENU rows, 122 SYSTEM names, 331 GAME strings, font/encoding map | 849 messages | MENU `0x555EE0`/`0x554E20`; SYSTEM `0x32B*` | Medium | `GAP-UI-01..03` |
| 13 | Audio | `13-audio` | 1,071 XB files, 4,359 entries, 1,040 banks, voice/BGM/SE ownership | 1,040 banks | `SND/*`, `MENU/M_SND`, `M_VOICE` | High inventory / Medium cues | `GAP-AUDIO-01..03` |
| 14 | Movies | `14-movies` | 3 present PSS, 3 debug-only absent, production table, triggers, player flow | 6 table rows / 3 present | SYSTEM `0x32B180`; MENU `0x53F840`/`0x53F900`; OFFMN | High metadata / Medium handoff | `GAP-MOVIE-01..02` |
| 15 | Assets | `15-assets` | 6,125 XB / 6,174 files / 144,138 entries; codecs, directories, formats | 6,125 containers | `disc-inventory.json`; `xb_extract.py` | High | `GAP-ASSET-01..02` |
| 16 | Overlays | `16-overlays` | 8 binaries, 15,091 functions, 657 named, SYSTEM boundary classified, 26-row staging backlog | 8 / 15,091 / 657 / 26 backlog | decompile-index + symbol maps + `PORT-MAP` + `staging-manifest.csv` | High counts / Low naming | `GAP-OVERLAY-02..03` |
| 17 | State machines | `17-state-machines` | 16 machines, 95 rows; swing gate, `+0x1CD`, putting, camera, meter vtable slot | 95 rows / 16 machines | GAME `FUN_00647180`, `FUN_0055DF50`, `FUN_00565890` | Medium | `GAP-STATE-02..03` |
| 18 | AI | `18-ai` | 24 character/AI records, 40 VS presets, CPU generator, target/club search; no separate AI table | 24 records | SYSTEM `0x363110`; GAME `FUN_005882E0` | Medium | `GAP-AI-02` |
| 19 | Simulation | `19-simulation` | 9-state meter, gate, RNG, wind/flight, scoring fields, 25 result codes and penalty path | 98 fields | GAME `FUN_00647180`, `FUN_0059DF20`, `FUN_0054B370`, `FUN_0060DC40` | Medium | `GAP-SIM-02..03` |

## Count reconciliation

These are the conflicts the verifier checked; where owners differ, the stronger evidence is named.

| Conflict | Resolution | Stronger evidence |
|---|---|---|
| 15 `CRS` courses vs 13 named/password courses | 15 slots; 13 normal names; 14/15 are the two practice/mini-golf layouts, absent from the 13-name SYSTEM table and the type-3 password list, and present only in `SSN0`. | 01 names + 15 descriptions; 02 file rows; 10 password table. |
| 18/9 playable + extra asset | 12 courses have 18 regular holes plus one extra asset (19 `HOL` rows). Courses 13–15 have 9 regular holes plus one extra asset (`HOL<cc>09`); `holes.csv` marks the extra row, and `course-summary.csv` sums only regular holes. Round length is confirmed 18/9 and no mode writes 19/10, so the extra row is excluded from a round; only its separate-mode role is open (`GAP-HOLE-04`). | `02-holes` relabel + `course-summary.csv`; `0x513370`/`FUN_0055B4A0`; 404y HUD match. |
| `HOL0100` = practice/range vs hole 1 | `02-holes` shows `hole=1`, `hole_index=0`, `hole_kind=regular`, 404y, confirmed PAR4; the HMP entry `hakone_h00` is zero-based hole 1, not a range. 01’s “h00 practice” label is therefore superseded. | 02 CSV + `FUN_00613230`; the 404y HUD match. |
| 24 golfers vs 24 PC/KC vs 40 VS vs 24 AI | 24 golfers; 24 `PC` player costume sets; `KC` is also player costume/model data, **not** caddies; 40 VS preset records = 20 normal + 20 hard, 20 unique characters (Phoebe, Mike, Mel, Tiffany absent); the 24 AI rows are the character records at SYSTEM `0x363110`, not a second table. | 03 roster/records; 04 warning; 08 `vs-presets.csv`; 18 `ai-profiles.csv`. |
| 10 caddies vs 30 `CA_HONOR` banks | 10 caddies × 3 love-gated voice tiers; 37 models, 180 SE. | 04 `FUN_0067E2A0`; 13 audio inventory. |
| 59 shop items vs 144 slots vs 57 priced | 144 catalog slots = 5 clubs + 7 balls + 8 courses + 7 caddies + 57 items + 60 empty. 57 items have prices; 2 (Ratchet/Jak costumes) are name-only/cut. | 06 `catalog.csv` at OFFMN `0x5BC1B0`; `validate_shop.py` PASS. |
| 05 runtime record vs 06 static catalog prices | **06 is the static source:** the 144-slot catalog has 57 sold prices (1,000–45,000). 05 now imports the 12 sold base equipment prices (5 clubs + 7 balls); the four base items with no sold slot are `Not sold`. 05’s runtime `+0x08` remains the purchase-path record, not the static table. | 06 `FUN_005A8700` copies 0xB40 bytes from `0x5BC1B0`; 05 base rows; 06 `catalog.csv`. |
| 10 tournament stages vs 9 records vs “10 at 0x364E7C” | 10 stage **names** (Rookie…King); 9 **active** 20-byte records at `0x364E7C` for stages 0–8; stage 9 is the clear/final state using the zero record. The 9 rows are byte-identical in three dumps and their course/season/tee bytes are exported in `09-tournament/stage-config.csv`. | 09 `tournaments.csv`/`stage-config.csv`; 08 `tournament-stages.csv`; 09 `FUN_0066a1e0`; OFFMN `FUN_005816D0`. |
| 972 present vs 1,140 rows | 1,140 is the rectangularized 19-row grid (15 × 4 × 19). Courses 13–15 use a 10-slot layout (9 regular + extra): course 13 has 10 real rows in all four seasons, courses 14–15 have 10 in SSN0 only, and the other 168 entries are absent padding (9 per existing season for 13–15 plus 19 per absent season for 14–15). 972 present includes 18/9 regular rows plus the extra row where it exists. The present count is an asset count, not a playable-hole count. | 02 `holes.csv`/`presence.csv`. |
| 6,125 XB vs 6,313 vs 6,174 vs 144,138 | 6,313 inventory entries = 139 directories + 6,174 files; 6,174 = 6,125 XB + 49 non-XB; 144,138 XB entries; manifest 6,176 = 6,174 files + 2 generated JSON reports. | 15 `reconciliation.json`; 11 validation checks true. |
| 15,091 functions / 657 named | 8 binaries; 657 non-auto names (4.4%); 292 open/divergent targets. SYSTEM is boundary-classified (2,810 BOOT duplicates / 45 reachable / 0 dead), and the actionable staging backlog is 26 rows: 25 GAME symbol bodies plus SYSTEM `0x002AA1D0`. All 42 recovered callback entries are covered. | 16 `overlays.csv`/`function-gaps.csv`/`system-coverage.csv`/`staging-manifest.csv`. |
| 95 states / 16 machines | 64 Confirmed, 31 Inferred, 0 Unresolved. | 17 `verify_states.py` PASS. |
| 98 simulation fields | 98 rows, 9 columns; formulas/fields are static. | 19 `fields.csv`; clamp corrected to an upper cap at 1.0. |
| 12 “ball table overlaps club names” | `0x32BD30` has 8 pointers; rows 0–5 intentionally point at the same Standard/Beginners/Big Air/Pin Hole/Turbo Spin/Infinity strings as clubs; Sidespin/Straight are unique. 05/06 treat it as the 8-ball table. | 05 `0x32BD30`; 06 catalog 7 sold balls; 12’s overlap note is a shared-string observation, not a different table. |
| 489 UI containers vs MENU 283 | Different scopes: 12 counts UI containers across MENU/MENU2/MENU3/RESULT/SOFTKB; 15 counts all MENU XB containers. Not a conflict. | 12 `screen-assets.csv`; 15 `containers.csv`. |

## Critical M2 warning

`09-tournament/dump-states.csv` proves the existing captures are **not Tournament**:

| Dump | `0x51BC91` | `0x51BC92` | `0x51BC93` | `0x51BACC` | Course | Stage | Tournament? |
|---|---:|---:|---:|---:|---:|---:|---|
| `tourcshot2.rdram` | 2 | 0 | 1 | 0 | 0 | 0 | **no** |
| `tourdown2.rdram` | 2 | 0 | 1 | 0 | 0 | 0 | **no** |
| `tourtee.rdram` | 0 | 3 | 3 | 0 | 8 | 0 | **no** |

`GAME FUN_00662190` and boot `FUN_0016EDD0` only load `game/pvmnt%03d.xb` when
`0x51BC91 == 6`. Therefore:

- `tourcshot2`/`tourdown2` are **1P stroke rounds**, not Tournament.
- `tourtee` is a **pre-round 3-player board**, not a post-start mode-6 capture.
- The older `fps-cmsar` baseline has no RDRAM/mode dump. No existing capture proves a
  Tournament swing, hole, putt, or scorecard.
- No live M2 claim should be called Tournament evidence. The first live M2 step must reach
  `0x51BC91=6` and capture `0x51BACC`, `0x51BCD0..4`, `0x51BE9C`, and the HUD. See
  `09-tournament/M2-NOTE.md` and `17-state-machines/README.md`.

## What is actually reversed, and what is not

**Reversed to inventory level:** course identities and descriptions; HMP parser/query, 1.3/0.5 m
transforms, cup selection and 4,770 candidates; envir/plant/GRD geometry and yardage; 24/10
rosters, 24 character stat records, and 32 equipment stat records; 59 items/144 slots/102
coupons; 82-node menu controller and screen archives; VS presets and 9 confirmed tournament
stage records; 199 unlock rows; save container/checksum/inverse serializer and 13×`0x514`
course region; 849 messages; 1,040 audio banks; 3 movies; 6,125 containers; 15,091-function
map with a 26-row staging backlog; 95 state rows; 24 AI/character records; 98 simulation
fields; 25 score-result codes and the penalty path.

**Not yet faithful enough to rebuild gameplay:** residual HMP materials 5/11/12, handicap,
and the envir tee transform; the extra-slot separate-mode role; 128 event→course/season/tee/
field mappings; root menu item→title binding; a natural in-progress round save; the meter
object's `+0x114`; texture-burned text; audio cue indices; movie handoff; and MDL/0x50
geometry/animation parsers.

## Read order

1. `01-courses` → `02-holes` for the world.
2. `03-characters` → `04-caddies` → `05-equipment` → `06-shop-items` for the roster/economy.
3. `07-modes-flow` → `08-encounters` → `09-tournament` for what the player can enter.
4. `10-progression` → `11-save` for persistence and unlocks.
5. `12-ui-text` → `13-audio` → `14-movies` → `15-assets` for presentation.
6. `16-overlays` → `17-state-machines` → `18-ai` → `19-simulation` for the engine.
7. `gaps.md` → `rebuild-order.md` before touching the runtime.
