#!/usr/bin/env python3
"""Validate the Phase 0 worklists: counts, required columns, sources, and labels."""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = {
    "course-shape.csv": 15,
    "holes-truth.csv": 972,
    "characters-truth.csv": 24,
    "equipment-truth.csv": 16,
    "events-128.csv": 128,
}
REQUIRED = {
    "course-shape.csv": ["course_id", "source"],
    "holes-truth.csv": ["course", "season", "hole", "par", "source", "confidence"],
    "characters-truth.csv": ["id", "name", "stat_power", "stat_control", "stat_impact", "stat_spin", "source", "confidence"],
    "equipment-truth.csv": ["kind", "name", "source", "confidence"],
    "events-128.csv": ["event_id", "source", "confidence"],
}
LABELS = ("Confirmed", "Inferred", "Unresolved")


def read(name: str) -> tuple[list[str], list[dict[str, str]]]:
    with (HERE / name).open(encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        return list(r.fieldnames or []), list(r)


def main() -> int:
    errors = []
    for name, expected in EXPECTED.items():
        fields, rows = read(name)
        if len(rows) != expected:
            errors.append(f"{name}: rows={len(rows)}, expected {expected}")
        for col in REQUIRED[name]:
            if col not in fields:
                errors.append(f"{name}: missing column {col}")
        for i, row in enumerate(rows, start=2):
            if not row.get("source", "").strip():
                errors.append(f"{name}:{i}: blank source")
            conf = row.get("confidence", "")
            if not any(label in conf for label in LABELS):
                errors.append(f"{name}:{i}: no Confirmed/Inferred/Unresolved label")
        if name == "holes-truth.csv":
            par_rows = [r for r in rows if r.get("par")]
            if len(par_rows) != 918:
                errors.append(f"holes-truth.csv: par rows={len(par_rows)}, expected 918")
            if any("Confirmed" not in r.get("par_confidence", "") for r in par_rows):
                errors.append("holes-truth.csv: a filled par is not Confirmed")
            if any(r.get("hole_kind") == "extra" and r.get("par") for r in rows):
                errors.append("holes-truth.csv: an extra slot has a par")
        if name == "course-shape.csv":
            if any(not r.get("par_total") for r in rows):
                errors.append("course-shape.csv: a par total is missing")
            if any(r.get("round_includes_extra") != "No" for r in rows):
                errors.append("course-shape.csv: round_includes_extra is not resolved to No")
    if errors:
        print("FAIL")
        for e in errors[:20]:
            print(" -", e)
        return 1
    print("PASS: 5 worklists, 15/972/24/16/128 rows, sources and labels present; "
          "918 confirmed pars, 54 present extra slots without one (60 possible)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
