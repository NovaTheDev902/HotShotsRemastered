# Movies — static inventory

This owner covers every movie and transition on the NTSC SCUS-97401 disc. It is static
evidence only: no game, replay, screenshot, or build was run. The retail PSS payloads are
read for headers/metadata and are not copied into this repository.

## Counts

| Item | Count | Evidence |
|---|---|---|
| PSS files present in `A/` | **3** (`OPEN.PSS`, `HANZ.PSS`, `ED01.PSS`) | `disc-inventory.json` |
| Production movie IDs | **3** (`0=open`, `1=ed01`, `2=hanz`) | SYSTEM `PTR_DAT_0032B180` |
| MOVIE-overlay debug-table names | **5** (OPEN, ED01, ED02, PV01, PV02) | MOVIE `0x5514C0` |
| Table-only / absent movies | **3** (`ED02`, `PV01`, `PV02`) | no `A/*.PSS` and no inventory entry |
| Total present PSS bytes | **186,908,684** | `stat`/inventory |
| Total present pictures | **6,664** | `pss_probe.py` |
| Total present duration | **~222.1 s** | picture count at 30 FPS |

## Present movies

| Movie | Size | Resolution | FPS | Pictures | Duration | Production ID | Trigger |
|---|---:|---|---:|---:|---:|---|---|
| `OPEN.PSS` | 43,614,212 | 640×448 | 30 | 1,591 | 53.033 s (inferred) | 0 | MENU `FUN_0053F7E0` case 2 at `0x53F900` (`FUN_002B7710(0)`) |
| `HANZ.PSS` | 13,090,820 | 720×480 | 30 | 324 | 10.8 s (confirmed by BUILD FFmpeg count) | 2 | MENU `FUN_0053F7E0` case 1 at `0x53F840` (`FUN_002B7710(2)`) |
| `ED01.PSS` | 130,203,652 | 640×448 | 30 | 4,749 | 158.3 s (inferred) | 1 | OFFMN `FUN_005827E0` at `0x582D2C`/`0x582D5C`, plus variable `FUN_0058DD30` case `0xC` at `0x58E438` |

Durations are `picture_count / 30` because the PES packets carry no PTS. HANZ is the
cross-check: its 324 pictures match `native/BUILD.md`'s independent FFmpeg report of
“324 video frames at 30 FPS”. OPEN and ED01 remain inferred for the same reason.

## Confirmed path and flow

1. `FUN_002B7710(movie_id)` at SYSTEM `0x2B7710` selects `PTR_DAT_0032B180[id]`, formats
   `host0:a/%s.pss` (`0x3640A8`), sets the seen bit in `0x51C03B`, stores
   `DAT_0051BAA2=id`, and calls `FUN_0022D790`.
2. `FUN_0022D790` converts the path to `cdrom0:\A\<NAME>.PSS;1` at
   `0x4F9BC0 + DAT_002F9790*0x40`.
3. `SYSTEM entry 0x22CD00` at `0x22D008` loads `movie.bin` (`0x331B78`) at `0x53CD80`,
   loads `modules/cdvdstm.irx` (`0x331B90`), and calls the MOVIE player at `0x54D110` for
   each queued path.
4. The player opens the path (`FUN_0054B140`), demuxes (`FUN_00546B30`), decodes RAW8
   (`FUN_00542980`), presents on vblank (`FUN_0054A9D0`), and tears down
   (`FUN_0054AC30`/`FUN_00548050`/`FUN_0054DA40`).
5. MENU case 1 queues HANZ; MENU case 2 queues OPEN only when its idle counter is zero;
   OFFMN queues ED01 on round exit.

`flow.md` has the full address table and the exact call-site context.

## What is confirmed vs inferred

**Confirmed**

- The three present PSS files, their sizes, MPEG-PS stream layout (`0xE0` video, `0xBD`
  private audio, `0xBE` padding, `0xB9` end), sequence headers, picture counts, and
  resolutions.
- The production table `0x32B180` (0 open, 1 ed01, 2 hanz), the `host0:a/%s.pss` format,
  the `FUN_0022D790` conversion, the queue at `0x4F9BC0`, the SYSTEM call at `0x22D008`,
  and the player entry at `0x54D110`.
