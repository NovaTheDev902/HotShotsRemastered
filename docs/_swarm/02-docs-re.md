# 02 — `docs/superpowers/re/` documentation audit

Scope: the reverse-engineering data tree (00-index + 19 domain folders + shared `tools/`).
Read-only audit; no existing file was modified.

## Purpose

`docs/superpowers/re/` is the static RE knowledge base for Hot Shots Golf Fore! (SCUS-97401).
It is organized as a master index (`00-index/`) plus 19 evidence-owner domains, each with a
long-form README, extracted CSVs (and sometimes JSON/TXT), and a `tools/` folder of
extractors/validators. `00-index/RE-INDEX.md` is the entry point, `gaps.md` the open-gap
register (45 gaps), `canonical-data.md` the ownership list when two CSVs describe the same
table, and `rebuild-order.md` the phased rebuild plan. `00-index/phase0/` holds generated
row-level worklists.

## Inventory

All 19 domain folders exist, all have a `README.md`, and all have data files. Row counts in
the register were spot-checked against the files. "Files" below means top-level data files
(excluding `tools/`).

| Domain | Files | README? | Key data files | Gaps (register) |
|---|---|---|---|---|
| 00-index | 11 + `phase0/` (5 CSV, 2 MD, 2 PY) + `__pycache__/` | yes | RE-INDEX.md, gaps.md, canonical-data.md, rebuild-order.md, coverage.csv, verification.txt, live-captures-20261208.md | owns register |
| 01-courses | 4 | yes | courses.csv (15), courses.json, round-structure.csv | 2 |
| 02-holes | 11 | yes | holes.csv (1,140), presence.csv, par-table.csv (243), pin-candidates.csv (4,770), envir-records.csv (3,888), surface-map.csv, course-summary.csv, summary.json, world-transform.json | 3 |
| 03-characters | 5 | yes | characters.csv (24), character-stats.csv (24), club-type-table.csv, characters.json | 2 |
| 04-caddies | 3 | yes | caddies.csv (10), caddies.json | 3 |
| 05-equipment | 9 | yes | equipment.csv (16), equipment-stats.csv (32), equipment-descriptions.csv (32), equipment-coupons.csv (20), coupons.csv (102 view), shop-items-crossref.csv | 1 |
| 06-shop-items | 9 | yes | items.csv (59), catalog.csv (144), coupons.csv (102, canonical), messages.csv (470), item_names.csv, tables.json | 1 |
| 07-modes-flow | 5 | yes | menu-nodes.csv (82), screen-objects.csv, menu-text-evidence.txt | 4 |
| 08-encounters | 5 | yes | encounters.csv (64), vs-presets.csv (40), tournament-stages.csv (9) | 4 |
| 09-tournament | 12 | yes | events.csv (128), tournaments.csv (10), stage-config.csv (10 = 9 + sentinel), stage-password.csv, cup-assets.csv, event-index-access.csv, dump-states.csv, result-messages.csv | 4 |
| 10-progression | 5 | yes | unlocks.csv (199), passwords.csv (102 view), shop_items.csv | 3 |
| 11-save | 8 | yes | fields.csv (58) + 5 evidence TXT | 1 |
| 12-ui-text | 4 top + `data/` 6 CSV | yes | messages.csv (849), names.csv (122), data/{menu-messages,system-names,game-strings,blocks,fonts,screen-assets}.csv | 3 |
| 13-audio | 5 | yes | audio.csv (1,040), audio-entries.csv (4,359), audio-summary.csv | 3 |
| 14-movies | 3 | yes | movies.csv (6 = 3 present + 3 absent) | 2 |
| 15-assets | 8 | yes | containers.csv (6,125), directories.csv, extensions.csv, codecs.csv, reconciliation.json | 2 |
| 16-overlays | 17 | yes | overlays.csv (8), function-gaps.csv (292), staging-manifest.csv (26), staging-backlog.csv, symbol-map-recovery.csv, system-coverage.csv, recovered-entry-*.csv, summary.json | 2 |
| 17-state-machines | 3 | yes | states.csv (95) | 2 |
| 18-ai | 8 | yes | ai-profiles.csv (24), profile-fields.csv, difficulty-map.csv, club-distance.csv, target-scoring.csv | 1 |
| 19-simulation | 6 top + `derived/` 4 CSV | yes | fields.csv (98), scoring-fields.csv, score-result-codes.csv, putt-writers.csv, derived/{club-records,physics-constants,wind-tables,button-actions}.csv | 2 |

