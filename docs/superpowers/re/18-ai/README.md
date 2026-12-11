# 18 — CPU golfer / opponent AI

**Status:** the CPU shot pipeline is mapped, the character/AI record layout is corrected,
with `GAP-AI-01` resolved and `GAP-AI-02` narrowed to concrete negatives. There is **no
separate 24 × 0x20 AI float table**: `0x363120 + id*0x20` is the second half of the
`0x363110` character record and overlaps the next character. The five floats are the
character's Power/Control/Impact/Spin/Curve fields; the CPU-only bytes are the record tail at
`+0x19..+0x1F`. `0x6BF5D0` is a trajectory shot-type allowlist, not a caddie/advice table.

**Gap status:** `GAP-AI-01` is resolved as a correction/negative: there is no independent
five-float AI table, and the real record/consumers are now mapped. `GAP-AI-02` is narrowed:
the caddie candidate is eliminated, no per-stage AI table was found, and target scoring is
mapped to the nearest valid candidate; caddie club/aim advice remains unresolved.

No game, replay, screenshot, emulator, build, or live capture was used.

## Headline

| Item | Count / address | Confidence |
|---|---|---|
| Character/AI records | 24 × 0x20 at SYSTEM `0x363110` | **Confirmed** layout; stats confirmed; AI tail roles partly **Inferred** |
| CPU shot generator | `FUN_005882E0` (`ComSetShotInput`) | **Confirmed** name/path |
| AI search-depth latch | `player+0x1080`, set by `FUN_005881D0` from `FUN_0029E230(0,3) < 0` | **Confirmed** input-latched source; button meaning **Unresolved** |
| AI skill bonus | `DAT_006BDD18` `[0,2,4]` indexed by participant `+0x3` | **Confirmed** code/table; participant writer **Unresolved** |
| Target search | nearest valid candidate to pin, 3/5 option bits, 3/10 outer passes | **Confirmed** code; design label **Inferred** |
| Caddie decision routine | none found | **Confirmed negative** for GAME decision code; UI/voice-only behavior **Unresolved** |
| Per-stage AI table | none found | **Confirmed negative**; stage selects course/field, not search depth |

## The pipeline

`FUN_00560C70` detects a CPU-controlled participant (`+0x110C & 1`) and calls
`FUN_005882E0` (`ComSetShotInput`). The generator reads the character record selected by
`player+0x1110`, calls `FUN_0058AA60` for a landing target and club, uses
`FUN_0058AA10`/`FUN_00582D50` for carry, validates with `FUN_0058D700`/`D980`/`DAC0`, and
simulates candidates with `FUN_0058BF60`. The winner is written back to the shot object.

A second CPU entry is the round event `0x09` in `FUN_0055E2C0`; it calls
`FUN_005881D0(player, FUN_0029E230(0,3) < 0)`. That sets `+0x1080`, marks the participant
CPU/active, seeds `+0x1084`, and calls the generator.

## Corrected record layout

The 24 character records are at SYSTEM `0x363110`, stride `0x20`. GAME code that appears to
use a table at `0x363120 + id*0x20` is reading offset `+0x10` of character `id`; the old
"separate AI table" reading crossed into character `id+1`.

| Offset | Type | Meaning | Consumer | Confidence |
|---:|---|---|---|---|
| `+0x00` | f32 | Power | `FUN_00581800` | Confirmed |
| `+0x04` | f32 | Control | `FUN_00582A20` | Confirmed |
| `+0x08` | f32 | Impact | `FUN_00581960` | Confirmed field; label Inferred |
| `+0x0C` | f32 | Spin | `FUN_00584160` | Confirmed field; label Inferred |
| `+0x10` | f32 | Curve modifier | `FUN_00584160` | Confirmed |
| `+0x14` | s8 | Dispersion bias | `FUN_00584160` (`*0x28`, sign from `0x6CDAC5`) | Inferred role |
| `+0x15` | s8 | Case-code control 8–11 | `FUN_00582A20`: negative ×1.3, positive ×0.5 | Inferred role |
| `+0x16` | s8 | Case-code control 12–15 | `FUN_00582A20`: negative ×1.3, positive ×0.5 | Inferred role |
| `+0x17` | s8 | Unresolved | none found | Unresolved |
| `+0x18` | u8 | Unresolved; zero in all 24 | none found | Unresolved |
| `+0x19` | s8 | Skill seed, 8–15 | `FUN_00559400` → `0x51BD00`; `FUN_00577F80` adds `DAT_006BDD18[participant+3]` | Confirmed |
| `+0x1A` | u8 | Unresolved; 0–2 | none found | Unresolved |
| `+0x1B` | u8 | Special A: 0 off / 1 CPU-gated / 2 on | `FUN_005880A0` | Confirmed byte; label Inferred |
| `+0x1C` | u8 | Special B: 0 off / 1 CPU-gated / 2 on | `FUN_00588120` | Confirmed byte; label Inferred |
| `+0x1D` | u8 | Power-jitter: 0 fixed 0.3 / 1 remaining | `FUN_005882E0` | Confirmed byte; label Inferred |
| `+0x1E` | u8 | Unresolved; 0–2 | none found | Unresolved |
| `+0x1F` | u8 | Unresolved; 0–2 | none found | Unresolved |

