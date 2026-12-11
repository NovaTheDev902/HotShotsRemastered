#!/usr/bin/env python3
"""Regenerate the coupon views from the canonical 06-shop-items table.

Canonical: 06-shop-items/coupons.csv (102 rows).
Views: 05-equipment/coupons.csv (8 columns) and 10-progression/passwords.csv (9 columns,
with the progression-specific detail_owner preserved by password).
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
RE = HERE.parent
CANONICAL = RE / "06-shop-items" / "coupons.csv"
VIEW05 = RE / "05-equipment" / "coupons.csv"
VIEW10 = RE / "10-progression" / "passwords.csv"

FIELDS05 = ["password", "table_addr", "seed", "type", "arg", "category", "unlocks",
            "in_game_message"]
FIELDS10 = FIELDS05 + ["detail_owner"]


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    canonical = read(CANONICAL)
    if len(canonical) != 102:
        raise SystemExit(f"canonical rows={len(canonical)}, expected 102")
    owners = {r["password"]: r.get("detail_owner", "06-shop-items")
              for r in read(VIEW10)}
    view05 = [{k: r.get(k, "") for k in FIELDS05} for r in canonical]
    view10 = [{**{k: r.get(k, "") for k in FIELDS05},
               "detail_owner": owners.get(r["password"], "06-shop-items")}
              for r in canonical]
    write(VIEW05, FIELDS05, view05)
    write(VIEW10, FIELDS10, view10)
    print(f"canonical={len(canonical)} view05={len(view05)} view10={len(view10)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
