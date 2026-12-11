# Gameplay state machines — transitions and evidence

All addresses are guest virtual addresses in the `GAME` overlay (load base `0x53CD80`).
Source files are under
`Full Disassembly/04-overlays/GAME/decompiled-all/`. No game, replay, input schedule or
screenshot was used for this document.

## Global pointers and requested addresses

- `iRam006cdcd0` is the global round object. Its `+0x44` is the participant and `+0x2E4` is the
  nested block checked by the swing gate. The label "round object" is inferred from how every
  caller uses it.
- `iRam006d0c48` is the global ball object. Its `+0x44` is the shot object (the object whose
  `+0x40` is the meter state), and `+0x48` is the club/player object whose `+0x41` is the
  **club index** 0..0xD. GAME `FUN_006493D0:75-78` indexes the `0x6BAAC0` table with that
  byte and gets `1W..PT`; `0xD` is PT/putter.
- The shot object is a separate `0x140`-byte allocation made by GAME `FUN_0064D360`; the
  constructor zeroes it, writes its class word at `+0x30`, and stores the pointer at ball
  `+0x44`. `FUN_0064D780` and `FUN_0064D7F0` reach it the same way (`*(ball+0x44)`), reading
  `+0x8C` and writing `+0x101/+0x102`.
- `0x647180` is the guest entry point of `FUN_00647180`; `0x647EF8` is inside its state-2 gate
  branch. The decompiled gate is `FUN_00647180:662-690`; the exact instruction-to-address
  mapping of `0x647EF8` is inferred from the existing `PINCH-HIT.md` note, not disassembled
  instruction-by-instruction in this pass.
- `FUN_00647180` is **virtual method slot 4** of the shot object's class. The class table is
  at SCUS `0x001F7100` (20 slots, `0x50` stride) and slot 4 (`+0x10`) holds `0x00647180`;
  `FUN_0064D360` writes `0x1F7100` into the new object's `+0x30`. Seven sites dispatch slot 4,
  and GAME `FUN_0064D5E0` is the arming path. The old "no caller" reading came from the call
  being indirect, not from the function being dead.

## Object map (read this before using any `+0x40`)

The decompiled code has several objects that all expose a `+0x40` byte. They are **not** the
same field:

| Object | How it is reached | `+0x40` meaning | Evidence |
|---|---|---|---|
| Round object | first argument of `FUN_0055DF50`, `FUN_00560010`, `FUN_00560C70`, `FUN_00565890` | **round/hole/turn counter** (`+0x1D0` is the controller state; `+0x1CD` is the per-stroke phase) | `FUN_0055DF50` stores at `+0x1CD`; `FUN_00565890` switches on `+0x1D0` |
| Shot object | `*(iRam006d0c48 + 0x44)`; `0x140`-byte allocation, class word `0x1F7100` at `+0x30` | **swing-meter state 0–8** | `FUN_0064D360` allocates it and stores it at ball `+0x44`; `FUN_0064D620` writes `+0x40/+0x41` on the same pointer; `FUN_0064D690` reads `+0x90`; `FUN_0064D7F0` writes `+0x101/+0x102`; slot 4 of `0x1F7100` is `FUN_00647180` |
| Ball object | `iRam006d0c48` | no direct `+0x40` use; `+0x44` points at the shot object, `+0x48` is the club/player object | `FUN_0064D820` reads `*(ball+0x48)+0x41` (club index); `FUN_0064D620` writes `*(ball+0x44)+0x41` |
| Trajectory object | first argument of `FUN_0059DF20` / `FUN_0059FE10` | **club-type index 0x87..0x93**, used as `DAT_0068b520 + (index-0x87)*0x6C` | `FUN_0059DF20:17-27`; `FUN_0059FE10:66-70` |

