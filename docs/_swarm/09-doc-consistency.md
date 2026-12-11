# 09 - Documentation consistency

## Method

- Read the seven primary docs: `INDEX.md`, `README.md`, `docs/README.md`,
  `docs/superpowers/re/00-index/RE-INDEX.md`, `port/outputs/HotShotsRemastered/README.md`,
  `Full Disassembley/README.md`, `Easter Eggs/FINDINGS.md`.
- Extracted every markdown link and inline `code` path from `INDEX.md` and `README.md`, plus the
  code-span paths in the other primary docs, and tested each with PowerShell `Test-Path`
  (existence only for directories).
- Scanned every `.md` under `docs/`, `port/` (excluding `port/work`), `Full Disassembley/`,
  `Easter Eggs/` and the root for relative markdown links (31 found) and resolved each against
  its file's directory.
- Re-derived numeric claims from data with `Import-Csv`, `Get-ChildItem` and `Get-Item`
  (~70 spot checks: CSV row counts, file counts, dir counts, byte sizes, gap tally, codec counts).
- Read-only; the only file written is this report.

## Broken links

| Document | Claim | Expected | Actual | Verdict |
|---|---|---|---|---|
| `INDEX.md` L92 (Quick navigation) | `docs/superpowers/re/RE-INDEX.md` | file exists | No such file; the real one is `docs/superpowers/re/00-index/RE-INDEX.md` (L24 links it correctly) | **broken** |
| `Full Disassembley/README.md` | `01-iso-extraction/MOT/`, `TEX/` | directories exist | Neither exists anywhere in the extraction (`manifest.json` has 0 `MOT`/`TEX` path entries); real dirs are `A, CMN, CRS, CY, FRES, GAME, GE, GLY, INP, KC, MENU, MENU2, MENU3, MODULES, MODULES2, PC, RESULT, SND, SOFTKB, ZZBIN` | **broken** |
| `Full Disassembley/README.md` | `03-gui-NTGUI2.ELF/disassembly.txt`, `functions.csv`, `overlay-references.txt`, `selected-decompiled.c` | files at that path | All four exist under `03-gui-NTGUI2.ELF/ghidra-ntgui/`, not at the top level (only `decompile-index.csv`, `NTGUI2.ELF`, `decompiled-all/`, `ghidra-ntgui/` are there) | **stale** (path drift) |
| `Full Disassembley/README.md` | `functions.csv` = "3,012 functions exported" | 3,012 rows | `ghidra-ntgui/functions.csv` has 3,007 rows; 3,012 is correct for `decompile-index.csv` and `decompiled-all/` | **stale** (count attached to wrong file) |
| `INDEX.md` L15 | `mc0/`, `mc1/` are "Seeded memory-card images used by the native runtime" | seeded card images | Both directories exist but are empty | **stale** |
| `docs/superpowers/re/00-index/RE-INDEX.md` | `17 verify_states.py`, `12 screen-assets.csv`, `trace-event-record-report.txt` | exact path | Exist as `17-state-machines/tools/verify_states.py`, `12-ui-text/data/screen-assets.csv`, `09-tournament/tools/trace-event-record-report.txt` - domain-relative shorthand, not broken content | **stale** (minor) |

All other extracted paths resolve: the remaining `INDEX.md`/`README.md` paths (including
`port/work/*.py` - 82 scripts, all 19 RE domain folders, every `port/outputs/...` link,
`Easter Eggs` CSVs/assets/tools, `Full Disassembley` 00-06 dirs, `.claude/worktrees/m2-tournament-full-round`)
exist, and all 31 relative markdown links in the doc set resolve.

## Stale or wrong claims

| Document | Claim | Expected | Actual | Verdict |
|---|---|---|---|---|
| `INDEX.md` L48 | `port/work/clean/` = "441 dirs" | 441 directories | 441 top-level entries, of which **370 are directories** (6,367 dirs recursively) | **stale** |
| `Full Disassembley/README.md` | TOTAL = **7,473,216 bytes** | Sum of the sizes listed in the same table | **7,775,392 bytes** (boot 1,020,528 + NTGUI 2,338,608 + six overlays 4,416,256) | **wrong** (arithmetic) |
| `README.md` L9 | "fastest recorded tee sample ran at about 11-12 guest ticks per second" | Fastest valid sample | `native/BUILD.md`: 11.33 (VIF1 run) and 9.04 (Dec 2 run); the 11.6 sample is explicitly "unsuitable". Superseded | **stale** |
| `Easter Eggs/FINDINGS.md` | "The 2.50 GB disc expands to 4.31 GB" | Disc = ISO | ISO is 2.92 GB; 2.50 GB is the extracted payload (2,499,829,475 B) and 4.31 GB the decoded XB total (4,312,792,376 B). Numbers traceable, wording misleading | OK with caveat |
| `INDEX.md` L47 | `port/work/PS2Recomp/` "submodule-ish" | - | Nested git clone (no `.gitmodules` in root); remote matches `https://github.com/ran-j/PS2Recomp` | OK (vague but fair) |

