# Tool reference

Every tracked file in this directory, in the order `git ls-files` lists them, with its own stated purpose, which pipeline stage it belongs to, and which binary/overlay it's specific to (or "general" if it isn't). Stage names match [`PORT-MAP.md`](../PORT-MAP.md)'s pipeline — both documents classify tools the same way on purpose.

## Ghidra scripts (Java)

- **`CollectMissingOverlayTargets.java`** — Audits decoded control flow against one overlay's dispatcher table (call targets, shared-tail fallthroughs) to find addresses nothing registers. *Seed & recover.* General (takes an overlay's address range as an argument).
- **`CollectModeSelectWriters.java`** — Lists every write to one address, with the containing function and, where resolvable, the literal value written. *Seed & recover.* General (takes the target address as an argument) — written for `MODE-CATALOGUE.md`'s mode-select-field tracing, reusable for any similar global. **Untested**: no live Ghidra project survives for this project's overlays, so this has never actually been run; `native/mode-select-writers.csv` was produced by reading decompiled C/disassembly by hand, not by this script. Confirm its output against real source before trusting it.
- **`DecompileAll.java`** — Decompiles every function Ghidra has found in the current program, one `.c` file per function. *Decompilation.* General — this is what produces each binary's bulk `decompiled-all/` output.
- **`DecompileAtAddress.java`** — Decompiles a single address, creating the function first if Ghidra hasn't recognized it yet, and writes one annotated `.c` file. *Decompilation / Seed & recover.* General.
- **`DecompileManyAddresses.java`** — Same as `DecompileAtAddress.java` but for a list of addresses in one run, and also emits a `Name,Start,End,Size` function-map CSV. *Decompilation / Seed & recover.* General.
- **`InspectHotShots.java`** — Exports discovered functions, disassembly, and targeted decompilation of the overlay loader. *Decompilation.* General, overlay-loader-focused.
- **`LoadRawBin.java`** — Pre-load script that maps a raw overlay `.BIN` into the Ghidra program at its correct runtime load address before analysis starts. *Extraction / Decompilation setup.* Any `ZZBIN` overlay.
- **`RecoverCallTargets.java`** — Recovers explicit cross-overlay call targets from a list of addresses, including verified leaf-function and Metrowerks vtable-thunk shapes, without inventing stub bodies. *Seed & recover.* General (defaults to a `system_init_extra` naming prefix).
- **`SeedHotShots.java`** — Applies PS2 SDK signature names as hints before Ghidra's own analysis runs; names are hints, not proof of correctness. *Decompilation (pre-analysis seed).* General.
- **`SeedOverlayCodePointers.java`** — Recovers callable routines that are only referenced through overlay data or vtables, not through ordinary calls. *Seed & recover.* Overlay-specific.
- **`SeedOverlayConstructors.java`** — Discovers routines referenced by an overlay's original MWo3 constructor table. *Seed & recover.* Overlay-specific (any `MWo3`-format overlay: GAME/MENU/MOVIE/OFFMN/ONMN/SYSTEM).

## Staging & patch scripts (Python)

- **`apply_display_patches.py`** — Applies the PCSX2 SCUS-97401 compatibility patch's six instruction changes into the staged C++ translation (the patch is written for guest instructions; this rewrites the equivalent C++). *Patch & fix-up.* General.
- **`debug_native.py`** — Collects noninvasive thread stacks from this workbench's running native test child, for diagnosing a hang without restarting it. *Replay, probe & test.* General.
- **`decode_onmn.py`** — Decodes ONMN's obfuscated code into a separate analysis-only image using its original transform; the game itself still loads the real overlay unmodified at runtime. *Decompilation.* ONMN-specific.
- **`fix_fpu_sqrt.py`** — Corrects `SQRT.S` translations in an already-staged build: the R5900 encodes the source operand in the `ft` field, which an earlier recompiler version read from `fs` instead. *Patch & fix-up.* General.
- **`install_native_movie.py`** — Installs native adapters for verified SDK entry points into the staged dispatch table, one hook group per address range it owns. *Patch & fix-up / Translate & stage.* General.
- **`make_elf_wrapper.py`** — Wraps a raw overlay `.BIN` into a minimal ELF32 MIPS file carrying the correct load address, so Ghidra can import it directly. *Extraction / Decompilation setup.* Overlay-specific.
- **`merge_vu1_blocks.py`** — Merges the per-microprogram-image files the VU1 AOT emitter writes (`vu1_aot_<hash>.cpp`) into files of unique, keyed blocks. *Translate & stage (VU1 AOT).* General.
- **`prepare_disc.py`** — Extracts the boot ELF, `NTGUI2.ELF`, overlays, and other disc assets from a local ISO, read-only, without mounting it. *Extraction.* General — this is the entry point for every other tool in this list.
- **`prepare_embedded_code.py`** — Copies a little-endian ELF and marks its named embedded-code sections executable. *Translate & stage.* General.
- **`recompile_boot_callbacks.py`** — Translates newly recovered boot-image callback entry points into staged C++. *Translate & stage.* BOOT-specific.
- **`recompile_overlay.py`** — Builds a translation config from one overlay's Ghidra function map and compiles it. *Translate & stage.* Overlay-specific (any overlay).
- **`recover_menu_gaps.py`** — Recovers MENU `.text` code the function list missed into the `menu_init` supplement and re-integrates it into a staged build. *Seed & recover.* MENU-specific.
- **`recover_overlay_gaps.py`** — The general form of `recover_menu_gaps.py`: scans any overlay's text for non-zero words no staged translation covers, translates them, and adds them to a staged build. *Seed & recover.* General (any overlay).
- **`smoke_native.py`** — Runs a bounded startup/gameplay probe against a built executable, with scripted (`--input-script`/`--input-ticks`) or no (`--require-no-input-script`) controller input, and records a JSON receipt of the outcome. It supports nonpersistent wallet/coupon seeds, guest-field DX11 captures (`--screenshot` plus `--dx11-snapshot-tick`), and the opt-in NVIDIA Smooth Motion presentation path (`--nvidia-smooth-motion`). The NVIDIA driver feature must also be enabled for the executable in NVIDIA App; the flag only stops duplicate host presents. It never edits a memory-card save. *Replay, probe & test.* General — this is the project's main end-to-end replay harness.
- **`split_iop_aot.py`** — Splits IOP AOT translations emitted via `HOTSHOTS_IOP_AOT_EMIT` into small per-module source files (up to 6,000 blocks each), since one giant file doesn't compile well. *Translate & stage.* IOP-specific.
- **`stage_recompiled.py`** — The central staging driver: combines every separately translated boot/overlay unit and installs the overlay dispatch hooks that let the runtime switch between them. *Translate & stage.* General (every binary).
- **`test_recompile_ranges.py`** — The project's one fixture-driven regression for the recompiler itself: proves a branch that skips over embedded data isn't mistranslated as instructions. *Translate & stage (regression).* General.
- **`upgrade_signed_branches.py`** — Migrates signed-branch conditions emitted by the project's older 32-bit branch generator to the form the current recompiler expects. *Patch & fix-up.* General.
- **`wrap_overlay.py`** — Wraps an MWo3 overlay together with the boot image into one analysis ELF, purely for Ghidra cross-reference analysis — never a retail disc patch. *Extraction / Decompilation setup.* Overlay-specific.
