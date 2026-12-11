#!/usr/bin/env python3
"""Validate the movie inventory against the extracted disc and its own headers."""
import csv
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
A = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "A")
CSV = os.path.join(os.path.dirname(__file__), "..", "movies.csv")


def main():
    rows = list(csv.DictReader(open(CSV, newline="", encoding="utf-8")))
    assert len(rows) == 6, len(rows)
    for row in rows:
        assert None not in row, row
    present = [r for r in rows if r["status"] == "Present"]
    absent = [r for r in rows if r["status"] == "Absent"]
    assert len(present) == 3 and len(absent) == 3
    assert {r["production_id"] for r in present} == {"0", "1", "2"}
    for r in present:
        path = os.path.join(A, r["path"].split("/", 1)[1])
        assert os.path.isfile(path), path
        assert os.path.getsize(path) == int(r["size_bytes"]), r["movie"]
        assert int(r["pictures"]) > 0
    for r in absent:
        path = os.path.join(A, r["path"].split("/", 1)[1])
        assert not os.path.exists(path), path
    total_pictures = sum(int(r["pictures"]) for r in present)
    assert total_pictures == 1591 + 324 + 4749, total_pictures
    print("PASS movies=%d present=%d absent=%d pictures=%d" % (len(rows), len(present), len(absent), total_pictures))


if __name__ == "__main__":
    main()
