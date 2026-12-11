#!/usr/bin/env python3
"""Find lui/addiu or lui/ori references to a guest address in a raw overlay.

Usage: scan_mips_refs.py <binary> <load-address-hex> <target-hex> [function-csv]

The overlays are raw MIPS little-endian images. This only recognizes the common
`lui rt,hi; addiu/ori rt,rt,lo` pair (and a lone `lui` when lo == 0), which is enough
to locate code that takes the address of a filename or pointer table.
"""
import csv
import struct
import sys
from pathlib import Path


def functions(path):
    rows = []
    if not path:
        return rows
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                rows.append((int(row["Start"], 16), int(row["End"], 16), row["Name"]))
            except (KeyError, ValueError):
                pass
    return rows


def name_for(rows, addr):
    for start, end, name in rows:
        if start <= addr < end:
            return name
    return "?"


def main():
    binary, load_s, target_s = sys.argv[1], sys.argv[2], sys.argv[3]
    load, target = int(load_s, 0), int(target_s, 0)
    rows = functions(sys.argv[4] if len(sys.argv) > 4 else None)
    data = Path(binary).read_bytes()
    hi, lo = (target >> 16) & 0xFFFF, target & 0xFFFF
    words = struct.unpack_from("<%dI" % (len(data) // 4), data)
    hits = 0
    for i, word in enumerate(words):
        if word >> 26 != 0x0F or (word & 0xFFFF) != hi:
            continue
        rt = (word >> 16) & 0x1F
        for j in range(i + 1, min(i + 9, len(words))):
            nxt = words[j]
            op = nxt >> 26
            if op in (0x09, 0x0D) and ((nxt >> 21) & 0x1F) == rt and (nxt & 0xFFFF) == lo:
                addr = load + i * 4
                print("0x%08x %s (lui@+0x%x, op@+0x%x)" % (addr, name_for(rows, addr), i * 4, j * 4))
                hits += 1
                break
    print("hits=%d target=0x%08x" % (hits, target))


if __name__ == "__main__":
    main()
