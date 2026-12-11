# Testing strategy

This project's testing pyramid is unusual: there is no application logic to unit-test in the normal sense — the "business logic" is a byte-for-byte reconstruction of someone else's compiled program. The pyramid here is:

```
        /  Full-game replay (smoke_native.py)  \    Few, slow, the only thing that has ever
       /   Trace-driven integration (gs_replay, \    actually caught a real gameplay bug
      /    vu_replay, gs_gpu_probe)              \   Some, medium speed, deterministic
     /     Unit tests (ps2xTest, ps2xIOP)         \  Many, fast, catch regressions in the
    /______________________________________________\  CPU/VU/GS/IOP primitives
```

Each tier is reviewed below: what it covers today, its test type, a coverage target, one concrete example test, and the gap that tier leaves open.

## 1. Translation & analysis tools (`ps2xRecomp`, `ps2xAnalyzer`, and the Python staging scripts)

**What to test:** that the static recompiler turns every R5900/COP0/COP1/COP2 instruction class into correct C++, that the ELF/overlay analyzer draws correct code/data boundaries, and that the Python staging scripts (`stage_recompiled.py`, `recover_overlay_gaps.py`, `recover_menu_gaps.py`, `upgrade_signed_branches.py`, `apply_display_patches.py`, `fix_fpu_sqrt.py`, `merge_vu1_blocks.py`) transform generated source correctly.

**Test type:** Unit (C++: `code_generator_tests.cpp`, `elf_analyzer_tests.cpp`, `r5900_decoder_tests.cpp`, `ps2_recompiler_tests.cpp`, `test_function_table.cpp`) plus one fixture-driven Python regression (`tools/test_recompile_ranges.py`).

