# Live captures — 2026-12-08 batch

First live capture wave run under the static gate. One harness, one session, eight
runs; every run produced a full 32 MiB RDRAM dump, a screenshot and a parsed field
manifest. No disc write, no guest patch, no commit.

## Provenance

| Item | Value |
|---|---|
| Executable | `port/work/clean/build-slot-callback/Release/HotShotsRemastered.exe` |
| Executable SHA-256 | `f3b45f03f17f1b812bbd38d8a823b2bee967cae0efb51d444fde4e6cc60e754a` |
| Boot | `SCUS_974.01`, SHA-256 `f6b95050d44626a5a2bbe1fb67f84201ed4304802abb150769b6974b332b66b9` |
| Disc | `Hot Shots Golf Fore!.iso`, SHA-256 `dab7a9feb4cbd2521a3355a071759b473f4771a795120a36925479acbea667c5` |
| CD root | `hotshots-disc` tree (the M1 path) |
| Cards | seeded `mc0`/`mc1` from `port/work/clean/fps-cmsar-swing-attribution` |
| Harness | `docs/superpowers/re/tools/live_capture.py` |
| Output | `port/work/live-captures-20261208/<capture>/{rdram.bin,frame.png,fields.json,run.log}` |

## Captures

| Capture | Input ticks | Dump at | What the frame shows | Live state |
|---|---|---|---|---|
| `menu-hub` | 739…2244 | 70 s | Title screen (New Game / Continue / Online) | no gameplay objects |
| `tour-a` | 739…1960 + 2×down | 85 s | Load — “Select play data to be loaded” | no gameplay objects |
| `tour-b` | 739…2740 + 2×down | 95 s | Load with the profile preview (Rookie, HSG Sub-rank 1) | no gameplay objects |
| `hub-menu` | 739…1910 | 108 s | In-game, hole 9 board | meter state 2, `+0x114=8` |
| `settings` | 739…2244 | 122 s | Pre-round scorecard: **Stroke 18 Hole Match, Wild Green C.C., Par 72**, 1P Allan / 2P Mike / 3P Regis | meter state 2, `+0x114=8` |
| `tee-armed` | full baseline (…3940) | 170 s | Tee HUD, PAR 4 403y, 1st Stroke, 1W, 265y | meter state 8, `+0x114=34`, `+0x68=34` |
| `flight` | full baseline (…3940) | 176 s | Same tee HUD, mid downswing | meter state 5, power 1.0 / max 56.0 |
| `pause` | baseline + `start` @4200 | 160 s | Tee HUD, no visible pause menu | meter state 2, `+0x114=0` |

The two `tour-*` probes were aimed at a mode-select list that does not exist on this
path: the seeded profile **resumes an in-progress round**, so the title’s flow goes
profile → scorecard → tee with no mode menu. `mode@0x51BC91` is `0` in every capture,
and `0x51BACC`/the `0x51BAC0` record are all zero — still no Tournament (mode 6) data.

## Extracted values

