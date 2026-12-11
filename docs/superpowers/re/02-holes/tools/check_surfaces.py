#!/usr/bin/env python3
"""Validate 02-holes pin/surface/envir outputs. Read-only and static."""
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.path.join(HERE, ".."))


def rows(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    pin = rows("pin-candidates.csv")
    envir = rows("envir-records.csv")
    surface = rows("surface-map.csv")
    holes = rows("holes.csv")
    proof = json.load(open(os.path.join(DATA, "world-transform.json"), encoding="utf-8"))
    errors = []

    if len(pin) != int(proof.get("cup_candidates", -1)):
        errors.append("pin-candidates rows %d != proof cup_candidates" % len(pin))
    if any(r.get("cup_index") not in ("0", "1", "2", "3", "4") for r in pin):
        errors.append("cup_index outside 0..4")
    if any(not r.get("confidence", "").startswith("Confirmed record") for r in pin):
        errors.append("pin candidate record confidence changed")
    pin_rows = {(r["season"], r["course_id"], r["hole"]) for r in pin}
    present = {(r["season"], r["course_id"], r["hole"]) for r in holes if r["present"] == "1"}
    if len(pin_rows) != int(proof.get("cup_candidate_holes", -1)):
        errors.append("pin candidate hole rows %d != proof cup_candidate_holes" % len(pin_rows))
    if len(present) != len(pin_rows):
        errors.append("not every present hole has a five-index cup-candidate list")
    by_hole = collections.defaultdict(list)
    for r in pin:
        by_hole[(r["season"], r["course_id"], r["hole"])].append(int(r["cup_index"]))
    for key, idx in by_hole.items():
        if sorted(idx) != list(range(len(idx))):
            errors.append("cup indices not contiguous for %s: %s" % (key, idx))

    if len(envir) != 3888:
        errors.append("envir rows %d != 3888" % len(envir))
    per_hole = collections.Counter((r["season"], r["course_id"], r["hole"]) for r in envir)
    if len(per_hole) != 972 or set(per_hole.values()) != {4}:
        errors.append("envir records are not exactly four per present hole")
    if any(r["confidence"] != "Candidate" for r in envir):
        errors.append("envir record confidence changed")

    smap = {r["material_code"]: r for r in surface}
    for code, label, confidence in (("4", "green", "Inferred"),
                                    ("27", "fairway", "Inferred"),
                                    ("5", "unresolved material", "Unresolved"),
                                    ("11", "unresolved material", "Unresolved"),
                                    ("12", "unresolved material", "Unresolved")):
        if code not in smap:
            errors.append("surface code %s missing" % code)
        elif smap[code]["surface_label"] != label or smap[code]["confidence"] != confidence:
            errors.append("surface code %s label/confidence mismatch" % code)
    if int(smap["4"]["target_markers"]) != int(proof.get("green_target_markers", -1)):
        errors.append("surface-map green target count mismatch")
    if proof.get("present_rows_without_green_target_marker") != 0:
        errors.append("world-transform should now have a green marker on every present hole")
    if not (0.8 < proof.get("green_height_match_ratio", 0) <= 1.0):
        errors.append("world-transform height ratio out of bounds")

    if any("first five category-7 targets" not in r["cup_status"]
           for r in holes if r["present"] == "1"):
        errors.append("holes.csv cup_status not updated")
    if any("Partial: material 4 green" not in r["hazard_status"]
           for r in holes if r["present"] == "1"):
        errors.append("holes.csv hazard_status not updated")

    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    print("PASS: cup_candidates=%d holes=%d green_targets=%d envir=%d surfaces=%d height_ratio=%.4f" % (
        len(pin), len(pin_rows), proof.get("green_target_markers", 0), len(envir),
        len(surface), proof["green_height_match_ratio"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
