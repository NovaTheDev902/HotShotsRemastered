#!/usr/bin/env python3
"""Extract the 15-course catalogue from static disc data.

Evidence:
  * SYSTEM 0x32BCD0: 13 absolute pointers to course names (FUN_002f3b90).
  * MENU file 0x18248..0x182BC: 30 absolute pointers, two display lines per
    course, in the same order as CRS/CMN01..15.  The strings themselves start
    at MENU guest 0x557880 (file 0x1AB00) and are prefixed with 0x07 0x5A.
  * CRS/SSN0..3/HOLcc00..18: 19 files for courses 01-12 (holes 00-17 playable,
    hole 18 extra); 10 files for courses 13-15 (holes 00-08 playable, hole 09
    extra). The 00 suffix is 0-based hole 1, confirmed by the 404y HUD match.
  * GAME runtime table 0x513370 (15 x {u8 count, u8 pad}): the initialised
    values in all four saved dumps are 18 for courses 01-12 and 9 for 13-15.
    FUN_0055b4a0 iterates `first <= last`, so the extra file is not in a round.
  * CRS/SSN0/BGcc0.XB: entry names expose database/courseNN/bg/<prefix>_*.

No payload is written; only the derived CSV/JSON in this folder.
"""
from __future__ import annotations

import csv
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
sys.path.insert(0, str(ROOT / "Easter Eggs" / "tools"))
import xb_extract as xb  # noqa: E402

SYSTEM_LOAD = 0x22CC80
MENU_LOAD = 0x53CD80
NAME_TABLE = 0x32BCD0
NAME_COUNT = 13
DESC_TABLE_FILE = 0x18248
DESC_COUNT = 15
DESC_LINES = 2

# The two slots after the 13 named courses are the mini-golf/putting courses.
# The names come from MENU's Mini Game text and SYSTEM's "Mini-golf 2" shop item;
# they are labelled inferred in the output, not presented as a name-table entry.
INFERRED_MINIGOLF_NAMES = {
    14: "Mini-golf",
    15: "Mini-golf 2",
}


def cstr(data: bytes, load: int, addr: int) -> str:
    off = addr - load
    if off < 0 or off >= len(data):
        return ""
    end = data.find(b"\0", off)
    if end < 0:
        return ""
    return data[off:end].decode("latin-1", "replace")


def clean_menu_text(text: str) -> str:
    # 0x07 is a formatting lead-in; 'Z' is the text colour/format selector.
    text = text.lstrip()
    while text and ord(text[0]) < 0x20:
        text = text[1:]
    if text.startswith("Z"):
        text = text[1:]
    return text.strip()


def load_names() -> list[dict]:
    data = (DISC / "ZZBIN" / "SYSTEM.BIN").read_bytes()
    out = []
    for i in range(NAME_COUNT):
        ptr = struct.unpack_from("<I", data, NAME_TABLE - SYSTEM_LOAD + 4 * i)[0]
        out.append({"index": i, "address": ptr, "name": cstr(data, SYSTEM_LOAD, ptr)})
    return out


def load_descriptions() -> list[dict]:
    data = (DISC / "ZZBIN" / "MENU.BIN").read_bytes()
    out = []
    for course in range(DESC_COUNT):
        lines = []
        addrs = []
        for line in range(DESC_LINES):
            pos = DESC_TABLE_FILE + 4 * (course * DESC_LINES + line)
            ptr = struct.unpack_from("<I", data, pos)[0]
            addrs.append(ptr)
            lines.append(clean_menu_text(cstr(data, MENU_LOAD, ptr)))
        out.append({"lines": lines, "addresses": addrs})
    return out


def course_id_from_name(name: str) -> str | None:
    """CRS files are one-based; BG010 is course 01, BG140 is course 14."""
    m = re.search(r"course(\d{2})", name)
    return m.group(1) if m else None


def asset_info(course: str) -> dict:
    cc = f"{int(course):02d}"
    path = DISC / "CRS" / "SSN0" / f"BG{cc}0.XB"
    if not path.exists():
        return {"asset_dir": "", "bg_prefix": "", "source": ""}
    data = path.read_bytes()
    _ver, entries = xb.parse(data)
    for e in entries:
        m = re.search(r"database[\\/](course\d{2})[\\/]bg[\\/]([^_\\/]+)", e["name"])
        if m:
            return {"asset_dir": f"database/{m.group(1)}", "bg_prefix": m.group(2),
                    "source": f"CRS/SSN0/BG{cc}0.XB entry {e['index']}"}
    return {"asset_dir": "", "bg_prefix": "", "source": f"CRS/SSN0/BG{cc}0.XB"}


