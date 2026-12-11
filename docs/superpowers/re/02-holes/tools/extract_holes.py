#!/usr/bin/env python3
"""Extract the static hole inventory from CRS/SSN*/HOLccHH.XB.

Confirmed formats are documented in ../../schema.md. This tool does not run the game.
It reads the locally extracted disc tree and writes derived CSV/JSON only.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Easter Eggs", "tools"))
import xb_extract as xb  # noqa: E402
import plant_dump as pd  # noqa: E402

CRS = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "CRS")
COURSES = 15
HOLES = 19  # courses 1-12 have a 19th extra hole; courses 13-15 have 10
SEASONS = 4
HMP_HEADER = 16
ENVIR_SIZE = 0xD0
ENVIR_MAGIC = 0x14A
YARD_MUL = 1.0936
YARD_ADD = 0.99999


def u32(data, off):
    return struct.unpack_from("<I", data, off)[0]


def f32(data, off):
    return struct.unpack_from("<f", data, off)[0]


def get_entry(data, entries, predicate):
    for e in entries:
        if predicate(e["name"]):
            return e
    return None


def read_entry(data, entry):
    return xb.read_entry(data, entry)


def parse_hmp(data):
    if len(data) < HMP_HEADER:
        return {"hmp_valid": 0, "hmp_error": "short header"}
    min_x, min_z = f32(data, 0), f32(data, 4)
    width, height = u32(data, 8), u32(data, 12)
    n = width * height
    expected = HMP_HEADER + n * 4 + n
    pad = (-expected) % 16
    if len(data) != expected + pad:
        return {
            "hmp_valid": 0,
            "hmp_error": "size %d != %d (w=%d h=%d pad=%d)" % (len(data), expected + pad, width, height, pad),
            "hmp_min_x": min_x, "hmp_min_z": min_z,
            "hmp_width": width, "hmp_height": height, "hmp_cells": n,
        }
    heights = struct.unpack_from("<%df" % n, data, HMP_HEADER)
    materials = data[HMP_HEADER + 4 * n:HMP_HEADER + 5 * n]
    hist = collections.Counter(materials)
    bits = ";".join("%d:%d" % (bit, sum(1 for m in materials if m & (1 << bit))) for bit in range(8))
    nonzero = sum(1 for h in heights if h != 0.0)
    top = ";".join("%d:%d" % (k, v) for k, v in hist.most_common(8))
    return {
        "hmp_valid": 1,
        "hmp_error": "",
        "hmp_min_x": round(min_x, 4),
        "hmp_min_z": round(min_z, 4),
        "hmp_width": width,
        "hmp_height": height,
        "hmp_cells": n,
        "hmp_pad": pad,
        "hmp_height_min": round(min(heights), 4),
        "hmp_height_max": round(max(heights), 4),
        "hmp_height_nonzero": nonzero,
        "hmp_material_codes": len(hist),
        "hmp_material_top": top,
        "hmp_material_bits": bits,
    }


def parse_envir(data):
    if len(data) != ENVIR_SIZE or u32(data, 0) != ENVIR_MAGIC:
        return {
            "envir_valid": 0,
            "envir_error": "size %d magic 0x%x" % (len(data), u32(data, 0) if len(data) >= 4 else 0),
        }
    records = []
    for i in range(4):
        records.append(tuple(round(v, 4) for v in struct.unpack_from("<4f", data, 0x10 + 16 * i)))
    lengths = []
    for r in records:
        if r[3] != 0.0 and r[3] not in lengths:
            lengths.append(r[3])
    return {
        "envir_valid": 1,
        "envir_error": "",
        "envir_size": len(data),
        "envir_magic": "0x%x" % u32(data, 0),
        "envir_records": 4,
        "envir_record0": ";".join("%g" % v for v in records[0]),
        "envir_record1": ";".join("%g" % v for v in records[1]),
        "envir_record2": ";".join("%g" % v for v in records[2]),
        "envir_record3": ";".join("%g" % v for v in records[3]),
        "envir_length_candidates": ";".join("%g" % v for v in lengths),
        "envir_length_m": lengths[0] if lengths else "",
    }


def parse_plant(data, entries):
    plant_e = get_entry(data, entries, lambda n: "\\plant\\plant_" in n.lower() or "\\plant\\" in n.lower() and n.lower().endswith(".dat") and "plant_" in n.lower())
    entry_e = get_entry(data, entries, lambda n: "\\plant\\entry_" in n.lower())
    if plant_e is None or entry_e is None:
        return {"plant_valid": 0, "plant_records": 0, "plant_categories": ""}
    plant = read_entry(data, plant_e)
    lines = read_entry(data, entry_e).decode("latin-1", "replace").splitlines()
    recs = pd.parse_records(plant, pd.build_slots(lines))
    cats = collections.Counter(r["category"] for r in recs)
    return {
        "plant_valid": 1,
        "plant_records": len(recs),
        "plant_categories": ";".join("%s:%d" % (k, v) for k, v in sorted(cats.items())),
    }


def parse_grd(path):
    if not os.path.exists(path):
        return {"grd_valid": 0, "grd_entries": 0, "grd_mdl": 0, "grd_mti": 0}
    d = open(path, "rb").read()
    _, entries = xb.parse(d)
    names = [e["name"].lower() for e in entries]
    return {
        "grd_valid": 1,
        "grd_entries": len(entries),
        "grd_mdl": sum(1 for n in names if n.endswith(".mdl")),
        "grd_mti": sum(1 for n in names if n.endswith(".mti")),
    }


def slot_kind(course, hole):
    """A 19th slot for 1-12, or a 10th slot for 13-15, is the extra asset."""
    return "extra" if hole == (18 if course <= 12 else 9) else "regular"


def load_par_table(path):
    if not os.path.exists(path):
        raise SystemExit(f"required par table missing: {path}")
    with open(path, encoding="utf-8") as f:
        table = {(r["course_id"], r["hole"]): r for r in csv.DictReader(f)}
    if len(table) != 243:
        raise SystemExit(f"par table has {len(table)} rows, expected 243")
    for row in table.values():
        try:
            par = int(row.get("par", ""))
        except (TypeError, ValueError):
            raise SystemExit(f"non-integer par in par-table: {row!r}")
        if not 3 <= par <= 6:
            raise SystemExit(f"par out of range in par-table: {row!r}")
    return table


def extract_one(season, course, hole, path, par_table=None):
    d = open(path, "rb").read()
    _, entries = xb.parse(d)
    hmp_e = get_entry(d, entries, lambda n: n.lower().endswith(".hmp"))
    env_e = get_entry(d, entries, lambda n: "\\plant\\envir_" in n.lower())
    row = {
        "season": season,
        "course_id": course,
        "hole": hole + 1,
        "hole_index": hole,
        "hole_kind": slot_kind(course, hole),
        "source": path.replace(ROOT + os.sep, "").replace("\\", "/"),
        "present": 1,
        "entry_count": len(entries),
        "hmp_entry": os.path.basename(hmp_e["name"]) if hmp_e else "",
        "envir_entry": os.path.basename(env_e["name"]) if env_e else "",
        "course_hole_count": 19 if course <= 12 else 10,
        "tee_status": "Candidate: four 16-byte envir records; fourth float is length, first three floats' axis/transform unproven",
        "cup_status": "Confirmed: first five category-7 targets are cup indices 0..4; 0x6CDABC selects one per hole (FUN_0055B4A0 LCG seed 0x51BCD8, SYSTEM FUN_002E9CD0 writes pin position)",
        "hazard_status": "Partial: material 4 green, 27 fairway, 2 rough, 1 tee/path inferred; codes 5/11/12 unresolved; FUN_00557510 raw mapping confirmed",
        "handicap_status": "Unresolved: no static per-hole handicap table found",
    }
    row.update(parse_grd(path.replace("HOL", "GRD")))
    if hmp_e:
        row.update(parse_hmp(read_entry(d, hmp_e)))
    else:
        row.update({"hmp_valid": 0, "hmp_error": "no .hmp entry"})
    if env_e:
        env = parse_envir(read_entry(d, env_e))
        row.update(env)
        m = env.get("envir_length_m")
        if isinstance(m, (int, float)) and m:
            row["yardage_m"] = round(float(m), 3)
            row["yardage_yards"] = int(float(m) * YARD_MUL + YARD_ADD)
        else:
            row["yardage_m"] = ""
            row["yardage_yards"] = ""
    else:
        row.update({"envir_valid": 0, "envir_error": "no envir entry", "yardage_m": "", "yardage_yards": ""})
    # Known HUD checkpoint: Mt. Sakura hole 1 is PAR4 404y (M1 frame.png).
    if course == 1 and hole == 0:
        row["known_par"] = 4
        row["known_yardage"] = 404
        row["par"] = 4
        row["par_confidence"] = "Confirmed"
        row["par_source"] = "M1 HUD frame.png: PAR4"
        row["yardage_match"] = "match" if row.get("yardage_yards") == 404 else "mismatch"
        row["yardage_confidence"] = "Confirmed" if row.get("yardage_yards") == 404 else "Unresolved"
    else:
        row["known_par"] = ""
        row["known_yardage"] = ""
        row["par"] = ""
        row["par_confidence"] = "Unresolved"
        row["par_source"] = ""
        row["yardage_match"] = ""
        row["yardage_confidence"] = "Inferred" if row.get("yardage_yards") != "" else "Unresolved"
    par = (par_table or {}).get((str(course), str(row["hole"])))
    if par and row["hole_kind"] == "regular":
        row["par"] = par["par"]
        row["par_confidence"] = par["confidence"]
        row["par_source"] = par["source"]
    row.update(parse_plant(d, entries))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "..", "holes.csv"))
    ap.add_argument("--presence", default=os.path.join(HERE, "..", "presence.csv"))
    ap.add_argument("--summary", default=os.path.join(HERE, "..", "summary.json"))
    ap.add_argument("--season", type=int, action="append", help="restrict to season(s)")
    args = ap.parse_args()
    par_table = load_par_table(os.path.join(HERE, "..", "par-table.csv"))
    seasons = args.season if args.season is not None else list(range(SEASONS))
    rows = []
    missing = []
    for season in seasons:
        for course in range(1, COURSES + 1):
            for hole in range(HOLES):
                path = os.path.join(CRS, "SSN%d" % season, "HOL%02d%02d.XB" % (course, hole))
                if not os.path.exists(path):
                    missing.append((season, course, hole + 1))
                    continue
                try:
                    rows.append(extract_one(season, course, hole, path, par_table))
                except Exception as exc:
                    rows.append({
                        "season": season, "course_id": course, "hole": hole + 1,
                        "hole_index": hole, "hole_kind": slot_kind(course, hole),
                        "present": 1, "source": path.replace(ROOT + os.sep, ""),
                        "hmp_valid": 0, "hmp_error": "exception: %s" % exc,
                    })
    # Fill the absent course/season/hole rows so the CSV is one row per possible hole.
    present = {(r["season"], r["course_id"], r["hole_index"]) for r in rows}
    for season in seasons:
        for course in range(1, COURSES + 1):
            for hole in range(HOLES):
                if (season, course, hole) not in present:
                    rows.append({
                        "season": season, "course_id": course, "hole": hole + 1,
                        "hole_index": hole, "hole_kind": slot_kind(course, hole),
                        "present": 0, "source": "",
                        "hmp_valid": 0, "hmp_error": "file missing",
                    })
    expected_par_keys = {(str(course), str(hole))
                         for course in range(1, COURSES + 1)
                         for hole in range(1, (19 if course <= 12 else 10))}
    if set(par_table) != expected_par_keys:
        raise SystemExit("par-table keys do not cover exactly the 243 playable holes")
    regular_present = [r for r in rows if r.get("present") == 1 and
                       r.get("hole_kind") == "regular"]
    if any(not r.get("par") for r in regular_present):
        raise SystemExit("a regular present hole has no confirmed par")
    if any(r.get("par") for r in rows if r.get("hole_kind") == "extra" or
           r.get("present") == 0):
        raise SystemExit("an extra or absent row received a par")
    if len(seasons) == SEASONS and len(regular_present) != 918:
        raise SystemExit(f"regular present rows={len(regular_present)}, expected 918")
    rows.sort(key=lambda r: (r["season"], r["course_id"], r["hole_index"]))
    fieldnames = []
    for r in rows:
        for k in r:
            if k not in fieldnames:
                fieldnames.append(k)
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)
    with open(args.presence, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["season", "course_id", "hole", "present", "source"])
        for r in rows:
            w.writerow([r["season"], r["course_id"], r["hole"], r["present"], r["source"]])
    summary = {
        "rows": len(rows),
        "present": sum(1 for r in rows if r.get("present")),
        "missing": sum(1 for r in rows if not r.get("present")),
        "valid_hmp": sum(1 for r in rows if r.get("hmp_valid")),
        "valid_envir": sum(1 for r in rows if r.get("envir_valid")),
        "plants": sum(1 for r in rows if r.get("plant_valid")),
        "par_confirmed": sum(1 for r in rows if r.get("par")),
        "par_unresolved": sum(1 for r in rows if r.get("par_confidence") == "Unresolved"),
        "extra_rows": sum(1 for r in rows if r.get("hole_kind") == "extra"),
        "extra_present": sum(1 for r in rows if r.get("hole_kind") == "extra" and r.get("present")),
        "by_season": {str(s): sum(1 for r in rows if r["season"] == s and r.get("present")) for s in seasons},
        "by_course": {str(c): sum(1 for r in rows if r["course_id"] == c and r.get("present")) for c in range(1, COURSES + 1)},
        "missing_course_season": [
            {"season": s, "course_id": c, "holes": sorted(r["hole"] for r in rows if r["season"] == s and r["course_id"] == c and not r.get("present"))}
            for s in seasons for c in range(1, COURSES + 1)
            if any(not r.get("present") for r in rows if r["season"] == s and r["course_id"] == c)
        ],
        "yardage_confirmed": [r for r in rows if r.get("yardage_confidence") == "Confirmed"],
    }
    with open(args.summary, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps({k: summary[k] for k in ("rows", "present", "missing", "valid_hmp",
                                             "valid_envir", "plants", "par_confirmed",
                                             "par_unresolved", "extra_rows", "extra_present",
                                             "by_season")}, indent=2))


if __name__ == "__main__":
    main()
