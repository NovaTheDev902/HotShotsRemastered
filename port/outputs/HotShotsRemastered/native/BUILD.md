# Windows runtime build

The logs and run descriptions below are historical checkpoints from the local workbench. For the latest gameplay status, see the [project README](../../../../README.md).

## Measure gameplay frame rate

The current live DX11 probe and latest throughput measurements are documented in [the performance notes](PERFORMANCE.md).

Enable `HOTSHOTS_FPS_TRACE=1` for a local Release run. Compare a steady interval on the same hole, at the same internal scale and with the same runtime settings. Divide the counts on each trace line by its `seconds` field. `hostIterations` counts main-loop iterations; `raylibPresents` appears only on the Raylib path. `vsyncTicks` counts guest vertical syncs. `distinctFrames` hashes the host-uploaded guest image, so it does not measure the DX11-only path, which disables that CPU raster/upload path. For DX11-only, use `[hotshots:dx11-present]` fields: `hostRequests`, `guestVsyncs`, `extraPresents`, `throttled`, and `queue`. `extraPresents` can repeat the latest GS image and does not mean interpolated motion. Record the executable hash and a moving-gameplay capture alongside these counters.

The NTSC gameplay target is about 60 guest VSyncs per second before adding intermediate render frames. Verify 120 FPS on a moving gameplay sequence and check that the guest rate and shot timing match the original.

Start matching Tournament replays with separate copies of the same test memory card. A blank card opens Create Data and consumes a different sequence of inputs. Confirm GAME overlay activation and a tee capture before using a sample as an on-course benchmark. The trace prints `reset` for guest counters that decrease during a sample.

The December 2 Release replay (`acb99945`) reached the first Tournament tee with movies skipped and GS scale 1. Over its final 30 samples it averaged 119.52 host presents, 9.04 distinct guest frames, and 9.04 guest VSyncs per second. Local evidence is in `port/work/clean/fps-seeded-check`. The earlier 11.6 FPS sample used a different executable and is unsuitable for isolating the effect of the renderer change.

The seeded replay with the VIF1 upload change (`c19bf13e`) reached the same tee and averaged 11.33 distinct frames and guest VSyncs per second across its final 30 samples. Identical MPG uploads now preserve the VU1 code generation, so they keep the cached decoder and translated blocks. Changed uploads still invalidate both. The patched build passed all 484 runtime tests. Local evidence is in `port/work/clean/fps-vif-cache`.

The VU range-hash experiment (`3396d0d1`) averaged 10.43 distinct frames and 10.47 guest VSyncs per second under the same replay setup. It did not demonstrate a speedup in the matched run and was reverted. Local evidence is in `port/work/clean/fps-vu-range-hash`.

Using the fast product flag path for translated MADD and MSUB (`1004e565`) passed 484 runtime tests and averaged 10.83 distinct frames and guest VSyncs per second at the tee. The experiment was reverted because it showed no improvement over the retained build. Local evidence is in `port/work/clean/fps-vu-product-flags`.

The runtime is based on PS2Recomp commit `eb8688b2fd191129f103a39543002c005b33409c`. Use a separate checkout for the patched source and an out-of-source directory for the build. On Windows, use an x64 Visual Studio C++ toolchain, Git, and CMake. The local configuration was tested with Visual Studio 18 2026.

| Layer | Source directory in the patched checkout | Verification |
| --- | --- | --- |
| Translation tools | `ps2xRecomp`, `ps2xAnalyzer` | Run the embedded-data range fixture against the built recompiler. |
| Runtime and renderer | `ps2xRuntime` | Run `ps2x_tests` for CPU, scheduler, graphics, input, and runtime checks. |
| I/O and save services | `ps2xIOP` | Run the IOP emulator, import, import version, and compatibility suites. |
| Host build and diagnostics | `native` and `tools` in this workspace | Use a fresh build tree and capture the exact executable, configuration, and probe result. |

## Configure and build the runtime tests

Set `$nativeDir` to this directory, `$runtimeSource` to the clean upstream checkout at the pinned revision, and `$runtimeBuild` to a new build directory.

