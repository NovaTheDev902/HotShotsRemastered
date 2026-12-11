# Audio trigger evidence (static)

Every statement below is from the extracted disc or the decompiled GAME overlay. No game was
run. Guest addresses are GAME addresses; GAME's load address is `0x53CD80`, so a GAME string at
`0x6BD6D0` is at file offset `0x190950` in `ZZBIN/GAME.BIN`.

## Confidence labels

- **Confirmed** — the string/path and the referencing function were read directly, and the
  referenced archive/file exists in the extracted tree.
- **Inferred** — the path/role is consistent with the code and naming, but the event/screen was
  not observed and is not proven by a table.
- **Unresolved** — the code references a path or role that has no matching archive or no
  identified caller; the next step is named.

## 1. Audio stack and initialization

The boot ELF's module-name table at file offset `0x0E5A78` contains, in order:

```
modules/libsd.irx
modules/sdrdrv.irx
modules2/sndn2drv.irx
```

The SYSTEM overlay also contains these module names (file offset → guest address):

| File offset | Guest address | String |
|---|---|---|
| `0x11EB29` | `0x34B7A9` | `LIBSD.IRX;1` |
| `0x11EB89` | `0x34B809` | `MODHSYN.IRX;1` |
| `0x11EBA9` | `0x34B829` | `MODMIDI.IRX;1` |
| `0x11ED6A` | `0x34B9EA` | `EZMIDI.IRX;1` |
| `0x11EDCA` | `0x34BA4A` | `SNDN2DRV.IRX;1` |

The matching files exist in the ISO extraction: `MODULES/LIBSD.IRX` (28,661 bytes),
`MODULES/SDRDRV.IRX` (9,161), `MODULES/MODHSYN.IRX` (63,037), `MODULES/MODMIDI.IRX` (21,941),
`MODULES2/SNDN2DRV.IRX` (12,640), `MODULES2/EZMIDI.IRX` (8,032). **Confirmed** for the module
list and file presence. The exact `sceSdInit`/IOP RPC call chain is **Unresolved**: the
`_sceSDC` function at `0x104670` is a cache-operation loop (`SYNC`/`cacheOp`), not an audio init,
and no decompiled `sceSdInit` caller was identified.

The first GAME-side bank loading found is `FUN_0055BB50` (`GAME 0x55BB50`). When
`iRam006cd7b4 == 0` it does:

```
func_00234be0(0x4ff880, 0x6BD110);       // "snd/se/mese1.xb"
func_002a88f0(uRam00513d10, 1, 0x6BD120); // "data/sound/se/mese1", channel 1
func_00234be0(0x4ff880, 0x6BD140);       // "snd/bgm/j_all_bd.xb"
func_00568B90(param_1, 0x6BD158);        // "s_06"
```

When `iRam006cd7b4 != 0`, it selects a course track (section 2). `FUN_0055BB50` contains the
round/state BGM-and-SE load path. The path strings and calls are **Confirmed**; the precise
state name for `iRam006cd7b4 == 0` is **Inferred** (pre-round/default).

`FUN_00568B90` (`GAME 0x568B90`) formats `data/sound/bgm/%s` (`0x6BD6D0`) and opens
`snd/bgm/%s_sq.xb` (`0x6BD6F0`). `FUN_00568C20` (`GAME 0x568C20`) formats `snd/bgm/%s_bd.xb`
(`0x6BD710`) and calls the body loader. **Confirmed** stream-pair loading.

## 2. Course and system BGM

`FUN_0055BB50` selects the course BGM key from `iRam006cd7b0` and a variant from the round/hole
counter:

| Code path | String | Meaning | Confidence |
|---|---|---|---|
| `iVar8 != 0xF` | `c%02d_%d` at `0x6BD178` | course `iVar8`, variant `iVar9` | Confirmed format; variant counter **Inferred** |
| `iVar8 == 0xF` | `c14_2` at `0x6BD170` | course 15 (the second 9-hole mini-golf course) uses `c14_2` | **Confirmed** string and branch |
| `iRam006cd7b4 == 0` | `s_06` at `0x6BD158` | default/pre-round track | Confirmed load; role **Inferred** |
| special branch | `s_11` at `0x6BD168` | special/system track | Confirmed load; role **Inferred** |

