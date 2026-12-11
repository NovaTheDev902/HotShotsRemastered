#!/usr/bin/env python3
"""Resolve the recovered-entry addresses against callers and staging maps.

Static only. Reads the recovered-entry audit, decompiled C, and the staging
mechanisms recorded by system_boundary_audit.py. No game or build is run.
"""
from __future__ import annotations

import csv
import re
import struct
from pathlib import Path

import system_boundary_audit as audit

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[3]
INDEX = {
    "BOOT": "Full Disassembly/02-boot-SCUS_974.01/decompile-index.csv",
    "SYSTEM": "Full Disassembly/04-overlays/SYSTEM/decompile-index.csv",
    "GAME": "Full Disassembly/04-overlays/GAME/decompile-index.csv",
    "MENU": "Full Disassembly/04-overlays/MENU/decompile-index.csv",
    "MOVIE": "Full Disassembly/04-overlays/MOVIE/decompile-index.csv",
    "OFFMN": "Full Disassembly/04-overlays/OFFMN/decompile-index.csv",
    "ONMN": "Full Disassembly/04-overlays/ONMN/decompile-index.csv",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def main() -> int:
    audit_rows = read_csv(HERE / "recovered-entry-audit.csv")
    entries = [r for r in audit_rows if r["original_kind"] == "recovered-callback-missing"]
    ranges = {}
    for binary, rel in INDEX.items():
        ranges[binary] = sorted(
            (int(r.get("Address") or r["Start"], 16),
             int(r.get("Address") or r["Start"], 16) + int(r.get("Size") or 0),
             r["Name"])
            for r in read_csv(ROOT / rel)
        )
    decomp = []
    for path in (ROOT / "Full Disassembly").glob("04-overlays/*/decompiled-all/*.c"):
        decomp.append((path, path.read_text(encoding="utf-8", errors="replace").splitlines()))
    images = {b: audit.Image(ROOT / p, b) for b, p in audit.IMAGES.items()}

    rows = []
    for r in entries:
        address = int(r["address"], 16)
        refs = []
        for path, lines in decomp:
            for i, line in enumerate(lines, 1):
                if re.search(r"(func_0x|0x)0*" + format(address, "x") + r"\b", line.lower()):
                    refs.append(f"{path.name}:{i}:{line.strip()[:160]}")
        jal = []
        pointer = []
        for binary, image in images.items():
            if not image.contains(address):
                continue
            for lo, hi, name in ranges.get(binary, []):
                for off in range(lo, hi - 3, 4):
                    word = image.read(off, 4)
                    if len(word) == 4:
                        value = struct.unpack("<I", word)[0]
                        if value >> 26 == 3 and ((off & 0xF0000000) | ((value & 0x03FFFFFF) << 2)) == address:
                            jal.append(f"{binary}:0x{off:08X}:{name}")
            blob = image.read(image.segments[0][0], image.segments[0][1] - image.segments[0][0])
            needle = struct.pack("<I", address)
            pos = 0
            while True:
                pos = blob.find(needle, pos)
                if pos < 0:
                    break
                pointer.append(f"{binary}:0x{image.segments[0][0] + pos:08X}")
                pos += 4
        status = r["status"]
        exact_start = next((x for x in ranges.get(r["binary"], [])
                            if x[0] == address), None)
        end_label = next((x for x in ranges.get(r["binary"], [])
                          if x[1] == address), None)
        previous = next((x for x in reversed(ranges.get(r["binary"], []))
                         if x[1] <= address), None)
        if r["inside_function"]:
            boundary = "inside-existing-function"
        elif exact_start:
            boundary = "exact-decompile-start"
        elif end_label:
            boundary = "range-end-label"
        elif status == "tiny-return":
            boundary = "callable-return-stub"
        elif status == "prologue-body":
            boundary = "prologue-body"
        elif status == "candidate-body":
            boundary = "candidate-start"
        else:
            boundary = status
        if r["staged"] == "staged-cpp":
            disposition = "covered-by-cpp"
        elif r["staged"] == "staged-external":
            disposition = "covered-by-" + r["staging_mechanism"]
        else:
            disposition = "unresolved"
        rows.append({
            "binary": r["binary"],
            "address": r["address"],
            "shape": status,
            "boundary": boundary,
            "inside_function": r["inside_function"],
            "offset": r["offset"],
            "range_relation": (f"inside {r['inside_function']}" if r["inside_function"] else
                               f"exact start {exact_start[2]}" if exact_start else
                               f"end of {end_label[2]}" if end_label else
                               f"nearest previous {previous[2]}" if previous else "none"),
            "decompile_refs": len(refs),
            "jal_callers": len(jal),
            "pointer_refs": len(pointer),
            "caller_evidence": " | ".join((refs + jal + pointer)[:5]),
            "staging_mechanism": r["staging_mechanism"],
            "staging_evidence": r["staging_evidence"],
            "disposition": disposition,
            "next_action": ("none; address is already a build input" if disposition != "unresolved"
                            else "resolve caller and stage the address"),
        })

    out = HERE / "recovered-entry-callers.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out.name}: rows={len(rows)}")
    from collections import Counter
    print("boundary:", dict(sorted(Counter(r["boundary"] for r in rows).items())))
    print("disposition:", dict(sorted(Counter(r["disposition"] for r in rows).items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