Gap counts sum to 45 (2 P0 / 29 P1 / 14 P2), matching `gaps.md`, `coverage.csv` and a
current `check_index.py` run. Shared `tools/` holds 4 files (`live_capture.py`,
`make_no_round_card.py`, `verify_counts.py`, `README.md`).

## Accuracy of existing docs

Checks run in this audit (all read-only, all exit 0):

- `00-index/check_index.py`: PASS, 19 coverage rows, 45 gaps (P0 2 / P1 29 / P2 14).
- `tools/verify_counts.py`: 24 CSVs checked, 0 errors.
- `00-index/check_coupon_views.py`: PASS, 102 coupon rows; 05/10 views match 06.
- `17-state-machines/tools/verify_states.py`: PASS, 95 rows / 16 machines, 64 Confirmed / 31 Inferred / 0 Unresolved.
- `02-holes/tools/check_surfaces.py`: PASS (4,770 cups, 972 holes, 5,353 green targets, 3,888 envir records).
- `07-modes-flow/tools/check_screen_objects.py`: PASS (20 state objects, 82 menu rows).
- `11-save/tools/verify_round_layout.py`: PASS (13×0x514 region, 0x13C4C adjacency).
- `16-overlays/tools/verify_staging_manifest.py`: PASS (42 entries, 25 GAME + 1 SYSTEM backlog).
- `18-ai/tools/validate_ai.py`: PASS (24 records at 0x363110).
- `19-simulation/tools/verify_scoring.py`: PASS.

Counts that I re-derived from the data and that match `RE-INDEX.md`:

- 15 course slots, 13 confirmed names + 2 inferred, 12×18-hole + 3×9-hole, par 72×10 / 71×2 / 27×3.
- Holes 1,140 rows / 972 present / 168 absent; 4,770 cups over exactly 972 distinct holes; 918 par-filled regular rows + 54 extra rows without par.
- 24 characters, 10 caddies, 16 base equipment items / 32 stat records, 59 shop items / 144 catalog slots (5+7+8+7+57+60) / 102 coupons, 82 menu nodes, 64 encounter rows, 40 VS presets (20 normal + 20 hard, 20 unique characters, Phoebe/Mike/Mel/Tiffany absent), 10 tournament stage names, 199 unlocks / 102 passwords, 58 save fields, 849 messages / 122 names / 331 GAME strings, 1,040 audio banks / 4,359 entries / 1,071 files, 6 movie rows with 3 present, 6,125 XB containers / 6,174 files / 144,138 entries, 15,091 functions / 657 named / 292 function-gap rows / 26 staging backlog, 98 simulation fields.
- Overlay and SYSTEM summaries reconcile: 2,810 BOOT duplicates / 45 reachable / 0 dead; all 11 asset reconciliation checks true.
- `phase0/` worklists have exactly 15 / 972 / 24 / 16 / 128 rows.

Counts that do **not** match:

1. **State confidence is stale in RE-INDEX.** `RE-INDEX.md` line 83 says “62 Confirmed, 31 Inferred, 2 Unresolved”. The actual `states.csv`, `17-state-machines/README.md` and `verify_states.py` all say **64 / 31 / 0**.
2. **`verification.txt` header is contradictory.** It is labelled a historical snapshot (body shows the old 52-gap run: P0 9 / P1 30 / P2 13), but its header claims “Current counts are 45 gaps / 3 P0 / 29 P1 / 13 P2”. The current split is **2 / 29 / 14** (45), per `gaps.md`, `coverage.csv` and `check_index.py`. Its section 6 also still prints the obsolete 52-gap `check_index` output.
3. **Stage-record count wording differs.** `RE-INDEX.md` says “9 confirmed stage course/season/tee records”; `09-tournament/README.md` says “ten stage records”. `stage-config.csv` has 10 data rows: 9 active records + the stage-9 sentinel row (`Unresolved: sentinel`). Both statements are explainable, but neither is precise.

Everything else I spot-checked in the master table was accurate at the time of writing.

## Issues found

Severity: H = misleading, M = structural/organizational, L = cosmetic/staleness.

