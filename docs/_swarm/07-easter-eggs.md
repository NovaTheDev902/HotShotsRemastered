# 07 — Easter Eggs

Scope: `Easter Eggs/` (26 files, ~29.3 MiB). Read-only survey; CSVs were sampled by header/row count and spot-checked, not dumped.

## Purpose

A self-contained reverse-engineering research bundle for Hot Shots Golf Fore! (SCUS-97401): the XB container format, all 102 options passwords, placement/plant decoding, string scans for rumoured cut content, and small extracted assets (statue textures, debug strings, secret name). Everything derives from bytes of the local disc dump; the game was never run. `FINDINGS.md` is the writeup; the CSVs are its evidence; `tools/` regenerates them.

## Inventory

| Item | Size | What it is |
|---|---|---|
| `FINDINGS.md` | 13,175 B (226 lines) | Main writeup: 14 verdict-table items + methods, tools list, "Not done" list |
| `manifest.csv` | 473,216 B | 6,176 disc files (6,125 XB) with magic, XB entry count, decoded size, error column (0 errors) |
| `xb_entries.csv` | 17,394,235 B | 144,138 rows: one per XB entry (path, name, codec, offset, sizes, magic, error) |
| `placements.csv` | 12,716,255 B | 59,412 rows: decoded plant records for SSN0 (all 15 courses, no gallery/spectator rows) |
| `passwords.csv` | 9,964 B | 102 rows: password, table address, seed, type/arg, category, unlocks, in-game message |
| `string_hits_disc.csv` | 75,749 B | 205 rows: rumour-term hits inside XB contents + NTGUI2.ELF, with `texty` heuristic column |
| `string_hits_binaries.csv` | 6,859 B | 19 rows: hits in SCUS_974.01, NTGUI2.ELF and ZZBIN overlays, with RAM addresses |
| `assets/capsule-rare-sightings/capsule_descriptions.txt` | 681 B | MENU capsule-item description strings with RAM addresses |
| `assets/debug-menu-strings/game_overlay_debug_strings.txt` | 2,142 B | 81 lines of GAME-overlay debug-menu strings with addresses |
| `assets/douzou-statue-united-forest/` | 7 files, 58,003 B | 6 PNGs (douzou textures 0–2, ×4 zooms) + `entry_c05_from_HOL0501.txt` (272-line course object list) |
| `assets/secret-name-unlock-all/secret_name.txt` | 418 B | Notes + raw glyph bytes for default name and secret `AFGSHA` |
| `tools/xb_extract.py` | 7,528 B | XB container parser/extractor (format fully documented in docstring) |
| `tools/scan_disc.py` | 5,717 B | Walks disc tree, writes manifest/xb_entries/string_hits; multiprocessing |
| `tools/scan_binaries.py` | 2,829 B | Scans ELF + ZZBIN overlays for rumour terms; RAM address mapping |
| `tools/classify_hits.py` | 884 B | Appends `texty` column to string_hits_disc.csv |
| `tools/dump_passwords.py` | 3,439 B | Regenerates passwords.csv from OFFMN table |
| `tools/plant_dump.py` | 5,081 B | Decodes plant placement records to placements.csv |
| `tools/mti_to_png.py` | 3,392 B | Best-effort MTL/MTI → PNG converter (needs Pillow) |
| `tools/__pycache__/` | 2 files, 20,555 B | cpython-314 bytecode cache for `plant_dump` and `xb_extract` |

## Findings summary

Fourteen items with explicit verdicts: XB format decoded (all 6,125 files / 144,138 entries), 102 passwords confirmed, secret player name `AFGSHA` unlock-all confirmed in code, "Father" statue confirmed on United Forest (4 placements, name unverified), capsule "rare sightings" text confirmed, leftover debug menu strings confirmed, and denials for Japanese-only passwords, Condor/Double Albatross, Tekito/Pipo/Prin/Sandy and 咲く. Unverified: "Super Fish", Day Dream hole 10 sky, debug-menu reachability, AFGSHA in-game. Two v-48 creatures hidden in course-5 hole-6 tree canopies (one season only) are the most concrete "easter egg" find.

