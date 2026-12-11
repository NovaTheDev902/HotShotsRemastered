# Gap register

Every row is a named gap with the evidence owner, why it matters to a faithful rebuild, and
the exact next static action. Priorities: **P0** blocks the content-truth phase or invalidates
existing live evidence; **P1** blocks a complete mode/loader but not the first data pass;
**P2** is naming, coverage, or presentation depth.

## Open P0 (2)

1. **GAP-M2-01** — no Tournament (mode 6) capture; existing M2 dumps are mode 2/0. This is a
   live-evidence gap and stays paused until the static rebuild gate is green.
2. **GAP-TOUR-01** — 128 tournament event assets still have no course/season/tee/field mapping.
   The bulk-copy/DMA/`memcpy` trace is now closed across all eight shipped images: no shipped
   path writes `0x51BACC`; the record receives only two `memset(...,0,0x58)` clears and two
   conditional halfword stores at `+2`/`+0x14` that never touch the index at `+0xC`.

## Register

| ID | Domain | Missing | Why it blocks a faithful rebuild | Next action / owner | P |
|---|---|---|---|---|---|
| GAP-M2-01 | M2 / 09+17 | No capture with `0x51BC91=6`. `tourcshot2`/`tourdown2` are mode 2; `tourtee` is mode 0; the 2026-12-08 live batch is mode 0 on every screen. | All existing “Tournament” M2 claims are actually 1P stroke; no Tournament tee, shot, putt, or scorecard is proven. | Reach mode 6, capture `0x51BACC`, `0x51BCD0..4`, `0x51BE9C`, HUD and RDRAM; 09/17. The seeded profile resumes an in-progress 3-player Stroke round, so the mode menu never appears (`live-captures-20261208.md`); a card with no live round is required. | P0 |
| GAP-TOUR-01 | 09 | 128 `PVMNT*.XB` event assets have no event→course/season/tee/stage/field/reward mapping. The bulk-copy/DMA/`memcpy` trace is exhaustive over all eight shipped images (six `MWo3` overlays plus `SCUS_974.01` and `NTGUI2.ELF`): zero constant-base stores in `0x51BAC0..0x51BB18`; the only record writers are two identical `memset(&DAT_0051bac0,0,0x58)` resetters (SYSTEM `FUN_002e1a30` and SYSTEM `0x0036B2F0`) plus two unreachable 16-bit `=7` board-fill stores at `+2`/`+0x14`; `0x51BACC` and `0x51BAC8` are never written. | Tournament cannot be reconstructed event by event: the selection data is absent from shipped code, so the 128 titles are orphaned assets, not rows of a recoverable table. | No static action remains. The literal stores, the decompiled-tree copy/IO audit, the save-card map (`0x51BE50..0x53AFE0`, which excludes the record) and 79 DMA/VIF1/GIF/IPU writes are all exhausted. Record the negative; keep the gate closed unless a proven static transfer path appears; 09. | P0 |
| GAP-COURSE-02 | 01+10+11 | Exact default-unlocked course set and the per-course season-select mask. | Starting roster/available courses differ from the original; save flags may be misread. | Read the unlock loops and save flags; add `default_unlocked`/`season_mask`; 01/10/11. | P1 |
| GAP-COURSE-03 | 01+07 | Exact display names/entry conditions for courses 14–15 (“Mini-golf”/“Mini-golf 2” are inferred). | Mini-game menu labels and entry conditions are not authoritative. | Trace the Mini Game course entry and the `Mini-golf 2` shop/text path; 01/07. | P1 |
| GAP-HOLE-03 | 02 | Tee/player-record transform and per-hole handicap. The HMP 1.3 m and 0.5 m branches are confirmed (`0x513371 = 0` observed live on Wild Green C.C.), but the runtime condition that sets the 0.5 m flag at `0x513371` is unproven, the first three envir floats still do not join to either grid, and no static handicap table was found. | Tee coordinates cannot be placed in the same world space as cup/plant coordinates; handicap-adjusted play is partial; the mini/extra cell-size trigger is not statically fixed. | Decode envir records 0–3 and their consumer, trace the `0x513371` writer, and find a handicap consumer; 02. | P1 |
| GAP-HOLE-04 | 02+17 | Separate-mode/bonus role of the extra 19th row for courses 1–12 and the 10th row for 13–15. Round exclusion is already confirmed. | The extra asset is excluded from normal rounds, but its actual game role is still unnamed. | Trace non-round consumers of the extra `HOL` asset; 02/17. | P2 |
| GAP-HOLE-05 | 02+19 | Residual HMP material labels 5/11/12 and the envir record tail beyond the confirmed length/record count. | Surface/lie names remain non-authoritative; cup selection is owned by resolved `GAP-HOLE-02`, while tee and handicap are owned by open `GAP-HOLE-03`. | Decode materials 5/11/12 through `FUN_00557510`; 02/19. | P2 |
| GAP-CHAR-02 | 03+12 | Japanese names, `MMCHAR/MC00..03` top-menu mapping, caddie boundary `MC24..33`. | Localization and menu portraits are incomplete. | Inspect a Japanese-region table or confirm absence; map the menu models; 03/12. | P1 |
| GAP-CHAR-03 | 03+11 | Base availability/unlock and love fields for the 24 characters. | Character select may expose locked characters or miss defaults. | Map save `+0xA0+id` and the love array; 03/11. | P1 |
| GAP-CADDIE-01 | 04 | No numeric caddie golf stats; Amy/Bertha/Greg default unlock unresolved. | Caddie selection/advice cannot affect play like the original. | Search the caddie select/advice path; trace the default shop/setup writes; 04/11. | P1 |
| GAP-CADDIE-02 | 04 | Exact love thresholds; `FUN_002E4230`/`FUN_002E5270` bodies missing. | Voice-tier progression and love coupons may trigger at wrong values. | Recover the missing bodies or trace the threshold branches; 04. | P1 |
| GAP-CADDIE-03 | 04+18 | Whether caddie advice changes club/aim or is voice-only. | AI/advice behavior could be invented or omitted. | Trace the caddie text/voice callers and the shot setup; `0x6BF5D0` is a shot-type allowlist, not caddie data; 04/18. | P2 |
| GAP-EQUIP-02 | 05+06 | Description→named-set mapping, class variants, 3 clubs/1 ball not in the catalog. | Shop/equipment text and password variants may be attached to the wrong item. | Map the 15/17 descriptions to sets; trace class branches; 05/06. | P1 |
| GAP-SHOP-01 | 06 | `+0x0C` non-99 count semantics, two cut costumes, gate stat labels, no live purchase. | Inventory counts and unlock gates may be wrong; two items have no slot. | Trace non-99 uses and the `iStack_*` gates; validate a purchase/save later; 06. | P1 |
| GAP-MODE-01 | 07 | Root state-3 item code → `title_*` icon binding not found. | The top menu may be labeled in the wrong order even though transitions are known. | Find the caller/table that builds the state-3 item list; 07. | P1 |
| GAP-MODE-02 | 07 | State `+0x6C` → `MENUxx.XB` archive loader and Shop/Items/VS-select entry edges. Status is confirmed through `FUN_0053CFF0` case 4. | Screen loading and three external edges are inferred, not wired. | Trace the archive dispatcher and the external controllers; 07. | P1 |
| GAP-MODE-03 | 07 | State `0xF`/`0x10` identity and exact archive, plus states 4/0xA default-object handling. The state-0x12 entry is confirmed via `FUN_0053CFF0` case 4. | Some menu states are unnamed or only generically handled. | Trace their writers/cases; 07. | P1 |
| GAP-MODE-04 | 07 | `bc90` 7 vs 4: single-player Training/Mini vs multiplayer mini/VS. | Mode selection can send the player to the wrong setup path. | Cross-check `FUN_005787D0`/`FUN_00577B90`; 07/08. | P2 |
| GAP-ENC-01 | 08 | VS preset→unlock mapping; why Phoebe/Mike/Mel/Tiffany are absent from the 40 presets. | VS roster/unlock progression is incomplete. | Trace `FUN_005782C0` and the 20+20 preset index; 08. | P1 |
| GAP-ENC-02 | 08 | Match Play points/betting/handicap/HSGF! formulas. | Match Play scoring cannot be reproduced. | Decode the option IDs and result math; 08/19. | P1 |
| GAP-ENC-03 | 08+09 | Tournament field size and per-event field composition. The 9 active stage records and their course/season/tee fields are confirmed at `0x364E7C+n*0x14`. | Tournament opponent count/seed and rewards are unknown. | Trace `FUN_005787D0`/`FUN_00598EF0` and the stage record's remaining fields; 08/09. | P1 |
| GAP-ENC-04 | 08 | Training/Mini mode IDs (`bc91` 3/5/7) and network VS entry. | Training/Mini are catalogued but not tied to their menu codes. | Trace `FUN_0056B3A0`/`FUN_005816D0`; 08/07. | P2 |
| GAP-TOUR-02 | 09 | Eligibility predicate, per-event rewards, stage-gate trigger byte. | Some tournaments may be enterable with the wrong character/course; rewards may be wrong. | Trace the “cannot be used” predicate and `FUN_0066a1e0` case byte; 09. | P1 |
| GAP-TOUR-03 | 09+12 | 128 `Zenkoku_Title` card text/names are TM2 images, not OCR. | Event names and title screens cannot be reproduced as data. | OCR the 128 TM2 files or find the text table; 09/12. | P2 |
| GAP-PROG-01 | 10 | 83-bit `0x51C030` per-bit meaning and the 51-entry `0x5BBA40` table. | Course/gallery unlock flags are not individually mapped. | Decode the 51 entries and bit writers; 10. | P1 |
| GAP-PROG-02 | 10+09 | VS `+0xB8`/`+0xD0` arrays, cup→stage mapping, capsule effects, item 58 special case. | Progression rewards and the Pinch-hit Coupon cannot be reproduced. | Trace the arrays and cup/reward mapping; 10/09. | P1 |
| GAP-PROG-03 | 10 | `0x51C03B` bits 0–2 and the exact 24-byte array semantics. | Three progress bits and menu entries are unnamed. | Trace consumers of `0x51C03B`; 10. | P2 |
| GAP-SAVE-01 | 11+17 | No natural in-progress round/scorecard save. The inverse serializer `FUN_0054F500`, course region `+0xFA48 = 13×0x514`, and current-round adjacency at `+0x13C4C` are confirmed; the live writer of the round record and exact per-record meanings remain partial. | A full-round save/reload cannot be validated against a naturally produced file. | Produce a natural save fixture and map the current-round writer; 11/17. | P1 |
| GAP-UI-01 | 12 | Texture-rendered TM2/BMP text is not OCR-decoded. | Menu captions, scorecard headings, and HUD words are not in the text inventory. | OCR the UI atlases or extract the font/text mapping; 12. | P1 |
| GAP-UI-02 | 12 | Normal HUD labels (“Stroke/Remaining/yards/club”) are not ASCII strings. | HUD verification has to rely on images, not text. | Locate the bitmap/font atlas and map the labels; 12. | P1 |
| GAP-UI-03 | 12 | `messages.csv` truncates long text at 160 chars; only the first 470 rows have a full sibling dump. | Some long descriptions cannot be copied verbatim. | Regenerate full text for all 849 rows; 12. | P2 |
| GAP-AUDIO-01 | 13 | Exact event→cue indices for `SC_00..23`, `VS_00..07`, `CO/JY/YA`, `plse/mese2/cp/co/sw/gaya`. | Voice/SE playback cannot be triggered faithfully. | Trace index arguments through `FUN_0058EA80`/`FUN_0058EB40`/`FUN_0055BB50`; 13. | P1 |
| GAP-AUDIO-02 | 13 | Menu screen→`s_00..s_10` mapping and `TST` runtime trigger. | Menu music and test bundles are inventoried but not wired. | Cross-reference the mode graph and `FUN_00565890`; 13. | P1 |
| GAP-AUDIO-03 | 13 | SE archive semantics (`cp/co/sw/gaya` paths), `SShd` fields, audio init caller. | SE banks and SPU2 initialization may be misidentified. | Inspect `MESE1` entries and the `FUN_002A8180/8240/8600` headers; 13. | P2 |
| GAP-MOVIE-01 | 14 | Boot/direct movie path, variable `+0x168` ID, PSS `0xBD` audio codec, skip mask. | The opening/handoff and movie audio cannot be reproduced. | Trace the boot queue and `FUN_0054D410`; 14. | P1 |
| GAP-MOVIE-02 | 14 | Native attract handoff is contradictory: root README says it advanced; `native/BUILD.md` reports the MOVIE overlay still running. | The current runtime movie claim has no valid receipt. | Re-run a normal boot with logging and record the actual overlay state; 14. | P1 |
| GAP-ASSET-01 | 15 | MTL/MTI tables and the 0x50-family envelope are parsed; MDL geometry/vertex/section layout and the 0x50 payload grammar remain unresolved. | Course/character/effect geometry and animation cannot be rebuilt from the data. | Derive the MDL body and 0x50 payload grammar from the GAME loaders; 15/03/04. | P1 |
| GAP-ASSET-02 | 15 | `HD`/`BD`/`SQ` codecs and PSS decode; the HMP bitmask join is now owned by 02. | Audio/movie payloads remain opaque. | Decode the headers and join to 13/14; 15. | P2 |
| GAP-OVERLAY-02 | 16 | SYSTEM boundary classification is complete (2,810 BOOT duplicates / 45 reachable / 0 dead). The staging backlog is now 26 rows: 25 unstaged GAME symbol-map bodies plus SYSTEM `0x002AA1D0`. All 42 recovered callback entries are covered. | Some reachable/callback code is disassembled but not staged into the build. | Stage/alias the 26 backlog rows and verify entry/callback coverage; 16. | P1 |
| GAP-OVERLAY-03 | 16 | NTGUI has 3,012 functions but no staging path; role unconfirmed. | Menu/GUI dependencies outside MENU may be missing. | Decide whether NTGUI is used; add a staging flag if so; 16. | P2 |
| GAP-STATE-02 | 17 | The separate camera-state field; round/hole labels 5–7/9–12; physical mapping of logical `0x20`/channel 5. The meter's caller is now resolved as a virtual dispatch (slot 4 of class `0x1F7100`), and `FUN_0064D820` is confirmed as the 14-entry club-index reader, not a camera table. | The swing gate cannot be driven reliably or labeled. | Find the camera field, then prove the control mapping; 17. | P1 |
| GAP-STATE-03 | 17+19 | The shot record that feeds the meter object's `+0x104..+0x118` block: the signed 16-bit at `record+0x10` (copied to `+0x114`) has no named meaning, and its source blob at `0x5000F0..0x5006FC` is read by GAME `FUN_006665B0` but is not mapped by any shipped segment. Which of the eleven call sites drives the putting path is also unnamed. Live dumps show `+0x114` = 8 (armed), 34 (result, copied to `+0x68`), and 0 (downswing), so the field is genuinely written but is not constant per club. | The imported putt-impact value can be reproduced structurally but not named or authored from static data. | Name `record+0x10` and find the loader of the `0x5000F0` blob; 17/19. | P2 |
| GAP-AI-02 | 18+04 | Caddie club/aim advice and per-stage tournament AI. The `0x6BF5D0` candidate is a trajectory shot-type allowlist, not caddie data; no per-stage AI table was found. | AI caddie/field behavior may be omitted or invented. | Trace the caddie text/voice callers and stage setup for any club/aim effect; 18/04. | P2 |
| GAP-SIM-02 | 19 | Runtime club record `0x68B520`/27 fields, runtime `0x687B20..`/`0x6BACC0..` values, wind aim-matrix inputs. The 2026-12-08 dumps capture `0x687B20` live (`2.9e-05`, `0.9902`, `0.1200`, `60.0`) but `0x68B520` stays empty at meter states 5 and 8. | Trajectory and surface behavior cannot be reproduced from static data alone. | Find where the per-shot club record actually lives, or dump `0x68B520` during a trajectory that uses it; map constants; 19. | P1 |
| GAP-SIM-03 | 19 | Full 3,749-line flight branch map and material-surface mapping. | Bounce/roll/water/OB behavior is partial. | Join HMP materials to `FUN_0054B370`; 19/02. | P2 |

