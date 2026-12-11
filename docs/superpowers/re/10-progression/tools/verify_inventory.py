#!/usr/bin/env python3
"""Independent verification for the row-10 progression inventory.

Checks the generated CSVs against the disc tables and the decompiled
OFFMN/SYSTEM/MENU sources. Read-only; no game execution.
"""
from __future__ import annotations

import csv
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "superpowers" / "re" / "10-progression"
ZZ = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN"
SYS = ZZ / "SYSTEM.BIN"
OFF = ZZ / "OFFMN.BIN"

FIELDS = [
    "unlock_id",
    "category",
    "target",
    "trigger",
    "effect",
    "persistent_field",
    "source",
    "confidence",
    "detail_owner",
]

EXPECTED_CATEGORIES = {
    "afgsha": 12,
    "ball": 8,
    "caddie": 10,
    "capsule": 1,
    "character": 24,
    "club": 8,
    "course": 13,
    "love": 2,
    "password-type-0": 32,
    "password-type-1": 14,
    "password-type-2": 6,
    "password-type-3": 8,
    "password-type-4": 7,
    "password-type-5": 1,
    "password-type-6": 1,
    "password-type-7": 1,
    "password-type-8": 32,
    "progress": 2,
    "rank": 1,
    "secret-name": 1,
    "shop": 2,
    "shop-item": 10,
    "tournament": 2,
    "vs": 1,
}

EXPECTED_PASSWORD_TYPES = {
    "0": 32,
    "1": 14,
    "2": 6,
    "3": 8,
    "4": 7,
    "5": 1,
    "6": 1,
    "7": 1,
    "8": 32,
}


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def cstr(buf: bytes, load: int, addr: int) -> str:
    off = addr - load
    end = buf.index(b"\0", off)
    return buf[off:end].decode("latin-1")


def table(buf: bytes, load: int, addr: int, count: int) -> list[str]:
    return [cstr(buf, load, p) for p in struct.unpack_from(f"<{count}I", buf, addr - load)]


def source(overlay: str, name: str) -> str:
    return (ROOT / "Full Disassembly" / "04-overlays" / overlay / "decompiled-all" / name).read_text(
        encoding="utf-8", errors="replace"
    )


