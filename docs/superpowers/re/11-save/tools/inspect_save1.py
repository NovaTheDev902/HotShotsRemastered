#!/usr/bin/env python3
"""Inspect one memory-card save slot without modifying it."""
from __future__ import annotations

import sys
from pathlib import Path

NAMES = [
    "Phoebe", "HSG", "Sakura", "Silk Road", "United Forest", "Northern Fox",
    "Aloha", "Day Dream", "Wild Green", "Western Valley", "Blue Lagoon",
    "Mt.Sakura", "Mt. Sakura", "Tournament", "Stroke", "VS", "Caddie",
]
ENCODINGS = ("ascii", "utf-16le", "shift_jis")


def printable_runs(data: bytes, min_len: int = 4):
    run = bytearray()
    start = 0
    for i, b in enumerate(data):
        if 0x20 <= b < 0x7F:
            if not run:
                start = i
            run.append(b)
        else:
            if len(run) >= min_len:
                yield start, run.decode("latin-1")
            run.clear()
    if len(run) >= min_len:
        yield start, run.decode("latin-1")


def main() -> None:
    path = Path(sys.argv[1])
    data = path.read_bytes()
    print(f"path={path} size={len(data)}")
    print("head 0x00..0x100:")
    for off in range(0, 0x100, 16):
        chunk = data[off:off + 16]
        print(f"  {off:04x}: {chunk.hex(' ')}  |{''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)}|")

    print("known-name hits:")
    for name in NAMES:
        for enc in ENCODINGS:
            try:
                needle = name.encode(enc)
            except UnicodeEncodeError:
                continue
            hits = []
            start = 0
            while True:
                pos = data.find(needle, start)
                if pos < 0:
                    break
                hits.append(pos)
                start = pos + 1
            if hits:
                print(f"  {name!r} {enc}: {[hex(p) for p in hits[:12]]}")

    print("printable ASCII runs (first 80):")
    for offset, text in list(printable_runs(data))[:80]:
        print(f"  0x{offset:05x}: {text}")


if __name__ == "__main__":
    main()