## Resolved since the previous audit

- **GAP-STATE-01 — meter object identity and its 16-bit `+0x114` writer (resolved 2026-12-08).**
  `FUN_00647180` receives `*(iRam006d0c48 + 0x44)`: a `0x140`-byte allocation from GAME
  `FUN_0064D360`, whose class word at `+0x30` is `0x1F7100` and which also carries the club/player
  pointer at `+0x48`. The `0x1F7100` class table sits at SCUS `0x001F7100` and its slot 4
  (`+0x10`) is `0x00647180`, so the meter is a virtual per-frame update, not a callerless free
  function; seven sites dispatch slot 4 and `FUN_0064D5E0` is the arming path. The field is
  written by the GAME helper at `0x0064D790` (`sh $v1,0x114($a0)`), which
  `SYSTEM FUN_002f8390` calls with `uRam006d0c48` and a shot record: the helper dereferences
  `+0x44` and copies `record+0x00..+0x14` into `+0x104..+0x118`, taking `+0x114` from the signed
  16-bit at `record+0x10`. Evidence: `17-state-machines/tools/trace-meter-0x114-report.txt`,
  `audit-meter-object-report.txt`, `find-meter-caller-report.txt`. Residual record-source naming
  moved to `GAP-STATE-03`.
- **GAP-HOLE-01 — per-hole par (resolved 2026-12-07).** GAME `FUN_002e9b70` returns
  `0x513390 + course*0x98 + slot*8`; four saved dumps have identical 16-row tables (slot 0 is
  a sentinel). `02-holes/par-table.csv` now carries 243 confirmed playable-hole pars; all
  918 regular present rows in `holes.csv` are filled and `01-courses/courses.csv` sums them
  into confirmed totals (72 for courses 1–10, 71 for 11–12, 27 for 13–15). The 54 present
  extra-slot rows (60 possible) remain outside the table.