**Consequence:** the `+0x114` written by the trajectory functions (`FUN_0059DF20`,
`FUN_0059FE10`), the float spin-Y written by `FUN_0054B370:3288/3298`, and the
16-bit value read by the swing meter when `+0x101 != 0` (`FUN_00647180:390-391,
616`) are **three different owners**. The trajectory object's `+0x114` is its
active-segment frame total; `FUN_0059E2A0:558-579` decrements `+0x116` and divides
it by `+0x114`. The flight/ball object's `+0x114` is a float spin vector component.
The meter object's 16-bit field is now fully resolved: the GAME helper at `0x0064D790`
writes it with `sh $v1,0x114($a0)` from the signed halfword at shot-record `+0x10`, and
`SYSTEM FUN_002f8390` calls that helper with `uRam006d0c48` plus a record, so the helper
dereferences `+0x44` to reach this object. The field is **imported per shot**, not
computed. The meter object is still distinct from the flight/ball object: `FUN_0054B370:3435`
writes `pfVar25[0x14]` as a float at `+0x50`, while the meter's `FUN_00646D60` reads `+0x50`
as a byte shot type.

## Round/hole controller — `FUN_00565890`, `+0x1D0`

The controller switches on `*(round_object + 0x1D0)` at line 225. The raw state numbers are
confirmed; the screen labels for states 5–7 and 9–12 are inferred and should not be quoted as
fact.

```mermaid
flowchart LR
  S0[0 setup] --> S1[1 participant check]
  S1 --> S2[2 FUN_0055fc40 / ball +0x28]
  S2 --> S3[3 transition branch]
  S3 --> S4[4 shot setup<br/>phase 1/0 at 498/501/505]
  S4 --> S5[5 post-shot / result]
  S5 --> S6[6 transition]
  S6 --> S7[7 next transition<br/>phase 1/0 at 1094/1097/1101]
  S7 --> S8[8 hole-transition reset]
  S8 --> S9[9 next-hole setup]
  S9 --> S10[10 round/scorecard transition]
  S10 --> S11[0xB round end]
  S11 --> S12[0xC final]
```

Key confirmed actions:

- **State 0** clears `uRam006cdf70`, calls `FUN_0064e6a0`, and clears the ball camera lock with
  `FUN_0064d640(uRam006d0c48, 0)` (lines 225–233).
- **State 4** is the clearest **shot setup/address** branch: it calls `FUN_00552dc0` and then
  switches on `FUN_00596010` (lines 485–505). Values 1–3 call `FUN_0055df50(param_1, 1, 0)`;
  value 4 calls `FUN_0055df50(param_1, 1, 1)`; value 5 calls
  `FUN_0055df50(param_1, 0, 0)`.
- **State 7** contains the same `FUN_00596010` switch at lines 1080–1101, again producing
  phase 1 or 0.
- **State 8** writes `+0x1D0 = 8`, clears `uRam006cd976` / `uRam006cd974`, and calls
  `FUN_00557d90` (lines 57–65). This is the strongest candidate for a hole-transition reset,
  but the label is inferred from the surrounding state numbers, not from a named symbol.
- **State 9** checks `bRam006cd608` against `cRam0051bc93` and loops the players
  (lines 66–170), consistent with next-hole setup.

## Setup/intro controller — `FUN_00560010`, `+0x1D0` 0–3

`FUN_00560010` treats the same offset as a four-state setup path:

| Value | Confirmed action | Evidence |
|---|---|---|
| 0 | zeroes the `+0x240` vector, calls `FUN_0055bb50`, `FUN_00597e10`, advances to 1 | lines 44–70 |
| 1 | resets camera/ball flags, calls `FUN_0058f650`, `FUN_005870b0`; advances to 2 when `iRam006cd7b4 != 0` | lines 72–130 |
| 2 | live turn: waits the turn timer, checks round/mode conditions; when `cRam006cda44 == 0`, calls `FUN_0055df50(param_1, 1, 0)` | lines 132–267 |
| 3 | waits for the `3,0` widget query; on non-zero, calls phase 1 | lines 27–40 |

The two controllers both write `+0x1D0`, and `FUN_00560C70` also increments it at lines 832
and 843. Treat them as two views of one round object until a pointer trace says otherwise.

## Per-stroke phase — `FUN_0055DF50`, `+0x1CD`

