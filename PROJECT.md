# m2-tournament-full-round — Project

> Business context, not technical detail. Written for a new teammate, a stakeholder, or an
> agent that needs to know *why* this exists. Technical shape lives in ARCHITECTURE.md.
> Never guess a fact here: ask the user.

## What this is
A personal reverse-engineering and static-recompilation project: "Hot Shots Golf Fore!" (PS2,
SCUS-97401) is decompiled and statically recompiled into a native Windows executable
("HotShotsRemastered"), reusing the ps2xRecomp/ps2xRuntime/ps2xIOP toolchain. Not for public
release.

## Who it is for
The developer, as a personal project — understanding and reviving a PS2 game at native
resolution and frame rate, well beyond its original hardware's limits.

## Why now / what success looks like
Success is the entire game fully rebuilt and working: every original mode (Tournament,
VS, and the rest) playable start to finish, running natively at 120 FPS and 1080p, with no
missing-dispatch or input-routing gaps blocking progress through gameplay.

## Scope
**In scope:** Decompiling/recompiling all game logic (GAME/MENU/OFFMN/ONMN/MOVIE overlays
and SYSTEM), the native runtime (ps2xRuntime/ps2xIOP), and verifying every mode plays to
completion at the target performance.
**Explicitly out of scope:** Publishing or distributing the recompiled game or any disc
assets; multiplayer/network features not present in the original.

## Who works on what
| Person | Role | Owns / ask them about | Contact (email / chat handle) |
| --- | --- | --- | --- |
| NovaTheDev902 (Brayden) | Sole developer | Everything — all code, decisions, and direction | NovaTheDev902@users.noreply.github.com |

## Stakeholders and decision makers
NovaTheDev902 (Brayden) is the sole stakeholder and decision maker for scope, direction, and
release (this project is not released publicly).

## Repositories in this product
One repo: this one (HotShotsRemastered), containing the decompiled source reference
(`Full Disassembley/`), the recompilation output and native engine extensions
(`port/`), and project docs.

## Glossary
- **Overlay** — a PS2-side loadable code module (GAME, MENU, OFFMN, ONMN, MOVIE, SYSTEM); several
  share the same load address, so a guest address alone doesn't identify a function.
- **EE** — the PS2's main CPU (Emotion Engine, MIPS-based); **IOP** — the PS2's I/O coprocessor,
  handling pads, memory cards, and CD/DVD.
- **Static recompilation** — translating the original PS2 binary's machine code directly into
  native C++ ahead of time (via ps2xRecomp), rather than interpreting/JIT-compiling it at runtime.
- **Live replay** — running the recompiled executable with a scripted controller input schedule
  (`smoke_native.py --input-ticks`) to reach and verify a specific game state automatically.