| Field | menu-hub | hub-menu | settings | tee-armed | flight | pause |
|---|---|---|---|---|---|---|
| `0x51BC90..93` | `00 00 00 00` | `00 00 03 03` | `00 00 03 03` | `00 00 03 04` | `00 00 03 04` | `00 00 03 04` |
| `0x51BC91` mode | 0 | 0 | 0 | 0 | 0 | 0 |
| `0x51BACC` event index | 0 | 0 | 0 | 0 | 0 | 0 |
| `0x51BA42` board count | 1 | 1 | 1 | 1 | 1 | 1 |
| `0x51BCE0` round count | 1 | 1 | 1 | 1 | 1 | 1 |
| `0x513370..73` | `12 00 12 00` | `12 00 12 00` | `12 00 12 00` | `12 00 12 00` | `12 00 12 00` | `12 00 12 00` |
| `0x513371` 0.5 m flag | 0 | 0 | 0 | 0 | 0 | 0 |
| `0x51C030` progress bits | 00… | 00… | 00… | 00… | 00… | 00… |
| `0x51C03B` | 5 | 5 | 5 | 5 | 5 | 5 |
| `0x6D0C48` ball object | 0 | `0x00C179F0` | `0x00C179F0` | `0x00C1DEF0` | `0x00C1DEF0` | `0x00C1DEF0` |
| ball `+0x44` meter | – | `0x00C17A50` | `0x00C17A50` | `0x00C1DF50` | `0x00C1DF50` | `0x00C1DF50` |
| meter `+0x30` class | – | `0x001F7100` | `0x001F7100` | `0x001F7100` | `0x001F7100` | `0x001F7100` |
| meter `+0x40` state | – | 2 | 2 | 8 | 5 | 2 |
| meter `+0x48` max power | – | 56.0 | 56.0 | 56.0 | 56.0 | 56.0 |
| meter `+0x68` action | – | 0 | 0 | 34 | 0 | 0 |
| meter `+0x94` power | – | 0.0 | 0.0 | 0.0 | 1.0 | 0.0 |
| meter `+0x114` | – | 8 | 8 | 34 | 0 | 0 |
| club index `+0x41` | – | 0 (1W) | 0 (1W) | 0 (1W) | 0 (1W) | 0 (1W) |

Runtime tables read from the same dumps:

- `0x687B20`: `2.9e-05`, `0.9902`, `0.1200`, `60.0`, `0.0` — populated live.
- `0x6BACC0`: third dword `1`, rest zero.
- `0x6BAC24` sample count: `5`.
- `0x68B520` 27-dword club record: **all zero except dword 15 = `0xFFFF` and
  dword 17 = `0x01000000`**, identical at state 5 and state 8.

## What this settles

- **`GAP-STATE-01` object identity, live:** `0x6D0C48` → ball; `ball+0x44` → the
  meter object, allocated exactly `0x60` after the ball; its `+0x30` is `0x1F7100`.
  The class word observed live matches the static `FUN_0064D360` constructor.
- **`GAP-STATE-03` field is written at runtime:** `+0x114` is non-zero (`8` at the
  armed state, `34` at the result state) and equals `+0x68` where the meter copies
  it. Values differ between runs at the same state, so the record it is imported
  from is not constant per club — the meaning is still open.
- **`GAP-SIM-02` constants:** the `0x687B20` float set is live, but the `0x68B520`
  27-dword record stays empty during a full swing and after impact, so that table is
  not the per-shot club record on this path.
- **`GAP-HOLE-03` cell flag:** `0x513371 = 0` on Wild Green C.C., consistent with the
  1.3 m cell for courses 1–13.
- **`GAP-PROG-01`:** this profile has no `0x51C030` bits set, so it cannot supply the
  bit meanings; `0x51C03B = 5` is constant across every screen.
- **`GAP-M2-01` remains open:** no capture reached `0x51BC91 = 6`. The block is
  `00 00 03 0x` throughout, and the tournament record stays zero.

## Why mode 6 was not reached

The seeded memory card contains an **in-progress 3-player Stroke round** (hole 9,
Wild Green C.C.). Every boot path that uses it resumes that round: title → profile →
scorecard → tee. The mode-select list is never shown, so there is nothing to navigate
to Tournament. Reaching mode 6 needs one of:

1. a card whose profile has no in-progress round (the mode menu should then appear),
2. finishing or abandoning the saved round so the hub returns, or
3. the title’s New Game path with an empty slot (name entry is a text-input dead end
   for scripted ticks).

Until one of those exists, `GAP-M2-01` stays a live-evidence gap and the 128
`PVMNT*.XB` assets stay unmapped.

## Re-running

```bash
py -3 docs/superpowers/re/tools/live_capture.py --all
py -3 docs/superpowers/re/tools/live_capture.py --only tee-armed --only flight
py -3 docs/superpowers/re/tools/live_capture.py --parse-only tee-armed
```

Each run writes `fields.json`; `--parse-only` re-extracts without booting the game.
