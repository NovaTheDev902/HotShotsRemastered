#!/usr/bin/env python3
"""List / extract entries from a Hot Shots Golf Fore! XB container.

Uses the project's reverse-engineered decoder at Easter Eggs/tools/xb_extract.py.
No game execution and no asset copying; this tool is for inspecting hole data.
"""
import argparse
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Easter Eggs", "tools"))
import xb_extract as xb  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--read", help="entry name or index to write")
    ap.add_argument("--out", help="output file for --read")
    ap.add_argument("--max", type=int, default=80)
    args = ap.parse_args()
    data = open(args.path, "rb").read()
    header, entries = xb.parse(data)
    print("file", args.path, "bytes", len(data), "entries", len(entries))
    for i, e in enumerate(entries[: args.max]):
        print("%3d  size=%-8d type=%d  name=%s" % (
            i, e.get("size", e.get("decoded_size", -1)), e.get("type", -1), e.get("name")))
    if args.read is not None:
        target = None
        if args.read.isdigit():
            target = entries[int(args.read)]
        else:
            for e in entries:
                if e["name"] == args.read:
                    target = e
                    break
        if target is None:
            raise SystemExit("entry not found: " + args.read)
        payload = xb.read_entry(data, target)
        out = args.out or os.path.join(os.path.dirname(__file__), "entry.bin")
        open(out, "wb").write(payload)
        print("wrote", out, len(payload), "bytes")


if __name__ == "__main__":
    main()
