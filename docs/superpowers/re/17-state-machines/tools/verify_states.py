#!/usr/bin/env python3
"""Validate states.csv: columns, evidence, confidence labels, coverage."""

from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

CSV = Path(__file__).resolve().parents[1] / "states.csv"
REQUIRED = {
    "machine",
    "object",
    "field",
    "value",
    "meaning",
    "transition",
    "evidence",
    "confidence",
}
ALLOWED = {"Confirmed", "Inferred", "Unresolved"}

with CSV.open(newline="", encoding="utf-8") as handle:
    reader = csv.DictReader(handle)
    rows = list(reader)
    fields = reader.fieldnames or []

errors: list[str] = []
if set(fields) != REQUIRED:
    errors.append(f"columns: {fields}")
for index, row in enumerate(rows, start=2):
    if not row["evidence"].strip():
        errors.append(f"line {index}: no evidence")
    if row["confidence"] not in ALLOWED:
        errors.append(f"line {index}: bad confidence {row['confidence']!r}")
    if not row["machine"].strip() or not row["field"].strip():
        errors.append(f"line {index}: missing machine/field")

machines = Counter(row["machine"] for row in rows)
confidences = Counter(row["confidence"] for row in rows)
print(f"rows={len(rows)}")
print(f"machines={len(machines)}")
for name, count in machines.items():
    print(f"  {count:2d}  {name}")
print(f"confidence={dict(confidences)}")
if errors:
    print("FAIL")
    for error in errors:
        print("  " + error)
    sys.exit(1)
print("PASS")
