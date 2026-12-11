#!/usr/bin/env python3
"""Verify the GAME result-code table and the scoring fields.

Reads only GAME.BIN and the checked-in derived CSV/fields. No game, replay,
emulator or screenshot is used.

Checks:
  * 0x6B1600 has 25 pointer slots; slot 0 is null and slots 1..24 point at
    printable labels that match score-result-codes.csv;
  * the fixed event-point values in the CSV match FUN_0060DC40's call sites;
  * fields.csv maps 0x6C71C0 as a yardage format, not as result labels, and
    contains the stroke/penalty fields;
  * formulas.md names the actual selector (0x6B1600/FUN_0060DC40), not the old
    "0x6C71C0 score labels" claim.
"""
from __future__ import annotations

import csv
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[3]
GAME = REPO / "Full Disassembly" / "01-iso-extraction" / "ZZBIN" / "GAME.BIN"
BASE = 0x53CD80
CSV = HERE / "score-result-codes.csv"
FIELDS = HERE / "fields.csv"
SCORING_FIELDS = HERE / "scoring-fields.csv"
FORMULAS = HERE / "formulas.md"

FIXED_POINTS = {
    1: 20, 3: 50, 4: 70, 5: 30, 6: 100, 7: 200, 8: 300, 9: 400, 10: 500,
    11: 50, 14: -60, 15: -60, 16: -40, 17: -20, 19: 0, 20: 50, 21: 20,
    22: 20, 23: 20, 24: 20,
}
EXPECTED_LABELS = {
    1: "Fairway Hit", 2: "Par Pace", 3: "Under-par Opp", 4: "Under-par Opp",
    5: "Hit the Pin", 6: "Par", 7: "Birdie", 8: "Eagle", 9: "Hole-in-One",
    10: "Double Eagle", 11: "Chip-in", 12: "Chip-in", 13: "Long Putt",
    14: "O.B.", 15: "Unplayable", 16: "Water Hazard", 17: "Sand Trap",
    18: "Water Bounce", 19: "Bounce Failed...", 20: "Hit the Flag",
    21: "Rising Ball", 22: "Homing Ball", 23: "Spiral Shot", 24: "Spiral Putt",
}


def game_bytes() -> bytes:
    if not GAME.exists():
        raise SystemExit(f"missing GAME.BIN: {GAME}")
    return GAME.read_bytes()


def cstr(data: bytes, addr: int) -> str:
    off = addr - BASE
    if off < 0 or off >= len(data):
        raise ValueError(f"address outside GAME.BIN: 0x{addr:X}")
    end = data.find(b"\0", off)
    if end < 0:
        raise ValueError(f"unterminated string at 0x{addr:X}")
    return data[off:end].decode("latin-1", "replace").rstrip("\x83")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    errors: list[str] = []
    data = game_bytes()
    rows = read_csv(CSV)
    by_code = {int(row["code"]): row for row in rows}
    if sorted(by_code) != list(range(25)):
        errors.append(f"codes: {sorted(by_code)}")
    if len(rows) != 25:
        errors.append(f"expected 25 rows, got {len(rows)}")

    for code in range(25):
        slot = 0x6B1600 + code * 4
        pointer = struct.unpack_from("<I", data, slot - BASE)[0]
        if code == 0:
            if pointer != 0:
                errors.append(f"code 0 slot is 0x{pointer:08X}, expected null")
            continue
        label = cstr(data, pointer)
        row = by_code.get(code)
        if row is None:
            errors.append(f"missing CSV row for code {code}")
            continue
        if int(row["label_address"], 16) != pointer:
            errors.append(f"code {code}: CSV address {row['label_address']} != 0x{pointer:08X}")
        if label != row["label"]:
            errors.append(f"code {code}: CSV label {row['label']!r} != GAME {label!r}")
        if label != EXPECTED_LABELS[code]:
            errors.append(f"code {code}: GAME label {label!r} != expected {EXPECTED_LABELS[code]!r}")
        if code in FIXED_POINTS:
            raw = row["event_points"]
            try:
                value = int(raw)
            except ValueError:
                errors.append(f"code {code}: fixed points not an int: {raw!r}")
            else:
                if value != FIXED_POINTS[code]:
                    errors.append(f"code {code}: points {value} != {FIXED_POINTS[code]}")

    fields_text = FIELDS.read_text(encoding="utf-8")
    if "scorecard_yardage_formats,0x6c71c0" not in fields_text:
        errors.append("fields.csv missing corrected scorecard_yardage_formats row")
    if "score_names,0x6c71c0" in fields_text:
        errors.append("fields.csv still labels 0x6C71C0 as score_names")
    scoring = {row["field"]: row for row in read_csv(SCORING_FIELDS)}
    required_scoring = [
        "score_result_labels", "per_player_strokes", "aux_counter", "total_par",
        "displayed_flag", "result_code", "event_points", "ob_flag", "water_flag",
        "unplayable_flag", "tree_penalty", "rough_penalty", "sand_penalty",
    ]
    for field in required_scoring:
        if field not in scoring:
            errors.append(f"scoring-fields.csv missing {field}")
    if scoring.get("result_code", {}).get("offset") != "0x51":
        errors.append("scoring-fields.csv result_code offset is not 0x51")

    formulas = FORMULAS.read_text(encoding="utf-8")
    for token in ("FUN_0060DC40", "0x6B1600", "0x6C71C0", "penalty-stroke"):
        if token not in formulas:
            errors.append(f"formulas.md missing {token}")
    if "0x6C71C0 pointer table" in formulas:
        errors.append("formulas.md still calls 0x6C71C0 the result-label pointer table")

    if errors:
        print("FAIL")
        for error in errors:
            print("  " + error)
        return 1
    print(f"PASS result_codes={len(rows)} fixed_points={len(FIXED_POINTS)}")
    print("  labels=0x6B1600 0..24; code 0 null")
    print("  selector=FUN_0060DC40 entry+0x51 -> 0x6B1600 -> label")
    print("  yardage_format=0x6C71C0 is not a result label")
    return 0


if __name__ == "__main__":
    sys.exit(main())