`FUN_00565890` (`GAME 0x565890`) independently formats `data/sound/bgm/s_%02d` (`0x6BD610`) and
`snd/bgm/s_%02d.xb` (`0x6BD630`) with `uVar10 = 4`, or `5` when `cRam0051bc91 == 4`, then loads
`j_all`. This is the mode/menu BGM switch. **Confirmed** path; the screen/mode for 4 vs 5 is
**Inferred** (the `M_SND` archive contains `s_04` and `s_05`).

The archive layout confirms the same picture:

| Archive | Track keys | Role | Confidence |
|---|---|---|---|
| `SND/BGM` | `C01_1`…`C14_2` (28) | course BGM, two variants per course 01–14 | **Confirmed** names; variant role **Inferred** |
| `SND/BGM` | `S_04`, `S_05`, `S_06`, `S_09`, `S_11` (5) | system/menu tracks; `s_06`/`s_11` are referenced by `FUN_0055BB50`, `s_04`/`s_05` by `FUN_00565890` | **Confirmed** archive/reference; screen role **Inferred** |
| `SND/BGM` | `J_ALL` | jingle/all-purpose, body-only | **Confirmed** reference at `0x6BD140` |
| `MENU/M_SND` | `SND00..SND10` → `s_00..s_10` (11) | menu/system BGM | **Confirmed** internal names; screen mapping **Inferred** |
| `MENU/M_SND` | `SND11..SND38` → `c01_1..c14_2` (28) | re-containered menu copies of the course tracks | **Confirmed** identical internal track names |

`MENU/M_SND/SND04`, `SND05`, `SND06`, and `SND09` likewise re-container the `s_04`, `s_05`,
`s_06`, and `s_09` tracks; `s_11` appears only in `SND/BGM`. “Duplicate” here means the same
internal track name and paired header/body sizes, not necessarily byte-identical XB containers.

Course 15 BGM is not a separate file: the `iVar8 == 0xF` branch at `0x6BD170` hard-codes
`c14_2`, so course 15 shares the second mini-golf track. `c14_2` remains course 14's second
track by filename; the branch proves the shared use, not a separate course-15 asset. Course 14's
`c14_1`/`c14_2` are both present. This closes the old “course 15 has no BGM” gap.

## 3. Character voice

The shared path templates and their referencing functions:

| Template | Address | Function | Meaning | Confidence |
|---|---|---|---|---|
| `data/sound/voice/pc_game/%s/jy_%s%d.hd` | `0x6BE2C0` | `FUN_00578DF0`, `FUN_005870B0` | character “jy” voice, variant `%d` (0–6) | **Confirmed** path; exact celebration event **Inferred** |
| `data/sound/voice/pc_game/%s/g_%s%01d.hd` | `0x6BE750` | `FUN_00579600` | character “g” voice; `GUTSVOICE` debug label at `0x6C01B8` | **Confirmed** path; “guts” role **Inferred** |
| `data/sound/voice/pc_game/%s/%s_%s%02d` | `0x6BF6F0` | `FUN_0058EA80` | generic character voice, two-digit cue | **Confirmed** path; `SC`/`VS` cue mapping **Unresolved** |
| `data/sound/voice/pc_game/%s/%s_%s` | `0x6BF740` | `FUN_0058EB40` | generic character voice without index | **Confirmed** path; cue mapping **Unresolved** |
| `snd/pc_game/%s/jy_%s.xb` | `0x6BF5B0` | `FUN_005870B0` | whole character `jy` archive | **Confirmed** path |
| `.hd` / `.bd` suffix pair | `0x6BE2E8` / `0x6BE2F0` | voice loaders | header/body naming | **Confirmed** |

