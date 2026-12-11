# 17 — Gameplay state machines

Static inventory of the `GAME` overlay's round, hole, stroke, swing, putting and camera state
machines. Derived entirely from the saved Ghidra decompilation and the existing notes; **no
game, replay, input schedule or screenshot was run** for this folder.

## Deliverables

| File | Contents |
|---|---|
| `states.csv` | 95 rows across 16 machines: field, value, meaning, transition, evidence, `Confirmed` / `Inferred` / `Unresolved` |
| `transitions.md` | Object map, diagrams, exact swing gate, putting substate, camera/shot-type bytes, gaps |
| `tools/build_states.py` | Regenerates `states.csv` from the audited row table |
| `tools/verify_states.py` | Validates columns, evidence, confidence labels, and prints coverage |
| `tools/check_evidence_refs.py` | Checks every `FUN_<addr>:<line>` citation resolves and is in range |
| `tools/audit_putt_fields.py` | Proves the 14-entry club table, 0xD=PT, and the three `+0x114` owners |
| `tools/trace_meter_0x114.py` | Sweeps all eight images for stores that can reach object offset `+0x114`; finds the writer `GAME 0x0064D790` |
| `tools/audit_meter_object.py` | Audits every `+0x114` access in the six decompiled trees and proves no shadow/alias writer exists |
| `tools/find_meter_caller.py` | Resolves `FUN_00647180` as virtual slot 4 of the `0x1F7100` class table and lists its dispatch sites |

Verification (run from the repository root):

```bash
py -3 docs/superpowers/re/17-state-machines/tools/build_states.py
py -3 docs/superpowers/re/17-state-machines/tools/verify_states.py
py -3 docs/superpowers/re/17-state-machines/tools/check_evidence_refs.py
```

Last run: build exit 0 (`rows=95`), verify exit 0 (`PASS`, 64 Confirmed / 31 Inferred /
0 Unresolved), evidence check exit 0 (`references=124 files=1743`, all FUN/line citations in
range), and `audit_putt_fields.py` exit 0 (14 clubs, 0xD=PT; three separate +0x114 owners).
The three 2026-12-08 streams exit 0: `trace_meter_0x114.py`
(`images=8 stores=181970 static_hits=3`), `audit_meter_object.py`
(`files=9267 accesses=322 overlap=0 copies=36`) and `find_meter_caller.py`
(`pointer_hits=1 other_orders=0 immediates=0`).

## The four machines, in one paragraph each

**Round/hole controller (`FUN_00565890`, `+0x1D0` 0–0xC).** The switch is at line 225. State 0
sets up the hole; state 4 is the shot-setup/address branch that dispatches `FUN_00596010` to
phase 1 or 0; state 8 is the hole-transition reset (`+0x1D0=8`, clears transition flags,
`FUN_00557d90`); state 9 loops players for the next hole. States 5–7 and 9–12 have confirmed
code actions but inferred screen labels. A second controller, `FUN_00560010`, treats the same
`+0x1D0` as a 0–3 setup/intro path. Treat them as two views of one round object until a pointer
trace says otherwise.

**Per-stroke phase (`FUN_0055DF50`, `+0x1CD`).** The function stores its argument directly at
`+0x1CD`; it reads the previous value for cleanup. 0 is confirmed reset/idle. 1, 2 and 3 are
the in-progress, flight/landing and result phases; the labels are inferred, but the call sites
are strong: `FUN_00560010` starts 1, `FUN_00568EC0` sets 2 on the landing handoff,
`FUN_00560C70` sets 2 at the end of the live frame and 3 on completion/score, and
`FUN_00564C10` sets 3 when the result camera is entered.

**Swing meter (`FUN_00647180`, shot object `+0x40` 0–8).** 0 clears the work area; 1 prepares;
2 waits for the gate; 3 fills the meter; 4 is a one-frame pre-impact; 5 lowers the meter and
crosses zero; 6 samples the impact/accuracy window; 7 finalizes and clears putting; 8 is the
result/cleanup state. `+0x90` is a separate result byte (0 ready, 1 swinging, 2 finished).

