# Systematic reverse-engineering — 20 owners

**Status:** active, output complete pending owner sign-off (2026-12-10: all 19 domain folders
and the 00-index outputs exist). This wave replaces further live game probing until the content and flow
inventory is complete. No agent in this wave may run the game, `smoke_native.py`, a screenshot,
or a replay. The existing M2 live-probe work is paused, not deleted.

**Why:** the port can already boot and reach a tournament tee, but the disc's courses,
characters, encounters, modes, and progression are not yet inventoried. Rebuilding or testing
gameplay before that inventory exists repeats the mistake of treating one tee as the game.

**Definition of done for this wave:** every one of the 19 domain owners has a written,
source-backed inventory in its own folder, with confirmed/inferred/unresolved labels and exact
guest addresses or disc paths; the 20th owner has cross-checked the 19 outputs, resolved naming
and count conflicts, and produced a prioritised rebuild order plus a gap list.

## Rules

- **No game execution.** No `smoke_native.py`, `HotShotsRemastered.exe`, input schedule,
  screenshot, replay, or build-tree rebuild. This is static/data work only.
- **No copyrighted blobs in git.** Do not add ISO files, extracted XB/model/texture/audio/movie
  payloads, or bulk decompiled `.c` output. Derived inventories (names, counts, offsets, short
  quoted labels, schemas) are the deliverable.
- **One owner per folder.** Each owner writes only under `docs/superpowers/re/<NN>-<name>/`.
  Never edit another owner's folder, `PINCH-HIT.md`, the M2 plan, or the dispatch board.
- **No git commit, checkout, reset, or branch changes.** Leave the working tree for review.
- **Cite evidence.** Every row/statement gets a source: a decompiled function address, a disc
  path, an XB entry name, or a string-table address. Use the overlay load addresses:
  SYSTEM `0x22CC80`, MENU/GAME/MOVIE `0x53CD80`, OFFMN/ONMN `0x55FB80`.
- **Three labels only:** `Confirmed` (read directly from data/decompile and cross-checked),
  `Inferred` (consistent with evidence, not proven), `Unresolved` (named gap with the next
  concrete step). Never present an inference as confirmed.
- **Reuse the existing decoders.** `Easter Eggs/tools/xb_extract.py` (XB container, all codecs),
  `Easter Eggs/tools/plant_dump.py` (object placements), `Easter Eggs/tools/dump_passwords.py`
  (102 passwords), `Easter Eggs/tools/scan_disc.py`, `Easter Eggs/tools/mti_to_png.py`.
  The extracted tree is `Full Disassembly/01-iso-extraction/`; decompiled functions are in
  `Full Disassembly/04-overlays/<overlay>/decompiled-all/` and
  `Full Disassembly/02-boot-SCUS_974.01/decompiled-all/`.
- **Bounded output.** Each owner's `README.md` is an inventory, not a diary: summary, table of
  confirmed items, evidence, gaps. Keep CSVs machine-readable and under a few MB.

## The 20 owners

