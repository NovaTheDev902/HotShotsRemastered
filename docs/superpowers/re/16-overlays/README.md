# 16 — Overlay and function map

**Status:** static inventory, 2026-12-07. No game, replay, screenshot, or build was run.
**Owner:** only `docs/superpowers/re/16-overlays/`.

This row answers three questions the rebuild needs before it can claim coverage: which
binaries exist and where they load, how much of each binary is actually decompiled and
staged, and which entry/callback targets are still outside the maps.

## Method and evidence

- Per-binary function counts and addresses come from each `decompile-index.csv`
  (`02-boot-SCUS_974.01`, `03-gui-NTGUI2.ELF`, and the six `04-overlays/*` folders).
- The curated names and recovered rows come from `Full Disassembly/05-symbols-labels/*-functions.csv`.
- Load addresses, image sizes, and header words come from
  `Full Disassembly/05-symbols-labels/overlay-headers.json`.
- Staged component counts are `.cpp` files in the local-only snapshot at
  `port/work/hotshots-generated/` (plus the four init and two callback supplements).
  They are a snapshot, not a clean-tree build proof.
- Direct cross-image references are `func_0x<8 hex>` tokens in the decompiled C.
  This is a lower-bound proxy for direct calls, not a full call graph.
- Entry and callback recovery addresses come from `port/outputs/HotShotsRemastered/native/BUILD.md`,
  `tools/stage_recompiled.py`, and `native/offmn-recovered.csv`.
- `tools/overlay_inventory.py` regenerates `overlays.csv`, `entrypoints.csv`, and
  `function-gaps.csv`; `tools/verify_inventory.py` checks the row counts and totals.

## Headline counts

- **8 binaries/overlays**, **15,091 decompiled functions**, **657 named (4.4%)**.
- **8 entry stubs** and **8 main-entry bodies** are listed; the overlay entry stub is at
  the load address, the main body at `+0x80` for MENU/OFFMN/ONMN and at `+0x80`-equivalent
  addresses for the others.
- **9,299 main `.cpp` files** are present in the staged snapshot, versus 15,091 decompiled
  functions. NTGUI (3,012) is analysis-only. SYSTEM is now set-audited: 1,842 of 1,843
  curated bodies are staged, one is missing, and one staged file is outside both maps.
- **292 function-gap rows**: 215 symbol-map-only, 22 decompile-only, 42
  recovered-callback-missing, and 13 recovered-callback-decompiled.
- **SYSTEM boundary classification**: all 2,839 decompile-index-only rows are accounted for
  (2,810 exact BOOT duplicates, 29 staged SYSTEM init functions); 0 dead, 0 unexplained.
  The 2,824 figure is `2,839 - 15`, not a 2,824-function hole.
- **26-row staging backlog**: 25 unstaged GAME symbol bodies and one curated SYSTEM body
  (`0x002AA1D0`). All 42 recovered callback entries are covered by a standalone `.cpp`,
  dispatch patch, function table, entry map, or init supplement; none remains unexplained.
  The dry-run manifest and entry-point JSON are `staging-manifest.csv` /
  `staging-entrypoints.json`.

## Per-binary inventory

`staged` is `.cpp` files for the main component; `init`/`cb` are the actual `.cpp` counts
in the supplements, not the header-inclusive file counts.

| Binary | Load | Decompiled | Named | Named % | Symbol map | Staged main | Init | Callbacks | Ext. calls / targets |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BOOT | `0x00100000` | 2,812 | 236 | 8.4% | 2,828 | 2,812 | 0 | 62 | 1,568 / 205 |
| NTGUI | `0x00100000` | 3,012 | 169 | 5.6% | 3,007 | 0 | 0 | 0 | 11 / 7 |
| SYSTEM | `0x0022CC80` | 4,667 | 246 | 5.3% | 1,843 (curated) | 1,843 | 355 | 0 | 236 / 87 |
| GAME | `0x0053CD80` | 1,751 | 1 | 0.1% | 1,881 | 1,757 | 0 | 0 | 9,379 / 678 |
| MENU | `0x0053CD80` | 185 | 1 | 0.5% | 190 | 190 | 2 | 13 | 766 / 142 |
| MOVIE | `0x0053CD80` | 222 | 2 | 0.9% | 223 | 223 | 16 | 0 | 176 / 57 |
| OFFMN | `0x0055FB80` | 344 | 1 | 0.3% | 355 | 355 | 7 | 0 | 3,422 / 263 |
| ONMN | `0x0055FB80` | 2,098 | 1 | 0.0% | 2,118 | 2,119 | 0 | 0 | 3,072 / 279 |
| **Total** | | **15,091** | **657** | **4.4%** | | **9,299** | **380** | **75** | |

