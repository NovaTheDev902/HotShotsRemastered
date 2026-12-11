#!/usr/bin/env python3
"""Locate and annotate every direct call to SYSTEM FUN_002B7710.

The SYSTEM movie table is 0=open, 1=ed01, 2=hanz. Each call site below is
mapped to its containing decompiled function and the preceding instructions
so the trigger (menu VTR / ending / credits) can be stated with evidence.
"""
import csv
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
EXTRACT = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction")
OVERLAYS = [
    ("MENU", 0x53CD80, os.path.join(ROOT, "Full Disassembly", "04-overlays", "MENU")),
    ("OFFMN", 0x55FB80, os.path.join(ROOT, "Full Disassembly", "04-overlays", "OFFMN")),
]
TARGET = 0x2B7710
JAL = struct.pack("<I", 0x0C000000 | ((TARGET >> 2) & 0x03FFFFFF))


def rows(overlay_dir):
    path = os.path.join(overlay_dir, "decompile-index.csv")
    out = []
    for r in csv.DictReader(open(path)):
        try:
            out.append((int(r["Address"], 16), int(r["Size"]), r["Name"], r["File"]))
        except (ValueError, KeyError):
            pass
    return out


def containing(rs, addr):
    for start, size, name, file in rs:
        if start <= addr < start + size:
            return start, size, name, file
    return None


def main():
    for name, base, odir in OVERLAYS:
        data = open(os.path.join(EXTRACT, "ZZBIN", name + ".BIN"), "rb").read()
        hits = [i for i in range(0, len(data) - 3, 4) if data[i:i + 4] == JAL]
        print("=== %s: %d direct jal 0x%x ===" % (name, len(hits), TARGET))
        rs = rows(odir)
        for off in hits:
            addr = base + off
            row = containing(rs, addr)
            print("call site 0x%08x file_off 0x%x -> %s" % (addr, off, row))
            if row:
                fpath = os.path.join(odir, "decompiled-all", row[3])
                if os.path.exists(fpath):
                    lines = open(fpath, encoding="latin-1").read().splitlines()
                    for i, line in enumerate(lines):
                        if "2b7710" in line.lower() or "func_0x002b7710" in line.lower():
                            print("  C %d: %s" % (i + 1, line.strip()))
                            for j in range(max(0, i - 6), min(len(lines), i + 7)):
                                print("    %d: %s" % (j + 1, lines[j].rstrip()))
            # raw words around the call
            start = max(0, off - 0x30)
            chunk = data[start:off + 0x10]
            words = [struct.unpack_from("<I", chunk, i)[0] for i in range(0, len(chunk) - 3, 4)]
            print("  raw:", " ".join("%08x" % w for w in words))


if __name__ == "__main__":
    main()
