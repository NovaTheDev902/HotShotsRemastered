#!/usr/bin/env python3
"""Check the confirmed scorecard/current-round region arithmetic and inverse source."""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FIELDS = ROOT / "fields.csv"


def main() -> int:
    errors: list[str] = []
    rows = {row["offset"].lower(): row for row in csv.DictReader(FIELDS.open(encoding="utf-8", newline=""))}

    course = rows.get("0x00fa48")
    current = rows.get("0x013c4c")
    if course is None:
        errors.append("missing 0xFA48 row")
    else:
        size = int(course["size"], 0)
        if 13 * 0x514 != 0x4204:
            errors.append("13*0x514 arithmetic changed")
        if size != 0x4204:
            errors.append(f"0xFA48 size={size:#x}, expected 0x4204")
        if "FUN_005827E0" not in course["source"] or "FUN_002E1BD0" not in course["source"]:
            errors.append("0xFA48 row does not cite both round copy directions")
        if "Confirmed" not in course["confidence"]:
            errors.append("0xFA48 row is not marked Confirmed mapping")
    if current is None:
        errors.append("missing 0x13C4C row")
    else:
        if int(current["size"], 0) != 0x210:
            errors.append("0x13C4C size is not 0x210")
        if "FUN_0054F500" not in current["source"]:
            errors.append("0x13C4C row does not cite inverse deserializer")
    if 0xFA48 + 0x4204 != 0x13C4C:
        errors.append("0xFA48..0x13C4C region arithmetic changed")
    if 0x13C4C + 0x210 != 0x13E5C:
        errors.append("current-round/table adjacency changed")

    inverse = Path("Full Disassembly/04-overlays/MENU/decompiled-all/FUN_0054f500_0054F500.c")
    if not inverse.exists():
        errors.append("missing FUN_0054F500 decompile")
    elif "uRam0051be50 = *(undefined1 *)(param_1 + 0x50)" not in inverse.read_text(encoding="latin-1"):
        errors.append("FUN_0054F500 no longer matches the +0x50 global copy")
    caller = Path("Full Disassembly/04-overlays/MENU/decompiled-all/FUN_0054cd40_0054CD40.c")
    if not caller.exists() or "FUN_0054f500(param_1)" not in caller.read_text(encoding="latin-1"):
        errors.append("load controller no longer calls FUN_0054F500")

    if errors:
        print("FAIL")
        for error in errors:
            print(" -", error)
        return 1
    print("PASS: 0xFA48=13*0x514; 0x13C4C adjacency; inverse FUN_0054F500 cited")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