`FUN_0055DF50` stores `param_2` directly at `*(char *)(param_1 + 0x1CD)` (line 88). It reads the
previous value at lines 23, 34 and 50 to choose cleanup. The value is a **phase**, not a stroke
counter.

| Value | Status | Meaning | Evidence |
|---|---|---|---|
| 0 | Confirmed value | reset/idle; round init, mode exit, player switch, setup, hole transition | `FUN_00559FA0:410`; `FUN_0055B9A0:22`; `FUN_0055E2C0:53/64/119`; `FUN_00560010:227`; `FUN_00565890:505/655/703/732/1101` |
| 1 | Inferred label | in progress / address; set when a turn starts and while a stroke is live | `FUN_00560010:39/178/190/221/268/271`; `FUN_0055E2C0:123`; `FUN_00560C70:913/1071/1140`; `FUN_00565890:498/501/1094/1097/1251` |
| 2 | Inferred label | ball in flight/landing; set at the end of the live frame and on the landing handoff | `FUN_00560C70:1630`; `FUN_00568EC0:36` |
| 3 | Inferred label | result/score; set when the shot-completion check returns non-zero or the result camera is entered | `FUN_00560C70:252/1144/1192`; `FUN_00564C10:442` |

The two functions that make 2 and 3 the least ambiguous are:

- `FUN_00568EC0` calls `FUN_0055df50(param_1, 2, 0)` after the landing/ball-state checks
  (line 36).
- `FUN_00564C10` sets up the result camera and calls `FUN_0055df50(param_1, 3, 0)` at line 442.

Those are consistent with “flight” and “result”, but neither function carries a symbol that
proves the label.

## Swing meter — `FUN_00647180`, `+0x40` 0–8

`FUN_00647180` is the shot-object meter/impact state machine, and it is the shot object's
virtual per-frame update: slot 4 of the class table at SCUS `0x001F7100`, which
`FUN_0064D360` installs at object `+0x30`. Seven static sites dispatch that slot; they are
listed in `tools/find-meter-caller-report.txt`.

```mermaid
flowchart LR
  M0[0 reset/clear] --> M1[1 prepare]
  M1 --> M2[2 armed/wait gate]
  M2 -->|gate| M3[3 power fill]
  M3 --> M4[4 pre-impact]
  M4 --> M5[5 downswing]
  M5 -->|zero crossing| M6[6 accuracy sample]
  M5 -->|cancelled| M1
  M6 --> M7[7 finalize]
  M7 --> M8[8 result]
```

| State | Confirmed action | Evidence |
|---|---|---|
| 0 | Clears `+0x64..+0x140`; if not suppressed, `FUN_00647060` chooses the shot-type bytes `+0x50/+0x51`; falls through to 1 | lines 640–652 |
| 1 | Sets state 2, `+0x90=0`, `+0x129=0`, seeds `+0x100`, `+0x130=0` | lines 653–661 |
| 2 | Waits for the gate (below); on success sets `+0x90=1`, state 3, `+0xEC=2`, `+0x130=1..4` | lines 662–690 |
| 3 | Raises `+0x94` toward `+0x48`; club `0xD` (PT) takes the `+0xEC` countdown path; when full, state 4 | lines 691–717; `0x6BAAC0` |
| 4 | Immediate state 5 | lines 718–722 |
| 5 | Lowers `+0x94` by 1.0; zero crossing with `+0x74==0` returns to 1 and clears putting; crossing below `-DAT_006bab20` sets `+0x70=4`, `+0x78=+0x80` area, `+0x68=0`, state 6 | lines 723–739 |
| 6 | Samples `0x29E080(0,5)/255` (0x3E99999A = 0.3 fixed for putting) into `+0xC0[+0xA8]`; after `DAT_006bac24` samples computes min/max/mean; sets `+0x68` bits 0x80/0x100; after +3 samples state 7 | lines 740–815 |
| 7 | `+0x124++`, `+0x101=0`, `+0x102=0`, `+0x90=2`, state 8 | lines 816–822 |
| 8 | If `+0x70==4`, writes participant `+0x50=1`; increments `+0xBC` when state > 5 | lines 823–830 |