| # | Owner folder | Scope | Primary sources | Required outputs |
|---|---|---|---|---|
| 01 | `01-courses` | Every course: internal/display names, IDs, seasons, par, yardage, tee sets, descriptions, select/unlock state, background/model sets. Resolve the 15 `CRS` courses vs the 13-entry password table and the hidden/unselectable ones. | `CRS/CMN01..15`, `CRS/SSN0..3`, `MENU2/COURSE*.XB`, SYSTEM `0x32BCD0`, MENU text | `README.md`, `courses.csv`, `courses.json`, `tools/` |
| 02 | `02-holes` | Every hole, every course/season: hole number, par, yardage, handicap, tee/cup coordinates, hazards/OB/water, green, hole file and entry names. Decode the hole header/data format as far as possible. | `CRS/SSN*/HOLxxxx.XB`, `GRDxxxx.XB`, GAME loaders `FUN_00544480`/`FUN_00545950`, course table | `README.md`, `holes.csv`, `schema.md`, `tools/` |
| 03 | `03-characters` | All 24 golfers: ID, English/Japanese name, stats, costume/model IDs, voice IDs, love/unlock state, AI profile, result assets. | SYSTEM `0x32BC40` (24), MENU `M_CHAR`/`M_VOICE`, `PC00..23`, `RESULT/PC*`, GAME strings | `README.md`, `characters.csv`, `characters.json`, `tools/` |
| 04 | `04-caddies` | All 10 caddies: name, stats, voice, model, unlock/love, behavior, honor data. | SYSTEM `0x32BCA0` (10), `SND/CA_HONOR`, `KC*`, MENU text | `README.md`, `caddies.csv`, `tools/` |
| 05 | `05-equipment` | Every club, club set, and ball: name, class, stats, price, shop ID, unlock, coupon mapping, model. | SYSTEM `0x32BD10`/`0x32BD30`, MENU shop tables, GAME equipment logic, passwords | `README.md`, `equipment.csv`, `tools/` |
| 06 | `06-shop-items` | All 59 shop items, prices, stock/unlock rules, capsule items, sale/coupon effects, purchase/inventory flow. | SYSTEM `0x32BDC0`, MENU `0x554D30`/`0x555EE0`, OFFMN `0x58EE00`/`0x58F090`, `passwords.csv` | `README.md`, `items.csv`, `coupons.csv`, `flow.md`, `tools/` |
| 07 | `07-modes-flow` | Complete menu/flow graph from title to every mode and back: states, item codes, mode values, settings, sub-screens, network menus (catalogue only). | `MODE-CATALOGUE.md`, MENU `0x53F7E0`, SYSTEM/OFFMN/ONMN, `MENU2`/`MENU3` | `README.md`, `menu-nodes.csv`, `flow.md`, `tools/` |
| 08 | `08-encounters` | Every encounter: VS/match formats, opponent roster/pairings, CPU slots, difficulty, tournament fields, rewards, special matches. | GAME/OFFMN, `GAME/PVMNT*`, `GMMTRN.XB`, `GMMC.XB`, characters, modes | `README.md`, `encounters.csv`, `rules.md`, `tools/` |
| 09 | `09-tournament` | Tournament stages/tiers, entry requirements, fields, cuts/rank, rewards, stage-lowering password, cup/trophy data, save progress. | `GAME/PVMNT*`, `GE/CUP`, OFFMN, GAME strings | `README.md`, `tournaments.csv`, `rewards.md`, `tools/` |
| 10 | `10-progression` | Every unlock and reward: characters, caddies, clubs, balls, courses, shop items, VS, love, rank, trophies, capsules, AFGSHA, passwords. | OFFMN `0x58FE00`, MENU, save fields, `dump_passwords.py` | `README.md`, `unlocks.csv`, `sources.md`, `tools/` |
| 11 | `11-save` | Memory-card/profile/round save layout: fields, offsets, types, inventory, unlocks, stats, checksums, mc0/mc1 differences, save/load routines. Read cards; do not modify them. | boot/SYSTEM/OFFMN/GAME save functions, root `mc0`/`mc1` | `README.md`, `fields.csv`, `format.md`, `tools/` |
| 12 | `12-ui-text` | Every screen's text: message IDs, labels, fonts, languages, HUD/scorecard/dialog strings, character/caddie/course names, encoding. | SYSTEM string tables, MENU `0x555EE0`, `MENU2`/`MENU3`, GAME `0x6C*`, string scans | `README.md`, `messages.csv`, `screens.md`, `tools/` |
| 13 | `13-audio` | BGM, SE, voice banks, formats, character/caddie voice IDs, course/mode music, trigger mapping, audio init. | `SND/BGM`, `SND/SE`, `SND/PC_GAME`, `SND/PC_HONOR`, `SND/CA_HONOR`, `MENU/M_SND`/`M_VOICE`, GAME audio functions | `README.md`, `audio.csv`, `triggers.md`, `tools/` |
| 14 | `14-movies` | Every movie (`OPEN`, `HANZ`, `ED01`), triggers, transitions, format/duration, MOVIE overlay flow, handoff to attract/game. | `A/*.PSS`, `MOVIE.BIN`, MOVIE decompile, `install_native_movie.py` | `README.md`, `movies.csv`, `flow.md`, `tools/` |
| 15 | `15-assets` | Full XB container and disc-asset catalogue: 6,313 files, 144k entries, codecs, per-directory counts, model/texture/hole formats, naming and compression. | `disc-inventory.json`, `Easter Eggs/tools/xb_extract.py`, `xb_entries.csv`, `01-iso-extraction` | `README.md`, `containers.csv`, `formats.md`, `tools/` |
| 16 | `16-overlays` | All 8 binaries/overlays and 15,091 functions: entry points, init/callbacks, cross-overlay calls, naming coverage, missing-function map. | `05-symbols-labels`, per-overlay `decompile-index.csv`, `functions.csv`, `PORT-MAP.md` | `README.md`, `overlays.csv`, `entrypoints.csv`, `tools/` |
| 17 | `17-state-machines` | Round/hole/stroke/putt/camera/aim/result state machines and their fields (`+0x1CD`, `+0x101`, `+0x114`, `0x647180`, `0x59DF20`, `0x59FE10`, `0x647EF8`, etc.), transitions and input gates. | GAME decompile, `PINCH-HIT.md`, M2 notes | `README.md`, `states.csv`, `transitions.md`, `tools/` |
| 18 | `18-ai` | CPU golfer and opponent AI: profile stats, club/aim/target choice, risk, wind/green handling, difficulty knobs, tournament/VS AI, decision routine addresses. | GAME decompile, `PVMNT*`, character stats, strings | `README.md`, `ai-profiles.csv`, `routines.md`, `tools/` |
| 19 | `19-simulation` | Ball flight, wind, lie, green/putt roll, collision, OB/water/penalty, scoring, RNG, shot-meter timing; formulas and memory fields. | GAME decompile, VU captures, `PINCH-HIT.md`, M2 notes | `README.md`, `formulas.md`, `fields.csv`, `tools/` |
| 20 | `00-index` | Cross-check all 19 inventories, resolve conflicts, count coverage, and write the master index, gap register, and prioritised rebuild order. Runs only after 01–19 report. | All `docs/superpowers/re/01..19` outputs | `RE-INDEX.md`, `gaps.md`, `rebuild-order.md` |

