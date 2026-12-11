#!/usr/bin/env python3
"""Compare the local memory-card save slots without modifying them.

The runtime stores each PS2 memory-card image as a directory:
  <game-dir>/mc0/BASCUS-97401/save1..save5
This script only reads those files and prints derived size/hash/offset
information. It never writes a card.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path("port/work/clean")
TARGET = "mc0/BASCUS-97401"


def nonzero_ranges(data: bytes, max_gap: int = 3) -> list[tuple[int, int]]:
    ranges: list[tuple[int, int]] = []
    start = None
    last = None
    for i, b in enumerate(data):
        if b == 0:
            continue
        if start is None:
            start = last = i
        elif i - last <= max_gap:
            last = i
        else:
            ranges.append((start, last + 1))
            start = last = i
    if start is not None:
        ranges.append((start, last + 1))
    return ranges


def slot_files() -> list[Path]:
    return sorted(ROOT.glob(f"*/{TARGET}/save*"))


def main() -> None:
    files = slot_files()
    print(f"found {len(files)} save slots")
    print("path\tsize\tsha256\tfirst16\tnonzero")
    for path in files:
        data = path.read_bytes()
        print(
            f"{path}\t{len(data)}\t{hashlib.sha256(data).hexdigest()[:16]}\t"
            f"{data[:16].hex()}\t{sum(b != 0 for b in data)}"
        )

    # Compare save1 across game directories, and every save against the first
    # save in the same directory.
    by_dir: dict[Path, list[Path]] = {}
    for path in files:
        by_dir.setdefault(path.parent, []).append(path)
    for directory, slots in sorted(by_dir.items()):
        base = slots[0]
        base_data = base.read_bytes()
        for path in slots[1:]:
            data = path.read_bytes()
            diffs = [i for i in range(min(len(base_data), len(data))) if base_data[i] != data[i]]
            if not diffs:
                print(f"DIFF {base} == {path}")
                continue
            # Cluster differing byte offsets, allowing a small gap so a
            # multi-byte field is reported once.
            clusters: list[tuple[int, int]] = []
            start = last = diffs[0]
            for i in diffs[1:]:
                if i - last <= 8:
                    last = i
                else:
                    clusters.append((start, last + 1))
                    start = last = i
            clusters.append((start, last + 1))
            print(f"DIFF {base} -> {path}: {len(diffs)} bytes in {len(clusters)} ranges")
            for a, b in clusters[:60]:
                print(f"  +0x{a:05X}..0x{b:05X} ({b-a} bytes) base={base_data[a:b].hex()} other={data[a:b].hex()}")
            if len(clusters) > 60:
                print(f"  ... {len(clusters) - 60} more ranges")

    # Slot 1 across directories (the seeded profile lineage).
    slot1 = sorted(path for path in files if path.name == "save1")
    if len(slot1) > 1:
        base = slot1[0]
        base_data = base.read_bytes()
        for path in slot1[1:]:
            data = path.read_bytes()
            diffs = [i for i in range(min(len(base_data), len(data))) if base_data[i] != data[i]]
            print(f"CROSS {base} -> {path}: {len(diffs)} differing bytes")
            if diffs:
                print(f"  first=0x{diffs[0]:X} last=0x{diffs[-1]:X}")


if __name__ == "__main__":
    main()
