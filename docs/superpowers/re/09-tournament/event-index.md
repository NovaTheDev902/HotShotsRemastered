# Tournament event index — static trace

Scope: static disc/decompile evidence only. No game, replay, screenshot, emulator, input
schedule, build, or FPS run. GAME/MENU load at `0x53CD80`, SYSTEM at `0x22CC80`, OFFMN/ONMN at
`0x55FB80`.

## Confirmed reads

`GAME/PVMNT000.XB` through `PVMNT127.XB` exist; each has one entry
`data\msg\prvw\Zenkoku_Title\sztitle_<id>.tm2`, a Japanese title image. GAME
`FUN_00662190` uses `0x51BACC` to build `game/pvmnt%03d.xb` and the title path only
when `0x51BC91 == 6`. SYSTEM `FUN_0016EDD0` reads the same field for the boot preview,
and SYSTEM `FUN_002C0590` reads it for a mode-6 result-screen image.

`tools/scan_event_index.py` decodes the images as **MIPS64/R5900**, not MIPS32. This matters:
the earlier MIPS32 scan stopped at the first `sd` instruction. The current scan resolves every
literal `lui`/`addiu`/`ori` base and reports all accesses in `0x51BAC0..0x51BB20`:

```text
tracked 0x0051BAC0..0x0051BB20: accesses=16 reads=14 writes=2
GAME   0x006634B0 read  lw  0x0051BACC
SYSTEM 0x002C0E38 read  lw  0x0051BACC
GAME   0x0066F208 read  lbu 0x0051BAC8
GAME   0x0066F2E4 read  lbu 0x0051BAC8
SYSTEM 0x002C7B6C read  lbu 0x0051BAC8
SYSTEM 0x002C7C50 read  lbu 0x0051BAC8
SYSTEM 0x002B76AC read  lbu 0x0051BAC5
OFFMN  0x0059A8C4 read  lbu 0x0051BAC5
OFFMN  0x00577E10 read  lw  0x0051BB00
OFFMN  0x0059A88C read  lw  0x0051BB00
OFFMN  0x0059A818 read  lbu 0x0051BAF8
OFFMN  0x0059A8A8 read  lbu 0x0051BAFA
OFFMN  0x0059A8E0 read  lbu 0x0051BAF5
OFFMN  0x0059BD5C read  lw  0x0051BB20
OFFMN  0x0059CCFC write sw  0x0051BB20
OFFMN  0x0059CD34 write sw  0x0051BB20
```

The two stores are the separate `0x51BB20` init/state field. **No instruction writes
`0x51BAC8` or `0x51BACC`.** The 0x58-byte record at `0x51BAC0` is zeroed by SYSTEM
`FUN_002E1A30` (`memset(&DAT_0051BAC0, 0, 0x58)`), but no scalar store or literal
record-copy destination repairs the event index afterward.

Full machine-readable trace: [`event-index-access.csv`](event-index-access.csv).

## Stage configuration is a separate, proven table

The only static tournament course/season/tee table found is **stage-level**, not event-level.
OFFMN `FUN_005816D0` reads `0x364E7C + n*0x14`, where `n` is the one-based stage index
(stage 0 = table index 1 at `0x364E90`). The first three bytes are copied to
`0x51BCD0`/`0x51BCD2`/`0x51BCD3`:

| Stage | Table address | Course setting | Season | Tee |
|---|---|---:|---:|---:|
| Rookie | `0x00364E90` | 10 (Fujizakura C.C.) | 0 | 0 |
| Student | `0x00364EA4` | 1 (Aloha Beach Resort) | 1 | 0 |
| National Amateur | `0x00364EB8` | 8 (Silk Road Classic) | 2 | 0 |
| World Amateur | `0x00364ECC` | 2 (Western Valley C.C.) | 3 | 0 |
| Pro | `0x00364EE0` | 9 (Blue Lagoon C.C.) | 1 | 1 |
| Seeded Pro | `0x00364EF4` | 3 (Bagpipe Classic) | 2 | 1 |
| National Champion | `0x00364F08` | 7 (Wild Green C.C.) | 0 | 1 |
| Major | `0x00364F1C` | 4 (United Forest G.C.) | 1 | 1 |
| World Star | `0x00364F30` | 6 (Day Dream G.C.) | 3 | 1 |
| King | `0x00364F44` | table-end/sentinel; no explicit row | — | — |

`tools/extract_stage_config.py` requires this 0x14-byte table to be byte-identical in
`tourcshot2.rdram`, `tourdown2.rdram` and `tourtee.rdram` and writes
[`stage-config.csv`](stage-config.csv). This table cannot be projected onto the 128
`PVMNT` titles without an event→stage field, which does not exist in the six images.

## What this means

