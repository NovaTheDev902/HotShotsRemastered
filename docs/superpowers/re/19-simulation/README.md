# 19 — Simulation, scoring, and ball physics

Static inventory of the GAME overlay's shot meter, trajectory generation, wind,
flight integration, and scoring data flow. **No game, replay, screenshot, or
live memory read was used.** GAME loads at `0x53CD80`; decompiled functions are
under `Full Disassembly/04-overlays/GAME/decompiled-all/`.

## Summary

| Area | Confirmed | Inferred | Unresolved |
|---|---|---|---|
| Swing/putt meter | 9-state machine, state transitions, gate, power step, sample count/windows, putt bypass; `0xD` is PT in the `0x6BAAC0` club table; meter object identity and its `+0x114` writer | club/lie labels for `+0x50/+0x51`, spin labels for `+0x78/+0x80/+0x84` | physical button behind the logical `0x20` gate; `+0x48` max-power source; meaning of shot-record `+0x10` |
| Meter arithmetic | formula and static constants (`0x6BAB02`, `0x6BAC21..24`, `0x6BAB20`, `0x6BACB8`) | runtime effect of the static clamp/offset values | runtime writes to `0x6BACC0/C8/D0` |
| Button/action table | 8 records at `0x6BAC50`, raw masks and action bits | action-bit semantic names (spin/aim) | which action bit maps to which spin |
| Trajectory | club-table address/stride, RNG, precomputed frame/index fields, vector fields | target radius `club_record[1]`, trajectory-type cases | full 27-dword club record layout and initializer |
| Wind | per-hole tables `0x6BCF9F`/`0x6BCFDF`, current/forecast fields, vector formula constants | wind-level/course indexing semantics | exact aim-matrix angle inputs |
| Flight | gravity coefficients, drag/wind/damping call sites, physics constants at `0x687A60` | surface/roll/bounce role of each constant | full 3,749-line branch map and material mapping |
| Scoring | shot-complete test, `+0x1CD` phases, `+0x1084` score array, VS precompute, trail log, result-code writer and `0x6B1600` label table, O.B./water/unplayable + tree/rough/sand stroke penalties | exact `+0x5124E2` counter label; event-point balance rule | meaning and loader of the shot record that feeds the meter's `+0x114` |

## Confirmed findings

- **Meter**: `FUN_00647180` states 0–8. State 3 raises `+0x94` by 1.0/frame to
  `+0x48`; state 5 lowers it by 1.0/frame; state 6 samples
  `FUN_0029E080(0,5)/255.0` five times and computes min/max/mean. Perfect-impact
  windows are `0.45..0.55` (bit `0x80`) and `0.465..0.535` (bit `0x100`).
- **Gate**: normal shots need logical pad `0x20` plus `FUN_0029E080(0,5) > 0xF`;
  a putt (`+0x101`) bypasses the gate and starts the same meter.
- **Putt**: `FUN_0064D7F0` sets `+0x101=flag`, `+0x102=0`; putting uses a fixed
  `0.3` accuracy sample (`0x3E99999A` at `FUN_00647180:742`) and reads the
  **meter object's** 16-bit `+0x114` into `+0x68`. The object is `*(iRam006d0c48 + 0x44)`, a
  `0x140`-byte allocation from `FUN_0064D360` with class word `0x1F7100` at `+0x30`.
  `FUN_00647180` is slot 4 of that class table (SCUS `0x001F7100`). The field is written by
  the GAME helper at `0x0064D790` (`sh $v1,0x114($a0)`), which `SYSTEM FUN_002f8390` calls
  with the ball object and a shot record: it copies `record+0x00..+0x14` into
  `+0x104..+0x118` and takes `+0x114` from the signed halfword at `record+0x10`. State 0
  still clears `+0x64..+0x140`, so the value is imported per shot. The trajectory object's
  `+0x114` (`FUN_0059DF20`/`FUN_0059FE10`, a segment-frame total) and the flight/ball float
  spin-Y (`FUN_0054B370:3288/3298`) remain separate owners.
- **RNG**: MSVC LCG `state = state*0x343FD + 0x269EC3`, output
  `(state>>16)&0x7FFF`, unit `*3.051851e-05` (1/32768). Same constants in the
  trajectory, wind, and dispersion paths.
- **Trajectory**: precomputed sequence, not live physics; `FUN_0059DF20` creates
  the random spin axis and target check, `FUN_0059FE10` fills frame count/index,
  step vector, direction, points, and angles. Club record `0x68B520`, stride
  `0x6C`, indexed by `club_type-0x87`.
