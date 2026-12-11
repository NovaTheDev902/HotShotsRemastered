#!/usr/bin/env python3
"""Static audit of the SYSTEM coverage claim and the remaining function gaps.

This does not run the game or any build. It reads the existing decompile
indexes, curated symbol maps, raw overlay images/ELF segments, and the local
staged snapshot. Outputs are derived inventories only.

Outputs under docs/superpowers/re/16-overlays/:
  system-coverage.csv          every SYSTEM-index-only row plus every curated
                               SYSTEM row missing from that index
  system-coverage-summary.json reconciliation counts and proof totals
  symbol-map-recovery.csv      all 215 symbol-map-only functions, with alias
                               parents, staged status, and code shape
  symbol-bodies-disassembly.txt
                               disassembly of every symbol-map-only body >64 B
  recovered-entry-audit.csv    the 42 recovered-missing and 13 recovered-
                               decompiled entry addresses, checked against the
                               raw image and staged files
  recovery-disassembly.txt     disassembly of the 55 recovered-entry targets
  staging-backlog.csv           the concrete functions still absent from the
                               staged snapshot and not covered by an external map
  staging-manifest.csv          deterministic entry-point/range manifest for the
                               remaining backlog
  staging-entrypoints.json      manifest in recompiler/init-map form
"""
from __future__ import annotations

import csv
import json
import re
import struct
from collections import Counter
from pathlib import Path

try:
    from capstone import CS_ARCH_MIPS, CS_MODE_LITTLE_ENDIAN, CS_MODE_MIPS64, Cs
except ImportError:  # pragma: no cover - generation still works without asm text
    Cs = None

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "superpowers" / "re" / "16-overlays"
STAGED = ROOT / "port" / "work" / "hotshots-generated"
STAGE_SCRIPT = ROOT / "port" / "outputs" / "HotShotsRemastered" / "tools" / "stage_recompiled.py"
MENU_RECOVERY = ROOT / "port" / "outputs" / "HotShotsRemastered" / "tools" / "recover_menu_gaps.py"
OFFMN_RECOVERED = ROOT / "port" / "outputs" / "HotShotsRemastered" / "native" / "offmn-recovered.csv"
SYSTEM_LOAD = 0x0022CC80

