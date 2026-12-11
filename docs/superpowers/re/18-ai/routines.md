# CPU golfer / opponent AI — routines

**Scope:** GAME-side CPU shot generation and the VS/tournament difficulty selectors.
Static analysis only; no game process, replay, screenshot, or build tree was used.

Addresses are guest virtual addresses. Load addresses: SYSTEM `0x22CC80`,
MENU/GAME/MOVIE `0x53CD80`, OFFMN/ONMN `0x55FB80`.

Labels: **Confirmed** = read directly from the decompiled code/data and cross-checked;
**Inferred** = consistent with the code but not proven end-to-end; **Unresolved** = a named gap.

## 1. When the CPU shot runs

The per-stroke state machine `FUN_00560C70` (`0x560C70`) calls the generator directly:

```c
if ((((cRam006CD9CB == 0) && (cRam006CD960 == 0)) &&
     ((*(uint *)(player + 0x110C) & 1) != 0)) &&
    (lVar20 = func_0x002A9780(), lVar20 == 0)) {
    FUN_005882E0(*(undefined4 *)(param_1 + 0x44));
    ...
}
```

- `player + 0x110C` bit 0 is set for the CPU-controlled participant; the branch is the
  CPU-shot path. **Confirmed** from the condition and the generator call.
- `cRam006CD960` is a demo/auto flag; when set the generator's target-window update is skipped.
  **Confirmed code path**, role **Inferred**.
- The call is at `FUN_00560C70` line 787 (decompiled file), inside the same function that owns
  `+0x1CD` and the stroke phases documented by the M2 baseline. **Confirmed**.

A second entry exists in the round event loop `FUN_0055E2C0` (`0x55E2C0`) at event byte `0x09`:

```c
lVar4 = func_0x0029E230(0,3);
FUN_005881D0(*(undefined4 *)(iVar5 + 0x44), lVar4 < 0);
```

`FUN_005881D0` (`0x5881D0`) is the CPU-shot init wrapper:

```c
if ((player[0x110C] & 1) == 0) {
    player[0x1080] = param_2;
    player[0x110C] |= 3;
    progress_slot = *(int *)(hole_info + 4) - 1;
    FUN_005882E0(player);
}
```

- It sets the input-latched search depth `+0x1080`, marks the player CPU/active, seeds `+0x1084` from
  `0x53B040+4` minus 1 (field name Unresolved), and calls the generator. **Confirmed code**; the exact meaning of `param_2` from the
  `func_0x0029E230(0,3) < 0` condition is **Unresolved** (hard flag, assist flag, or a
  controller/event state are all possible).
- The event `0x09` call is **Inferred** to be the round's CPU-turn start; the same function is
  called from the per-stroke state machine above.

## 2. `FUN_005882E0` — the CPU shot generator (`ComSetShotInput`)

`FUN_005882E0` (`0x5882E0`, 9,992 bytes) is the routine that prints:

```
ComSetShotInput %5.2fs
```

The string is at GAME `0x6BF630`; the `lui/addiu` reference is at `0x58A91C`, and the print call
is at the end of the function (`func_0x00121148(0x6BF630, ...)`). That makes
`ComSetShotInput` a **Confirmed** name for this routine, not just a candidate.

Inputs it reads:

| Field | Meaning | Evidence |
|---|---|---|
| `player + 0x1110` | character ID 0..23 | indexes the SYSTEM `0x363110` character/AI record |
| `player + 0x111A` | club/lie byte used by the club-distance path | compared with `0x0D` putter and `0x07` |
| `player + 0x1080` | input-latched search depth | selects 3 vs 10 candidate loops; source is controller state |
| `player + 0x1084` | per-player score/progress slot (name Unresolved) | compared with the value at `0x53B040+4` in target/risk branches |
| `player + 0x12AC` | ball/aim object | positions at `+0x60/+0x64/+0x68/+0x6C` |
| `player + 0x988` | lie/terrain byte | result of `FUN_0064D6A0` |
| `player + 0x1154` | player index | indexes the 0x38-byte participant records at `0x51BCE8` |
| `player + 0x110C` | control/state flags | bit 0 CPU, bit 1 set by the init wrapper |

High-level flow:

1. If `cRam006CD960 == 0`, refresh the target window (`func_0x002F8530(player + 0x7FC)`).
2. Read the ball/lie byte with `FUN_0064D6A0` (`0x64D6A0`) and copy it to `+0x988`.
3. Call `FUN_0058AA60` (`0x58AA60`) with the player and two output structures:
   - `fStack_130` receives the selected target position `(x, y, z, w)`;
   - `uStack_150` receives the shot candidate: club/type bytes, power, shot flags and aim.