Numeric claims that verified **exactly** (no action needed): `RE-INDEX.md` - 15 courses,
24 golfers/stat rows, 10 caddies, 59 items / 144 slots / 102 coupons, 82 menu nodes, 64 encounter
rows, 10 tournament stages, 199 unlocks, 58 save fields, 849 messages, 122 SYSTEM names,
331 GAME strings, 40 VS presets, 16 base equipment / 32 stats / 20 coupons, 102 passwords,
6 movie rows / 3 present, 6,125 containers, 95 states, 24 AI records, 98 sim fields, 1,140 hole
rows / 972 present, 4,770 cup candidates, 243 par rows, 1,071 audio files / 4,359 entries /
1,040 banks, 15,091 functions / 657 named, 11 reconciliation checks true, 45 gaps = 2 P0 / 29 P1 /
14 P2, phase0 worklists 15/972/24/16/128. `Full Disassembley/README.md` - ISO 2,915,729,408 B,
boot ELF 1,020,528 B, NTGUI 2,338,608 B, all six overlay sizes, all eight `decompiled-all`
counts, 15,091 indexed functions with zero non-OK statuses, 5.3 MB / 4.1 MB disassembly sizes.
`Easter Eggs/FINDINGS.md` - 102 passwords, 144,138 XB entries / 6,125 paths, 59,412 placements,
4 douzou statue placements with matching coordinates, 141,795 codec-0 entries and all four codecs.

## Contradictions between docs

1. **Tournament status.** `README.md` L7: the November 30 replay "passed Tournament setup".
   `RE-INDEX.md`: "No live claim is Tournament evidence" - `tourcshot2`/`tourdown2` are mode
   `0x51BC91=2` (1P stroke), `tourtee` is mode 0, no capture has mode 6; `GAP-M2-01` is P0.
2. **Movie / attract handoff.** `README.md` L7: "The intro also finished and advanced to the next
   attract movie." `native/BUILD.md`: the game was "still in the movie overlay at the end of the
   115-second test" and "remained in the movie overlay at the 700-second timeout".
   `GAP-MOVIE-02` explicitly records this contradiction.
3. **Test count.** `Full Disassembley/README.md`: "455/455 tests pass in `ps2x_tests.exe`".
   `README.md`: "484 passing tests". `native/BUILD.md` history: 467, 468, 469, and 484 in the
   latest summary. "455/455" appears nowhere else in the repo - stale quote.
4. **Port status.** `Full Disassembley/README.md` (dated Oct 22, 2026) says "Remaining: Title
   screen, menus, course loading, gameplay, 1080p rendering, 120 FPS" and "blocked at VDEC
   opcode `0x30000000`", while `README.md` and `BUILD.md` document a loaded hole, a played shot
   and movie display-path fixes. It quotes `outputs/HotShotsRemastered/README.md`, which no
   longer contains any of those statements.
5. **No other conflicts**: `INDEX.md` vs `docs/README.md` vs `port/outputs/.../README.md` agree on
   the RE entry points and build links except the broken quick-nav path in item 1 of Broken links.
   `RE-INDEX.md`'s "no game was run for this index" is a static-analysis scope note, not a
   contradiction of the runtime docs.

## Missing docs (linked but absent)

- `docs/superpowers/re/RE-INDEX.md` - referenced by `INDEX.md` quick navigation; only
  `docs/superpowers/re/00-index/RE-INDEX.md` exists.
- `docs/_swarm/README.md` lists 12 swarm reports; `11-naming-inventory.md` is not present (and
  this `09-doc-consistency.md` was missing until now). All other relative markdown links resolve.

## Recommendations

**P1 - fix now**
1. `INDEX.md` L92: change to `docs/superpowers/re/00-index/RE-INDEX.md`.
2. `README.md`: reconcile the "Tournament setup" and "advanced to the next attract movie" claims
   with `RE-INDEX.md` / `GAP-M2-01` / `GAP-MOVIE-02`, or label them superseded.
3. `Full Disassembley/README.md`: replace the "Existing Project Context" block with current
   `native/BUILD.md` facts; drop "455/455" and the stale VDEC/remaining list.

**P2 - correctness cleanup**
4. `INDEX.md`: "441 dirs" -> "441 entries (370 dirs)".
5. `Full Disassembley/README.md`: TOTAL row -> 7,775,392; point 03 artifacts at
   `ghidra-ntgui/`; remove or correct `MOT/`, `TEX/`; reconcile `functions.csv` 3,007 vs 3,012.
6. `README.md`: replace "11-12 guest ticks per second" with the latest measured 11.33 (and 9.04
   for the Dec 2 run), noting the 11.6 sample is unsuitable.
7. `INDEX.md`: describe `mc0/`, `mc1/` as empty host folders seeded at runtime, or seed them.
8. `Easter Eggs/FINDINGS.md`: "2.50 GB disc" -> "2.50 GB extracted payload (2.92 GB ISO)".

**P3 - polish**
9. `RE-INDEX.md`: use full subfolder paths (`tools/`, `data/`) or add a shorthand convention note.
