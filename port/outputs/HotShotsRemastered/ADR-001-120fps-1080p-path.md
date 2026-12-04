# ADR-001: Workflow to a native 1920×1080, 120 FPS Hot Shots Golf Fore! executable

**Status:** Proposed
**Date:** 2026-12-04
**Deciders:** Project owner

## Amendment (2026-12-04, during game-completion design)

The original research for this ADR missed that `native/PERFORMANCE.md` already documents a third, working option for VU1 execution beyond "extend AOT coverage" and "the batching/threading experiments already reverted": an experimental `microVU` backend (`HOTSHOTS_VU1_BACKEND=microvu`), linking PCSX2's own VU1 implementation as `kzvu.lib`. A single matched comparison showed it roughly doubling the tee replay's guest frame rate (~26 FPS vs. ~14–15 FPS for the AOT-only path at the time) — far larger than any AOT coverage increment measured so far.

This ADR's Option B rejected borrowing PCSX2 code specifically because redistributing an unlicensed binary to other people is a problem; this project is a personal challenge with no distribution, so that objection doesn't hold for a *VU1* backend the way it does for replacing the whole GS renderer. **Decision, amended:** `microVU`/`kzvu` is allowed as the production VU1 backend if it continues to outperform AOT coverage once measured across every completed gameplay mode (not just the one scene benchmarked so far) — see the game-completion design doc's M7 for the acceptance bar. AOT coverage extension stays the fallback for whatever microVU doesn't cover or can't be correctness-verified against the interpreter for a given mode. The rest of this ADR (native GS backend, live DX11/DX12 as oracle only, gameplay-then-perf sequencing) is unchanged.

## Context

The project statically recompiles the PS2 EE (R5900) code for all eight guest binaries (`SCUS_974.01`, `NTGUI2.ELF`, and the `SYSTEM`/`GAME`/`MENU`/`MOVIE`/`OFFMN`/`ONMN` overlays) to C++ via a Ghidra-decompile → seed/recover-gaps → `stage_recompiled.py` pipeline, then builds that output against a patched PS2Recomp runtime (`native/engine.patch`, `native/port.cmake`). Two parts of that runtime are not yet where the 1080p/120 FPS goal needs them:

