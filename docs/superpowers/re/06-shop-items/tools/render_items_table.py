#!/usr/bin/env python3
import csv
import os

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = list(csv.DictReader(open(os.path.join(OUT, "items.csv"), newline="", encoding="utf-8")))
with open(os.path.join(OUT, "items-table.md"), "w", encoding="utf-8") as f:
    f.write("| ID | Item | Price (pts) | Shop slot | Description |\n")
    f.write("|---:|---|---:|---:|---|\n")
    for r in rows:
        desc = r["description"].replace("|", "\\|")
        if len(desc) > 150:
            desc = desc[:147] + "..."
        price = r["price"] if r["price"] else "not sold"
        slot = r["catalog_slots"] if r["catalog_slots"] else "—"
        f.write("| %s | %s | %s | %s | %s |\n" % (r["id"], r["name"], price, slot, desc))
print("wrote", os.path.join(OUT, "items-table.md"), "rows:", len(rows))
