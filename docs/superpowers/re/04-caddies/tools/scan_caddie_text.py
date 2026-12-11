#!/usr/bin/env python3
"""Scan caddie-related text in the Hot Shots Golf Fore! binaries.

Read-only evidence helper for docs/superpowers/re/04-caddies. It does not run
the game. Guest addresses are converted with the documented load addresses.
"""
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
LOAD = {"SYSTEM": 0x22CC80, "MENU": 0x53CD80, "GAME": 0x53CD80}
TERMS = re.compile(
    r"caddie|caddy|honor|love|loyal|advice|club select|green read|"
    r"\bamy\b|\bbertha\b|\bkayla\b|\bgreg\b|\bsimon\b|\bsophie\b|\bkaz\b|\bmochi\b|\bclank\b|\bdaxter\b",
    re.I,
)
ASCII = re.compile(rb"[\x20-\x7e]{4,}")


def cstr(buf, load, addr):
    off = addr - load
    if off < 0 or off >= len(buf):
        return None
    end = buf.find(b"\0", off)
    if end < 0:
        end = len(buf)
    try:
        return buf[off:end].decode("ascii")
    except UnicodeDecodeError:
        return None


def scan_ascii(name):
    buf = (DISC / "ZZBIN" / f"{name}.BIN").read_bytes()
    hits = []
    for m in ASCII.finditer(buf):
        s = m.group().decode("ascii")
        if TERMS.search(s):
            hits.append(s)
    print(f"=== {name} ASCII hits ({len(hits)}) ===")
    for s in hits[:80]:
        print(s)


def menu_messages():
    buf = (DISC / "ZZBIN" / "MENU.BIN").read_bytes()
    load = LOAD["MENU"]
    out = []
    for i in range(0x400):
        off = 0x555EE0 - load + 4 * i
        if off + 4 > len(buf):
            break
        ptr = struct.unpack_from("<I", buf, off)[0]
        s = cstr(buf, load, ptr)
        if s is None:
            continue
        if TERMS.search(s):
            out.append((i, hex(ptr), s.replace("\n", " ")))
    print(f"=== MENU message-table hits ({len(out)}) ===")
    for i, ptr, s in out[:100]:
        print(f"msg 0x{i:02x} ptr={ptr} {s}")


def system_table():
    buf = (DISC / "ZZBIN" / "SYSTEM.BIN").read_bytes()
    load = LOAD["SYSTEM"]
    ptrs = struct.unpack_from("<10I", buf, 0x32BCA0 - load)
    print("=== SYSTEM caddie table 0x32BCA0 ===")
    for i, p in enumerate(ptrs):
        print(i, hex(p), cstr(buf, load, p))


if __name__ == "__main__":
    system_table()
    menu_messages()
    for n in ("SYSTEM", "MENU", "GAME"):
        scan_ascii(n)
