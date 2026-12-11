#!/usr/bin/env python3
"""Check that the two coupon views are exact views of 06's canonical table."""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
RE = HERE.parent
CANONICAL = RE / "06-shop-items" / "coupons.csv"
VIEWS = {
    "05-equipment/coupons.csv": RE / "05-equipment" / "coupons.csv",
    "10-progression/passwords.csv": RE / "10-progression" / "passwords.csv",
}
KEY = ("password", "table_addr", "seed", "type", "arg", "category", "unlocks",
       "in_game_message")


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def main() -> int:
    canonical = read(CANONICAL)
    errors = []
    if len(canonical) != 102:
        errors.append(f"canonical rows={len(canonical)}, expected 102")
    base = {r["password"]: tuple(r.get(k, "") for k in KEY) for r in canonical}
    if len(base) != 102:
        errors.append(f"canonical unique passwords={len(base)}, expected 102")
    for label, path in VIEWS.items():
        rows = read(path)
        if len(rows) != 102:
            errors.append(f"{label} rows={len(rows)}, expected 102")
        seen = {r["password"]: tuple(r.get(k, "") for k in KEY) for r in rows}
        if len(seen) != 102:
            errors.append(f"{label} unique passwords={len(seen)}, expected 102")
        if seen != base:
            missing = sorted(set(base) - set(seen))
            extra = sorted(set(seen) - set(base))
            changed = sorted(k for k in set(base) & set(seen) if base[k] != seen[k])
            errors.append(f"{label} differs: missing={missing[:3]} extra={extra[:3]} "
                          f"changed={changed[:3]}")
    if errors:
        print("FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print(f"PASS: 102 coupon rows; 05/10 views match 06 on {len(KEY)} canonical fields")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
