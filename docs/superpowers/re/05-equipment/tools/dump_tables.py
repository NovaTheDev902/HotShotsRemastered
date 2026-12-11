#!/usr/bin/env python3
"""Dump the equipment name tables and nearby string tables from the disc binaries.

No game execution. Guest load addresses:
  SYSTEM 0x22CC80, MENU/GAME 0x53CD80, OFFMN 0x55FB80.
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
EXTRACTED = ROOT / "Full Disassembly" / "01-iso-extraction"

LOAD = {
    "SYSTEM": ("ZZBIN/SYSTEM.BIN", 0x22CC80),
    "MENU": ("ZZBIN/MENU.BIN", 0x53CD80),
    "GAME": ("ZZBIN/GAME.BIN", 0x53CD80),
    "OFFMN": ("ZZBIN/OFFMN.BIN", 0x55FB80),
    "BOOT": ("SCUS_974.01", 0x00100000),
}


def load_bin(name: str) -> tuple[bytes, int]:
    rel, base = LOAD[name]
    path = EXTRACTED / rel
    return path.read_bytes(), base


def cstr(data: bytes, base: int, addr: int) -> str:
    off = addr - base
    if not (0 <= off < len(data)):
        return f"<out of range 0x{addr:08X}>"
    end = data.find(b"\0", off)
    if end < 0:
        end = len(data)
    raw = data[off:end]
    return raw.decode("latin-1", "replace")


def table(name: str, addr: int, count: int) -> list[str]:
    data, base = load_bin(name)
    off = addr - base
    ptrs = struct.unpack_from(f"<{count}I", data, off)
    return [cstr(data, base, p) for p in ptrs]


def strings(name: str, terms: tuple[str, ...], limit: int = 80) -> list[tuple[int, str]]:
    data, base = load_bin(name)
    found: list[tuple[int, str]] = []
    i = 0
    while i < len(data):
        j = data.find(b"\0", i)
        if j < 0:
            break
        raw = data[i:j]
        if 4 <= len(raw) <= 120 and all(0x20 <= b < 0x7F for b in raw):
            text = raw.decode("ascii")
            low = text.lower()
            if any(t in low for t in terms):
                found.append((base + i, text))
                if len(found) >= limit:
                    break
        i = j + 1
    return found


def main() -> int:
    for label, addr, count in (
        ("characters 0x32BC40", 0x32BC40, 24),
        ("caddies 0x32BCA0", 0x32BCA0, 10),
        ("courses 0x32BCD0", 0x32BCD0, 13),
        ("clubs 0x32BD10", 0x32BD10, 8),
        ("balls 0x32BD30", 0x32BD30, 8),
        ("items 0x32BDC0", 0x32BDC0, 59),
    ):
        print(f"=== {label} ===")
        for i, s in enumerate(table("SYSTEM", addr, count)):
            print(f"{i:02d}: {s}")
        print()

    print("=== symbols around 0x32BD00 (SYSTEM) ===")
    data, base = load_bin("SYSTEM")
    off = 0x32BD00 - base
    for i in range(off, min(off + 0x200, len(data)), 4):
        val = struct.unpack_from("<I", data, i)[0]
        if 0x32B000 <= val <= 0x370000:
            print(f"0x{base + i:08X}: 0x{val:08X} -> {cstr(data, base, val)}")

    print("\n=== MENU message table 0x555EE0 (equipment terms) ===")
    menu, menu_base = load_bin("MENU")
    table_off = 0x555EE0 - menu_base
    for i in range(260):
        try:
            ptr = struct.unpack_from("<I", menu, table_off + 4 * i)[0]
        except struct.error:
            break
        text = cstr(menu, menu_base, ptr)
        low = text.lower()
        if any(t in low for t in ("club", "ball", "distance", "control", "spin", "power", "price", "grip")):
            print(f"{i:3d} 0x{ptr:08X}: {text[:160]}")

    print("\n=== string hits ===")
    for name in ("SYSTEM", "MENU", "GAME", "OFFMN"):
        hits = strings(name, ("club", "ball", "distance", "control", "spin", "grip", "power", "price"))
        print(f"--- {name} ({len(hits)}) ---")
        for addr, text in hits:
            print(f"0x{addr:08X}: {text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
