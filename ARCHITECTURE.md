# m2-tournament-full-round — Architecture

> High-level technical truth. Names used here are the names used everywhere else — do not
> invent parallel vocabulary. Update in the same change as the thing it describes.

## Overview
The original PS2 disc (SCUS-97401) ships several overlays (GAME, MENU, OFFMN, ONMN, MOVIE)
plus a SYSTEM core, each disassembled and decompiled with Ghidra. `ps2xRecomp` statically
translates that MIPS machine code into native C++ ("recompiled" source, one file per
original function). That generated source links against `ps2xRuntime` (CPU/memory/GS/pad
emulation and host windowing) and `ps2xIOP` (memory card, CD/DVD, and other I/O emulation)
to produce a native Windows executable, `HotShotsRemastered.exe`.

```
Disc (ISO) ──Ghidra──> decompiled .c reference (Full Disassembley/)
                              │
                     ps2xRecomp (translate)
                              │
                              v
generated C++ per-function sources (port/work/clean/restaged-baseline/)
                              │
              links against ps2xRuntime + ps2xIOP
           (patched via port/outputs/HotShotsRemastered/native/engine.patch)
                              │
                              v
                HotShotsRemastered.exe (native, Windows)
```

## Components and repositories
| Component | Responsibility | Tech | Owner |
| --- | --- | --- | --- |
| `Full Disassembley/` | Ghidra decompilation output; the reference for what the original game does | Ghidra exports (.c, functions.csv) | NovaTheDev902 |
| `ps2xRecomp` / `ps2xAnalyzer` | Static recompiler: translates PS2 MIPS binaries into native C++ | C++ | NovaTheDev902 |
| `ps2xRuntime` | CPU/memory/GS(graphics)/pad emulation, host windowing (raylib/OpenGL) | C++, CMake | NovaTheDev902 |
| `ps2xIOP` | IOP-side emulation: memory card, CD/DVD, other I/O | C++, CMake | NovaTheDev902 |
| `port/outputs/HotShotsRemastered/native/` | This project's own tracked native extensions (`engine.patch` against ps2xRuntime, `port.cmake`, docs) | C++ patch, CMake | NovaTheDev902 |
| `port/outputs/HotShotsRemastered/tools/` | Live-replay and verification tooling (`smoke_native.py`) | Python | NovaTheDev902 |
| `port/work/clean/restaged-baseline/` | Staged, generated per-function C++ translations of the game (HOTSHOTS_GENERATED_DIR input) | Generated C++ | NovaTheDev902 |
| `port/work/clean/src/` | The patched ps2xRuntime/ps2xIOP checkout (engine.patch already applied) used by the proven build | C++ | NovaTheDev902 |
| `port/work/clean/build-slot-callback/` | The current proven, working build output (CMake + Visual Studio) | Build output | NovaTheDev902 |

## Data flow
A replay run (`smoke_native.py`) launches `HotShotsRemastered.exe` with a boot file, an
optional scripted controller-input schedule (`--input-ticks`), and an isolated working
directory. The recompiled code executes guest instructions via `ps2xRuntime`'s dispatch
table; native overrides (in `hotshots_dispatch.cpp`, e.g. `native_pad_read`) intercept
specific guest function addresses (pad, memory card, etc.) and substitute host-side
behavior instead of emulating the original PS2 peripheral at the instruction level. A run
can emit a screenshot, a full RDRAM memory dump, and a trace log for post-hoc verification.

## Tech stack and tools
C++ (recompiler, runtime, IOP emulation), CMake + Visual Studio 2026 (x64) build, Python
(verification tooling), raylib/OpenGL (host rendering). No package manifest/dependency
file in the conventional sense — CMake's FetchContent pulls pinned third-party libraries
(ELFIO, fmt, libdwarf, nlohmann_json, Rabbitizer, raylib, toml11).

## Deployment and environments
Not deployed or distributed. Runs locally on the developer's own Windows machine, built
from source. No CI pipeline exists; verification is manual, via live-replay runs and the
runtime's own test suites (`ps2x_tests`, IOP test suites).

## Boundaries and contracts
The contract between the generated game translation and the runtime is the recompiled
function-call dispatch table (`g_ps2RecompiledFunctionTable`) and the native override
points registered in `hotshots_dispatch.cpp` — any guest address not covered there falls
through to the generic interpreter/recompiled path. `engine.patch` is the only place this
project modifies `ps2xRuntime`/`ps2xIOP` source; it's applied to a clean upstream
checkout at a pinned commit (recorded in `native/BUILD.md`), never edited in place in a
shared build tree.

## Cross-cutting concerns
No auth, tenancy, or hosted secrets — this is a local, single-user project. Performance
(the 120 FPS / 1080p goal) is measured via `HOTSHOTS_FPS_TRACE=1` sampling guest VSyncs and
host presents, documented per-change in `native/BUILD.md`. No credentials are used.

## Local development
Build per `port/outputs/HotShotsRemastered/native/BUILD.md`: apply `engine.patch` to a
clean `ps2xRuntime` checkout, CMake-configure and build it, then CMake-configure and build
the `HotShotsRemastered` game target against the staged translations
(`HOTSHOTS_GENERATED_DIR`). Verify a change with `tools/smoke_native.py` (a scripted live
replay with a screenshot and/or memory dump) and, for engine-level changes, the runtime's
own test suites (`ps2x_tests`, IOP suites).
