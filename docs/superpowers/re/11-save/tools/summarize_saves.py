#!/usr/bin/env python3
"""Summarise unique save-slot contents and diff them against the baseline."""
from __future__ import annotations

import hashlib
from collections import defaultdict
from pathlib import Path

ROOT = Path("port/work/clean")
TARGET = "mc0/BASCUS-97401"


def main() -> None:
    by_hash: dict[tuple[str, int], list[Path]] = defaultdict(list)
    for path in sorted(ROOT.glob(f"*/{TARGET}/save*")):
        data = path.read_bytes()
        by_hash[(hashlib.sha256(data).hexdigest(), len(data))].append(path)

    print("unique slot contents:", len(by_hash))
    for (digest, size), paths in sorted(by_hash.items(), key=lambda kv: -len(kv[1])):
        print(f"{digest[:16]} size={size} count={len(paths)} first={paths[0]}")
        if len(paths) <= 3:
            for p in paths:
                print(f"  {p}")

    nonempty = {k: v for k, v in by_hash.items() if any(v[0].read_bytes())}
    baseline_key = max(nonempty, key=lambda k: len(nonempty[k]))
    baseline_hash = baseline_key[0]
    baseline_paths = by_hash[baseline_key]
    baseline = baseline_paths[0].read_bytes()
    print(f"\nbaseline (most common non-empty) {baseline_hash[:16]} from {baseline_paths[0]}")

    for (digest, size), paths in sorted(by_hash.items(), key=lambda kv: -len(kv[1])):
        if digest == baseline_hash:
            continue
        data = paths[0].read_bytes()
        print(f"\nvariant {digest[:16]} size={size} count={len(paths)} first={paths[0]}")
        if not any(data):
            print("  empty slot (all zero)")
            continue
        diffs = [i for i in range(min(len(baseline), len(data))) if baseline[i] != data[i]]
        if not diffs:
            print("  no byte differences against baseline")
            continue
        clusters: list[tuple[int, int]] = []
        start = last = diffs[0]
        for i in diffs[1:]:
            if i - last <= 8:
                last = i
            else:
                clusters.append((start, last + 1))
                start = last = i
        clusters.append((start, last + 1))
        print(f"  {len(diffs)} differing bytes, {len(clusters)} ranges")
        for a, b in clusters[:40]:
            print(f"  +0x{a:05X}..0x{b:05X} ({b-a}) base={baseline[a:b].hex()} var={data[a:b].hex()}")
        if len(clusters) > 40:
            print(f"  ... {len(clusters) - 40} more")


if __name__ == "__main__":
    main()
