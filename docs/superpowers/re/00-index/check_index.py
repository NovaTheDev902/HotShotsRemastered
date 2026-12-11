#!/usr/bin/env python3
"""Verifier self-check for docs/superpowers/re/00-index.

Reads gaps.md and coverage.csv (this folder only), checks:
  - 19 coverage rows and 19 owner folders
  - every folder has README.md plus at least one data file
  - gap IDs are unique, priorities are P0/P1/P2
  - coverage gap_count per domain equals the counted gap IDs
  - coverage rows per domain equals the owner CSV's data-row count
  - total gaps equals the sum of coverage gap_count
It does not edit any owner folder and does not run the game.
"""
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# coverage domain -> gap ID prefix(es)
DOMAIN_ROWS = {
    "Courses": "01-courses/courses.csv",
    "Holes": "02-holes/holes.csv",
    "Characters": "03-characters/characters.csv",
    "Caddies": "04-caddies/caddies.csv",
    "Equipment": "05-equipment/equipment.csv",
    "Shop and items": "06-shop-items/items.csv",
    "Modes and flow": "07-modes-flow/menu-nodes.csv",
    "Encounters": "08-encounters/encounters.csv",
    "Tournament": "09-tournament/tournaments.csv",
    "Progression": "10-progression/unlocks.csv",
    "Save format": "11-save/fields.csv",
    "UI and text": "12-ui-text/messages.csv",
    "Audio": "13-audio/audio.csv",
    "Movies": "14-movies/movies.csv",
    "Assets and containers": "15-assets/containers.csv",
    "Overlays and functions": "16-overlays/overlays.csv",
    "State machines": "17-state-machines/states.csv",
    "AI": "18-ai/ai-profiles.csv",
    "Simulation": "19-simulation/fields.csv",
}

DOMAIN_PREFIX = {
    "Courses": ("COURSE",),
    "Holes": ("HOLE",),
    "Characters": ("CHAR",),
    "Caddies": ("CADDIE",),
    "Equipment": ("EQUIP",),
    "Shop and items": ("SHOP",),
    "Modes and flow": ("MODE",),
    "Encounters": ("ENC",),
    "Tournament": ("TOUR", "M2"),
    "Progression": ("PROG",),
    "Save format": ("SAVE",),
    "UI and text": ("UI",),
    "Audio": ("AUDIO",),
    "Movies": ("MOVIE",),
    "Assets and containers": ("ASSET",),
    "Overlays and functions": ("OVERLAY",),
    "State machines": ("STATE",),
    "AI": ("AI",),
    "Simulation": ("SIM",),
}

folders = [f"{i:02d}-{name}" for i, name in [
    (1, "courses"), (2, "holes"), (3, "characters"), (4, "caddies"),
    (5, "equipment"), (6, "shop-items"), (7, "modes-flow"), (8, "encounters"),
    (9, "tournament"), (10, "progression"), (11, "save"), (12, "ui-text"),
    (13, "audio"), (14, "movies"), (15, "assets"), (16, "overlays"),
    (17, "state-machines"), (18, "ai"), (19, "simulation"),
]]

errors = []
for folder in folders:
    path = os.path.join(ROOT, folder)
    if not os.path.isdir(path):
        errors.append(f"missing folder {folder}")
        continue
    if not os.path.isfile(os.path.join(path, "README.md")):
        errors.append(f"{folder}: no README.md")
    data = [n for n in os.listdir(path)
            if n not in ("README.md", "tools") and os.path.isfile(os.path.join(path, n))]
    if not data:
        errors.append(f"{folder}: no data file outside README.md/tools")

with open(os.path.join(HERE, "coverage.csv"), newline="", encoding="utf-8") as handle:
    coverage = list(csv.DictReader(handle))
if len(coverage) != 19:
    errors.append(f"coverage.csv rows={len(coverage)}, expected 19")
coverage_sum = 0
for row in coverage:
    try:
        coverage_sum += int(row["gap_count"])
    except (KeyError, ValueError):
        errors.append(f"coverage row bad gap_count: {row}")

text = open(os.path.join(HERE, "gaps.md"), encoding="utf-8").read()
rows = []
for line in text.splitlines():
    m = re.match(r"^\|\s*(GAP-[A-Z0-9-]+)\s*\|.*\|\s*(P[0-2])\s*\|\s*$", line)
    if m:
        rows.append((m.group(1), m.group(2)))
if len(rows) != len({gid for gid, _ in rows}):
    errors.append("duplicate gap ID")
by_prefix = {}
by_priority = {"P0": 0, "P1": 0, "P2": 0}
for gid, priority in rows:
    by_priority[priority] += 1
    # GAP-<PREFIX>-NN; PREFIX may contain a hyphen only for IDs like GAP-M2-01.
    parts = gid.split("-")
    prefix = parts[1]
    by_prefix[prefix] = by_prefix.get(prefix, 0) + 1

for row in coverage:
    domain = row["domain"]
    expected = int(row["gap_count"])
    counted = sum(by_prefix.get(p, 0) for p in DOMAIN_PREFIX.get(domain, ()))
    if counted != expected:
        errors.append(f"{domain}: coverage gap_count={expected}, gaps.md counted={counted}")
    owner_csv = DOMAIN_ROWS.get(domain)
    if owner_csv is None:
        errors.append(f"{domain}: no owner CSV mapping")
    else:
        owner_path = os.path.join(ROOT, owner_csv)
        if not os.path.isfile(owner_path):
            errors.append(f"{domain}: missing owner CSV {owner_csv}")
        else:
            with open(owner_path, newline="", encoding="utf-8-sig") as handle:
                actual_rows = sum(1 for _ in csv.DictReader(handle))
            try:
                claimed_rows = int(row["rows"])
            except (KeyError, ValueError):
                errors.append(f"{domain}: coverage row has bad rows value: {row}")
            else:
                if actual_rows != claimed_rows:
                    errors.append(
                        f"{domain}: coverage rows={claimed_rows}, "
                        f"{owner_csv} rows={actual_rows}"
                    )
if coverage_sum != len(rows):
    errors.append(f"coverage sum={coverage_sum}, gaps.md rows={len(rows)}")

print(f"folders={len(folders)} coverage_rows={len(coverage)}")
print(f"gaps={len(rows)} priorities={by_priority}")
print("by_prefix=" + ", ".join(f"{k}:{v}" for k, v in sorted(by_prefix.items())))
print(f"coverage_gap_sum={coverage_sum}")
for error in errors:
    print("ERROR", error)
print("PASS" if not errors else "FAIL")
sys.exit(1 if errors else 0)
