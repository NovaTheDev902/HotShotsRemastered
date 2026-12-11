#!/usr/bin/env python3
"""Validate the 24-row character stat CSV against SYSTEM.BIN and its consumers."""
from __future__ import annotations

import csv
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = HERE.parents[4]
SYSTEM = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN" / "SYSTEM.BIN"
LOAD = 0x22CC80
BASE = 0x363110
SIZE = 0x20


def main() -> int:
    data = SYSTEM.read_bytes()
    rows = list(csv.DictReader((OUT / "character-stats.csv").open(encoding="utf-8")))
    assert len(rows) == 24, len(rows)
    for i, row in enumerate(rows):
        addr = BASE + i * SIZE
        assert row["id"] == str(i)
        assert row["address"] == f"0x{addr:X}"
        raw = struct.unpack_from("<5f", data, addr - LOAD)
        for col, value in zip(("power", "control", "impact", "spin", "curve_modifier"), raw):
            assert float(row[col]) == round(value, 6), (i, col, row[col], value)
    # Consumer anchors: Z's high power/lower control, Chaos's worst control.
    assert rows[11]["name"] == "Z" and rows[11]["power"] == "1.170000"
    assert rows[11]["control"] == "0.600000"
    assert rows[6]["name"] == "Chaos" and rows[6]["control"] == "1.300000"
    assert rows[0]["name"] == "Phoebe" and rows[0]["impact"] == "1.200000"
    print("PASS: 24 character stat records match SYSTEM 0x363110; Power/Control anchors hold")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
