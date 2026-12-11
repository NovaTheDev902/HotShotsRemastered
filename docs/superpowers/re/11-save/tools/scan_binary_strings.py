#!/usr/bin/env python3
"""Scan the game binaries for save/load-related text without running the game."""
from __future__ import annotations

import re
from pathlib import Path

BASE = Path("Full Disassembly/01-iso-extraction")
OVERLAYS = {
    "SYSTEM.BIN": 0x22CC80,
    "GAME.BIN": 0x53CD80,
    "MENU.BIN": 0x53CD80,
    "MOVIE.BIN": 0x53CD80,
    "OFFMN.BIN": 0x55FB80,
    "ONMN.BIN": 0x55FB80,
}
PATTERNS = re.compile(
    r"save|load|memory|memcard|mc0|mc1|bascus|baslus|icon|slot|format|erase|overwrite",
    re.IGNORECASE,
)


def printable_runs(data: bytes, min_len: int = 4):
    run = bytearray()
    for i, b in enumerate(data):
        if 0x20 <= b < 0x7F:
            run.append(b)
        else:
            if len(run) >= min_len:
                yield i - len(run), run.decode("latin-1")
            run.clear()
    if len(run) >= min_len:
        yield len(data) - len(run), run.decode("latin-1")


def utf16_runs(data: bytes, min_len: int = 4):
    run = bytearray()
    start = 0
    for i in range(0, len(data) - 1, 2):
        lo, hi = data[i], data[i + 1]
        if hi == 0 and 0x20 <= lo < 0x7F:
            if not run:
                start = i
            run.append(lo)
        else:
            if len(run) >= min_len:
                yield start, run.decode("latin-1")
            run.clear()
    if len(run) >= min_len:
        yield start, run.decode("latin-1")


def main() -> None:
    for name, load in OVERLAYS.items():
        path = BASE / "ZZBIN" / name
        if not path.exists():
            print(f"missing {path}")
            continue
        data = path.read_bytes()
        print(f"=== {name} load=0x{load:X} size={len(data)} ===")
        hits = 0
        for offset, text in printable_runs(data):
            if PATTERNS.search(text):
                print(f"  file+0x{offset:06X} addr=0x{load + offset:08X}: {text}")
                hits += 1
        for offset, text in utf16_runs(data):
            if PATTERNS.search(text):
                print(f"  utf16 file+0x{offset:06X} addr=0x{load + offset:08X}: {text}")
                hits += 1
        print(f"  hits={hits}")

    boot = BASE / "SCUS_974.01"
    if boot.exists():
        data = boot.read_bytes()
        print(f"=== SCUS_974.01 size={len(data)} ===")
        for offset, text in printable_runs(data):
            if PATTERNS.search(text):
                print(f"  file+0x{offset:06X}: {text}")


if __name__ == "__main__":
    main()
