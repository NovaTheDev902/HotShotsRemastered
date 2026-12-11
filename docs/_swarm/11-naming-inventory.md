# 11 - Naming & Path Hygiene Inventory

Workspace: `C:\Users\Brayd\OneDrive\Desktop\HotShotsRemasterd` (Hot Shots Golf Fore!, SCUS-97401)
Sweep date: 2026-12-10. Read-only survey.

## Method

- Windows 11, PowerShell 5.1. Full tree enumerated via .NET `Directory.EnumerateFileSystemEntries` with a `\\?\` prefix (handles long paths), skipping `.git/` and `.claude/worktrees/`.
- 112,151 files and 6,937 subdirectories counted (root itself excluded from the dir count). The tree is live: a first sweep saw 112,144 files, +7 appeared during the session (other agents/processes writing).
- Per-file checks cover everything, including `port/work/clean`; where build output dominates a result it is called out.
- Case-sensitive checks use Ordinal comparers (PowerShell's default `@{}` / `Sort-Object -Unique` are case-insensitive and give wrong answers here).
- Long path support: `HKLM\...\FileSystem\LongPathsEnabled = 1`. Root prefix is 49 chars.

## Path length

No path is near the Windows MAX_PATH (260) limit: **max = 217**, zero paths over 260 or 240. Longest directory path is 192. With long paths enabled the 32767 limit is far away.

| # | Len | Path (relative to workspace root) |
|---|-----|----------------------------------|
| 1 | 217 | `port\work\clean\build-slot-callback\ps2xTest\gs_cache\ps2_gs_cache_backend_under_test.dir\Release\ps2_gs_c.A1DE239C.tlog\ps2_gs_cache_backend_under_test.lastbuildstate` |
| 2 | 212 | `port\work\clean\build-slot-callback\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-relwithdebinfo.cmake` |
| 3 | 208 | `port\work\clean\build-slot-callback\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-minsizerel.cmake` |
| 4 | 207 | `port\work\clean\build-slot-callback\ps2xTest\gs_cache\ps2_gs_texture_cache_tests.dir\Release\ps2_gs_t.DCC4148A.tlog\ps2_gs_texture_cache_tests.lastbuildstate` |
| 5 | 205 | `port\work\clean\build-slot-callback\ps2xTest\gs_cache\ps2_gs_memory_cache_tests.dir\Release\ps2_gs_m.60B62A86.tlog\ps2_gs_memory_cache_tests.lastbuildstate` |
| 6 | 205 | `port\work\clean\build-slot-callback\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-release.cmake` |
| 7 | 203 | `port\work\clean\test-build\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-relwithdebinfo.cmake` |
| 8 | 203 | `port\work\clean\build-slot-callback\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-debug.cmake` |
| 9 | 201 | `port\work\clean\build-slot-callback\ps2xTest\gs_cache\ps2_gs_clut_cache_tests.dir\Release\ps2_gs_c.BBDDEA66.tlog\ps2_gs_clut_cache_tests.lastbuildstate` |
| 10 | 201 | `port\work\clean\pinch-hitter-selfplay-native-profile-20261205\ghidra-projects-hot-support\PinchHitterHotSupportR5900.rep\idata\00\~00000000.db\db.1.gbf` |
| 11 | 201 | `port\work\clean\build-slot-callback\hotshots_collision_rebuild_logic.dir\Release\hotshots.34AF377B.tlog\hotshots_collision_rebuild_logic.lastbuildstate` |
| 12 | 201 | `port\work\clean\build-slot-callback\ps2xIOP\ps2_iop_import_version_tests.dir\Release\ps2_iop_.A4D25531.tlog\ps2_iop_import_version_tests.lastbuildstate` |
| 13 | 199 | `port\work\clean\test-build\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-minsizerel.cmake` |
| 14 | 199 | `port\work\clean\build-slot-callback\ps2xIOP\ps2_iop_compatibility_tests.dir\Release\ps2_iop_.5660558E.tlog\ps2_iop_compatibility_tests.lastbuildstate` |
| 15 | 198 | `port\work\clean\build\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-relwithdebinfo.cmake` |
| 16 | 197 | `port\work\clean\build-slot-callback\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets.cmake` |
| 17 | 197 | `port\work\clean\build-slot-callback\ps2xTest\gs_cache\ps2_gs_cache_backend_under_test.dir\Release\ps2_gs_c.A1DE239C.tlog\CustomBuild.command.1.tlog` |
| 18 | 196 | `port\work\clean\test-build\_deps\libdwarf-build\src\lib\libdwarf\CMakeFiles\Export\bd262d3fe68cab2e50f9a02b6a024a8d\libdwarf-targets-release.cmake` |
| 19 | 195 | `port\work\clean\build-slot-callback\ps2xAnalyzer\CMakeFiles\_CMakeLTOTest-CXX\bin\CMakeFiles\49afd37b83c086a9e39bce4ffe8c8ebd\generate.stamp.rule` |
| 20 | 195 | `port\work\clean\build-slot-callback\ps2xAnalyzer\CMakeFiles\_CMakeLTOTest-CXX\bin\x64\Debug\ZERO_CHECK\ZERO_CHECK.tlog\CustomBuild.command.1.tlog` |

19 of the 20 are CMake/MSBuild output under `port\work\clean`; the only non-build offender is a Ghidra project file (rank 10). Headroom to MAX_PATH is 43 chars for the worst path.

## Spaces and unicode

- Non-ASCII characters in any name: **0**.
- Names containing a space: **4** total (`Full Disassembley\`, `Easter Eggs\`, `Hot Shots Golf Fore!.iso`, and `...\ghidra_12.1.4_PUBLIC\tools\_version _tracking.tcd`).
- Other special characters (`!`, `$`, `~`, `(`, `)`, `#`, ...): **78** entries - 1 at root (`Hot Shots Golf Fore!.iso`) and 77 under `port`, mostly `$`/`!`/`~` from Java class names, Ghidra index files and CMake scripts (e.g. `RecoverCallTargets$Fragment.class`, `ps2x_tests!1.pgc`, `~index.dat`).

