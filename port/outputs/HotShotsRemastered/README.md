# Windows recompilation workbench

The [root README](../../../README.md) summarizes the latest verified milestones. Start with the [Windows build guide](native/BUILD.md) and keep generated inputs and build directories under `port/work`.

## Build inputs

1. Supply a local NTSC SCUS-97401 disc image. Run `python tools/prepare_disc.py <disc.iso> --out <disc-dir> --all-files` from this directory.
2. Build the analyzer and recompiler from the pinned upstream checkout with `native/engine.patch` applied. Use the analysis scripts and function maps for BOOT and the overlays. The tracked maps are under `Full Disassembly` at the repository root.
3. Use `tools/stage_recompiled.py --help` to list the translation batches the stager accepts. BOOT and SYSTEM are required. The game replay uses the other overlay batches as well. Recover gaps with `tools/recover_overlay_gaps.py` for each applicable image, then apply `tools/apply_display_patches.py`. Use `tools/fix_fpu_sqrt.py` only for translations produced before the recompiler fix.
4. Configure the game build with `HOTSHOTS_GENERATED_DIR` and `HOTSHOTS_PORT_CMAKE` as shown in the build guide. For a replay, use `tools/smoke_native.py --help` to configure an isolated game directory and guest-tick input.

The documented checkpoints used a locally prepared staging tree. A clean-clone, disc-to-executable build still needs verification. The [example settings file](native/HotShotsRemastered.ini.example) documents optional runtime settings.

Use `tools/smoke_native.py --require-no-input-script` when checking an autonomous guest path. The runner rejects scheduled controller input from command-line options, inherited environment variables, or a `HotShotsRemastered.ini` next to the executable or in the game directory. The receipt records that this check was requested.

The [Pinch-Hit verification map](PINCH-HIT.md) indexes the menu, round setup, gameplay state, and test evidence for autonomous play.

The [tracked-file audit](AUDIT.md) records what's pushed to GitHub versus local-only, and why. The [tool reference](tools/README.md) covers what every script in `tools/` does. The [decompilation→rebuild map](PORT-MAP.md) traces each binary/overlay from its decompiled source to its native build target.

The [project TODO](TODO.md) is the verbose, sourced list of open work items.
