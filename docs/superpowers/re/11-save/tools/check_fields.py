#!/usr/bin/env python3
"""Check fields.csv for ordering, overlaps, bounds and reporting of gaps."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

TOTAL = 0x1F194
HERE = Path(__file__).resolve().parent
path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "fields.csv"


def number(text: str) -> int:
    return int(text, 0) if text else 0


rows = list(csv.DictReader(path.open(newline="", encoding="utf-8")))
print(f"rows={len(rows)} total=0x{TOTAL:X}")
last_end = 0
errors = 0
for i, row in enumerate(rows, 1):
    start = number(row["offset"])
    size = number(row["size"])
    end = start + size
    if start < last_end:
        print(f"OVERLAP row {i}: 0x{start:X} < previous end 0x{last_end:X}")
        errors += 1
    if end > TOTAL:
        print(f"OUT OF BOUNDS row {i}: 0x{end:X} > 0x{TOTAL:X}")
        errors += 1
    if start > last_end:
        print(f"GAP 0x{last_end:05X}..0x{start:05X} ({start - last_end} bytes) before row {i} {row['field']}")
    last_end = max(last_end, end)
if last_end < TOTAL:
    print(f"GAP 0x{last_end:05X}..0x{TOTAL:05X} ({TOTAL - last_end} bytes) at end")
print(f"covered_end=0x{last_end:X} errors={errors}")
sys.exit(1 if errors else 0)
