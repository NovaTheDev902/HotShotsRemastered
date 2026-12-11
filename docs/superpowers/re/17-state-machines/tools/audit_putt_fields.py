#!/usr/bin/env python3
"""Static audit for the club-index table and the two +0x114 fields.

Checks, without running the game:
  * GAME 0x6BAAC0 contains 14 club labels, 0xD is PT;
  * FUN_0054B370 writes/zeros the four float spin components at +0x110..+0x11C,
    including +0x114 (pfVar25[0x45]);
  * the only 16-bit +0x114 writers are the trajectory object's
    FUN_0059DF20/FUN_0059FE10;
  * FUN_00647180 has no direct decompiled caller and no jal/j to 0x647180;
  * FUN_00647180's state-0 clear range covers +0x114, and it contains only the
    read/copy of the shot-object short, not a writer.
"""
from __future__ import annotations

import csv
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[3]
GAME_BIN = REPO / "Full Disassembly" / "01-iso-extraction" / "ZZBIN" / "GAME.BIN"
GAME_DECOMP = REPO / "Full Disassembly" / "04-overlays" / "GAME" / "decompiled-all"
BASE = 0x53CD80
CLUB_TABLE = 0x6BAAC0
METER = 0x647180
EXPECTED_CLUBS = [
    "1W", "3W", "4W", "2I", "3I", "4I", "5I", "6I", "7I", "8I", "9I", "PW", "SW", "PT",
]


def cstr(data: bytes, addr: int) -> str:
    off = addr - BASE
    if off < 0 or off >= len(data):
        raise ValueError(f"address outside GAME.BIN: 0x{addr:X}")
    end = data.find(b"\0", off)
    if end < 0:
        raise ValueError(f"unterminated string at 0x{addr:X}")
    return data[off:end].decode("latin-1")


def main() -> int:
    errors: list[str] = []
    data = GAME_BIN.read_bytes()

    clubs = []
    for index in range(14):
        pointer = struct.unpack_from("<I", data, CLUB_TABLE - BASE + index * 4)[0]
        clubs.append(cstr(data, pointer))
    if clubs != EXPECTED_CLUBS:
        errors.append(f"club table: {clubs!r}")
    if clubs[0xD] != "PT":
        errors.append("club 0xD is not PT")

    flight = (GAME_DECOMP / "FUN_0054b370_0054B370.c").read_text(encoding="utf-8")
    for token in ("pfVar25[0x44] =", "pfVar25[0x45] =", "pfVar25[0x46] =",
                  "pfVar25[0x47] =", "pfVar25[0x14] ="):
        if token not in flight:
            errors.append(f"FUN_0054B370 missing write {token}")
    if "fStack_36c" not in flight:
        errors.append("FUN_0054B370 spin source fStack_36c missing")

    short_writers: list[str] = []
    short_reads: list[str] = []
    for path in sorted(GAME_DECOMP.glob("*.c")):
        text = path.read_text(encoding="utf-8")
        if "0x114" not in text:
            continue
        for line in text.splitlines():
            if "0x114" not in line:
                continue
            if re.search(r"\(\s*short\s*\*\s*\)\s*\([^)]*\+ 0x114\)\s*=", line) or \
               re.search(r"\(\s*undefined2\s*\*\s*\)\s*\([^)]*\+ 0x114\)\s*=", line):
                short_writers.append(f"{path.name}:{line.strip()}")
            if "*(short *)(iVar29 + 0x114)" in line:
                short_reads.append(f"{path.name}:{line.strip()}")
    writer_files = sorted({item.split(":", 1)[0] for item in short_writers})
    if writer_files != ["FUN_0059df20_0059DF20.c", "FUN_0059fe10_0059FE10.c"]:
        errors.append(f"unexpected 16-bit +0x114 writer files: {writer_files}")
    if len(short_reads) != 2:
        errors.append(f"meter short reads: {len(short_reads)}, expected 2")

    direct_calls = []
    for path in sorted(GAME_DECOMP.glob("*.c")):
        text = path.read_text(encoding="utf-8")
        if "FUN_00647180(" in text and path.name != "FUN_00647180_00647180.c":
            direct_calls.append(path.name)
    if direct_calls:
        errors.append(f"unexpected named callers: {direct_calls}")

    branch_hits = []
    for off in range(0x80, len(data) - 4, 4):
        word = struct.unpack_from("<I", data, off)[0]
        opcode = word >> 26
        if opcode in (2, 3):
            target = ((BASE + off + 4) & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
            if target == METER:
                branch_hits.append(BASE + off)
    if branch_hits:
        errors.append(f"direct j/jal to 0x{METER:X}: {branch_hits}")

    meter = (GAME_DECOMP / "FUN_00647180_00647180.c").read_text(encoding="utf-8")
    if "iVar28 = -iVar26 + 0x140;" not in meter:
        errors.append("meter state-0 clear end +0x140 not found")
    if "iVar31 < -iVar26 + 0x138" not in meter:
        errors.append("meter state-0 clear byte count not found")
    if "*(short *)(iVar29 + 0x114)" not in meter:
        errors.append("meter short read not found")
    if re.search(r"\(\s*short\s*\*\s*\)\s*\(iVar29 \+ 0x114\)\s*=", meter):
        errors.append("meter writes +0x114 (unexpected)")

    writer_rows = list(csv.DictReader((HERE.parent / "19-simulation" / "putt-writers.csv").open(
        encoding="utf-8", newline="")))
    if len(writer_rows) != 7:
        errors.append(f"putt-writers.csv rows={len(writer_rows)}, expected 7")
    for row in writer_rows:
        if row["owner"] not in ("meter-writer", "meter-read", "meter-reset", "flight-reset",
                                "flight-spin", "trajectory-frame", "club-index"):
            errors.append(f"bad putt-writers owner: {row['owner']}")
    meter_writers = [row for row in writer_rows if row["owner"] == "meter-writer"]
    if len(meter_writers) != 1:
        errors.append(f"meter-writer rows={len(meter_writers)}, expected 1")
    else:
        row = meter_writers[0]
        if row["confidence"] != "Confirmed" or "0x0064D790" not in row["writer"]:
            errors.append("meter-writer not the confirmed GAME 0x0064D790 helper")

    if errors:
        print("FAIL")
        for error in errors:
            print("  " + error)
        return 1
    print("PASS clubs=14 putter=0xD")
    print(f"  flight spin writes=+0x110..+0x11C (float); +0x114=pfVar25[0x45]")
    print(f"  trajectory short writers={writer_files}")
    print(f"  meter short reads={len(short_reads)}; direct callers={len(direct_calls)}; j/jal={len(branch_hits)}")
    print("  meter state 0 clears +0x64..+0x140, including +0x114")
    return 0


if __name__ == "__main__":
    sys.exit(main())
