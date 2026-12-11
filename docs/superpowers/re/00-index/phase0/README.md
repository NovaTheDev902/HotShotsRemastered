# Phase 0 content worklists

These files are generated from the owner inventories on 2026-12-07 by
`build_worklists.py`. They exist so Phase 0 has a concrete, row-level checklist instead of a
promise; they are **not completed truth**.

| File | Rows | Meaning |
|---|---:|---|
| `course-shape.csv` | 15 | Course slot count, playable holes, regular/extra yardage, extra-slot role |
| `holes-truth.csv` | 972 | Per present course/season/hole par, yardage, confidence, and gap note; the 168 absent slots stay in `02-holes/presence.csv` |
| `characters-truth.csv` | 24 | Character roster with the unresolved numeric-stat fields named |
| `equipment-truth.csv` | 16 | Base clubs/balls with 06 catalog price or `Not sold`; stats unresolved |
| `events-128.csv` | 128 | Event title assets with course/season/tee/field still unresolved |

Every row keeps a source and a `Confirmed`/`Inferred`/`Unresolved` label. The remaining
unresolved counts are tracked in `../gaps.md`; Phase 0 is not complete until those P0 rows
are closed. Do not mark a worklist row `Confirmed` without a new static address or a
captured runtime field.

Regenerate:

```bash
cd docs/superpowers/re/00-index/phase0
py -3 build_worklists.py
```
