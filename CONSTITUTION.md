# m2-tournament-full-round — Constitution

> The non-negotiable rules. Every RFC, spec and pull request is checked against this. If a
> change conflicts with it, stop and say so — amend it deliberately instead of working around it.
> Keep it short: a rule that cannot be checked is a wish.

**Version:** 1.0.0 · **Ratified:** 2026-12-04

## Principles
1. Verify against a live replay, not a static read alone. A claim that a game state was
   reached or a mechanism works must be backed by an actual run (`smoke_native.py`), not
   just decompiled-source reasoning — and a screenshot read must be checked against a
   pixel-diff or memory dump before it counts as confirmed.
2. Trace to real addresses and real code before concluding something is unknowable. A
   function named `func_0x...` (unresolved by Ghidra) is not automatically opaque — check
   whether `port/work/clean/restaged-baseline` has its actual recompiled translation
   before treating its behavior as a guess.
3. Correct overclaims in place, visibly. When an earlier finding turns out wrong (a
   misread pointer dereference, a misinterpreted screenshot), the record says so plainly
   rather than quietly replacing it.

## Guardrails (things that must never happen)
- Never edit or rebuild shared build state (`port/work/clean/src`, `restaged-baseline`,
  or any `build-*` directory) without a backup of what's being changed, since other
  sessions or the developer's own main checkout may depend on it.
- Never modify `ps2xRuntime`/`ps2xIOP` source in place in a build tree — changes go
  through `native/engine.patch`, applied to a clean pinned checkout.
- Never publish, distribute, or upload any disc asset, ISO, or copyrighted game data.

## Quality gates (what "done" means)
- A gameplay milestone is done when a live replay reaches and verifies the target state
  (not just "the code looks like it should work").
- An engine-level change passes the runtime's own test suites (`ps2x_tests`, IOP suites)
  before it's trusted.
- The 120 FPS / 1080p performance goal is measured with `HOTSHOTS_FPS_TRACE=1` against a
  matched replay, not assumed.

## Amendments
_None yet._
