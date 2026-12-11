#!/usr/bin/env python3
"""Extract the SYSTEM movie-ID path table and related trigger evidence.

Sources (read-only):
  SYSTEM.BIN load base 0x22CC80
  FUN_002B7710(movie_id) formats 0x517F80 from string 0x3640A8 and
  PTR_DAT_0032B180[movie_id], then queues it via FUN_0022D790.
  FUN_0022D790 builds the cdrom0 path at 0x4F9BC0.
"""
import os
import struct

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
BIN = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "ZZBIN")
BASE = 0x22CC80
TABLE = 0x32B180
FMT = 0x3640A8
QUEUE_ENTRY = 0x4F9BC0
PLAYER = 0x54D110
TRIGGER = 0x2B7710


def cstr(data, addr, limit=128):
    off = addr - BASE
    if off < 0 or off >= len(data):
        return None
    end = data.find(b"\0", off, min(len(data), off + limit))
    if end < 0:
        return None
    return data[off:end].decode("latin-1", "replace")


def main():
    sysbin = open(os.path.join(BIN, "SYSTEM.BIN"), "rb").read()
    print("format@0x%x = %r" % (FMT, cstr(sysbin, FMT)))
    print("table@0x%x:" % TABLE)
    for i in range(16):
        ptr = struct.unpack_from("<I", sysbin, TABLE - BASE + 4 * i)[0]
        print("  [%2d] 0x%08x -> %r" % (i, ptr, cstr(sysbin, ptr) if ptr else None))
    print("queue entry 0x%x; player 0x%x; trigger 0x%x" % (QUEUE_ENTRY, PLAYER, TRIGGER))
    # Direct jal <TRIGGER> anywhere in the eight guest binaries.
    jal = 0x0C000000 | ((TRIGGER >> 2) & 0x03FFFFFF)
    words = struct.pack("<I", jal)
    word_table = struct.pack("<I", TRIGGER)
    files = []
    for root, _, names in os.walk(os.path.join(ROOT, "Full Disassembly", "01-iso-extraction")):
        for name in names:
            if name.endswith(".BIN") or name in ("SCUS_974.01", "NTGUI2.ELF"):
                files.append(os.path.join(root, name))
    for path in sorted(files):
        data = open(path, "rb").read()
        jh = [i for i in range(0, len(data) - 3, 4) if data[i:i + 4] == words]
        ph = [i for i in range(0, len(data) - 3, 4) if data[i:i + 4] == word_table]
        if jh or ph:
            print(os.path.relpath(path, ROOT), "jal", [hex(x) for x in jh[:8]], "ptr", [hex(x) for x in ph[:8]])


if __name__ == "__main__":
    main()
