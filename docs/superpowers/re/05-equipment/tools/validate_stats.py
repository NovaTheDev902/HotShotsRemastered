#!/usr/bin/env python3
"""Validate the 32-row club/ball stat CSV against SYSTEM.BIN."""
from __future__ import annotations

import csv
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = HERE.parents[4]
SYSTEM = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN" / "SYSTEM.BIN"
LOAD = 0x22CC80
CLUBS = 0x363470
BALLS = 0x363770


def main() -> int:
    data = SYSTEM.read_bytes()
    rows = list(csv.DictReader((OUT / "equipment-stats.csv").open(encoding="utf-8")))
    assert len(rows) == 32, len(rows)
    clubs = [r for r in rows if r["kind"] == "club_set"]
    balls = [r for r in rows if r["kind"] == "ball"]
    assert len(clubs) == 24 and len(balls) == 8
    for r in clubs:
        cid, cls = int(r["id"]), int(r["class_id"])
        addr = CLUBS + cid * 0x60 + cls * 0x20
        assert r["address"] == f"0x{addr:X}"
        raw = struct.unpack_from("<5f", data, addr - LOAD)
        for col, value in zip(("power", "control", "impact", "spin", "curve_modifier"), raw):
            assert float(r[col]) == round(value, 6), (cid, cls, col)
    for r in balls:
        bid = int(r["id"])
        addr = BALLS + bid * 0x20
        assert r["address"] == f"0x{addr:X}"
        raw = struct.unpack_from("<5f", data, addr - LOAD)
        for col, value in zip(("power", "control", "impact", "spin", "curve_modifier"), raw):
            assert float(r[col]) == round(value, 6), (bid, col)
    pin = next(r for r in clubs if r["name"] == "Pin Hole" and r["class"] == "Special")
    assert pin["control"] == "-0.250000"
    straight = next(r for r in balls if r["name"] == "Straight")
    assert straight["straight_flag"] == "1"
    print("PASS: 24 club + 8 ball stat records match SYSTEM 0x363470/0x363770")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