- **GAP-COURSE-01 — round length and extra-slot exclusion (resolved 2026-12-07).** GAME
  `0x513370` holds a one-based `{u8 count, u8 variant}` table (18 for courses 01–12, 9 for
  13–15); `FUN_0055B4A0` iterates `0x51BCE0..0x51BCE1` and `FUN_0056B3A0` forces 18 for
  Tournament mode 6. No mode writes 19 or 10, so the extra HOL asset is not in a round. Its
  separate-mode role remains `GAP-HOLE-04`.
- **GAP-CHAR-01 — numeric character stats (resolved 2026-12-07).** SYSTEM `0x363110` holds
  24 × `0x20` records. GAME `FUN_00581800` consumes Power/distance, `FUN_00582A20`
  Control/dispersion, `FUN_00581960` and SYSTEM `FUN_002A6E10` the Impact field, and
  `FUN_00584160` the Spin/curve fields. The old `0x32B780` 13×4 table is a separate untraced
  club-type candidate, not character stats.
- **GAP-EQUIP-01 — numeric equipment stats (resolved 2026-12-07).** SYSTEM `0x363470` holds
  eight club sets × three classes at `+club*0x60 + class*0x20`; `0x363770` holds eight balls
  at `+ball*0x20`. GAME `FUN_00588A50` draws four bars from `+0x00/+0x04/+0x08/+0x0C`, and
  the shot consumers use the same fields. Class order B/A/Special is confirmed by SYSTEM
  `0x32BEB8`, `FUN_002BAD40`, and coupon class bytes.
