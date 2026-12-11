#!/usr/bin/env python3
"""Extract the per-character CPU/AI fields from SYSTEM.BIN.

Correction (2026-12-07): earlier revisions described a separate 24 x 0x20 table
at SYSTEM 0x363120. That address is the *second half* of the 24 x 0x20 character
record table at 0x363110:

    0x363120 + character*0x20 == 0x363110 + character*0x20 + 0x10

A 0x20-byte read from 0x363120 therefore crosses into the next character and
cannot be an independent record. The five floats in that window are the
character's Power, Control, Impact, Spin and Curve fields. The CPU/AI bytes are
the tail of the same 0x363110 record, at +0x19..+0x1F.

Confirmed consumers:
  GAME FUN_00581800  reads +0x00 Power
  GAME FUN_00582A20  reads +0x04 Control (and signed +0x15/+0x16 lie-type cases)
  GAME FUN_00581960  reads +0x08 Impact
  GAME FUN_00584160  reads +0x0C Spin, signed +0x14, and +0x10 curve
  GAME FUN_00559400  reads +0x19 skill into 0x51BD00
  GAME FUN_005880A0  reads +0x1B special A
  GAME FUN_00588120  reads +0x1C special B
  GAME FUN_005882E0  reads +0x1D power-jitter
  GAME FUN_00577F80  reads +0x19 and adds DAT_006BDD18[participant+3]

The script is read-only and writes only this folder's CSV.
"""
from __future__ import annotations

import csv
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
SYSTEM_BIN = ROOT / "Full Disassembly" / "04-overlays" / "SYSTEM" / "SYSTEM.BIN"
CHARACTERS = ROOT / "docs" / "superpowers" / "re" / "03-characters" / "characters.csv"
OUT = ROOT / "docs" / "superpowers" / "re" / "18-ai" / "ai-profiles.csv"

SYSTEM_LOAD = 0x22CC80
CHAR_TABLE = 0x363110
RECORD_SIZE = 0x20
COUNT = 24


def s8(value: int) -> int:
    return value - 256 if value >= 128 else value


def main() -> int:
    system = SYSTEM_BIN.read_bytes()
    names = {}
    with CHARACTERS.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            names[int(row["id"])] = row["name"]

    if len(names) != COUNT:
        raise SystemExit(f"expected 24 character names, got {len(names)}")

    fields = [
        "id", "name", "record_address", "power", "control", "impact", "spin",
        "curve_modifier", "signed_14", "signed_15", "signed_16", "signed_17",
        "byte_18", "skill_byte_19", "byte_1a", "special_a_1b", "special_b_1c",
        "power_jitter_1d", "byte_1e", "byte_1f", "record_hex", "source", "confidence",
    ]
    rows = []
    for cid in range(COUNT):
        addr = CHAR_TABLE + cid * RECORD_SIZE
        off = addr - SYSTEM_LOAD
        rec = system[off:off + RECORD_SIZE]
        if len(rec) != RECORD_SIZE:
            raise SystemExit(f"short record for character {cid}")
        power, control, impact, spin, curve = struct.unpack_from("<5f", rec, 0)
        # Reject the old overlapping-table mistake: the five floats must be sane
        # character multipliers, not zeros/next-record power values.
        for label, value in (("power", power), ("control", control), ("impact", impact),
                             ("spin", spin), ("curve", curve)):
            if not 0.5 <= value <= 1.5:
                raise SystemExit(f"character {cid} {label}={value} outside 0.5..1.5")
        rows.append({
            "id": cid,
            "name": names[cid],
            "record_address": f"0x{addr:06X}",
            "power": f"{power:.6f}",
            "control": f"{control:.6f}",
            "impact": f"{impact:.6f}",
            "spin": f"{spin:.6f}",
            "curve_modifier": f"{curve:.6f}",
            "signed_14": s8(rec[0x14]),
            "signed_15": s8(rec[0x15]),
            "signed_16": s8(rec[0x16]),
            "signed_17": s8(rec[0x17]),
            "byte_18": rec[0x18],
            "skill_byte_19": rec[0x19],
            "byte_1a": rec[0x1A],
            "special_a_1b": rec[0x1B],
            "special_b_1c": rec[0x1C],
            "power_jitter_1d": rec[0x1D],
            "byte_1e": rec[0x1E],
            "byte_1f": rec[0x1F],
            "record_hex": rec.hex(),
            "source": (
                "SYSTEM 0x363110 + id*0x20; GAME FUN_00581800/FUN_00582A20/"
                "FUN_00581960/FUN_00584160/FUN_00559400/FUN_005880A0/"
                "FUN_00588120/FUN_005882E0/FUN_00577F80"
            ),
            "confidence": (
                "Record/stats Confirmed; Power/Control names Confirmed; "
                "Impact/Spin labels Inferred; AI-byte roles Inferred/Unresolved"
            ),
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    assert len(rows) == COUNT
    assert {r["name"] for r in rows} == set(names.values())
    print(f"wrote {OUT} ({len(rows)} rows)")
    print("record base:", hex(CHAR_TABLE), "stride:", hex(RECORD_SIZE))
    print("skill_byte_19 range:", min(r["skill_byte_19"] for r in rows),
          max(r["skill_byte_19"] for r in rows))
    print("special_a_1b values:", sorted({r["special_a_1b"] for r in rows}))
    print("special_b_1c values:", sorted({r["special_b_1c"] for r in rows}))
    print("power_jitter_1d values:", sorted({r["power_jitter_1d"] for r in rows}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
