#!/usr/bin/env python3
"""Static overlay/function inventory for Hot Shots Golf Fore! (SCUS-97401).

Sources only: decompile-index.csv, the curated *-functions.csv maps, the
overlay headers, the local staged tree under port/work/hotshots-generated,
and direct `func_0x...` tokens in the decompiled C. No game execution.

Writes overlays.csv and entrypoints.csv in docs/superpowers/re/16-overlays/.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "superpowers" / "re" / "16-overlays"
STAGED_ROOT = ROOT / "port" / "work" / "hotshots-generated"
SYMBOLS = ROOT / "Full Disassembly" / "05-symbols-labels"

AUTO_PREFIXES = (
    "fun_", "thunk_fun_", "func_", "game_fun_", "menu_fun_", "movie_fun_",
    "offmn_fun_", "onmn_fun_", "system_fun_", "boot_fun_",
)


def is_auto(name: str) -> bool:
    n = name.lower()
    return n.startswith(AUTO_PREFIXES)


def hx(value: str) -> int:
    return int(value, 16)


def pct(part: int, whole: int) -> str:
    return f"{(100.0 * part / whole):.1f}%" if whole else "n/a"


def count_files(folder: Path, suffix: str) -> int:
    if not folder.is_dir():
        return 0
    return sum(1 for p in folder.iterdir() if p.is_file() and p.suffix.lower() == suffix)


def family(addr: int) -> str:
    # Resident ranges from overlay-headers.json and the image sizes. The
    # 0x53CD80 and 0x55FB80 bases are deliberately shared by several
    # overlays, so these names describe families, not certain owners.
    if 0x00100000 <= addr < 0x0022CC80:
        return "BOOT/NTGUI"
    if 0x0022CC80 <= addr <= 0x0036C540:
        return "SYSTEM"
    if 0x0053CD80 <= addr <= 0x0055F380:
        return "MENU/MOVIE/GAME"
    if 0x0055FB80 <= addr <= 0x005C1A80:
        return "OFFMN/ONMN/GAME"
    if 0x005C1A81 <= addr <= 0x0062E180:
        return "ONMN/GAME"
    if 0x0062E181 <= addr <= 0x006CC640:
        return "GAME"
    return "OUT_OF_IMAGE"


# key, label, disc file, decompile index, symbol map, load, size, staged component,
# init supplement, callback supplement, notes
DESCRIPTORS = [
    ("boot", "BOOT", "Full Disassembly/01-iso-extraction/SCUS_974.01",
     "Full Disassembly/02-boot-SCUS_974.01/decompile-index.csv",
     "Full Disassembly/02-boot-SCUS_974.01/functions.csv",
     0x00100000, 1020528, "boot", None, "boot_callbacks"),
    ("gui", "NTGUI", "Full Disassembly/01-iso-extraction/NTGUI2.ELF",
     "Full Disassembly/03-gui-NTGUI2.ELF/decompile-index.csv",
     "Full Disassembly/03-gui-NTGUI2.ELF/ghidra-ntgui/functions.csv",
     0x00100000, 2338608, None, None, None),
    ("system", "SYSTEM", "Full Disassembly/01-iso-extraction/ZZBIN/SYSTEM.BIN",
     "Full Disassembly/04-overlays/SYSTEM/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/system-functions.csv",
     0x0022CC80, 1308416, "system", "system_init", None),
    ("game", "GAME", "Full Disassembly/01-iso-extraction/ZZBIN/GAME.BIN",
     "Full Disassembly/04-overlays/GAME/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/game-functions.csv",
     0x0053CD80, 1636608, "game", "game_init", None),
    ("menu", "MENU", "Full Disassembly/01-iso-extraction/ZZBIN/MENU.BIN",
     "Full Disassembly/04-overlays/MENU/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/menu-functions.csv",
     0x0053CD80, 140800, "menu", "menu_init", "menu_callbacks"),
    ("movie", "MOVIE", "Full Disassembly/01-iso-extraction/ZZBIN/MOVIE.BIN",
     "Full Disassembly/04-overlays/MOVIE/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/movie-functions.csv",
     0x0053CD80, 83968, "movie", "movie_init", None),
    ("offmn", "OFFMN", "Full Disassembly/01-iso-extraction/ZZBIN/OFFMN.BIN",
     "Full Disassembly/04-overlays/OFFMN/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/offmn-functions.csv",
     0x0055FB80, 401152, "offmn", "offmn_init", None),
    ("onmn", "ONMN", "Full Disassembly/01-iso-extraction/ZZBIN/ONMN.BIN",
     "Full Disassembly/04-overlays/ONMN/decompile-index.csv",
     "Full Disassembly/05-symbols-labels/onmn-functions.csv",
     0x0055FB80, 845312, "onmn", "onmn_init", None),
]

COVERAGE = {
    "boot": "staged main + 62 boot callbacks",
    "gui": "analysis-only (no stage_recompiled flag)",
    "system": "set-audited: 1,842/1,843 curated staged; 2,810 index rows are BOOT duplicates; 29 init + 15 curated boundary rows; 1 curated body 0x002AA1D0 missing",
    "game": "staged main (1757) + patched callbacks; no game_init",
    "menu": "staged main + 13 callbacks + 2 init",
    "movie": "staged main + 16 init",
    "offmn": "staged main + 7 init + 6 recovered functions",
    "onmn": "staged main (2119); no init supplement",
}

# Recovered entry points named by native/BUILD.md and the patch functions in
# tools/stage_recompiled.py. These are the known "not in the original map" set;
# the list is intentionally grouped per binary rather than expanded into dozens
# of near-identical rows.
RECOVERED = {
    "boot": ("0x1045F0;0x12B530;0x12BBB0;0x12D3B0;0x12D3C0;0x12D3D0;"
             "0x135660;0x135A10;0x135A40;0x144DA0;0x144E10;0x15DA20"),
    "system": "0x231E90;0x231EB8;0x231F10;0x26D990",
    "game": ("0x540E20;0x56C030;0x56C050;0x56C290;0x56C2F0;0x56C3A0;"
             "0x56C410;0x56E4E0;0x56E500;0x593090;0x5930F0;0x59AD00;"
             "0x59AD10;0x5CE720;0x5CE740;0x5EF5D0;0x5EF880;0x5F0070;"
             "0x5F0080;0x5FC730;0x5FC750;0x602870;0x6028F0;0x602930;"
             "0x6042A0;0x6042B0;0x65E4B0;0x65E510;0x65E5C0;0x686F80;0x6CBB80"),
    "menu": "0x5401B0;0x54A050",
    "offmn": "0x56C980;0x56C990;0x56C9A0;0x56C9B0;0x59BBA0;0x5A1190",
}


def read_index(path: Path):
    with path.open(newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def read_symbols(path: Path):
    with path.open(newline="", encoding="utf-8", errors="replace") as f:
        return list(csv.DictReader(f))


def main() -> int:
    overlays = []
    entries = []
    gaps = []
    decompiled_addresses = {}
    summary = {}

    for key, label, disc_file, index_file, symbol_file, load, size, staged, init, callback in DESCRIPTORS:
        index_path = ROOT / index_file
        symbol_path = ROOT / symbol_file
        rows = read_index(index_path)
        sym_rows = read_symbols(symbol_path)

        addresses = [hx(r["Address"]) for r in rows]
        named = [r for r in rows if not is_auto(r["Name"])]
        auto = len(rows) - len(named)
        entry_row = next((r for r in rows if r["Name"].lower() == "entry"), rows[0])
        main_entry = None
        for wanted in ("game_entry", "menu_entry", "movie_entry", "offmn_entry",
                       "onmn_entry", "system_entry", "entry"):
            main_entry = next((r for r in sym_rows if r["Name"] == wanted), None)
            if main_entry:
                break
        if main_entry is None:
            main_entry = next((r for r in sym_rows if r["Name"].lower().endswith("_entry")), sym_rows[0])

        sym_starts = {hx(r["Start"]) for r in sym_rows}
        dec_starts = set(addresses)
        decompiled_addresses[label] = dec_starts
        symbol_extra = len(sym_starts - dec_starts)
        symbol_missing = len(dec_starts - sym_starts)
        if key == "system":
            symbol_extra_text = f"{symbol_extra} (symbol-map-only; curated map)"
            symbol_missing_text = f"n/a (curated map; {symbol_missing} decompiled functions unnamed)"
        else:
            symbol_extra_text = str(symbol_extra)
            symbol_missing_text = str(symbol_missing)

        for row in sym_rows:
            start = hx(row["Start"])
            if start in dec_starts:
                continue
            gaps.append({
                "binary": label, "kind": "symbol-map-only",
                "address": f"0x{start:08X}", "name": row["Name"],
                "size": row.get("Size", ""), "source_map": symbol_file,
                "notes": "symbol map has this function; decompile-index does not"
                         + (" (curated map, not exhaustive)" if key == "system" else ""),
            })
        for row in rows:
            addr = hx(row["Address"])
            if addr in sym_starts:
                continue
            # SYSTEM's tracked symbol map is a curated name list, not a full
            # function map; listing its 2,824 unnamed functions as gaps would
            # confuse coverage of the decompiler with coverage of the build.
            if key == "system":
                continue
            gaps.append({
                "binary": label, "kind": "decompile-only",
                "address": f"0x{addr:08X}", "name": row["Name"],
                "size": row.get("Size", ""), "source_map": index_file,
                "notes": "decompile-index has this function; symbol map does not",
            })

        staged_cpp = count_files(STAGED_ROOT / staged, ".cpp") if staged else 0
        staged_h = count_files(STAGED_ROOT / staged, ".h") if staged else 0
        init_cpp = count_files(STAGED_ROOT / init, ".cpp") if init else 0
        callback_cpp = count_files(STAGED_ROOT / callback, ".cpp") if callback else 0

        # Direct calls recovered as func_0x<addr> in the decompiled C. A target
        # outside this binary's own image is a cross-image reference; overlapping
        # overlay bases make the family label ambiguous where noted.
        decompiled_dir = index_path.parent / "decompiled-all"
        external = Counter()
        examples = Counter()
        if decompiled_dir.is_dir():
            pattern = re.compile(r"func_0x([0-9a-fA-F]{8})")
            for source_file in decompiled_dir.glob("*.c"):
                text = source_file.read_text(encoding="utf-8", errors="replace")
                for token in pattern.findall(text):
                    addr = int(token, 16)
                    if load <= addr <= load + size - 1:
                        continue
                    external[addr] += 1
                    examples[family(addr)] += 1
        family_text = ";".join(f"{name}:{count}" for name, count in sorted(examples.items()))

        nav = " ".join(f"{name}:{count}" for name, count in examples.items())
        overlays.append({
            "binary": label,
            "file": disc_file,
            "load_address": f"0x{load:08X}",
            "end_address": f"0x{load + size - 1:08X}",
            "image_size": size,
            "decompiled_functions": len(rows),
            "symbol_map_rows": len(sym_rows),
            "symbol_map_kind": "curated name map" if key == "system" else "full-ish function map",
            "named_functions": len(named),
            "auto_functions": auto,
            "named_pct": pct(len(named), len(rows)),
            "entry_address": f"0x{hx(entry_row['Address']):08X}",
            "entry_name": entry_row["Name"],
            "main_entry_address": f"0x{hx(main_entry['Start']):08X}",
            "main_entry_name": main_entry["Name"],
            "staged_component": staged or "n/a",
            "staged_cpp": staged_cpp,
            "staged_headers": staged_h,
            "init_supplement": init or "n/a",
            "init_cpp": init_cpp,
            "callback_supplement": callback or "n/a",
            "callback_cpp": callback_cpp,
            "symbol_extra": symbol_extra_text,
            "symbol_missing": symbol_missing_text,
            "external_calls": sum(external.values()),
            "external_targets": len(external),
            "external_families": family_text or "none",
            "coverage": COVERAGE[key],
            "evidence": f"{index_file}; {symbol_file}; port/work/hotshots-generated/{staged or 'n/a'}",
        })

        entries.append({
            "binary": label, "kind": "entry", "name": entry_row["Name"],
            "address": f"0x{hx(entry_row['Address']):08X}",
            "component": staged or "n/a", "count": staged_cpp, "count_kind": "cpp",
            "source": index_file, "notes": "overlay header entry stub",
        })
        entries.append({
            "binary": label, "kind": "main-entry", "name": main_entry["Name"],
            "address": f"0x{hx(main_entry['Start']):08X}",
            "component": staged or "n/a", "count": staged_cpp, "count_kind": "cpp",
            "source": symbol_file, "notes": "symbol-map entry; decompiled index has the body",
        })
        if init and init_cpp:
            entries.append({
                "binary": label, "kind": "init-supplement", "name": init,
                "address": "n/a", "component": f"{staged}/{init}", "count": init_cpp, "count_kind": "cpp",
                "source": f"port/work/hotshots-generated/{init}",
                "notes": "generated init/entry supplement, local-only",
            })
        if callback and callback_cpp:
            entries.append({
                "binary": label, "kind": "callback-supplement", "name": callback,
                "address": "n/a", "component": f"{staged}/{callback}", "count": callback_cpp, "count_kind": "cpp",
                "source": f"port/work/hotshots-generated/{callback}",
                "notes": "generated callback supplement, local-only",
            })
        if key in RECOVERED:
            entries.append({
                "binary": label, "kind": "recovered-callback-group", "name": "recovered entry points",
                "address": RECOVERED[key], "component": staged or "n/a",
                "count": staged_cpp, "count_kind": "cpp",
                "source": "port/outputs/HotShotsRemastered/native/BUILD.md; tools/stage_recompiled.py"
                          + ("; native/offmn-recovered.csv" if key == "offmn" else ""),
                "notes": "addresses named by recovery work; semicolon-separated",
            })

        if key == "system":
            for variant, count in (("ghidra-system-init", 5237), ("ghidra-system-callbacks", 4751)):
                entries.append({
                    "binary": label, "kind": "analysis-variant", "name": variant,
                    "address": "n/a", "component": f"Full Disassembly/05-symbols-labels/{variant}",
                    "count": count, "count_kind": "functions", "source": f"Full Disassembly/05-symbols-labels/{variant}/functions.csv",
                    "notes": "analysis ELF function count, not a staged component",
                })

        summary[key] = {
            "decompiled": len(rows), "named": len(named), "auto": auto,
            "symbol_rows": len(sym_rows), "symbol_extra": symbol_extra,
            "staged_cpp": staged_cpp, "init_cpp": init_cpp, "callback_cpp": callback_cpp,
            "external_calls": sum(external.values()), "external_targets": len(external),
            "families": dict(examples),
        }

    # Recovered callback addresses: add any address not already represented by
    # a symbol-map gap. These are the concrete open targets the rebuild needs.
    seen_gap = {(g["binary"], g["address"]) for g in gaps}
    for key, addresses in RECOVERED.items():
        label = next(d[1] for d in DESCRIPTORS if d[0] == key)
        for text in addresses.split(";"):
            addr = f"0x{int(text, 16):08X}"
            if (label, addr) in seen_gap:
                continue
            in_decompile = int(text, 16) in decompiled_addresses.get(label, set())
            gaps.append({
                "binary": label,
                "kind": "recovered-callback-decompiled" if in_decompile else "recovered-callback-missing",
                "address": addr, "name": "recovered entry point", "size": "",
                "source_map": "native/BUILD.md; tools/stage_recompiled.py",
                "notes": ("recovery address is present in decompile-index; verify its staged entry point"
                          if in_decompile else
                          "recovery address is absent from decompile-index and symbol map; needs a decompile/stage entry"),
            })
            seen_gap.add((label, addr))

    # BOOT's overlay loader is a direct, named reference in the boot image.
    entries.append({
        "binary": "BOOT", "kind": "overlay-loader", "name": "load overlay",
        "address": "0x001E57D0",
        "component": "boot", "count": 2812, "count_kind": "cpp",
        "source": "Full Disassembly/02-boot-SCUS_974.01/overlay-references.txt",
        "notes": "canonical address; references also appear as 0x201E57D0/0x301E57D0 PARAM forms; system.bin at 0x001E5780",
    })

    out_overlays = OUT / "overlays.csv"
    out_entries = OUT / "entrypoints.csv"
    out_gaps = OUT / "function-gaps.csv"
    with out_overlays.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(overlays[0]))
        writer.writeheader()
        writer.writerows(overlays)
    with out_entries.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(entries[0]))
        writer.writeheader()
        writer.writerows(entries)
    gaps.sort(key=lambda g: (g["binary"], g["address"], g["kind"]))
    with out_gaps.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(gaps[0]))
        writer.writeheader()
        writer.writerows(gaps)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    total_decompiled = sum(v["decompiled"] for v in summary.values())
    total_named = sum(v["named"] for v in summary.values())
    print(f"overlays={len(overlays)} entrypoints={len(entries)}")
    print(f"decompiled={total_decompiled} named={total_named} ({pct(total_named, total_decompiled)})")
    for key, info in summary.items():
        print(f"{key:7s} decompiled={info['decompiled']:5d} named={info['named']:3d} "
              f"symbol_rows={info['symbol_rows']:5d} extra={info['symbol_extra']} "
              f"staged={info['staged_cpp']:5d} init={info['init_cpp']:3d} cb={info['callback_cpp']:3d} "
              f"ext_calls={info['external_calls']:5d} ext_targets={info['external_targets']:4d}")
    print(f"gaps={len(gaps)}")
    print(f"wrote {out_overlays}")
    print(f"wrote {out_entries}")
    print(f"wrote {out_gaps}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
