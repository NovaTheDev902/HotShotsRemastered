# Docs swarm 03 — docs/README.md + superpowers plans/specs/notes

## Purpose

Covers `docs/README.md` and the 9 documents under `docs/superpowers/{plans,specs,notes}/`
(excluding `re/`). Goal: inventory, check currency, find overlap and stale status, and
judge the naming/date conventions.

## Inventory

| Path | Topic | Status | Summary |
|---|---|---|---|
| `docs/README.md` | Docs-tree index | Current | Points to RE index/gaps/canonical data, plans, specs, notes, root `INDEX.md`. Accurate but omits `re/00-index/rebuild-order.md` and coverage, and does not distinguish coordination docs from plans. |
| `plans/2026-12-03-port-project-organization-and-docs.md` | Project cleanup: audit, tool reference, overlay map, sourced TODO | Executed / historical | 5-task plan producing `AUDIT.md`, `tools/README.md`, `PORT-MAP.md`, `TODO.md`. All four deliverables exist now; no separate spec (the user request is the spec). |
| `plans/2026-12-04-m0-mode-catalogue.md` | M0: enumerate every mode | Partially current | Mode catalogue from mode-select writers (`0x004F9BA8`) + menu text tables. Task 3 (live menu sweep) is explicitly deferred; M1 later corrected M0 assumptions (state 3 ≠ full mode list; menu text is readable, not glyph-encoded). |
| `plans/2026-12-04-m1-character-course-shop.md` | M1: select screens + shop/coupon flow | In progress | Resolves PINCH-HIT's coupon confirmation, inventory write, `MENU 0x51BEA8`, maps state-3 item codes, verifies with a tick-based replay. Dispatch board: confirmation checkpoint proven, shop/coupon live flow still open. |
| `plans/2026-12-04-m2-tournament-full-round.md` | M2: full tournament round | Active, paused | Putting, hole completion, hole 2, scorecard, round save. Amended in place 2026-12-07: Task 1 receipt has wrong provenance (hash `8bfd6f…` vs baseline `62faea…` / current `f3b45…`), Task 2 static finding done but live `+0x1CD` uncaught, M2.3 is the blocker, M2.4/5 gated. Paused by the RE wave. |
| `plans/2026-12-07-systematic-re-20.md` | 20-owner static RE wave | Status line stale | 19 domain owners + a cross-check/index owner; no game execution allowed. Says "Status: active", but all 19 folders and `00-index` outputs now exist, so the wave appears complete or near-complete and needs a status refresh. |
| `plans/2026-12-07-subagent-game-completion.md` | Dispatch/ownership board for the spec's milestones | Current, header stale | Ownership rules, M2.1–M2.5 table with acceptance checks, M8/build parts, later-milestone queue. Header says "active milestone is M2" while its own 2026-12-07 note says M2 live probes are paused. |
| `specs/2026-12-04-game-completion-design.md` | Game-completion design | Current / authoritative | Intent, goals/non-goals/anti-goals, constraints, chosen approach, M0–M8 milestones, and the relationship to project cleanup. Source of truth for milestone order and acceptance bar. |
| `notes/m2-baseline.md` | M2.1/M2.2 verification snapshot | Partially stale | Records the three executable hashes, the proven tick schedule, the `+0x1CD` phase-setter evidence from `FUN_0055df50`/`FUN_00560c70`. Its closing claim that the PINCH-HIT paragraph "is not in the main tree's working copy" is now false (see Accuracy). |
| `notes/build-test-status.md` | Pad-packet fix build/test audit | Snapshot, stale by design | `test_pad_packet_order.py` passes now / fails on HEAD; `ps2x_tests` 484/484 and 4 IOP suites green but on pre-change binaries; no fresh build; `engine.patch` trailing whitespace noted. Self-labelled stale. |

## Accuracy of existing docs

- **m2-baseline.md vs the M2 plan (contradiction).** `notes/m2-baseline.md` says the
  `PINCH-HIT.md` update from worktree `9491b0e` is *not* in the main working copy, but the
  M2 plan's 2026-12-07 note says it is now merged, and `PINCH-HIT.md:46` does contain the
  "phase setter, not a stroke counter" paragraph. The note is out of date on that point.