def hole_info(course: str) -> dict:
    cc = f"{int(course):02d}"
    seasons = {}
    files = []
    for season in range(4):
        folder = DISC / "CRS" / f"SSN{season}"
        if not folder.is_dir():
            continue
        matches = sorted(p.name for p in folder.glob(f"HOL{cc}[0-9][0-9].XB"))
        if matches:
            seasons[f"SSN{season}"] = len(matches)
            files = matches
    playable = max(0, len(files) - 1) if files else 0
    return {"seasons": seasons, "hol_files": files, "playable_holes": playable,
            "extra_file": files[-1] if files else ""}


def load_round_hole_counts() -> dict:
    """Read the initialised course hole-count pairs from the four saved dumps.

    GAME 0x513370 is a 15 x 2 byte table.  The first byte of each pair is the
    round hole count; the second is 0 for courses 01-13 and the mini-course
    variant 1/2 for courses 14/15.  All four dumps must agree.
    """
    dump_paths = [
        ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourtee.rdram",
        ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourcshot2.rdram",
        ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourdown2.rdram",
        ROOT / "port" / "work" / "clean" / "systematic-shot2-20261207" / "tee.rdram",
    ]
    tables = []
    for path in dump_paths:
        if not path.exists():
            raise SystemExit(f"missing saved-dump evidence: {path}")
        data = path.read_bytes()
        if len(data) <= 0x513390:
            raise SystemExit(f"saved dump is too short: {path}")
        tables.append(data[0x513372:0x513392])
    if any(t != tables[0] for t in tables[1:]):
        raise SystemExit("0x513370 hole-count table differs between saved dumps")
    return {
        "counts": [tables[0][2 * i] for i in range(15)],
        "variants": [tables[0][2 * i + 1] for i in range(15)],
        "source": "GAME 0x513372 (1-based pair after the 0x513370 sentinel; identical in four saved dumps)",
    }


def tee_sets() -> dict:
    data = (DISC / "ZZBIN" / "SYSTEM.BIN").read_bytes()
    # These were found as file offsets by the string scan; convert to guest addresses.
    # 0x137870 "%s Tee", 0x137878 "Back", 0x137880 "Regular"
    out = []
    for file_off in (0x137878, 0x137880):
        text = cstr(data, SYSTEM_LOAD, SYSTEM_LOAD + file_off)
        if text:
            out.append(text)
    return {"sets": out, "format": cstr(data, SYSTEM_LOAD, SYSTEM_LOAD + 0x137870),
            "source": "SYSTEM file 0x137870/0x137878/0x137880 (guest 0x3644F0/0x3644F8/0x364500)"}


