# Canonical data sources

When two inventories describe the same table, this file names the one that is authoritative.
A view may be regenerated from the canonical source; a hand edit to a view is a bug.

## Coupons and passwords

**Canonical:** `06-shop-items/coupons.csv` — 102 rows, one per OFFMN `0x5BF4C0` password.
It carries the full effect view: `type`, `type_name`, `arg`, `target_low/high`, `category`,
`unlocks`, `catalog_price`, `effect_case`, `effect_api`, `effect_note`, and
`in_game_message`.

Views (same 102 codes, narrower columns):

- `05-equipment/coupons.csv` — equipment-focused view; `05-equipment/equipment-coupons.csv`
  is its 20-row club/ball subset.
- `10-progression/passwords.csv` — progression-focused view with `detail_owner`.

Do not add or change a coupon in a view. Regenerate the view from `06-shop-items/coupons.csv`;
if the counts diverge from 102, the view is stale and `tools/verify_counts.py` should fail.

## Course shape, par and yardage

- `02-holes/par-table.csv` is canonical for per-course hole par: 243 rows (12×18 + 3×9),
  read from `0x513390` in four identical saved RDRAM dumps. `holes.csv` projects it onto
  every seasonal copy that exists (SSN0–3 for courses 01–13, SSN0 for 14–15);
  `01-courses/courses.csv` sums it into `par_total` as a **confirmed** copy, not an
  independent measurement.
- `02-holes/course-summary.csv` is canonical for the regular-hole count and the regular-hole
  yardage sum, including the separate extra-slot yardage for the 10-slot short courses.
- `01-courses/courses.csv` carries `yardage_total` as an **inferred** copy of
  `regular_total_yards`; it is not an independent measurement.
- `holes.csv` is canonical for a single hole; `course-summary.csv` is derived from it by
  `02-holes/tools/summarize_courses.py`.

## Holes and characters

- `02-holes/holes.csv` is canonical for the 1,140 course/season/hole rows.
- `03-characters/characters.csv` is canonical for the 24-character roster; the five numeric
  stat fields are owned by `03-characters/character-stats.csv` (see below).
- `05-equipment/equipment.csv` is canonical for the 16 base club/ball items; the
  descriptions and coupons are separate files, not additional base items.
- `09-tournament/events.csv` is canonical for the 128 event title assets; the
  event→course/season/tee/field mapping is still `Unresolved`.

## Character stats

**Canonical:** `03-characters/character-stats.csv` for the five per-character numeric stats
(power, control, impact, spin, curve). `03-characters/characters.csv` and
`18-ai/ai-profiles.csv` carry copies that agree today; regenerate them, do not hand-edit.

## Tournament stage records

**Canonical:** `09-tournament/stage-config.csv` — the 9 active stage records plus the stage-9
sentinel row, with course/season/tee names. `08-encounters/tournament-stages.csv` holds the
same 9×20-byte records plus `featured_character`; treat it as a view until that column is
merged into 09 (owner decision noted in the gap register). `09-tournament/stage-password.csv`
is a one-row view of `06-shop-items/coupons.csv` (`XKWGFZ`) and must not be hand-edited.

## Menu text

`12-ui-text/messages.csv` is canonical for MENU text. `06-shop-items/messages.csv` (470
records) is a shop-scoped slice and a view.
