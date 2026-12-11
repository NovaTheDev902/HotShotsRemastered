#!/usr/bin/env python3
"""Static reachability evidence for the 25 pending GAME symbol bodies."""
from __future__ import annotations

import csv
import re
import struct
from pathlib import Path

import system_boundary_audit as audit

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[3]


def rows(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    backlog = [r for r in rows("staging-backlog.csv") if r["binary"] == "GAME"]
    texts = []
    for path in (ROOT / "Full Disassembly").glob("04-overlays/*/decompiled-all/*.c"):
        texts.append((path, path.read_text(encoding="utf-8", errors="replace").splitlines()))
    image = audit.Image(ROOT / audit.IMAGES["GAME"], "GAME")
    blob = image.read(image.segments[0][0], image.segments[0][1] - image.segments[0][0])
    out = []
    for r in backlog:
        address = int(r["address"], 16)
        refs = []
        for path, lines in texts:
            for i, line in enumerate(lines, 1):
                if re.search(r"(func_0x|0x)0*" + format(address, "x") + r"\b", line.lower()):
                    refs.append(f"{path.name}:{i}")
        pointer_hits = []
        needle = struct.pack("<I", address)
        pos = 0
        while True:
            pos = blob.find(needle, pos)
            if pos < 0:
                break
            pointer_hits.append(image.segments[0][0] + pos)
            pos += 4
        is_switch = address == 0x0061ABA0
        reachable = bool(refs or pointer_hits or is_switch)
        out.append({
            "binary": "GAME",
            "address": r["address"],
            "size": r["size"],
            "name": r["name"],
            "decompile_refs": len(refs),
            "pointer_refs": len(pointer_hits),
            "switch_targets": "1" if is_switch else "0",
            "reachability": "referenced-static" if reachable else "symbol-map-only-unresolved",
            "evidence": (
                "native/BUILD.md switch table 0x006C7750" if is_switch else
                " | ".join(refs[:3]) if refs else
                " | ".join(f"GAME:0x{a:08X}" for a in pointer_hits[:3]) if pointer_hits else
                "symbol map only; no direct jal/pointer/decompile reference found"
            ),
        })
    path = HERE / "symbol-body-reachability.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    from collections import Counter
    print(f"wrote {path.name}: rows={len(out)}")
    print("reachability:", dict(sorted(Counter(r["reachability"] for r in out).items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
