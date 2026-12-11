#!/usr/bin/env python3
"""Check every FUN_<addr>:<line> citation in states.csv is in range."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[5]
DECOMP = ROOT / "Full Disassembly" / "04-overlays" / "GAME" / "decompiled-all"
CSV = HERE.parents[1] / "states.csv"

by_addr: dict[str, Path] = {}
for path in DECOMP.glob("FUN_*.c"):
    match = re.match(r"FUN_([0-9a-fA-F]{8})_", path.name)
    if match:
        by_addr[match.group(1).lower()] = path

pattern = re.compile(r"FUN_([0-9a-fA-F]{8}):(\d+)")
errors: list[str] = []
checked = 0
with CSV.open(newline="", encoding="utf-8") as handle:
    for row in csv.DictReader(handle):
        for addr, line_text in pattern.findall(row["evidence"]):
            checked += 1
            path = by_addr.get(addr.lower())
            if path is None:
                errors.append(f"{row['machine']}: missing FUN_{addr}")
                continue
            line = int(line_text)
            count = sum(1 for _ in path.open(encoding="utf-8", errors="replace"))
            if line > count:
                errors.append(f"{row['machine']}: FUN_{addr} line {line} > {count}")
print(f"references={checked} files={len(by_addr)}")
if errors:
    print("FAIL")
    for error in errors:
        print("  " + error)
    sys.exit(1)
print("PASS")