def main() -> None:
    names = load_names()
    descriptions = load_descriptions()
    tees = tee_sets()
    round_counts = load_round_hole_counts()
    summary_path = Path(__file__).resolve().parents[1].parent / "02-holes" / "course-summary.csv"
    summaries = {}
    if summary_path.exists():
        with summary_path.open(encoding="utf-8") as f:
            summaries = {r["course_id"].zfill(2): r for r in csv.DictReader(f)}
    rows = []
    for course_no in range(1, 16):
        idx = course_no - 1
        named = idx < NAME_COUNT
        name = names[idx]["name"] if named else INFERRED_MINIGOLF_NAMES[course_no]
        name_conf = "confirmed" if named else "inferred"
        name_source = (f"SYSTEM 0x{NAME_TABLE + 4 * idx:08X} -> 0x{names[idx]['address']:08X}"
                       if named else "MENU Mini Game text + SYSTEM shop item 'Mini-golf 2'")
        desc = descriptions[idx]
        holes = hole_info(course_no)
        asset = asset_info(course_no)
        course_type = ("18-hole" if holes["playable_holes"] == 18 else
                       "9-hole par-3" if course_no == 13 else
                       "9-hole mini-golf/putting" if course_no >= 14 else
                       "unresolved")
        course_type_conf = "inferred" if course_no >= 13 else "inferred"
        summary = summaries.get(f"{course_no:02d}")
        if not summary or not summary.get("par_total"):
            raise SystemExit(f"course {course_no:02d}: 02-holes summary has no par total")
        if int(summary.get("par_holes", 0)) != holes["playable_holes"]:
            raise SystemExit(f"course {course_no:02d}: par_holes != playable_holes")
        if round_counts["counts"][idx] != holes["playable_holes"]:
            raise SystemExit(
                f"course {course_no:02d}: runtime round count "
                f"{round_counts['counts'][idx]} != playable_holes {holes['playable_holes']}"
            )
        par_total = summary["par_total"]
        par_conf = "confirmed"
        yardage_total = summary["regular_total_yards"] if summary else ""
        yardage_conf = "inferred" if summary else ""
        select_state = ("named course (SYSTEM 0x32BCD0); exact select/unlock pending 10/11" if named
                        else "mini-game only (not in 13-name table)")
        unlock_notes = ("OFFMN password type 3 can unlock courses; default set pending owner 10/11"
                        if named else
                        ("Mini-golf 2 shop item suggests unlock; entry condition pending 07/10"
                         if course_no == 15 else
                         "no password/name entry; default/entry pending 07/10"))
        rows.append({
            "course_id": f"{course_no:02d}",
            "internal_dir": asset["asset_dir"] or f"database/course{course_no:02d}",
            "display_name": name,
            "name_confidence": name_conf,
            "name_source": name_source,
            "description": " ".join(x for x in desc["lines"] if x),
            "description_source": "MENU " + "/".join(f"0x{x:08X}" for x in desc["addresses"]),
            "description_confidence": "inferred",
            "seasons": ",".join(holes["seasons"].keys()),
            "season_hol_counts": json.dumps(holes["seasons"], separators=(",", ":")),
            "hol_files": len(holes["hol_files"]),
            "playable_holes": holes["playable_holes"],
            "holes_confidence": "confirmed",
            "round_hole_count": round_counts["counts"][idx],
            "round_hole_count_source": round_counts["source"],
            "extra_asset": holes["extra_file"],
            "extra_asset_role": "not included in the round hole count; no par row in 02-holes/par-table.csv",
            "extra_asset_confidence": "confirmed (excluded from 0x513370 count and the 1..last loop in FUN_0055b4a0); separate-mode role Unresolved",
            "course_type": course_type,
            "course_type_confidence": course_type_conf,
            "tee_sets": ",".join(tees["sets"]),
            "tee_source": tees["source"],
            "par_total": par_total,
            "par_holes": summary["par_holes"],
            "par_total_confidence": par_conf,
            "yardage_total": yardage_total,
            "yardage_total_confidence": yardage_conf,
            "par_yardage_status": ("Par Confirmed from 02-holes/par-table.csv; Yardage Inferred from "
                                   "02-holes/course-summary.csv regular-hole sum; cup Unresolved"),
            "select_state": select_state,
            "select_confidence": "inferred",
            "unlock_notes": unlock_notes,
            "asset_prefix": asset["bg_prefix"],
            "asset_source": asset["source"],
            "notes": ("19 HOL files = holes 01-18 + one extra asset (hol18); h00 is hole 1; "
                      "round count 18 excludes hol18"
                      if len(holes["hol_files"]) == 19 else
                      "10 HOL files = holes 01-09 + one extra asset (hol09); h00 is hole 1; "
                      "round count 9 excludes hol09"
                      if len(holes["hol_files"]) == 10 else "HOL file count unexpected"),
        })

    out_dir = Path(__file__).resolve().parents[1]
    fields = list(rows[0].keys())
    with (out_dir / "courses.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    (out_dir / "courses.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    with (out_dir / "round-structure.csv").open("w", newline="", encoding="utf-8") as f:
        fields2 = ["course_id", "hol_files", "round_holes", "extra_asset", "extra_asset_role",
                   "extra_asset_confidence", "count_source"]
        w = csv.DictWriter(f, fieldnames=fields2)
        w.writeheader()
        for r in rows:
            w.writerow({
                "course_id": r["course_id"],
                "hol_files": r["hol_files"],
                "round_holes": r["round_hole_count"],
                "extra_asset": r["extra_asset"],
                "extra_asset_role": r["extra_asset_role"],
                "extra_asset_confidence": r["extra_asset_confidence"],
                "count_source": r["round_hole_count_source"],
            })
    print(f"wrote {len(rows)} rows to {out_dir / 'courses.csv'} and courses.json")
    print("names:", ", ".join(r["display_name"] for r in rows))
    print("holes:", ", ".join(f"{r['course_id']}={r['playable_holes']}" for r in rows))
    print("round counts:", ", ".join(f"{r['course_id']}={r['round_hole_count']}" for r in rows))


if __name__ == "__main__":
    main()
