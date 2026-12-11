#!/usr/bin/env python3
"""Static verifier for the 18-ai inventory.

Checks the corrected character-record layout, all 24 CSV rows against SYSTEM.BIN,
the shot-type allowlist, target candidate tables, AI skill-bonus table, and the
presence of the corrected conclusions in the documentation.
"""
from __future__ import annotations

import csv
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parents[1]
SYSTEM_BIN = ROOT / "Full Disassembly" / "04-overlays" / "SYSTEM" / "SYSTEM.BIN"
GAME_BIN = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN" / "GAME.BIN"
SYSTEM_LOAD = 0x22CC80
GAME_LOAD = 0x53CD80
CHAR_TABLE = 0x363110
RECORD_SIZE = 0x20
COUNT = 24


def read_csv(name: str) -> list[dict[str, str]]:
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    system = SYSTEM_BIN.read_bytes()
    game = GAME_BIN.read_bytes()
    errors: list[str] = []

    # The old "table" address must be exactly the +0x10 view into the character records.
    if 0x363120 != CHAR_TABLE + 0x10:
        errors.append("0x363120 is not 0x363110+0x10")

    rows = read_csv("ai-profiles.csv")
    if len(rows) != COUNT:
        errors.append(f"ai-profiles.csv rows={len(rows)} expected {COUNT}")
    for row in rows:
        cid = int(row["id"])
        addr = int(row["record_address"], 16)
        if addr != CHAR_TABLE + cid * RECORD_SIZE:
            errors.append(f"row {cid}: record_address {row['record_address']} is not 0x363110+id*0x20")
        off = addr - SYSTEM_LOAD
        rec = system[off:off + RECORD_SIZE]
        if len(rec) != RECORD_SIZE:
            errors.append(f"row {cid}: short SYSTEM record")
            continue
        expected = {
            "power": struct.unpack_from("<f", rec, 0x00)[0],
            "control": struct.unpack_from("<f", rec, 0x04)[0],
            "impact": struct.unpack_from("<f", rec, 0x08)[0],
            "spin": struct.unpack_from("<f", rec, 0x0C)[0],
            "curve_modifier": struct.unpack_from("<f", rec, 0x10)[0],
        }
        for key, value in expected.items():
            if abs(float(row[key]) - value) > 1e-6:
                errors.append(f"row {cid}: {key} mismatch")
        for key, idx in (("skill_byte_19", 0x19), ("special_a_1b", 0x1B),
                         ("special_b_1c", 0x1C), ("power_jitter_1d", 0x1D)):
            if int(row[key]) != rec[idx]:
                errors.append(f"row {cid}: {key} mismatch")
        if not 0.5 <= expected["power"] <= 1.5:
            errors.append(f"row {cid}: implausible power")

    # Shot-type allowlist at 0x6BF5D0.
    vals = [struct.unpack_from("<I", game, 0x6BF5D0 - GAME_LOAD + i * 4)[0] for i in range(7)]
    if vals != [1, 4, 11, 14, 15, 16, 43]:
        errors.append(f"0x6BF5D0 changed: {vals}")

    # Shot-option bits.
    bits = [struct.unpack_from("<H", game, 0x688D80 - GAME_LOAD + i * 4)[0] for i in range(5)]
    if bits != [0x0000, 0x0004, 0x0008, 0x0014, 0x0018]:
        errors.append(f"0x688D80 changed: {bits}")

    # Aim pairs.
    pairs = []
    for i in range(4):
        f1, f2, mode = struct.unpack_from("<ffi", game, 0x688E30 - GAME_LOAD + i * 12)
        pairs.append((round(f1, 4), round(f2, 4), mode))
    expected_pairs = [(-0.1571, 0.0524, 24), (0.1571, -0.0524, 24),
                      (-1.0472, -0.0524, 41), (1.0472, 0.0524, 41)]
    if pairs != expected_pairs:
        errors.append(f"0x688E30 changed: {pairs}")

    # AI skill bonus table.
    bonuses = [struct.unpack_from("<i", game, 0x6BDD18 - GAME_LOAD + i * 4)[0] for i in range(3)]
    if bonuses != [0, 2, 4]:
        errors.append(f"0x6BDD18 changed: {bonuses}")

    fields = read_csv("profile-fields.csv")
    required_offsets = {"0x00", "0x04", "0x08", "0x0C", "0x10", "0x14", "0x15",
                        "0x16", "0x19", "0x1B", "0x1C", "0x1D"}
    if not required_offsets.issubset({r["offset"] for r in fields}):
        errors.append("profile-fields.csv is missing a required offset")

    targets = read_csv("target-scoring.csv")
    if not any(r["kind"] == "shot_option_bits" for r in targets):
        errors.append("target-scoring.csv has no shot-option bits")
    if not any("nearest" in r["value_a"] for r in targets):
        errors.append("target-scoring.csv has no nearest-valid metric")

    clubs = read_csv("club-distance.csv")
    if len(clubs) != 14:
        errors.append(f"club-distance.csv rows={len(clubs)} expected 14")
    for row in clubs:
        club = int(row["club_index"])
        addr = int(row["address"], 16)
        if addr != 0x688780 + club * 0x18:
            errors.append(f"club {club}: address mismatch")
        expected = struct.unpack_from("<f", game, addr - GAME_LOAD)[0]
        if abs(float(row["base_distance_m"]) - expected) > 1e-4:
            errors.append(f"club {club}: base_distance_m mismatch")

    diff = (HERE / "difficulty-map.csv").read_text(encoding="utf-8")
    if "input-latched" not in diff or "shot-type allowlist" not in diff:
        errors.append("difficulty-map.csv lacks corrected latch/allowlist text")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    if "separate 24" not in readme.lower() or "0x363120" not in readme:
        errors.append("README.md does not state the 0x363120 overlap correction")
    routines = (HERE / "routines.md").read_text(encoding="utf-8")
    if "input latch" not in routines or "not caddie" not in routines:
        errors.append("routines.md lacks corrected latch/caddie text")

    if errors:
        print("FAIL")
        for error in errors[:20]:
            print(" -", error)
        return 1
    print(f"PASS: {COUNT} character/AI records at 0x363110; "
          f"allowlist={vals}; option_bits={[hex(v) for v in bits]}; "
          f"aim_pairs={len(pairs)}; ai_bonus={bonuses}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
