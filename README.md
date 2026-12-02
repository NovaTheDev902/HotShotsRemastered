# Hot Shots Golf Fore! PC recompiler workbench

An unofficial Windows compatibility project for the NTSC PS2 disc (SCUS-97401). The repository contains a PS2Recomp patch, build tools, and analysis metadata. Build inputs derived from the retail game are generated locally from your own disc image.

## Status

The November 30 development replay passed Tournament setup, confirmed the character and course, loaded the first hole, and played a scripted shot. The game scored the out-of-bounds penalty and returned to the tee. The intro also finished and advanced to the next attract movie. The saved Release runtime test log reports 484 passing tests.

The fastest recorded tee sample ran at about 11–12 guest ticks per second. A full hole, audible gameplay audio, original shot timing, internal 1080p rendering, and true 120 FPS remain unverified.

## Build and verify locally

- [Windows build guide](port/outputs/HotShotsRemastered/native/BUILD.md) covers the pinned upstream revision, patch, CMake configuration, local testing, and staged game build.
- [Workbench overview](port/outputs/HotShotsRemastered/README.md) describes the build inputs and runtime checks.
- [Roadmap](port/outputs/HotShotsRemastered/ROADMAP.md) tracks the remaining playable milestones.

Tests run locally. Game images, extracted assets, generated translations, binaries, captures, and saves are outside version control.

The runtime patch applies to [PS2Recomp](https://github.com/ran-j/PS2Recomp), distributed under the GNU GPL v3. See [the upstream license text](LICENSE-PS2Recomp.md).