- The 128 title assets are confirmed, but no static writer chooses index 1..127. In every
  existing dump the field is 0. This is stronger than “the writer is indirect”: all literal
  scalar stores and all direct record references are exhausted, and the one clear call is a
  `memset`, not a copy of event data.
- The 128 rows in `events.csv` must keep `course`, `season_setting`, `tee_setting`, `stage`,
  `holes`, `field`, and `reward` blank. The status columns say `Unresolved` explicitly.
  Copying the stage-level course/season/tee into all 128 rows would invent an event mapping.
- The stage table is usable as a separate `stage-config.csv`, not as an event table.
- A live mode-6 capture remains useful only to observe whether the field ever becomes nonzero;
  it is outside this static wave and would not replace a missing writer.

## Bulk-copy/DMA/`memcpy` trace — closed, negative

This closes the hypothesis left by the previous wave: that a bulk transfer, not a scalar
store, populates the record. `tools/trace_event_record.py` decodes every code word of all
**eight** shipped images — the six `MWo3` overlays plus the boot ELF `SCUS_974.01` (executable
`PT_LOAD` `0x00100000..0x001F8E00`) and `NTGUI2.ELF` — as MIPS64/R5900. It propagates
`lui`/`addiu`/`ori`/`addu`/shift constants, checks every store whose effective address lands in
`0x51B000..0x51BC00` (including the `lui $at,0x52` + negative-displacement form the record's own
readers use), tracks a constant page plus an unknown index register, and flags every
DMA/VIF1/GIF/IPU register write that carries a window pointer.

```text
images=8 materialisations=30 window_stores=3398 record_stores=0 tainted_stores=46 call_args=8 dma_writes=79
```

- **No constant-base store exists anywhere in `0x51BAC0..0x51BB18`.** The only instructions that
  form the record base are two byte-identical resetters, both
  `memset(&DAT_0051bac0,0,0x58)`: SYSTEM `FUN_002e1a30` (`0x002E1B84`, called from `0x002E1A0C`
  inside the global-profile initializer `FUN_002e10e0`) and a second copy in SYSTEM's
  un-decompiled tail at `0x0036B2F0` (`jal 0x0011FE10` at `0x0036B348`; function-pointer word
  at `0x0036C2E8`). Neither writes an index.
- **Two index-relative stores overlap the record and neither reaches `+0xC`.** OFFMN
  `FUN_0059b070` fills an `0x12`-stride board at `0x51BA50` with the value 7; the eight-wide
  unrolled group (`addu $t1,$a0,$t0`, `$t0 += 0x90`) stores at `+6 … +0x84`, i.e. `0x51BAC2` and
  `0x51BAD4` when the index is 0. That path needs a player count > 8; the documented 1P–4P
  flows store 1, 2 or `selectedIndex+1`, and the single unbounded copy at `FUN_00593b50`
  (`+0x100`) is not proven to stay within 4. Even if it ran, it writes halfwords at `+2` and
  `+0x14`, never the index byte pair at `+0xC`.
- **No save-card or DMA transfer can supply the value.** The card serializer `FUN_00550DA0` and
  the inverse `FUN_0054F500` map exactly `0x51BE50..0x53AFE0`; the record sits `0x390` bytes
  below the lowest mapped byte, so no load range includes it. Every card-read destination is a
  `malloc(0x1F194)` work buffer, the 5×`0x7C` slot-header pointer at controller `+0x100`, or a
  controller field — never a static `0x51B…` address. None of the 79 DMA/VIF1/GIF/IPU register
  writes carries `0x51BAC0`. The boot ELF contains no `0x51B…` constant at all; its record reads
  use `lui $at,0x52; lbu -0x4538($at)` for `0x51BAC8` and are loads.

Consequence: `0x51BACC` (and its sibling byte `0x51BAC8`) are only ever read. Nothing in the
shipped code selects an event title, so a mode-6 reader can only observe 0 and therefore always
resolves `PVMNT000`. The 128 titles are orphaned assets in the retail flow, not rows of a table
that a further static trace could recover.

Evidence: [`tools/trace-event-record-report.txt`](tools/trace-event-record-report.txt) — the
full listing (materialisations, every window store, tainted-base candidates, call arguments and
DMA writes), regenerated by
`py -3 docs/superpowers/re/09-tournament/tools/trace_event_record.py`.

## What remains for GAP-TOUR-01

The writer question is answered: **there is no shipped writer**. No further static trace can
produce the event→course/season/tee mapping, because the data that would drive it does not
exist in the eight images. `GAP-TOUR-01` stays open — the 128 rows are still unmapped — but its
next action changes from “trace the bulk copy” to “record the negative”. Closing it needs a
non-code source (a design/schedule document) or a live write watchpoint on `0x51BACC`; the
latter is outside this static wave and would not by itself create a mapping. Do not infer an
event table from the stage table or from the title images.
