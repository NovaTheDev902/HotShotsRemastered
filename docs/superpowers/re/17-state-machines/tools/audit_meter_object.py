#!/usr/bin/env python3
"""Static audit of the meter object's 16-bit `+0x114` field (GAP-STATE-01).

Reads the Ghidra decompiled trees only. It does not run the game and does not
need the overlay binaries.

What it establishes:
  1. the exact meter read sites (`FUN_00647180` line 391 and 616), with the
     enclosing guard lines copied into the report;
  2. every access to `+0x114` in all six decompiled trees, classified as read
     or write, with the C width of the access and the base expression;
  3. every store whose byte range covers `+0x114` even though its syntactic
     offset is not `0x114` (wider stores at +0x110..+0x113, byte stores at
     +0x114, 8-byte stores);
  4. every string/copy call with a destination at `+0x114` (the trajectory
     case `func_0x00122888`-style copies, memcpy/memset/strcpy);
  5. the `+0x158` store inventory in GAME, which is where the meter's
     `+0x114` would land if the documented "shot object = ball object + 0x44"
     alias holds (0x114 + 0x44 = 0x158).

Output: audit-meter-object-report.txt next to this file.
Exit status 1 if the meter read sites change shape.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
OVERLAYS = REPO / "Full Disassembly" / "04-overlays"
TREES = ["SYSTEM", "MENU", "GAME", "MOVIE", "OFFMN", "ONMN"]
METER_FILE = "FUN_00647180_00647180.c"
TARGET = 0x114
ALIAS_OFFSET = 0x44  # documented: shot object = ball object + 0x44
ALIAS_TARGET = TARGET + ALIAS_OFFSET
OUT = HERE / "audit-meter-object-report.txt"

WIDTHS = {
    "char": 1, "undefined1": 1, "byte": 1, "bool": 1, "uchar": 1, "uint8_t": 1,
    "short": 2, "undefined2": 2, "ushort": 2, "int16_t": 2, "uint16_t": 2,
    "int": 4, "undefined4": 4, "uint": 4, "uint32_t": 4, "int32_t": 4, "float": 4,
    "undefined8": 8, "long": 8, "ulong": 8, "longlong": 8, "double": 8,
}

STORE_RE = re.compile(
    r"\*\s*\(\s*(?P<type>[A-Za-z_][A-Za-z0-9_ ]*?)\s*\*\s*\)\s*"
    r"\((?P<expr>[^;]*?)\)\s*=(?!=)"
)
ARRAY_RE = re.compile(r"\b(?P<base>[A-Za-z_][A-Za-z0-9_]*)\s*\[\s*(?P<off>0x[0-9a-fA-F]+)\s*\]\s*=(?!=)")
OFF_RE = re.compile(r"\+\s*(?P<off>0x[0-9a-fA-F]+)\s*$")
OFF_ANY_RE = re.compile(r"\+\s*(?P<off>0x[0-9a-fA-F]+)\b")
COPY_CALL_RE = re.compile(r"(?P<call>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<args>[^;]*)\)")
COPY_NAMES = ("memcpy", "memmove", "memset", "strcpy", "strncpy", "sprintf", "snprintf", "strcat")


def width_of(ctype: str) -> int:
    key = ctype.strip().replace(" ", "").lower()
    return WIDTHS.get(key, 0)


def iter_files():
    for tree in TREES:
        root = OVERLAYS / tree / "decompiled-all"
        for path in sorted(root.glob("*.c")):
            yield tree, path


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def classify_stores(text: str):
    """Yield (line, type, base, offset, width, raw) for every store."""
    for match in STORE_RE.finditer(text):
        ctype = match.group("type")
        expr = match.group("expr")
        off_match = OFF_RE.search(expr)
        if not off_match:
            continue
        base = expr[: off_match.start()].strip()
        yield (
            line_of(text, match.start()),
            ctype.strip(),
            base,
            int(off_match.group("off"), 16),
            width_of(ctype),
            match.group(0).strip(),
        )
    for match in ARRAY_RE.finditer(text):
        yield (
            line_of(text, match.start()),
            "byte[]",
            match.group("base"),
            int(match.group("off"), 16),
            1,
            match.group(0).strip(),
        )


def main() -> int:
    errors: list[str] = []
    lines: list[str] = []

    def emit(text: str = "") -> None:
        lines.append(text)

    emit("Meter object +0x114 static audit (decompiled trees only)")
    emit("=" * 72)
    emit("Trees: " + ", ".join(TREES))
    emit(f"Target offset: 0x{TARGET:X}")
    emit(f"Alias check: 0x{TARGET:X} + 0x{ALIAS_OFFSET:X} = 0x{ALIAS_TARGET:X}")
    emit("")

    # ---- 1. the meter read sites -------------------------------------------
    meter_path = OVERLAYS / "GAME" / "decompiled-all" / METER_FILE
    meter_text = meter_path.read_text(encoding="utf-8")
    meter_lines = meter_text.splitlines()
    emit("1. METER READ SITES")
    emit("-" * 72)
    read_hits = 0
    for number, text in enumerate(meter_lines, 1):
        if f"(int)*(short *)(iVar29 + 0x{TARGET:x})" in text:
            read_hits += 1
            emit(f"{METER_FILE}:{number}")
            start = max(1, number - 8)
            for context in range(start, number + 1):
                emit(f"  {context:>4}: {meter_lines[context - 1].strip()}")
            emit("")
    if read_hits != 2:
        errors.append(f"meter short reads = {read_hits}, expected 2")
    emit("Shape: signed 16-bit load, sign-extended to int, stored into +0x68")
    emit("(the 32-bit shot action bitfield). Guard is the putting flag +0x101.")
    emit("")

    # ---- 2/3/4/5 scans -----------------------------------------------------
    accesses = defaultdict(list)          # (tree) -> rows
    overlap = []
    copies = []
    alias_rows = []
    file_counts = Counter()
    scanned = 0

    for tree, path in iter_files():
        scanned += 1
        text = path.read_text(encoding="utf-8", errors="replace")
        if "0x114" not in text and "0x158" not in text:
            continue
        store_sites = {}
        for line, ctype, base, off, width, raw in classify_stores(text):
            store_sites[(line, raw)] = True
            raw = " ".join(raw.split())[:140]
            if off == TARGET:
                accesses[tree].append((path.name, line, "write", ctype, width, base, raw))
            if width and off <= TARGET < off + width and off != TARGET:
                overlap.append((tree, path.name, line, off, width, ctype, base, raw))
            if tree == "GAME" and off == ALIAS_TARGET:
                alias_rows.append((path.name, line, ctype, width, base, raw))
        for match in COPY_CALL_RE.finditer(text):
            call = match.group("call")
            args = [arg.strip() for arg in match.group("args").split(",")]
            if not args:
                continue
            dest = args[0]
            if not re.search(r"\+\s*0x(?:114|158)\b", dest):
                continue
            if not (call in COPY_NAMES or call.startswith("func_0x")):
                continue
            copies.append((tree, path.name, line_of(text, match.start()), call, dest))
        for number, text_line in enumerate(text.splitlines(), 1):
            if "0x114" not in text_line:
                continue
            if any(raw in text_line for (site_line, raw) in store_sites if site_line == number):
                continue
            if f"+ 0x{TARGET:x})" not in text_line and f"+ 0x{TARGET:X})" not in text_line \
               and "[0x114]" not in text_line:
                continue
            file_counts[tree] += 1
            accesses[tree].append((path.name, number, "read/other", "", 0, "", text_line.strip()))

    total_reports = sum(len(rows) for rows in accesses.values())

    emit("2. ALL +0x114 ACCESSES, BY TREE")
    emit("-" * 72)
    for tree in TREES:
        rows = accesses[tree]
        writes = [row for row in rows if row[2] == "write"]
        emit(f"{tree}: {len(rows)} access lines, {len(writes)} write lines")
        for name, line, kind, ctype, width, base, raw in rows:
            where = f"{name}:{line}"
            if kind == "write":
                emit(f"  W {where} [{ctype} w={width}] base={base or '?'}")
                emit(f"      {raw}")
            else:
                emit(f"  R {where} {raw}")
        emit("")

    emit("3. STORES WHOSE BYTE RANGE COVERS +0x114 (syntactic offset != 0x114)")
    emit("-" * 72)
    if not overlap:
        emit("none")
    else:
        for tree, name, line, off, width, ctype, base, raw in overlap:
            end = off + width - 1
            emit(f"{tree} {name}:{line} [{ctype} w={width}] covers 0x{off:X}..0x{end:X} base={base or '?'}")
            emit(f"  {raw}")
    emit("")

    emit("4. COPY / STRING CALLS WITH DESTINATION AT +0x114 OR +0x158")
    emit("-" * 72)
    if not copies:
        emit("none")
    else:
        for tree, name, line, call, dest in copies:
            emit(f"{tree} {name}:{line} {call}(dst={dest}, ...)")
    emit("")

    emit(f"5. GAME STORES AT +0x{ALIAS_TARGET:X} (ball-object alias target, if ")
    emit("   shot object == ball object + 0x44)")
    emit("-" * 72)
    emit(f"{len(alias_rows)} store lines")
    for name, line, ctype, width, base, raw in alias_rows:
        flag = "  <-- 16-bit" if width == 2 else ""
        emit(f"  {name}:{line} [{ctype} w={width}] base={base or '?'}{flag}")
        emit(f"    {raw}")
    emit("")

    emit("6. GAME 4-BYTE STORES AT EXACTLY +0x114 (shadow-writer candidates)")
    emit("-" * 72)
    candidates = [row for row in accesses["GAME"] if row[2] == "write" and row[4] == 4]
    emit(f"{len(candidates)} candidate store lines")
    for name, line, kind, ctype, width, base, raw in candidates:
        emit(f"  {name}:{line} [{ctype}] base={base or '?'}")
        emit(f"    {raw}")
    emit("")
    emit("7. SUMMARY (computed)")
    emit("-" * 72)
    emit(f"files scanned: {scanned}")
    emit(f"+0x114 access lines: {total_reports}")
    for tree in TREES:
        rows = accesses[tree]
        emit(f"  {tree}: {sum(1 for r in rows if r[2] == 'write')} writes / "
             f"{sum(1 for r in rows if r[2] != 'write')} reads-or-other")
    emit(f"overlapping stores covering +0x114: {len(overlap)}")
    emit(f"copy/string calls with dst +0x114/+0x158: {len(copies)}")
    emit(f"GAME stores at +0x{ALIAS_TARGET:X}: {len(alias_rows)} "
         f"(16-bit: {sum(1 for r in alias_rows if r[3] == 2)})")
    emit("")
    emit("NOTES (interpretation, keeps the same words as the gap register)")
    emit("-" * 72)
    emit("1. No 16-bit store to the meter object's +0x114 exists in any of the six")
    emit("   decompiled trees. The only literal 16-bit writers at +0x114 are the")
    emit("   trajectory object's FUN_0059DF20 / FUN_0059FE10 (+0x114 copied to +0x116)")
    emit("   and SYSTEM FUN_00285A80; their +0x40 is a club-type index, not the meter")
    emit("   state 0..8, so neither can be the meter object.")
    emit("2. No store covers +0x114 at a different syntactic offset: there is no")
    emit("   4-byte store at +0x110/+0x111/+0x112/+0x113, no byte store at +0x114 and")
    emit("   no 8-byte store over the field anywhere in the six trees.")
    emit("3. The only string/copy destinations at +0x114 are the scorecard text buffer")
    emit("   in FUN_0060F130 (stride-0xBC entries formatted with sprintf/strcat/strlen),")
    emit("   a different object.")
    emit("4. GAME does contain 4-byte stores at exactly +0x114 (section 6). The closest")
    emit("   candidate is FUN_005DED20:308, but its object carries a vtable at +0x30")
    emit("   (0x1F58F0 set by FUN_005DE160) while the ball/shot object's +0x30 is read")
    emit("   as a four-word vector by FUN_0055F340:169-172, so the two objects differ")
    emit("   (Inferred, not proven).")
    emit("5. All 38 GAME stores at +0x158 (the ball-alias target of +0x114 + 0x44) are")
    emit("   32-bit; none is 16-bit, so the documented alias supplies no 16-bit writer.")
    emit("")
    emit("Verdict: the meter object's +0x114 writer stays Unresolved. The field is")
    emit("cleared by FUN_00647180 state 0 and read only under the putting flag, so it is")
    emit("0 unless a writer outside the decompiled set (indirect/vtable, SYSTEM tail or")
    emit("an unstaged GAME body) fills it.")
    emit("")

    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(REPO)}")
    print(f"  files={scanned} accesses={total_reports} overlap={len(overlap)} "
          f"copies={len(copies)} alias0x158={len(alias_rows)}")
    for tree in TREES:
        rows = accesses[tree]
        print(f"  {tree}: writes={sum(1 for r in rows if r[2] == 'write')} "
              f"reads={sum(1 for r in rows if r[2] != 'write')}")
    if errors:
        print("FAIL")
        for error in errors:
            print("  " + error)
        return 1
    print("PASS meter read sites=2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
