#!/usr/bin/env python3
"""Check the state -> screen-object table and the return-state edges."""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OBJECTS = ROOT / "screen-objects.csv"
NODES = ROOT / "menu-nodes.csv"
EXPECTED_STATES = set(range(0x14))


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    errors: list[str] = []
    objects = read(OBJECTS)
    nodes = read(NODES)

    states = [row["state"] for row in objects]
    if len(objects) != 20:
        errors.append(f"screen-objects rows={len(objects)}, expected 20")
    try:
        parsed_states = {int(state, 0) for state in states}
    except ValueError:
        parsed_states = set()
        errors.append("screen-objects has a non-numeric state")
    if parsed_states != EXPECTED_STATES:
        errors.append(f"screen-object state set mismatch: {sorted(parsed_states)}")
    for row in objects:
        if not row["alloc_size"].startswith("0x"):
            errors.append(f"state {row['state']}: alloc_size is not hex")
        if not row["vtable_or_ctor"]:
            errors.append(f"state {row['state']}: blank vtable/ctor")
        if not row["switch_case"]:
            errors.append(f"state {row['state']}: blank switch_case")

    entry = [row for row in nodes if row["state"] == "S12" and row["event"] == "entry via bc78=4"]
    if len(entry) != 1:
        errors.append("menu-nodes: missing S12 bc78=4 entry edge")
    elif "FUN_0053CFF0" not in entry[0]["effect"]:
        errors.append("menu-nodes: S12 entry does not cite FUN_0053CFF0")
    if any(row["state"] == "ENTRY" and row["transition_confidence"] == "Unresolved" for row in nodes):
        errors.append("menu-nodes: stale unresolved ENTRY row")

    if errors:
        print("FAIL")
        for error in errors:
            print(" -", error)
        return 1
    print(f"PASS: {len(objects)} state objects, states 0x0..0x13; "
          f"{len(nodes)} menu rows; S12 return-code edge present")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