4. Compute the carry scale with `FUN_0058AA10` (`0x58AA10`):
   `clubs[club] * (0x6CD99C + 0x6CD9A0) / 200.0` (the two global fields are **Unresolved**;
   the multiplier is confirmed).
5. Choose/perturb power, spin and aim:
   - `fStack_148` is the power value, written to `player + 0x984` at the end.
   - `fStack_144` is a spin/impact offset; `fStack_14C` is the aim angle.
   - `uStack_140` packs shot-option bits (`0x1`, `0x2`, `0x4`, `0x8`, `0x20`, `0x80`, `0x100`,
     `0x180`) that the target/aim helpers consume.
   - A per-character byte at `profile + 0x0D` selects one of two random power-jitter formulas:
     `1` uses the remaining-distance fraction, `0` uses a fixed `0.3` scale. **Confirmed byte
     use; role Inferred.**
6. Validate the candidate with `FUN_0058D700` (`0x58D700`, target/aim validity), set the angle
   with `FUN_0058D980` (`0x58D980`), and adjust club/power with `FUN_0058DAC0` (`0x58DAC0`).
7. Search candidate aim offsets in a loop of 3 (`+0x1080 == 0`) or 10 (`+0x1080 != 0`) passes;
   the candidate tables are `DAT_00688D80` and `DAT_00688E30`. The loop calls
   `FUN_005834A0` (`0x5834A0`) to evaluate a shot and `FUN_0058BF60` (`0x58BF60`) to simulate
   the candidate.
8. Copy the winner back into the shot structure, update the aim/world
   (`FUN_0054A260`, `FUN_00582260`), store `fStack_148` in `player + 0x984`, and print the
   `ComSetShotInput` timing line.

The full 827-line decompilation contains several score/risk branches that are not individually
named here: the score/progress checks (`-4`, `-3`, `-2`, `-1`, `>= 0`), the auto/demo branch
(`0x51BC92 == 3`), the 9-hole mode branch (`0x51BC91 == 7`), and the assist branch
(`0x6CDAC5`). They are real code paths but their exact design intent is **Inferred**.

### 2a. Risk / score branches

The generator computes a progress difference and uses it to bias risk:

```c
iStack_270 = *FUN_00587CB0(player) -
             *(int *)(iRam006CD7B4 * 4 + player + 0x1084);
```

The decompiled branches then set the risk bias `fVar35` (which is applied to the power and the
aim angle) approximately as follows:

| `iStack_270` | Risk bias `fVar35` | Observed effect |
|---|---:|---|
| `< -4` | 1.5 | strong attack |
| `== -4` | 1.5 (same target) / 1.3 (different target) | attack |
| `== -3` | 1.5 (same target) / 0.2 (different target) | mixed |
| `== -2` | 0.65 (same target) / 0.0 | cautious |
| `== -1` | 0.0 or an angle-derived bias | context-dependent |
| `>= 0` | 0.0 / 0.2 | conservative |

`iRam006CD7B4` is the current-player index; `+0x1084` is the per-player progress slot. The
thresholds and the `fVar35` values are **Confirmed** from the decompiled branches; calling this
"score to par" or "risk" is **Inferred** because the exact semantics of the progress slot and
`FUN_00587CB0` are not proven. The bias is applied to `fStack_148` (power) and through
`FUN_0058D980` to the aim; the spin field `fStack_144` is separately clamped.

## 3. `FUN_0058AA60` — landing-area and club search

`FUN_0058AA60` (`0x58AA60`, 559 decompiled lines) is the target/club chooser used by the CPU
generator (its only confirmed caller is `FUN_005882E0`). It:

- Seeds the target from the pin/current target (`fRam0053B140..14C`), then computes the vector
  and distance from the ball object (`+0x12AC`, positions `+0x60/+0x64/+0x68/+0x6C`).
- Iterates club values, using `FUN_0058AA10` (`0x58AA10` → `FUN_00582D50` `0x582D50`) for the
  carry distance. The club distance table is `DAT_00688780 + club*0x18`; `club-distance.csv`
  records all 14 rows (210.312 m down to 30.48 m). Putter club `0x0D` has special distances
  (12.192 m / 21.336 m) and lies adjust the normal values.
- Uses `FUN_0056B320` (`0x56B320`) for the per-hole club/limit byte at
  `0x6CD7B0 + 0x513/0x514` (role Inferred).