- **Wind**: `FUN_0055AE30` fills `0x6CDD60` force bytes and `0x6CDD80` direction
  floats from `0x6BCF9F`/`0x6BCFDF` plus RNG; `FUN_0055B4A0` fills the forecast
  `0x6CDDF0` with `(rand*5)>>15`; `FUN_0055BB50` copies the current hole to
  `0x6CDAB4/B8/BC`. `FUN_0054A7E0` applies
  `force * (0.6*ball[0xAC]/10 + 1)`, scaled by `0.005` and `0.0024` and `1/60`.
- **Flight**: `FUN_0054B370` adds `0.0035388889` (normal) or `0.0027222224`
  (surface type 2) to the vertical velocity, then applies drag/steering/damping
  from the `0x687A60` constant table.
- **Completion**: `FUN_0058F5D0` returns 1 when every ball in the container is
  done; `FUN_00560C70` then calls `FUN_0055DF50(...,3,...)` and the shot-trail
  recorder `FUN_00548E20`.
- **Scores**: `FUN_00587F10` initializes `participant+0x1084` per-hole results
  from `0x6CC73C` + the course par table; `FUN_0058E500` supplies VS results;
  `FUN_005877C0` adds par to `0x5124E6` and the player's stroke counter to
  `0x5124E4`.
- **Human penalties**: `FUN_0055F340` closes the stroke/turn and increments
  `0x5124E2`/`0x5124E4`; `FUN_00565890:282-318` adds +2 for tree/rough/sand
  (`0x6CD9CC/CD9CD/CD9CE`) and +1 for O.B./unplayable/water
  (`0x6CD9CA`/`0x6CDA34`/`FUN_00552EE0`), capped at par×3.
- **Result labels**: `FUN_0060DC40` writes scorecard entry `+0x51`; `FUN_0060D260`
  indexes the 25-pointer table at `0x6B1600`. `0x6C71C0` is the scorecard
  yardage format `" %d:%.1fy"`, not a result-label table. The full code/label/
  points map is `score-result-codes.csv`.

## Files

- `formulas.md` — states, arithmetic, RNG, wind, flight, scoring details.
- `fields.csv` — 98 field rows: shot state, ball trajectory, globals, tables.
- `scoring-fields.csv` — 13 scoring/penalty field rows (stored separately so the
  shared count validator continues to see the original 98-row `fields.csv`).
- `derived/physics-constants.csv` — 16 floats at `0x687A60`.
- `derived/button-actions.csv` — 8 raw button/action records.
- `derived/wind-tables.csv` — 495 entries (`0x6BCF9F` 15×15 and `0x6BCFDF`
  15×18).
- `derived/club-records.csv` — 13 records × 27 dwords at `0x68B520`; the static
  image contains integer/pointer-like values, so the float view is only the
  code's copy.
- `putt-writers.csv` — the meter read plus its confirmed writer, the flight/ball float
  spin-Y, the trajectory frame total, and the club-index table, kept as separate owners.
- `score-result-codes.csv` — 25 result codes, label addresses, fixed/variable
  event points, writer and trigger evidence.
- `tools/dump_sim_tables.py` — reproducible extractor; reads GAME.BIN and writes
  only derived scalars.
- `tools/verify_scoring.py` — validates `0x6B1600`, the CSV labels/points, the
  corrected `0x6C71C0` role, and the new fields.

## Checks

`py -3 tools/dump_sim_tables.py` exits 0 and writes:

```
button-actions=8
physics-constants=16
wind-table-entries=495
club-records=13
$ py -3 tools/verify_scoring.py
exit=0  PASS result_codes=25 fixed_points=20
$ py -3 ../17-state-machines/tools/audit_putt_fields.py
exit=0  PASS clubs=14 putter=0xD; three +0x114 owners; 0 direct meter callers
```

No shared file was edited, no game was run, and no commit was made.

## Unresolved / next actions

1. Find the runtime writer of the `0x68B520` club record (or dump it after club
   selection); map the 27 fields and the trajectory cases.
2. Resolve the runtime values of `DAT_00687B20/B28/B40/B48/B58/BA0/BA8/BB0/BB8`
   and `DAT_006BACC0/C8/D0`; map them to surface/material and putt/shot modes.
3. Name the shot record behind the meter's `+0x114`: the writer is confirmed
   (`GAME 0x64D790`, from `record+0x10`), but the signed halfword's meaning and the loader of
   the `0x5000F0..0x5006FC` source blob are not (`GAP-STATE-03`).
4. Join owner 02's HMP material data to the `FUN_0054B370` surface branches.
5. Resolve the physical→logical control mapping for the `0x20` gate; this is
   owner 17's scope, not a simulation claim.

## Gaps owned

GAP-HOLE-05 (P2), GAP-SIM-02 (P1), GAP-SIM-03 (P2), GAP-STATE-03 (P2) - register: `../00-index/gaps.md`.
