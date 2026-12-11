#!/usr/bin/env python3
"""Scan all shipped R5900 images for accesses to the 0x51BAC0 scratch record.

Static only. The PS2 EE is MIPS64/R5900, so the decoder must run in MIPS64
mode; a MIPS32-only scan silently stops at the first `sd` instruction and can
miss both loads and stores.

The tracked record is 0x51BAC0..0x51BB20. The tool reports every resolved
literal-address load/store, plus a summary that separates reads from writes.
It does not treat a pointer passed through an unknown function argument as a
proven writer; that remains an explicit limitation.
"""
from __future__ import annotations

import csv
import struct
import sys
from pathlib import Path

try:
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS64, Cs
except ImportError as exc:  # pragma: no cover - environment guard
    raise SystemExit("capstone is required: py -3 -m pip install capstone") from exc

ROOT = Path(__file__).resolve().parents[5]
BIN_DIR = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN"
OUT = Path(__file__).resolve().parents[1]

# File header -> guest virtual load address. The 0x80-byte container header is
# part of the image, so the first code word at file offset 0x80 maps to load+0x80.
IMAGES = {
    "SYSTEM.BIN": 0x22CC80,
    "MENU.BIN": 0x53CD80,
    "GAME.BIN": 0x53CD80,
    "MOVIE.BIN": 0x53CD80,
    "OFFMN.BIN": 0x55FB80,
    "ONMN.BIN": 0x55FB80,
}
LO = 0x51BAC0
HI = 0x51BB20
READ_MNEMONICS = {
    "lb", "lbu", "lh", "lhu", "lw", "ld",
    "lwl", "lwr", "ldl", "ldr", "lwc1", "ldc1", "lwc2", "ldc2",
}
WRITE_MNEMONICS = {
    "sb", "sh", "sw", "sd",
    "swl", "swr", "sdl", "sdr", "swc1", "sdc1", "swc2", "sdc2",
    "sq", "sqc2",
}
MEMORY_MNEMONICS = READ_MNEMONICS | WRITE_MNEMONICS


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def scan_image(path: Path, base: int) -> list[dict[str, str]]:
    data = path.read_bytes()
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    regs: dict[str, int] = {}
    rows: list[dict[str, str]] = []
    for off in range(0x80, len(data), 4):
        addr = base + off
        for insn in md.disasm(data[off:off + 4], addr):
            parts = [part.strip() for part in insn.op_str.split(",")]
            # Do not carry a caller/argument register value across a control-flow
            # boundary. A stale `a0` from an earlier function is not a literal
            # address built by this function.
            if insn.mnemonic in ("jal", "jalr", "jr", "j"):
                regs.clear()
            if insn.mnemonic == "lui" and len(parts) == 2:
                try:
                    regs[parts[0]] = int(parts[1], 0) << 16
                except ValueError:
                    pass
                continue
            if insn.mnemonic in ("addiu", "daddiu") and len(parts) == 3 and parts[1] in regs:
                try:
                    regs[parts[0]] = (regs[parts[1]] + signed16(int(parts[2], 0))) & 0xFFFFFFFF
                except ValueError:
                    pass
                continue
            if insn.mnemonic == "ori" and len(parts) == 3 and parts[1] in regs:
                try:
                    regs[parts[0]] = (regs[parts[1]] + (int(parts[2], 0) & 0xFFFF)) & 0xFFFFFFFF
                except ValueError:
                    pass
                continue
            if insn.mnemonic in ("move", "daddu") and len(parts) == 3 and parts[2] == "$zero" and parts[1] in regs:
                regs[parts[0]] = regs[parts[1]]
                continue
            if insn.mnemonic in MEMORY_MNEMONICS and len(parts) == 2:
                try:
                    _rt, mem = parts
                    disp, reg = mem.split("(")
                    reg = reg.rstrip(")")
                    value = (regs.get(reg, 0) + int(disp, 0)) & 0xFFFFFFFF
                except (ValueError, KeyError):
                    continue
                if LO <= value <= HI:
                    rows.append({
                        "image": path.name,
                        "guest_address": f"0x{value:08X}",
                        "access": "write" if insn.mnemonic in WRITE_MNEMONICS else "read",
                        "width": insn.mnemonic,
                        "instruction_address": f"0x{addr:08X}",
                        "instruction": f"{insn.mnemonic} {insn.op_str}",
                    })
    return rows


def main() -> int:
    rows: list[dict[str, str]] = []
    for name, base in IMAGES.items():
        path = BIN_DIR / name
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 2
        rows.extend(scan_image(path, base))

    out = OUT / "event-index-access.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["image", "guest_address", "access", "width",
                        "instruction_address", "instruction"],
        )
        writer.writeheader()
        writer.writerows(rows)

    reads = sum(1 for r in rows if r["access"] == "read")
    writes = sum(1 for r in rows if r["access"] == "write")
    print(f"tracked 0x{LO:08X}..0x{HI:08X}: accesses={len(rows)} reads={reads} writes={writes}")
    for row in rows:
        print(f"{row['image']} {row['instruction_address']} {row['access']:5} "
              f"{row['width']:2} {row['guest_address']} {row['instruction']}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