**Putting (`+0x101`, `+0x102`).** `+0x101` is the shot object's putting flag. `+0x102` runs
0 idle -> 1 ready/power -> 2 impact -> 3 result. The shot object reads its 16-bit `+0x114` into
`+0x68` at impact (`FUN_00647180:390-391/616`). That field is **imported per shot**, not
computed: the GAME helper at `0x0064D790` executes `sh $v1,0x114($a0)` from the signed
halfword at shot-record `+0x10`, after copying `record+0x00..+0x14` into `+0x104..+0x118` and
the two shot-type bytes at `+0x50/+0x51`. `SYSTEM FUN_002f8390` is its only caller in the
decompiled set and passes `uRam006d0c48` (the ball object) plus a record, so the helper's
`lw $a0,0x44($a0)` reaches the meter object. The other two `+0x114` owners stay separate:
`FUN_0059DF20`/`FUN_0059FE10` write a trajectory segment-frame short, and
`FUN_0054B370:3288/3298` writes and zeroes a flight/ball **float** spin-Y.

**Aim/club, not camera.** Before the meter, `FUN_00647180` cycles an index through the allowed
`DAT_006bac80`/`DAT_006baca0` entries and updates the club/distance with
`FUN_0064D800`/`FUN_00582CF0` (lines 183–264). The earlier "camera byte" label is corrected:
GAME `FUN_006493D0:75-78` indexes `0x6BAAC0` with `FUN_0064D820` and gets exactly
`1W,3W,4W,2I,3I,4I,5I,6I,7I,8I,9I,PW,SW,PT`; `0xD` is **PT/putter**, not an alternate camera.
The 118 `FUN_0064D820` call sites are club-index reads, not camera states. The meter object is
not the flight/ball object: the flight code writes `pfVar25[0x14]` as a float at `+0x50`
(`FUN_0054B370:3435`), while the meter's `FUN_00646D60` reads `+0x50` as a **byte** shot type.
The global `0x6D0C48` is the ball object, `0x6CDCD0` is the round object, `0x647180` is the
meter entry point, and `0x647EF8` is inside the state-2 gate (instruction mapping inferred).

## The exact swing gate (the part the live probes need)

`FUN_00647180` state 2 requires all of:

- `shot+0x41 != 0` (active), `shot+0x43 == 0` (unlocked);
- nested `round+0x2E4 -> +0x44 == 0`; `FUN_0015C0B0(...) == 0`;
  `*(iRam006d0b60+0xD0) == 0`;
- `-1 < lVar18`; `lVar18` is forced to `-1` by the pre-gate blockers (`!bVar4`, auto-player
  `bVar3`, inactive `+0x41`, putting `+0x101`, `+0x43`, `cRam006cda45`, participant `+0x7f6`,
  and the `FUN_002a9710`/`0x6D0B60` pair). Putting bypasses this with `bVar3`;
- `+0x128 != 0` (arm latch) or a putting substate transition;
- `+0x129 != 0` (button-release latch);
- `(0x29E000(0) & 0x20) != 0` and `0x29E080(0,5) > 0xF`.

The arm latch is set only when `0x29E230(0,5) < 0`. The release latch is set to
`(0x29E000(0) & 0x20) == 0`, so the button must be released before a press is accepted. This
is a **multi-stage** gate, not a three-press schedule. The `bVar4` derivation (from
`FUN_0028D700`/`FUN_0028D870` and the round flags near lines 52–74) is a separate gap. The
`PINCH-HIT.md` table calls bit 5 “Right”, but that physical mapping is an external
note and is not re-proven by this code; the raw logical conditions above are what the ROM
executes.

## What is confirmed vs inferred

