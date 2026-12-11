#!/usr/bin/env python3
"""Extract the ten tournament stage course/season/tee records.

Static, address-backed extraction from the pre-existing RDRAM dumps.

Code evidence:
  OFFMN FUN_005816D0 reads a 0x14-byte record at
      0x364E7C + (stage_or_setup_index * 0x14)
  and uses:
      +0x00 s8  course setting
      +0x01 s8  season setting
      +0x02 s8  tee/other setting
      +0x03 u8  stage-kind/flag (read as a byte)
  The table is 1-based: stage 0 is at table index 1 (0x364E90); table index 0
  at 0x364E7C is the header/pointer area. Stage 9 is table index 10.
  The first three bytes are copied to 0x51BCD0/0x51BCD2/0x51BCD3 by
  FUN_005816D0, which is why the same course/season/tee names are used here.
  The +0x04..+0x13 words are preserved raw; they are not named.
"""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parents[1]
DUMPS = [
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourcshot2.rdram",
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourdown2.rdram",
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourtee.rdram",
]
TABLE = 0x364E7C
STRIDE = 0x14
STAGES = [
    "Rookie", "Student", "National Amateur", "World Amateur", "Pro",
    "Seeded Pro", "National Champion", "Major", "World Star", "King",
]


def load_courses() -> dict[int, str]:
    path = ROOT / "docs" / "superpowers" / "re" / "01-courses" / "courses.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    return {int(r["course_id"]) - 1: r["display_name"] for r in rows}


def main() -> int:
    blobs = [p.read_bytes() for p in DUMPS]
    records = [d[TABLE + STRIDE:TABLE + STRIDE + STRIDE * len(STAGES)] for d in blobs]
    hashes = {hashlib.sha256(rec).hexdigest() for rec in records}
    if len(hashes) != 1:
        raise SystemExit("stage table differs between saved dumps")
    raw = records[0]
    courses = load_courses()

    rows = []
    for stage in range(len(STAGES)):
        rec = raw[stage * STRIDE:(stage + 1) * STRIDE]
        course = rec[0]
        season = rec[1]
        tee = rec[2]
        kind = rec[3]
        u4 = int.from_bytes(rec[4:8], "little")
        u8 = int.from_bytes(rec[8:12], "little")
        u12 = int.from_bytes(rec[12:16], "little")
        u16 = int.from_bytes(rec[16:20], "little")
        rows.append({
            "stage_index": stage,
            "stage_name": STAGES[stage],
            "table_index": stage + 1,
            "table_address": f"0x{TABLE + (stage + 1) * STRIDE:08X}",
            "course_setting": course,
            "course_name": (courses.get(course, "Unresolved") if stage < 9
                            else "Unresolved: sentinel (no config)"),
            "season_setting": season,
            "tee_setting": tee,
            "stage_kind": kind,
            "word_04": f"0x{u4:08X}",
            "word_08": f"0x{u8:08X}",
            "word_0c": f"0x{u12:08X}",
            "word_10": f"0x{u16:08X}",
            "confidence": (
                "Confirmed table record; course/season/tee fields read by "
                "OFFMN FUN_005816D0; remaining words Unresolved"
                if stage < 9 else
                "Unresolved: 0x364F44 is the table-end/sentinel area; no explicit "
                "course/season/tee config for stage 9"
            ),
            "source": f"RDRAM 0x{TABLE + (stage + 1) * STRIDE:08X}; OFFMN FUN_005816D0",
        })

    out = OUT / "stage-config.csv"
    with out.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {out} ({len(rows)} rows); table_sha256={hashes.pop()[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
