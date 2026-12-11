# Project TODO (verbose, sourced)

Open work items extracted from `ROADMAP.md`, `PINCH-HIT.md`, `native/PERFORMANCE.md`, and `AUDIT.md`. Each item states what "done" looks like and cites its source. Organized under the 8 pipeline stages plus Gameplay verification and Documentation & organization. Items appear once.

## Extraction

- [ ] Verify a clean build from a locally supplied disc, pinned toolchain, and tracked source only — done when a fresh clone plus a locally supplied disc produces a working executable with a documented receipt. (ROADMAP.md item 6)

## Decompilation

- [ ] Track or explicitly ignore `Full Disassembly/03-gui-NTGUI2.ELF/` and `Full Disassembly/06-analysis-logs/` — done when either the metadata-only files are tracked or `.gitignore` documents why they are excluded. (AUDIT.md Known gaps)
- [ ] Confirm whether `NTGUI2.ELF` feeds a staged compiled unit or analysis only — done when `PORT-MAP.md`'s note is confirmed against `stage_recompiled.py --help` and the actual build. (PORT-MAP.md per-binary map)

## Seed & recover

- [ ] Produce a natural in-progress round save fixture and map the current-round writer — done when a real save exists and `FUN_0054F500`/`FUN_0054F4F0` paths are validated against it. (gaps.md GAP-SAVE-01)
- [ ] Recover the five `PINCH-HIT.md` unresolved items: (1) what moves the round-settings controller into state 4, (2) SYSTEM `0x2E4ED0`/`0x2E4EE0`/`0x2E4F10` internal behavior (needs live Ghidra), (3) MENU `0x51BEA8` specific meaning within its counter group, (4) state-3 item code to screen mapping for items 3 and 4, (5) live human/CPU control flag identity. (PINCH-HIT.md)

## Translate & stage

- [ ] Stage the 26 backlog rows (25 unstaged GAME symbol-map bodies plus SYSTEM `0x002AA1D0`) and verify entry/callback coverage. (gaps.md GAP-OVERLAY-02)
- [ ] Decide whether NTGUI is used and add a staging flag if so. (gaps.md GAP-OVERLAY-03)
- [ ] Extend VU translation coverage across the nonzero VU1 hotspot regions (interior PCs in image `8ce22a78f90d67ad`) and verify against the reference runner. (PERFORMANCE.md "Block profile through the swing")
- [ ] Trace the VU0 tail entry PC (`0x07D0` last nonzero pair, entry at `0x0C08`) producer. (PERFORMANCE.md "Fallback classification")

## Patch & fix-up

- [ ] Apply the PCSX2 GS accurate-alpha patch and resolve the FIFO mismatch (first mismatch at record 525697, local-to-host 640x224 read). (PERFORMANCE.md "PCSX2 hardware renderer comparison")

## Native runtime

- [ ] Connect the existing shared-texture publishing branch to the host presenter with producer/consumer fences (only if presentation/GS backpressure dominates). (PERFORMANCE.md "Build the first architectural prototype")
- [ ] Route `CFC2 VPU_STAT` control-register reads through the runtime synchronization path in any queued implementation. (PERFORMANCE.md "Batch boundaries")

## Build

- [ ] Verify the clean-clone disc-to-executable build end to end and document the receipt. (ROADMAP.md item 6; port/README.md)

## Replay, probe & test

- [ ] Replay Tournament on a current Release build from character/course confirmation through putting, hole completion, and scorecard. (ROADMAP.md item 1)
- [ ] Compare shot meter timing, ball travel, camera, penalties, scoring against the original NTSC release. (ROADMAP.md item 2)
- [ ] Verify remaining modes, save/load, controller input, movie transitions. (ROADMAP.md item 4)
- [ ] Validate internal 1920x1080 rendering and 120 distinct rendered frames per second while preserving original gameplay timing. (ROADMAP.md item 5)
- [ ] Profile tee and ball flight; tackle frame pipeline per PERFORMANCE.md; verify SPU2 music/SFX. (ROADMAP.md item 3)
- [ ] Run an actual VS/duel round with a purchased coupon, no scheduled input after match start, showing planner `0x5882E0` running and coupon-adjusted score path. (PINCH-HIT.md "Live control candidates")
- [ ] Reach Tournament mode menu and capture mode 6 (`0x51BC91 == 6`) plus `0x51BACC` and the `0x51BAC0` record. (gaps.md GAP-M2-01)
- [ ] Reprofile after VU translation coverage improves to measure overlap availability. (PERFORMANCE.md "Block profile through the swing")
- [ ] Evaluate VU1 queue (batch mode) throughput on a matched tee replay before enabling by default. (PERFORMANCE.md "The experimental ... batch mode")
- [ ] Evaluate PCSX2 microVU backend on captured launches vs interpreter before game integration. (PERFORMANCE.md "Native profiling and compiler controls")
- [ ] Re-run PGO training with a workload that reaches gameplay; collect and import a valid profile. (PERFORMANCE.md "Native profiling and compiler controls")

## Gameplay verification (extra)