## Wave and merge order

1. Spawn owners 01–19 in parallel (six per spawn call; they are read-only over shared sources
   and write only their own folders).
2. Read every report. Do not accept a folder whose `README.md` has no evidence column or whose
   CSV is missing. Re-dispatch a specific owner only for a concrete gap, never the whole wave.
3. Spawn owner 20 alone. It must not edit 01–19; it writes `00-index`.
4. Freeze this inventory as the source of truth for the rebuild. The live M2 probes resume only
   after the gap register is reviewed, and each future live claim must cite the inventory row it
   verifies.

## Counts to reconcile (starting hypotheses, not answers)

- Courses: 15 `CRS` directories (`CMN01..15`), 13 names in the password table; courses 14/15
  exist only in `SSN0` per the placement work. Resolve selectable vs hidden.
- Characters: 24 names in SYSTEM `0x32BC40`, 24 `PC` model sets, 24 `KC` model sets.
- Caddies: 10 names in SYSTEM `0x32BCA0`, 10 `CA_HONOR` banks.
- Shop items: 59 in SYSTEM `0x32BDC0`; passwords: 102 in OFFMN `0x5BF4C0`.
- XB: 6,125 files / 144,138 entries (Easter Eggs audit), 6,313 files in the ISO inventory;
  reconcile the difference (directories/non-XB files).
- Functions: 15,091 decompiled across 8 binaries (2,812 boot, 3,012 GUI, 4,667 SYSTEM,
  1,751 GAME, 185 MENU, 222 MOVIE, 344 OFFMN, 2,098 ONMN).

## Out of scope for this wave

- Running any mode or replay.
- Netplay implementation (catalogue network menus, do not build them).
- Committing disc assets or bulk decompiled C.
- Changing the runtime, M8 test, or shared build trees.

## Handoff

The final index must answer, for each of courses, holes, characters, caddies, equipment, items,
encounters, tournament, progression, save, text, audio, movies, assets, overlays, state
machines, AI, and simulation: what is confirmed, what is inferred, what is missing, and which
single next action closes each gap. That is the checklist the rebuild follows.