- **build-test-status.md (stale numbers).** The green 484-test and IOP results come from
  binaries dated 2026-11-30 / 2026-11-21 while runtime source is 2026-12-04. 484 still
  matches the latest counts quoted in `native/BUILD.md`/`PERFORMANCE.md`, so the count is
  not wrong, but the note is not fresh verification and says so itself.
- **M2 plan (internal tension).** Global Constraints calls `fps-cmsar` a proven
  tournament tee + full swing baseline, then a 2026-12-07 caveat says no capture is
  Tournament mode 6 and the schedule is only a swing/menu baseline. The caveat is the
  accurate one; the earlier prose over-claims.
- **Dangling reference.** The M0 plan cites the session ledger
  `.superpowers/sdd/2026-12-04-m0-mode-catalogue/progress.md`, which does not exist on disk.
- **Cross-references that do resolve:** `PINCH-HIT.md`, `MODE-CATALOGUE.md`, `AUDIT.md`,
  `PORT-MAP.md`, `TODO.md`, `tools/README.md`, `ROADMAP.md`, `TESTING.md`, `BUILD.md`,
  `PERFORMANCE.md`, `re/09-tournament/M2-NOTE.md`, `re/00-index/gaps.md` all exist
  (`ADR-001` exists as `ADR-001-120fps-1080p-path.md`).

## Issues found

1. **Status is duplicated across 3–4 documents per milestone** (spec, plan checkboxes,
   dispatch board, notes, and `PINCH-HIT.md`/`MODE-CATALOGUE.md`). They already disagree
   about M2 ("active" vs paused) and about the PINCH-HIT merge.
2. **No status field or "last updated" line** in most docs. Currency must be inferred from
   prose, embedded notes, or checkboxes.
3. **Notes are undated in their filenames** (`m2-baseline.md`, `build-test-status.md`),
   unlike plans/specs which are `YYYY-MM-DD-*`.
4. **Filename date ≠ freshness.** The M2 plan is dated 2026-12-04 but carries 2026-12-07
   amendments; without opening the file a reader would assume it is older than it is.
5. **Executed and active plans share one flat directory** with no archive or status marker
   (the port-organization plan is done; M2 is paused).
6. **The dispatch board is not a plan** (no tasks/checkboxes) yet lives in `plans/`.
7. **RE-wave status is ambiguous** between the wave plan ("active"), the dispatch board
   ("resume M2 only after gap review"), and the completed-looking `re/` output tree.
8. **Missing ledger file** referenced by the M0 plan.

## Organization recommendations

- **Add a status header block to every plan/spec/note** (`Status: active | paused |
  complete | superseded`, `Updated: YYYY-MM-DD`, `Supersedes:`), keeping the body as the
  record. *Risk: low.* Fixes issues 2, 4 and most of 1 without moving anything.
- **Rename notes to the dated convention**: `notes/2026-12-07-m2-baseline.md`,
  `notes/2026-12-07-build-test-status.md`. *Risk: low* (links in the M2 plan/dispatch board
  would need updating).
- **Archive executed plans** into `plans/archive/` (start with the 2026-12-03
  port-organization plan) and mark completed notes `superseded`. *Risk: low.*
- **Reclassify the dispatch board**: move `2026-12-07-subagent-game-completion.md` to
  `notes/` (or add `plans/README.md` explaining which files are plans vs coordination
  docs). *Risk: low.*
- **Pick one status ledger per milestone** (the dispatch board) and have plans link to it
  instead of restating milestone status. *Risk: medium effort, low technical risk*; reduces
  issue 1 permanently.
- **Correct or supersede `notes/m2-baseline.md`'s PINCH-HIT sentence**, and refresh the RE
  wave plan's status line once the `re/` owner confirms completion. *Risk: low.*

## Open questions

- Is the 19-domain RE wave complete, or still accepting gap fixes? Only the `re/` owner
  can confirm; it decides whether `2026-12-07-systematic-re-20.md` should be marked complete.
- Should M2 resume now, or stay paused until the gap register's P0 items are reviewed?
- Was the port-organization plan's Task 1/Task 5 push actually completed, or only its local
  documentation tasks?
- Is the `PINCH-HIT.md` M2 paragraph committed, or only present in the working copy?
- Do notes belong in `notes/` with dates, or should they be folded into the owning plan as
  appendices once superseded?
