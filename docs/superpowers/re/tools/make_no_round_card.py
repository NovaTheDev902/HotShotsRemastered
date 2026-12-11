#!/usr/bin/env python3
"""Make a disposable memory-card copy with the current-round record cleared.

The seeded card resumes a saved 3-player Stroke round.  This tool copies the
card, zeroes the one 0x210-byte current-round record at save offset 0x13C4C,
and recomputes the XOR checksum, so a replay can test whether the game then
shows the normal top menu instead of the saved round.

It never edits the source card and never touches the disc.

Usage:
    py -3 docs/superpowers/re/tools/make_no_round_card.py SRC_CARD_DIR DST_CARD_DIR
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROUND_OFFSET = 0x13C4C
ROUND_SIZE = 0x210
PAYLOAD_SIZE = 0x1F190
CHECKSUM_OFFSET = 0x1F190


def checksum(data: bytes) -> int:
    value = 0
    for i in range(0, PAYLOAD_SIZE, 4):
        value ^= int.from_bytes(data[i:i + 4], "little")
    return value


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    if not (src / "BASCUS-97401" / "save1").is_file():
        print(f"source card has no BASCUS-97401/save1: {src}")
        return 1
    if dst.exists():
        print(f"destination already exists, refusing to overwrite: {dst}")
        return 1
    shutil.copytree(src, dst)

    save = dst / "BASCUS-97401" / "save1"
    data = bytearray(save.read_bytes())
    if len(data) != 0x1F194:
        print(f"unexpected save size {len(data)}")
        return 1
    old = checksum(data)
    before = bytes(data[ROUND_OFFSET:ROUND_OFFSET + ROUND_SIZE])
    data[ROUND_OFFSET:ROUND_OFFSET + ROUND_SIZE] = b"\x00" * ROUND_SIZE
    new = checksum(data)
    data[CHECKSUM_OFFSET:CHECKSUM_OFFSET + 4] = new.to_bytes(4, "little")
    save.write_bytes(data)

    print(f"source={src}")
    print(f"destination={dst}")
    print(f"round record before: {before.hex()}")
    print(f"round record after:  {bytes(data[ROUND_OFFSET:ROUND_OFFSET + ROUND_SIZE]).hex()}")
    print(f"checksum old=0x{old:08X} new=0x{new:08X}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
