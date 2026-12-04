# AGENTS.md — workspace of m2-tournament-full-round

Instructions for coding agents. Humans: read PROJECT.md first.

## Read before you write anything
1. `PROJECT.md` — what we build and why, and who to ask.
2. `ARCHITECTURE.md` — the boxes and their names.
3. `CONSTITUTION.md` — non-negotiable rules.
4. `CONTRACTS/` — what each repo promises the others.
5. `DECISIONS/` — RFCs (proposals, approved or not) and the ADRs they left behind.

## Tooling defaults
- Python repos use `uv` (`uv add`, `uv sync`, `uv run`) — never `pip`. Each repo commits its own `uv.lock`.
- Each repo records its code layout (`groundwork.py layout`, run inside it): the GroundWork standard folders, or "keep" —
  its own structure, where new code follows the existing patterns. Follow what the repo recorded.

## Code quality
Run `groundwork.py verify` after every change (it runs the commands below) and fix what fails. Never weaken a rule,
add an ignore comment or skip a test to make it pass; an ignore needs a reason on the same line.

- (none yet: they appear when code is added)

1. Reuse before writing: look in CODEMAP.md and search for an existing function first. Never copy-paste a block.
2. Make the smallest change that meets the spec. No speculative abstractions, options or layers.
3. Never swallow errors (no empty catch, no blind `except Exception`). Handle them at the entry point.
4. Validate input where it enters (routes, commands, consumers). Parameterised SQL only; no shell built from input.
5. Add a dependency only with the package manager, after checking it exists and is maintained; prefer what is already used.
6. Comments say why, never what. No commented-out code; no TODO without a tracked item.
7. Names come from the domain (PROJECT.md glossary); no Manager/Helper/Util names.
8. Test behaviour through public functions; mock only connectors to outside systems. A test must fail when the code is wrong.
9. Log through the project's logger, never print in core code, and never log secrets or personal data.
10. Keep files under the size limit and functions short; split by responsibility.

## Working across repos
- This is the **workspace**: it owns boundaries. Each repo owns its craft.
- Stay in the repo you were asked about. A change that needs another repo is a conversation,
  not a quiet cross-repo edit — say what the other repo needs and let the user decide.
- Anything two repos must agree on is settled here first (RFC, then CONTRACTS/), then built
  in each repo against a pinned contract version.

## Process (enforced by the groundwork plugin)
Interview → RFC → human approval → spec → plan → tasks → evals → implement → handover.
You cannot approve documents; only the user can, with `/groundwork-specflow:approve`.

## Repositories
One repo, STANDALONE (no separate workspace level): HotShotsRemastered — this checkout,
containing the decompilation reference, native engine extensions, and recompiled-game
build tooling. See ARCHITECTURE.md's *Components and repositories* for the breakdown.

## Build, test, and verify
No package manifest; see `port/outputs/HotShotsRemastered/native/BUILD.md` for the exact
CMake/Visual Studio commands (engine build, game build, runtime test suites). Verify a
gameplay change with `python port/outputs/HotShotsRemastered/tools/smoke_native.py
<exe> <boot> --input-ticks "..." --log <path>` (a scripted live replay); verify an
engine-level change by rebuilding `ps2x_tests`/the IOP test suites and running them.