1. **L/M — RE-INDEX stale on two points.** Wrong state-confidence split (issue 1 above), and the header date `2026-12-07` despite citing 2026-12-08 material (live-capture batch, GAP-STATE-01 resolution). The “no game/replay/emulator was run for this index or for owners 01–19” scope sentence also sits uneasily next to `00-index/live-captures-20261208.md`; the static-only claim needs to say that live captures are cited evidence produced elsewhere.
2. **L/M — `verification.txt` is a stale snapshot posing as current.** Its header contradicts the body and the current register. It is useful as an audit trail but dangerous as a first read.
3. **L — `00-index/README.md` misplaces `verify_counts.py`.** The table lists it under 00-index; the file is `docs/superpowers/re/tools/verify_counts.py` (shared copy). `RE-INDEX.md` cites the correct path.
4. **L — generated artifact in docs.** `00-index/__pycache__/check_index.cpython-314.pyc` is checked into the docs tree.
5. **M — character stat values exist three times with no declared owner.** The same five floats (power/control/impact/spin/curve) appear in `03-characters/characters.csv`, `03-characters/character-stats.csv` and `18-ai/ai-profiles.csv` (verified equal for id 1: 1.01 / 0.9 / 1.2 / 1.05 / 1.0). `canonical-data.md` still says numeric stat fields “remain Unresolved”, which is stale after GAP-CHAR-01, and it names no canonical stat file.
6. **M — tournament stage records exist twice.** `08-encounters/tournament-stages.csv` and `09-tournament/stage-config.csv` carry the same 9×20-byte records (all four u32 words match 9/9). 08 adds `featured_character`; 09 adds course/season/tee names. 09’s README does not cross-reference 08, so a future edit can silently diverge.
7. **L/M — undocumented duplicate views.** `09-tournament/stage-password.csv` is one row already present in the canonical `06-shop-items/coupons.csv` (XKWGFZ). `06-shop-items/messages.csv` (470 records: 170 dialog + 300 of the 679 help entries) is a shop-scoped slice of the MENU text that `12-ui-text/messages.csv` inventories in full. Neither is listed in `canonical-data.md`.
8. **M — gap ownership is invisible from the domains.** Only 4 of 20 READMEs mention any GAP id (`02`, `17`, `18`, `19`); the register exists only in `00-index`. A reader in a domain folder cannot see which gaps belong to it.
9. **L — layout is not uniform.** Most domains keep code in `tools/`, but 00-index keeps scripts at top level plus `phase0/`; only 12 and 19 use `data/`/`derived/` subfolders. Same-header CSVs also appear across folders (e.g. `05-equipment/{equipment,equipment-descriptions,equipment-coupons}.csv` all share one 17-column schema, and `id` is only unique within `kind`, so joins need `kind+id`).
10. **No missing READMEs, no orphan CSVs.** Every one of the 89 CSVs (excluding tools) is referenced by its README or a tool script. `presence.csv` is documented in `02-holes/README.md`; `phase0/` CSVs are read by `phase0/check_phase0.py`.

## Organization recommendations

| # | Action | Risk |
|---|---|---|
| 1 | Correct the RE-INDEX state line to 64/31/0 and refresh its date; reword the static-only scope sentence to distinguish cited live captures from static RE. | Low |
| 2 | Either delete `verification.txt` or retitle it “historical snapshot (superseded)” and drop the “current counts” header; point readers to `gaps.md` + a fresh checker run. | Low |
| 3 | Fix the `verify_counts.py` location in `00-index/README.md`; delete `__pycache__` (and add it to ignore rules). | Low |
| 4 | Extend `canonical-data.md` to cover character stats (pick one owner, likely `character-stats.csv`), tournament stage records (pick 08 or 09), the 09 stage password, and the 06 message slice; mark the others as generated views. | Low |
| 5 | Add a one-line “Gaps owned” cross-reference to each domain README (or a generated table) so the register is reachable from the data. | Low |
| 6 | Standardize the count language: “N data rows”, “9 active + 1 sentinel”, “470 CSV records (552 physical lines)” — physical line counts already mislead for `06-shop-items/messages.csv`. | Low |
| 7 | Decide whether `08-encounters/tournament-stages.csv` should be generated from 09 (or vice versa); if kept, cross-link both READMEs. | Medium |
| 8 | Keep the static RE tree free of live-capture notes, or create a clearly separate `live/` section; do not mix provenance models in `00-index/`. | Medium |

## Open questions

- Which file is the intended canonical source for the five per-character stat floats — `characters.csv`, `character-stats.csv`, or `ai-profiles.csv`? They agree today but can drift.
- Should the 9 tournament stage records be owned by 08 (encounter/field view) or 09 (tournament view), with the other generated?
- Is `00-index/verification.txt` meant to be a permanent audit trail or a current status page? Keeping it as-is invites citation of obsolete numbers.
- Is `00-index/phase0/` a checked-in deliverable or a regenerable scratch area? It duplicates owner data and will go stale silently.
- Should domain READMEs own a “status/gaps” section, or should the register remain the single source (with links only)?
- Are the `data/` and `derived/` subfolder conventions intended for all domains, or only where raw vs enriched views exist?
