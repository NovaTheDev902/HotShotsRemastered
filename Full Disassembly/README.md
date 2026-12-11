# Hot Shots Golf Fore! (SCUS-97401) — Complete ISO Disassembly

**Game:** Hot Shots Golf Fore! (NTSC/U, SCUS-97401)  
**Platform:** PlayStation 2  
**ISO:** `Hot Shots Golf Fore!.iso` (2,915,729,408 bytes)  
**Boot ELF:** `SCUS_974.01` (1,020,528 bytes, ELF32 MIPS, entry `0x00100008`)  
**Disassembly Tool:** Ghidra 12.1.4 with R5900 (PS2 Emotion Engine) processor support  
**Disassembly Date:** October 22, 2026  
**Output Folder:** `Full Disassembly/`

---

## Folder Structure

```
Full Disassembly/
├── README.md                                          # This file
├── 01-iso-extraction/                                 # All files extracted from the ISO
├── 02-boot-SCUS_974.01/                               # Boot ELF disassembly
├── 03-gui-NTGUI2.ELF/                                 # GUI ELF disassembly
├── 04-overlays/                                       # Per-overlay disassembly
├── 05-symbols-labels/                                 # Shared symbols and labels
└── 06-analysis-logs/                                  # Ghidra and analysis logs
```

### Detailed Folder Contents