```powershell
git -C $runtimeSource apply --check --ignore-space-change (Join-Path $nativeDir 'engine.patch')
git -C $runtimeSource apply --ignore-space-change (Join-Path $nativeDir 'engine.patch')
cmake -S $runtimeSource -B $runtimeBuild -G 'Visual Studio 18 2026' -A x64 `
  -DPS2X_BUILD_STUDIO=OFF -DPS2X_ENABLE_DEBUG_UI=OFF `
  -DPS2X_ENABLE_OPENGL_GS=ON -DPS2X_ENABLE_FFMPEG=ON `
  -DPS2X_BUILD_TEST=ON -DPS2X_IOP_BUILD_TESTS=ON
cmake --build $runtimeBuild --config Release --target ps2x_tests `
  ps2_iop_emulator_tests ps2_iop_import_tests `
  ps2_iop_compatibility_tests ps2_iop_import_version_tests
```

CMake fetches dependencies by default. With local caches, pass `-DFETCHCONTENT_SOURCE_DIR_<NAME>=<absolute-path>` for each cached dependency, using the corresponding source directory. The existing Windows build reused ELFIO, fmt, libdwarf, nlohmann_json, Rabbitizer, raylib, and toml11.

Run the runtime test executable with the patched source root as its working directory. The VU0 opcode coverage test reads `ps2xRecomp/include/ps2recomp/instructions.h` through a relative path.

```powershell
$runtimeTests = (Resolve-Path (Join-Path $runtimeBuild 'ps2xTest/Release/ps2x_tests.exe')).Path
$iopTests = (Resolve-Path (Join-Path $runtimeBuild 'ps2xIOP')).Path
Push-Location $runtimeSource
try { & $runtimeTests } finally { Pop-Location }
ctest --test-dir $iopTests -C Release --output-on-failure
```

On November 21, 2026, all 467 tests in the runtime executable and all four IOP suites passed against the patched source in the independent Release test tree. The `ps2_recomp` target built in that same tree also passed `tools/test_recompile_ranges.py` with the embedded-data fixture.

After staging the read callback, the independent runtime suite passed all 469 tests and CTest passed all four IOP suites again. The runtime test log is `port/work/clean/post-stage-runtime-tests.log`.

## Run the VU replay golden check

`hotshots_vu_replay` is an `EXCLUDE_FROM_ALL` target in the game build. Build it once in the game build directory:

```powershell
cmake --build $gameBuild --config Release --target hotshots_vu_replay
```

The captures are local diagnostics under `port/work/clean/fps-vu1-bench/capture` (ignored because they contain disc-derived VU state). With those captures present, run every launch at the fixed 2,000 iterations from the repository root:

```powershell
$vuReplay = '<path-to-hotshots_vu_replay.exe>'
$golden = 'port/outputs/HotShotsRemastered/native/vu_replay_golden.txt'
Get-ChildItem 'port/work/clean/fps-vu1-bench/capture' -Filter 'vu1-*-code.bin' | ForEach-Object {
  $prefix = $_.FullName -replace '-code\.bin$', ''
  & $vuReplay $prefix 2000 $golden
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
```

The tool compares the FNV-1a state digest against `native/vu_replay_golden.txt` and exits nonzero on a digest mismatch, a missing capture, or a wrong iteration count. A clean checkout without the local captures must re-capture a gameplay launch with `HOTSHOTS_VU_CAPTURE_DIR` (see `PERFORMANCE.md`) before this check can run.

## Inputs to the game build

The game target consumes staged translations through `HOTSHOTS_GENERATED_DIR`. The configure command selects `native/port.cmake` through `HOTSHOTS_PORT_CMAKE`. Record the staged inputs used for any game binary that will serve as a baseline.

```powershell
cmake -S $runtimeSource -B $gameBuild -G 'Visual Studio 18 2026' -A x64 `
  -DPS2X_BUILD_STUDIO=OFF -DPS2X_ENABLE_DEBUG_UI=OFF `
  -DPS2X_ENABLE_OPENGL_GS=ON -DPS2X_ENABLE_FFMPEG=ON `
  -DPS2X_ENABLE_AGRESSIVE_LOGS=OFF `
  "-DHOTSHOTS_PORT_CMAKE=$(Join-Path $nativeDir 'port.cmake')" `
  "-DHOTSHOTS_GENERATED_DIR=$stagedTranslations"
cmake --build $gameBuild --config Release --target HotShotsRemastered
```

Use a separate build directory for `$gameBuild` and an absolute path to the staging directory for `$stagedTranslations`. For startup probes, provide the launcher with an isolated working directory and a copy of the boot file in that directory. The runtime can resolve memory cards relative to the boot file, so changing the working directory alone does not cover every save path.

## Native gameplay override iteration

Keep algorithm work in a native source module and leave the generated guest translation as the reference path. The collision override shim is a small object target; its geometry cull kernel is `native/collision_rebuild_math.cpp`, built as `HotShotsCollisionRebuild.dll`. The DLL loads beside `HotShotsRemastered.exe`, or from the path in `HOTSHOTS_COLLISION_REBUILD_DLL`.

After the executable and shim are built once, edits to the native cull kernel can be rebuilt without relinking the 9,754-file game executable:

```powershell
cmake --build $gameBuild --config Release --target hotshots_collision_rebuild_logic
```

Use `HOTSHOTS_COLLISION_REBUILD=audit` for the differential pass. It snapshots the candidate buffers, invokes the original guest solver for every candidate, and records any native reject that the guest reports as a hit. A rebuilt 210-second Pinch-Hitter route reproduced four guest-positive results outside the candidate AABB at return addresses `0x27b354` and `0x5529a8`; the pre-call snapshots confirm the guest did not mutate those inputs. The translated solver's `$v0` is a hit flag consumed by callers. `cull` therefore returns `Unsupported` for every candidate and skips no solver calls until the bounds and guest behavior are reconciled. See `PERFORMANCE.md#native-collision-rebuild` for the run receipt, counts, and analysis.

The workspace and the older workbench each have 9,754 generated C++ files with identical relative names. Their dispatch sources differ. The workspace `hotshots_dispatch.cpp` has SHA-256 `a7d65242088987a4dc884c3f018c6845b7cb9a83fadb4480fc5bb6da0ea4b2f8`. The workbench file used for the current Release build has SHA-256 `762fd2a5df97027c7572ae17ff9acfef6b2479b1aa4dd79b20e3a606437dca8c`. A build using the workbench input verifies compilation and linking with that snapshot. Reproducing the staging step from the documented source inputs is a separate baseline requirement.

On November 21, 2026, the Release game target linked from the patched runtime and the workbench staging snapshot. The executable SHA-256 is `dcae215978bb17431d035ee16659a4734e481c21675f1c211aecee810bb9e5a2`. A hidden, ISO-backed startup probe with `HOTSHOTS_SKIP_MOVIES=1` captured the title menu as a 3086×1080 texture at 70 seconds. The probe ended at its configured 80-second limit. Its receipt and capture are in `port/work/clean/game-smoke`.

The original Release executable exited with Windows access violation status `0xC0000005` after 21.8 seconds with movies enabled. Windows Debugger reproduced the fault on an NVIDIA OpenGL worker in `nvoglv64.dll`. The log and debugger stack are in `port/work/clean/movie-smoke`. The CPU renderer control run reached its 65-second limit and captured a publisher splash.

The runtime patch now sizes the fallback pixel buffer to the active texture before uploading it with raylib. The rebuilt OpenGL executable, SHA-256 `22a54984cc5b0a3f47aed2313960939d6f646ea3904219d0fc18ce7ae8e4ad85`, reached the 76-second limit with movies enabled. Its capture at 65 seconds was black. The receipt and capture are in `port/work/clean/movie-frame-fix`. All 467 runtime tests passed again after the framebuffer change. Movie completion and the transition into the title menu remain open.

The follow-up trace in `port/work/clean/movie-scheduler` shows five decoded frames delivered to the guest and both movie threads still runnable. The guest frame queue snapshot had five occupied slots, a head descriptor marked complete, and the pending completion flag set. The registered GS completion handler is responsible for clearing that flag and releasing the slot. The trace confirms registration. Delivery of the completion interrupt on this path is still unverified.

The captured VIF1 DMA chain contains 22,958 tags and a GS FINISH write in the terminal tag. The runtime's 4,096-tag guard stopped the chain before that command. Raising the VIF1 guard to 32,768 allowed delivery of at least 32 decoded frames in the next OpenGL run. All 468 runtime tests passed, including the new long-chain regression. The capture at 100 seconds was the renderer's magenta fallback, and the game was still in the movie overlay at the end of the 115-second test. See `port/work/clean/movie-vif1-fix` for the run.

Movie display tracing showed that `sceGsSetDefDispEnv` left PMODE and SMODE2 at zero. The stub now initializes all five fields. With the patched build, PMODE was `0x66`, SMODE2 was `0x3`, and OpenGL read back a valid 640×448 frame at scale 1 while alternating display pages 0 and 96. The image at 55 seconds was all black. All 469 runtime tests passed, including the display-environment regression. See `port/work/clean/movie-disp-fix`.

The OpenGL renderer now supports GS point primitives by rasterizing one GS pixel at the internal scale. The GPU probe verified exact 3×3 coverage at scale 3, and all 469 runtime tests passed again. In comparable movie intervals, the renderer changed from skipping hundreds of thousands of primitives to batching them as draws without any primitive skips. The 640×448 capture at 70 seconds contained 57 non-black pixels and was visually near-black. Movie colors and placement remain unresolved. See `port/work/clean/movie-point-fix` and `port/work/clean/gpu-point-probe.log`.

An independent FFmpeg decode of the disc's `A/HANZ.PSS` found 324 video frames at 30 FPS. Mean limited-range luma stays between 16.00 and 16.71 through frame 89, then reaches 34.30 later in the clip. Forty-two seconds into the Windows startup run, the game had delivered only eight frames and was drawing the early footage. A near-black capture at this stage is consistent with the source. The reference luma and GS point-state logs are in `port/work/clean/movie-point-state`.

The 245-second capture in `port/work/clean/movie-full-run` showed recognizable footage split into repeated sections. A 60.2-second sample during playback averaged 119.46 host presents per second and 1.10 distinct frame uploads per second. RAW8 packing now separates alternate rows of the decoded luma and chroma planes into their respective fields. All 469 runtime tests passed, including the updated RAW8 field-order test. The repacked movie still shows two columns and four rows of repeated imagery at 245 seconds. In 699.21 seconds of sampled counters, the host presented 83,534 times and the runtime counted 593 distinct frames. These counters include startup. The guest printed ten picture decode errors and remained in the movie overlay at the 700-second timeout. The receipt, log, and capture are in `port/work/clean/movie-raw8-fix`. The build had aggressive function tracing enabled and wrote 4,061,444,738 bytes of call trace. Use a Release build with `PS2X_ENABLE_AGRESSIVE_LOGS=OFF` for timing comparisons.

## Player data verification

For callback discovery runs, pass `--stop-on-missing-target` to `smoke_native.py`. The receipt records `missing_target` and the log retains the guest branch address. Omit this flag when you need a screenshot scheduled after the failure. Verify each new function range against the active overlay, since multiple overlays share guest addresses.

When recompiling the GAME function map, include these `[general].entry_points` hints for the switch at `0x0061ABA0`: `0x0061ABD0`, `0x0061ABDC`, `0x0061ABEC`, `0x0061ABFC`, `0x0061AC4C`, and `0x0061AC54`. These are the distinct targets in the original overlay table at `0x006C7750`.

The isolated run in `port/work/clean/hole-input-01` created five 127,380-byte slot files on card zero. Slot one differs from the four identical empty slots. A fresh process in `port/work/clean/slot-one-trace` reopened a copy of the card with movies skipped and scripted controller input. The IOP trace recorded a successful 124-byte read to guest address `0x00c806a4`. In the guest RAM capture at 149 seconds, those bytes matched the first 124 bytes of `save1` exactly and differed from the other slots. The filename buffer contained `save1`.

The trace ended at 155 seconds with no subsequent card request or gameplay overlay load. This verifies retrieval of the slot header. Full profile loading, course entry and persistence of a completed hole remain open.

The follow-up memory-card RPC trace in `slot-one-trace/completion.log` recorded the read reply as 124 and completion flags as `0x3`. The open operation completed its callback and recorded `0x7`. The read callback at `0x00231e90` was absent from the dispatch table used in the test. Its SYSTEM code ends with a jump to `iSignalSema` at `0x00103e50`. The SYSTEM supplement preparation now includes the callback through the delay slot at `0x00231f3c`. It also retains three previously registered entries that need explicit hints. Recompilation verified that all existing supplemental registrations were preserved and registered the read handler at `0x00231e90`, `0x00231eb8`, and `0x00231f10`.

The tracing-disabled Release build in `port/work/clean/build-slot-callback` uses the locally restaged translations in `port/work/clean/restaged-baseline`, with those three read-handler entries added. This staging retains the boot hooks and the menu entries used by the older workbench build. The current staging also applies the tool's signed-branch corrections, so the executable is not a one-change comparison with the historical workbench binary. The scripted slot-one read test runs after linking and writes the RPC trace and receipt in `port/work/clean/slot-one-callback-verified`.

To check the reload trace, enable `HOTSHOTS_TRACE_MC_RPC` and `HOTSHOTS_TRACE_IOP_MEMCARD` in the launcher environment. For the `rpc=0x5` request with `endFunc=0x231e90`, check that the callback bit `0x4` is set in the completion flags. Use subsequent card reads and new overlay or course asset loads to verify that the guest continued beyond the header.

A separate staging run used the regenerated SYSTEM supplement, `merge_system_init_extra.py`, and `stage_recompiled.py`. It reproduced the dispatch source exactly and yielded the same 9,789 C++ source and header paths. Two files differed after normalizing line endings. The SYSTEM supplement header moved the read callback declaration. The staging tool applied its default widescreen adjustment to the camera projection source, while the reload build used the original projection.

The Release executable with SHA-256 `f37704fed7a5a484e09bd48bd1477273abf271ff8bbe5e5ebab70880d6eada94` confirmed callback completion with flags `0x7` for all five slot headers and for the full 127,380-byte profile read. The game then closed the file and advanced into OFFMN code, which called the unregistered MENU entry `0x005401b0` from `0x00570500`. The 155-second run ended at its configured timeout. See `port/work/clean/slot-one-callback-verified/reload.log` and its JSON receipt.

The MENU entry is inside the existing translated range at `0x005401a0`. Adding `0x005401b0` as a recompiler entry point generated both an entry branch and a dispatch record. The follow-up build uses that regenerated function and writes its reload trace to `port/work/clean/slot-one-menu-entry`.

The follow-up Release executable with SHA-256 `2db3996175268c7126d8e18fa20297e80a336fabbedb693a912d7373d546d8b2` completed the full profile read again and reached Character Select. The runtime capture at 148 seconds shows Phoebe and the equipment selection. The 155-second probe reached its configured timeout without a missing branch target. Course entry, gameplay, and persistence of completed-hole progress remain open.

An extended 225-second replay with additional Cross and Start presses still showed Character Select at 219 seconds. No later overlay activation or missing branch target was recorded. The follow-up controller trace exercises Circle and directional input before a normal boot probe with movies enabled. The frame counter output in the extended run contains hexadecimal values from a shared stream formatting state. Treat this log as diagnostic evidence and verify the counter format before using it for timing measurements.

The controller trace confirmed that directional input moves the cursor. Its capture at 205 seconds shows a locked character tile selected. A follow-up used Right at 124 seconds and ended on Character Select again. The capture shows that the two visible starter portraits occupy the same column in this layout. That follow-up also verified all 154 FPS samples were emitted in decimal after the formatting change.

The controller trace initially returned 32 bytes for port 0, slot 3. The host adapter now supplies controller data and reports a connected pad only for port 0, slot 0. It also traces changes to the button mask when requested. The replay in `port/work/clean/single-pad-confirm` confirmed slot 3 returned zero and the guest received Down, Cross and Start. The 171-second capture shows the pointer over the lower starter portrait and the screen still on Character Select.

Normal boot with function tracing disabled stayed in the movie overlay through the 240-second timeout. The 640×448 frame captured at 190 seconds was black. After movie overlay activation the trace recorded 27,357 host presents and 269 distinct frames over 228.72 seconds, which is about 119.6 presents and 1.18 distinct frames per second. The capture, log, and receipt are in `port/work/clean/startup-no-function-trace`. The current runtime source formats FPS trace lines independently of the shared stream. All 469 runtime tests passed after that change.

The normal-boot guest profiler in `port/work/clean/movie-guest-profile` identified the host VU1 resume callback as the largest measured cost in the reported windows after movie activation. It appeared in the ranked samples with 36,450 calls and 14,231.88 milliseconds of exclusive time. The GS packet frontend ranked second at 1,552.64 milliseconds. These totals cover the profiler's reported windows and exclude calls outside them.

A 42-second follow-up in `port/work/clean/movie-vu-resume-profile` reached the movie overlay with the VU cycle-budget diagnostic enabled. It reported no budget exhaustion. The delayed capture recorded 16 VU1 input pairs with one unique code image and six unique data images. These captures provide local inputs for evaluating interpreter changes.

## Acceptance order

1. Verify the runtime and IOP test binaries built from the pinned source and patch.
2. Verify one end-to-end run with isolated save data. Record the executable hash, input configuration, and observed result.
3. Verify save and reload, audio and movies, and course progression independently.
4. Measure the internal render buffer and distinct frames per second during gameplay. Compare simulation and shot timing at the target refresh rate with the reference behavior.

## Guest-timed replay and build inputs

The compatibility baseline uses the original camera projection. Pass `--original-frustum` to `stage_recompiled.py` when regenerating it. The separate regeneration in `port/work/clean/plan-regenerated/generated` matched all 9,789 staged source and header paths. After line-ending normalization, 9,788 files matched exactly. The remaining SYSTEM header contained the same declarations in a different order. The local baseline manifest at `port/work/clean/native-baseline-inputs.json` records exact source hashes for the first guest-timed Release build and the staging comparison.

The smoke harness accepts `--input-script` for wall-clock presses and `--input-ticks` for guest VSync ticks. Both clocks can be combined: ticks keep ordinary menu steps aligned to the guest, while a wall-clock press can advance a slow transition screen. Tick presses last eight ticks; wall-clock presses last 0.25 seconds. With `HOTSHOTS_TRACE_PAD=1`, the adapter logs button transitions with both the VSync tick and the guest game frame. Use a copied profile and an isolated boot directory for each replay. The run receipt includes both schedules, the disc and executable SHA-256 hashes, trace settings, paths, and timeout outcome.

For a purchase-flow probe with a valid profile that has no shop points, `smoke_native.py --test-wallet 1000 --test-wallet-tick 3050` can seed the live MENU points word once, at or after that guest tick. The adapter logs the old and seeded values as `[hotshots:test-wallet]`; the receipt marks the seed as nonpersistent. This does not change the memory-card file or coupon inventory.

For an isolated VS self-play probe, `--test-coupons 1 --test-coupons-tick 1600` seeds the live Pinch-Hit count byte at `0x51BF0F` after the profile is active in MENU. The adapter logs the previous and seeded counts as `[hotshots:test-coupons]`; the receipt records this as nonpersistent. This fixture does not unlock the Shop catalog entry or prove the purchase flow. A new profile can show the game's “not yet in stock” message until progression unlocks that entry. Use a disposable profile and leave both test-seed options unset for normal replays.

For a DX11 gameplay image, pass `--screenshot <path.bmp> --dx11-snapshot-tick <guest-field>`. DX11 snapshots are keyed to a guest field; the Raylib `--screenshot-delay` path is unavailable in DX11-only mode. On an RTX 50-series system, `--nvidia-smooth-motion` also suppresses the host's repeated-image presents. Enable NVIDIA Smooth Motion for `HotShotsRemastered.exe` in NVIDIA App under Graphics → Program settings → Driver Settings to generate intermediate display frames. The code flag prepares a 60-field input cadence; it does not change the driver profile.

The first replay with `--input-ticks` matched the original 13 press events exactly by VSync tick, game frame, and active-low mask. Both runs stopped at Character Select with movie skipping enabled. Their evidence is in `port/work/clean/character-tick-baseline` and `port/work/clean/character-tick-replay`. The follow-up uses `HOTSHOTS_TRACE_MENU_TICK=2893` to record the overlay calls around character confirmation.

The trace in `port/work/clean/character-confirmation-trace` shows Cross reaching the confirmation call at `0x00576b78`. The MENU routine at `0x005536d0` checks completion of a SYSTEM worker and compares two menu records. The caller advances through its state callback only when both checks pass. The return trace in `port/work/clean/character-confirmation-result` records the outcome of these checks.

At VSync tick 2893, the worker check returned zero and the record comparison reported a mismatch. The SYSTEM caller compares a successful EE `DeleteThread` return with the worker ID. The guest-facing syscall now returns that ID on success and preserves existing error returns. The scheduler's internal success status is still `KE_OK`. A regression covers the guest return, removal of the dormant thread, and the error on repeating the deletion. The in-game replay uses `port/work/clean/character-worker-fixed`. [Play! EE syscall implementation](https://github.com/jpd002/Play-/blob/master/Source/ee/PS2OS.cpp#L1894-L1934)

All 470 runtime tests passed with the syscall fix. The gameplay replay progressed far enough to call a previously unregistered OFFMN callback at `0x005a1190` from `0x002a6658`. The pinned recompiler generated `offmn_init_extra_FUN_005a1190` from the half-open range `[0x005a1190, 0x005a11cc)` in the local OFFMN analysis ELF. The isolated translation is in `port/work/clean/offmn-entry-5a1190`. When regenerating the full OFFMN supplement, include this range in the OFFMN init function map and confirm the recompiler registers `0x005a1190` in the OFFMN init table. The resulting build is exercised in `port/work/clean/character-offmn-entry`.

The next replay cleared that dispatch and reached the same SYSTEM caller with another missing OFFMN callback at `0x0059bba0`. The same isolated translation job added `offmn_init_extra_FUN_0059bba0` from `[0x0059bba0, 0x0059be58)` and generated 15 dispatch entries. Include both recovered ranges when regenerating the OFFMN init supplement. The replay in `port/work/clean/character-offmn-second-entry` captures guest memory so the callback table can be inspected if another dispatch fails.

The local OFFMN ELF references those two callbacks at `0x001f823c` and `0x001f853c`. The surrounding tables also reference four unregistered leaf functions, each with a verified return and delay slot. The recompiler generated all six functions listed in `offmn-recovered.csv`. When staging the OFFMN supplement from scratch, merge those rows into the OFFMN init function map before recompiling.

The Release option `HOTSHOTS_TRACE_MPEG_FRAMES=1` emits frame index, PTS, guest tick, queue depth, dimensions and RAW8 mode for the first 512 deliveries per playback. It also logs finalized stream EOF. The runtime suite passed all 470 tests with this diagnostic enabled in the build. The normal-boot timeline uses `port/work/clean/movie-frame-timeline`.

The 52-second normal-boot trace delivered the first 31 of the disc reference's 324 video frames. Every delivered PTS matched FFprobe's best-effort timestamp for the same frame index. Consecutive deliveries were separated by two or four guest VSync ticks. No finalized EOF or title transition occurred, and the 46-second capture was black. The source timestamps are recorded in `port/work/clean/intro-reference-frames.json`. [FFprobe frame reporting](https://ffmpeg.org/ffprobe.html)

With both recovered OFFMN callbacks, the 174-second replay reported no missing dispatch. The last sampled button change was Cross released at VSync tick 2252, and the 169-second capture was the magenta fallback. Course entry remains unverified. The next replay includes all six OFFMN callbacks and adds scheduler diagnostics at the press on tick 2244.

The six-entry build reached Character Select with a rendered 3D preview for Phoebe in `port/work/clean/offmn-table-replay/checkpoint.png`. The preview shows geometry and texture defects. The run did not reach the scheduled press at tick 2244 before its wall-clock timeout. The last five timing samples reported about six distinct frames and six guest VSync ticks per second. The next replay moves confirmation earlier in guest time and preserves the same save and startup input prefix.

The earlier confirmation in `port/work/clean/character-preview-confirm` passed both checks at tick 1950. OFFMN called the state callback at `0x00576fa0` with state 3 and returned to its caller. The guest accepted input through tick 2058, then delivered no distinct frames in the final eight one-second samples while the host continued to present at about 120 Hz. The final capture showed the magenta fallback and no course entry was verified. This establishes that the next failure occurs after character confirmation.