def main() -> int:
    unlocks = read_csv(OUT / "unlocks.csv")
    passwords = read_csv(OUT / "passwords.csv")

    if len(unlocks) != 199:
        fail(f"unlocks.csv has {len(unlocks)} rows, expected 199")
    if len(passwords) != 102:
        fail(f"passwords.csv has {len(passwords)} rows, expected 102")
    shop_items = read_csv(OUT / "shop_items.csv")
    if len(shop_items) != 59:
        fail(f"shop_items.csv has {len(shop_items)} rows, expected 59")
    if [r["item_id"] for r in shop_items] != [str(i) for i in range(59)]:
        fail("shop_items.csv item ids are not 0..58")
    if [r["name"] for r in shop_items] != table(SYS.read_bytes(), 0x22CC80, 0x32BDC0, 59):
        fail("shop_items.csv names do not match SYSTEM 0x32BDC0")
    if sum(1 for r in shop_items if r["password"]) != 32:
        fail("shop_items.csv password column does not have 32 entries")
    if list(unlocks[0]) != FIELDS:
        fail(f"unlocks.csv columns: {list(unlocks[0])}")
    if list(passwords[0]) != [
        "password", "table_addr", "seed", "type", "arg", "category",
        "unlocks", "in_game_message", "detail_owner",
    ]:
        fail(f"passwords.csv columns: {list(passwords[0])}")

    ids = [r["unlock_id"] for r in unlocks]
    if len(ids) != len(set(ids)):
        fail("duplicate unlock_id")
    counts = Counter(r["category"] for r in unlocks)
    if dict(counts) != EXPECTED_CATEGORIES:
        fail(f"category counts differ: {dict(counts)}")

    for row in unlocks:
        for field in FIELDS:
            if not row[field].strip():
                fail(f"empty {field} in {row['unlock_id']}")
        if not row["confidence"].startswith(("Confirmed", "Inferred", "Unresolved")):
            fail(f"bad confidence {row['confidence']} in {row['unlock_id']}")
        if not row["detail_owner"].startswith(("01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14")):
            fail(f"bad detail_owner {row['detail_owner']} in {row['unlock_id']}")

    pw_types = Counter(p["type"] for p in passwords)
    if dict(pw_types) != EXPECTED_PASSWORD_TYPES:
        fail(f"password type counts differ: {dict(pw_types)}")
    codes = [p["password"] for p in passwords]
    if len(codes) != len(set(codes)):
        fail("duplicate password code")
    unlock_codes = {r["unlock_id"][len("password-"):] for r in unlocks if r["unlock_id"].startswith("password-")}
    if unlock_codes != set(codes):
        fail("unlocks.csv password rows do not match passwords.csv")

    offb = OFF.read_bytes()
    for i, p in enumerate(passwords):
        expected = 0x5BF4C0 + 8 * i
        if int(p["table_addr"], 16) != expected:
            fail(f"table address {p['table_addr']} for {p['password']}, expected {expected:#x}")
        seed = struct.unpack_from("<I", offb, expected - 0x55FB80)[0]
        if seed == 0:
            fail(f"unexpected terminator at {p['password']}")
    terminator = 0x5BF4C0 + 8 * len(passwords)
    if struct.unpack_from("<I", offb, terminator - 0x55FB80)[0] != 0:
        fail("password table not terminated by seed 0")

    sysb = SYS.read_bytes()
    names = {
        "character": table(sysb, 0x22CC80, 0x32BC40, 24),
        "caddie": table(sysb, 0x22CC80, 0x32BCA0, 10),
        "course": table(sysb, 0x22CC80, 0x32BCD0, 13),
        "club": table(sysb, 0x22CC80, 0x32BD10, 8),
        "ball": table(sysb, 0x22CC80, 0x32BD30, 8),
    }
    for category, expected_names in names.items():
        actual = [r["target"] for r in unlocks if r["category"] == category]
        if actual != expected_names:
            fail(f"{category} names differ:\n{actual}\n!=\n{expected_names}")

    fe00 = source("OFFMN", "FUN_0058fe00_0058FE00.c")
    expected_calls = {
        "FUN_0058f870", "FUN_0058f8f0", "FUN_0058f990", "FUN_0058f9f0",
        "FUN_0058fa40", "FUN_0058f7f0", "FUN_0058f7b0", "FUN_0058f830",
        "FUN_0058f720", "FUN_0058fa90", "FUN_0058fd60", "FUN_0058fd90",
    }
    found_calls = {call for call in expected_calls if call in fe00}
    if found_calls != expected_calls:
        fail(f"FUN_0058FE00 missing calls: {expected_calls - found_calls}")

    checks = {
        ("OFFMN", "FUN_0058f870_0058F870.c"): ["002e5a60", "002e3fb0", "0x18", "300"],
        ("OFFMN", "FUN_0058f8f0_0058F8F0.c"): ["002e55c0", "002e40d0", "< 10", "300"],
        ("OFFMN", "FUN_0058f990_0058F990.c"): ["002e5330", "< 8"],
        ("OFFMN", "FUN_0058f9f0_0058F9F0.c"): ["002e54b0", "< 8"],
        ("OFFMN", "FUN_0058fa40_0058FA40.c"): ["002e54f0", "0xd"],
        ("OFFMN", "FUN_0058f720_0058F720.c"): ["002e52a0", "002e4ee0", "0x3a", "0x3b"],
        ("OFFMN", "FUN_0058fa90_0058FA90.c"): ["0x24", "0x25", "0x51c030"],
        ("OFFMN", "FUN_0058fd60_0058FD60.c"): ["| 7"],
        ("OFFMN", "FUN_0058fd90_0058FD90.c"): ["002e5800", "0x18"],
        ("OFFMN", "FUN_0058f090_0058F090.c"): ["case 0:", "case 8:", "0x51bed0"],
        ("OFFMN", "FUN_005929b0_005929B0.c"): ["bRam0051c03b & 2", "0x5bbd20"],
        ("OFFMN", "FUN_00592600_00592600.c"): ["0x51c030", "005bba40", "0x33"],
        ("MENU", "FUN_005543e0_005543E0.c"): ["0x51c030"],
        ("MENU", "FUN_0054f4f0_0054F4F0.c"): ["51bed0", "51c030", "51c03b", "51c050"],
        ("MENU", "FUN_0054f500_0054F500.c"): ["51bed0", "51c030", "51c03b", "51c050"],
        ("MENU", "FUN_00546330_00546330.c"): ["55c9a8", "58fe00"],
        ("SYSTEM", "FUN_002e5a60_002E5A60.c"): ["0xa0", "DAT_0032bb70", "DAT_0032bb78"],
        ("SYSTEM", "FUN_002e5800_002E5800.c"): ["0xb8", "0x18"],
        ("SYSTEM", "FUN_002e5330_002E5330.c"): ["0x40", "0x48", "32bb48"],
        ("SYSTEM", "FUN_002e54b0_002E54B0.c"): ["0x50"],
        ("SYSTEM", "FUN_002e54f0_002E54F0.c"): ["0x58", "0xd"],
        ("SYSTEM", "FUN_002e55c0_002E55C0.c"): ["0x8c", "0x96"],
        ("SYSTEM", "FUN_002e52a0_002E52A0.c"): ["+ 4", "0x3b"],
        ("SYSTEM", "FUN_002e41d0_002E41D0.c"): ["0xf7ec", "< 5", "< 10"],
        ("GAME", "FUN_00663b30_00663B30.c"): ["iRam0051bea0 = iRam0051bea0 + iRam006d1c84", "iRam0051bea0 == 100"],
        ("GAME", "FUN_0067b8b0_0067B8B0.c"): ["bRam0051be9c", "uRam0051bea0 < 0x65"],
    }
    for (overlay, filename), needles in checks.items():
        text = source(overlay, filename)
        for needle in needles:
            if needle not in text:
                fail(f"{filename} missing {needle!r}")

    for rel in [
        "GE/CUP",
        "SND/PC_HONOR",
        "SND/CA_HONOR",
        "CRS/CMN01.XB",
        "CRS/CMN15.XB",
        "CRS/SSN0/HOL0100.XB",
    ]:
        if not (ROOT / "Full Disassembly" / "01-iso-extraction" / rel).exists():
            fail(f"missing source path {rel}")

    print("PASS")
    print(f"unlocks={len(unlocks)} passwords={len(passwords)} shop_items={len(shop_items)}")
    print("categories=" + ", ".join(f"{k}:{v}" for k, v in sorted(counts.items())))
    print("password_types=" + ", ".join(f"{k}:{v}" for k, v in sorted(pw_types.items())))
    print("AFGSHA calls=" + str(len(found_calls)))
    print("decompiled checks=" + str(len(checks)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
