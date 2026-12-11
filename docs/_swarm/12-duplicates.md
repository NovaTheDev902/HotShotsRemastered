# 12 - Duplicated content

Scope: `port/work/**`, `Full Disassembley/**`, root ISO. Read-only survey; no files were changed.
All sizes are bytes unless marked MiB/GiB.

## Method

- Enumerated file sizes only (`Get-ChildItem -Recurse`) to build same-size candidate groups;
  nothing was hashed until a group had >=2 entries in different directories.
- Excluded `.git/` and `.claude/worktrees/` everywhere.
- Hashed candidate samples only, with `Get-FileHash -Algorithm SHA256`:
  33 generated `.cpp` files (every 300th), 20 of 222 32 MiB RDRAM dumps, 4 of 15
  `cmake_pch.pch`, all 9 `avcodec-61.dll`, all 9 `sce_symbol_database_data.h`, all 3 ffmpeg
  zips, all 3 `vpxmt.lib`, 31 of 368 `SCUS_974.01` copies, 12 files from
  `reproduce-callback/generated`, plus the >10 MB same-size exe/pdb groups.
- The ISO and the full trees were never hashed. Total hashed volume ~2.5 GB of 53 GB.

## Duplicate trees

| Set | Copies | Size each | Verified result |
|---|---|---|---|
| Recompiled C++ generation | 5 full copies: `port/work/hotshots-generated` (9,769 files, 233,753,488, 2026-10-21) + `clean/plan-regenerated/generated` (233,852,152), `clean/restaged-baseline` (263,466,597), `clean/restaged-callback` (233,854,985), `clean/reproduce-callback/generated` (233,851,600) | ~223-251 MiB | The 4 `clean/` copies are mutually identical (33/33 sampled). `hotshots-generated` is an older generation: 25/33 identical; differences are code changes (e.g. `GPR_S64` -> `GPR_S32` signed compare). |
| `SCUS_974.01` boot image | 368 (mostly one per clean run, plus prepared/extraction) | 1,020,528 | 31/31 sampled identical (same hash everywhere). |
| `avcodec-61.dll` | 9 | 18,477,056 | All 9 identical. |
| `sce_symbol_database_data.h` | 9 | 12,076,420 | All 9 identical. |
| `ffmpeg-n7.1-241205-lgpl-amd64-shared.zip` | 3 | 35,240,955 | All 3 identical. |
| `vpxmt.lib` | 3 | 29,017,958 | All 3 identical. |
| `HotShotsRemastered.exe` / `movie-raw8-fix/HotShotsRemastered.trace.exe` | 2 | 183,478,272 | Identical. All other exe builds (7+ variants, incl. 5 different ~229 MB DX11 builds) are distinct. |
| Disc payload | root `Hot Shots Golf Fore!.iso` (2,915,729,408) + `Full Disassembley/01-iso-extraction` (6,176 files, 2,501,738,626) + `port/work/hotshots-prepared` (11 files, 8,684,491) | - | `hotshots-prepared` is a byte-identical subset of the extraction (ZZBIN BINs, SCUS, NTGUI2, SYSTEM.CNF, disc-inventory.json); only its `manifest.json` differs. The extraction is derived from the ISO. |
| Rejected: 32 MiB RDRAM/state dumps | 222 in `clean/` (256 workspace-wide) | 33,554,432 | 20 sampled across distinct runs -> 20 distinct hashes. Not duplicates; ~8 GB of unique memory snapshots. |
| Rejected: `cmake_pch.pch` | 15 | ~161-165 MiB | 4 sampled (2 per build tree) -> 4 distinct. Not duplicates; ~2.45 GiB of per-target PCHs. |
| Rejected: `ps2_log.txt` | 16 | up to 4.06 GiB | Distinct run logs (all different sizes); 11.4 GB total is prunable evidence, not duplication. |

## Reclaimable estimate

Confirmed byte-identical redundancy (keeping one canonical copy):

| Item | Reclaimable |
|---|---|
| 4 redundant recompiled-code copies | 965,025,334 |
| 367 redundant `SCUS_974.01` copies | 374,533,776 |
| 1 redundant `HotShotsRemastered.exe` copy | 183,478,272 |
| 8 redundant `avcodec-61.dll` | 147,816,448 |
| 8 redundant `sce_symbol_database_data.h` | 96,611,360 |
| 2 redundant ffmpeg zips | 70,481,910 |
| 2 redundant `vpxmt.lib` | 58,035,916 |
| `hotshots-prepared` disc subset (all but manifest.json) | 8,679,170 |
| **Total** | **1,904,662,186 (~1.77 GiB)** |

Optional, if the extraction is regenerated from the ISO when needed:
`01-iso-extraction` adds 2,501,738,626, bringing the total to 4,406,400,812 (~4.10 GiB).

Not reclaimable by deduplication: RDRAM dumps (~7.4 GiB) and PCHs (~2.45 GiB) are unique; the
16 `ps2_log.txt` files (11.4 GB) are unique logs. Those are pruning decisions, not duplicates.

## Canonical copy recommendation

- **Recompiled C++:** keep `port/work/hotshots-generated` as the canonical path (tools reference
  it, e.g. `port/outputs/HotShotsRemastered/tools/recover_menu_gaps.py`). It is the oldest copy,
  though: first diff the two generations fully and promote the newer `clean/` output into it,
  then drop the 4 `clean/` copies (keep `restaged-baseline` if its extra files are unique).
- **Disc payload:** the root ISO is the master. Keep `01-iso-extraction` as the working extraction
  (many docs/tools point at it) and delete `hotshots-prepared` once the ZZBIN-only consumers
  (`Easter Eggs/tools`, see `07-easter-eggs.md`) are pointed at the extraction.
- **`SCUS_974.01`:** canonical is `01-iso-extraction/SCUS_974.01`; per-run copies are sandbox
  artifacts.
- **Vendor binaries:** canonical is the pristine source copy under the active build tree
  (`build/ThirdParty/...` for ffmpeg/vpxmt/avcodec, `port/work/PS2Recomp/...` or
  `clean/src/...` for the symbol header). Release-folder copies are runtime copies.
- **Build exes:** each build variant is unique; keep only the one currently used.

## Risks

- `port/work/clean/*` runs are evidence trails referenced by `BUILD.md`, `PINCH-HIT.md` and
  `PERFORMANCE.md`; deleting a run can break a documented reproduction. `port/work/` is
  gitignored (`docs/_swarm/10-git-hygiene.md`), so there is no VCS recovery.
- The two code generations differ semantically (8/33 sampled files); deleting the newer
  copies without promoting them loses the signed-compare fix.
- `hotshots-prepared` is still referenced by Easter Eggs tooling; remove only after repointing.
- OneDrive may keep cloud copies or placeholders; local deletion may not reduce cloud storage.
- No hardlinks were found in spot checks (`LinkType` empty, `fsutil hardlink list` shows one
  entry), so the estimates assume real physical copies.
- Anything under `.claude/worktrees/` was out of scope and could contain further copies.
