#!/usr/bin/env python3
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
BIN = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "ZZBIN", "OFFMN.BIN")
LOAD = 0x55FB80
data = open(BIN, "rb").read()
for addr in (0x5C09E0, 0x5C09B0, 0x5C0A00, 0x5C0A30, 0x5C0610, 0x5C07E0,
             0x5C09B0, 0x5C0A60, 0x5C0A90, 0x5C1C00):
    off = addr - LOAD
    if 0 <= off < len(data):
        end = data.find(b"\0", off)
        raw = data[off:end if end >= 0 else len(data)]
        print("0x%08X off=0x%X %r" % (addr, off, raw.decode("latin-1", "replace")))
    else:
        print("0x%08X OUT (end=0x%X)" % (addr, LOAD + len(data)))