- **GAP-SIM-01 — score/penalty result path (resolved 2026-12-07).** `FUN_0060DC40` writes
  scorecard `+0x50` displayed, `+0x51` result code, and `+0x54` event points;
  `FUN_0060D260:134` indexes the 25-entry label table at `0x6B1600 + code*4`. Stroke
  penalties are separate: `FUN_0055F340:33-40` increments `0x5124E4`, and
  `FUN_00565890:282-318` applies +2 tree/rough/sand and +1 OB/unplayable/water, capped at
  par×3. `0x6C71C0` was a yardage format, not a result label.
- **GAP-OVERLAY-01 — SYSTEM completeness (resolved 2026-12-07).** Every boundary row is now
  classified: 2,810 are exact BOOT duplicates below SYSTEM's load address, 45 are reachable
  (29 init plus staged/curated entries), and 0 are dead or unexplained. The remaining work is
  the concrete 26-row staging backlog in `GAP-OVERLAY-02`, not an unclassified 2,824-row mass.
- **GAP-HOLE-02 — HMP parser, transform, and cup selector (resolved 2026-12-07).** GAME
  `FUN_0053ED40` parses `{minX,minZ,width,height}` and the height/material arrays; query
  `FUN_0053F5D0` uses a 1.3 m cell for courses 1–13 and 0.5 m for 14–15. The cup path is
  confirmed end to end: `FUN_0055B4A0` advances the `0x51BCD8` LCG and writes 0–4 to
  `0x6CDDF0[hole]`, `FUN_0055BB50` copies it to `0x6CDABC`, and SYSTEM `FUN_002E9CD0`
  clamps to the category-7 count, selects the target, raycasts, and writes the pin node at
  `+0x110..+0x11C`. `pin-candidates.csv` has 4,770 selectable cups over 972 present holes;
  the 5,353-row material-4 set is the larger green-target superset. Residual material 5/11/12
  labels and the envir tail are tracked as `GAP-HOLE-05` P2; tee/handicap moved to
  `GAP-HOLE-03` P1 because handicap affects play.
- **GAP-SAVE-02 — inverse card→global serializer (resolved 2026-12-07).** MENU
  `FUN_0054F4F0` writes global → work buffer and `FUN_0054F500` writes work buffer `+0x50` →
  global on the successful load path, called from `FUN_0054CD40` state `0x10`. The `+0xFA48`
  course region is exactly 13×`0x514`; the current-round record begins at `+0x13C4C`, adjacent
  to it. Natural-round fixture production remains `GAP-SAVE-01`.
- **GAP-AI-01 — AI profile-table correction (resolved 2026-12-07).** There is no separate
  24×`0x20` AI float table. `0x363120 + id*0x20` is offset `+0x10` of the SYSTEM `0x363110`
  character record and overlaps the next character. The five floats are Power, Control,
  Impact, Spin, and Curve; CPU-only bytes are `+0x19..+0x1F`. `+0x1080` is an input-latched
  search depth, skill bonus is `[0,2,4]`, and target choice is nearest valid landing point,
  not a weighted hazard score.

## Count check

`coverage.csv` lists 45 gaps: 2 P0, 29 P1, 14 P2. The per-domain counts match the master
table. No gap is recorded as “future work” without an owner and a next action.
