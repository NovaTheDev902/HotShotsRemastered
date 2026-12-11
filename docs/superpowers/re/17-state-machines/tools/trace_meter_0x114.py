#!/usr/bin/env python3
"""Sweep every shipped image for stores that can write object offset +0x114.

Static bytes only.  A companion to `09-tournament/tools/trace_event_record.py`:
that tool range-checks a known absolute window; this one range-checks an
*object-relative* offset, so it cannot rely on a literal address at all.  It
instead folds the base+offset chain that the compiler emits around a struct
field and asks whether the folded offset can cover the 16-bit field at +0x114.

Per image (SYSTEM, MENU, GAME, MOVIE, OFFMN, ONMN from ZZBIN, plus the two ELF
images SCUS_974.01 and NTGUI2.ELF flattened from their executable PT_LOAD
segments) the decoder walks the whole code image and keeps a four-way abstract
value per GPR:

    const(v)              a literal address, from lui/addiu/ori chains
    delta(root, off)      root + off; `root` is a register we cannot resolve
    scale(root, shift)    root << shift
    index(root, off, s)   root + off + idx * s   (array element addressing)

`delta` is what makes the sweep exhaustive for the forms a literal scan misses:

  * `addiu $t0,$a0,0x110` + `sh $v0,4($t0)`          -> delta(a0, 0x114)
  * `addiu $t0,$a0,0x100` + `addiu $t1,$t0,0x14`     -> delta(a0, 0x114)
  * `lui $at,0x0052` + `sh $v0,-0x4FEC($at)`         -> const page + negative

Every store is classified by the byte range it writes (`sb` 1, `sh` 2, `sw` 4,
`sd` 8, `sq` 16, ...), and a store is a candidate whenever that range overlaps
the two bytes 0x114..0x115.  So a 32-bit store at 0x114, a 32-bit store at
0x112, and `sb` at 0x114 and at 0x115 are all reported, not just `sh 0x114`.

Candidate classes, reported separately:

  ARG-OBJ   base is a0..a3 (a struct/object passed in) and the write is 2 bytes.
            This is the meter-object shape the gap is about.
  OBJ       any other non-frame GPR root, any overlapping width.
  FRAME     base chains from sp/fp/s8: stack, not an object field.
  STATIC    constant base, so the absolute address is known; the store lands at
            `<static struct> + 0x114` and is reported with its address.
  INDEXED   `base + idx*stride` where some element lands on 0x114.

Known false negatives (printed by the tool):
- A base pointer loaded from guest memory (`lw a0,...`) and never rebuilt by a
  literal chain is still reported as `delta(root,0)`, but only its own
  displacement is known; nothing is inferred about where that pointer points.
- Addresses built with `mult`/`madd`, `lwl`/`lwr` pairs, or a 64-bit high-half
  split are dropped.
- Values are cleared at every branch/jump boundary, so an addiu chain split by a
  branch is not folded.
- Only a statically visible store is reported.  A `memcpy`/DMA from an unrelated
  buffer into the object is invisible to this sweep.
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
ISO_DIR = ROOT / "Full Disassembly" / "01-iso-extraction"
OVERLAYS = ROOT / "Full Disassembly" / "04-overlays"
OUT = Path(__file__).resolve().parent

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

ANALYST_NOTES = """=== analyst notes: the +0x114 chain read off the sweep (verified by hand) ===
The single ARG-OBJ hit is the writer.  GAME 0x0064D7B8 `sh $v1, 0x114($a0)` lies in
an UNINDEXED function at 0x0064D790 (absent from functions.csv and
decompile-index.csv), decoded in full as:

  0x0064D790 lw   $a0, 0x44($a0)     ; a0 = *(shot object + 0x44) = the ball object
  0x0064D794 lw   $v1, ($a1)         ; record + 0x00
  0x0064D798 sw   $v1, 0x104($a0)
  0x0064D79C lwc1 $f0, 4($a1)
  0x0064D7A0 swc1 $f0, 0x108($a0)
  0x0064D7A4 lwc1 $f0, 8($a1)
  0x0064D7A8 swc1 $f0, 0x10c($a0)
  0x0064D7AC lwc1 $f0, 0xc($a1)
  0x0064D7B0 swc1 $f0, 0x110($a0)
  0x0064D7B4 lh   $v1, 0x10($a1)
  0x0064D7B8 sh   $v1, 0x114($a0)     <-- the 16-bit field
  0x0064D7BC lb   $v1, 0x12($a1)
  0x0064D7C0 sb   $v1, 0x116($a0)
  0x0064D7C4 lb   $v1, 0x13($a1)
  0x0064D7C8 sb   $v1, 0x117($a0)
  0x0064D7CC lb   $v1, 0x14($a1)
  0x0064D7D0 sb   $v1, 0x118($a0)
  0x0064D7D4 lb   $v1, 0x116($a0)
  0x0064D7D8 sb   $v1, 0x51($a0)
  0x0064D7DC jr   $ra
  0x0064D7E0 sb   $v1, 0x50($a0)