**Coverage target:** every opcode class the decoder recognizes has at least one encode/decode unit test; every documented recompiler hazard (embedded data inside a branch's fallthrough, signed-branch rewriting, VU0 CMSAR0 vs. VI register semantics) has a fixture test that reproduces the exact shape of guest code that triggered it historically.

**Example test:** `test_recompile_ranges.py`'s `fixture()` builds a minimal ELF where a branch skips over four bytes of embedded data, recompiles it both as mapped and unmapped, and asserts the recompiler didn't try to disassemble the data as an instruction.

**Gap:** this tier has exactly **one** fixture test for the entire Python staging pipeline (19 scripts). `recover_overlay_gaps.py`'s rename regression (it imported a function `stage_recompiled.py` no longer exported, caught only because a human code review happened to read both files) would not have been caught by anything in this tier — there is no test that even imports every tool module to catch an `ImportError`. The VU0 CMSAR0 fix in `stage_recompiled.py` (`patch_vu0_semantics`) likewise has no fixture test pinning the regex against the exact code shape it's meant to match.

## 2. CPU/runtime core (`ps2xRuntime` EE: scheduler, kernel syscalls, interrupts, memory, SIF)

**What to test:** EE kernel syscall semantics (thread create/delete, semaphores, DMA), the scheduler's event ordering (VBlank timing, timer interrupts), SIF DMA/RPC framing, and guest memory access edge cases.

**Test type:** Unit (`ps2_runtime_kernel_tests.cpp`, `ps2_runtime_interrupt_tests.cpp`, `ps2_runtime_io_tests.cpp`, `ps2_runtime_expansion_tests.cpp`, `ps2_sif_dma_tests.cpp`, `ps2_sif_rpc_tests.cpp`, `ps2_memory_tests.cpp`, `ps2_float_semantics_tests.cpp`, `pad_input_tests.cpp`).

**Coverage target:** every guest-visible syscall the recompiled game actually calls has a unit test for its success path, its documented error path, and (where the guest checks a specific return value, as `DeleteThread` does) the exact value the guest compares against.

**Example test (already present, and the right shape):** the `DeleteThread` fix — `BUILD.md` records that the syscall now returns the worker ID on success instead of `KE_OK`, and that "a regression covers the guest return, removal of the dormant thread, and the error on repeating the deletion." That's a unit test written *because* a full-game replay hit the bug, converted into something that runs in milliseconds forever after.

**Gap:** that `DeleteThread` bug, the SYSTEM memory-card read-callback registration gap, and the OFFMN missing-dispatch-target bugs were **all** first found by a multi-minute full-game replay (`smoke_native.py`), not by any unit test — because nothing in this tier runs the EE kernel against a corpus of real guest call sequences, only against hand-written scenarios. There's no fuzz or replay-derived regression corpus feeding this tier.

## 3. VU0/VU1 (vector units — the current performance bottleneck per `PERFORMANCE.md`)

**What to test:** interpreter opcode correctness, AOT-translated block correctness against the interpreter, and throughput.

**Test type:** Unit (`ps2_vu_tests.cpp`, `ps2_vu1_tests.cpp`) for opcode correctness; a dedicated integration tool (`native/vu_replay.cpp`) that replays a captured real-game VU0/VU1 code/data/launch snapshot and prints a state fingerprint plus iterations-per-second; a live cross-check (`HOTSHOTS_VU_AOT=check`) that compares every AOT-translated block's result against the interpreter during an actual replay.

**Coverage target:** every VU microprogram image observed during a full-game replay has run at least once under `HOTSHOTS_VU_AOT=check` with zero mismatches before its translation ships; every captured `vu_replay` fixture has a recorded golden digest that a change must still produce.

**Example test:** `vu_replay.cpp` hashes `vf`, `vi`, `acc`, `q`, `p`, `i`, the flag registers, and the post-execution VU1 data segment into one FNV-1a digest after the first run, then re-runs the same captured input for the requested iteration count to measure throughput. Pass an optional golden file as the third argument; the tool reads `<capture-name> <iterations> <digest>` entries, requires the fixed iteration count to match, and exits nonzero on a digest mismatch. `native/vu_replay_golden.txt` records all 16 launches from the post-swing `vu1` capture set at 2,000 iterations.

**Gap:** the digest assertion now exists, but the capture fixture is local-only: `port/work/clean/fps-vu1-bench/capture` is ignored because it contains disc-derived VU state, so a clean checkout must re-capture a run before the golden check can execute. The 16-entry manifest covers the recorded post-swing set but not every microprogram image a later mode may use, and the `HOTSHOTS_VU_AOT=check` cross-check still runs only during a manual replay rather than in `ps2x_tests`. The target remains `EXCLUDE_FROM_ALL`; `native/BUILD.md` gives the explicit golden-check command.

## 4. GS (graphics synthesizer) renderer

**What to test:** GS register/primitive-decode correctness at the unit level; actual rendered-pixel correctness (blending, alpha test, point/sprite coverage, native texture upload/sampling) at the integration level; and FIFO-readback parity between the custom backend and a reference PCSX2 GS backend.

**Test type:** Unit (`ps2_gs_tests.cpp`); pixel-level integration with real assertions (`native/gs_gpu_probe.cpp`, which already does `require(channel(...) > 240 ...)` style checks against known coordinates); trace-driven differential integration (`native/gs_replay.cpp`, which replays a captured GIF/field/FIFO trace against either the custom backend or a live PCSX2 reference and reports mismatch counts).

**Coverage target:** every primitive type and blend mode exercised by the real game's recorded traces has a `gs_gpu_probe`-style pixel assertion; every GS trace captured from a real gameplay session passes `gs_replay` with zero FIFO mismatches against the reference backend.

**Example test:** `gs_gpu_probe.cpp` clears to a known color, draws an opaque red sprite, draws a textured green sprite from an uploaded 2×2 image, draws a single point, then asserts exact pixel values at five specific scaled coordinates and the exact output buffer size (1920×1080×4 bytes) — real assertions, not just "it ran."

**Gap:** `hotshots_gs_replay` and `hotshots_gs_gpu_probe` are built as `EXCLUDE_FROM_ALL` targets and run by hand; `BUILD.md`'s "Configure and build the runtime tests" command (the one labeled as *the* test build) never builds or runs them. They behave like regression tests but aren't treated as part of "run the test suite" — nothing stops a change from shipping without anyone having run them.

## 5. IOP (I/O processor — memory cards, modules)

**What to test:** IOP emulator correctness, module import/version compatibility, and memory-card RPC completion semantics.

**Test type:** Unit/CTest suites (`iop_emulator_tests.cpp`, `iop_import_tests.cpp`, `iop_import_version_tests.cpp`, `iop_compatibility_tests.cpp`), run via `ctest` per `BUILD.md`.

**Coverage target:** every memory-card RPC code path the real game uses (open, read, write, format) has a unit test, including the completion-flag bit pattern the guest actually checks.

**Example test:** the four CTest suites already cover import/version/compatibility at the module level.

**Gap:** same pattern as tier 2 — the actual memory-card read-callback dispatch gap (`0x00231e90` missing from the SYSTEM dispatch table) was found by a full replay with `HOTSHOTS_TRACE_MC_RPC`/`HOTSHOTS_TRACE_IOP_MEMCARD` enabled, not by any of the four IOP suites, because none of them run against the real recompiled SYSTEM/OFFMN dispatch tables — only against hand-constructed IOP scenarios.

## 6. Full-game replay (`tools/smoke_native.py` and the `port/work/clean/*` sessions it drives)

**What to test:** that a real staged build of the game, given a real or scripted input sequence, reaches a specific, named checkpoint (boot → intro → title → character select → tee → shot → penalty → re-tee, per `ROADMAP.md`) without hitting a missing dispatch target or an unhandled guest branch.

**Test type:** End-to-end/system. `smoke_native.py` boots the real executable with `--input-script`/`--input-ticks` for deterministic input, `--stop-on-missing-target` to fail fast on an unresolved guest branch, `--require-no-input-script` to prove a path runs with no scripted input at all, and writes a JSON receipt with executable/disc hashes, timeout outcome, and (optionally) a screenshot or RDRAM dump.

**Coverage target:** every checkpoint `ROADMAP.md` claims as "demonstrated" has one checked-in, named replay (input script + expected receipt fields) that can be re-run and diffed against its last-known-good receipt, not just a one-off `port/work/clean/<name>` directory from the session that first found it.

**Example test:** the tick-based replay in `port/work/clean/character-tick-baseline`/`character-tick-replay` matched 13 original press events exactly by VSync tick, game frame, and active-low button mask, and both runs independently stopped at Character Select with movies skipped — a deterministic, repeatable replay with a specific pass condition.

**Gap:** this tier has done almost all of the real bug-finding in this project's history (the syscall return value, the memory-card callback, both OFFMN dispatch gaps, the movie VIF1 tag-count guard), but none of it is a **regression** suite — each replay is a one-off investigation whose receipt a human reads once. There's no script that re-runs "reach the Tournament tee and take a scripted shot" and fails if it no longer does, so a future change to the runtime or the staged translation could silently break a checkpoint that was already working.

## 7. Staging reproducibility (build-input determinism)

**What to test:** that running `stage_recompiled.py` twice from the same decompiled/recovered inputs produces byte-identical generated C++.

**Test type:** Integration (hash comparison across two independent staging runs).

**Coverage target:** zero file differences (not "zero after normalizing line endings") between two staging runs of the same inputs.

**Example test:** none exists yet, but the need is already documented — `BUILD.md` records that an independent regeneration produced all 9,789 of the same file paths, but `hotshots_dispatch.cpp` had a different SHA-256 and one SYSTEM header had its declarations in a different order, after line-ending normalization.

**Gap:** this is a known, named gap (also ROADMAP item 6 and ADR-001 action item 5) with no test at all yet — it's the one tier in this review that's missing its first test, not just missing more of them.

## 8. Performance regression

**What to test:** that a change doesn't quietly regress guest frame rate on a fixed, matched replay.

**Test type:** Would be integration-level if automated; today it's entirely manual.

**Coverage target:** every change `PERFORMANCE.md`/`BUILD.md` discusses is compared against a fixed baseline replay (same executable class, same tee, same GS scale) with distinct-frames-per-second and guest-VSyncs-per-second recorded — this discipline already exists as a human practice.

**Example test:** the VIF1 upload-cache change is credited with raising the matched tee replay from roughly 10.4–11 FPS to 11.33 FPS, measured on identical replay setups per `BUILD.md`'s "Measure gameplay frame rate" procedure.

**Gap:** the comparison is done by a person reading two numbers after each experiment; there's no automated threshold ("fail if distinct-FPS on the baseline replay drops by more than N% from the last recorded number") and no single source of truth for "the last known-good FPS number," so regressions can only be caught by someone remembering to run the procedure and compare by hand.

## Priority order for closing gaps

Tier 3's golden-digest gap is closed for the 16 captured post-swing launches (`native/vu_replay_golden.txt`), but the capture remains local-only and the `HOTSHOTS_VU_AOT=check` live comparison is still manual. The highest-value remaining gap is tier 6 (turn at least the Tournament-tee-and-shot checkpoint into a real regression replay, since that's the checkpoint most at risk from VU1 changes). Tier 7 (staging reproducibility) is next because `ADR-001` also flags it as blocking any future parallel work. Tiers 1, 2, 5, and 8 are real but lower urgency given the project's current focus.