## Accuracy of existing docs

`INDEX.md` describes the directory correctly (FINDINGS, three big CSVs, password/string CSVs, assets, tools). `FINDINGS.md`'s numbers were spot-checked and all held:

- 6,125 XB files → `manifest.csv` has exactly 6,125 `is_xb` rows (of 6,176 files), 0 XB errors.
- 144,138 entries and "141,795 of 144,138" Huffman→LZ → exact; codec mix 0/1/2/3 = 141,795 / 1,174 / 1,167 / 2 (all four codecs).
- 958 TIM2 textures → 958 entries with magic TIM2.
- "2.50 GB disc expands to 4.31 GB" → 2,501,738,626 raw (2.50 GB) and 4,312,792,376 decoded (4.31 GB) in decimal units.
- 102 passwords, with category counts (32 shop / 14 club / 6 ball / 8 course / 7 caddie / 32 love / 1 VS / 1 tourney / 1 sale) matching the CSV exactly.
- "all but 4 of the 59,412 records resolve" → placements.csv has 59,412 rows and exactly 4 `?out_of_range` (course 11).
- Douzou: exactly 4 rows at the coordinates quoted; course-5 hole-6 tree table (13 models, 115 rows) matches line for line.
- Pipo/Prin denials: sampled hits are indeed pixel data (`.MTI`) or substrings of "principal" in NTGUI2 network strings; only Northern Fox is real text.

No factual errors were found in FINDINGS.md.

## Issues found

- **The whole directory is untracked**: `.gitignore` line 44 ignores `/Easter Eggs/`, and `git ls-files` shows 0 tracked files. This research exists only on this disk.
- `tools/__pycache__/` holds cpython-314 `.pyc` files while the machine runs Python 3.12.10; they are unusable/stale clutter (also covered by global ignores).
- `mti_to_png.py` imports PIL, which is not installed in the current Python, so it is not runnable out of the box; every other tool is pure stdlib.
- Tools need an extracted disc tree as an argument. One exists at `Full Disassembley/01-iso-extraction` (and a ZZBIN-only copy under `port/work/hotshots-prepared`), but `decoded/ONMN.BIN` is absent, so `scan_binaries.py` silently skips ONMN.
- `placements.csv` is SSN0-only (all 59,412 rows) and excludes gallery records; FINDINGS mentions identical seasons and "non-spectator" only in passing, not that the CSV itself is single-season.
- No `tools/README.md`: pipeline order (`scan_disc` → `classify_hits`, then `scan_binaries`, `dump_passwords`, `plant_dump`) and dependencies must be inferred.

## Organization recommendations

| Change | Risk |
|---|---|
| Delete `tools/__pycache__/` (regenerated automatically) | Low |
| Add `tools/README.md` documenting pipeline order, required disc-tree layout, and the Pillow dependency | Low |
| Note in FINDINGS that `placements.csv` is SSN0-only / gallery-excluded, and where season-identity evidence lives | Low |
| Move the three large regenerable CSVs (30.6 MB of 30.7 MB total) to an outputs area if one exists, keeping FINDINGS + small assets in place | Low–Medium (paths cited in FINDINGS/INDEX would need updating) |
| Un-ignore `Easter Eggs/FINDINGS.md`, `tools/*.py` and `assets/` (or track the directory selectively) so the research is versioned; keep the generated CSVs ignored | Medium (changes repo ignore policy; owner decision) |

## Open questions

- Were SSN1–SSN3 placements verified identical by separate runs or by a diff? No artifact for that comparison is present.
- What do v-48, m-05, m-17 and the "Super Fish" depict? No 3D models were rendered; water height was never decoded.
- Can `AFGSHA` actually be typed in-game, and is the debug menu reachable? Neither was tested.
- Where does the "Father" statue name come from, if anywhere? It appears nowhere in the data.
- Are the two stored-codec (type 3) XB entries important, or just tiny blobs? They are not called out anywhere.
