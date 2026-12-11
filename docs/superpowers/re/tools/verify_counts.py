#!/usr/bin/env python3
"""Coordinator-only sanity check over the 19 RE inventories.

Checks that every expected CSV exists, has a header, has the row count the owner
reported, and that every row has the same column count as the header. This is a
coverage check, not a replacement for the domain validators or the verifier.
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (path relative to docs/superpowers/re, expected data-row count or None)
FILES = [
    ("01-courses/courses.csv", 15),
    ("02-holes/holes.csv", 1140),
    ("02-holes/presence.csv", 1140),
    ("02-holes/par-table.csv", 243),
    ("03-characters/characters.csv", 24),
    ("04-caddies/caddies.csv", 10),
    ("05-equipment/equipment.csv", 16),
    ("05-equipment/equipment-descriptions.csv", 32),
    ("05-equipment/equipment-coupons.csv", 20),
    ("06-shop-items/items.csv", 59),
    ("06-shop-items/coupons.csv", 102),
    ("07-modes-flow/menu-nodes.csv", 82),
    ("08-encounters/encounters.csv", 64),
    ("09-tournament/tournaments.csv", 10),
    ("10-progression/unlocks.csv", 199),
    ("11-save/fields.csv", 58),
    ("12-ui-text/messages.csv", 849),
    ("13-audio/audio.csv", 1040),
    ("14-movies/movies.csv", 6),
    ("15-assets/containers.csv", 6125),
    ("16-overlays/overlays.csv", 8),
    ("17-state-machines/states.csv", 95),
    ("18-ai/ai-profiles.csv", 24),
    ("19-simulation/fields.csv", 98),
]

errors = []
for rel, expected in FILES:
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        errors.append(f"MISSING {rel}")
        continue
    with open(path, newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        errors.append(f"EMPTY {rel}")
        continue
    width = len(rows[0])
    bad = [i + 1 for i, row in enumerate(rows) if len(row) != width]
    count = len(rows) - 1
    status = "OK" if expected is None or count == expected else f"MISMATCH expected {expected}"
    if status != "OK":
        errors.append(f"{rel}: rows={count} {status}")
    if bad:
        errors.append(f"{rel}: ragged rows at {bad[:8]}")
    print(f"{rel}: rows={count} cols={width} {status}")

print(f"\nchecked={len(FILES)} errors={len(errors)}")
for error in errors:
    print("ERROR", error)
sys.exit(1 if errors else 0)
