# Movie flow

All addresses are guest virtual addresses. SYSTEM loads at `0x22CC80`; MENU, GAME and MOVIE
load at `0x53CD80`; OFFMN loads at `0x55FB80`. Evidence is static: decompiled C, raw
instruction words, and PSS headers. No game or replay was run for this inventory.

## 1. Production movie table

`FUN_002B7710(movie_id)` is the production trigger API (SYSTEM):

```
FUN_002B7710(id):
    DAT_00517FC0 = 1
    FUN_002A84B0(DAT_00513D10, 0, 0)
    (&DAT_0051C03B)[id>>3] |= 1 << (id & 7)       // movie-seen/unlock bitmap
    DAT_0051BAA2 = id
    FUN_00122888(0x517F80, "host0:a/%s.pss", PTR_DAT_0032B180[id])
    FUN_0022D790(0x517F80)
```

`PTR_DAT_0032B180` is a three-entry `const char *` table:

| ID | Table entry | String | Queued CD path |
|---|---|---|---|
| 0 | `0x00364090` | `open` | `cdrom0:\A\OPEN.PSS;1` |
| 1 | `0x00364098` | `ed01` | `cdrom0:\A\ED01.PSS;1` |
| 2 | `0x003640A0` | `hanz` | `cdrom0:\A\HANZ.PSS;1` |
| — | `0x003640A8` | format | `host0:a/%s.pss` |

`FUN_0022D790` copies `cdrom0:\`, appends the input path after its `host0:` prefix,
converts `/` to `\`, upper-cases ASCII letters, appends `;1`, and writes the result to
`0x4F9BC0 + DAT_002F9790*0x40`. The queue count starts below zero, increments per request,
and clamps above one; a warning string at `0x331C60` is printed on overflow. The first
queued path is therefore at `0x4F9BC0`.

## 2. SYSTEM request loop

`SYSTEM entry 0x22CD00` owns the request queue. At `0x22D008`:

```
if (DAT_002F9790 >= 0) {
    FUN_0022DA40();
    FUN_001002A0("movie.bin", 0x53CD80);          // load MOVIE overlay
    thread = FUN_00238720("modules/cdvdstm.irx", ...);
    for (i = 0; i <= DAT_002F9790; ++i)
        func_0x0054D110(0x4F9BC0 + i*0x40);       // player entry
    FUN_002387D0(thread, ...);
    FUN_0022D980();
    DAT_002F9790 = -1;
}
```

The literal at `0x331B78` is `movie.bin`; `0x331B90` is `modules/cdvdstm.irx`. The MOVIE
overlay is loaded at `0x53CD80`; the player entry is `0x54D110`. The loop returns to the
SYSTEM/MENU state machine after all queued paths finish.

## 3. MOVIE player

`0x54D110` is the player entry. It is not a Ghidra function-map entry, but its raw prologue
and the SYSTEM call at `0x22D008` confirm the boundary; `install_native_movie.py` also hooks
exactly `0x54D110`.

| Address | Role | Evidence |
|---|---|---|
| `0x54D110` | player entry; receives a queued path pointer | raw prologue (`addiu sp,sp,-0xf0`; saves), SYSTEM `jal 0x54D110` at `0x22D008` |
| `0x54D410` | player main loop | `FUN_0054D410`: waits on state `FUN_0054C610`, pumps the ring, checks end |
| `0x54D730` | init: DMAC, five buffers, threads, GS/vblank, file open | `FUN_0054D730`; calls `FUN_0054B140` and `FUN_00121148("Can't open file %s")` at `0x551510` |
| `0x54B140` | path open: `cdrom0:`/`host0:` handling | `FUN_0054B140`; checks `:` and `;`, builds `%s:%s` / `%s%s` |
| `0x54B020` | ring-buffer position | `FUN_0054B020` |
| `0x54B460` | ring-buffer read | `FUN_0054B460` |
| `0x546B30` | PSS demux | native hook `sceMpegDemuxPssRing` |
| `0x542980` | RAW8 picture decode | native hook `sceMpegGetPictureRAW8` |
| `0x542A58` | end check | native hook `sceMpegIsEnd` |
| `0x546F30` | stream callback (audio preserved) | native hook calls `sceMpegAddStrCallback` when `a1 != 0` |
| `0x54A9D0` | vblank/present | native vblank hook |
| `0x54AB80` | second player thread | `FUN_0054D730` thread creation |
| `0x54AC30`, `0x548050`, `0x54DA40` | teardown | `FUN_0054D410` end path |
| `0x551F80` | active flag | native diagnostics |
| `0x551F88` | delivered-frame count | native diagnostics |
| `0x551FA0` | busy flag | native diagnostics |

`FUN_0054D410` also reads the pad (`0x50E950`) and cancels playback through
`FUN_0054C600` when `(pad word & 0x860) != 0` and `iRam005522C8 > 10`. The logical buttons
for mask `0x860` are not mapped in this workstream; the mask and frame guard are confirmed.

The player also contains split-screen layout helpers (`FUN_0053CE00`, `FUN_0053CF88`) for
the 1/2/4-player display arrangement; they are not the request trigger.

## 4. Call sites and triggers

Direct `jal 0x2B7710` sites found by scanning MENU.BIN and OFFMN.BIN:

| Overlay / site | Containing function | Argument | Static context | Interpretation |
|---|---|---|---|---|
| MENU `0x53F840` | `FUN_0053F7E0` case 1 | `2` (`a0=2`) | `param_2 != 1`: sets `bc78=1`, then queues HANZ; `param_2 == 1` moves to state 2 | state 1 attract/demo; **Inferred** |
| MENU `0x53F900` | `FUN_0053F7E0` case 2 | `0` (`a0=0`) | `param_2 == -1` idle, `sRam0051baa6 == 0` branch: sets `bc78=1`, queues OPEN; other idle values launch GAME (`bc80=1`) | state 2 idle/attract; **Inferred** |
| OFFMN `0x582D2C` | `FUN_005827E0` | `1` (`a0=1`) | `cRam0051bc9a != 0`, `bc90 == 2`: queues ED01, sets `bc78=8`, `bc80=0`, returns 1 | round-exit ending; **Confirmed call** |
| OFFMN `0x582D5C` | `FUN_005827E0` | `1` (raw `a0=1`) | `cRam0051bc9a != 0`, `bc90 == 1`: same return state; decompiler prints a no-arg call but the raw word is `24040001` before the `jal` | round-exit ending; **Inferred (raw a0=1)** |
| OFFMN `0x58E438` | `FUN_0058DD30` case `0xC` | variable `*(pbVar11+0x168)` | `*(pbVar11+0x144)==2`: queues the round record's movie ID, sets `bc78=7`, `bc80=0` | data-driven round-exit movie; **ID values Unresolved** |

`FUN_002B7710` additionally sets the seen bit in the `0x51C03B` bitmap and stores
`DAT_0051BAA2 = id`; these are the movie gallery/seen-state fields, not a separate trigger.

## 5. Debug / host movie list in MOVIE.BIN

The MOVIE overlay has a second, non-production name table:

| Address | Contents |
|---|---|
| `0x5514C0` | `OPEN.PSS` |
| `0x5514D0` | `ED01.PSS` |
| `0x5514E0` | `ED02.PSS` |
| `0x5514F0` | `PV01.PSS` |
| `0x551500` | `PV02.PSS` |
| `0x551510` | `Can't open file %s\n` |

