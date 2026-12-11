#!/usr/bin/env python3
"""Verify the memory-card save checksum with no writes.

The game computes a 32-bit XOR over 0x7C64 little-endian words (0x1F190
bytes) and stores the result at +0x1F190 (FUN_00543F80 / FUN_00542DB0).
"""
from __future__ import annotations

import struct
import sys
from functools import reduce
from pathlib import Path


def checksum(data: bytes) -> int:
    words = struct.unpack_from(f"<{0x7C64}I", data, 0)
    return reduce(lambda a, b: a ^ b, words, 0)


def main() -> None:
    for arg in sys.argv[1:]:
        path = Path(arg)
        data = path.read_bytes()
        if len(data) != 0x1F194:
            print(f"{path}: size {len(data)} != 0x1F194")
            continue
        stored = struct.unpack_from("<I", data, 0x1F190)[0]
        computed = checksum(data)
        status = "OK" if stored == computed else "MISMATCH"
        print(f"{path}: stored=0x{stored:08X} computed=0x{computed:08X} {status}")


if __name__ == "__main__":
    main()