So +0x114 is not computed: it is copied verbatim from the 16-bit at source+0x10,
and the neighbouring +0x104..+0x110 floats and +0x116..+0x118 bytes come from the
same record.  Class: Confirmed.

Caller chain (Confirmed, from the decompiled trees):
  GAME FUN_00560C70:820  func_0x002f8680(*(param_1 + 0x44) + 0x7fc)
  SYSTEM FUN_002f8680    idx = *(s16 *)(0x5124e0-resolved record + 2) - 1; if idx < 15
                         -> FUN_002f8390(ball + 0x7fc + 0xc + idx * 0x18)
  SYSTEM FUN_002f8390    func_0x0064d800(shot, rec+0x13); func_0x0064d790(shot, rec);
                         func_0x0064d7f0(shot, 1)
  GAME   FUN_0064D790    writes ball + 0x104..+0x118 from rec + 0x00..+0x14

The record address simplifies to ball + 0x808 + idx * 0x18, therefore
  ball+0x114 = 16-bit at (ball + 0x818 + idx * 0x18)
and the whole 0x18-byte record array is filled flat by GAME FUN_006665B0 from a
RAM blob at 0x005000F0:
  0x00666... (iVar9 = param_1): obj+0x7f0 = 0x5000f0, obj+0x800 = 0x500100,
  obj+0x808 = 0x500108, obj+0x810 = 0x500110, obj+0x818 = 0x500118, ...
so for idx 0 the field is the low half of the word at 0x00500118, and by the flat
0x18 stride (Inferred) idx N takes 0x00500118 + 0x18*N.

0x005000F0..0x005006FC is never written by any decompiled function (only read);
no extracted segment in 01-iso-extraction/manifest.json maps 0x500000, and no
overlay load base reaches it, so that blob is a runtime RAM area.  Identifying
its loader is the only remaining hop and is outside this raw sweep -> Unresolved.

Rival 16-bit writers at object+0x114 on non-argument roots, all still unexplained
but on different objects: GAME FUN_0059DF20 (0x0059E130/0x0059E1EC) and
FUN_0059FE10 (0x0059FF58..0x005A0460).  They are s0-rooted, not the shot object.