- Tests candidate aim offsets from `DAT_00688D80` and `DAT_00688E30` with `FUN_0058BF60`
  (`0x58BF60`, candidate shot simulation) and `FUN_0058D260` (`0x58D260`, target-area/collision
  check). The nearest valid candidate wins; if none is valid it falls back to the pin/average
  target.
- Uses the per-character special-shot gates `FUN_005880A0` (`0x5880A0`, character byte `+0x1B`)
  and `FUN_00588120` (`0x588120`, character byte `+0x1C`), the candidate-count helper
  `FUN_005881A0` (`0x5881A0`, returns 5 or 3), and the assist gate
  `FUN_00588080` (`0x588080`, `0x51BCB4 & 0x10`).

The actual candidate scoring is concrete and **not** a weighted hazard table:

- Five shot-option bits at GAME `0x688D80`: `0x0000, 0x0004, 0x0008, 0x0014, 0x0018`.
  `FUN_005881A0` returns 5 when special A is on and 3 otherwise, so the last two bits are
  special-path candidates.
- Four 12-byte aim/test entries at GAME `0x688E30`:
  `(-9°, +3°, 24)`, `(+9°, -3°, 24)`, `(-60°, -3°, 41)`, `(+60°, +3°, 41)`.
  `FUN_0058AA60:441` selects two entries per pass; `FUN_0058BF60` simulates each.
- `FUN_0058D700` rejects invalid candidates. Among valid results, the code keeps the smallest
  planar distance to the pin (`0x53B140..14C`); `FUN_0058AA60:260-310` shows the comparison.
- Target distance is floored at `0.01` (`0x688E28`) and target power is clamped at `1.0`
  (`0x688E60`).
- The outer pass count is 3 when `player+0x1080 == 0` and 10 otherwise
  (`FUN_005882E0:280/288`). `FUN_00588080` adds a pass when `0x51BCB4 & 0x10` is clear.

`target-scoring.csv` records the bits, pairs, clamps, and metric. Calling this a
hazard-weighted score would be wrong: no such weight table was found.

The `Target Area not found!` string at GAME `0x6C2170` is referenced by
`FUN_005ACD50` (`0x5ACD50`), the constructor for a 0x220-byte target-area object with vtable
pointers `0x1F48F0`, `0x1F4E30`, `0x1F5940` and `0x1F2070`. That object is the target-area
subsystem; the exact class/method names are **Unresolved**, but the constructor and string are
**Confirmed**.

## 4. Helper map

| Address | Routine | Role | Confidence |
|---|---|---|---|
| `0x560C70` | `FUN_00560C70` | per-stroke state machine; CPU branch calls the generator | Confirmed call/branch |
| `0x55E2C0` | `FUN_0055E2C0` | round event loop; event `0x09` calls the CPU init wrapper | Confirmed call; event role Inferred |
| `0x5881D0` | `FUN_005881D0` | CPU init: `+0x1080`, `+0x110C|=3`, score seed, call generator | Confirmed code |
| `0x5882E0` | `FUN_005882E0` | `ComSetShotInput` shot generator | Confirmed name/code |
| `0x58AA60` | `FUN_0058AA60` | landing-area/club search | Confirmed callers/behavior; internals partly Inferred |
| `0x58AA10` | `FUN_0058AA10` | carry multiplier: `FUN_00582D50() * (0x6CD99C+0x6CD9A0)/200` | Confirmed formula; field roles Unresolved |
| `0x582D50` | `FUN_00582D50` | club-distance table `0x688780 + club*0x18`, putter/lie modifiers | Confirmed code; table semantics Inferred |
| `0x58D700` | `FUN_0058D700` | target/aim validity test | Confirmed call; internals partly mapped |
| `0x58D980` | `FUN_0058D980` | set aim angle, test collision target | Confirmed code |
| `0x58DAC0` | `FUN_0058DAC0` | adjust club/power for lie | Confirmed code |
| `0x58BF60` | `FUN_0058BF60` | candidate-shot simulation | Confirmed call; internals not fully mapped |
| `0x58D260` | `FUN_0058D260` | target-area/collision validation | Confirmed call; name Inferred |
| `0x5834A0` | `FUN_005834A0` | evaluate a shot candidate | Confirmed call; internals not fully mapped |
| `0x5880A0` | `FUN_005880A0` | character byte +0x1B special-shot gate | Confirmed byte; role Inferred |
| `0x588120` | `FUN_00588120` | character byte +0x1C special-shot gate | Confirmed byte; role Inferred |
| `0x5881A0` | `FUN_005881A0` | returns candidate count 5 or 3 | Confirmed code |
| `0x588080` | `FUN_00588080` | `0x51BCB4 & 0x10` assist gate | Confirmed code; role Inferred |
| `0x588010` | `FUN_00588010` | 7-entry shot-type allowlist at `0x6BF5D0`; used by candidate simulation/trajectory copy | Confirmed; not caddie |
| `0x5782C0` | `FUN_005782C0` | VS preset normal/hard selector | Confirmed code |
| `0x5787D0` | `FUN_005787D0` | tournament stage participant setup | Confirmed call from 08/09 work |
| `0x58FE00` | `FUN_0058FE00` | unlock-all loops (not AI) | Confirmed, contextual |