| Top dir | Files | Dirs | With space | Non-ASCII | Other special |
|---|---:|---:|---:|---:|---:|
| port | 81,086 | 6,673 | 1 | 0 | 77 |
| Full Disassembley | 30,746 | 191 | 1 | 0 | 0 |
| docs | 277 | 60 | 0 | 0 | 0 |
| Easter Eggs | 26 | 8 | 1 | 0 | 0 |
| (root) | 5 | - | 1 | 0 | 1 |
| .freebuff | 2 | 1 | 0 | 0 | 0 |
| .claude | 1 | 1 | 0 | 0 | 0 |
| .tmp-debug | 1 | 1 | 0 | 0 | 0 |
| mc0 / mc1 | - | 1 each | 0 | 0 | 0 |

## OneDrive conflicts

No sync-conflict or temp-file litter found:

| Pattern | Hits | Notes |
|---|---:|---|
| `Brayd-PC` | 0 | |
| `conflict` | 0 | |
| `copy` | 30 | All legitimate names: `COPYING`, `CopyFfmpegDlls.cmake`, `elfio_version.hpp.copy` - not conflict copies |
| `(1)` | 0 | |
| `.tmp` | 1 | Only the root dir `.tmp-debug` |
| `.partial` | 0 | |
| `~$` | 0 | No Office lock files |

## Extension-less files

2,410 files have no extension (`GetExtension` empty); 2,446 if dotfiles like `.gitignore` are counted as "extension-less" (`dot <= 0`). The 2,919 figure in the brief likely came from a scope that included `.git`/worktrees - excluded here.

Where they live:

- `port`: 2,443 - almost all build/capture artifacts under `port\work\clean` (CMake stamp markers, PS2 memory-card saves). The single largest clusters are CMake `*-stamp\Release` dirs (8 files each) and `mc0\BASCUS-97401` save dirs (6 files each).
- `.freebuff\project-id` (text UUID).
- Root: `.gitignore` (text).

Sample of 20 with first bytes and guessed type:

