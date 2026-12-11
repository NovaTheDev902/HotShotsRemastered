#!/usr/bin/env python3
"""Dump an array of guest pointers to NUL-terminated strings.

Usage: dump_pointer_table.py <binary> <load-hex> <table-hex> [count]
"""
import struct
import sys


def main() -> None:
    path, load_s, table_s = sys.argv[1], sys.argv[2], sys.argv[3]
    count = int(sys.argv[4]) if len(sys.argv) > 4 else 64
    load = int(load_s, 16)
    table = int(table_s, 16)
    data = open(path, "rb").read()
    base = table - load
    for i in range(count):
        off = base + i * 4
        if off + 4 > len(data):
            break
        ptr = struct.unpack_from("<I", data, off)[0]
        if ptr < load or ptr >= load + len(data):
            print(f"{i:3d} 0x{ptr:08X} <not-a-string>")
            continue
        p = ptr - load
        end = data.find(b"\0", p)
        if end < 0 or end - p > 200:
            print(f"{i:3d} 0x{ptr:08X} <bad-string>")
            continue
        print(f"{i:3d} 0x{ptr:08X} {data[p:end].decode('latin-1', 'replace')!r}")


if __name__ == "__main__":
    main()