`entrypoints.csv` has 30 rows: 8 `entry`, 8 `main-entry`, 4 `init-supplement`,
2 `callback-supplement`, 5 `recovered-callback-group`, 2 `analysis-variant`, and
1 `overlay-loader`. Its `count`/`count_kind` columns distinguish generated `.cpp`
files (`cpp`) from `functions.csv` rows (`functions`); analysis variants are the latter.

## What the inventory shows

### 1. Naming is the largest maintainability gap

Only 657 of 15,091 decompiled functions have a non-auto name. GAME and ONMN are effectively
all `FUN_...` (`1 / 1,751` and `1 / 2,098`). BOOT has the highest named share at 8.4%;
SYSTEM has 5.3% and NTGUI 5.6%. The rebuild can run the recovered code, but it cannot yet explain most of
it by name. The 215 symbol-map-only functions include **87 functions of eight bytes or
less** (thunks/aliases) and **67 functions larger than 64 bytes** (real bodies). The largest
are OFFMN `0x0057D560` (2,912 bytes), ONMN `0x0056A8B0` (2,744), OFFMN `0x00575300` (2,172),
and MENU `0x00546900` (596). The new recovery audit classifies all 67: 27 are contained
aliases of a larger decompiled function, 15 independent bodies already have a staged `.cpp`,
and 25 GAME bodies are not staged. `symbol-map-recovery.csv` records each relation, parent,
staged status and first instruction; `symbol-bodies-disassembly.txt` has the MIPS64/R5900
disassembly for all 67.

### 2. SYSTEM's 2,824-row gap is a mixed-image artefact, with one real missing body

`SYSTEM/decompile-index.csv` is not a single 4,667-function SYSTEM image. Its rows split by
guest address:

| Slice | Rows | What the audit proves |
|---|---:|---|
| below SYSTEM load (`< 0x0022CC80`) | 2,839 | 2,810 exact address/name/size matches in the BOOT index; 29 are SYSTEM init functions with staged `.cpp` files |
| at/above SYSTEM load | 1,828 | all 1,828 are in the curated map and staged |
| curated-only (`system-functions.csv`) | 15 | 14 staged; one real missing body `0x002AA1D0` |
| staged extra | 1 | `0x0026F5A0` is staged but absent from both maps |

The net figure is exactly `2,839 - 15 = 2,824`, but it is not a set of 2,824 missing SYSTEM
functions. `system-coverage.csv` classifies all 2,855 boundary rows: **2,810
`boot-duplicate`, 45 `reachable`, 0 `dead`, 0 unexplained.**

The one real SYSTEM build gap is `0x002AA1D0` (52 bytes). GAME `FUN_0053E780` passes it as a
callback literal to `func_0x00100E00`, but no staged `.cpp` exists. Conversely, the snapshot
has exactly 1,843 main `.cpp` files while the curated map also has 1,843 rows, but the sets
differ: `0x0026F5A0` is present only in the snapshot. Count equality is therefore not build
proof; the set comparison is the acceptance check. The 5,237-function `ghidra-system-init`
and 4,751-function `ghidra-system-callbacks` analysis ELFs remain analysis variants only.

### 3. NTGUI is analysis-only

NTGUI2.ELF has 3,012 decompiled functions and a 3,007-row symbol map, but
`stage_recompiled.py` has no `--ntgui` flag and `port/work/hotshots-generated/` has no NTGUI
component. It currently feeds symbol recovery for the other binaries. If any menu, network,
or GUI path depends on NTGUI code rather than the MENU overlay, that dependency is not
covered by the current staging map. This is a named open target, not a claim that NTGUI is
unused.

### 4. Entry stubs and entry bodies are different

The decompile index has an 8-byte `entry` stub at each overlay load address. For MENU,
OFFMN, and ONMN the real entry body at `+0x80` (`0x0053CE00`, `0x0055FC00`) is **not** a
row in the decompile index; it is a symbol-map-only function and is included in the staged
count. GAME and MOVIE do have `FUN_0053ce00` in the decompile index. Do not treat the 8-byte
stub as the entry implementation, and do not treat the `symbol-map-only` label as proof the
body is absent from the staged tree.

### 5. Supplements are small but load-bearing

- `boot_callbacks`: 62 `.cpp`; recovered BOOT targets include `0x1045F0`, `0x12B530`,
  `0x135660`, `0x144DA0`, `0x144E10`, `0x15DA20`, and the `0x12B...`/`0x135A...` group.
- `system_init`: 355 `.cpp`; the known read handler is at `0x231E90`, with
  `0x231EB8`/`0x231F10` also registered; `0x26D990` is in the decompile index.