| Path | First bytes | Guessed type |
|---|---|---|
| `.gitignore` | `23 20 52 65 74 61 69 6C ...` | text (`# Retail dis...`) |
| `port\work\live-captures-20261208\pause\mc0\BASCUS-97401\save2` | `00 00 00 00 ...` | PS2 memory-card save (binary, zero-filled header) |
| `port\work\clean\slot-one-trace\mc0\BASCUS-97401\save3` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\pinch-hitter-vs-coupon-corrected-route-20261204\mc0\BASCUS-97401\BASCUS-97401` | `00 00 00 00 ...` | PS2 save-data container |
| `port\work\clean\pinch-hitter-selfplay-seeded-20261204\mc0\BASCUS-97401\save3` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\pinch-hitter-selfplay-dispatch-fastpath-20261205\mc0\BASCUS-97401\save5` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\pinch-hitter-current-flow-trace-20261205\mc0\BASCUS-97401\save2` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\txt-shop\mc0\BASCUS-97401\save5` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\s4\mc0\BASCUS-97401\save1` | `01 20 00 20 20 00 20 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\p0-fps\mc0\BASCUS-97401\save4` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\movie-end4\mc0\BASCUS-97401\save1` | `01 20 00 20 20 00 20 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\fps-pgo\mc0\BASCUS-97401\save4` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\menu-tour\d-status\mc0\BASCUS-97401\BASCUS-97401` | `00 00 00 00 ...` | PS2 save-data container |
| `port\work\clean\fps-vu1-batch\sync\mc0\BASCUS-97401\save3` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\fps-live-dx11-vu1-profile\mc0\BASCUS-97401\BASCUS-97401` | `00 00 00 00 ...` | PS2 save-data container |
| `port\work\clean\engine-patch-verify-nativefrontend-20261204\LICENSE` | `47 4E 55 20 47 65 6E 65 72 61 6C ...` | text (`GNU General...`) |
| `port\work\clean\course-character-full-flow-iop-sif-trace\mc0\BASCUS-97401\BASCUS-97401` | `00 00 00 00 ...` | PS2 save-data container |
| `port\work\clean\course-character-full-flow-callback1448f0\mc0\BASCUS-97401\save3` | `00 00 00 00 ...` | PS2 memory-card save |
| `port\work\clean\character-worker-fixed\mc0\BASCUS-97401\save4` | `00 00 00 00 ...` | PS2 memory-card save |
| `.freebuff\project-id` | `38 38 32 66 32 38 62 64 2D 64 37 38 ...` | text UUID (`882f28bd-d78...`) |

## Duplicate basenames

35,556 distinct basenames; **16,092 names occur more than once**, covering 92,687 files. The heavy repetition is run snapshots under `port\work\live-captures-*` and `port\work\clean\*` (each run has its own `mc0\BASCUS-97401` save set, `run.log`, `run.json`, `frame.png`), plus MSBuild `.tlog` files.

