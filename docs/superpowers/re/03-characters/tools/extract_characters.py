#!/usr/bin/env python3
"""Static character roster and gameplay-stat extractor (SCUS-97401).

No game execution. Everything is read from the locally extracted overlay
binaries and disc tree. Guest addresses:
  SYSTEM load 0x22CC80, MENU/GAME/MOVIE load 0x53CD80, OFFMN/ONMN 0x55FB80.

Confirmed anchors:
  0x32BC40  SYSTEM, 24 pointers to English character names (FUN_002F3B30, % 0x18).
  0x3630B0  SYSTEM, 24 pointers to 0x40-byte character identity records.
  0x363110  SYSTEM, 24 x 0x20 gameplay-stat records, indexed by character id.
  0x32B780  SYSTEM, separate 13 x 4 table; no traced consumer. It is NOT the
            character-stat table and is emitted only as an untraced candidate.
  GAME 0x6BF8D0 -> data/club/type_%02d/%s/cl%02d_t%02d_*.mdl format pointers.
  GAME FUN_005958F0 prints CHARACTER : %2d %s from record+2.
  GAME FUN_00559400 uses record+0x01 as a random variant count.
  GAME FUN_00579600 tests record+0x34 for an availability flag.
  GAME FUN_00592AE0 loads three club models by record+0x00 and a class string.
  GAME FUN_0057ABB0 compares record+0x00 (club type) when a player changes.

Stat-field consumers:
  +0x00  FUN_00581800 -> distance factor, added to club/ball power fields.
  +0x04  FUN_00582A20 -> angular miss/dispersion, added before a random sign.
  +0x08  FUN_00581960 -> impact/timing window; min/max normalised by SYSTEM
                          FUN_002A6E10 and used by shot and equipment screens.
  +0x0C  FUN_00584160 -> sidespin scale.
  +0x10  FUN_00584160 -> additional sidespin multiplier (label Inferred).
"""
from __future__ import annotations

import csv
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
ZZ = DISC / "ZZBIN"
OUT = Path(__file__).resolve().parents[1]

L_SYSTEM = 0x22CC80
L_GAME = 0x53CD80
NAME_TABLE = 0x32BC40
RECORD_TABLE = 0x3630B0
RECORD_SIZE = 0x40
STAT_TABLE = 0x363110
STAT_SIZE = 0x20
CHARACTERS = 24
UNTRACED_CLUB_TABLE = 0x32B780
CLUB_ROWS = 13


def read_bin(path: Path) -> bytes:
    return path.read_bytes()


def cstr(buf: bytes, load: int, addr: int, encoding: str = "latin-1") -> str:
    off = addr - load
    end = buf.index(b"\0", off)
    return buf[off:end].decode(encoding, errors="replace")


def ptr_table(buf: bytes, load: int, addr: int, count: int) -> list[int]:
    return list(struct.unpack_from("<%dI" % count, buf, addr - load))


def string_table(buf: bytes, load: int, addr: int, count: int) -> list[str]:
    return [cstr(buf, load, p) for p in ptr_table(buf, load, addr, count)]


