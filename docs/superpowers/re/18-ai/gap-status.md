# Proposed 00-index updates (18-ai)

Static-only; no game/build/FPS run. The coordinator owns `00-index`.

## GAP-AI-01 — resolved as a correction

The old row said “five raw float fields per AI profile” and a `0x363120` table. That table
does not exist independently:

```text
0x363120 + id*0x20 == 0x363110 + id*0x20 + 0x10
```

The five floats are the character record's Power/Control/Impact/Spin/Curve fields. The
CPU-only bytes are the same record's tail at `+0x19..+0x1F`. Consumers are mapped in
`README.md`, `profile-fields.csv`, and `routines.md`.

## GAP-AI-02 — narrowed, not fully closed

- `0x6BF5D0` is a **shot-type allowlist** `[1,4,11,14,15,16,43]` used by candidate
  simulation and trajectory copy, not a caddie/advice table.
- No caddie-indexed decision routine was found in GAME. Caddie club/aim advice remains
  **Unresolved** as a UI/voice behavior, but there is no evidence for an AI caddie.
- No per-stage AI table was found. SYSTEM `0x364E7C` selects course/season/featured
  participant; the same `FUN_005882E0` generator runs.
- Target selection is mapped to the nearest valid candidate to the pin, with 3/5 option bits
  and 3/10 outer passes. It is **not** a weighted hazard-score table.
- `+0x1080` is input-latched from `FUN_0029E230(0,3) < 0` (controller-state table at
  `0x50EE44`), not a stage difficulty field. The exact button meaning is Unresolved.
- AI skill bonus `DAT_006BDD18[participant+3]` is `[0,2,4]`; participant `+3` writer remains
  Unresolved.

Recommended shared-index wording: keep **GAP-AI-02** open but rename it to “caddie advice
behavior and participant+3 writer”; remove the five-float/profile-table subgap.
