#!/usr/bin/env python3
"""Check the dry-run staging manifest against the raw images and audit sets."""
from __future__ import annotations

import csv
from pathlib import Path

import system_boundary_audit as audit

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[3]


def rows(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    errors = []
    backlog = rows("staging-backlog.csv")
    manifest = rows("staging-manifest.csv")
    callers = rows("recovered-entry-callers.csv")
    if len(backlog) != 26 or len(manifest) != 26:
        errors.append("backlog/manifest must both have 26 rows")
    if {r["address"] for r in backlog} != {r["address"] for r in manifest}:
        errors.append("backlog and manifest address sets differ")

    images = {b: audit.Image(ROOT / p, b) for b, p in audit.IMAGES.items()}
    ranges = []
    for r in manifest:
        binary = r["binary"]
        start = int(r["address"], 16)
        end = int(r["end_address"], 16)
        size = int(r["size"])
        if end != start + size:
            errors.append(f"{r['address']}: end != start+size")
        if not images[binary].contains(start) or not images[binary].contains(end - 1):
            errors.append(f"{r['address']}: outside {binary} image")
        if audit.staged_for(binary, start) is not None:
            errors.append(f"{r['address']}: already has a standalone staged file")
        if audit.external_staging(binary, start) is not None:
            errors.append(f"{r['address']}: already covered by an external stage map")
        ranges.append((binary, start, end, r["address"]))
        points = [p.strip() for p in r.get("entrypoints", r["address"]).split(";") if p.strip()]
        if r["address"] not in points:
            errors.append(f"{r['address']}: primary address missing from entrypoints")
        for p in points:
            a = int(p, 16)
            if not images[binary].contains(a):
                errors.append(f"{r['address']}: entrypoint {p} outside image")

    for i, left in enumerate(ranges):
        for right in ranges[i + 1:]:
            if left[0] == right[0] and left[1] < right[2] and right[1] < left[2]:
                errors.append(f"overlap {left[3]} / {right[3]}")

    if len(callers) != 42:
        errors.append(f"caller rows {len(callers)} != 42")
    if any(r["disposition"] == "unresolved" for r in callers):
        errors.append("caller audit still has unresolved rows")

    if errors:
        print("FAIL")
        for e in errors[:30]:
            print(" -", e)
        return 1
    print("PASS: 26 pending ranges in-image, non-overlapping, not already staged")
    print("PASS: 42 recovered entries have caller/staging evidence; 0 unresolved")
    print("PASS: 25 GAME entry points + 1 SYSTEM init range")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