The `PC_GAME` archive contains 24 character directories × 35 files: one `CO_`, one `JY_`, one
`YA_`, 24 `SC_00..23`, and 8 `VS_00..07`. `ALL` maps to Allan and `ZZZ` maps to Z in the
character table, so all 24 directories have an owner. The 24 `SC_` and 8 `VS_` files are
**confirmed present**, but which result/VS event each index represents is **Unresolved**; the
debug labels `SC`/`VSVOICE` (`0x6C02F0`) are the next lead.

Each `MENU/M_VOICE/TSTxx` bundle is a complete per-character voice set, not a new recording.
`TST00` contains 90 XB entries (45 `.hd`/`.bd` clips): 2 `MEPC` (`mepc_00a/b`), 7 `JY`
(`jy_pho0..6`), 1 `YA`, 1 `CO`, 24 `SC` (`sc_pho00..23`), 8 `VS` (`vs_pho00..07`), and 2 `HY`
(`hy_pho1/2`). **Confirmed** by the entry names; whether this bundle is loaded by a debug
sound-test screen or preloaded for menu use is **Inferred** (the `TST` name is the only naming
evidence).

Voice channels observed in the loaders are likely SPU2 voice numbers (**Inferred**):
`FUN_00578DF0` uses `iVar7 + 0x0C` and `iVar7 + 0x13`; `FUN_005870B0` uses `iVar8 + 0x0C`;
`FUN_00579600` uses `0x1E`; `FUN_0058EA80` uses `0x1D`; `FUN_005CE4B0` and `FUN_0067E2A0` use
`0x1F`. They deserve a live breakpoint later, not an assumption now.

## 4. Character honor and caddie voice

`FUN_0067E2A0` (`GAME 0x67E2A0`) loads the result/honor banks:

| Template | Address | Meaning | Confidence |
|---|---|---|---|
| `snd/pc_honor/hy_%s%d.xb` | `0x6CB780` | character honor archive, tier `%d` | **Confirmed** path |
| `data/sound/voice/pc_honor/hy_%s%d` | `0x6CB7A0` | character honor entry | **Confirmed** path |
| `snd/ca_honor/cy_%s%d.xb` | `0x6CB7D0` | caddie voice archive, tier `%d` | **Confirmed** path |
| `data/sound/voice/ca_honor/cy_%s%d` | `0x6CB7F0` | caddie voice entry | **Confirmed** path |

The character tier is `((random >> 8) & 1) + 1`, i.e. one of two honor variants. The caddie tier
is `(random >> 8) % (love + 1) + 1`, where `love = FUN_002E4230(0x51C050)`; the caddie love cap is
2, so tiers 1–3 are reachable. The caddie rule is **Confirmed** in the decompiled code and matches
owner 04's finding. The result-screen event that calls this function is **Inferred** from the
function's `0x1F` voice channel and the `hy_`/`cy_` archive names.

The caddie-specific loader `FUN_005CE4B0` also formats:

| Template | Address | Meaning | Confidence |
|---|---|---|---|
| `data/sound/voice/cad/%s/%s_%s%d` | `0x6C60D0` | caddie voice/advice bank | **Confirmed** path; event **Unresolved** |
| `cy/se%02d%d%d.xb` | `0x6C60B0` | caddie SE bank | **Confirmed** path; event **Unresolved** |
| `data/sound/se/co_%02d` | `0x6C63F0` | course/character SE | **Confirmed** path; no matching top-level archive |

## 5. Sound effects and jingles