- The fixed trigger call sites: MENU state 1 (`a0=2`), MENU state 2 (`a0=0`), OFFMN
  `FUN_005827E0` (`a0=1`), and the variable OFFMN `FUN_0058DD30` call.
- `ED02.PSS`, `PV01.PSS`, and `PV02.PSS` are absent from the ISO; they exist only in the
  MOVIE-overlay debug table and pointer arrays.

**Inferred**

- That MENU state 1 is the attract/demo and state 2 is the title/idle path. The call sites
  and state numbers are confirmed; the display names are not.
- That the SYSTEM literals at `0x3321CC`/`0x3321DC`/`0x3321EC` are boot/direct-path
  constants. No pointer table to them was found.
- That the MOVIE `0x550CC0`/`0x550CD0` arrays are a debug/host/VTR list. The `0x550CD0`
  array's use in the player setup is directly confirmed at `0x54D278`/`0x54D28C`; the
  adjacent `0x550CC0` array and the `0x54D244` `addiu 0xcc0` are consistent with it, but
  the exact base formation was not captured. The purpose is not confirmed.
- The OPEN/ED01 durations from picture count; HANZ's duration is cross-checked.

**Unresolved**

- The boot/direct movie path that plays before SYSTEM enters the MENU queue. The SYSTEM
  call at `0x22D008` is confirmed, but no direct `jal 0x2B7710` exists in BOOT or SYSTEM;
  the opening may be queued by the boot loader or another init path.
- The exact values written to `pbVar11+0x168` in `FUN_0058DD30` case `0xC`. The call is
  confirmed; the ID is data-driven and could be any of the three production IDs.
- The audio format inside private stream `0xBD` (packet counts: 2,504 OPEN, 510 HANZ,
  7,476 ED01). It was not decoded.
- The logical buttons behind the player's skip/cancel mask `0x860`; the mask and the
  `>10` frame guard are confirmed in `FUN_0054D410`, but the button names are not.
- The current native handoff. `native/BUILD.md` reports normal-boot runs still inside the
  MOVIE overlay at 240 s and 700 s, 269 distinct frames, and repeated RAW8 imagery. The
  root `README.md` says the intro finished and advanced to the attract movie. That claim
  has no current receipt and conflicts with the later BUILD traces; this inventory does
  not call the runtime handoff complete.

## Current native adapter

`tools/install_native_movie.py`:

- `HOTSHOTS_SKIP_MOVIES=1` replaces `0x54D110` with a return-0 stub before allocations,
  audio, threads, or IRQ registration.
- `HOTSHOTS_NATIVE_MPEG=0` leaves the native MPEG hooks off; the default installs
  `0x546B30` (demux), `0x542980` (RAW8 decode), `0x542A58` (end), `0x546F30` (stream
  callback with audio preservation), and `0x54A9D0` (vblank).
- Boot hooks `0x10C9F0`/`0x10CBF8` stop/unload the movie IOP module and
  `0x10C248`/`0x10C2C0` free the IOP/system heap after the intro.

## Evidence and checks

Tools (all read-only):

- `tools/pss_probe.py` — PSS pack/PES/picture/sequence metadata; run exits 0 on the three
  files.
- `tools/extract_movie_table.py` — production table and direct-jal scan.
- `tools/trace_movie_triggers.py` — MENU/OFFMN call sites, containing functions, and raw
  argument words.
- `tools/scan_mips_refs.py` — generic `lui/addiu`/`lui/ori` guest-address reference scanner
  (present from the first attempt; reviewed here, not required by the final inventory).
- `tools/validate.py` — checks the CSV row counts, present file sizes, absent files, and
  production IDs.

The CSV is `movies.csv`; the flow is `flow.md`.

## Cross-references

- `../07-modes-flow/README.md` for MENU state names and `bc90` mode families.
- `../09-tournament/M2-NOTE.md` for the current M2 dumps being 1P stroke, not Tournament.
- `../10-progression/README.md` for the seen-bitmap family around `0x51C03B`.
- `../15-assets/README.md` for the PSS container/asset inventory.

## Gaps owned

GAP-MOVIE-01 (P1), GAP-MOVIE-02 (P1) - register: `../00-index/gaps.md`.
