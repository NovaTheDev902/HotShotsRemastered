# 10 · Git hygiene

## Repo state
- **Branch:** `main`, tracking `origin/main` → **ahead 9 commits (unpushed)**.
- **Remotes:** `origin` → https://github.com/NovaTheDev902/HotShotsRemastered.git (fetch + push).
- **Branches:** `main`, `worktree-m2-tournament-full-round` (checked out in `.claude/worktrees/m2-tournament-full-round`, locked), `remotes/origin/main`.
- **Submodules:** none (`.gitmodules` absent; `git submodule status` empty).
- **Worktrees (3):**
  1. main checkout — `9a646df [main]`
  2. `C:/Users/Brayd/.local/share/kilo/worktree-pool/.../electric-hamster` — **detached HEAD** at `6422b72`
  3. `.claude/worktrees/m2-tournament-full-round` — `c744290 [worktree-m2-tournament-full-round]`, locked
- **History:** 23 commits reachable from HEAD, 28 across all refs.
- **Size:** `git count-objects -vH`: 309 loose (1.20 MiB), 2740 in-pack, 2 packs, **size-pack 96.62 MiB**, 0 garbage.
- **Unreachable objects:** 2701 (29 commits, 431 trees, 2241 blobs ≈ **265 MB uncompressed**) left by rewritten/abandoned history. Reachable blob content is only **~8 MB**, so most of the ~97 MiB pack is unreachable garbage.

Last 10 commits:
```
9a646df Rebuild DX11 host frontend
da045b7 Fix final-review findings: two misreads of the decompiled source
384bb61 M1: verify character/course/equipment/shop flow with a live replay
4fdc41b M1: map state-3 item codes to character/course/equipment/shop screens
adad249 M1: resolve MENU 0x51BEA8's purpose
aeede02 M1: resolve the coupon confirmation action and inventory write
c5d92af M1: survey existing evidence and set the open-items baseline
4a59a19 Add M1 character/course/shop implementation plan
08ae184 Correct MODE-CATALOGUE.md: UI text is readable, not glyph-encoded
8c7c727 Point to git history instead of the ephemeral workspace ledger
```

## Working tree summary
`git status --porcelain`: **30 entries → 14 modified, 16 untracked, 0 deleted, 0 staged.**
- **Modified (14):** root `README.md`; 13 files under `port/outputs/HotShotsRemastered/` (PORT-MAP, PINCH-HIT, README, TESTING, native/BUILD, native/PERFORMANCE, `dx11_live.cpp`, `engine.patch`, `port.cmake`, `vu_replay.cpp`, tools README, `install_native_movie.py`, `smoke_native.py`).
- **Untracked (16):** `.tmp-debug/`; `INDEX.md`; `docs/README.md`, `docs/_swarm/`, `docs/superpowers/{notes,re}/`, 3 plan files; `port/README.md`; `port/outputs/HotShotsRemastered/TODO.md`; native `collision_rebuild.cpp`, `collision_rebuild_math.{cpp,h}`, `vu_replay_golden.txt`; tools `test_pad_packet_order.py`.

## Tracked inventory
**102 tracked files** at HEAD, by top-level dir:

| Top dir | Files |
|---|---|
| `port/` | 58 |
| `Full Disassembley/` | 37 |
| `docs/` | 4 |
| root (`.gitignore`, `LICENSE-PS2Recomp.md`, `README.md`) | 3 |

- **No build artifacts, binaries, ELF/BIN, or ISO are tracked** at HEAD or anywhere in reachable history. The only tracked binary is one PNG replay screenshot.

## Largest tracked files
- `port/outputs/HotShotsRemastered/native/engine.patch` — 987,760 B (plus four older revisions at 935 KB–1.0 MB each in history)
- `Full Disassembley/05-symbols-labels/*/functions.csv` — 320–350 KB each (6 copies)
- `port/outputs/HotShotsRemastered/replays/m1-confirmation-checkpoint.png` — 260,605 B
- `Full Disassembley/04-overlays/SYSTEM/decompile-index.csv` — 255,518 B

## Ignore coverage
- `.gitignore` covers: `*.iso`/`*.ISO`, `*.PSS`/`*.pss`, extracted disc dirs and `SCUS_974.01`/ELF/BIN, `port/work/*`, decompiler bulk output, nested runtime repos, build dirs, `*.log/ram/tlog/obj/pdb/exe`, memory cards, `__pycache__`, `diagnostics/`, `Easter Eggs/`, `*.irx`, `*.ghidra`.
- `.git/info/exclude` covers `.claude/worktrees/`, `.claude` runtime state, and Kilo worktree state; the global ignore covers `.claude/settings.local.json`.
- Spot checks all pass: `port/work/...`, `Full Disassembley/01-iso-extraction`, `SCUS_974.01`, `mc0`, `Easter Eggs`, `diagnostics` are ignored.
- **Not ignored:** `.tmp-debug/` (0.13 MB `dx11-tick5000.png` debug capture), plus the untracked source/docs listed above (expected to be unignored).

## Issues found
1. **Unpushed work:** `main` is 9 ahead of `origin/main`; `worktree-m2-tournament-full-round` is 13 ahead of `origin/main` (5 commits not in `main`) and has no upstream.
2. **~97 MiB `.git` is mostly dead weight:** 2701 unreachable objects (~265 MB uncompressed) from rewritten history; only ~8 MB of reachable blobs.
3. **Detached HEAD** in the external Kilo worktree (`electric-hamster`, `6422b72`).
4. **`.tmp-debug/`** is untracked but not ignored (debug PNG).
5. **Large tracked files:** `engine.patch` (~1 MB, versioned repeatedly) and a 260 KB replay PNG. Not fatal, but bloats history.
6. Locked worktree inside `.claude/worktrees/` is expected; it is properly ignored via `.git/info/exclude`.

## Recommendations (with risk)
- **Commit or discard the pending source/docs changes, then push `main` and `worktree-m2-tournament-full-round`.** Risk: low. Prevents loss of 9+13 unpushed commits.
- **Reclaim ~90 MB: `git gc --prune=now` (or `git prune`) after confirming no unreachable commit needs recovery.** Risk: medium-low. Unreachable objects are recoverable today only via reflog/manual inspection; once pruned they are gone.
- **Ignore or delete `.tmp-debug/`** (add `/.tmp-debug/` to `.gitignore`). Risk: low.
- **Move replay PNGs to an ignored folder (e.g. `diagnostics/`) or stop re-committing `engine.patch`** if it is regenerable. Risk: low, keeps history lean.
- **Resolve the detached HEAD** in the external worktree (check out a branch or record the commit intentionally). Risk: low.
