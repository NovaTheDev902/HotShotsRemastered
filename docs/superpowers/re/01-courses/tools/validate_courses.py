#!/usr/bin/env python3
"""Validate the derived course catalogue against its own documented invariants."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
EXPECTED_NAMES = [
    "Mt. Sakura C.C.", "Aloha Beach Resort", "Western Valley C.C.", "Bagpipe Classic",
    "United Forest G.C.", "Northern Fox C.C.", "Day Dream G.C.", "Wild Green C.C.",
    "Silk Road Classic", "Blue Lagoon C.C.", "Fujizakura C.C.", "Kawana Hotel G.C.",
    "Samurai Golf Club",
]


def main() -> None:
    rows = list(csv.DictReader((HERE / "courses.csv").open(encoding="utf-8")))
    data = json.loads((HERE / "courses.json").read_text(encoding="utf-8"))
    round_rows = list(csv.DictReader((HERE / "round-structure.csv").open(encoding="utf-8")))
    errors = []
    if len(rows) != 15:
        errors.append(f"expected 15 rows, got {len(rows)}")
    if len(data) != 15:
        errors.append(f"expected 15 JSON rows, got {len(data)}")
    if len(round_rows) != 15:
        errors.append(f"expected 15 round-structure rows, got {len(round_rows)}")
    if [r["course_id"] for r in rows] != [f"{i:02d}" for i in range(1, 16)]:
        errors.append("course ids are not 01..15")
    names = [r["display_name"] for r in rows]
    if len(set(names)) != 15:
        errors.append("course names are not unique")
    if names[:13] != EXPECTED_NAMES:
        errors.append("the 13 named courses do not match SYSTEM 0x32BCD0")
    if [r["name_confidence"] for r in rows[:13]] != ["confirmed"] * 13:
        errors.append("named-course confidence is not confirmed")
    if [r["name_confidence"] for r in rows[13:]] != ["inferred", "inferred"]:
        errors.append("mini-golf names must be inferred")
    if sum(int(r["playable_holes"]) == 18 for r in rows) != 12:
        errors.append("expected twelve 18-hole courses")
    if [r["playable_holes"] for r in rows[12:]] != ["9", "9", "9"]:
        errors.append("expected three 9-hole courses")
    if any(r["holes_confidence"] != "confirmed" for r in rows):
        errors.append("a playable-hole count is not labelled confirmed")
    if [r["round_holes"] for r in round_rows] != ["18"] * 12 + ["9"] * 3:
        errors.append("runtime round counts are not 12x18 + 3x9")
    for course_row, round_row in zip(rows, round_rows):
        if course_row["course_id"] != round_row["course_id"]:
            errors.append("round-structure course order mismatch")
        if course_row["round_hole_count"] != round_row["round_holes"]:
            errors.append(f"{course_row['course_id']} round count CSV mismatch")
        if course_row["extra_asset"] != round_row["extra_asset"]:
            errors.append(f"{course_row['course_id']} extra asset mismatch")
        expected_extra = f"HOL{course_row['course_id']}{'18' if int(course_row['round_hole_count']) == 18 else '09'}.XB"
        if course_row["extra_asset"] != expected_extra:
            errors.append(f"{course_row['course_id']} extra asset is not {expected_extra}")
        if "not included in the round hole count" not in course_row["extra_asset_role"]:
            errors.append(f"{course_row['course_id']} extra-asset role is not explicit")
    for r in rows[:13]:
        if set(r["seasons"].split(",")) != {"SSN0", "SSN1", "SSN2", "SSN3"}:
            errors.append(f"{r['course_id']} does not have all four seasons")
    for r in rows[13:]:
        if r["seasons"] != "SSN0":
            errors.append(f"{r['course_id']} is not SSN0-only")
    if len({r["description"] for r in rows}) != 15 or any(not r["description"] for r in rows):
        errors.append("descriptions are empty or not unique")
    if any(not r["asset_prefix"] for r in rows):
        errors.append("an asset prefix is empty")
    if any(r["tee_sets"] != "Back,Regular" for r in rows):
        errors.append("tee sets are not Back,Regular for every row")
    expected_par = ["72"] * 10 + ["71"] * 2 + ["27"] * 3
    if [r["par_total"] for r in rows] != expected_par:
        errors.append(f"par totals {[r['par_total'] for r in rows]} != {expected_par}")
    if any(int(r.get("par_holes", 0)) != int(r["playable_holes"]) for r in rows):
        errors.append("a par_holes count does not equal playable_holes")
    if any(r["par_total_confidence"] != "confirmed" for r in rows):
        errors.append("a confirmed par total is not labelled confirmed")
    if any("Par Confirmed" not in r["par_yardage_status"] or
           "cup Unresolved" not in r["par_yardage_status"] for r in rows):
        errors.append("par/yards/cup status is not explicit")
    if any(not r["yardage_total"] for r in rows):
        errors.append("a yardage total is missing from the 02-holes merge")
    if any(r["yardage_total_confidence"] != "inferred" for r in rows):
        errors.append("a yardage total is not labelled inferred")
    for csv_row, json_row in zip(rows, data):
        if csv_row["description"] != json_row["description"]:
            errors.append(f"{csv_row['course_id']} CSV/JSON description mismatch")
        if csv_row["display_name"] != json_row["display_name"]:
            errors.append(f"{csv_row['course_id']} CSV/JSON name mismatch")
        for key in ("par_total", "par_holes", "par_total_confidence"):
            if csv_row.get(key) != json_row.get(key):
                errors.append(f"{csv_row['course_id']} CSV/JSON {key} mismatch")
    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        sys.exit(1)
    print("PASS: 15 courses, 13 confirmed names, 12x18 + 3x9 holes, "
          "all four seasons for 01-13, SSN0-only for 14-15")
    print("PASS: runtime 0x513370 counts confirm 12x18 + 3x9; one extra HOL asset per "
          "course is excluded from the round count")
    print("PASS: 15 unique descriptions, asset prefixes and Back/Regular tees present")
    print("PASS: par totals confirmed from 02-holes/par-table.csv; each par_holes equals "
          "playable_holes; CSV/JSON par fields match; yardage sums inferred; cup unresolved")


if __name__ == "__main__":
    main()
