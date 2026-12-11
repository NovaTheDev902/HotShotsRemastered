#!/usr/bin/env python3
"""Read-only XB inspection helper for the course catalogue.

Imports the proven decoder from Easter Eggs/tools/xb_extract.py.  It never writes
extracted payloads; it only prints entry names, printable strings, or selected
decoded bytes to stdout (or an explicit local scratch path).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "Easter Eggs" / "tools"))
import xb_extract as xb  # noqa: E402


def load(path: Path):
    data = path.read_bytes()
    ver, entries = xb.parse(data)
    return data, ver, entries


def cmd_list(path: Path) -> None:
    data, ver, entries = load(path)
    print(f"{path}: version={ver} entries={len(entries)}")
    for e in entries:
        print(f"{e['index']:3d} type={e['type']} size={e['size']:9d} off=0x{e['offset']:08x} {e['name']}")


def printable_runs(blob: bytes, min_len: int = 4):
    for m in re.finditer(rb"[\x20-\x7e]{%d,}" % min_len, blob):
        yield m.start(), m.group().decode("latin-1")


def cmd_strings(path: Path, min_len: int) -> None:
    data, _ver, entries = load(path)
    for e in entries:
        blob = xb.read_entry(data, e)
        hits = list(printable_runs(blob, min_len))
        if hits:
            print(f"--- [{e['index']}] {e['name']} ({len(blob)} bytes)")
            for off, text in hits:
                print(f"  0x{off:06x} {text}")


def find_entry(entries, key: str):
    if key.isdigit():
        return entries[int(key)]
    for e in entries:
        if e["name"] == key or e["name"].endswith(key):
            return e
    raise SystemExit(f"entry not found: {key}")


def cmd_dump(path: Path, key: str, out: str | None) -> None:
    data, _ver, entries = load(path)
    e = find_entry(entries, key)
    blob = xb.read_entry(data, e)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_bytes(blob)
        print(f"wrote {len(blob)} bytes to {out}")
        return
    print(blob.hex())


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("path", type=Path)
    p = sub.add_parser("strings")
    p.add_argument("path", type=Path)
    p.add_argument("--min", type=int, default=4)
    p = sub.add_parser("dump")
    p.add_argument("path", type=Path)
    p.add_argument("entry")
    p.add_argument("--out")
    args = ap.parse_args()
    if args.cmd == "list":
        cmd_list(args.path)
    elif args.cmd == "strings":
        cmd_strings(args.path, args.min)
    else:
        cmd_dump(args.path, args.entry, args.out)


if __name__ == "__main__":
    main()