| Template/string | Address | Referencing function | Confidence |
|---|---|---|---|
| `snd/se/mese1.xb` / `data/sound/se/mese1` | `0x6BD110` / `0x6BD120` | `FUN_0055BB50`, channel 1 | **Confirmed** |
| `snd/bgm/j_all_bd.xb` | `0x6BD140` | `FUN_0055BB50` | **Confirmed** |
| `data/sound/se/cp_%02d` | `0x6BC110` | `FUN_00541260` | **Confirmed** path; matching archive **Unresolved** |
| `data/sound/se/co_%02d` | `0x6BC9E0` / `0x6C63F0` | `FUN_005570E0` / `FUN_005E9360` | **Confirmed** path; matching archive **Unresolved** |
| `data/sound/se/sw_%02d.hd` | `0x6BE300` | `FUN_00578DF0` | **Confirmed** path; matching archive **Unresolved** |
| `data/sound/voice/gaya/ga_%02d` | `0x6BC250` | `FUN_00541260` | **Confirmed** path; matching archive **Unresolved** |
| `plse` | `0x6BCF60` | `FUN_00559FA0`, channel 0 | **Confirmed** path; event **Unresolved** |
| `mese2` | `0x6BCF80` | `FUN_00559FA0`, channel 2 | **Confirmed** path; event **Unresolved** |

`SND/SE` contains exactly one archive, `MESE1.XB` (a 2,484-byte `SShd` header and a 381,680-byte
body). The `cp_`/`co_`/`sw_`/`gaya` templates do **not** have matching top-level files in the
extracted `SND/SE` directory. They may be debug/sound-test naming, sub-banks inside `MESE1`, or
generated from another archive; that is the main SE gap. Do not claim those events are mapped.

## 6. Debug sound-test labels (not runtime proof)

GAME's developer menu keeps a sound-test block. These labels are **confirmed strings** but their
reachability and runtime use are **Unverified**:

| Address | Label |
|---|---|
| `0x6BFE30` | `SOUND` |
| `0x6BFE60` | `BGM           : %s` |
| `0x6C0070` | `data/sound/se/cp_%02d` |
| `0x6C0090` | `data/sound/se/co_%02d` |
| `0x6C01B0` | `VSVOICE` |
| `0x6C01B8` | `GUTSVOICE` |
| `0x6C01D0` | `CUPIN` |
| `0x6C02F0` | `VSVOICE: %s%02d` |
| `0x6C04E0` | `VOICE    : %3d` |
| `0x6C0560` | `GUTS CHR : %3d %s` |
| `0x6C0580` | `CHG GUTS : %3d` |

GAME also keeps shot-result cue labels at `0x6C5BC8`–`0x6C5C00`: `NICEEAGLE`, `NICEBIRDIE`,
`NICEPAR`, `BOGEY`, `DBOGEY`, `TBOGEY`; and `CUPINHAKUSYU`, `CUPINBOGEY`, `CUPINPTG`, `CUPINPTG2`,
`CHIPNICEEAGLE`, `CHIPNICEBIRDIE`, `CHIPNICEPAR`, `EAGLECHANCE*`, `BIRDIECHANCE*`, `FORPAR`,
`PARON*` at `0x6C5620`–`0x6C5BF8`. These are **confirmed strings**, but no static mapping from a
label to an `SC_00..23` index was found. The next step is to trace the `SC_` index argument through
`FUN_0058EA80`/`FUN_0058EB40`; a live breakpoint on the voice-channel call would confirm it.

## 7. What is still missing

1. Exact event → cue index mapping for `SC_00..23`, `VS_00..07`, `CO`, `JY`, `YA`, and the
   `plse`/`mese2`/`cp`/`co`/`sw`/`gaya` SE templates.
2. Which menu screen uses `s_00..s_10`, and whether `s_06`/`s_11` are pre-round/result or menu.
3. The `mse1`/`mse2`/`plse` bank contents and why the `cp`/`co`/`sw`/`gaya` templates have no
   matching top-level archive.
4. The exact `SShd` header fields beyond the two size words (sample rate, loop points, ADPCM
   flags) and the `.bd` codec (SPU2 ADPCM is likely, not proven).
5. The `sceSd`/IOP initialization call chain; the boot module list and `_sceSDC` are not that
   chain.

The inventory in `audio.csv` and the per-entry audit in `audio-entries.csv` are the source of
truth for bank existence and ownership; this file is the source of truth for static trigger
evidence.