- `menu_callbacks`: 13 `.cpp`; `menu_init`: 2 `.cpp`; `0x5401B0` and `0x54A050` are
  recovered entries.
- `movie_init`: 16 `.cpp`; `offmn_init`: 7 `.cpp` plus the six `native/offmn-recovered.csv`
  addresses (`0x56C980..0x56C9B0`, `0x59BBA0`, `0x5A1190`).
- GAME has no `game_init` directory and ONMN has no `onmn_init` directory in this snapshot;
  `PORT-MAP` already calls both optional. GAME's callback recovery is carried as patch
  functions in `stage_recompiled.py`, not as a generated supplement.

### 6. Direct cross-image calls are dominated by SYSTEM and BOOT

`func_0x...` tokens outside the source image give a lower-bound view:

| Source | Target families (call occurrences) |
|---|---|
| BOOT | SYSTEM 1,425; GAME 60; OFFMN/ONMN/GAME 47; ONMN/GAME 16; MENU/MOVIE/GAME 9; out-of-image 11 |
| SYSTEM | OFFMN/ONMN/GAME 85; GAME 72; ONMN/GAME 36; MENU/MOVIE/GAME 32; out-of-image 11 |
| GAME | SYSTEM 6,348; BOOT/NTGUI 3,031 |
| MENU | SYSTEM 522; BOOT/NTGUI 242; OFFMN/ONMN/GAME 2 |
| MOVIE | BOOT/NTGUI 164; SYSTEM 12 |
| OFFMN | SYSTEM 2,364; BOOT/NTGUI 557; MENU/MOVIE/GAME 501 |
| ONMN | SYSTEM 1,573; BOOT/NTGUI 1,269; MENU/MOVIE/GAME 230 |
| NTGUI | out-of-image 11; no known overlay family |

**Caveat:** MENU, MOVIE, and GAME all load at `0x0053CD80`; OFFMN and ONMN both load at
`0x0055FB80`. A guest address in those ranges cannot be assigned to one overlay from the
address alone. The family labels are deliberately grouped, and the counts are call-site
occurrences, not a proven call graph. Function-pointer dispatch and overlay activation
context are not captured. Use these counts to prioritise service boundaries, not as exact
edges.

## Missing/open targets

`function-gaps.csv` remains the 292-row map-difference list. The recovery audit refines it:

- **215 `symbol-map-only`**: 87 are ≤8 bytes (thunks/aliases), 61 are 9-64 bytes, and 67 are
  >64 bytes. Of the 67 bodies, **27 are contained aliases** of a larger decompiled function,
  **15 are independent and already staged**, and **25 GAME bodies are unstaged**. All 215
  rows carry relation, parent, staged status and first instruction in
  `symbol-map-recovery.csv`; the 67 bodies are disassembled in
  `symbol-bodies-disassembly.txt`.
- **22 `decompile-only`**: the decompile index has a function the symbol map does not. Most
  are the 8-byte entry stubs; the rest are named in the CSV.
- **42 `recovered-callback-missing`**: 3 have standalone staged `.cpp` files
  (`0x001045F0`, `0x0054A050`, `0x00231E90`); the other 39 are covered by existing build
  inputs: 29 by `stage_recompiled.py` dispatch cases, 6 by the OFFMN init map, 2 by SYSTEM
  init switch labels, 1 by the MENU entry-point recovery, and 1 by the BOOT function table.
  Static shape: 17 return stubs, 22 candidate starts, 2 prologue bodies, and 1 address
  inside an existing function. `recovered-entry-callers.csv` records the caller/staging
  evidence for all 42; no row is unresolved. Boundary resolution: 7 are labels (6 range
  ends plus the one inside `FUN_0012d190`), and 35 are callable addresses (19 candidate
  starts, 14 return stubs, 2 prologue bodies).
- **13 `recovered-callback-decompiled`**: all 13 are exact decompile-index starts and all 13
  have staged `.cpp` files. Their names remain absent from the symbol map.

The 2,839 SYSTEM decompile-only rows are **not** 2,839 missing functions; see the boundary
table above. The 26-row `staging-backlog.csv` is the concrete residue: 25 GAME symbol bodies
and the one missing curated SYSTEM body `0x002AA1D0`. The 42 recovered entries are all
covered: 3 by standalone `.cpp`, 29 by dispatch patches, 6 by the OFFMN init map, 2 by
SYSTEM init switch labels, 1 by the MENU entry point, and 1 by the BOOT function table.

## What the rebuild should do next

