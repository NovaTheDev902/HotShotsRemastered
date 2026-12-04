# Local/GitHub tracked-file audit

This records what's actually pushed to `origin` (`NovaTheDev902/HotShotsRemastered`, public) versus what exists only in the local checkout, and why. Re-run the checks below after adding any new top-level directory or `.gitignore` pattern, since this file goes stale otherwise.

## What's on GitHub

- **`Full Disassembley/`** — the Ghidra analysis *metadata*, not the decompilation itself: function-name/address CSVs, cross-reference listings, selected hand-picked decompiled `.c` samples, SDK label tables, overlay-header JSON, and the Ghidra/analyzer run logs, organized under `02-boot-SCUS_974.01/`, `03-gui-NTGUI2.ELF/` (not currently tracked — see Known gaps), `04-overlays/<GAME|MENU|MOVIE|OFFMN|ONMN|SYSTEM>/`, `05-symbols-labels/`, and `06-analysis-logs/` (not currently tracked — see Known gaps).
- **`port/outputs/HotShotsRemastered/`** — the actual port: the runtime patch (`native/engine.patch`), the CMake build wiring (`native/port.cmake`), the live-DX11/GS-trace/VU-replay diagnostic tools (`native/*.cpp`, `native/*.h`), the 29 Python/Java staging and recovery tools (`tools/`), and the project's own narrative docs (`README.md`, `ROADMAP.md`, `PINCH-HIT.md`, `ADR-001-120fps-1080p-path.md`, `TESTING.md`, `native/BUILD.md`, `native/PERFORMANCE.md`).
- **`docs/superpowers/`** — the brainstorming design doc and the writing-plans implementation plan behind this cleanup and the game-completion effort.
- **Root files** — `README.md` (project overview and status), `LICENSE-PS2Recomp.md` (the upstream PS2Recomp GPLv3 text this project's runtime patch applies against), and `.gitignore` itself.

## What's local-only and why

| Pattern (from `.gitignore`) | What it excludes | Why |
|---|---|---|
| `*.iso`, `*.PSS`, `*.pss`, `*.ISO` | The retail disc image and any extracted movie/stream files | Copyrighted retail content — never committed, by design; every build step that needs it reads it from a locally-supplied copy. |
| `Full Disassembley/01-iso-extraction/`, `Full Disassembley/**/SCUS_974.01`, `Full Disassembley/**/*.ELF`, `Full Disassembley/**/*.BIN` | The raw extracted filesystem, boot ELF, GUI ELF, and overlay binaries | Exact copies of copyrighted disc content. |
| `Full Disassembley/**/decompiled-all/`, `Full Disassembley/**/disassembly.txt`, `Full Disassembley/**/*-output/`, `Full Disassembley/**/*.cpp`, `Full Disassembley/**/*.c` | The bulk, one-file-per-function Ghidra decompiler output (15,091 `.c` files across all 8 binaries) | Regenerable from the tracked Ghidra scripts (`tools/*.java`) against a locally supplied disc — not worth tracking, and large. |
| `port/work/PS2Recomp/`, `port/work/native-runtime-candidate/` | Full nested git checkouts of the upstream PS2Recomp runtime and a candidate fork | Each has its own history; this repo only tracks the patch (`native/engine.patch`) applied on top. |
| `port/work/hotshots-generated/`, `port/work/hotshots-native-build/`, `port/work/clean/`, `port/work/ps2recomp-build/`, `port/work/hot-shots-fore/`, `port/work/ghidra-projects/`, `port/work/hotshots-prepared/`, `port/work/hotshots-disc/`, `port/work/vu1-captures/` | Staged/generated C++, build trees, Ghidra project files, the prepared disc tree, and captured VU1 state | All regenerable from the tracked tools plus a locally supplied disc; `port/work/clean/` specifically holds every one-off investigation session referenced throughout `BUILD.md`, `PINCH-HIT.md`, and `PERFORMANCE.md` — those sessions are evidence trails, not deliverables. |
| `/Easter Eggs/` | Local research into in-game strings, passwords, and hidden content found in the disc's binaries | Derived from copyrighted disc content; also not relevant to the build itself. |
| `/port/outputs/HotShotsRemastered/diagnostics/` | Local diagnostic capture output | Machine-specific, regenerable. |
| `mc0/`, `mc1/`, `__pycache__/`, `*.pyc` | Memory-card host folders the runtime creates, and Python bytecode caches | Runtime/build byproducts, not source. |
| `*.log`, `*.ram`, `*.tlog`, `*.obj`, `*.pdb`, `*.exe`, `*.irx`, `*.IRX`, `*.ghidra` | Build and run artifacts | Standard build-output exclusions. |

**Confirmed:** `git ls-files | grep -i '\.iso$'` returns nothing — the retail ISO itself has never been tracked, even though it sits at the repository root locally (it's `*.iso`-gitignored). `git status --short` is clean as of this audit (2026-12-04) — nothing reviewed and committed in this session is sitting unpushed except by your own choice.

## Known gaps

- **`Full Disassembley/03-gui-NTGUI2.ELF/` and `Full Disassembley/06-analysis-logs/` aren't tracked**, even though `Full Disassembley/README.md` documents them as part of the folder structure and nothing in `.gitignore` explicitly excludes them (they're not boot/overlay binaries, not bulk decompiler output). This looks like an oversight rather than a deliberate exclusion — the metadata-only files in those two directories (the NTGUI `functions.csv`/`overlay-references.txt`/`selected-decompiled.c`, and the Ghidra/analyzer run logs) are the same kind of small, non-copyrighted artifact that *is* tracked for every other binary. Worth either tracking them or adding an explicit `.gitignore` comment explaining why they're excluded, so a future reader doesn't have to guess.
- **No broken relative links** were found across any tracked Markdown file (`README.md`, `ROADMAP.md`, `PINCH-HIT.md`, `ADR-001-120fps-1080p-path.md`, `TESTING.md`, `native/BUILD.md`, `native/PERFORMANCE.md`, `Full Disassembley/README.md`, and the `docs/superpowers/` plan and design doc) as of this audit.
- **`tools/` has no reference document** — none of the 29 tracked tool scripts (19 Python, 10 Java) has a one-line description anywhere a reader would find without opening the file. This is being closed next, in `tools/README.md`.
- **No file ties a decompiled overlay/binary to the rebuilt output it becomes** — the pipeline from `Full Disassembley/` through `port/work/hotshots-generated/` to the native build is understood by whoever last worked on it, but isn't written down. This is being closed next, in `PORT-MAP.md`.