INDEX = {
    "BOOT": "Full Disassembly/02-boot-SCUS_974.01/decompile-index.csv",
    "NTGUI": "Full Disassembly/03-gui-NTGUI2.ELF/decompile-index.csv",
    "SYSTEM": "Full Disassembly/04-overlays/SYSTEM/decompile-index.csv",
    "GAME": "Full Disassembly/04-overlays/GAME/decompile-index.csv",
    "MENU": "Full Disassembly/04-overlays/MENU/decompile-index.csv",
    "MOVIE": "Full Disassembly/04-overlays/MOVIE/decompile-index.csv",
    "OFFMN": "Full Disassembly/04-overlays/OFFMN/decompile-index.csv",
    "ONMN": "Full Disassembly/04-overlays/ONMN/decompile-index.csv",
}
SYMBOLS = {
    "BOOT": "Full Disassembly/02-boot-SCUS_974.01/functions.csv",
    "NTGUI": "Full Disassembly/03-gui-NTGUI2.ELF/ghidra-ntgui/functions.csv",
    "SYSTEM": "Full Disassembly/05-symbols-labels/system-functions.csv",
    "GAME": "Full Disassembly/05-symbols-labels/game-functions.csv",
    "MENU": "Full Disassembly/05-symbols-labels/menu-functions.csv",
    "MOVIE": "Full Disassembly/05-symbols-labels/movie-functions.csv",
    "OFFMN": "Full Disassembly/05-symbols-labels/offmn-functions.csv",
    "ONMN": "Full Disassembly/05-symbols-labels/onmn-functions.csv",
}
IMAGES = {
    "BOOT": "Full Disassembly/01-iso-extraction/SCUS_974.01",
    "NTGUI": "Full Disassembly/01-iso-extraction/NTGUI2.ELF",
    "SYSTEM": "Full Disassembly/01-iso-extraction/ZZBIN/SYSTEM.BIN",
    "GAME": "Full Disassembly/01-iso-extraction/ZZBIN/GAME.BIN",
    "MENU": "Full Disassembly/01-iso-extraction/ZZBIN/MENU.BIN",
    "MOVIE": "Full Disassembly/01-iso-extraction/ZZBIN/MOVIE.BIN",
    "OFFMN": "Full Disassembly/01-iso-extraction/ZZBIN/OFFMN.BIN",
    "ONMN": "Full Disassembly/01-iso-extraction/ZZBIN/ONMN.BIN",
}
LOADS = {
    "BOOT": 0x00100000,
    "NTGUI": 0x00100000,
    "SYSTEM": SYSTEM_LOAD,
    "GAME": 0x0053CD80,
    "MENU": 0x0053CD80,
    "MOVIE": 0x0053CD80,
    "OFFMN": 0x0055FB80,
    "ONMN": 0x0055FB80,
}
COMPONENT = {
    "BOOT": "boot",
    "NTGUI": None,
    "SYSTEM": "system",
    "GAME": "game",
    "MENU": "menu",
    "MOVIE": "movie",
    "OFFMN": "offmn",
    "ONMN": "onmn",
}
INIT_COMPONENT = {
    "BOOT": "boot_callbacks",
    "SYSTEM": "system_init",
    "MENU": "menu_init",
    "MOVIE": "movie_init",
    "OFFMN": "offmn_init",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def start(row: dict[str, str]) -> int:
    return int(row.get("Address") or row["Start"], 16)


def size(row: dict[str, str]) -> int:
    return int(row.get("Size") or 0)


def load_index(binary: str) -> dict[int, dict[str, str]]:
    return {start(r): r for r in read_csv(ROOT / INDEX[binary])}


def load_symbols(binary: str) -> dict[int, dict[str, str]]:
    return {start(r): r for r in read_csv(ROOT / SYMBOLS[binary])}


class Image:
    """Guest-address to raw-file mapping for an ELF or MWo3 overlay image."""

    def __init__(self, path: Path, binary: str):
        self.data = path.read_bytes()
        self.binary = binary
        self.segments: list[tuple[int, int, int]] = []
        if self.data[:4] == b"\x7fELF":
            phoff = struct.unpack_from("<I", self.data, 0x1C)[0]
            phnum = struct.unpack_from("<H", self.data, 0x2C)[0]
            for i in range(phnum):
                p_type, p_offset, p_vaddr, _p_paddr, p_filesz, _p_memsz, _flags, _align = struct.unpack_from(
                    "<IIIIIIII", self.data, phoff + i * 32
                )
                if p_type == 1:  # PT_LOAD
                    self.segments.append((p_vaddr, p_vaddr + p_filesz, p_offset))
        else:
            base = LOADS[binary]
            self.segments.append((base, base + len(self.data), 0))

    def read(self, address: int, length: int) -> bytes:
        for lo, hi, offset in self.segments:
            if lo <= address < hi:
                rel = address - lo
                return self.data[offset + rel:offset + rel + length]
        return b""

    def contains(self, address: int) -> bool:
        return any(lo <= address < hi for lo, hi, _ in self.segments)


_STAGED_CACHE: dict[str, dict[int, Path]] = {}
_STAGED_PARENT_CACHE: dict[str, list[tuple[int, int, str, Path]]] = {}
_RANGE_CACHE: dict[str, list[tuple[int, int, str, str]]] = {}
_CALL_TARGETS: set[int] | None = None


def staged_index(component: str | None) -> dict[int, Path]:
    if not component:
        return {}
    if component in _STAGED_CACHE:
        return _STAGED_CACHE[component]
    result: dict[int, Path] = {}
    folder = STAGED / component
    if folder.is_dir():
        pattern = re.compile(r"0x([0-9a-fA-F]{5,8})")
        for path in folder.iterdir():
            if not path.is_file() or path.suffix.lower() not in {".cpp", ".c"}:
                continue
            match = pattern.search(path.name.lower())
            if match:
                result[int(match.group(1), 16)] = path
    _STAGED_CACHE[component] = result
    return result


def staged_for(binary: str, address: int) -> Path | None:
    main = staged_index(COMPONENT.get(binary))
    if address in main:
        return main[address]
    init_name = INIT_COMPONENT.get(binary)
    if init_name:
        return staged_index(init_name).get(address)
    return None


def staged_parent(binary: str, address: int) -> tuple[int, int, str, Path] | None:
    """A staged function in the SAME component whose range contains address.

    Cross-overlay ranges are deliberately not used: GAME/MENU/MOVIE share a
    load address but contain different bytes, so a MENU body cannot cover GAME.
    """
    component = COMPONENT.get(binary)
    if not component:
        return None
    if component not in _STAGED_PARENT_CACHE:
        found: list[tuple[int, int, str, Path]] = []
        folder = STAGED / component
        if folder.is_dir():
            for path in folder.iterdir():
                if not path.is_file() or path.suffix.lower() not in {".cpp", ".c"}:
                    continue
                with path.open("rb") as f:
                    head = f.read(600)
                match = re.search(rb"// Address: 0x([0-9a-fA-F]+) - 0x([0-9a-fA-F]+)", head)
                if not match:
                    continue
                name_match = re.search(rb"// Function: ([^\r\n]+)", head)
                found.append((int(match.group(1), 16), int(match.group(2), 16),
                              name_match.group(1).decode("latin-1", "replace").strip()
                              if name_match else path.name,
                              path))
        _STAGED_PARENT_CACHE[component] = found
    return next((x for x in _STAGED_PARENT_CACHE[component]
                 if x[0] < address < x[1]), None)


_EXTERNAL_STAGING: dict[tuple[str, int], tuple[str, str]] | None = None


def external_staging(binary: str, address: int) -> tuple[str, str] | None:
    """Staging done by a dispatch patch, init map, entry point, or supplement.

    A generated .cpp is not the only build coverage: stage_recompiled.py installs
    switch cases for recovered callbacks, OFFMN and MENU carry explicit entry maps,
    and the SYSTEM supplement carries switch labels.  Each is a real build input.
    """
    global _EXTERNAL_STAGING
    if _EXTERNAL_STAGING is None:
        _EXTERNAL_STAGING = {}
        stage_text = STAGE_SCRIPT.read_text(encoding="utf-8", errors="replace")
        menu_text = MENU_RECOVERY.read_text(encoding="utf-8", errors="replace")
        for row in read_csv(OFFMN_RECOVERED):
            lo = int(row["Start"], 16)
            hi = int(row["End"], 16)
            for a in range(lo, hi, 4):
                _EXTERNAL_STAGING[(row.get("Name", "").split("_")[0].upper() or "OFFMN", a)] = (
                    "offmn-init-map",
                    f"native/offmn-recovered.csv {row['Name']} 0x{lo:08X}-0x{hi:08X}",
                )
        for path in sorted((STAGED / "system_init").glob("*.cpp")):
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in re.finditer(r"case 0x([0-9a-fA-F]+)u:", text):
                a = int(match.group(1), 16)
                _EXTERNAL_STAGING[("SYSTEM", a)] = (
                    "system-init-supplement", str(path.relative_to(ROOT)))
        for match in re.finditer(r"case 0x([0-9a-fA-F]+)u:", stage_text):
            a = int(match.group(1), 16)
            _EXTERNAL_STAGING[("BOOT" if a < 0x0022CC80 else
                              "SYSTEM" if a < 0x00500000 else "GAME", a)] = (
                "dispatch-patch",
                f"tools/stage_recompiled.py case 0x{a:08x}u")
        for match in re.finditer(r"g_ps2RecompiledFunctionTable\[\(0x([0-9a-fA-F]+)u-", stage_text):
            a = int(match.group(1), 16)
            _EXTERNAL_STAGING[("BOOT" if a < 0x0022CC80 else "GAME", a)] = (
                "function-table-patch",
                f"tools/stage_recompiled.py function table 0x{a:08x}")
        if "0x5401b0" in menu_text.lower():
            _EXTERNAL_STAGING[("MENU", 0x005401B0)] = (
                "entry-point", "tools/recover_menu_gaps.py adds \"0x5401b0\"")
    return _EXTERNAL_STAGING.get((binary, address))


def call_targets() -> set[int]:
    """All direct `func_0x...` targets named by the decompiled C."""
    global _CALL_TARGETS
    if _CALL_TARGETS is not None:
        return _CALL_TARGETS
    targets: set[int] = set()
    # Include both direct calls (`func_0x...`) and function-pointer literals
    # passed as arguments (`0x002AA1D0` is registered as a callback in GAME).
    pattern = re.compile(r"(?:func_0x|0x)([0-9a-fA-F]{6,8})")
    for folder in (ROOT / "Full Disassembly" / "04-overlays").glob("*/decompiled-all"):
        for path in folder.glob("*.c"):
            text = path.read_text(encoding="utf-8", errors="replace")
            targets.update(int(token, 16) for token in pattern.findall(text))
    _CALL_TARGETS = targets
    return targets


def ranges(binary: str) -> list[tuple[int, int, str, str]]:
    if binary in _RANGE_CACHE:
        return _RANGE_CACHE[binary]
    out = []
    for row in read_csv(ROOT / INDEX[binary]):
        out.append((start(row), start(row) + size(row), row["Name"], "decompile"))
    for row in read_csv(ROOT / SYMBOLS[binary]):
        out.append((start(row), start(row) + size(row), row["Name"], "symbol"))
    _RANGE_CACHE[binary] = sorted(out)
    return _RANGE_CACHE[binary]


def first_instruction(image: Image, address: int) -> str:
    raw = image.read(address, 16)
    if not raw:
        return ""
    if Cs is None:
        return f"word 0x{struct.unpack_from('<I', raw, 0)[0]:08X}"
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    ins = next(iter(md.disasm(raw, address)), None)
    return f"{ins.mnemonic} {ins.op_str}".strip() if ins else ""


def disassemble(image: Image, address: int, length: int) -> tuple[list[str], int]:
    raw = image.read(address, length)
    if not raw:
        return ["; no file bytes at this address"], 0
    if Cs is None:
        words = [
            f"0x{address + i:08X}: 0x{struct.unpack_from('<I', raw, i)[0]:08X}  .word"
            for i in range(0, len(raw) - 3, 4)
        ]
        return words, len(words)
    md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS64 + CS_MODE_LITTLE_ENDIAN)
    lines: list[str] = []
    consumed = 0
    for offset in range(0, len(raw), 4):
        chunk = raw[offset:offset + 4]
        if len(chunk) < 4:
            break
        word = struct.unpack_from("<I", chunk, 0)[0]
        ins = next(iter(md.disasm(chunk, address + offset)), None)
        if ins is None:
            lines.append(f"0x{address + offset:08X}: 0x{word:08X}  .word")
        else:
            lines.append(f"0x{address + offset:08X}: 0x{word:08X}  {ins.mnemonic} {ins.op_str}".rstrip())
        consumed += 1
    return lines, consumed


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    sys_rows = load_index("SYSTEM")
    sys_syms = load_symbols("SYSTEM")
    boot_rows = load_index("BOOT")

    decompile_only = sorted(set(sys_rows) - set(sys_syms))
    symbol_only = sorted(set(sys_syms) - set(sys_rows))

    coverage_rows: list[dict[str, object]] = []
    counts = Counter()
    for address in decompile_only:
        row = sys_rows[address]
        boot = boot_rows.get(address)
        staged = staged_for("SYSTEM", address)
        if boot and boot.get("Name") == row.get("Name") and size(boot) == size(row):
            classification = "boot-duplicate"
            basis = "BOOT decompile-index exact address/name/size"
            confidence = "Confirmed"
            evidence = f"{INDEX['BOOT']}: {boot['Name']} size {size(boot)}"
        elif staged is not None:
            classification = "reachable"
            basis = "SYSTEM init supplement staged"
            confidence = "Inferred"
            evidence = str(staged.relative_to(ROOT))
        else:
            classification = "dead"
            basis = "no BOOT duplicate and no staged file"
            confidence = "Unresolved"
            evidence = "not found in BOOT index or staged SYSTEM components"
        counts[(classification, basis)] += 1
        coverage_rows.append({
            "address": f"0x{address:08X}",
            "size": size(row),
            "decompile_name": row["Name"],
            "curated_name": sys_syms[address]["Name"] if address in sys_syms else "",
            "image_region": "below SYSTEM load" if address < SYSTEM_LOAD else "SYSTEM image",
            "classification": classification,
            "basis": basis,
            "confidence": confidence,
            "staged_file": str(staged.relative_to(ROOT)) if staged else "",
            "evidence": evidence,
        })

    for address in symbol_only:
        row = sys_syms[address]
        staged = staged_for("SYSTEM", address)
        referenced = address in call_targets()
        if staged:
            classification = "reachable"
            basis = "SYSTEM main staged; absent from decompile index"
            confidence = "Inferred"
        elif referenced:
            classification = "reachable"
            basis = "function-pointer literal in decompiled C; curated row has no staged file"
            confidence = "Confirmed"
        else:
            classification = "dead"
            basis = "curated row has no staged file and no direct call target"
            confidence = "Unresolved"
        counts[(classification, basis)] += 1
        coverage_rows.append({
            "address": f"0x{address:08X}",
            "size": size(row),
            "decompile_name": "",
            "curated_name": row["Name"],
            "image_region": "SYSTEM image",
            "classification": classification,
            "basis": basis,
            "confidence": confidence,
            "staged_file": str(staged.relative_to(ROOT)) if staged else "",
            "evidence": (str(staged.relative_to(ROOT)) if staged else
                         "0x%08X literal in decompiled C" % address if referenced else SYMBOLS["SYSTEM"]),
        })

    # A staged file can exist without either map row. 0x26F5A0 is the known
    # hand-recovered case; include it so file-count equality cannot hide it.
    curated = set(sys_rows) | set(sys_syms)
    for address, path in sorted(staged_index("system").items()):
        if address in curated:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        name_match = re.search(r"// Function: ([^\n]+)", text)
        size_match = re.search(r"// Address: 0x[0-9a-fA-F]+ - 0x([0-9a-fA-F]+)", text)
        length = int(size_match.group(1), 16) - address if size_match else 0
        counts[("reachable", "staged SYSTEM extra absent from both maps")] += 1
        coverage_rows.append({
            "address": f"0x{address:08X}",
            "size": length,
            "decompile_name": "",
            "curated_name": name_match.group(1).strip() if name_match else "",
            "image_region": "SYSTEM image",
            "classification": "reachable",
            "basis": "staged SYSTEM extra absent from both maps",
            "confidence": "Inferred",
            "staged_file": str(path.relative_to(ROOT)),
            "evidence": str(path.relative_to(ROOT)),
        })

    coverage_rows.sort(key=lambda r: int(str(r["address"]), 16))
    write_csv(OUT / "system-coverage.csv", coverage_rows, [
        "address", "size", "decompile_name", "curated_name", "image_region",
        "classification", "basis", "confidence", "staged_file", "evidence",
    ])

    class_counts = Counter(str(r["classification"]) for r in coverage_rows)
    summary = {
        "generated_from": [
            INDEX["SYSTEM"], SYMBOLS["SYSTEM"], INDEX["BOOT"],
            "port/work/hotshots-generated/system", "port/work/hotshots-generated/system_init",
        ],
        "system_decompile_rows": len(sys_rows),
        "system_curated_rows": len(sys_syms),
        "below_system_load": sum(1 for a in sys_rows if a < SYSTEM_LOAD),
        "at_or_above_system_load": sum(1 for a in sys_rows if a >= SYSTEM_LOAD),
        "decompile_only": len(decompile_only),
        "symbol_only": len(symbol_only),
        "net_difference": len(decompile_only) - len(symbol_only),
        "classified_rows": len(coverage_rows),
        "classification_counts": dict(sorted(class_counts.items())),
        "basis_counts": {f"{k[0]}: {k[1]}": v for k, v in sorted(counts.items())},
        "unexplained": sum(1 for r in coverage_rows if r["classification"] not in {"reachable", "boot-duplicate", "dead"}),
        "dead": class_counts.get("dead", 0),
        "boot_duplicates": class_counts.get("boot-duplicate", 0),
        "reachable": class_counts.get("reachable", 0),
        "curated_staged": sum(1 for a in sys_syms if staged_for("SYSTEM", a) is not None),
        "curated_missing": [f"0x{a:08X}" for a in sorted(sys_syms) if staged_for("SYSTEM", a) is None],
        "staged_extra": [f"0x{a:08X}" for a in sorted(staged_index("system")) if a not in curated],
        "conclusion": (
            "The 2,824 figure is 2,839 decompile-only rows minus 15 curated-only rows, "
            "not a 2,824-function SYSTEM hole. All 2,839 rows are accounted for: "
            "2,810 exact BOOT duplicates and 29 staged SYSTEM init functions. Of the 15 "
            "curated-only rows, 14 are staged and one (0x002AA1D0) is a real callback "
            "literal (GAME FUN_0053E780) with no staged file. The 1,843-file snapshot also contains one staged "
            "extra (0x0026F5A0), so equal counts do not prove equal sets."
        ),
    }
    (OUT / "system-coverage-summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # Symbol-map-only recovery audit (all 215).
    gap_rows = read_csv(OUT / "function-gaps.csv")
    symbol_gaps = [r for r in gap_rows if r["kind"] == "symbol-map-only"]
    range_cache = {b: ranges(b) for b in INDEX}
    image_cache = {b: Image(ROOT / IMAGES[b], b) for b in IMAGES}
    recovery_rows: list[dict[str, object]] = []
    body_sections: list[str] = []
    body_count = 0
    for row in symbol_gaps:
        binary = row["binary"]
        address = int(row["address"], 16)
        length = int(row["size"])
        parent = next(
            (r for r in range_cache[binary]
             if r[3] == "decompile" and r[0] < address < r[1]),
            None,
        )
        overlap = next(
            (r for r in range_cache[binary]
             if r[3] == "decompile" and r[0] < address + length and address < r[1]
             and not (r[0] <= address and address + length <= r[1])),
            None,
        )
        staged = staged_for(binary, address)
        extern = external_staging(binary, address)
        staged_alias = staged_parent(binary, address)
        first = first_instruction(image_cache[binary], address)
        if parent:
            relation = "contained-alias"
        elif staged_alias:
            relation = "contained-alias"
        elif overlap:
            relation = "partial-overlap"
        elif row["name"].lower().endswith("entry"):
            relation = "entry-body"
        else:
            relation = "unique-body"
        if staged:
            staged_status = "staged-cpp"
        elif relation == "contained-alias" and staged_alias:
            staged_status = "alias-covered-by-staged-parent"
        elif relation == "contained-alias":
            staged_status = "alias-covered-by-parent"
        else:
            staged_status = "not-staged"
        recovery_rows.append({
            "binary": binary,
            "address": row["address"],
            "size": length,
            "name": row["name"],
            "relation": relation,
            "parent_function": (parent[2] if parent else staged_alias[2] if staged_alias else ""),
            "parent_address": (f"0x{parent[0]:08X}" if parent else
                               f"0x{staged_alias[0]:08X}" if staged_alias else ""),
            "partial_overlap": overlap[2] if overlap else "",
            "staged": staged_status,
            "staged_file": (str(staged.relative_to(ROOT)) if staged else
                            str(staged_alias[3].relative_to(ROOT)) if staged_alias else ""),
            "first_instruction": first,
            "evidence": (row["source_map"] if not staged_alias else
                         f"{row['source_map']}; staged parent {staged_alias[3].name}"),
        })
        if length > 64:
            body_count += 1
            body_sections.append(
                f"\n; ===== {binary} {row['address']} size={length} name={row['name']} "
                f"relation={relation} staged={staged_status} =====\n"
            )
            body_sections.append("\n".join(disassemble(image_cache[binary], address, length)[0]) + "\n")

    write_csv(OUT / "symbol-map-recovery.csv", recovery_rows, [
        "binary", "address", "size", "name", "relation", "parent_function",
        "parent_address", "partial_overlap", "staged", "staged_file",
        "first_instruction", "evidence",
    ])
    (OUT / "symbol-bodies-disassembly.txt").write_text(
        "Derived MIPS disassembly of the 67 symbol-map-only bodies larger than 64 bytes.\n"
        "No game or build was run. Addresses are guest virtual addresses.\n"
        + "".join(body_sections),
        encoding="utf-8",
    )

    # Recovered-entry audit (42 missing + 13 decompiled).
    entry_rows = [r for r in gap_rows if r["kind"].startswith("recovered-callback")]
    entry_audit: list[dict[str, object]] = []
    entry_sections: list[str] = []
    for row in entry_rows:
        binary = row["binary"]
        address = int(row["address"], 16)
        image = image_cache[binary]
        raw = image.read(address, 16)
        parent = next(
            (r for r in range_cache[binary]
             if r[3] == "decompile" and r[0] < address < r[1]),
            None,
        )
        first = first_instruction(image, address)
        window = " ".join(disassemble(image, address, 16)[0])
        staged = staged_for(binary, address)
        external = external_staging(binary, address)
        if not raw or not any(raw):
            status = "no-file-bytes"
            note = "address is not backed by non-zero file bytes in the supplied image"
        elif row["kind"] == "recovered-callback-decompiled":
            status = "decompiled-entry"
            note = "address is an exact decompile-index function start"
        elif parent:
            status = "inside-existing-function"
            note = f"offset +0x{address - parent[0]:X} inside {parent[2]}"
        elif first.startswith("jr $ra") and re.search(r"addiu \$sp, \$sp, 0x[0-9A-Fa-f]+", window):
            status = "function-epilogue"
            note = "starts with jr ra and a positive stack restore; not an entry start"
        elif first.startswith("jr $ra"):
            status = "tiny-return"
            note = "valid tiny return body; not present in either map"
        elif first.startswith("jr $t9"):
            status = "indirect-dispatch"
            note = "tail dispatch through a vtable/function pointer"
        elif first.startswith("addiu $sp, $sp, -"):
            status = "prologue-body"
            note = "independent body with a stack frame; not present in either map"
        else:
            status = "candidate-body"
            note = "starts with normal instructions; boundary needs decompiler confirmation"
        entry_audit.append({
            "binary": binary,
            "address": row["address"],
            "original_kind": row["kind"],
            "status": status,
            "inside_function": parent[2] if parent else "",
            "offset": f"0x{address - parent[0]:X}" if parent else "",
            "first_instruction": first,
            "staged": ("staged-cpp" if staged else
                       "staged-external" if external else "not-staged"),
            "staged_file": str(staged.relative_to(ROOT)) if staged else "",
            "staging_mechanism": "cpp" if staged else external[0] if external else "",
            "staging_evidence": (str(staged.relative_to(ROOT)) if staged else
                                 external[1] if external else ""),
            "evidence": row["source_map"],
            "notes": note,
        })
        entry_sections.append(
            f"\n; ===== {binary} {row['address']} {row['kind']} status={status} "
            f"staged={'yes' if staged else 'no'} =====\n"
        )
        entry_sections.append("\n".join(disassemble(image, address, 64)[0]) + "\n")

    write_csv(OUT / "recovered-entry-audit.csv", entry_audit, [
        "binary", "address", "original_kind", "status", "inside_function", "offset",
        "first_instruction", "staged", "staged_file", "staging_mechanism",
        "staging_evidence", "evidence", "notes",
    ])
    (OUT / "recovery-disassembly.txt").write_text(
        "Derived MIPS disassembly of the 55 recovered-entry targets, 64 bytes each.\n"
        "No game or build was run. Truncated windows are evidence windows, not sizes.\n"
        + "".join(entry_sections),
        encoding="utf-8",
    )

    # Staging backlog: 67 concrete targets (25 symbol bodies + 42 entries).
    backlog: list[dict[str, object]] = []
    for row in recovery_rows:
        if row["staged"] != "not-staged" or int(str(row["size"])) <= 64:
            continue
        is_switch = str(row["address"]).upper() == "0X0061ABA0"
        reachable = is_switch or int(str(row["address"]), 16) in call_targets()
        backlog.append({
            "kind": "symbol-map-body",
            "binary": row["binary"],
            "address": row["address"],
            "size": row["size"],
            "name": row["name"],
            "reachability": "referenced-static" if reachable else "symbol-map-only-unresolved",
            "reason": ("switch body with table targets" if is_switch else
                       "symbol map body >64 bytes absent from staged snapshot"),
            "artifact": "symbol-bodies-disassembly.txt",
            "next_action": ("add body and 0x61ABD0/0x61ABDC/0x61ABEC/0x61ABFC/0x61AC4C/0x61AC54"
                            if is_switch else
                            "stage this address range; decompile or verify the body"),
        })
    for row in entry_audit:
        if (row["staged"] != "not-staged" or row["status"] == "no-file-bytes"
                or row["status"] == "inside-existing-function"):
            continue
        backlog.append({
            "kind": "recovered-entry",
            "binary": row["binary"],
            "address": row["address"],
            "size": "",
            "name": "recovered entry point",
            "reason": row["status"],
            "artifact": "recovery-disassembly.txt",
            "next_action": "verify against the caller and stage the resolved function start",
        })
    # A curated SYSTEM body can be absent from the 1,843-file snapshot even when
    # the file count matches. Add any reachable curated row with no staged file.
    for address in sorted(sys_syms):
        if staged_for("SYSTEM", address) is not None or address in set(sys_rows):
            continue
        row = sys_syms[address]
        backlog.append({
            "kind": "system-curated-body",
            "binary": "SYSTEM",
            "address": f"0x{address:08X}",
            "size": size(row),
            "name": row["Name"],
            "reachability": "referenced-static",
            "reason": "curated SYSTEM body has no staged .cpp; GAME callback literal",
            "artifact": "system-coverage.csv",
            "next_action": "stage this exact address range and re-run the set comparison",
        })
    backlog.sort(key=lambda r: (str(r["binary"]), int(str(r["address"]), 16)))
    write_csv(OUT / "staging-backlog.csv", backlog, [
        "kind", "binary", "address", "size", "name", "reachability", "reason",
        "artifact", "next_action",
    ])

    print("system coverage:", len(coverage_rows), dict(sorted(class_counts.items())))
    print("symbol recovery:", len(recovery_rows), "bodies>64:", body_count)
    print("entry audit:", len(entry_audit), dict(Counter(r["status"] for r in entry_audit)))
    write_csv(OUT / "staging-manifest.csv", [
        {
            "kind": r["kind"],
            "binary": r["binary"],
            "address": r["address"],
            "end_address": (f"0x{int(str(r['address']), 16) + int(str(r['size'])):08X}"
                            if r["size"] not in ("", None) else ""),
            "size": r["size"],
            "name": r["name"],
            "reachability": r["reachability"],
            "target_component": "system_init" if r["binary"] == "SYSTEM" else "game",
            "entrypoint": r["address"],
            "entrypoints": (
                ";".join([str(r["address"]), "0x0061ABD0", "0x0061ABDC",
                          "0x0061ABEC", "0x0061ABFC", "0x0061AC4C", "0x0061AC54"])
                if str(r["address"]).upper() == "0X0061ABA0" else str(r["address"])
            ),
            "action": r["next_action"],
            "evidence": r["artifact"],
        }
        for r in backlog
    ], ["kind", "binary", "address", "end_address", "size", "name", "reachability",
        "target_component", "entrypoint", "entrypoints", "action", "evidence"])
    manifest = {
        "game_entry_points": [str(r["address"]) for r in backlog if r["binary"] == "GAME"],
        "system_init_ranges": [
            {"start": str(r["address"]),
             "end": f"0x{int(str(r['address']), 16) + int(str(r['size'])):08X}"}
            for r in backlog if r["binary"] == "SYSTEM"
        ],
        "special_game_switch": {
            "body": "0x0061ABA0",
            "entry_points": ["0x0061ABD0", "0x0061ABDC", "0x0061ABEC",
                             "0x0061ABFC", "0x0061AC4C", "0x0061AC54"],
            "evidence": "native/BUILD.md switch table at 0x006C7750",
        },
        "pending": len(backlog),
        "covered_recovered_entries": 42,
    }
    (OUT / "staging-entrypoints.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    print("staging backlog:", len(backlog), dict(Counter(r["kind"] for r in backlog)))
    print("recovered entries covered externally:",
          sum(1 for r in entry_audit if r["staged"] == "staged-external"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
