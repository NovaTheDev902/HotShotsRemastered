# Subagent dispatch board — game completion

Every part from `2026-12-04-game-completion-design.md` is listed here. A part is only
"done" when its acceptance check is recorded, not when an agent reports effort. M2 is
the current milestone but its live probes are paused (see the note below); M3–M7 need
their own plans after M2 closes. M0/M1 live
residuals are queued behind M2's game-heavy probes so two replays do not contend for
the same machine.

> **2026-12-07 RE wave:** M2 live probes are paused. The 19-domain static inventory is
> under `docs/superpowers/re/`; no existing capture is Tournament mode 6 (see
> `docs/superpowers/re/09-tournament/M2-NOTE.md`). Resume M2 only after the gap
> register's P0 content items are reviewed.

## Ownership rules

- One owner per file. Siblings must not edit another owner's files; report a needed
  change in the agent's own notes instead.
- No `git commit`, `git checkout`, reset, or branch changes. Leave the working tree
  for the coordinator to review.
- No deletion or in-place rebuild of shared `port/work/clean/build-*` trees. New
  scratch/build directories only.
- No copyrighted disc asset is added to the repository.
- Game-heavy work is serialized: only the M2 input probe owns the executable at a
  time. Compile-only work may run alongside it.

## M2 — Tournament full round (paused)

| Part | Owner | Depends on | Acceptance |
|---|---|---|---|
| M2.1 Reproduce one-shot baseline; save receipt | M2-Input (retry) | — | Receipt matches the proven `fps-cmsar` screenshot/HUD and hashes |
| M2.2 Trace stroke phase (`0x55DF50` / `+0x1CD`) | M2-Baseline | M2.1 evidence | Finding matches `FUN_00560C70` call sites; plan boxes checked |
| M2.3 Shot-2 input gate (the current blocker) | M2-Input (retry) | — | A dump at the human armed state explains the gate; the adapter fix and regression test pass, or the exact blocker is named |
| M2.4 Hole 1 completion / putting | M2-Hole1 | M2.3 | Screenshot shows hole-complete/scorecard transition; receipt checked in |
| M2.5 Hole 2 / scorecard / round save | M2-Hole2 | M2.4 | Screenshot of hole 2 or scorecard; save reflects progress; receipt checked in |

M2.3 is the critical path. M2.4 and M2.5 must not be dispatched until the previous
part's screenshot/receipt is confirmed; extending a long blind schedule is forbidden
by the M2 plan's Review Focus.

**2026-12-07 status:** M2.1 is open. The cancelled probe reaches the tee
(`tourcshot2`/`tourdown`: 1st Stroke, PAR4 404y, 1W, meter 100%) but no shot press
started the meter; Cross shows "Camera Reset" in that state, and the all-Down shot
clusters also stayed at 1st Stroke. M2.2's static finding is merged into
`PINCH-HIT.md`; its live `+0x1CD` value is still uncaptured. The M2-Input retry owns
M2.1 and M2.3; M2.4/M2.5 remain gated.

## Independent parts (can run alongside M2)

| Part | Owner | Acceptance |
|---|---|---|
| M8 Golden-digest `vu_replay` assertion | M8-VU | A recorded digest is asserted; a deliberate mismatch fails; test command and exit status recorded |
| Build/test gate for the uncommitted pad fix | Build-Tests | Existing suites and `test_pad_packet_order.py` pass, or exact blockers are reported; no shared build tree is rebuilt in place |

## Later milestones (queued; not dispatched in this wave)

| Part | Status | Entry condition |
|---|---|---|
| M0 Catalogue every mode | Mostly complete; live menu-sweep residual open | M2 game probes idle |
| M1 Character/course/equipment/shop | Confirmation checkpoint proven; shop/coupon live flow open | M2 game probes idle |
| M3 VS Mode / duel | Not planned | M2 complete |
| M4 Every other mode M0 found | Not planned | M3 complete |
| M5 Audio (music and SFX) | Not started | M2–M4 complete |
| M6 Movies beyond the intro | Not started | M5 complete |
| M7 Performance sweep / 1080p120 interpolation | Not started | M2–M6 complete |

## Verification and audit

The coordinator reviews every agent report, checks the touched files, runs the
named acceptance command, and only then marks a part done. After the wave, run the
freebuff auditor; fix findings that affect the accepted parts and re-audit.