Method caveat: GAME ZZBIN addresses use guest = overlay base + FILE OFFSET
(the 0x80-byte header is part of the address space).  Adding 0x80 to a file
offset instead of subtracting it shifts everything by 32 instructions and makes
the 0x64D7xx block look like a different function.
"""

FIELD_LO = 0x114          # first byte of the 16-bit field
FIELD_HI = 0x115          # second byte
FRAME_ROOTS = {"sp", "fp", "s8", "ra", "zero"}
ARG_ROOTS = {"a0", "a1", "a2", "a3"}

STORE_SIZE = {
    "sb": 1, "sh": 2, "sw": 4, "swl": 4, "swr": 4, "sd": 8, "sdl": 8, "sdr": 8,
    "swc1": 4, "sdc1": 8, "swc2": 4, "sdc2": 8, "sq": 16, "sqc2": 16,
}
STORE_MNEMONICS = set(STORE_SIZE)
CALL_MNEMONICS = {"jal", "jalx", "jalr"}
WRITERS = {
    "lui", "addiu", "daddiu", "ori", "addu", "daddu", "move", "sll", "sll32",
    "dsll", "dsll32", "srl", "srl32", "dsrl", "dsrl32", "andi", "xori", "addi",
    "add", "dadd", "sub", "dsub", "subu", "dsubu", "nor", "and", "or", "xor",
    "slt", "slti", "sltu", "sltiu", "lw", "lh", "lhu", "lb", "lbu", "ld",
    "lwl", "lwr", "ldl", "ldr", "lwc1", "ldc1", "lwc2", "ldc2", "mfhi", "mflo",
    "mfc1", "dmfc1", "cfc1", "ctc1", "mtc1", "dmtc1", "mult", "multu", "div",
    "divu", "madd", "maddu", "msub", "msubu", "movz", "movn", "clz", "clo",
    "dsllv", "dsrlv", "dsrav", "sllv", "srlv", "srav", "ext", "ins", "seb",
    "seh", "wsbh", "rotr", "rotrv",
}
MEM_RE = re.compile(r"^(?P<disp>[-+]?(?:0x[0-9a-fA-F]+|\d+))?\((?P<base>[^)]+)\)$")


def flatten_elf(data: bytes) -> tuple[bytes, int]:
    """Flatten executable PT_LOAD segments into one buffer; return (buf, vaddr)."""
    if data[4] != 1 or data[5] != 1:
        raise SystemExit("unsupported ELF class/endianness (ELF32 LE required)")
    phoff = int.from_bytes(data[0x1C:0x20], "little")
    phentsize = int.from_bytes(data[0x2A:0x2C], "little")
    phnum = int.from_bytes(data[0x2C:0x2E], "little")
    segs: list[tuple[int, bytes]] = []
    for i in range(phnum):
        b = phoff + i * phentsize
        if int.from_bytes(data[b:b + 4], "little") != 1:  # PT_LOAD
            continue
        p_offset = int.from_bytes(data[b + 4:b + 8], "little")
        p_vaddr = int.from_bytes(data[b + 8:b + 12], "little")
        p_filesz = int.from_bytes(data[b + 16:b + 20], "little")
        p_flags = int.from_bytes(data[b + 24:b + 28], "little")
        if p_filesz and p_flags & 1:  # executable
            segs.append((p_vaddr, data[p_offset:p_offset + p_filesz]))
    if not segs:
        raise SystemExit("no executable PT_LOAD segments in ELF")
    lo = min(v for v, _ in segs)
    hi = max(v + len(b) for v, b in segs)
    buf = bytearray(hi - lo)
    for v, body in segs:
        buf[v - lo:v - lo + len(body)] = body
    return bytes(buf), lo


def norm(reg: str) -> str:
    return reg.strip().lstrip("$").lower()


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def parse_int(text: str) -> int | None:
    try:
        return int(text.strip(), 0)
    except (ValueError, AttributeError):
        return None


def split_operands(insn) -> list[str]:
    return [p.strip() for p in insn.op_str.split(",")] if insn.op_str else []


def mem_operand(insn) -> tuple[int, str] | None:
    ops = split_operands(insn)
    if not ops:
        return None
    m = MEM_RE.match(ops[-1])
    if not m:
        return None
    value = parse_int(m.group("disp") or "0")
    if value is None:
        return None
    return value, norm(m.group("base"))


def load_functions(image: str) -> list[tuple[int, int, str]]:
    path = OVERLAYS / image / "decompile-index.csv"
    funcs: list[tuple[int, int, str]] = []
    if not path.exists():
        return funcs
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                funcs.append((int(row["Address"], 0), int(row["Size"], 0),
                              row.get("Name", "")))
            except (KeyError, ValueError):
                continue
    funcs.sort()
    return funcs


def function_at(funcs: list[tuple[int, int, str]], addr: int) -> str:
    for start, size, name in funcs:
        if start > addr:
            return "?"
        if start <= addr < start + max(size, 4):
            return name or "?"
    return "?"


def overlaps(offset: int, size: int) -> bool:
    return offset <= FIELD_HI and offset + size - 1 >= FIELD_LO


def indexed_reaches(offset: int, size: int, stride: int) -> int | None:
    """Smallest non-negative index whose element overlaps 0x114..0x115, or None."""
    if stride <= 0:
        return None
    for idx in range(0, 4):
        base = offset + idx * stride
        if overlaps(base, size):
            return idx
    return None


def main() -> int:
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)

    hits: list[dict] = []
    indexed: list[dict] = []
    counters = {"images": 0, "stores": 0, "unknown_base": 0, "frame": 0,
                "const_abs": 0, "chains": 0}

    sources: list[tuple[str, Path, int, int]] = []
    for image, (binname, base) in IMAGES.items():
        sources.append((image, BIN_DIR / binname, base, 0x80))
    for image, binname in ELF_IMAGES.items():
        sources.append((image, ISO_DIR / binname, 0, 0))

    for image, path, base, start in sources:
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 2
        data = path.read_bytes()
        if data[:4] == b"\x7fELF":
            data, base = flatten_elf(data)
        funcs = load_functions(image)
        counters["images"] += 1

        val: dict[str, tuple] = {}

        def drop(reg: str) -> None:
            val.pop(reg, None)

        for off in range(start, len(data) - 3, 4):
            addr = base + off
            insns = list(md.disasm(data[off:off + 4], addr))
            if not insns:
                continue
            insn = insns[0]
            mnemonic = insn.mnemonic
            ops = split_operands(insn)

            # ---------------- stores ----------------
            if mnemonic in STORE_MNEMONICS:
                counters["stores"] += 1
                mem = mem_operand(insn)
                if not mem:
                    continue
                disp, mbase = mem
                if mbase in FRAME_ROOTS:
                    counters["frame"] += 1
                    continue
                size = STORE_SIZE[mnemonic]
                entry = val.get(mbase)
                src = norm(ops[0]) if ops else ""
                src_val = val.get(src)
                src_const = src_val[1] if src_val and src_val[0] == "const" else None
                fam = function_at(funcs, addr)

                if entry is None:
                    # Unresolved pointer: the object is whatever this register
                    # holds.  Only the displacement is known.
                    counters["unknown_base"] += 1
                    total = disp
                    root = mbase
                elif entry[0] == "const":
                    counters["const_abs"] += 1
                    absolute = (entry[1] + disp) & 0xFFFFFFFF
                    if overlaps(disp, size):
                        hits.append({
                            "image": image, "addr": f"0x{addr:08X}",
                            "instruction": f"{mnemonic} {insn.op_str}",
                            "root": f"static 0x{entry[1]:08X}",
                            "offset": disp, "size": size, "absolute": absolute,
                            "value": src_const, "function": fam,
                            "klass": "STATIC", "chain": "",
                        })
                    continue
                elif entry[0] == "delta":
                    counters["chains"] += 1
                    total = entry[2] + disp
                    root = entry[1]
                elif entry[0] == "index":
                    root, baseoff, stride = entry[1], entry[2], entry[3]
                    idx = indexed_reaches(baseoff + disp, size, stride)
                    if idx is not None:
                        indexed.append({
                            "image": image, "addr": f"0x{addr:08X}",
                            "instruction": f"{mnemonic} {insn.op_str}",
                            "root": root, "offset": baseoff + disp,
                            "size": size, "stride": stride, "index": idx,
                            "value": src_const, "function": fam,
                        })
                    continue
                else:  # scale used directly as a base
                    continue

                if not overlaps(total, size):
                    continue
                if root in ARG_ROOTS:
                    klass = "ARG-OBJ" if size == 2 else "OBJ"
                elif root in FRAME_ROOTS:
                    klass = "FRAME"
                else:
                    klass = "OBJ"
                hits.append({
                    "image": image, "addr": f"0x{addr:08X}",
                    "instruction": f"{mnemonic} {insn.op_str}",
                    "root": root, "offset": total, "size": size,
                    "absolute": None, "value": src_const, "function": fam,
                    "klass": klass,
                    "chain": "" if total == disp else f"disp 0x{disp:X}",
                })

            # ---------------- control flow ----------------
            if mnemonic in CALL_MNEMONICS or mnemonic in ("jr", "j", "eret") \
                    or mnemonic.startswith("b"):
                val.clear()
                continue

            # ---------------- abstract value updates ----------------
            if mnemonic == "lui" and len(ops) == 2:
                imm = parse_int(ops[1])
                rd = norm(ops[0])
                if imm is None:
                    drop(rd)
                else:
                    val[rd] = ("const", (imm & 0xFFFF) << 16)
                continue

            if mnemonic in ("addiu", "daddiu", "addi") and len(ops) == 3:
                imm = parse_int(ops[2])
                rs, rd = norm(ops[1]), norm(ops[0])
                if imm is None:
                    drop(rd)
                elif rs == "zero":
                    val[rd] = ("const", signed16(imm) & 0xFFFFFFFF)
                elif rs in val:
                    e = val[rs]
                    if e[0] == "const":
                        val[rd] = ("const", (e[1] + signed16(imm)) & 0xFFFFFFFF)
                    elif e[0] == "delta":
                        val[rd] = ("delta", e[1], e[2] + signed16(imm))
                    else:
                        drop(rd)
                else:
                    val[rd] = ("delta", rs, signed16(imm))
                continue

            if mnemonic == "ori" and len(ops) == 3:
                imm = parse_int(ops[2])
                rs, rd = norm(ops[1]), norm(ops[0])
                if imm is not None and rs in val and val[rs][0] == "const":
                    val[rd] = ("const", (val[rs][1] | (imm & 0xFFFF)) & 0xFFFFFFFF)
                else:
                    drop(rd)
                continue

            if mnemonic in ("sll", "sll32", "dsll", "dsll32") and len(ops) == 3:
                imm = parse_int(ops[2])
                rs, rd = norm(ops[1]), norm(ops[0])
                shift = (imm or 0) + (32 if "32" in mnemonic else 0)
                if imm is None:
                    drop(rd)
                elif rs in val and val[rs][0] == "const":
                    val[rd] = ("const", (val[rs][1] << shift) & 0xFFFFFFFF)
                elif rs != "zero":
                    val[rd] = ("scale", rs, shift)
                else:
                    drop(rd)
                continue

            if mnemonic in ("move", "addu", "daddu") and len(ops) in (2, 3):
                math = mnemonic != "move" and len(ops) == 3
                rd = norm(ops[0])
                if len(ops) == 2:
                    rs = norm(ops[1])
                    if rs == "zero":
                        val[rd] = ("const", 0)
                    elif rs in val:
                        val[rd] = val[rs]
                    else:
                        val[rd] = ("delta", rs, 0)
                    continue
                a, b = norm(ops[1]), norm(ops[2])
                ea, eb = val.get(a), val.get(b)
                # order the pair so a is the "base" and b the "addend"
                if math and ea is not None and ea[0] == "const" and b != "zero":
                    a, b, ea, eb = b, a, eb, ea
                if not math:
                    drop(rd)
                    continue
                if a == "zero" and b == "zero":
                    val[rd] = ("const", 0)
                elif b == "zero":
                    val[rd] = ea if ea is not None else ("delta", a, 0)
                elif ea is not None and ea[0] == "const" and eb is not None \
                        and eb[0] == "const":
                    val[rd] = ("const", (ea[1] + eb[1]) & 0xFFFFFFFF)
                elif ea is not None and ea[0] == "const" and eb is not None \
                        and eb[0] == "delta":
                    val[rd] = ("delta", eb[1], eb[2] + ea[1])
                elif eb is not None and eb[0] == "scale":
                    base_off = 0
                    if ea is None:
                        root = a
                    elif ea[0] == "delta":
                        root, base_off = ea[1], ea[2]
                    elif ea[0] == "const":
                        root, base_off = f"0x{ea[1]:08X}", 0
                    else:
                        drop(rd)
                        continue
                    val[rd] = ("index", root, base_off, 1 << eb[2])
                elif ea is not None and ea[0] == "delta" and eb is None:
                    # base + unknown register: unknown index with unknown stride
                    drop(rd)
                else:
                    drop(rd)
                continue

            if mnemonic in WRITERS and ops:
                drop(norm(ops[0]))

    # ---------------- reporting ----------------
    lines: list[str] = []
    lines.append("=== GAP-STATE-01: stores that can write object offset +0x114 ===")
    lines.append("")
    lines.append(f"images scanned: {counters['images']}  "
                 f"store instructions decoded: {counters['stores']}  "
                 f"unresolved-base stores: {counters['unknown_base']}  "
                 f"folded addiu chains: {counters['chains']}  "
                 f"static-base stores: {counters['const_abs']}  "
                 f"frame stores skipped: {counters['frame']}")
    lines.append("")

    def emit(klass: str) -> None:
        rows = [h for h in hits if h["klass"] == klass]
        lines.append(f"--- {klass} ({len(rows)}) ---")
        if not rows:
            lines.append("NONE")
        for h in rows:
            value = ("0x%X" % h["value"]) if h["value"] is not None else "?"
            extra = f" chain=[{h['chain']}]" if h["chain"] else ""
            absolute = f" abs=0x{h['absolute']:08X}" if h["absolute"] is not None else ""
            lines.append(
                f"{h['image']:13s} {h['addr']} {h['instruction']:34s} "
                f"root={h['root']:18s} off=0x{h['offset']:X} size={h['size']} "
                f"value={value}{absolute}{extra} in {h['function']}")
        lines.append("")

    for klass in ("ARG-OBJ", "OBJ", "STATIC", "FRAME"):
        emit(klass)

    lines.append(f"--- INDEXED, stride reaches 0x114 ({len(indexed)}) ---")
    if not indexed:
        lines.append("NONE")
    for h in indexed:
        value = ("0x%X" % h["value"]) if h["value"] is not None else "?"
        lines.append(
            f"{h['image']:13s} {h['addr']} {h['instruction']:34s} "
            f"root={h['root']:18s} off=0x{h['offset']:X} stride={h['stride']} "
            f"first_index={h['index']} size={h['size']} value={value} "
            f"in {h['function']}")
    lines.append("")

    lines.append("=== GAME-overlay shortlist (16-bit writes, non-frame root) ===")
    shortlist = [h for h in hits
                 if h["image"] == "GAME" and h["size"] == 2 and h["klass"] != "FRAME"]
    if not shortlist:
        lines.append("NONE")
    for h in shortlist:
        value = ("0x%X" % h["value"]) if h["value"] is not None else "?"
        lines.append(f"{h['addr']} {h['instruction']:30s} root={h['root']:10s} "
                     f"off=0x{h['offset']:X} value={value} in {h['function']}")
    lines.append("")

    lines.append("=== GAME-overlay shortlist, only roots a0..a3 ===")
    argonly = [h for h in shortlist if h["root"] in ARG_ROOTS]
    if not argonly:
        lines.append("NONE")
    for h in argonly:
        value = ("0x%X" % h["value"]) if h["value"] is not None else "?"
        lines.append(f"{h['addr']} {h['instruction']:30s} root={h['root']:10s} "
                     f"off=0x{h['offset']:X} value={value} in {h['function']}")
    lines.append("")
    lines.append("=== false negatives ===")
    lines.append("pointer loaded from guest memory (only its own displacement is "
                 "known); mult/madd-built address; lwl/lwr pairs; 64-bit high-half "
                 "split; chains split by a branch; memcpy/DMA into the object")
    lines.append("")
    lines.append(ANALYST_NOTES)

    report = OUT / "trace-meter-0x114-report.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"images={counters['images']} stores={counters['stores']} "
          f"unknown_base={counters['unknown_base']} chains={counters['chains']} "
          f"static_base={counters['const_abs']} frame_skipped={counters['frame']} "
          f"arg_obj={sum(1 for h in hits if h['klass'] == 'ARG-OBJ')} "
          f"obj={sum(1 for h in hits if h['klass'] == 'OBJ')} "
          f"static_hits={sum(1 for h in hits if h['klass'] == 'STATIC')} "
          f"indexed={len(indexed)}")
    print(f"report={report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