- **Gameplay coverage is incomplete.** `ROADMAP.md` records the first Tournament tee, a scripted shot, an out-of-bounds penalty, and re-tee as demonstrated, plus a completed intro movie. Course entry through hole completion and the scorecard, save/load, and movie transitions beyond the intro are still unverified (`ROADMAP.md` items 1 and 4; `PINCH-HIT.md`'s menu/coupon/live-control sections list several specific unresolved branches).
- **Guest frame rate is far below target.** `native/PERFORMANCE.md` records matched Tournament-tee replays between roughly 9 and 14 distinct guest frames/VSyncs per second at GS scale 1 — against an NTSC-original target of ~60 and a stated goal of 120 distinct rendered frames per second (`ROADMAP.md` item 5). A late pre-cache profile attributed roughly 1.1–1.2 s of a 1.9–2.3 s sampled window to VU1 start/continuation, mostly in interpreted "fallback" pairs at PCs the ahead-of-time (AOT) translator hasn't covered yet; the GS worker's chunk execution was the next-largest cost. Several targeted experiments (VU range-hash, MADD/MSUB fast-path, naive VU1 batching) were tried and reverted for showing no matched-replay improvement; only the VIF1 upload cache (reusing cached VU1 code/decoder for identical MPG uploads) stuck.

Two renderer paths already exist in the codebase and the "workflow" decision has to pick which one is the production target:

- **`GSThreadedBackend`** — a self-contained OpenGL rasterizer that emulates PS2 GS semantics (blending, alpha test, point/sprite primitives, native texture upload) on its own worker thread, scaled by `PS2X_GS_HW_SCALE`. This is the current default and the only path exercised by `ps2x_tests`, `gs_gpu_probe`, and the gameplay replays in `PERFORMANCE.md`/`BUILD.md`.
- **The live DX11/DX12 bridge** (`native/dx11_live.cpp`, gated by `HOTSHOTS_DX11_LIVE`/`HOTSHOTS_DX11_ONLY`) — routes GIF/FIFO/vsync traffic into an actual PCSX2 GS plugin (`pcsx2gs.dll`, patched by `native/pcsx2gs-accurate-alpha.patch` to support DX11 and, via `HOTSHOTS_GS_REPLAY_DX12`, DX12) running as a second renderer for A/B comparison. It requires an external DLL and resource tree that the repository does not ship, and today it is used only through `hotshots_gs_replay`/`gs_gpu_probe`, never as the game's own renderer.

This ADR decides the end-to-end strategy — not just a single optimization — for closing both gaps and reaching a shippable 1920×1080, 120 FPS native executable.

## Decision

Continue the current trajectory (**Option A** below) rather than switching the production renderer or parallelizing gameplay and performance work as independent branches: keep `GSThreadedBackend` as the one production GS backend, close the VU1 gap by extending AOT translation coverage guided by the fallback-PC profiling method `PERFORMANCE.md` already prescribes, keep the live DX11/DX12 bridge as a correctness oracle only, and sequence gameplay-coverage milestones and performance milestones in the order `ROADMAP.md` already lists, raising `PS2X_GS_HW_SCALE` toward 1080p only once guest frame time has headroom for it.

## Options Considered

### Option A: Stay on the native GS backend; close the VU1 gap incrementally; sequence gameplay-then-perf per milestone

| Dimension | Assessment |
|-----------|------------|
| Complexity | Medium — extends tooling (`HOTSHOTS_VU_FALLBACK_DIR`, the AOT emitter) that already exists and is already measured. |
| Cost | Low incremental cost per milestone; no new external dependency. |
| Scalability | Scales with translation coverage; each covered VU image is a one-time, regression-tested win (`HOTSHOTS_VU_AOT=check` against the interpreter). |
| Team familiarity | High — this is the method `PERFORMANCE.md` and the last five `BUILD.md` checkpoints already use. |

**Pros:** No new runtime dependency to ship or maintain; every change so far has a regression harness (`ps2x_tests`, the VU replay tool, the AOT `check` comparison) so correctness risk stays low; the GS backend already passes the point/sprite/texture correctness checks in `gs_gpu_probe`.
**Cons:** Throughput gains are incremental and some tried optimizations (range-hash, product-flag path, naive batching) didn't pay off, so there's no guarantee coverage extension alone reaches 120 FPS; gameplay-coverage work (course/hole/scorecard) and perf work compete for the same limited investigation time if sequenced strictly.

### Option B: Make the live DX11/DX12 bridge the production renderer

| Dimension | Assessment |
|-----------|------------|
| Complexity | High — `dx11_live.cpp` today is a side-channel bridge (one `Session`, debug-oriented FIFO/log handling), not a renderer the rest of the runtime is built to depend on; it also needs an external `pcsx2gs.dll` and resource tree the project doesn't currently ship or license for redistribution. |
| Cost | Higher — inherits PCSX2's own GS correctness quirks and licensing instead of the project's own, already-passing test suite. |
| Scalability | Likely reaches 1080p/120 FPS fastest on the GS side alone, since it reuses a mature, already hardware-accelerated upscaling renderer. |
| Team familiarity | Low on the production path — it has only ever been exercised as an offline comparison tool (`gs_replay`, `gs_gpu_probe`), never as the live game renderer. |

**Pros:** Likely the fastest route to GS-side 1080p/120 FPS, since PCSX2's GS plugin is already built for exactly that; removes the need to keep extending the custom OpenGL rasterizer's primitive/texture coverage by hand.
**Cons:** Adds an external, separately-licensed binary dependency to what is otherwise a from-source build; does nothing for the VU1/EE bottleneck that `PERFORMANCE.md` identifies as the larger measured cost; would require re-verifying every GS correctness fact the project has already pinned down (point coverage, alpha test, native texture upload) against a different backend.

### Option C: Split gameplay-coverage and performance work into independent, parallel workstreams

| Dimension | Assessment |
|-----------|------------|
| Complexity | Medium — no new technical dependency, but adds coordination overhead between two lines of work that both touch `ps2xRuntime` and the staged translations. |
| Cost | Higher in review/merge overhead; lower in wall-clock time if both lines progress independently. |
| Scalability | Works only as long as the two lines don't need the same staged-translation snapshot at once — `BUILD.md` already records staging-snapshot mismatches (differing `hotshots_dispatch.cpp` hashes, a reordered SYSTEM header) between the workbench and a from-scratch regeneration. |
| Team familiarity | Medium — the project already uses many short-lived, hypothesis-named local branches (`port/work/clean/fps-*`, `course-*`), so the working style already resembles this. |

**Pros:** Shortest wall-clock path to "feature-complete and fast," since neither line blocks on the other.
**Cons:** The project is effectively a single investigator working from one staged-translation snapshot at a time; `BUILD.md` already shows that two independently-staged snapshots of the same sources can disagree (line-ending and declaration-order differences), so running gameplay and perf work on diverging snapshots risks exactly the kind of non-reproducible comparison `PERFORMANCE.md`'s own matched-replay methodology is designed to avoid.

## Trade-off Analysis

The real fork is between **Option A** (keep investing in the renderer and VU execution model the project already built, tests, and understands) and **Option B** (borrow a renderer that's already fast at the cost of a new, unverified, externally-licensed dependency and zero progress on the VU1 bottleneck, which every profile so far says is the bigger cost). Since `PERFORMANCE.md`'s own measurements put VU1 ahead of GS-worker time as the dominant cost, Option B spends effort on the smaller half of the problem. Option C would shorten wall-clock time only if the project could safely hold two staged-translation snapshots in flight at once; the project's own build log shows that assumption doesn't currently hold, so Option C's main advantage isn't available yet without first fixing staging reproducibility — which is already ROADMAP item 6.

## Consequences

- Becomes easier: every future performance change keeps the same regression harness (`ps2x_tests`, `gs_gpu_probe`, the VU replay/AOT-check tools), so correctness risk stays bounded as coverage grows.
- Becomes harder: there is no fallback if AOT coverage extension alone can't close the gap to 120 FPS; a second architectural decision (e.g., revisiting VU1 threading, which the project already tried once and reverted) may be needed later and should be re-evaluated with its own ADR once coverage-driven gains are measured, not assumed.
- Needs revisiting: whether to pursue VU1/GS batching (Option A's internal sub-choice, already attempted and reverted in `fps-vif1-bulk-unpack*` and `fps-vu1-batch`) once interpreter fallback is no longer the dominant cost — reprofile before trying again, per `PERFORMANCE.md`'s own instruction.
- Needs revisiting: staging reproducibility (ROADMAP item 6) should move earlier, not last, since Option C's parallel-workstream advantage — and general confidence that a from-scratch build matches the workbench's measured checkpoints — depends on it.

## Action Items

1. [ ] Reprofile a current Tournament-tee replay with `HOTSHOTS_VU_FALLBACK_DIR` to get a current ranked list of uncovered VU0/VU1 fallback PCs (methodology already defined in `native/PERFORMANCE.md`, "Fallback classification").
2. [ ] Extend AOT translation coverage to the highest-ranked uncovered PCs; verify each extension with `HOTSHOTS_VU_AOT=check` against the interpreter before measuring throughput.
3. [ ] Re-run a matched tee replay after each coverage extension and record distinct-frames/guest-VSyncs per second against the same baseline, per `BUILD.md`'s "Measure gameplay frame rate" procedure.
4. [ ] In parallel, continue the trace-driven gameplay-coverage work from `PINCH-HIT.md`'s open items (coupon confirmation/inventory write, the live opponent control-flag identity, the `+0x114` producer) toward course entry → hole completion → scorecard (ROADMAP items 1 and 4).
5. [ ] Fix staging reproducibility (ROADMAP item 6) before relying on parallel workstreams: resolve the `hotshots_dispatch.cpp` hash/SYSTEM-header-order mismatch `BUILD.md` records between the workbench snapshot and a from-scratch `stage_recompiled.py` regeneration.
6. [ ] Only after a coverage-driven profile shows VU1/GS-worker time within reach of the 8.33 ms/frame (120 FPS) budget, raise `PS2X_GS_HW_SCALE` toward the multiplier needed for 1920×1080 and re-verify the point/texture/alpha-test correctness checks in `gs_gpu_probe` at that scale.
7. [ ] Treat the live DX11/DX12 bridge (Option B) as closed for now; keep it only as the GS correctness oracle `gs_replay`/`gs_gpu_probe` already use, and revisit it in a new ADR only if coverage-driven VU1 work plus GS-worker tuning together fail to approach 120 FPS.
8. [ ] (Amendment) Once every mode in the game-completion design is functionally complete, re-measure `microVU`/`kzvu` against the then-current AOT-coverage baseline across all of them, with matched runs on the same executable hash — not just the single tee comparison already recorded — before deciding it as the permanent production VU1 backend.