| Area | Confirmed | Inferred / unresolved |
|---|---|---|
| Round/hole states | raw 0–0xC, state actions, phase-setter calls | screen labels for 5–7, 9–12 |
| `+0x1CD` phases | store, previous-value reads, exact call sites | labels 1/2/3 |
| Swing meter | all nine state actions, `+0x90`, gate bits, sample counts | physical channel-5 identity, shot-type names |
| Putting | `+0x101`, `+0x102` transitions, shot `+0x114` read and writer, trajectory `+0x114` frame total | `+0x110/0x10C` labels, shot-record `+0x10` meaning |
| Club/aim | `0x6BAAC0` labels the `+0x41` index 0..0xD as 1W..PT; `0xD` selects `+0x51` | separate camera state is not this field |

## Evidence paths

- `Full Disassembly/04-overlays/GAME/decompiled-all/FUN_00647180_00647180.c`
- `.../FUN_0055df50_0055DF50.c`
- `.../FUN_00560c70_00560C70.c`
- `.../FUN_00565890_00565890.c`
- `.../FUN_00560010_00560010.c`
- `.../FUN_00564c10_00564C10.c`
- `.../FUN_00568ec0_00568EC0.c`
- `.../FUN_0059df20_0059DF20.c`
- `.../FUN_0059fe10_0059FE10.c`
- `.../FUN_0064d620_0064D620.c`, `FUN_0064d690_0064D690.c`, `FUN_0064d7f0_0064D7F0.c`,
  `FUN_0064d820_0064D820.c`, `FUN_0064d6a0_0064D6A0.c`, `FUN_0064d6e0_0064D6E0.c`,
  `FUN_0064d800_0064D800.c`
- GAME `0x0064D790` — the record-import helper, absent from `functions.csv` and
  `decompile-index.csv` (the preceding function starts at `0x0064D780`, the next at `0x0064D7F0`)
- `.../SYSTEM/decompiled-all/FUN_002f8390_002F8390.c` and `FUN_002f8680_002F8680.c`
- `tools/trace-meter-0x114-report.txt`, `tools/audit-meter-object-report.txt`,
  `tools/find-meter-caller-report.txt`
- `port/outputs/HotShotsRemastered/PINCH-HIT.md`
- `docs/superpowers/notes/2026-12-07-m2-baseline.md`
- `docs/superpowers/re/09-tournament/M2-NOTE.md`

## Gaps to close before any state-derived live test

1. Name the shot record behind the meter: the writer is confirmed (`GAME 0x64D790`, from
   `record+0x10`), but the halfword's meaning and the loader of the `0x5000F0..0x5006FC`
   source blob are not (`GAP-STATE-03`).
2. ~~Resolve the meter object and the writer of its 16-bit `+0x114`.~~ Resolved 2026-12-08:
   the object is `*(0x6D0C48+0x44)`, a `0x140`-byte class-`0x1F7100` allocation, and the
   writer is `GAME 0x0064D790`.
3. Find the separate camera-state field; `FUN_0064D820` is the club index 0..0xD, not camera.
4. Name round/hole states 5–7 and 9–12 from the scorecard/hole-transition text.
5. Confirm the physical mapping of logical bit `0x20` and analog channel 5 before scheduling a
   live swing.
6. Treat `tour-shot2-20261207` as 1P-stroke data, not Tournament data (`0x51BC91=2`); no
   existing capture proves a Tournament swing or putt.
7. ~~Find a caller or dispatch entry for `FUN_00647180`.~~ Resolved 2026-12-08: it is virtual
   slot 4 of the `0x1F7100` class table, dispatched by `FUN_0064D5E0` and six other sites.

## Gaps owned

GAP-HOLE-04 (P2), GAP-M2-01 (P0), GAP-SAVE-01 (P1), GAP-STATE-02 (P1), GAP-STATE-03 (P2) - register: `../00-index/gaps.md`.
