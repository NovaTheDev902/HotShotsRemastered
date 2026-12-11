#!/usr/bin/env python3
"""GAP-STATE-01, call-graph/dispatch stream: how is FUN_00647180 reached?

Static bytes only. No game, emulator or build.

`FUN_00647180` is the GAME-overlay swing/putt meter state machine (guest
0x00647180, size 8520, ends 0x0064930C).  The decompiled trees contain no
`jal`/`j` to 0x647180 and no named caller, so the remaining static possibilities
are an indirect call through a function-pointer table or a hand-built address.

The tool answers, per shipped image (SYSTEM, MENU, GAME, MOVIE, OFFMN, ONMN plus
the flattened executable PT_LOAD segments of SCUS_974.01 and NTGUI2.ELF):

1. Every occurrence of the little-endian pointer word 0x00647180, with the
   containing image, file offset, guest address, and the shape of the table it
   sits in (neighbouring words that are plausible guest code pointers, and the
   stride at which consecutive pointers recur).
2. The same word in the other three byte orders, so a big-endian table or a
   halfword pair is not silently missed.
3. Every materialisation of the immediate 0x00647180 via `lui`+`addiu`/`ori`
   (and the `lui`+`lw`+`addiu` low-half form), because a hand-built address
   would show up here rather than as a table word.
4. For each candidate table, the consumer: a straight-line block that
   materialises the table address, indexes it with `lw`/`sd` and reaches an
   indirect `jal`/`jalr`, plus the a0 setup before that indirect call.
5. Constructor/allocator candidates for the meter object: every decompiled
   function that writes `+0x114` in any overlay tree, and every `malloc`-style
   allocation size from 0x100 to 0x400 (the object that reaches `+0x2E4` and
   the 0x140-byte object this tool resolves are both in that window).

Nothing is written except `find-meter-caller-report.txt` next to this file.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

try:
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS64, Cs
except ImportError as exc:  # pragma: no cover - environment guard
    raise SystemExit("capstone is required: py -3 -m pip install capstone") from exc

ROOT = Path(__file__).resolve().parents[5]
BIN_DIR = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN"
OVERLAYS = ROOT / "Full Disassembly" / "04-overlays"
OUT = Path(__file__).resolve().parent

TARGET = 0x00647180

IMAGES = {
    "SYSTEM": ("SYSTEM.BIN", 0x22CC80),
    "MENU": ("MENU.BIN", 0x53CD80),
    "GAME": ("GAME.BIN", 0x53CD80),
    "MOVIE": ("MOVIE.BIN", 0x53CD80),
    "OFFMN": ("OFFMN.BIN", 0x55FB80),
    "ONMN": ("ONMN.BIN", 0x55FB80),
}

ELF_IMAGES = {
    "SCUS_974.01": "SCUS_974.01",
    "NTGUI2.ELF": "NTGUI2.ELF",
}

CODE_RANGES = {
    # (low, high) guest code windows used to judge "plausible pointer".
    "SYSTEM": (0x22CD00, 0x2F9740),
    "MENU": (0x53CE00, 0x53CE00 + 0x80000),
    "GAME": (0x53CE00, 0x53CE00 + 0x180000),
    "MOVIE": (0x53CE00, 0x53CE00 + 0x80000),
    "OFFMN": (0x55FC00, 0x55FC00 + 0x80000),
    "ONMN": (0x55FC00, 0x55FC00 + 0x80000),
    "SCUS_974.01": (0x00100000, 0x001F8E00),
    "NTGUI2.ELF": (0x00100000, 0x00300000),
}

REG = re.compile(r"\$?(?:[a-z]{2,4}|\d+)\b")
MEM_RE = re.compile(r"^(?P<disp>[-+]?(?:0x[0-9a-fA-F]+|\d+))?\((?P<base>[^)]+)\)$")
STORE = {"sb", "sh", "sw", "sd", "swl", "swr", "sdl", "sdr", "swc1", "sdc1",
         "swc2", "sdc2", "sq", "sqc2"}
LOADS = {"lw", "lh", "lhu", "lb", "lbu", "ld", "lwl", "lwr", "ldl", "ldr",
         "lwc1", "ldc1", "lwc2", "ldc2"}
CALLS = {"jal", "jalr", "jalx"}


def flatten_elf(data: bytes) -> tuple[bytes, int]:
    if data[4] != 1 or data[5] != 1:
        raise SystemExit("unsupported ELF class/endianness")
    phoff = int.from_bytes(data[0x1C:0x20], "little")
    phentsize = int.from_bytes(data[0x2A:0x2C], "little")
    phnum = int.from_bytes(data[0x2C:0x2E], "little")
    segs: list[tuple[int, bytes]] = []
    for i in range(phnum):
        b = phoff + i * phentsize
        p_type = int.from_bytes(data[b:b + 4], "little")
        p_offset = int.from_bytes(data[b + 4:b + 8], "little")
        p_vaddr = int.from_bytes(data[b + 8:b + 12], "little")
        p_filesz = int.from_bytes(data[b + 16:b + 20], "little")
        p_flags = int.from_bytes(data[b + 24:b + 28], "little")
        if p_type == 1 and p_filesz and p_flags & 1:
            segs.append((p_vaddr, data[p_offset:p_offset + p_filesz]))
    if not segs:
        raise SystemExit("no executable PT_LOAD segments")
    lo = min(v for v, _ in segs)
    hi = max(v + len(b) for v, b in segs)
    buf = bytearray(hi - lo)
    for v, b in segs:
        buf[v - lo:v - lo + len(b)] = b
    return bytes(buf), lo


def norm(reg: str) -> str:
    return reg.strip().lstrip("$").lower()


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def as_int(text: str) -> int | None:
    try:
        return int(text.strip(), 0)
    except ValueError:
        return None


def operands(insn) -> list[str]:
    return [p.strip() for p in insn.op_str.split(",")] if insn.op_str else []


def mem(insn) -> tuple[int, str] | None:
    ops = operands(insn)
    if not ops:
        return None
    match = MEM_RE.match(ops[-1])
    if not match:
        return None
    disp = as_int(match.group("disp") or "0")
    if disp is None:
        return None
    return disp, norm(match.group("base"))


def load_images() -> list[tuple[str, bytes, int, int]]:
    """(name, bytes, base, start_offset) where guest = base + file_offset."""
    out: list[tuple[str, bytes, int, int]] = []
    for image, (binname, base) in IMAGES.items():
        path = BIN_DIR / binname
        if not path.exists():
            raise SystemExit(f"missing {path}")
        out.append((image, path.read_bytes(), base, 0x80))
    for image, binname in ELF_IMAGES.items():
        path = ROOT / "Full Disassembly" / "01-iso-extraction" / binname
        if not path.exists():
            raise SystemExit(f"missing {path}")
        body, base = flatten_elf(path.read_bytes())
        out.append((image, body, base, 0))
    return out


def plausible(ptr: int, image: str) -> bool:
    lo, hi = CODE_RANGES.get(image, (0, 0))
    return lo <= ptr < hi


def table_shape(data: bytes, off: int, base: int, start: int, image: str) -> str:
    """Describe runs of guest code pointers forward and backward from `off`."""
    best: str = ""
    best_run = 1
    for stride in (4, 8, 12, 16, 20, 24, 32):
        fwd = 0
        pos = off
        while pos + 4 <= len(data):
            v = int.from_bytes(data[pos:pos + 4], "little")
            if not plausible(v, image):
                break
            fwd += 1
            pos += stride
        back = 0
        pos = off - stride
        while pos >= start:
            v = int.from_bytes(data[pos:pos + 4], "little")
            if not plausible(v, image):
                break
            back += 1
            pos -= stride
        run = fwd + back
        if run > best_run:
            best_run = run
            first = off - back * stride
            best = (f"stride={stride} run={run} first=0x{base + first:08X} "
                    f"index_in_run={back}")
    return best or "isolated word (no neighbouring code pointers)"


def materialisations(data: bytes, base: int, start: int, md, targets: set[int]) -> list[dict]:
    """Straight-line constant propagation, reporting `lui`+`lo` builds of targets."""
    rows: list[dict] = []
    regs: dict[str, int] = {}
    for off in range(start, len(data) - 3, 4):
        addr = base + off
        insn = next(md.disasm(data[off:off + 4], addr), None)
        if insn is None:
            continue
        mnem, ops = insn.mnemonic, operands(insn)
        if mnem in CALLS or mnem in {"jr", "eret", "j"} or mnem.startswith("b"):
            regs.clear()
            continue
        if mnem == "lui" and len(ops) == 2:
            imm = as_int(ops[1])
            if imm is not None:
                regs[norm(ops[0])] = (imm & 0xFFFF) << 16
                continue
        if mnem in ("addiu", "daddiu", "addi") and len(ops) == 3:
            imm = as_int(ops[2])
            rs, rd = norm(ops[1]), norm(ops[0])
            if imm is not None and rs in regs:
                regs[rd] = (regs[rs] + signed16(imm)) & 0xFFFFFFFF
                if regs[rd] in targets:
                    rows.append({"address": addr, "insn": f"{mnem} {insn.op_str}",
                                 "value": regs[rd], "reg": rd})
                continue
        if mnem == "ori" and len(ops) == 3:
            imm = as_int(ops[2])
            rs = norm(ops[1])
            if imm is not None and rs in regs:
                regs[norm(ops[0])] = regs[rs] | (imm & 0xFFFF)
                if regs[norm(ops[0])] in targets:
                    rows.append({"address": addr, "insn": f"{mnem} {insn.op_str}",
                                 "value": regs[norm(ops[0])], "reg": norm(ops[0])})
                continue
        if mnem in ("move", "addu", "daddu") and len(ops) >= 2:
            src = norm(ops[-1])
            rd = norm(ops[0])
            if src in regs and (len(ops) == 2 or norm(ops[1]) == "zero"):
                regs[rd] = regs[src]
                continue
            regs.pop(rd, None)
            continue
        if ops:
            regs.pop(norm(ops[0]), None)
    return rows


def consumers_of_table(data: bytes, base: int, start: int, md, table: int) -> list[dict]:
    """Blocks that build `table`, index it and reach an indirect call."""
    found: list[dict] = []
    regs: dict[str, int] = {}
    window: list = []
    for off in range(start, len(data) - 3, 4):
        addr = base + off
        insn = next(md.disasm(data[off:off + 4], addr), None)
        if insn is None:
            continue
        mnem, ops = insn.mnemonic, operands(insn)
        window.append(insn)
        if len(window) > 40:
            window.pop(0)

        if mnem in ("lui",) and len(ops) == 2:
            imm = as_int(ops[1])
            if imm is not None:
                regs[norm(ops[0])] = (imm & 0xFFFF) << 16
                continue
        if mnem in ("addiu", "daddiu", "addi") and len(ops) == 3:
            imm, rs, rd = as_int(ops[2]), norm(ops[1]), norm(ops[0])
            if imm is not None and rs in regs:
                regs[rd] = (regs[rs] + signed16(imm)) & 0xFFFFFFFF
                continue
            regs.pop(rd, None)
            continue
        if mnem in LOADS and mem(insn):
            disp, mbase = mem(insn)
            eff = (regs[mbase] + disp) & 0xFFFFFFFF if mbase in regs else None
            if eff == table:
                found.append({"address": addr, "insn": f"{mnem} {insn.op_str}",
                              "note": "loads from the candidate table"})
            if mnem in ("lw", "ld") and mbase in regs:
                regs[norm(ops[0])] = -1  # pointer loaded from table: unknown
            else:
                regs.pop(norm(ops[0]), None)
            continue
        if mnem in CALLS:
            if found and found[-1]["address"] >= addr - 200:
                found[-1]["nearby_call"] = f"0x{addr:08X} {mnem} {insn.op_str}"
            regs.clear()
            continue
        if mnem in {"jr", "eret", "j"} or mnem.startswith("b"):
            regs.clear()
            continue
        if ops:
            regs.pop(norm(ops[0]), None)
    return found


def load_function_starts() -> dict[int, str]:
    starts: dict[int, str] = {}
    for image in ("SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"):
        path = OVERLAYS / image / "decompile-index.csv"
        if not path.exists():
            continue
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                try:
                    addr = int(row["Address"], 0)
                except (KeyError, ValueError):
                    continue
                starts.setdefault(addr, f"{image}:{row.get('Name', '')}")
    return starts


def vtable_start(data: bytes, off: int, base: int, start: int) -> int | None:
    """Walk back to a 20-slot record whose first two words are zero."""
    pos = off
    for _ in range(40):
        if pos + 8 <= len(data) and pos >= start:
            if (int.from_bytes(data[pos:pos + 4], "little") == 0
                    and int.from_bytes(data[pos + 4:pos + 8], "little") == 0):
                return pos
        pos -= 4
    return None


def decompiled_slot_dispatch(offset: int) -> list[str]:
    """Virtual-call sites through the +0x30 class pointer at `offset`."""
    rows: list[str] = []
    needle = f"+ 0x30) + 0x{offset:x}))"
    for image in ("SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"):
        tree = OVERLAYS / image / "decompiled-all"
        if not tree.exists():
            continue
        for path in sorted(tree.glob("*.c")):
            text = path.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), 1):
                if needle in line:
                    rows.append(f"{image} {path.name}:{lineno}: {line.strip()}")
    return rows


def decompiled_constant(const: str) -> list[str]:
    rows: list[str] = []
    for image in ("SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"):
        tree = OVERLAYS / image / "decompiled-all"
        if not tree.exists():
            continue
        for path in sorted(tree.glob("*.c")):
            text = path.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), 1):
                if const in line.lower():
                    rows.append(f"{image} {path.name}:{lineno}: {line.strip()}")
    return rows


def decompiled_excerpt(image: str, filename: str, needles: tuple[str, ...]) -> list[str]:
    path = OVERLAYS / image / "decompiled-all" / filename
    if not path.exists():
        return [f"missing {path}"]
    out: list[str] = []
    for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        if any(n in line for n in needles):
            out.append(f"  {image} {filename}:{lineno}: {line.strip()}")
    return out


def decompiled_114_writers() -> list[str]:
    rows: list[str] = []
    for image in ("SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"):
        tree = OVERLAYS / image / "decompiled-all"
        if not tree.exists():
            continue
        for path in sorted(tree.glob("*.c")):
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                if "0x114" not in line:
                    continue
                # a write: 0x114 appears on the left of a single '='
                head, sep, _tail = line.partition("=")
                if sep and "0x114" in head and "==" not in line and "!=" not in line:
                    rows.append(f"{image} {path.name}:{lineno}: {line.strip()[:160]}")
    return rows


def malloc_sizes() -> list[str]:
    rows: list[str] = []
    # Ghidra renders the EE heap allocator as func_0x00101140 (free: 0x00100f70).
    pat = re.compile(r"\b(?:malloc|calloc|_malloc|func_0x00101140)\s*\(\s*(0x[0-9A-Fa-f]+|\d+)")
    for image in ("SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"):
        tree = OVERLAYS / image / "decompiled-all"
        if not tree.exists():
            continue
        for path in sorted(tree.glob("*.c")):
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in pat.finditer(text):
                try:
                    size = int(match.group(1), 0)
                except ValueError:
                    continue
                if 0x100 <= size <= 0x400:
                    line = text[:match.start()].count("\n") + 1
                    rows.append(f"{image} {path.name}:{line}: size=0x{size:X}")
    return rows


def main() -> int:
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    images = load_images()
    lines: list[str] = []
    totals: dict[str, int] = {}

    lines.append(f"target pointer word: 0x{TARGET:08X}")
    lines.append("")

    # ---- 1. little-endian pointer word ----
    lines.append("=== 1. little-endian pointer words 0x00647180 ===")
    hits = 0
    for image, data, base, start in images:
        totals[image] = len(data)
        needle = TARGET.to_bytes(4, "little")
        off = data.find(needle, start)
        if off == -1:
            lines.append(f"{image}: NONE (scanned {len(data) - start} bytes from file offset 0x{start:X})")
            continue
        while off != -1:
            hits += 1
            addr = base + off
            lines.append(f"{image} file_offset=0x{off:X} guest=0x{addr:08X} "
                         f"{table_shape(data, off, base, start, image)}")
            off = data.find(needle, off + 1)
    lines.append(f"total_little_endian_hits={hits}")
    lines.append("")

    # ---- 2. other byte orders ----
    lines.append("=== 2. other byte orders / halfword pairs ===")
    other = 0
    for image, data, base, start in images:
        for label, needle in (
                ("big-endian u32", TARGET.to_bytes(4, "big")),
                ("halfwords low,high swapped", b"\x80\x71\x00\x64"),
        ):
            off = data.find(needle, start)
            while off != -1:
                other += 1
                lines.append(f"{image} {label} file_offset=0x{off:X} guest=0x{base + off:08X}")
                off = data.find(needle, off + 1)
    lines.append(f"total_other_order_hits={other}")
    lines.append("")

    # ---- 3. immediate materialisations ----
    lines.append("=== 3. `lui`+`addiu`/`ori` materialisations of 0x00647180 ===")
    mats = 0
    for image, data, base, start in images:
        for row in materialisations(data, base, start, md, {TARGET}):
            mats += 1
            lines.append(f"{image} 0x{row['address']:08X} {row['insn']} -> "
                         f"0x{row['value']:08X} reg={row['reg']}")
    lines.append(f"total_immediate_materialisations={mats}")
    lines.append("")

    # ---- 3b. record/slot layout around the hit ----
    lines.append("=== 3b. record layout around each pointer-word hit ===")
    starts = load_function_starts()
    slot_of_target: int | None = None
    vtable_guest: int | None = None
    for image, data, base, start in images:
        off = data.find(TARGET.to_bytes(4, "little"), start)
        while off != -1:
            begin = vtable_start(data, off, base, start)
            if begin is None:
                lines.append(f"{image} 0x{base + off:08X}: no 20-slot record boundary found")
                off = data.find(TARGET.to_bytes(4, "little"), off + 1)
                continue
            slot = (off - begin) // 4
            vtable_guest = base + begin
            slot_of_target = slot
            lines.append(f"{image} record=0x{base + begin:08X} stride=0x50 words=20 "
                         f"target_at_slot={slot} slot_offset=0x{slot * 4:X}")
            for i in range(20):
                pos = begin + i * 4
                if pos + 4 > len(data):
                    break
                value = int.from_bytes(data[pos:pos + 4], "little")
                if value == 0:
                    kind = "zero"
                elif 0x12B4C0 <= value <= 0x12B620:
                    kind = "boot stub (jr $ra)"
                else:
                    kind = starts.get(value, "not a decompiled function start")
                mark = "  <== TARGET" if value == TARGET else ""
                lines.append(f"    slot[{i:2d}] +0x{i * 4:02X} 0x{value:08X} {kind}{mark}")
            off = data.find(TARGET.to_bytes(4, "little"), off + 1)
    lines.append("")

    # ---- 4. dispatch consumers ----
    lines.append("=== 4. virtual-dispatch consumers of the target slot ===")
    if slot_of_target is None:
        lines.append("no pointer word, no slot")
        lines.append("")
    else:
        offset = slot_of_target * 4
        lines.append(f"dispatch idiom: (**(code **)(*(int *)(obj + 0x30) + 0x{offset:X}))(...)")
        sites = decompiled_slot_dispatch(offset)
        lines.extend(sites or ["NONE"])
        lines.append(f"total_dispatch_sites={len(sites)}")
        lines.append("")
        lines.append(f"=== 4b. decompiled writers of the class pointer 0x{vtable_guest:08X} ===")
        owners = decompiled_constant(hex(vtable_guest))
        lines.extend(owners or ["NONE"])
        lines.append(f"total_class_pointer_writers={len(owners)}")
        lines.append("")

    # ---- 5. constructor / allocator candidates ----
    lines.append("=== 5. decompiled writers of +0x114 ===")
    writers = decompiled_114_writers()
    lines.extend(writers or ["NONE"])
    lines.append(f"total_+0x114_write_lines={len(writers)}")
    lines.append("")
    lines.append("=== 6. malloc-style allocation sizes 0x100..0x400 ===")
    allocs = malloc_sizes()
    lines.extend(allocs or ["NONE"])
    lines.append(f"total_allocation_candidates={len(allocs)}")
    lines.append("")
    # ---- 7. hand-verified chain (excerpts the conclusions rest on) ----
    lines.append("=== 7. object/constructor chain (decompiled excerpts) ===")
    lines.append("owning manager constructor FUN_0064D360 allocates the object at manager+0x44:")
    lines.extend(decompiled_excerpt("GAME", "FUN_0064D360_0064D360.c",
                                    ("0x1f7100", "func_0x00101140(0x140)", "+ 0x44)", "+ 0x48)")))
    lines.append("")
    lines.append("class destructor FUN_0064D9E0 (sets the class pointer, then the base class 0x1f2070):")
    lines.extend(decompiled_excerpt("GAME", "FUN_0064D9E0_0064D9E0.c", ("0x1f", "0x30", "param_2")))
    lines.append("")
    lines.append("arm-then-dispatch FUN_0064D5E0: takes manager+0x44, sets +0x41/+0x90/+0x40, calls slot 4:")
    lines.extend(decompiled_excerpt("GAME", "FUN_0064D5E0_0064D5E0.c",
                                    ("0x44)", "0x41)", "0x90)", "0x40)", "0x30)")))
    lines.append("")
    lines.append("size cross-check: FUN_00647180 state 0 clears +0x64..+0x140, and the allocation is 0x140:")
    lines.extend(decompiled_excerpt("GAME", "FUN_00647180_00647180.c", ("0x140", "0x64")))
    lines.append("")
    lines.append("=== images scanned ===")
    for image, size in totals.items():
        lines.append(f"{image}: {size} bytes")

    report = OUT / "find-meter-caller-report.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"pointer_hits={hits} other_orders={other} immediates={mats} "
          f"writers_0x114={len(writers)} allocations={len(allocs)}")
    print(f"report={report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
