#!/usr/bin/env python3
"""Exhaustive static trace of the 0x51BAC0 tournament-event scratch record.

Static bytes only. Closes the limitation of `scan_event_index.py`, which only
recognised literal `lui`/`addiu`/`ori` chains whose base register happened to
still hold a tracked constant, and which cleared every register at each `jal`.

What this tool does, per shipped image (SYSTEM, MENU, GAME, MOVIE, OFFMN, ONMN,
SCUS_974.01 and NTGUI2.ELF — the two ELF images are flattened from their
executable PT_LOAD segments):

1. Decodes the whole code image as MIPS64/R5900 little-endian.
2. Propagates constants within straight-line blocks through
   `lui`, `addiu`/`daddiu`, `ori`, `addu`/`daddu` with `$zero`, `move`,
   and `sll`/`sll32`/`dsll`/`dsll32` of a tracked constant.
3. Reports every materialisation of a value in 0x51B000..0x51BC00 with the
   image, instruction address, destination register, constant, containing
   function (from `<IMAGE>/decompile-index.csv`), and how the register is used
   in the same straight-line block: store base, call argument (a0-a3), or
   neither.
4. Reports every store whose computed address lands in 0x51B000..0x51BC00, and
   every tie-break store whose base is `constant page + unknown index` (for
   example `addu $t1,$a0,$t0` with `$a0 = 0x51BA50`, the form the OFFMN
   scoreboard fill and the record readers use, which no literal scan can see).
5. Reports every `jal`/`jalr` where a0/a1 holds a window constant, with callee.
6. Reports stores to EE DMA / VIF1 / GIF / IPU register windows and flags any
   that sit near a tracked record-window constant.

Known false negatives (also printed by the tool):
- A base pointer loaded from guest memory (`lw a0, ...`) and never written by
  a literal chain is invisible to constant propagation.
- A record address built with `mult`/`madd`, `lui` + register add (non-zero),
  or a 64-bit high-half split that this decoder does not fold.
- Control-flow merges are conservative: a constant is dropped at every
  branch/jump boundary, so a value materialised in one block and used after a
  merge is reported as a materialisation but not attributed to its use.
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

TRACE_LO = 0x51B000
TRACE_HI = 0x51BC00
RECORD_LO = 0x51BAC0
RECORD_HI = 0x51BB18

DMA_WINDOWS = [
    ("DMA", 0x1000A000, 0x1000A020),
    ("VIF1", 0x1000B000, 0x1000B400),
    ("GIF", 0x1000C000, 0x1000C010),
    ("IPU", 0x1000D000, 0x1000D010),
]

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
STORE_MNEMONICS = {
    "sb", "sh", "sw", "sd", "swl", "swr", "sdl", "sdr", "swc1", "sdc1",
    "swc2", "sdc2", "sq", "sqc2",
}
CALL_MNEMONICS = {"jal", "jalr", "jalx"}
CF_OTHER = {"jr", "eret", "syscall", "break", "j"}

MEM_RE = re.compile(r"^(?P<disp>[-+]?(?:0x[0-9a-fA-F]+|\d+))?\((?P<base>[^)]+)\)$")


def flatten_elf(data: bytes) -> tuple[bytes, int]:
    """Flatten executable PT_LOAD segments into one buffer and return its vaddr."""
    if data[4] != 1 or data[5] != 1:
        raise SystemExit("unsupported ELF class/endianness (ELF32 LE required)")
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
        if p_type == 1 and p_filesz and p_flags & 1:  # PT_LOAD, executable
            segs.append((p_vaddr, data[p_offset:p_offset + p_filesz]))
    if not segs:
        raise SystemExit("no executable PT_LOAD segments in ELF")
    lo = min(vaddr for vaddr, _ in segs)
    hi = max(vaddr + len(body) for vaddr, body in segs)
    buf = bytearray(hi - lo)
    for vaddr, body in segs:
        buf[vaddr - lo:vaddr - lo + len(body)] = body
    return bytes(buf), lo


def norm(reg: str) -> str:
    return reg.strip().lstrip("$").lower()


def signed16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def parse_int(text: str) -> int | None:
    try:
        return int(text.strip(), 0)
    except ValueError:
        return None


def load_functions(image: str) -> list[tuple[int, int, str]]:
    path = OVERLAYS / image / "decompile-index.csv"
    funcs: list[tuple[int, int, str]] = []
    if not path.exists():
        return funcs
    with path.open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            try:
                addr = int(row["Address"], 0)
                size = int(row["Size"], 0)
            except (KeyError, ValueError):
                continue
            funcs.append((addr, size, row.get("Name", "")))
    funcs.sort()
    return funcs


def function_at(funcs: list[tuple[int, int, str]], addr: int) -> str:
    best = ""
    for start, size, fname in funcs:
        if start <= addr < start + max(size, 4):
            best = fname or best
            break
        if start > addr:
            break
    return best or "?"


def split_operands(insn) -> list[str]:
    return [p.strip() for p in insn.op_str.split(",")] if insn.op_str else []


def mem_operand(insn) -> tuple[int, str] | None:
    ops = split_operands(insn)
    if not ops:
        return None
    match = MEM_RE.match(ops[-1])
    if not match:
        return None
    value = parse_int(match.group("disp") or "0")
    if value is None:
        return None
    return value, norm(match.group("base"))


def delay_arg2(data: bytes, off: int, md) -> str:
    """A `jal` delay slot often sets a2 (the size) after the call encoding."""
    if off + 8 > len(data):
        return "?"
    insn = next(md.disasm(data[off + 4:off + 8], 0), None)
    if insn is None:
        return "?"
    ops = split_operands(insn)
    if len(ops) == 3 and norm(ops[0]) == "a2" and insn.mnemonic in (
            "addiu", "daddiu", "ori", "addi"):
        value = parse_int(ops[2])
        if value is not None:
            return f"0x{value & 0xFFFFFFFF:X} (delay slot)"
    if len(ops) == 2 and norm(ops[0]) == "a2" and insn.mnemonic == "lui":
        value = parse_int(ops[1])
        if value is not None:
            return f"0x{(value & 0xFFFF) << 16:X} (delay slot, high half)"
    return "?"


def main() -> int:
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)

    materialisations: list[dict] = []
    window_stores: list[dict] = []
    call_args: list[dict] = []
    dma_rows: list[dict] = []
    record_stores: list[dict] = []
    tainted_stores: list[dict] = []

    sources: list[tuple[str, Path, int, int]] = []
    for image, (binname, base) in IMAGES.items():
        sources.append((image, BIN_DIR / binname, base, 0x80))
    for image, binname in ELF_IMAGES.items():
        sources.append((image, ROOT / "Full Disassembly" / "01-iso-extraction" / binname,
                        0, 0))

    for image, path, base, start in sources:
        if not path.exists():
            print(f"missing {path}", file=sys.stderr)
            return 2
        data = path.read_bytes()
        if data[:4] == b"\x7fELF":
            data, base = flatten_elf(data)
        funcs = load_functions(image)
        regs: dict[str, int] = {}
        # `taint[reg]` = a page constant (e.g. 0x51BA0000) that an index
        # register has been added to, so `base + disp(+index)` can still be
        # range-checked even when the index itself is unknown.
        taint: dict[str, int] = {}
        block: list = []          # instructions in the current straight-line block
        block_mats: list[dict] = []  # materialisations made in this block

        def end_block(current=None) -> None:
            for mat in block_mats:
                mat["use"] = "neither"
                mat["use_detail"] = ""
                try:
                    start = block.index(mat["_insn"])
                except ValueError:
                    continue
                reg = mat["reg"]
                value = int(mat["value"])
                seen = {reg}
                rest = block[start + 1:] + ([current] if current is not None else [])
                for insn in rest:
                    ops = split_operands(insn)
                    if insn.mnemonic in STORE_MNEMONICS:
                        mem = mem_operand(insn)
                        if mem and mem[1] in seen:
                            effective = (value + mem[0]) & 0xFFFFFFFF
                            mat["use"] = "store_base"
                            mat["use_detail"] = (
                                f"0x{effective:08X} via {insn.mnemonic} "
                                f"{insn.op_str} @0x{insn.address:08X}")
                            break
                    if insn.mnemonic in ("jal", "jalx", "jalr"):
                        # Argument registers are implicit, not operands.
                        if seen & {"a0", "a1", "a2", "a3"}:
                            mat["use"] = "call_arg"
                            mat["use_detail"] = (f"{insn.mnemonic} {insn.op_str} "
                                                 f"@0x{insn.address:08X}")
                            break
                    # pointer stored into memory (indirect pointer table)
                    if insn.mnemonic in STORE_MNEMONICS and ops and norm(ops[0]) in seen:
                        mat["use"] = "stored_value"
                        mat["use_detail"] = (f"{insn.mnemonic} {insn.op_str} "
                                             f"@0x{insn.address:08X}")
                        break
                    # follow simple register copies
                    if insn.mnemonic in ("move", "addu", "daddu") and len(ops) in (2, 3):
                        if len(ops) == 2 and norm(ops[1]) in seen:
                            seen.add(norm(ops[0]))
                        elif len(ops) == 3:
                            if norm(ops[2]) == "zero" and norm(ops[1]) in seen:
                                seen.add(norm(ops[0]))
                            elif norm(ops[1]) == "zero" and norm(ops[2]) in seen:
                                seen.add(norm(ops[0]))
                        continue
                    if insn.mnemonic in WRITERS and ops and norm(ops[0]) in seen:
                        seen.discard(norm(ops[0]))
            block.clear()
            block_mats.clear()

        for off in range(start, len(data) - 3, 4):
            addr = base + off
            for insn in md.disasm(data[off:off + 4], addr):
                mnemonic = insn.mnemonic
                ops = split_operands(insn)
                fam = function_at(funcs, addr)

                # ---- stores (before any state change) ----
                if mnemonic in STORE_MNEMONICS:
                    mem = mem_operand(insn)
                    if mem:
                        disp, mbase = mem
                        if mbase in regs:
                            effective = (regs[mbase] + disp) & 0xFFFFFFFF
                            if TRACE_LO <= effective <= TRACE_HI:
                                row = {
                                    "image": image,
                                    "instruction_address": f"0x{addr:08X}",
                                    "instruction": f"{mnemonic} {insn.op_str}",
                                    "effective": effective,
                                    "function": fam,
                                    "in_record": RECORD_LO <= effective <= RECORD_HI,
                                    "base": "constant",
                                }
                                window_stores.append(row)
                                if row["in_record"]:
                                    record_stores.append(row)
                        elif any(m["reg"] == mbase and m["function"] == fam
                                 for m in materialisations):
                            window_stores.append({
                                "image": image,
                                "instruction_address": f"0x{addr:08X}",
                                "instruction": f"{mnemonic} {insn.op_str}",
                                "effective": None,
                                "function": fam,
                                "in_record": None,
                                "base": f"unknown({mbase}) disp={disp}",
                            })

                # ---- DMA register writes ----
                if mnemonic in STORE_MNEMONICS:
                    mem = mem_operand(insn)
                    if mem and mem[1] in regs:
                        effective = (regs[mem[1]] + mem[0]) & 0xFFFFFFFF
                        for name, lo, hi in DMA_WINDOWS:
                            if lo <= effective <= hi:
                                # Value written into the DMA register is the
                                # transfer RAM address; flag a record pointer.
                                src = norm(ops[0]) if ops else ""
                                src_const = regs.get(src)
                                dma_rows.append({
                                    "image": image,
                                    "window": name,
                                    "instruction_address": f"0x{addr:08X}",
                                    "instruction": f"{mnemonic} {insn.op_str}",
                                    "register": f"0x{effective:08X}",
                                    "value_reg": src,
                                    "value_const": src_const,
                                    "record_pointer": bool(src_const is not None
                                                           and RECORD_LO <= src_const <= RECORD_HI),
                                })

                # ---- calls ----
                # ---- tainted-base stores ----------------
                if mnemonic in STORE_MNEMONICS:
                    mem = mem_operand(insn)
                    if mem and mem[1] in taint:
                        approx = (taint[mem[1]] + mem[0]) & 0xFFFFFFFF
                        if TRACE_LO <= approx <= TRACE_HI:
                            tainted_stores.append({
                                "image": image,
                                "instruction_address": f"0x{addr:08X}",
                                "instruction": f"{mnemonic} {insn.op_str}",
                                "page": taint[mem[1]],
                                "approx": approx,
                                "index_zero_reaches_record": RECORD_LO <= approx <= RECORD_HI,
                                "function": fam,
                            })

                if mnemonic in CALL_MNEMONICS:
                    target = parse_int(ops[0]) if mnemonic != "jalr" and ops else None
                    for name in ("a0", "a1"):
                        value = regs.get(name)
                        if value is not None and TRACE_LO <= value <= TRACE_HI:
                            call_args.append({
                                "image": image,
                                "instruction_address": f"0x{addr:08X}",
                                "register": name,
                                "value": value,
                                "callee": (f"0x{target:08X}" if target is not None
                                           else f"{mnemonic} {insn.op_str}"),
                                "callee_name": function_at(funcs, target) if target else "?",
                                "arg2": (f"0x{regs['a2']:X}" if "a2" in regs
                                         else delay_arg2(data, off, md)),
                                "function": fam,
                            })
                    end_block(insn)
                    regs.clear()
                    # Keep `taint`: it is a page constant plus an unknown index,
                    # and a branch does not change it. Keeping it only
                    # over-approximates, which is the safe direction for the
                    # negative (a false positive is reviewed by hand).
                    continue

                # ---- other control flow ----
                if mnemonic in CF_OTHER or mnemonic.startswith("b"):
                    end_block()
                    regs.clear()
                    continue

                # ---- constant propagation, returning the written register ----
                dest = None
                if mnemonic == "lui" and len(ops) == 2:
                    imm = parse_int(ops[1])
                    if imm is not None:
                        regs[norm(ops[0])] = (imm & 0xFFFF) << 16
                        dest = norm(ops[0])
                    else:
                        regs.pop(norm(ops[0]), None)
                elif mnemonic in ("addiu", "daddiu", "addi") and len(ops) == 3:
                    imm = parse_int(ops[2])
                    rs = norm(ops[1])
                    rd = norm(ops[0])
                    if imm is not None and rs in regs:
                        regs[rd] = (regs[rs] + signed16(imm)) & 0xFFFFFFFF
                        dest = rd
                    elif imm is not None and rs in taint:
                        taint[rd] = (taint[rs] + signed16(imm)) & 0xFFFFFFFF
                        regs.pop(rd, None)
                    else:
                        regs.pop(rd, None)
                elif mnemonic == "ori" and len(ops) == 3:
                    imm = parse_int(ops[2])
                    rs = norm(ops[1])
                    if imm is not None and rs in regs:
                        regs[norm(ops[0])] = regs[rs] | (imm & 0xFFFF)
                        dest = norm(ops[0])
                    else:
                        regs.pop(norm(ops[0]), None)
                elif mnemonic in ("sll", "sll32", "dsll", "dsll32") and len(ops) == 3:
                    imm = parse_int(ops[2])
                    rs = norm(ops[1])
                    shift = (imm or 0) + (32 if "32" in mnemonic else 0)
                    if rs in regs and imm is not None:
                        regs[norm(ops[0])] = (regs[rs] << shift) & 0xFFFFFFFF
                        dest = norm(ops[0])
                    else:
                        regs.pop(norm(ops[0]), None)
                elif mnemonic in ("move", "addu", "daddu") and len(ops) in (2, 3):
                    math = mnemonic in ("addu", "daddu")
                    src = None
                    if len(ops) == 2:
                        src = norm(ops[1])
                    elif norm(ops[2]) == "zero":
                        src = norm(ops[1])
                    elif norm(ops[1]) == "zero":
                        src = norm(ops[2])
                    rd = norm(ops[0])
                    if src is not None and src in regs:
                        regs[rd] = regs[src]
                        dest = rd
                        if src in taint:
                            taint[rd] = taint[src]
                        else:
                            taint.pop(rd, None)
                        continue
                    if math:
                        others = [norm(o) for o in ops[1:]]
                        consts = [r for r in others if r in regs]
                        unknowns = [r for r in others if r not in regs]
                        if len(consts) == 1 and len(unknowns) == 1:
                            # constant page + unknown index: keep as tainted
                            taint[rd] = regs[consts[0]]
                            regs.pop(rd, None)
                            continue
                    regs.pop(rd, None)
                else:
                    if mnemonic in WRITERS and ops:
                        regs.pop(norm(ops[0]), None)

                # ---- materialisation capture ----
                if dest is not None and dest in regs:
                    value = regs[dest]
                    if TRACE_LO <= value <= TRACE_HI:
                        duplicate = any(
                            m["image"] == image and m["reg"] == dest
                            and m["value"] == value and m["function"] == fam
                            for m in materialisations)
                        if not duplicate:
                            mat = {
                                "image": image,
                                "instruction_address": f"0x{addr:08X}",
                                "instruction": f"{mnemonic} {insn.op_str}",
                                "reg": dest,
                                "value": value,
                                "function": fam,
                                "_insn": insn,
                            }
                            materialisations.append(mat)
                            block_mats.append(mat)

                block.append(insn)
        end_block()

    # ---------------- reporting ----------------
    lines: list[str] = []
    lines.append("=== record-window stores (0x51BAC0..0x51BB18) ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} "
         f"-> 0x{r['effective']:08X} in {r['function']}" for r in record_stores]
        or ["NONE"])
    lines.append("")
    lines.append("=== tainted-base stores whose constant page can reach 0x51B000..0x51BC00 ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} page=0x{r['page']:08X} "
         f"index0=0x{r['approx']:08X} record_at_index0={r['index_zero_reaches_record']} "
         f"in {r['function']}" for r in tainted_stores] or ["NONE"])
    lines.append("")
    lines.append("=== tainted-base stores that land on 0x51BAC0..0x51BACC when index == 0 ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} page=0x{r['page']:08X} "
         f"in {r['function']}" for r in tainted_stores
         if r["index_zero_reaches_record"]] or ["NONE"])
    lines.append("")
    lines.append("=== all stores into 0x51B000..0x51BC00 ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} -> "
         f"{('0x%08X' % r['effective']) if r['effective'] is not None else 'unknown-base'} "
         f"({r['base']}) in {r['function']}" for r in window_stores]
        or ["NONE"])
    lines.append("")
    lines.append("=== call sites passing a window constant in a0/a1 ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['register']}=0x{r['value']:08X} "
         f"{r['callee']} ({r['callee_name']}) a2={r['arg2']} from {r['function']}"
         for r in call_args] or ["NONE"])
    lines.append("")
    lines.append("=== materialisations of 0x51B000..0x51BC00 ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} reg={r['reg']} "
         f"value=0x{int(r['value']):08X} func={r['function']} "
         f"use={r.get('use', 'neither')} {r.get('use_detail', '')}"
         for r in materialisations] or ["NONE"])
    lines.append("")
    lines.append("=== DMA/VIF1/GIF/IPU register writes ===")
    lines.extend(
        [f"{r['image']} {r['window']} {r['instruction_address']} {r['instruction']} "
         f"reg={r['register']} value_reg={r['value_reg']} "
         f"value_const={('0x%08X' % r['value_const']) if r['value_const'] is not None else 'unknown'} "
         f"record_pointer={r['record_pointer']}"
         for r in dma_rows] or ["NONE"])
    lines.append("")
    lines.append("=== DMA writes carrying a record pointer as the transfer address ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} "
         f"value_const=0x{int(r['value_const']):08X}" for r in dma_rows if r["record_pointer"]]
        or ["NONE"])
    lines.append("")
    lines.append("=== materialisations of exactly 0x51BAC0..0x51BACC ===")
    lines.extend(
        [f"{r['image']} {r['instruction_address']} {r['instruction']} reg={r['reg']} "
         f"value=0x{int(r['value']):08X} func={r['function']} use={r.get('use')} "
         f"{r.get('use_detail', '')}" for r in materialisations
         if 0x51BAC0 <= r["value"] <= 0x51BACC] or ["NONE"])
    lines.append("")
    lines.append("=== reachability of the two record-reset functions ===")
    for image, path, base, start in sources:
        data = path.read_bytes()
        if data[:4] == b"\x7fELF":
            data, base = flatten_elf(data)
        jal_hits: list[str] = []
        for off in range(start, len(data) - 3, 4):
            pos = base + off
            insn = next(md.disasm(data[off:off + 4], pos), None)
            if insn is None or insn.mnemonic not in ("jal", "jalx"):
                continue
            target = parse_int(insn.op_str) if insn.op_str else None
            if target in (0x2E1A30, 0x36B2F0):
                jal_hits.append(f"0x{pos:08X}->0x{target:08X}")
        ptr_hits: list[str] = []
        for target in (0x2E1A30, 0x36B2F0):
            needle = target.to_bytes(4, "little")
            i = data.find(needle)
            while i != -1:
                where = base + (i - start) if i >= start else 0
                ptr_hits.append(f"0x{target:08X}@0x{where:08X}")
                i = data.find(needle, i + 1)
        lines.append(f"{image}: jal_calls={jal_hits or 'none'} "
                     f"pointer_words={ptr_hits or 'none'}")
    lines.append("")
    lines.append("=== false negatives ===")
    lines.append("pointer loaded from guest memory; mult/madd-built address; "
                 "lui+nonzero-register add; 64-bit high-half split; "
                 "constants merged across a branch are dropped at the boundary")

    report = OUT / "trace-event-record-report.txt"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"images={len(sources)} materialisations={len(materialisations)} "
          f"window_stores={len(window_stores)} record_stores={len(record_stores)} "
          f"tainted_stores={len(tainted_stores)} call_args={len(call_args)} "
          f"dma_writes={len(dma_rows)}")
    print(f"report={report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
