#!/usr/bin/env python3
"""Static text-table dumper for Hot Shots Golf Fore! (SCUS-97401).

No game execution. Reads the locally extracted disc tree and the decompiled
overlay metadata only.

Tables:
  MENU 0x555EE0 : 170 pointers, FUN_00554D30 (index & 0xff) % 0xAA
  MENU 0x554E20 : 679 pointers, FUN_00544910 (index % 0x2A7), three-line help
  SYSTEM 0x32BC40 (24 characters), 0x32BCA0 (10 caddies),
         0x32BCD0 (13 password courses), 0x32BD10 (8 clubs),
         0x32BD30 (8 balls), 0x32BDC0 (59 shop items)
  GAME 0x6C7238 score names, 0x6BF9C8..0x6C05B0 developer-menu strings

Outputs are derived text/labels, not disc assets.
"""
from __future__ import annotations

import argparse
import csv
import glob
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
ISO = ROOT / "Full Disassembly" / "01-iso-extraction"
OUT = Path(__file__).resolve().parents[1] / "data"
XB_TOOL = ROOT / "Easter Eggs" / "tools"
sys.path.insert(0, str(XB_TOOL))
import xb_extract as xb  # noqa: E402

MENU_LOAD = 0x53CD80
SYSTEM_LOAD = 0x22CC80
GAME_LOAD = 0x53CD80


def read_bin(rel: str) -> bytes:
    return (ISO / rel).read_bytes()


def cstr(buf: bytes, load: int, addr: int) -> str:
    off = addr - load
    if off < 0 or off >= len(buf):
        return ""
    end = buf.find(b"\0", off)
    if end < 0:
        end = len(buf)
    raw = buf[off:end]
    # The English table is ASCII with 0x07/0x1E control codes; the Japanese
    # entries are Shift-JIS.  Decode cp932 when non-ASCII bytes are present.
    if any(b >= 0x80 for b in raw):
        try:
            text = raw.decode("cp932")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", "replace")
    else:
        text = raw.decode("latin-1")
    out = []
    for ch in text:
        if ch in "\n\r\t":
            out.append(ch)
        elif ord(ch) < 0x20 or ord(ch) == 0x7F:
            out.append("\\x%02X" % ord(ch))
        else:
            out.append(ch)
    return "".join(out)


def ptr_table(buf: bytes, load: int, table: int, count: int):
    rows = []
    base = table - load
    if base < 0 or base + count * 4 > len(buf):
        raise ValueError("table outside %s" % hex(load))
    for i in range(count):
        p = struct.unpack_from("<I", buf, base + i * 4)[0]
        rows.append((i, p, cstr(buf, load, p)))
    return rows


def truncate(text: str, limit: int = 160) -> str:
    text = text.replace("\r", "\\r").replace("\n", "\\n")
    if len(text) > limit:
        return text[:limit] + "..."
    return text


