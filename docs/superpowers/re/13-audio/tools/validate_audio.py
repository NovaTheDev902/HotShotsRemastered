#!/usr/bin/env python3
"""Validate the audio inventory against the disc-derived counts.

Run after inventory_audio.py. Exits 0 and prints PASS only if every assertion holds.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve()
OUT = HERE.parents[1]
DISK = HERE.parents[5] / "Full Disassembly" / "01-iso-extraction"


def read(name: str) -> list[dict[str, str]]:
    with (OUT / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


rows = read("audio.csv")
entries = read("audio-entries.csv")
summary = {row["group"]: row for row in read("audio-summary.csv")}

require(len(rows) == 1040, f"bank rows {len(rows)} != 1040")
require(len(entries) == 4359, f"entry rows {len(entries)} != 4359")
require(sum(len(row["path"].split(";")) for row in rows) == 1071, "file count != 1071")
require(sum(int(row["entries"]) for row in rows) == 4359, "summed entries != 4359")

expected_groups = {"BGM": 34, "MENU_BGM": 39, "SE": 1, "PC_GAME": 840,
                   "PC_HONOR": 48, "CA_HONOR": 30, "MENU_VOICE": 48}
for group, expected in expected_groups.items():
    require(sum(1 for row in rows if row["group"] == group) == expected,
            f"{group} banks != {expected}")
    require(sum(int(row["entries"]) for row in rows if row["group"] == group) == int(summary[group]["entries"]),
            f"{group} summary entries mismatch")

require(all(row["hd_body_matches_bd"] in {"yes", ""} for row in rows), "hd/bd mismatch present")
require(not any(row["owner_type"] == "unresolved" for row in rows), "unresolved owner present")

suffixes = Counter(entry["suffix"] for entry in entries)
require(suffixes == {"hd": 2143, "sq": 72, "bd": 2144}, f"suffix counts {suffixes}")
require(all(entry["magic"] == "SShd" for entry in entries if entry["suffix"] == "hd"), "bad SShd magic")
require(all(entry["magic"] == "SSsq" for entry in entries if entry["suffix"] == "sq"), "bad SSsq magic")

bgm = {row["bank"] for row in rows if row["group"] == "BGM"}
course_bgm = {f"BGM/C{cid:02d}_{variant}" for cid in range(1, 15) for variant in (1, 2)}
require(course_bgm <= bgm, f"missing course BGM: {sorted(course_bgm - bgm)}")
require({"BGM/S_04", "BGM/S_05", "BGM/S_06", "BGM/S_09", "BGM/S_11", "BGM/J_ALL"} <= bgm,
        "missing system BGM")

menu_bgm = {row["bank"] for row in rows if row["group"] == "MENU_BGM"}
require({f"MENU_BGM/SND{n:02d}" for n in range(39)} == menu_bgm, "M_SND coverage != SND00..38")
require(sum("duplicate_of=BGM/" in row["notes"] for row in rows if row["group"] == "MENU_BGM") == 28,
        "menus do not duplicate 28 course tracks")

pc = [row for row in rows if row["group"] == "PC_GAME"]
codes = {row["bank"].split("/")[1] for row in pc}
require(len(codes) == 24, f"PC_GAME character dirs {len(codes)} != 24")
for code in codes:
    names = {row["bank"].rsplit("/", 1)[1] for row in pc if row["bank"].startswith(f"PC_GAME/{code}/")}
    expected = {f"CO_{code}", f"JY_{code}", f"YA_{code}"}
    expected |= {f"SC_{code}{n:02d}" for n in range(24)}
    expected |= {f"VS_{code}{n:02d}" for n in range(8)}
    require(names == expected, f"{code} file set mismatch: {sorted(names ^ expected)}")
require(len([row for row in rows if row["group"] == "PC_HONOR"]) == 48, "PC_HONOR != 48")
require(len([row for row in rows if row["group"] == "CA_HONOR"]) == 30, "CA_HONOR != 30")
menu_voice = [row for row in rows if row["group"] == "MENU_VOICE"]
require(len([row for row in menu_voice if row["bank"].startswith("MENU_VOICE/MEPC")]) == 24, "MEPC != 24")
require(len([row for row in menu_voice if row["bank"].startswith("MENU_VOICE/TST")]) == 24, "TST != 24")
require(all(int(row["entries"]) == 90 for row in menu_voice if row["bank"].startswith("MENU_VOICE/TST")),
        "TST bundle entry count != 90")
for n in range(24):
    bank = f"MENU_VOICE/TST{n:02d}"
    clips = [entry for entry in entries if entry["bank"] == bank and entry["suffix"] == "hd"]
    prefix_counts = Counter(re.match(r"([a-z]+)_", Path(entry["name"].replace("\\", "/")).name).group(1)
                             for entry in clips)
    require(prefix_counts == {"mepc": 2, "jy": 7, "ya": 1, "co": 1, "sc": 24, "vs": 8, "hy": 2},
            f"{bank} voice composition {prefix_counts}")

# The extracted tree itself must contain the same number of top-level files.
def count(pattern: str) -> int:
    return len(list(DISK.glob(pattern)))

require(count("SND/BGM/*.XB") == 65, "disc SND/BGM count != 65")
require(count("SND/SE/*.XB") == 1, "disc SND/SE count != 1")
require(count("SND/PC_GAME/*/*.XB") == 840, "disc PC_GAME count != 840")
require(count("SND/PC_HONOR/*.XB") == 48, "disc PC_HONOR count != 48")
require(count("SND/CA_HONOR/*.XB") == 30, "disc CA_HONOR count != 30")
require(count("MENU/M_SND/*.XB") == 39, "disc M_SND count != 39")
require(count("MENU/M_VOICE/*.XB") == 48, "disc M_VOICE count != 48")

print("PASS audio inventory:",
      f"{len(rows)} banks, {len(entries)} entries, 1071 files, 1039 paired banks, 0 mismatches")