| Basename | Count | 3 example locations |
|---|---:|---|
| `icon.sys` | 381 | `live-captures-20261208\tour-right\mc0\BASCUS-97401\`, `...\tour-r1-rel2\mc0\...\`, `...\tour-r1-rel\mc0\...\` |
| `run.log` | 381 | `live-captures-20261208\tour-right\`, `...\tour-r1-rel2\`, `...\tour-r1-rel\` |
| `save4` | 380 | `...\tour-right\mc0\BASCUS-97401\`, `...\tour-r1-rel2\mc0\...\`, `...\tour-r1-rel\mc0\...\` |
| `save3` | 380 | same three run dirs |
| `save5` | 380 | same three run dirs |
| `save2` | 380 | same three run dirs |
| `icon_d.ico` | 380 | same three run dirs |
| `BASCUS-97401` | 380 | same three run dirs |
| `icon_e.ico` | 380 | same three run dirs |
| `save1` | 380 | same three run dirs |
| `run.json` | 377 | `...\tour-right\`, `...\tour-r1-rel2\`, `...\tour-r1-rel\` |
| `SCUS_974.01` | 368 | `...\tour-right\`, `...\tour-r1-rel2\`, `...\tour-r1-rel\` |
| `frame.png` | 197 | `...\tour-right\`, `...\tour-r1-rel2\`, `...\tour-r1-rel\` |
| `CustomBuild.read.1.tlog` | 189 | `test-build\_deps\raylib-build\...\raylib.tlog\`, `...\glfw.tlog\`, `...\dwarf.tlog\` |
| `CustomBuild.write.1.tlog` | 189 | same build dirs |

Requested names: `README.md` **125**, `CMakeLists.txt` **143**, `Makefile` 21, `LICENSE` 29, `.gitignore` 24, `index.*` only 5 files (`index.js` 2, `index.theme` 2, `index.md` 1).

## Case hazards

Using case-sensitive (Ordinal) comparison:

- **255 basename groups exist in more than one case spelling**, e.g. `README.md` / `Readme.md` / `readme.md`, `Main.cpp` / `main.cpp`, `DMA.cpp` / `Dma.cpp` / `dma.cpp`, `SIF.cpp` / `Sif.cpp` / `sif.cpp`, `Audio.h` / `audio.h`.
- **Same-directory collisions: 0** (NTFS cannot hold two names differing only by case in one directory; this only becomes a hazard if the tree is copied to a case-sensitive filesystem or extracted from an archive that contains both).
- 3 files have mixed-case extensions (e.g. `.Cpp`-style), out of 112k.
- Extension case overall: 102,771 all-lowercase, 6,967 all-uppercase (mostly PS2/ISO data), 3 mixed.

## Suspicious extensions

All of these are game/capture data, not Windows system files. They concentrate in two places: `port\work` (memory-card dumps and VU1 captures) and `Full Disassembley\01-iso-extraction` (ISO contents).

| Ext | Total | Case | Where | Likely what |
|---|---:|---|---|---|
| `.XB` | 6,125 | 100% uppercase `.XB` | all in `Full Disassembley` | Game resource/archive files extracted from the ISO; magic `78 65 ...` (`xe`), sizes vary (e.g. `SOFTKB.XB` = 7,986 B) |
| `.BIN` | 704 | 684 `.bin`, 20 `.BIN` | 690 under `port`, 14 in `Full Disassembley` | VU1 microcode/data captures (`BC 06 0D 80` = VU1 ucode start) plus game binaries |
| `.01` | 368 | numeric | 366 under `port`, 2 in `Full Disassembley` | Not an extension: the PS2 executable is named `SCUS_974.01`; magic `7F 45 4C 46` = ELF; one per capture run |
| `.SYS` | 381 | 380 `.sys`, 1 `.SYS` | 380 under `port` captures | PS2 memory-card system file `icon.sys`; magic `50 53 32 44` (`PS2D`) |
| `.ICO` | 764 | 763 `.ico`, 1 `.ICO` | 763 under `port` captures | PS2 save icons `icon_d.ico` / `icon_e.ico` (real ICO magic `00 00 01 00`); the one uppercase is `MODULES\SYS_NET.ICO` from the ISO |

For context, top extensions overall: `.cpp` 68,954, `.c` 15,633, `.xb` 6,125, `.h` 4,601, (none) 2,410, `.obj` 1,919, `.tlog` 1,585.

## Recommendations

1. **Keep the workspace root short.** Worst path is 217 (43 chars below MAX_PATH). `LongPathsEnabled=1` on this machine, but OneDrive sync, older MSBuild and some Python tooling may not honor it. Cloning under a deeper directory could break `port\work\clean` build paths. Risk if ignored: medium; today: low.
2. **Do not rename data files.** `.XB`, `.BIN`, `.SYS`, `.ICO`, `SCUS_974.01` and extension-less `mc0\...\save*` files are captured game data; renaming breaks captures/analysis. Risk of renaming: high.
3. **Prune or archive `port\work`.** 81k of 112k files (and most of the 53 GB) are build/capture output under `port\work` (69,929 in `port\work\clean` alone). It dominates duplicate basenames, extension-less files and path length. An archive/retention policy would shrink the tree massively. Risk of pruning: low if captures are archived first.
4. **Case variants (255 groups) are a cross-platform hazard.** Fine on Windows; on Linux/CI checkouts git may keep only one spelling of `README.md`/`readme.md` etc. Risk: medium for non-Windows builds; low on Windows.
5. **No OneDrive conflict litter today** - keep it that way by not editing large trees while sync is mid-flight (conflict copies would add `Brayd-PC`/`conflict` names and inflate duplicates). Risk: low.
6. **Only 4 names contain spaces and none are non-ASCII** - keep it that way for new files; `Hot Shots Golf Fore!.iso` and `Full Disassembley` are the pre-existing exceptions worth quoting in scripts. Risk: low.
7. **`.tmp-debug`** at the root looks like a leftover debug directory; remove it when no longer needed. Risk: low.
