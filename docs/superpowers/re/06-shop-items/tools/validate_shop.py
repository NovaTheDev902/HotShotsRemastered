#!/usr/bin/env python3
import csv
import os
import sys

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
items = list(csv.DictReader(open(os.path.join(OUT, "items.csv"), newline="", encoding="utf-8")))
catalog = list(csv.DictReader(open(os.path.join(OUT, "catalog.csv"), newline="", encoding="utf-8")))
coupons = list(csv.DictReader(open(os.path.join(OUT, "coupons.csv"), newline="", encoding="utf-8")))

errors = []
if len(items) != 59:
    errors.append("items.csv has %d rows, expected 59" % len(items))
sold = [r for r in items if r["price"]]
if len(sold) != 57:
    errors.append("sold items=%d, expected 57" % len(sold))
if len(items) - len(sold) != 2:
    errors.append("unresolved items=%d, expected 2" % (len(items) - len(sold)))
if any(not r["description"] for r in sold):
    errors.append("a sold item has no description")
if any(not r["price"].isdigit() for r in sold):
    errors.append("a sold item has a non-numeric price")

if len(catalog) != 144:
    errors.append("catalog.csv has %d rows, expected 144" % len(catalog))
type_counts = {}
for r in catalog:
    type_counts[r["type_name"]] = type_counts.get(r["type_name"], 0) + 1
expected_types = {"club": 5, "ball": 7, "course": 8, "caddie": 7, "item": 57, "empty": 60}
if type_counts != expected_types:
    errors.append("catalog type counts %r != %r" % (type_counts, expected_types))
for r in catalog:
    if r["type_name"] != "empty":
        if not r["price"].isdigit() or int(r["price"]) <= 0:
            errors.append("catalog slot %s has invalid price %r" % (r["slot"], r["price"]))
        if not r["description"]:
            errors.append("catalog slot %s has no description" % r["slot"])

if len(coupons) != 102:
    errors.append("coupons.csv has %d rows, expected 102" % len(coupons))
passwords = [r["password"] for r in coupons]
if len(set(passwords)) != 102:
    errors.append("coupon passwords are not unique")
if any(len(p) != 6 or not p.isalpha() or not p.isupper() for p in passwords):
    errors.append("a coupon password is not six uppercase letters")
for r in coupons:
    if not r["effect_api"]:
        errors.append("coupon %s has no effect_api" % r["password"])
    if r["type_name"] not in ("shop item", "club set", "ball", "course", "caddie",
                              "VS all characters", "tourney stage down", "shop sale", "love up"):
        errors.append("coupon %s has unknown type_name %r" % (r["password"], r["type_name"]))

if errors:
    for e in errors:
        print("FAIL:", e)
    sys.exit(1)
print("PASS: items=59 sold=57 unresolved=2; catalog=144 %r; coupons=102" % type_counts)