def write_csv(path: Path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print("wrote %s (%d rows)" % (path, len(rows)))


def dump_menu(menu: bytes):
    rows = []
    for table_name, table_addr, count in (
        ("0x555EE0", 0x555EE0, 170),
        ("0x554E20", 0x554E20, 679),
    ):
        for i, p, text in ptr_table(menu, MENU_LOAD, table_addr, count):
            enc = "cp932" if any(ord(c) > 127 for c in text) else "latin-1/ascii"
            rows.append((table_name, i, "0x%08X" % (table_addr + i * 4), "0x%08X" % p,
                         truncate(text), len(text), enc))
    write_csv(OUT / "menu-messages.csv",
              ["table", "index", "entry_addr", "text_addr", "text", "text_len", "encoding"],
              rows)
    return rows


def dump_system(system: bytes):
    rows = []
    for table_name, table_addr, count in (
        ("characters", 0x32BC40, 24),
        ("caddies", 0x32BCA0, 10),
        ("password_courses", 0x32BCD0, 13),
        ("clubs", 0x32BD10, 8),
        ("balls", 0x32BD30, 8),
        ("shop_items", 0x32BDC0, 59),
    ):
        for i, p, text in ptr_table(system, SYSTEM_LOAD, table_addr, count):
            rows.append((table_name, i, "0x%08X" % (table_addr + i * 4), "0x%08X" % p,
                         text, len(text)))
    write_csv(OUT / "system-names.csv",
              ["table", "index", "entry_addr", "text_addr", "text", "text_len"], rows)
    return rows


def scan_ascii(buf: bytes, load: int, start: int, end: int, min_len: int = 3):
    rows = []
    i = start - load
    stop = min(end - load, len(buf))
    cur = []
    cur_start = None
    while i < stop:
        b = buf[i]
        if 0x20 <= b < 0x7F:
            if not cur:
                cur_start = i
            cur.append(chr(b))
        else:
            if len(cur) >= min_len:
                rows.append(("0x%08X" % (load + cur_start), "".join(cur)))
            cur = []
        i += 1
    if len(cur) >= min_len:
        rows.append(("0x%08X" % (load + cur_start), "".join(cur)))
    return rows


def dump_game(game: bytes):
    rows = []
    for name, start, end in (
        ("debug_menu", 0x6BF9C8, 0x6C05B0),
        ("score_names", 0x6C71C0, 0x6C7600),
    ):
        for addr, text in scan_ascii(game, GAME_LOAD, start, end):
            rows.append((name, addr, text))
    # HUD/score label candidates across the whole GAME rodata.  These are
    # short UI labels; long strings are ignored.
    terms = ("stroke", "par", "birdie", "eagle", "bogey", "double", "chip-in",
             "hole-in-one", "remaining", "wind", "camera", "replay", "skip",
             "cup", "round", "score", "total", "prize", "tournament",
             "match", "practice", "training", "shop", "option", "character",
             "course", "caddie", "club", "ball", "save", "load",
             "memory card", "pinch", "coupon", "screenshot", "address")
    seen = set()
    for addr, text in scan_ascii(game, GAME_LOAD, GAME_LOAD, GAME_LOAD + len(game), 3):
        low = text.lower()
        if len(text) <= 80 and any(t in low for t in terms) and text not in seen:
            seen.add(text)
            rows.append(("hud_candidate", addr, text))
    write_csv(OUT / "game-strings.csv", ["block", "addr", "text"], rows)
    return rows


def dump_assets():
    rows = []
    patterns = [
        "MENU2/*.XB", "MENU3/*.XB", "MENU/M_MENU1/*.XB", "MENU/M_MENU2/*.XB",
        "MENU/M_CHAR/**/*.XB", "MENU/M_WALL/*.XB",
        "MENU/RANKING.XB", "MENU/SC_*.XB", "MENU/SKBD.XB",
        "RESULT/*.XB", "RESULT/**/*.XB", "SOFTKB/*.XB",
    ]
    files = []
    for pat in patterns:
        files.extend(glob.glob(str(ISO / pat), recursive=True))
    for path in sorted(set(files)):
        rel = os.path.relpath(path, ISO).replace("\\", "/")
        try:
            data = open(path, "rb").read()
            _, entries = xb.parse(data)
        except Exception as exc:  # noqa: BLE001
            rows.append((rel, -1, "", -1, -1, "ERROR %s" % exc))
            continue
        for e in entries:
            rows.append((rel, e.get("index", -1), e.get("name", ""),
                         e.get("size", -1), e.get("type", -1), ""))
    write_csv(OUT / "screen-assets.csv",
              ["container", "index", "entry", "size", "codec_type", "error"], rows)
    return rows


def dump_fonts():
    rows = []

    def add(path, entries):
        for e in entries:
            rows.append((path, e.get("index", -1), e.get("name", ""),
                         e.get("size", -1), e.get("type", -1)))

    for rel in ("CMN/GFFONT.XB", "GAME/FNT.XB"):
        data = read_bin(rel)
        try:
            _, entries = xb.parse(data)
            add(rel, entries)
        except Exception as exc:  # noqa: BLE001
            rows.append((rel, -1, "", -1, -1))
            print("font parse error", rel, exc)
    # Encoding tables: 64K little-endian u16 entries each.
    for rel in ("FRES/JIS2UCS.BIN", "FRES/UCS2JIS.BIN"):
        data = read_bin(rel)
        vals = struct.unpack_from("<8H", data, 0)
        rows.append((rel, 0, "u16[0..7]=%s" % ",".join("0x%04X" % v for v in vals),
                     len(data), 0))
    write_csv(OUT / "fonts.csv",
              ["container", "index", "name_or_header", "size", "codec_type"], rows)
    return rows


def main():
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    menu = read_bin("ZZBIN/MENU.BIN")
    system = read_bin("ZZBIN/SYSTEM.BIN")
    game = read_bin("ZZBIN/GAME.BIN")
    menu_rows = dump_menu(menu)
    system_rows = dump_system(system)
    game_rows = dump_game(game)
    asset_rows = dump_assets()
    font_rows = dump_fonts()
    print("\nsummary: menu=%d system=%d game_strings=%d assets=%d fonts=%d"
          % (len(menu_rows), len(system_rows), len(game_rows), len(asset_rows), len(font_rows)))
    print("MENU 0x555EE0 sample:")
    for r in menu_rows[:6]:
        print("  %s[%d] %s" % (r[0], r[1], r[4]))
    print("MENU 0x554E20 sample:")
    for r in menu_rows[170:176]:
        print("  %s[%d] %s" % (r[0], r[1], r[4]))


if __name__ == "__main__":
    main()
