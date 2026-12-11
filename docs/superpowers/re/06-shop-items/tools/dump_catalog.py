#!/usr/bin/env python3
"""Dump the full 144-slot shop catalog at OFFMN DAT_005BC1B0.

FUN_005A8700 copies 0x5A * 0x20 = 0xB40 bytes (144 records x 0x14) from
OFFMN 0x5BC1B0 into the shop object at +0xE4. Record layout (confirmed by
FUN_005A8700 and FUN_005A6740):
  +0x00 u8  type  0=club 1=ball 2=course 3=caddie 4=item 5=empty
  +0x01 u8  initial state (usually 0)
  +0x04 u32 inventory/target id (character index for costumes, else item id)
  +0x08 u32 price in points (sale routine multiplies /10*8)
  +0x0C u32 stack/gate count (99 for the coupon entry; non-99 entries are
            marked sold out after one purchase)
  +0x10 u32 name/display id (index into the per-type SYSTEM table)

Description message ids are from FUN_005A4EC0:
  club 0x4A + 2*inv_id, ball 0x5A + 2*inv_id, course 0x6A + 2*inv_id,
  caddie 0x88 + 2*inv_id, item 0x9C + 2*inv_id.
"""
import csv
import json
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
BIN = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "ZZBIN", "OFFMN.BIN")
LOAD = 0x55FB80
ADDR = 0x5BC1B0
STRIDE = 0x14
COUNT = 0x90
OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

tables = json.load(open(os.path.join(OUT, "tables.json"), encoding="utf-8"))["system_tables"]
messages = json.load(open(os.path.join(OUT, "tables.json"), encoding="utf-8"))["menu_tables"]["messages_0x554e20"]
TYPES = {
    0: ("club", "clubs_8", 0x4A),
    1: ("ball", "balls_8", 0x5A),
    2: ("course", "courses_13", 0x6A),
    3: ("caddie", "caddies_10", 0x88),
    4: ("item", "items_59", 0x9C),
    5: ("empty", None, None),
}


def clean(text):
    for code in ("\x07Z", "\x07[", "\x07]", "\x07\\", "\x07C", "\x07B", "\x0bC", "\x0b", "\x07"):
        text = text.replace(code, "")
    return " / ".join(line.strip() for line in text.splitlines() if line.strip())


def description_for(typ, inv_id):
    if typ not in TYPES or TYPES[typ][2] is None:
        return "", ""
    base = TYPES[typ][2] + 2 * inv_id
    parts = []
    for mid in (base, base + 1):
        if 0 <= mid < len(messages):
            cleaned = clean(messages[mid]["text"])
            if cleaned:
                parts.append(cleaned)
    return " ".join(parts), "0x%X" % base


data = open(BIN, "rb").read()
base = ADDR - LOAD
rows = []
for i in range(COUNT):
    rec = data[base + i * STRIDE:base + (i + 1) * STRIDE]
    typ = rec[0]
    state = rec[1]
    inv_id = struct.unpack_from("<I", rec, 4)[0]
    price = struct.unpack_from("<I", rec, 8)[0]
    count = struct.unpack_from("<I", rec, 0x0C)[0]
    name_id = struct.unpack_from("<I", rec, 0x10)[0]
    type_name, table, _ = TYPES.get(typ, ("unknown", None, None))
    name = ""
    if table is not None:
        entries = tables[table]
        name = entries[name_id]["text"] if name_id < len(entries) else "<name_id %d out of range>" % name_id
    desc, desc_id = description_for(typ, inv_id)
    rows.append(dict(slot=i, type=typ, type_name=type_name, state=state,
                     inv_id=inv_id, price=price, stack_or_gate=count, name_id=name_id,
                     name=name, description=desc, description_id=desc_id, raw=rec.hex()))

with open(os.path.join(OUT, "catalog.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

GATES = {
    0: "level > 6", 1: "level > 3", 2: "level > 7",
    13: "level > 1", 19: "level > 2",
    25: "course/round counter iStack_b9c > 4",
    26: "course/round counter aiStack_bc0[2] > 9",
    27: "course/round counter iStack_b64 > 4",
    28: "course/round counter iStack_b5c > 4",
    29: "course/round counter iStack_ba0 > 9",
    30: "course/round counter iStack_ba4 > 4",
    31: "course/round counter iStack_b60 > 4",
    32: "course/round counter iStack_bb0 > 9",
    33: "course/round counter aiStack_bc0[1] > 9",
    34: "course/round counter iStack_b68 > 4",
    35: "course/round counter iStack_ba8 > 4",
    36: "always available", 37: "level > 3", 38: "level > 4", 39: "level > 7",
    40: "level != 0", 41: "level > 1", 42: "level > 7", 43: "level > 6",
    44: "level > 5", 45: "level > 2", 46: "level > 5", 47: "level > 7",
    48: "level > 8", 49: "level > 8", 50: "always available",
    51: "Hot Tip 1 status == 4", 52: "Hot Tip 2 status == 4",
    53: "Hot Tip 3 status == 4", 54: "Hot Tip 4 status == 4",
    55: "level != 0", 56: "level > 2", 57: "level > 4",
    58: "coupon count < 99 (state 3 when owned; 4 at 99)",
}


def gate_for_item(idx):
    if idx in (23, 24):
        return "no shop slot (name only; likely cut/secret)"
    if idx in GATES:
        return GATES[idx]
    if 3 <= idx <= 22:
        return "character loyalty == 2"
    return "see FUN_005A8700 switch"


items = tables["items_59"]
with open(os.path.join(OUT, "items.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "name", "catalog_slots", "price", "stack_or_gate", "state",
                "inventory_id", "name_id", "description", "description_id", "gate",
                "source", "confidence"])
    for idx, item in enumerate(items):
        matches = [r for r in rows if r["type"] == 4 and r["name_id"] == idx]
        if matches:
            slots = "|".join(str(r["slot"]) for r in matches)
            prices = "|".join(str(r["price"]) for r in matches)
            stacks = "|".join(str(r["stack_or_gate"]) for r in matches)
            states = "|".join(str(r["state"]) for r in matches)
            inv = "|".join(str(r["inv_id"]) for r in matches)
            desc = matches[0]["description"]
            desc_id = matches[0]["description_id"]
            conf = "Confirmed (static catalog)"
        else:
            slots = prices = stacks = states = inv = ""
            desc, desc_id = description_for(4, idx)
            conf = "Unresolved: name exists in SYSTEM 0x32BDC0 but has no shop slot; likely cut/secret"
        w.writerow([idx, item["text"], slots, prices, stacks, states, inv, idx, desc,
                    desc_id, gate_for_item(idx), "OFFMN 0x5BC1B0 + slot*0x14", conf])

by_type = {}
for r in rows:
    by_type.setdefault(r["type_name"], []).append(r)
for t, rs in sorted(by_type.items()):
    prices = [r["price"] for r in rs]
    print("%-7s entries=%3d priced=%3d price_range=%d..%d stack_values=%s"
          % (t, len(rs), sum(1 for p in prices if p), min(prices), max(prices),
             sorted(set(r["stack_or_gate"] for r in rs))[:12]))
print("catalog rows:", len(rows), "-> catalog.csv; items.csv from 59 name entries")