Two pointer arrays reference these strings: `0x550CC0` (OPEN, ED01, ED02) and `0x550CD0`
(OPEN, ED01, ED02, PV01, PV02). The player setup directly references `0x550CD0` at
`0x54D278`/`0x54D28C`; the adjacent `0x550CC0` array and the `0x54D244` `addiu 0xcc0` are
consistent with it, but the exact base formation was not captured. **Inferred** purpose is
a debug/host movie list or a VTR list, not the production queue. `ED02`, `PV01`, and
`PV02` are absent from the disc (`disc-inventory.json` and `A/` contain only OPEN, HANZ,
ED01); selecting them would reach `FUN_0054B140`'s “Can't open file” path.

The SYSTEM binary also contains the literal CD paths `\A\ED01.PSS;1`, `\A\HANZ.PSS;1`,
`\A\OPEN.PSS;1` at `0x3321CC`, `0x3321DC`, and `0x3321EC`. No pointer table to those
literals was found; they duplicate the strings produced by `FUN_0022D790` and are likely
boot/direct-path constants. Their consumer is **Unresolved**.

## 6. Native adapter

`tools/install_native_movie.py` installs the current host path:

- `HOTSHOTS_SKIP_MOVIES=1` replaces `0x54D110` with a function that returns 0 before
  allocations, audio, threads, or IRQ registration.
- `HOTSHOTS_NATIVE_MPEG=0` leaves the native MPEG hooks uninstalled; the default hooks
  `0x546B30`, `0x542980`, `0x542A58`, `0x546F30`, and `0x54A9D0` to the FFmpeg/RAW8 path.
- Boot hooks stop/free the movie's IOP module and heap after the intro (`0x10C9F0`,
  `0x10CBF8`, `0x10C248`, `0x10C2C0`).
- Diagnostics expose `0x551F80` (active), `0x551F88` (count), `0x551FA0` (busy).

Current native status is **not** a completed handoff: `native/BUILD.md` reports an
independent FFmpeg decode of HANZ at 324 frames/30 FPS, normal-boot runs still inside the
MOVIE overlay at 240 s and 700 s, 269 distinct frames in one sample, and repeated RAW8
imagery. The root `README.md` says the intro finished and advanced to the attract movie;
that claim is not backed by a current receipt and conflicts with the later BUILD traces.
This inventory therefore labels the runtime attract handoff **Unresolved**, while the
static return path (player → SYSTEM loop → MENU) is confirmed.

## 7. Attract sequence (static, in order)

1. Boot/SYSTEM loads `movie.bin` at `0x53CD80` and the `cdvdstm.irx` streaming module.
2. `FUN_002B7710(id)` formats `host0:a/<name>.pss`, converts it to `cdrom0:\A\<NAME>.PSS;1`,
   and queues it at `0x4F9BC0`.
3. The SYSTEM loop calls the MOVIE player at `0x54D110` for each queued path.
4. The player opens the path (`0x54B140`), streams/demuxes (`0x546B30`), decodes RAW8
   (`0x542980`), presents on vblank (`0x54A9D0`), and returns at end/skip.
5. MENU state 1 queues HANZ, MENU state 2 idle queues OPEN when its counter is zero;
   OFFMN queues ED01 on round exit. The current runtime's ability to reach the next MENU
   state after the player returns remains unverified.
