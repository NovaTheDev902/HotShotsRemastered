# Game Completion Design

## Intent and why

This is a personal challenge: finish the native Windows recompilation of *Hot Shots Golf Fore!* (NTSC SCUS-97401) so every mode on the disc works, at full original speed and beyond (1920×1080, 120 distinct rendered frames per second), with no gameplay feature missing or added relative to the original. It is not headed toward public release or distribution — no stranger needs to be able to build it, so nothing here is about packaging, installers, or onboarding docs.

This design covers **game completion** only. A separate, smaller effort — **project cleanup** (auditing what's tracked vs. local-only, documenting the 29 tool scripts, mapping decompiled overlays to rebuilt output, and a sourced TODO list) — already has a draft plan from an earlier session. See "Relationship to project cleanup" below for how the two connect.

## Goals

- Every mode the disc exposes is reachable from the title screen and playable start to finish, matching the original's behavior (shot meter timing, ball travel, camera, penalties, scoring). "Playable" means one human controller plus CPU/AI opponents filling any other slots a mode has (e.g. VS Mode) — local multiplayer with multiple real human players/controllers and any split-screen rendering it would need are explicitly out of scope (decided during design).
- Full save/load: every memory-card slot, profile creation, and persistence of in-progress and completed rounds.
- Every movie plays to completion with correct image and audio.
- Every mode runs with correct audio (music and sound effects), not just a silent or placeholder track.
- Internal rendering at 1920×1080 and 120 distinct guest-rendered frames per second, in every mode — not just the one scene (the Tournament tee) the project has measured so far — while preserving the original's gameplay timing.
- The project keeps its existing regression harnesses green throughout (`ps2x_tests`, the four IOP suites), and gains the two tests `TESTING.md` already flagged as highest-value: a golden-digest assertion for `vu_replay`, and at least one checked-in, repeatable full-game regression replay per completed mode.

## Non-goals

- No feature the original disc doesn't have: no netplay, no mod support, no UI additions beyond what's already there.
- No platforms beyond the current Windows x64 / Visual Studio toolchain.
- No packaging, installer, or stranger-facing build documentation — the existing "build from your own disc" model and `.gitignore` discipline (no copyrighted assets committed) stay exactly as they are.

## Anti-goals

Ways this could look finished but actually be a failure:

- A mode that "runs" but drifts from the original's timing or scoring without anyone noticing, because nothing re-verifies it after later changes. (This is why every mode milestone below ends in a checked-in regression replay, not just a one-off session log.)
- Performance work that fixes the one scene already measured (the Tournament tee) and leaves every other mode's VU microcode uncovered and slow, because coverage work happened once, globally, instead of per mode.
- Declaring a mode "done" from a single successful replay that was never re-run, when the project's own history (`BUILD.md`) shows staging the same inputs twice can produce different output.

## Constraints

- Stay on the architecture `ADR-001` already decided: the native `GSThreadedBackend` is the production renderer; the live DX11/DX12 bridge (`dx11_live.cpp`) stays a correctness oracle only, never the shipped renderer.
- Close VU1 performance gaps by extending AOT translation coverage (profiling-guided, per `PERFORMANCE.md`'s method), not by re-attempting the batching/threading approaches already tried and reverted (`fps-vu1-batch`, `fps-vif1-bulk-unpack*`), unless a future re-profile under this plan's broader workload specifically justifies revisiting that.
- No copyrighted disc-derived asset (the ISO, extracted files, raw overlay binaries, bulk decompiled `.c` output) is ever committed; this is already enforced by `.gitignore` and must stay true as new overlays/modes get investigated.
- Every existing passing test stays passing; a change that breaks `ps2x_tests` or an IOP suite is a regression, not a trade-off to accept.
- "Matching the original's behavior" (my call, since no reference-capture process is documented): verify deterministic state exactly — scoring math, penalty rules, RNG-driven hole/course generation, and any other value readable from guest memory — by comparing captured values against the known-correct byte, the way `PINCH-HIT.md`'s existing investigations already do. Treat shot-feel/camera/timing as best-effort against `ROADMAP.md`'s qualitative description unless real hardware or reference footage becomes available later, in which case tighten this.

## Approaches Considered

1. **Mode-by-mode, performance interleaved (chosen).** Finish one mode completely — including its performance and audio — before starting the next, beginning with Tournament since it's furthest along. Extend VU1 AOT coverage opportunistically whenever a mode's profile shows a gap, rather than as a separate phase. Matches the trace-driven investigation method that has found every real bug in this project so far (`PINCH-HIT.md`), and produces a concretely finished mode at each step rather than a long stretch of partial progress.
2. **Performance-first, globally.** Push VU1 coverage and GS scale to 120fps/1080p against the Tournament tee alone, then sweep every mode for functional completeness afterward. Rejected: risks optimizing for one scene's VU microcode and re-doing coverage work per mode anyway, just relabeled as a second phase.
3. **Breadth-first wiring, depth later.** Push through every mode at low fidelity first (just resolving dispatch tables and callbacks, the cheapest class of bug per `BUILD.md`), deferring correctness and performance until everything boots. Rejected: leaves nothing actually finished for a long stretch, which doesn't suit a personal challenge meant to show progress.

## The plan (decided)

Milestones, in order. Each ends with a checked-in, repeatable replay (an `--input-script`/`--input-ticks` schedule under version control, not a one-off `port/work/clean/<name>` session) that reaches or completes the milestone, plus any new unit/integration test the investigation turns up — closing `TESTING.md`'s tier-6 gap one mode at a time instead of all at once.

- **M0 — Catalogue every mode.** The project has never enumerated the disc's full menu tree. Walk it from the title screen (via SYSTEM `0x22E380`'s overlay-select field and its siblings) and produce a concrete list of every mode and menu flow that exists, so "every mode" stops being assumed and starts being a checklist. This replaces guessing at a mode list now.
- **M1 — Character/course/equipment select and the shop/coupon flow.** `PINCH-HIT.md` already has an open investigation here (the coupon confirmation action, the inventory write, the `MENU 0x51BEA8` link). These flows feed into every other mode, so they're finished before the modes that depend on them.
- **M2 — Tournament mode, full round.** Extend the existing tee/shot/penalty/re-tee work through hole completion, multi-hole progression, the scorecard, and a full round's save.
- **M3 — VS Mode / duel.** `PINCH-HIT.md` already distinguishes this from Tournament; investigate and complete it using the same trace-driven method.
- **M4 — Every other mode M0 finds** (e.g., Training/Practice or Options persistence, if the catalogue turns them up). One sub-milestone per mode found.
- **M5 — Audio**, across every mode completed so far: music and sound effects, not just correct video.
- **M6 — Movies beyond the intro.** Re-confirm current status at execution time (`BUILD.md`'s history shows both a VDEC blocker and later RAW8/VIF1 progress; which is current needs re-checking, not assuming).
- **M7 — Performance sweep.** Once every mode above is functionally complete, reprofile each with `HOTSHOTS_VU_FALLBACK_DIR` and close remaining coverage gaps mode by mode; raise `PS2X_GS_HW_SCALE` toward 1920×1080 only once a mode's frame time has headroom, per `ADR-001` (amended — see below). "120 distinct guest-rendered frames per second" in the Goals section means `PERFORMANCE.md`'s own already-scoped architecture, not a literal 120 Hz guest simulation: render 120 Hz independently of the ~60 Hz guest simulation by interpolating between consecutive guest-tick states (course, golfer, camera, ball), RT64-style, resetting interpolation history across cuts/teleports, while HUD values and controller sampling stay tied to guest updates. M7 includes building this interpolation/presentation layer, not just VU1 coverage and scale. Treat any throughput claim as evidence only after at least 3 matched runs on the same executable hash — the project's own history (`BUILD.md`, `PERFORMANCE.md`) shows single-run differences under a few percent are noise, not a real gain.
  - **VU1 backend (decided during design):** `ADR-001` is amended to allow the experimental `microVU`/`kzvu` backend (`HOTSHOTS_VU1_BACKEND=microvu`) as the production VU1 execution path if it continues to outperform AOT coverage once measured across all completed modes — not just the one scene already benchmarked. ADR-001's objection to external dependencies was about redistributing an unlicensed binary to strangers; since this project isn't distributed, that objection doesn't apply. Still extend AOT coverage for whatever microVU doesn't cover or where its correctness isn't verified against the interpreter for a given mode's VU images.
- **M8 — Golden-digest `vu_replay` test.** Independent of the mode milestones and can land anytime: give `vu_replay.cpp` a recorded golden digest to assert against, closing `TESTING.md`'s highest-priority gap so every coverage change above is checked automatically instead of by eyeballing a hex string.

## What's left to the builder

Every specific address, callback, dispatch table entry, and bug is undiscovered until investigated — exactly how this project has always worked. This design fixes the *order* and the *acceptance bar* (a checked-in, repeatable replay per milestone), not the technical content of any milestone. Each milestone, when it's actually planned (via `superpowers:writing-plans`), will be its own plan, since the specific files, addresses, and tests cannot be known before the investigation happens.

## Relationship to project cleanup

The cleanup plan's first three tasks (tracked-file audit, tool reference, overlay-to-rebuilt-output map) are independent of this plan and can run anytime. Its last task — the sourced `TODO.md` — should run *after* this design (or, better, after it's turned into a plan), so the TODO list reflects these milestones instead of needing an immediate rewrite.