## 4a. Wind, lie and green handling

These are the confirmed data paths behind the AI's environmental adjustment; the exact field
names are not all proven.

- **Lie/terrain:** `FUN_0058AA60` calls `FUN_0058DAC0`, which switches on `player[0x988]`
  (the byte copied from `FUN_0064D6A0`) for cases 0–5 and adjusts the shot type/club. The
  putter club `0x0D` has explicit 12.192 m / 21.336 m distances in `FUN_00582D50`; shot types
  3/4/1 also modify the normal club distance. **Confirmed code; field/lie labels Inferred.**
- **Club distance:** `FUN_00582D50` reads `DAT_00688780 + club*0x18`, then applies
  `FUN_00581800(player+0x110C)` and lie/shot-type special cases. **Confirmed.**
- **Aim angle:** `FUN_0058AA60` calls `FUN_0058D980(-player[0x1170] * 0.017453292, ...)` to
  rotate the target. `player+0x1170` is an angle-like float; whether it is wind direction,
  camera yaw or a swing-plane value is **Unresolved**. The code path is **Confirmed**.
- **Global distance modifiers:** `FUN_0058AA10` multiplies the club distance by
  `(0x6CD99C + 0x6CD9A0) / 200.0`. The two fields are global; their meanings (character power,
  caddie bonus, weather, or difficulty) are **Unresolved**.
- **Green/putt:** the target search handles the putter club and the low-power shot types; no
  separate green-reading AI table or routine was found. The club-distance special case and
  the `0x988` lie switch are the only confirmed green/putt adjustments. **Inferred.**

## 5. Per-character record: stats and AI tail

**Correction:** there is no independent 24 × 0x20 table at SYSTEM `0x363120`.
`0x363120 + id*0x20` equals `0x363110 + id*0x20 + 0x10`, so a 0x20-byte read crosses into
character `id+1`. The five floats are the character's Power/Control/Impact/Spin/Curve fields;
the CPU-only bytes are the tail of the `0x363110` record.

| Offset | Type | Consumer | Observed | Reading | Confidence |
|---:|---|---|---|---|---|
| `+0x00` | f32 | `FUN_00581800` | 0.98–1.17 | Power | Confirmed |
| `+0x04` | f32 | `FUN_00582A20` | 0.60–1.30 | Control | Confirmed |
| `+0x08` | f32 | `FUN_00581960` | 0.75–1.25 | Impact | Confirmed field; label Inferred |
| `+0x0C` | f32 | `FUN_00584160` | 0.95–1.20 | Spin | Confirmed field; label Inferred |
| `+0x10` | f32 | `FUN_00584160` | 0.60–1.20 | Curve modifier | Confirmed |
| `+0x14` | s8 | `FUN_00584160` | -1/0/1 | Dispersion bias ×0x28, sign from `0x6CDAC5` | Inferred role |
| `+0x15` | s8 | `FUN_00582A20` | -1/0/1 | Case-code control 8–11: negative ×1.3, positive ×0.5 | Inferred role |
| `+0x16` | s8 | `FUN_00582A20` | -1/0/1 | Case-code control 12–15: negative ×1.3, positive ×0.5 | Inferred role |
| `+0x17` | s8 | none found | -1/0/1 | Unresolved | Unresolved |
| `+0x18` | u8 | none found | 0 | Unresolved | Unresolved |
| `+0x19` | s8 | `FUN_00559400`; `FUN_00577F80` | 8–15 | Skill seed → `0x51BD00` | Confirmed |
| `+0x1A` | u8 | none found | 0–2 | Unresolved | Unresolved |
| `+0x1B` | u8 | `FUN_005880A0` | 0–2 | Special A gate | Confirmed byte; label Inferred |
| `+0x1C` | u8 | `FUN_00588120` | 0/2 | Special B gate | Confirmed byte; label Inferred |
| `+0x1D` | u8 | `FUN_005882E0` | 0/1 | Power-jitter formula | Confirmed byte; label Inferred |
| `+0x1E` | u8 | none found | 0–2 | Unresolved | Unresolved |
| `+0x1F` | u8 | none found | 0–2 | Unresolved | Unresolved |