1. **P0 — stage the 25 GAME symbol bodies.** They are independent bodies >64 bytes with no
   generated `.cpp`; addresses and disassembly are in `staging-backlog.csv` and
   `symbol-bodies-disassembly.txt`. `staging-entrypoints.json` lists the exact recompiler
   entry points. Add all six switch targets for `0x0061ABA0`, not only the body start.
   `symbol-body-reachability.csv` shows 3 referenced (`0x00549440`, `0x0061ABA0`,
   `0x00628420`) and 22 symbol-map-only bodies with no direct caller yet; do not claim the
   latter are reachable until a caller/table is found.
2. **P0 — stage SYSTEM `0x002AA1D0`.** It is a direct callback literal in GAME
   `FUN_0053E780`; its absence is the only real curated SYSTEM build gap. Add the exact
   `[0x002AA1D0,0x002AA204)` range to the SYSTEM init map.
3. **P1 — decide NTGUI's role.** It has no stage flag and no generated component. If the
   menus do not call it, record that; if they do, add a staging path.
4. **P1 — name the 26 backlog rows after staging.** These are the remaining “runnable but
   unexplained” entries; the rest of the 14,434 auto-named functions are P2.
5. **P2 — confirm the MENU/OFFMN/ONMN entry bodies** at `0x53CE00`/`0x55FC00` are in the
   generated entry tables, not only in the symbol CSV. Their disassembly is already in
   `symbol-bodies-disassembly.txt`.

## Verification

Run from the repository root:

```bash
cd docs/superpowers/re/16-overlays
py -3 tools/overlay_inventory.py
py -3 tools/system_boundary_audit.py
py -3 tools/recovered_entry_callers.py
py -3 tools/symbol_body_reachability.py
py -3 tools/verify_inventory.py
py -3 tools/verify_staging_manifest.py
```

`overlay_inventory.py` reports `overlays=8`, `decompiled=15091`, `gaps=292`.
`system_boundary_audit.py` reports 2,855 classified rows (2,810 BOOT duplicates, 45
reachable), 215 symbol rows / 67 bodies, 55 entry rows, and a 26-row backlog.
`recovered_entry_callers.py` writes 42 covered recovered-entry rows. `verify_inventory.py`
checks the inventory sets; `verify_staging_manifest.py` checks all 26 ranges are in-image,
non-overlapping, not already staged, and that no recovered entry is unresolved. No game
executable, replay, screenshot, or shared build tree was touched.

## Files

- `overlays.csv` — one row per binary with load/end, decompiled/named counts, entry points,
  staged/init/callback counts, symbol-map differences, and cross-image counts.
- `entrypoints.csv` — entry stubs, main bodies, supplements, recovered groups, analysis
  variants, and BOOT's overlay loader.
- `METHOD.md` — exact classification rules, proof levels, and non-claims.
- `function-gaps.csv` — the 292 raw map-difference targets with source and kind.
- `system-coverage.csv` — 2,855 SYSTEM boundary rows with classification, confidence,
  staged file and evidence.
- `system-coverage-summary.json` — the 2,824 reconciliation, set-difference proof and counts.
- `symbol-map-recovery.csv` — all 215 symbol-map-only functions with alias parent, staged
  status and first instruction.
- `symbol-bodies-disassembly.txt` — MIPS64/R5900 disassembly of the 67 bodies >64 bytes.
- `recovered-entry-audit.csv` — 42 recovered-missing + 13 recovered-decompiled entries with
  shape, containment, standalone/external staging and evidence.
- `recovered-entry-callers.csv` — caller/decompile/pointer references and the resolved
  staging mechanism for all 42 recovered-missing entries.
- `recovery-disassembly.txt` — 64-byte disassembly windows for the 55 recovered entries.
- `staging-backlog.csv` — the 26 concrete targets absent from their same-component staged
  inputs (cross-overlay address overlap is not counted as coverage).
- `staging-manifest.csv` — dry-run ranges, target components, reachability label and entry
  points for those 26.
- `staging-entrypoints.json` — recompiler entry-point list and SYSTEM init range.
- `symbol-body-reachability.csv` — direct-reference evidence for the 25 GAME symbol bodies
  (3 referenced, 22 symbol-map-only).
- `summary.json` — machine-readable per-binary summary.
- `tools/overlay_inventory.py` — regenerates the three base CSVs and summary.
- `tools/system_boundary_audit.py` — regenerates the boundary, recovery, backlog and
  staging-manifest files.
- `tools/recovered_entry_callers.py` — regenerates caller/staging evidence for the 42
  recovered-missing entries.
- `tools/symbol_body_reachability.py` — regenerates direct-reference evidence for the 25
  pending GAME bodies.
- `tools/verify_inventory.py` — independent count and set-difference check.
- `tools/verify_staging_manifest.py` — validates every pending range against the raw images.

## Gaps owned

GAP-OVERLAY-02 (P1), GAP-OVERLAY-03 (P2) - register: `../00-index/gaps.md`.