def main() -> int:
    sysb = read_bin(ZZ / "SYSTEM.BIN")
    game = read_bin(ZZ / "GAME.BIN")

    names = string_table(sysb, L_SYSTEM, NAME_TABLE, CHARACTERS)
    record_ptrs = ptr_table(sysb, L_SYSTEM, RECORD_TABLE, CHARACTERS)
    untraced_rows = [
        struct.unpack_from("<4f", sysb, UNTRACED_CLUB_TABLE - L_SYSTEM + i * 16)
        for i in range(CLUB_ROWS)
    ]

    # GAME 0x6BF820: eight club-class strings (standard/beginners/...).
    class_strings = string_table(game, L_GAME, 0x6BF820, 8)
    # GAME 0x6BF8D0: three model-format pointers for wood/iron/putter.
    model_formats = [cstr(game, L_GAME, p) for p in ptr_table(game, L_GAME, 0x6BF8D0, 3)]

    rows = []
    stat_rows = []
    for i in range(CHARACTERS):
        rec_addr = record_ptrs[i]
        rec = sysb[rec_addr - L_SYSTEM:rec_addr - L_SYSTEM + RECORD_SIZE]
        name = rec[2:rec.index(b"\0", 2)].decode("shift_jis", errors="replace")
        abbr = rec[0x12:rec.index(b"\0", 0x12)].decode("latin-1", errors="replace")
        club_type = rec[0]
        variant_count = rec[1]
        flags34 = rec[0x34:0x38].hex()
        scale38, scale3c = struct.unpack_from("<2f", rec, 0x38)

        stat_addr = STAT_TABLE + i * STAT_SIZE
        stat = sysb[stat_addr - L_SYSTEM:stat_addr - L_SYSTEM + STAT_SIZE]
        power, control, impact, spin, curve = struct.unpack_from("<5f", stat, 0)
        tendency = stat[0x14:0x1C].hex()

        pc = DISC / "PC" / f"PC{i:02d}"
        result = DISC / "RESULT" / f"PC{i:02d}"
        pc_files = sorted(p.name for p in pc.iterdir()) if pc.is_dir() else []
        result_files = sorted(p.name for p in result.iterdir()) if result.is_dir() else []
        model_files = [f for f in pc_files if re.fullmatch(r"PC\d{2}0[0-7]\.XB", f)]
        special_files = [f for f in pc_files if "SW" in f]
        result_col = [f for f in result_files if re.fullmatch(r"COL0[0-7]\.XB", f)]

        menu_root = DISC / "MENU" / "M_CHAR"
        col0 = menu_root / "COL0" / f"MC{i:02d}.XB"
        col4 = menu_root / "COL4" / f"MC{i:02d}.XB"
        top = menu_root / "MMCHAR" / f"MC{i:02d}.XB"
        voice_bank = DISC / "MENU" / "M_VOICE" / f"MEPC{i:02d}.XB"
        test_bank = DISC / "MENU" / "M_VOICE" / f"TST{i:02d}.XB"
        game_voice = DISC / "SND" / "PC_GAME" / abbr.upper()
        game_voice_files = sorted(p.name for p in game_voice.iterdir()) if game_voice.is_dir() else []
        honor = [DISC / "SND" / "PC_HONOR" / f"HY_{abbr.upper()}{n}.XB" for n in (1, 2)]

        rows.append({
            "id": i,
            "name": name,
            "name_japanese": "",
            "voice_folder": abbr,
            "club_type": club_type,
            "variant_count": variant_count,
            "record_address": f"0x{rec_addr:X}",
            "record_pointer_address": f"0x{RECORD_TABLE + 4 * i:X}",
            "pc_dir": f"PC/PC{i:02d}",
            "pc_file_count": len(pc_files),
            "pc_costume_models": len(model_files),
            "pc_special_files": len(special_files),
            "result_dir": f"RESULT/PC{i:02d}",
            "result_file_count": len(result_files),
            "result_costume_models": len(result_col),
            "menu_col0_model": col0.name if col0.exists() else "",
            "menu_col4_model": col4.name if col4.exists() else "",
            "menu_top_model": top.name if top.exists() else "",
            "voice_bank": voice_bank.name if voice_bank.exists() else "",
            "voice_test_bank": test_bank.name if test_bank.exists() else "",
            "pc_game_dir": f"SND/PC_GAME/{abbr.upper()}",
            "pc_game_file_count": len(game_voice_files),
            "honor_banks": ";".join(p.name for p in honor if p.exists()),
            "record_flags_34": flags34,
            "record_scale_38": round(scale38, 6),
            "record_scale_3c": round(scale3c, 6),
            "stat_address": f"0x{stat_addr:X}",
            "stat_power": round(power, 6),
            "stat_control": round(control, 6),
            "stat_impact": round(impact, 6),
            "stat_spin": round(spin, 6),
            "stat_curve_modifier": round(curve, 6),
            "stat_source": "SYSTEM 0x363110 + id*0x20; consumers FUN_00581800/FUN_00582A20/FUN_00581960/FUN_00584160",
            "unlock_status": "Unresolved: record+0x34 flag; MENU text says a Normal Mode win unlocks the character",
            "ai_profile": "Unresolved: candidate FUN_00559400/FUN_002EAFA0/FUN_002F3A50",
            "confidence": "Name/record/assets Confirmed; stat fields Confirmed; Power/Control names Confirmed; Impact/Spin labels Inferred; AI/unlock Unresolved",
        })
        stat_rows.append({
            "id": i,
            "name": name,
            "address": f"0x{stat_addr:X}",
            "power": f"{power:.6f}",
            "control": f"{control:.6f}",
            "impact": f"{impact:.6f}",
            "spin": f"{spin:.6f}",
            "curve_modifier": f"{curve:.6f}",
            "control_direction": "lower is better; added to angular miss before random sign",
            "flags_14_1b": tendency,
            "confidence": "Power/Control names Confirmed; Impact/Spin fields Confirmed but labels Inferred; curve_modifier Inferred; flags Unresolved",
            "evidence": "SYSTEM 0x363110; GAME FUN_00581800/FUN_00582A20/FUN_00581960/FUN_00584160; SYSTEM FUN_002A6E10",
        })

    csv_path = OUT / "characters.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    stats_path = OUT / "character-stats.csv"
    with stats_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(stat_rows[0]))
        writer.writeheader()
        writer.writerows(stat_rows)

    by_club: dict[int, list[str]] = {r: [] for r in range(CLUB_ROWS)}
    for row in rows:
        by_club[row["club_type"]].append(row["name"])
    club_csv = OUT / "club-type-table.csv"
    with club_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["row", "attr0", "attr1", "attr2", "attr3", "characters_using", "status"])
        for r, attrs in enumerate(untraced_rows):
            writer.writerow([r, *("%.6f" % v for v in attrs), "|".join(by_club[r]),
                             "Unresolved: no code consumer; not character stats"])

    payload = {
        "source": {
            "name_table": "SYSTEM 0x32BC40 (24 pointers, FUN_002F3B30)",
            "record_table": "SYSTEM 0x3630B0 (24 pointers)",
            "record_size": RECORD_SIZE,
            "stat_table": "SYSTEM 0x363110 (24 x 0x20 records, indexed by character id)",
            "untraced_club_table": "SYSTEM 0x32B780 (13 x 4 floats; no traced consumer)",
            "club_model_formats": model_formats,
            "club_classes": class_strings,
        },
        "characters": rows,
        "character_stats": stat_rows,
        "untraced_club_type_table": [
            {"row": r, "attrs": [round(v, 6) for v in attrs], "characters": by_club[r]}
            for r, attrs in enumerate(untraced_rows)
        ],
    }
    (OUT / "characters.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Validate the anchors, not just the output shape.
    assert len(names) == CHARACTERS and all(names), names
    assert len(record_ptrs) == CHARACTERS
    record_names = [row["name"] for row in rows]
    assert names == record_names, (names, record_names)
    assert all(rec[0] < 13 for rec in [sysb[p - L_SYSTEM:p - L_SYSTEM + RECORD_SIZE] for p in record_ptrs])
    assert all((DISC / "PC" / f"PC{i:02d}").is_dir() for i in range(CHARACTERS))
    assert all((DISC / "RESULT" / f"PC{i:02d}").is_dir() for i in range(CHARACTERS))
    assert all((DISC / "MENU" / "M_VOICE" / f"MEPC{i:02d}.XB").exists() for i in range(CHARACTERS))

    # Values that the consumers and the public grade ordering agree on.
    assert stat_rows[0]["power"] == "1.010000"
    assert stat_rows[0]["control"] == "0.900000"
    assert stat_rows[0]["impact"] == "1.200000"
    assert stat_rows[0]["spin"] == "1.050000"
    assert stat_rows[6]["power"] == "1.160000"
    assert stat_rows[6]["control"] == "1.300000"

    print(f"characters={len(rows)}")
    print(f"names={', '.join(names)}")
    print(f"stat_records={len(stat_rows)} base=0x{STAT_TABLE:X} stride=0x{STAT_SIZE:X}")
    print(f"club_rows={len(untraced_rows)} club_classes={class_strings}")
    print(f"model_formats={model_formats}")
    print(f"pc_costumes={sum(r['pc_costume_models'] for r in rows)} result_costumes={sum(r['result_costume_models'] for r in rows)}")
    print(f"voice_banks={sum(bool(r['voice_bank']) for r in rows)} pc_game_dirs={sum(r['pc_game_file_count'] > 0 for r in rows)}")
    print(f"wrote {csv_path.name}, character-stats.csv, club-type-table.csv, characters.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