`ai-profiles.csv` carries all 24 rows with the five floats, signed tail bytes, skill and
AI bytes, raw record, and confidence. `profile-fields.csv` is the complete field map.
Character names/IDs come from `03-characters/characters.csv`; the record bytes are in
`SYSTEM.BIN`.

**AI skill bonus:** `FUN_00577F80` writes
`0x51BD00 = signed char [0x363129 + char*0x20] + DAT_006BDD18[participant+3]`.
`DAT_006BDD18` is `[0,2,4]`. The participant `+3` writer is **Unresolved**; the table and
consumer are **Confirmed**.

## 6. Difficulty and encounter controls

- **VS normal/hard:** `FUN_005782C0` reads preset index `0x51BAB8` and the 16-byte records at
  OFFMN `0x5BE530`. Indices `0..0x13` are normal: `0x51BA62=1`, `0x51BA6E=10`. Indices
  `0x14..0x27` are hard: `0x51BA62=3`, `0x51BA6E=11`. **Confirmed code.** The 40 preset rows
  are in `../08-encounters/vs-presets.csv`.
- **`+0x1080` is an input latch, not a stage field:** `FUN_005881D0` stores `param_2` there;
  event `0x09` passes `FUN_0029E230(0,3) < 0`. `FUN_0029E230` reads
  `0x50EE44 + port*0x1D0 + button*4`, i.e. controller state. The 3-pass/10-pass effect is
  **Confirmed**; the exact button meaning is **Unresolved**.
- **AI level bonus:** `DAT_006BDD18[participant+3]` adds 0/2/4 to the character skill seed.
  The table and consumer are **Confirmed**; participant `+3` writer **Unresolved**.
- **Auto/demo:** `0x51BC92 == 3` randomizes player setup and adds shot perturbations; the
  `0x6CD960` demo flag skips target-window updates. **Confirmed branches, role Inferred.**
- **Dispersion/assist:** `0x6CDAC5` flips the `+0x14` dispersion sign and changes shot-option
  bits 0x4/0x8; `FUN_00588080` gates an extra pass on `0x51BCB4 & 0x10`. **Confirmed branches,
  role Inferred.**
- **Tournament:** the 10 stages use SYSTEM `0x364E7C` (stride `0x14`); `FUN_005787D0` selects
  course/season and the featured participant. No stage-indexed AI profile or search-depth
  field was found. **Confirmed negative; same generator.**
- **Caddie advice:** no caddie-indexed decision routine was found. `FUN_00588010`/`0x6BF5D0`
  is a **shot-type allowlist** `[1,4,11,14,15,16,43]` used by candidate simulation
  (`FUN_0058BF60`) and trajectory copy (`FUN_0058D5E0`), not caddie data. The 04-caddies
  text/voice layer is confirmed; whether any UI advice changes club/aim is **Unresolved**, and
  there is no evidence for an AI caddie.

## 7. What this does not prove

- `+0x14`, `+0x15`, `+0x16`, `+0x1A`, `+0x1E` and `+0x1F` byte roles are inferred or
  unresolved; do not promote them to named personality stats without a consumer.
- `+0x1080` is confirmed to come from controller state, but the specific button/gesture is not
  named. Do not call it “hard mode” without a live input trace.
- Target selection is nearest-valid-to-pin; it is not proven to be the designers' full
  strategic model. Green/putt special cases and wind remain only partly mapped.
- No per-stage AI table and no caddie decision routine were found. Those are negative
  findings over the decompiled code, not proof about UI-only advice.
- The 40 VS presets and 10 tournament stages are sibling 08/09 inventories; this document only
  maps the AI/difficulty consumers.
- No game run or live capture was used. All statements are static.

## 8. Reproduce

```bash
cd docs/superpowers/re/18-ai
py -3 tools/extract_ai_profiles.py
```

Expected: `record base: 0x363110 stride: 0x20`, `skill_byte_19 range: 8 15`,
`special_a_1b values: [0, 1, 2]`, `special_b_1c values: [0, 2]`,
`power_jitter_1d values: [0, 1]`, exit 0. The extractor reads `SYSTEM.BIN` read-only and
asserts 24 records and sane 0.5–1.5 floats.
