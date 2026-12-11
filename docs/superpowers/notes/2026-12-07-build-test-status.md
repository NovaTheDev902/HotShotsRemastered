# Build/test status — pad-packet fix (2026-12-07)

Scope: audit only. No source edits, no commits, no game run. Working tree is the
coordinator's current state, including the uncommitted pad swap in
`tools/install_native_movie.py` and the new `tools/test_pad_packet_order.py`.

## Results

| Check | Command | Result |
|---|---|---|
| Targeted byte-order regression | `py -3 port/outputs/HotShotsRemastered/tools/test_pad_packet_order.py` | **PASS**, exit 0 — `Pad packet byte-order regression passed` |
| Old installer must fail the regression | temp copy of the test + `git show HEAD:port/outputs/HotShotsRemastered/tools/install_native_movie.py` | **EXPECTED FAIL**, exit 1 — `AssertionError: const uint8_t buttonLowByte = pad[2];` |
| Runtime suite | `cd port/work/clean/src && ../test-build/ps2xTest/Release/ps2x_tests.exe` | **PASS (stale binary)**, exit 0 — 484 total, 484 passed, 0 failed |
| Four IOP suites | `ctest --test-dir port/work/clean/test-build/ps2xIOP -C Release --output-on-failure` | **PASS (stale binaries)**, exit 0 — 4/4 suites |
| IOP counts (verbose) | same with `-V` | emulator smoke passed; import passed; compatibility **20/20**; import-version **6/6** |

Logs written for this audit:

- `port/work/clean/ps2x-tests-existing-20261207.log`
- `port/work/clean/iop-ctest-existing-20261207.log`
- `port/work/clean/iop-ctest-verbose-20261207.log`

## Build-tree provenance and staleness

`port/work/clean/test-build/CMakeCache.txt` records:

- source: `port/work/clean/src`
- generator: Visual Studio 18 2026
- `PS2X_BUILD_TEST:BOOL=ON`
- `PS2X_IOP_BUILD_TESTS:BOOL=ON`

The built test artifacts predate the current runtime source:

- `test-build/ps2xTest/Release/ps2x_tests.exe`: 2026-11-30 20:05
- `test-build/ps2xIOP/Release/*.exe`: 2026-11-21 21:42
- `src/ps2xRuntime/src/lib/ps2_pad.cpp`: 2026-12-04 21:19
- `native/engine.patch`: 2026-12-05 04:51

The green runtime/IOP results are therefore a **baseline on pre-change binaries**,
not a fresh verification of the current working tree. I did not configure a new
`build-agent-tests-20261207` tree because both suites are already built, and the
assignment forbids rebuilding the existing shared `build-*` trees.

## Pad-swap compile impact

The generated staged dispatch contains the conversion at
`port/work/clean/restaged-baseline/hotshots_dispatch.cpp:68099-68101`:

```cpp
const uint8_t buttonLowByte = pad[2];
pad[2] = pad[3];
pad[3] = buttonLowByte;
```

Timeline:

- `tools/install_native_movie.py`: 2026-12-04 18:11:10
- generated `hotshots_dispatch.cpp`: 2026-12-04 18:11:16
- `build-slot-callback/Release/HotShotsRemastered.exe`: 2026-12-05 06:38:22
- executable SHA-256: `f3b45f03f17f1b812bbd38d8a823b2bee967cae0efb51d444fde4e6cc60e754a`
- the same hash appears in the 2026-12-05 receipts, e.g.
  `tee-current-build-skipmovies-flow-20261205/replay.json`

The built executable's pad trace is big-endian (`activeLow=0xbfff` for Cross,
`activeLow=0xffdf` for Right) in `systematic-shot2-20261207/replay.log`, so the
existing binary does apply the swap.

`port/work/clean/build-slot-callback.log` has **no** `error`/`failed`/`fatal`
lines, but it is only 246 lines and contains no final game link marker
(`HotShotsRemastered.vcxproj` / `Build succeeded`). This is **indirect** compile
evidence (existing binary + generated source + runtime trace), not a fresh game
build. A fresh full build was not run here.

`git diff --check` exits 2 only because `native/engine.patch` adds blank lines with
trailing spaces (starts around diff line 21670). That is whitespace in the patch
file, not a C++ compile error, but it should be cleaned before the patch is
committed.

## Diff and asset audit

- `git diff --binary` reports **0** binary patches.
- No tracked-diff path has a disc/asset extension (`.iso`, `.bin`, `.elf`, `.irx`,
  image/audio/movie formats).
- Secret scan of `git diff` found no API keys, private-key blocks, passwords,
  bearer tokens, or long base64 blobs. A scan of untracked text had one false
  positive: `task-by-task` matched the case-insensitive `sk-` fragment in the M2
  plan; there is no secret there.
- Untracked `.tmp-debug/dx11-tick5000.png` is a rendered gameplay screenshot from
  the earlier probe, not a raw disc asset. It is not staged or committed; remove it
  or keep it outside the repository before the final tree review.
- Untracked `native/collision_rebuild*.cpp/.h`, the plan markdown, and
  `tools/test_pad_packet_order.py` are source/docs, not disc assets.

## Blockers and limitations

1. The runtime and IOP suites were run from **pre-change binaries**; they do not
   prove the current source tree compiles or that the Dec 4 patch is covered.
2. `ps2x_tests` does not link the generated game dispatch, so it cannot exercise
   the adapter swap directly; `test_pad_packet_order.py` is the targeted gate.
3. The HEAD negative check fails on the test's source-presence assertion, not by
   executing the old adapter; it pins the conversion's presence but is not a
   behavioral test of the old build.
4. No fresh full-game build was attempted; only the existing Dec 5 executable was
   audited for the swap. The input/replay owner still needs a fresh build if the
   fix is changed again.
5. `native/engine.patch` has added trailing whitespace.

## Verdict

The targeted byte-order regression passes on the current installer and fails on
HEAD as intended. The existing runtime and IOP suites are green but stale. No
secrets or copyrighted assets are present in the tracked diff. The pad swap made it
into the existing Dec 5 executable and its runtime trace, but this audit did not
independently rebuild the current tree.