### The exact gate in state 2

The **state-2 branch itself** requires all of:

1. `*(shot+0x41) != 0` — the shot object is active/armed.
2. `*(shot+0x43) == 0` — no gate lock.
3. `*(*(round+0x2E4)+0x44) == 0` — the nested object is not blocking.
4. `FUN_0015C0B0(*(iRam00202fe8+0x48)) == 0`.
5. `*(iRam006d0b60+0xD0) == 0`.

In addition, the branch only starts with `-1 < lVar18`. `lVar18` is set to `-1` by the
**pre-gate blockers** at lines 77–88: `!bVar4`, the auto-player bit `bVar3`, an inactive
`+0x41`, putting `+0x101`, `+0x43`, `cRam006cda45`, participant `+0x7f6`, and the
`FUN_002a9710` / `0x6D0B60+0xD0` pair. For putting, the same `bVar3` bypasses that
`-1 < lVar18` requirement. The exact derivation of `bVar4` (built from `FUN_0028D700`/`FUN_0028D870`
and the round flags near lines 52–74) is a remaining gap.

Once past that permission, the branch requires:

6. Either `+0x128 != 0` (swing arm latch) or the putting substate transition fired.
7. `+0x129 != 0` — the button-release latch. It is set to
   `(0x29E000(0) & 0x20) == 0`; therefore the button must have been **released** before the
   gate will accept a press.
8. `(0x29E000(0) & 0x20) != 0` — the primary swing bit is pressed.
9. `0x29E080(0,5) > 0xF` — the pressure/analog value on the same channel is above threshold.

The `+0x128` arm latch is set only when `0x29E230(0,5) < 0` (line 91–93). The physical
identity of channel 5 is not proven by this code. `PINCH-HIT.md` records a control-map table
that calls bit 5 “Right”, but that table is an external note; the raw condition here is what
the ROM executes. This is the condition the next live input probe must reproduce, not a
three-press schedule guessed from the old build.

## Putting branch — `+0x101`, `+0x102`, `+0x114`

- `+0x101` is the shot object's putting flag. `FUN_0064D7F0` writes it and clears `+0x102`.
  `FUN_00647180` uses it to choose the putting gate, samples a fixed 0.3 accuracy value (0x3E99999A), and
  clears it in state 7 (lines 666–668, 727–729, 817).
- `+0x102` is a four-value putting substate: **0 idle -> 1 ready/power** when
  `+0x101 != 0` (lines 666–668); **1 -> 2** when `+0x10C <= computed power` (lines 332–340);
  **2 -> 3** when `|+0x110 - -+0x94/DAT_006bab20| <= half a step` (lines 407–417).
- The shot object's 16-bit `+0x114` is copied to `+0x68` when putting
  (lines 390–391, 616). It is written by the GAME helper at `0x0064D790`
  (`sh $v1,0x114($a0)`), called from `SYSTEM FUN_002f8390` with the ball object and a shot
  record; the helper copies `record+0x00..+0x14` into `+0x104..+0x118` and takes `+0x114`
  from the signed halfword at `record+0x10`. `FUN_0054B370:3288/3298` writes a **float**
  spin-Y at the same offset on the flight/ball object, and `FUN_0059DF20`/`FUN_0059FE10`
  write a separate trajectory segment-frame short — neither is this field.

### Trajectory calculators are a separate object graph

`FUN_0059DF20` and `FUN_0059FE10` index `DAT_0068b520` by
`(*(byte *)(object+0x40) - 0x87) * 0x6C`. That makes `+0x40` a **club-type index 0x87..0x93**,
not the meter state 0–8. They write `+0x112` and `+0x114` at lines 222–239, `+0x116` at 326/356, aim vectors at
`+0x120..+0x128` (lines 591–593), target vectors at `+0x130..+0x13c` (lines 480–483), and
angles at `+0x164/+0x168` (lines 550/556, 618/624).
`FUN_0059DF20` also sets `+0x250=1` and `+0x10D=0` when the distance to the hole is below the
table radius (lines 69–74), which is the best candidate for the gimme/in-range state.

