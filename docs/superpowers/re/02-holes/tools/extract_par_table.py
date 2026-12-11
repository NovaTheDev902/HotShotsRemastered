#!/usr/bin/env python3
"""Extract the per-hole par table from the saved RDRAM table.

Source layout (static code, Confirmed):
  FUN_002e9b70(0x53b040, course, hole) returns
  &DAT_00513390 + course*0x98 + hole*8
  Each real slot is {hole_number at +0, par at +4}; slot 0 is a sentinel.
  Rows 1..15 are courses 1..15; row 0 is the range/practice row.

The values are read from the pre-existing saved dumps, not a new game run. The four
dumps below have identical 0x513390 tables.
"""
from __future__ import annotations

import argparse
import csv
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = HERE.parents[4]
DEFAULT_DUMPS = [
    ROOT / "port/work/clean/tour-shot2-20261207/tourtee.rdram",
    ROOT / "port/work/clean/tour-shot2-20261207/tourcshot2.rdram",
    ROOT / "port/work/clean/tour-shot2-20261207/tourdown2.rdram",
    ROOT / "port/work/clean/systematic-shot2-20261207/tee.rdram",
]
BASE = 0x513390
STRIDE = 0x98


def table_rows(dump: Path) -> list[list[tuple[int, int]]]:
    data = dump.read_bytes()
    if len(data) < BASE + 16 * STRIDE:
        raise SystemExit(f"{dump}: too short for the par table")
    rows = []
    for course in range(16):
        pairs = []
        for slot in range(19):
            off = BASE + course * STRIDE + slot * 8
            hole, par = struct.unpack_from("<ii", data, off)
            pairs.append((hole, par))
        rows.append(pairs)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", action="append", default=[], help="RDRAM dump to read")
    ap.add_argument("--out", default=str(OUT / "par-table.csv"))
    args = ap.parse_args()
    dumps = [Path(p) for p in (args.dump or DEFAULT_DUMPS)]
    if len(dumps) < 4:
        raise SystemExit("provide at least four dumps for the cross-check")
    tables = [table_rows(p) for p in dumps]
    if any(table != tables[0] for table in tables[1:]):
        raise SystemExit("the dumps disagree at 0x513390")
    rows = []
    for course in range(1, 16):
        pairs = tables[0][course]  # slot 0 is the sentinel
        real = [(slot, hole, par) for slot, (hole, par) in enumerate(pairs)
                if slot > 0 and hole > 0]
        expected = 18 if course <= 12 else 9
        holes = [hole for _, hole, _ in real]
        if sorted(holes) != list(range(1, expected + 1)):
            raise SystemExit(f"course {course}: unexpected holes {holes}")
        for slot, hole, par in real:
            if not 3 <= par <= 6:
                raise SystemExit(f"course {course} hole {hole}: par {par}")
            rows.append({
                "course_id": course,
                "hole": hole,
                "par": par,
                "table_row": course,
                "table_slot": slot,
                "source": (f"{dumps[0].relative_to(ROOT).as_posix()}:"
                           f"0x513390 + {course}*0x98 + {slot}*8 (+0 hole, +4 par)"),
                "confidence": "Confirmed (saved RDRAM; 4 dumps identical)",
            })
    if len(rows) != 243:
        raise SystemExit(f"expected 243 real holes, got {len(rows)}")
    rows.sort(key=lambda r: (r["course_id"], r["hole"]))
    hole1 = next((r for r in rows if r["course_id"] == 1 and r["hole"] == 1), None)
    if not hole1 or hole1["par"] != 4:
        raise SystemExit("course 1 hole 1 is not PAR4")
    if sum(r["par"] for r in rows if r["course_id"] == 13) != 27:
        raise SystemExit("course 13 par total is not 27")
    with Path(args.out).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    totals = {c: sum(r["par"] for r in rows if r["course_id"] == c) for c in range(1, 16)}
    print(f"wrote {args.out}: {len(rows)} holes; par totals {totals}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