`ai-profiles.csv` carries all 24 records with these fields; `profile-fields.csv` is the
field/consumer table above.

## Target and club selection

`FUN_0058AA60` is the target/club chooser. It seeds the target from the pin/current target,
computes the vector and distance from the player's ball object, and tests candidate shot
option bits. The five bits are at GAME `0x688D80`: `0x0000, 0x0004, 0x0008, 0x0014, 0x0018`.
`FUN_005881A0` returns 3 candidates normally and 5 when special A is on.

The aim/test pairs are at GAME `0x688E30`, four 12-byte entries:

| Index | Angle | Secondary | Mode |
|---:|---:|---:|---:|
| 0 | -0.15708 rad (-9°) | +0.05236 (+3°) | 24 |
| 1 | +0.15708 rad (+9°) | -0.05236 (-3°) | 24 |
| 2 | -1.04720 rad (-60°) | -0.05236 (-3°) | 41 |
| 3 | +1.04720 rad (+60°) | +0.05236 (+3°) | 41 |

`FUN_0058BF60` simulates each pair; `FUN_0058D700` validates it. The winner is the
**nearest valid landing point to the pin** (`0x53B140..14C`), not a weighted hazard score.
The target-distance floor is `0.01` (`0x688E28`); target power is clamped to `1.0`
(`0x688E60`). `target-scoring.csv` records the table.

The outer search count is 3 when `player+0x1080 == 0` and 10 when it is nonzero
(`FUN_005882E0:280/288`). `FUN_00588080` allows an extra pass when `0x51BCB4 & 0x10` is
clear. These are real code paths; calling the 10-pass path “hard mode” is **Inferred**, not a
proven difficulty label.

## Difficulty and encounter context

- **`+0x1080` source:** `FUN_005881D0` stores `param_2` there; the event-`0x09` caller passes
  `FUN_0029E230(0,3) < 0`. `FUN_0029E230` reads the controller-state table at
  `0x50EE44 + port*0x1D0 + button*4`. It is therefore an **input latch**, not a tournament
  stage field. The exact button/meaning remains **Unresolved**.
- **AI skill bonus:** `FUN_00577F80` sets `0x51BD00` to the character skill byte plus
  `DAT_006BDD18[participant+3]`. That table is `[0,2,4]`. The writer of participant `+3` is
  **Unresolved**, but the bonus table and consumer are confirmed.
- **VS normal/hard:** `FUN_005782C0` splits the 40 presets at index `0x13` and sets
  `0x51BA62`/`0x51BA6E` to `1/10` or `3/11`.
- **Tournament stages:** the 10 records at SYSTEM `0x364E7C` (stride `0x14`) select course,
  season/field and featured participant. No stage-indexed AI profile or search-depth field
  was found; the same generator runs.
- **Caddie advice:** `FUN_00588010`/`0x6BF5D0` is a trajectory **shot-type allowlist**
  (`1,4,11,14,15,16,43`), used by `FUN_0058BF60` and `FUN_0058D5E0`. It is not caddie data.
  No caddie-indexed decision routine was found. The 04-caddies text/voice remains the only
  confirmed caddie layer; whether “advice” changes club/aim is **Unresolved**, but there is
  no evidence for an AI caddie.

## Files

| File | Contents |
|---|---|
| `ai-profiles.csv` | 24 character records: five stats, curve, signed tail bytes, AI bytes, raw record |
| `profile-fields.csv` | offset/type/consumer map for every field |
| `difficulty-map.csv` | VS, input latch, AI level, special flags, shot-type allowlist, stage/caddie status |
| `target-scoring.csv` | option-bit table, aim pairs, search depth, selection metric |
| `club-distance.csv` | 14-row base club table at `0x688780`, consumed by `FUN_00582D50`/`FUN_0058AA10` |
| `routines.md` | full pipeline, helper map, evidence and unresolved branches |
| `tools/extract_ai_profiles.py` | read-only SYSTEM extractor; asserts 24 records and sane floats |

## Reproduce

```bash
cd docs/superpowers/re/18-ai
py -3 tools/extract_ai_profiles.py
```

Expected:

```text
record base: 0x363110 stride: 0x20
skill_byte_19 range: 8 15
special_a_1b values: [0, 1, 2]
special_b_1c values: [0, 2]
power_jitter_1d values: [0, 1]
```

Exit 0. The script reads `SYSTEM.BIN` and `03-characters/characters.csv`; it writes only
`18-ai/ai-profiles.csv`.

## Boundary

- No game execution, replay, screenshot, build tree, or shared file was touched.
- No copyrighted payload is included; `record_hex` is a derived 32-byte numeric row.
- Sibling 03/04/08/09 inventories are cited, not edited.

## Gaps owned

GAP-AI-02 (P2), GAP-CADDIE-03 (P2) - register: `../00-index/gaps.md`.
