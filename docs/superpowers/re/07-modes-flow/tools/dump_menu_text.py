#!/usr/bin/env python3
"""Dump the MENU message-pointer table at guest 0x00555EE0.

MENU.BIN loads at 0x53CD80. The table is an array of guest pointers to
NUL-terminated strings; this is the same table dump_passwords.py calls msg(i).
The strings are decoded as latin-1 first; cp932 is attempted for diagnostics.
"""
import struct
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOAD = 0x53CD80
TABLE = 0x555EE0


def main(path: str, count: int = 512) -> None:
    data = open(path, "rb").read()
    base = TABLE - LOAD
    seen = set()
    for i in range(count):
        off = base + i * 4
        if off + 4 > len(data):
            break
        ptr = struct.unpack_from("<I", data, off)[0]
        if ptr < LOAD or ptr >= LOAD + len(data):
            continue
        p = ptr - LOAD
        end = data.find(b"\0", p)
        if end < 0 or end - p > 400:
            continue
        raw = data[p:end]
        if not raw:
            continue
        latin = raw.decode("latin-1", "replace")
        try:
            sjis = raw.decode("cp932", "replace")
        except Exception:
            sjis = ""
        key = (ptr, raw)
        if key in seen:
            continue
        seen.add(key)
        printable = sum(32 <= b < 127 for b in raw)
        print(f"{i:3d} 0x{ptr:08X} latin={latin!r} sjis={sjis!r} printable={printable}/{len(raw)}")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 512)
