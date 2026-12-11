#!/usr/bin/env python3
"""Summarize holes.csv into one row per course (season 0 by default).

Reads only the derived CSV; no disc/game access.
"""
import argparse
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--holes", default=os.path.join(HERE, "..", "holes.csv"))
    ap.add_argument("--out", default=os.path.join(HERE, "..", "course-summary.csv"))
    ap.add_argument("--season", default="0")
    args = ap.parse_args()
    rows = list(csv.DictReader(open(args.holes, encoding="utf-8")))
    out = []
    for c in range(1, 16):
        rs = [r for r in rows if r["season"] == args.season and r["course_id"] == str(c) and r["present"] == "1"]
        if not rs:
            continue
        yards = [int(r["yardage_yards"]) for r in rs if r.get("yardage_yards")]
        last_regular = 18 if c <= 12 else 9
        regular = [int(r["yardage_yards"]) for r in rs
                   if int(r["hole"]) <= last_regular and r.get("yardage_yards")]
        extra = [int(r["yardage_yards"]) for r in rs
                 if int(r["hole"]) > last_regular and r.get("yardage_yards")]
        pars = [int(r["par"]) for r in rs
                if r.get("hole_kind") == "regular" and r.get("par")]
        out.append({
            "course_id": c,
            "holes_present": len(rs),
            "regular_holes": len(regular),
            "regular_total_yards": sum(regular),
            "par_holes": len(pars),
            "par_total": sum(pars),
            "extra_hole_yards": extra[0] if extra else "",
            "min_yards": min(yards) if yards else "",
            "max_yards": max(yards) if yards else "",
            "hole_count_expected": 19 if c <= 12 else 10,
        })
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print("wrote", args.out, len(out), "courses")


if __name__ == "__main__":
    main()
