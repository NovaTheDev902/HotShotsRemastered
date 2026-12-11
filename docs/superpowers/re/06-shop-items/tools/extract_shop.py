#!/usr/bin/env python3
"""Static table extractor for the shop/coupon inventory (no game execution).

Writes:
  tables.json       SYSTEM name-table dumps and both MENU message tables
  item_names.csv    the 59 SYSTEM item names only (the enriched items.csv is
                    produced by dump_catalog.py)
  messages.csv      the 170 entries at 0x555EE0 and a 300-entry window at
                    0x554E20 (the full table is indexed modulo 0x2A7 = 679;
                    the shop's descriptions stop at 0x11C)

Usage: py -3 extract_shop.py [out-dir]
"""
import csv
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
DISC = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction")
ZZ = os.path.join(DISC, "ZZBIN")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

LOADS = {"SYSTEM": 0x22CC80, "MENU": 0x53CD80, "OFFMN": 0x55FB80}


def load(name):
    data = open(os.path.join(ZZ, name + ".BIN"), "rb").read()
    return data, LOADS[name]


def cstr(buf, load, addr):
    off = addr - load
    if off < 0 or off >= len(buf):
        return "<out-of-range 0x%08X>" % addr
    end = buf.find(b"\0", off)
    if end < 0:
        end = len(buf)
    return buf[off:end].decode("latin-1", "replace")


def ptr_table(buf, load, addr, count):
    rows = []
    for i in range(count):
        off = addr - load + 4 * i
        if off + 4 > len(buf):
            break
        ptr = struct.unpack_from("<I", buf, off)[0]
        rows.append({"index": i, "entry_addr": "0x%08X" % (addr + 4 * i),
                     "string_addr": "0x%08X" % ptr, "text": cstr(buf, load, ptr)})
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    sysb, ls = load("SYSTEM")
    menu, lm = load("MENU")

    tables = [
        ("items_59", 0x32BDC0, 59),
        ("clubs_8", 0x32BD10, 8),
        ("balls_8", 0x32BD30, 8),
        ("courses_13", 0x32BCD0, 13),
        ("caddies_10", 0x32BCA0, 10),
        ("characters_24", 0x32BC40, 24),
        ("classes_3", 0x32BEB8, 3),
    ]
    result = {"system_tables": {}, "menu_tables": {}}
    for name, addr, count in tables:
        result["system_tables"][name] = ptr_table(sysb, ls, addr, count)

    result["menu_tables"]["messages_0x555ee0"] = ptr_table(menu, lm, 0x555EE0, 170)
    result["menu_tables"]["messages_0x554e20"] = ptr_table(menu, lm, 0x554E20, 300)

    with open(os.path.join(OUT, "tables.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    with open(os.path.join(OUT, "item_names.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["index", "name", "system_table_addr", "note"])
        for row in result["system_tables"]["items_59"]:
            note = "coupon catalog name" if row["index"] == 58 else ""
            w.writerow([row["index"], row["text"], row["entry_addr"], note])

    with open(os.path.join(OUT, "messages.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "index", "text"])
        for table, rows in result["menu_tables"].items():
            for row in rows:
                w.writerow([table, row["index"], row["text"]])

    print("wrote", OUT)
    print("items:", len(result["system_tables"]["items_59"]),
          "messages 0x555EE0:", len(result["menu_tables"]["messages_0x555ee0"]),
          "messages 0x554E20:", len(result["menu_tables"]["messages_0x554e20"]))


if __name__ == "__main__":
    main()