The frame-count meaning is confirmed by `FUN_0059E2A0`: `+0x116` is decremented per
update, and `1 - +0x116/+0x114` is used as the segment progress (lines 558–579).
`+0x114` is therefore not putt strength. **Do not copy a trajectory `+0x114`
into a swing-meter dump.**

## Aim/club cycling (before the swing gate)

Before state 2, `FUN_00647180` also handles club/aim selection. `FUN_0064D820` supplies the
current club index, `FUN_0056b320(0x6cd7b0, 6)` supplies the next candidate, and the code
skips disallowed entries in `DAT_006bac80`/`DAT_006baca0` before writing the chosen index with
`FUN_0064d800` and recalculating distance/club with `FUN_00582cf0` (lines 183–264). The
`0x29E230(0,2)/(0,3)` pair selects the table; `0x29EC70(0,3)/(0,2)` are edge-triggered
up/down changes. The raw calls and writes are confirmed; the physical aim controls and the
meaning of the allowed-value tables are inferred.

## Club index and shot-type bytes

- `FUN_0064D820(ball)` returns `*(*(ball+0x48)+0x41)`. This is the **club index**, not a
  camera byte. GAME `FUN_006493D0:75-78` indexes `0x6BAAC0` with it and gets
  `1W,3W,4W,2I,3I,4I,5I,6I,7I,8I,9I,PW,SW,PT`; `0xD` is PT/putter.
- `FUN_0064D6A0` reads shot-type `+0x51` when the club is PT (`0xD`), otherwise `+0x50`.
- `FUN_0064D800` writes the club index; `FUN_0064D6E0` reads the shot result flags at
  `+0x70`; `FUN_0064D690` reads the swing result byte at `+0x90`.
- `FUN_00647060` sets the shot-type bytes from distance:
  - `+0x50`: 0 at >=54.864 m, 3 at >=27.432 m, 4 at >=13.716 m (or `FUN_005861e0 < 0`),
    5 otherwise.
  - `+0x51`: 0 at >=21.336 m, 3 at >=12.192 m, 4 otherwise.
  The numeric buckets are confirmed; the names of the shot types are not.

## Existing captures — what they do and do not prove

The saved `tour-shot2-20261207` dumps are **not Tournament mode**: the tournament owner
records `0x51BC91=2` (1P stroke) for `tourcshot2`/`tourdown2`, and mode 0 for the pre-round
board in `tourtee`. They are still useful as **tee-state** references, but they do not prove a
Tournament swing, a putt, or a completed hole.

No live value in this document is claimed. The state numbers and transitions are static; the
labels `in progress`, `flight`, `result`, `putting ready`, and `putting impact` are inferred
from the call-site context and are marked as such in `states.csv`.

## Open gaps (concrete next static actions)

1. **Name the shot record that feeds the meter.** The writer is now known (`0x0064D790`, from
   `record+0x10`), but the record's meaning and its source blob `0x5000F0..0x5006FC` are not
   mapped by any shipped segment, and eleven call sites reach `SYSTEM FUN_002f8390`. This is
   `GAP-STATE-03`.
2. ~~Find the caller of `FUN_00647180` and the writer of its `+0x114`.~~ Resolved
   2026-12-08: virtual slot 4 of class `0x1F7100`; writer `0x0064D790`. See
   `tools/find-meter-caller-report.txt` and `tools/trace-meter-0x114-report.txt`.
3. **Find the separate camera-state field.** `FUN_0064D820` is the club index 0..0xD, confirmed
   by `0x6BAAC0`; it is not a camera-state enum.
4. **Name round/hole states 5–7 and 9–12.** The actions and phase-setter calls are known; the
   screen labels need the scorecard/hole-transition text tables.
5. **Confirm the physical channel-5 mapping.** The gate uses logical bit `0x20` plus
   `0x29E080(0,5)` and `0x29E230(0,5)`; the `PINCH-HIT` physical map is not re-proven here.
