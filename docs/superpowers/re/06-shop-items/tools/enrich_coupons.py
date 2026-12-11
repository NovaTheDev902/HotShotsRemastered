#!/usr/bin/env python3
"""Enrich the 102-row coupon CSV with the OFFMN FUN_0058F090 effect mapping.

Input/output: ../coupons.csv (102 data rows). Adds:
  type_name, target_low, target_high, effect_case, effect_api, effect_note,
  catalog_price (when the unlocked target is a priced shop catalog entry).
"""
import csv
import os

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COUPONS = os.path.join(OUT, "coupons.csv")
ITEMS = os.path.join(OUT, "items.csv")
CATALOG = os.path.join(OUT, "catalog.csv")

TYPE_NAMES = {
    0: "shop item", 1: "club set", 2: "ball", 3: "course", 4: "caddie",
    5: "VS all characters", 6: "tourney stage down", 7: "shop sale", 8: "love up",
}
EFFECT_API = {
    0: "SYSTEM 0x2E52A0(0x51BED0, arg&0xFF, 2)",
    1: "SYSTEM 0x2E53F0(0x51BED0, arg&0xFF, 2)",
    2: "SYSTEM 0x2E54B0(0x51BED0, arg&0xFF, 2)",
    3: "SYSTEM 0x2E54F0(0x51BED0, arg&0xFF, 2)",
    4: "SYSTEM 0x2E55C0(0x51BED0, arg&0xFF, 2)",
    5: "OFFMN 0x58FD90(0)",
    6: "OFFMN 0x58F090: 0x51BE9C = clamp(0x51BE9C-1, DAT_005BBAC8, DAT_005BBAD0); 0x51BEA0 = 0",
    7: "OFFMN 0x58F090: uRam0051BAB0 = 1",
    8: "OFFMN 0x58F090: 0x2E3FB0/0x2E40D0 love loop until count >= 2",
}
EFFECT_NOTE = {
    0: "Displays the item in the store (sets its catalog status; it is not a free purchase).",
    1: "Unlocks a club set; high byte 2/3 selects the A/Special class in FUN_0058F090.",
    2: "Displays a ball in the store.",
    3: "Displays a course in the store.",
    4: "Displays a caddie in the store.",
    5: "Makes every VS character confrontable.",
    6: "Lowers the tournament stage counter and resets the related progress value.",
    7: "Enables the 20% shop sale (price = price/10*8 in FUN_005A8700).",
    8: "Raises the character/caddie loyalty count to at least 2.",
}

items = {}
with open(ITEMS, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        try:
            items[row["name"]] = int(row["price"].split("|")[0])
        except (ValueError, KeyError):
            pass

catalog = {}
with open(CATALOG, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        if row["name"]:
            catalog[(row["type_name"], row["name"])] = int(row["price"])

rows = []
with open(COUPONS, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        typ = int(row["type"])
        arg = int(row["arg"], 16)
        target = row["unlocks"]
        price = ""
        if typ == 0:
            price = items.get(target, "")
        elif typ == 1:
            price = catalog.get(("club", target.split(" (")[0]), "")
        elif typ == 2:
            price = catalog.get(("ball", target), "")
        elif typ == 3:
            price = catalog.get(("course", target), "")
        elif typ == 4:
            price = catalog.get(("caddie", target), "")
        row.update({
            "type_name": TYPE_NAMES.get(typ, "unknown"),
            "target_low": "0x%02X" % (arg & 0xFF),
            "target_high": "0x%02X" % ((arg >> 8) & 0xFF),
            "effect_case": str(typ),
            "effect_api": EFFECT_API.get(typ, ""),
            "effect_note": EFFECT_NOTE.get(typ, ""),
            "catalog_price": price,
        })
        rows.append(row)

fieldnames = ["password", "table_addr", "seed", "type", "type_name", "arg",
              "target_low", "target_high", "category", "unlocks", "catalog_price",
              "effect_case", "effect_api", "effect_note", "in_game_message"]
with open(COUPONS, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fieldnames)
    w.writeheader()
    w.writerows(rows)

counts = {}
for row in rows:
    counts[row["type_name"]] = counts.get(row["type_name"], 0) + 1
print("coupon rows:", len(rows), "types:", counts)
