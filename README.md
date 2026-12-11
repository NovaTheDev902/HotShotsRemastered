# Hot Shots Golf Fore! PC recompiler workbench

An unofficial Windows compatibility project for the NTSC PS2 disc (SCUS-97401). The repository contains a PS2Recomp patch, build tools, and analysis metadata. Build inputs derived from the retail game are generated locally from your own disc image.

## Status

The November 30 development replay passed Tournament setup, confirmed the character and course, loaded the first hole, and played a scripted shot. The game scored the out-of-bounds penalty and returned to the tee. The intro also finished and advanced to the next attract movie. The saved Release runtime test log reports 484 passing tests.

Two of those observations are not yet backed by the static evidence: no capture has been confirmed as Tournament mode (`GAP-M2-01`, P0), and the movie-overlay handoff is still open (`GAP-MOVIE-02`). See `docs/superpowers/re/00-index/gaps.md`.

The fastest valid tee sample ran at 11.33 guest ticks per second (a Dec 2 run measured 9.04; the 11.6 sample was judged unsuitable). A full hole, audible gameplay audio, original shot timing, internal 1080p rendering, and true 120 FPS remain unverified.

## Build and verify locally

- [Windows build guide](port/outputs/HotShotsRemastered/native/BUILD.md) covers the pinned upstream revision, patch, CMake configuration, local testing, and staged game build.
- [Workbench overview](port/outputs/HotShotsRemastered/README.md) describes the build inputs and runtime checks.
- [Roadmap](port/outputs/HotShotsRemastered/ROADMAP.md) tracks the remaining playable milestones.
- [Project TODO](port/outputs/HotShotsRemastered/TODO.md) is the verbose, sourced list of open work items.

Tests run locally. Game images, extracted assets, generated translations, binaries, captures, and saves are outside version control.

The runtime patch applies to [PS2Recomp](https://github.com/ran-j/PS2Recomp), distributed under the GNU GPL v3. See [the upstream license text](LICENSE-PS2Recomp.md).
