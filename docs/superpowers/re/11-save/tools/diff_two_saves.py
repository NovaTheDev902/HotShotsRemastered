#!/usr/bin/env python3
"""Diff two memory-card save slots and decode each differing cluster.

Usage: diff_two_saves.py <base-save> <variant-save>
Read-only; never writes either file.
"""
from __future__ import annotations

import hashlib
import struct
import sys
from pathlib import Path


def clusters(diffs: list[int], max_gap: int = 8) -> list[tuple[int, int]]:
    if not diffs:
        return []
    out = []
    start = last = diffs[0]
    for i in diffs[1:]:
        if i - last <= max_gap:
            last = i
        else:
            out.append((start, last + 1))
            start = last = i
    out.append((start, last + 1))
    return out


def decode(data: bytes, a: int, b: int) -> str:
    parts = []
    if b - a >= 2:
        parts.append("u16=" + ",".join(str(v) for v in struct.unpack_from(f"<{min((b-a)//2, 4)}H", data, a)))
    if b - a >= 4:
        parts.append("u32=" + ",".join(str(v) for v in struct.unpack_from(f"<{min((b-a)//4, 3)}I", data, a)))
    if b - a >= 4:
        parts.append("f32=" + ",".join(f"{v:.4g}" for v in struct.unpack_from(f"<{min((b-a)//4, 3)}f", data, a)))
    return " ".join(parts)


def main() -> None:
    base_path, var_path = Path(sys.argv[1]), Path(sys.argv[2])
    base, var = base_path.read_bytes(), var_path.read_bytes()
    print(f"base={base_path} sha={hashlib.sha256(base).hexdigest()[:16]} size={len(base)}")
    print(f"var ={var_path} sha={hashlib.sha256(var).hexdigest()[:16]} size={len(var)}")
    diffs = [i for i in range(min(len(base), len(var))) if base[i] != var[i]]
    print(f"differing bytes={len(diffs)}")
    for a, b in clusters(diffs):
        print(f"+0x{a:05X}..0x{b:05X} ({b-a}) base={base[a:b].hex()} var={var[a:b].hex()}")
        print(f"  base {decode(base, a, b)}")
        print(f"  var  {decode(var, a, b)}")
    print("header u16 0x00..0x7c:")
    for off in range(0, 0x7C, 2):
        bv = struct.unpack_from("<H", base, off)[0]
        vv = struct.unpack_from("<H", var, off)[0]
        if bv or vv:
            print(f"  +0x{off:02X}: base={bv:5d} (0x{bv:04X})  var={vv:5d} (0x{vv:04X})")


if __name__ == "__main__":
    main()