**01-iso-extraction/** — Complete filesystem extraction from the ISO using `prepare_disc.py --all-files`. Includes:
- `SCUS_974.01` — Boot executable
- `NTGUI2.ELF` — GUI library  
- `SYSTEM.CNF` — Boot configuration (`BOOT2 = cdrom0:\SCUS_974.01;1`)
- `ZZBIN/` — Six game overlays: SYSTEM, GAME, MENU, MOVIE, OFFMN, ONMN
- `SND/` — All sound/music assets
- `CRS/`, `PC/`, `MENU/`, `RESULT/`, `MODULES/` and the rest of the game data directories
- `manifest.json` — SHA-256 hashes for every extracted file

**02-boot-SCUS_974.01/** — Boot ELF disassembly results:
- `disassembly.txt` — Full Ghidra disassembly (5.3 MB)
- `functions.csv` — Function name/address map (2,828 data rows)
- `overlay-references.txt` — Cross-references to overlays
- `selected-decompiled.c` — Selected C decompilations

**03-gui-NTGUI2.ELF/** — GUI ELF disassembly results (the Ghidra exports live in `ghidra-ntgui/`):
- `ghidra-ntgui/disassembly.txt` — Full Ghidra disassembly (4.1 MB)
- `ghidra-ntgui/functions.csv` — 3,007 function rows exported (3,012 decompiled `.c` files in `decompiled-all/`)
- `ghidra-ntgui/overlay-references.txt` (0 bytes)
- `ghidra-ntgui/selected-decompiled.c` (0 bytes)

**04-overlays/** — Per-overlay directories, each containing:
- The raw `.BIN` binary copied from the ISO
- Analysis ELF files where available (SYSTEM-deep, SYSTEM-callbacks, etc.)
- PS2Recomp output directories (`register_functions.cpp`, `ps2_recompiled_functions.h`, `ps2_recompiled_stubs.h`)

**05-symbols-labels/** — Shared analysis artifacts:
- `sdk-labels.csv` — PS2 SDK function labels used for symbol recovery
- Per-overlay function CSVs (game, menu, movie, offmn, onmn, system)
- `overlay-headers.json` — Overlay header magic `MWo3` with load addresses
- `ghidra-output/` — Decompiled C source files
- `ghidra-system-deep/` — Deep system function decompilations (FUN_0026f5a0, etc.)
- `ghidra-system-init/` — System initialization analysis

**06-analysis-logs/** — All Ghidra headless analysis logs:
- `ghidra-boot.log`, `ghidra-ntgui.log`, `ghidra-system.log`
- `ghidra-system-deep.log`, `ghidra-overlays.log`
- `boot-ghidra-recompiler.log`, `overlay-recompiler.log`, `system-recompiler.log`
- `recompiler.log`, `analyzer.log`

---

## Full Decompilation Summary

Every function in every binary has been decompiled to C source code: **15,090 of 15,091 succeeded.** One SYSTEM function (`FUN_002eb560` at `0x002EB560`) is marked FAILED in `04-overlays/SYSTEM/decompile-index.csv`.

| Binary | Size | Functions | Decompiled C Files | Status |
|--------|------|-----------|-------------------|--------|
| SCUS_974.01 (boot) | 1,020,528 bytes | 2,812 | 2,812 `.c` files | **100% decompiled** |
| NTGUI2.ELF (GUI) | 2,338,608 bytes | 3,012 | 3,012 `.c` files | **100% decompiled** |
| SYSTEM.BIN | 1,308,416 bytes | 4,667 | 4,667 `.c` files | **4,666 / 4,667 (1 FAILED)** |
| GAME.BIN | 1,636,608 bytes | 1,751 | 1,751 `.c` files | **100% decompiled** |
| MENU.BIN | 140,800 bytes | 185 | 185 `.c` files | **100% decompiled** |
| MOVIE.BIN | 83,968 bytes | 222 | 222 `.c` files | **100% decompiled** |
| OFFMN.BIN | 401,152 bytes | 344 | 344 `.c` files | **100% decompiled** |
| ONMN.BIN | 845,312 bytes | 2,098 | 2,098 `.c` files | **100% decompiled** |
| **TOTAL** | **7,775,392 bytes** | **15,091** | **15,091 `.c` files** | **15,090 / 15,091 (1 FAILED)** |

### Decompiled C Output Locations

Each binary has a `decompiled-all/` subdirectory containing one `.c` file per function, named `<function_name>_<address>.c`, plus a `decompile-index.csv` mapping addresses to function names and files:

- `02-boot-SCUS_974.01/decompiled-all/` — 2,812 C files
- `03-gui-NTGUI2.ELF/decompiled-all/` — 3,012 C files
- `04-overlays/SYSTEM/decompiled-all/` — 4,667 C files
- `04-overlays/GAME/decompiled-all/` — 1,751 C files
- `04-overlays/MENU/decompiled-all/` — 185 C files
- `04-overlays/MOVIE/decompiled-all/` — 222 C files
- `04-overlays/OFFMN/decompiled-all/` — 344 C files
- `04-overlays/ONMN/decompiled-all/` — 2,098 C files

Each `.c` file contains the full Ghidra decompilation output for that function, ready for analysis by downstream tools or AI models working on the 1080p/120 FPS port.


---

## Processor & Analysis Settings

- **Processor:** `r5900:LE:32:default` (PS2 Emotion Engine, MIPS III-based, little-endian, 32-bit)
- **Ghidra Version:** 12.1.4 PUBLIC
- **Java:** JDK 21.0.12
- **Analysis Timeout:** 300 seconds per file
- **Memory:** 4 GB heap (NTGUI), 2 GB heap (boot/system)

---

## Existing Project Context

The disassembly work is part of a larger native PC port effort (`HotShotsRemasterd`, SCUS-97401).
Current build and run status is maintained in the root `README.md`,
`port/outputs/HotShotsRemastered/native/BUILD.md` and `PERFORMANCE.md` rather than duplicated here
(an older status block quoted here had gone stale). The `port/outputs/HotShotsRemastered/` tree
holds the tracked workbench: the runtime patch, CMake wiring, tools, replay evidence and diagnostics.

---

## How to Re-Run Full Decompilation

From the workspace directory (`<workspace>\`) — the runner scripts live in `port/work/` (gitignored):

```powershell
# Boot ELF (SCUS_974.01) — 2,812 functions
python port\work\run_decompile_boot.py

# GUI ELF (NTGUI2.ELF) — 3,012 functions
python port\work\run_decompile_ntgui.py

# SYSTEM overlay — 4,667 functions
python port\work\run_decompile_system.py

# GAME overlay — 1,751 functions
python port\work\run_decompile_game.py

# MENU overlay — 185 functions
python port\work\run_decompile_menu.py

# MOVIE overlay — 222 functions
python port\work\run_decompile_movie.py

# OFFMN overlay — 344 functions
python port\work\run_decompile_offmn.py

# ONMN overlay — 2,098 functions
python port\work\run_decompile_onmn.py
```

Each runner uses Ghidra headless with the `DecompileAll.java` post-script, which decompiles every function to an individual `.c` file (one SYSTEM function failed; see the summary above).

Ghidra headless invocation (Java directly):
```
java -Djava.system.class.loader=ghidra.GhidraClassLoader -Duser.home=<ghidra-home> -Xmx6G -cp <ghidra>/Ghidra/Framework/Utility/lib/Utility.jar ghidra.Ghidra ghidra.app.util.headless.AnalyzeHeadless <project-dir> <project-name> -import <binary> -processor r5900:LE:32:default -scriptPath <tools-dir> -preScript SeedHotShots.java <sdk-labels.csv> -postScript DecompileAll.java <output-dir> -analysisTimeoutPerFile 600
```

---

## Tools Used

- **Ghidra 12.1.4** — `<workspace>\work\toolchain\ghidra\ghidra_12.1.4_PUBLIC\`
- **Java JDK 21** — `...\work\toolchain\java\jdk-21.0.12.1+1\`
- **Python 3.13** — system Python
- **PS2Recomp** — `...\work\PS2Recomp\` (recompilation framework)
- **IDA Free 9.4** — `C:\Program Files\IDA Free 9.4\` (installed, `.i64` database present)

---

## Notes

- The original ISO is **not modified** — all extraction is read-only.
- All binaries are exact copies from the ISO with SHA-256 hashes recorded in `01-iso-extraction/manifest.json`.
- Overlay binaries (`ZZBIN\*.BIN`) use the `MWo3` magic header format with embedded load addresses.
- The boot ELF (`SCUS_974.01`) has no original symbols — all function names recovered via Ghidra auto-analysis and SDK label matching.
- Disassembly is organized by binary to keep outputs clean and navigable.