- [ ] Verify autonomous Pinch-Hit self-play end to end (coupon bought/selected, no scheduled input, planner runs). (PINCH-HIT.md; gaps.md GAP-ENC-01/02)
- [ ] Map VS preset to unlock and explain absent characters (Phoebe/Mike/Mel/Tiffany). (gaps.md GAP-ENC-01)
- [ ] Derive Match Play points/betting/handicap/HSGF! formulas. (gaps.md GAP-ENC-02)
- [ ] Confirm Tournament field size and per-event field composition. (gaps.md GAP-ENC-03)
- [ ] Resolve Training/Mini mode IDs (`bc91` 3/5/7) and network VS entry. (gaps.md GAP-ENC-04)
- [ ] Map Tournament eligibility predicate, per-event rewards, stage-gate trigger byte. (gaps.md GAP-TOUR-02)
- [ ] OCR the 128 `Zenkoku_Title` card text/names. (gaps.md GAP-TOUR-03)
- [ ] Map 83-bit `0x51C030` per-bit meaning and 51-entry `0x5BBA40` table. (gaps.md GAP-PROG-01)
- [ ] Map VS `+0xB8`/`+0xD0` arrays, cup to stage mapping, capsule effects, item 58 special case. (gaps.md GAP-PROG-02)
- [ ] Name `record+0x10` and find loader of the `0x5000F0` blob. (gaps.md GAP-STATE-03)
- [ ] Decode HMP materials 5/11/12 and envir record tail. (gaps.md GAP-HOLE-05)
- [ ] Map exact default-unlocked course set and per-course season-select mask. (gaps.md GAP-COURSE-02)
- [ ] Confirm mini-golf display names/entry conditions for courses 14-15. (gaps.md GAP-COURSE-03)
- [ ] Decode tee/player-record transform and per-hole handicap. (gaps.md GAP-HOLE-03)
- [ ] Name extra 19th/10th row role for courses 1-12/13-15. (gaps.md GAP-HOLE-04)
- [ ] Map Japanese names, MMCHAR top-menu mapping, caddie boundary MC24-33. (gaps.md GAP-CHAR-02)
- [ ] Map base availability/unlock and love fields for 24 characters. (gaps.md GAP-CHAR-03)
- [ ] Recover numeric caddie golf stats and default unlock for Amy/Bertha/Greg. (gaps.md GAP-CADDIE-01)
- [ ] Recover exact love thresholds (FUN_002E4230/002E5270 bodies). (gaps.md GAP-CADDIE-02)
- [ ] Determine if caddie advice changes club/aim or is voice-only. (gaps.md GAP-CADDIE-03)
- [ ] Map equipment description to named set, class variants, 3 clubs/1 ball missing from catalog. (gaps.md GAP-EQUIP-02)
- [ ] Resolve shop `+0x0C` non-99 count semantics, two cut costumes, gate stat labels, live purchase. (gaps.md GAP-SHOP-01)
- [ ] Bind root state-3 item code to `title_*` icon. (gaps.md GAP-MODE-01)
- [ ] Wire state `+0x6C` to MENUxx.XB archive loader and Shop/Items/VS-select entry edges. (gaps.md GAP-MODE-02)
- [ ] Identify states 0xF/0x10 and 4/0xA default-object handling. (gaps.md GAP-MODE-03)
- [ ] Disambiguate `bc90` 7 vs 4 (Training/Mini single vs multiplayer). (gaps.md GAP-MODE-04)
- [ ] Decode event to cue indices for audio. (gaps.md GAP-AUDIO-01)
- [ ] Map menu screen to s_00..s_10 and TST runtime trigger. (gaps.md GAP-AUDIO-02)
- [ ] Resolve SE archive semantics, SShd fields, audio init caller. (gaps.md GAP-AUDIO-03)
- [ ] Resolve boot/direct movie path, variable +0x168 ID, PSS 0xBD codec, skip mask. (gaps.md GAP-MOVIE-01)
- [ ] Re-run normal boot with logging to resolve attract handoff contradiction. (gaps.md GAP-MOVIE-02)
- [ ] Derive MDL geometry/vertex/section layout and 0x50 payload grammar. (gaps.md GAP-ASSET-01)
- [ ] Decode HD/BD/SQ codecs and PSS decode. (gaps.md GAP-ASSET-02)
- [ ] OCR UI TM2/BMP text. (gaps.md GAP-UI-01)
- [ ] Locate bitmap/font atlas and map HUD labels. (gaps.md GAP-UI-02)
- [ ] Regenerate full text for all 849 messages rows. (gaps.md GAP-UI-03)
- [ ] Map MTL/MTI tables and 0x50-family envelope (already parsed; geometry remains). (gaps.md GAP-ASSET-01)
- [ ] Resolve separate camera-state field and round/hole labels 5-7/9-12. (gaps.md GAP-STATE-02)
- [ ] Map character stats base availability/unlock and love fields. (gaps.md GAP-CHAR-03)
- [ ] Resolve AI profile table and per-stage tournament AI. (gaps.md GAP-AI-02)
- [ ] Map runtime club record and wind aim-matrix inputs. (gaps.md GAP-SIM-02)
- [ ] Join HMP materials to FUN_0054B370 for full flight branch map. (gaps.md GAP-SIM-03)
- [ ] Map 128 tournament event assets to course/season/tee/field (GAP-TOUR-01, negative result recorded; keep gate closed unless static transfer path appears). (gaps.md GAP-TOUR-01)
- [ ] Map per-bit meaning of 0x51C03B bits 0-2. (gaps.md GAP-PROG-03)
- [ ] Map 199 unlocks/passwords/love fields details. (gaps.md GAP-PROG-02)

## Documentation & organization

- [ ] Link TODO.md from `port/outputs/HotShotsRemastered/README.md` and root `README.md` Status section. (plan Task 5)
- [ ] Run `check_index.py`, `verify_counts.py`, `check_evidence_refs.py` after any gap change and keep them green. (project rules)
- [ ] Spawn auditor after any file change and fix worthwhile findings. (project rules)
