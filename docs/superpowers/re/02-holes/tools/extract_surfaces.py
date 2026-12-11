#!/usr/bin/env python3
"""Derive pin/cup candidates and HMP surface evidence from HOL files.

Static only: reads the local extracted disc tree through the existing XB and
plant decoders. It does not run the game or write into the extracted tree.

World transform and HMP consumer evidence (GAME):
  FUN_00575500  builds the .HMP path and calls the grid loader with cell size
                1.3 for regular courses, 0.5 when FUN_0056fd90(course) is true.
  FUN_0053ed40  loads/builds the grid:
                grid +0x00 f32 minX, +0x04 f32 minZ,
                +0x08 u32 width, +0x0C u32 height,
                +0x10 f32[width*height] heights,
                then u8[width*height] materials.
  FUN_0053f5d0  X = minX + col*cell, Z = minZ + row*cell;
                bilinear height from +0x20, nearest material from +0x24.
  FUN_00557510  maps a material byte to the game's lie/result code.

The target marker records are plant category 7. For every such record we
sample the HMP at its X/Z. The game keeps those records in encounter order and
stores the first five as cup candidates. GAME FUN_0055B4A0 fills one 0-4 cup
index per hole from an LCG seeded by 0x51BCD8; FUN_0055BB50 copies the active
player's index to 0x6CDABC; SYSTEM FUN_002E9CD0 selects that array index and
writes the pin transform. The index is random per round, so the five records are
Confirmed candidates but the selected cup is Inferred.
"""
import argparse
import collections
import csv
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Easter Eggs", "tools"))
import plant_dump as pd  # noqa: E402
import xb_extract as xb  # noqa: E402

CRS = os.path.join(ROOT, "Full Disassembly", "01-iso-extraction", "CRS")
CELL = 1.3
# GAME FUN_0056FD90 returns the second byte of the 0x513370 table; the four
# saved dumps agree that courses 14 and 15 have variants 1/2, selecting 0.5 m.
CELL_BY_COURSE = {14: 0.5, 15: 0.5}
HMP_HEADER = 16

# FUN_00557510: material byte -> lie/result code. The low codes are the
# randomized branches; a range is recorded where the function uses RNG.
LIE_CODES = {
    0x00: "0x14",
    0x01: "0x03-0x06",
    0x02: "0x08-0x0b",
    0x04: "0x02",
    0x05: "0x0c-0x0e",
    0x0b: "0x01",
    0x0c: "0x12",
    0x0d: "0x10-0x11",
    0x0e: "0x13",
    0x0f: "0x02",
    0x10: "0x02",
    0x15: "0x14",
    0x16: "0x15",
    0x17: "0x16",
    0x18: "0x17",
    0x19: "0x18",
    0x1a: "0x19",
    0x1b: "0x1a",
    0x1c: "0x1c",
    0x1d: "0x1d",
    0x1f: "0x1e",
    0x20: "0x1f",
    0x21: "0x20",
    0x22: "0x21",
    0x2b: "0x07",
    0x2e: "0x1b",
    0x2f: "0x22",
    0x30: "0x23",
}
# Only label a material when there is direct evidence beyond the byte itself.
SURFACE_LABELS = {
    0x00: ("void / outside playable surface", "Inferred",
           "height 0 and no playable footprint outside the hole; also used as empty space"),
    0x01: ("tee box", "Inferred",
           "compact cluster at the player start / world origin on course 01 hole 01"),
    0x02: ("rough", "Inferred",
           "dominant non-fairway surface across every hole"),
    0x04: ("green", "Inferred",
           "all five course 01 hole 01 pin candidates and their exact marker heights lie on this code"),
    0x1b: ("fairway", "Inferred",
            "long, narrow playable corridor between tee and green; course 01 hole 01"),
}
UNRESOLVED = {
    0x05: "small cluster beside the course 01 hole 01 green; bunker/water/fringe not distinguished",
    0x0b: "small cluster on the course 01 hole 01 green; bunker/collar not distinguished",
    0x0c: "long narrow strip through course 01 hole 01; cart path vs OB vs water not distinguished",
}


def entry(data, entries, suffix):
    for e in entries:
        if e["name"].lower().endswith(suffix):
            return xb.read_entry(data, e)
    return None


def load_hmp(data):
    if data is None or len(data) < HMP_HEADER:
        return None
    min_x, min_z, width, height = struct.unpack_from("<ffII", data, 0)
    n = width * height
    heights = struct.unpack_from("<%df" % n, data, HMP_HEADER)
    materials = data[HMP_HEADER + 4 * n:HMP_HEADER + 5 * n]
    return min_x, min_z, width, height, heights, materials


def cell_at(grid, x, z, cell=CELL):
    min_x, min_z, width, height, heights, materials = grid
    fx = (x - min_x) / cell
    fz = (z - min_z) / cell
    ix, iz = int(fx), int(fz)
    if ix < 0 or iz < 0 or ix >= width or iz >= height:
        return None
    material = materials[ix * height + iz]
    return ix, iz, material, heights[ix * height + iz]


def bilinear_height(grid, x, z, cell=CELL):
    min_x, min_z, width, height, heights, _ = grid
    fx = (x - min_x) / cell
    fz = (z - min_z) / cell
    ix, iz = int(fx), int(fz)
    if ix < 0 or iz < 0 or ix >= width - 1 or iz >= height - 1:
        return None
    tx, tz = fx - ix, fz - iz
    h00 = heights[ix * height + iz]
    h10 = heights[(ix + 1) * height + iz]
    h01 = heights[ix * height + iz + 1]
    h11 = heights[(ix + 1) * height + iz + 1]
    return ((1 - tx) * (1 - tz) * h00 + tx * (1 - tz) * h10 +
            (1 - tx) * tz * h01 + tx * tz * h11)


def present_files():
    for season in range(4):
        directory = os.path.join(CRS, "SSN%d" % season)
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            if name.startswith("HOL") and name.upper().endswith(".XB"):
                yield season, os.path.join(directory, name)


def parse_hole(path):
    data = open(path, "rb").read()
    _, entries = xb.parse(data)
    return data, entries, load_hmp(entry(data, entries, ".hmp"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pin-out", default=os.path.join(HERE, "..", "pin-candidates.csv"))
    ap.add_argument("--surface-out", default=os.path.join(HERE, "..", "surface-map.csv"))
    ap.add_argument("--envir-out", default=os.path.join(HERE, "..", "envir-records.csv"))
    ap.add_argument("--proof-out", default=os.path.join(HERE, "..", "world-transform.json"))
    args = ap.parse_args()

    pin_rows = []
    envir_rows = []
    surface_cells = collections.Counter()
    surface_holes = collections.Counter()
    surface_min = {}
    surface_max = {}
    grid_cells = collections.Counter()
    grid_holes = collections.Counter()
    target_count = 0
    green_target_count = 0
    cup_candidate_count = 0
    cup_candidate_holes = set()
    height_matches = 0
    height_checked = 0
    max_green_error = 0.0
    holes = 0
    green_candidate_rows = set()

    for season, path in present_files():
        base = os.path.basename(path)
        try:
            course = int(base[3:5])
            hole_index = int(base[5:7])
        except ValueError:
            continue
        data, entries, grid = parse_hole(path)
        if grid is None:
            continue
        cell = CELL_BY_COURSE.get(course, CELL)
        holes += 1
        # Full-grid material census, independent of the target-marker sample.
        for code in set(grid[5]):
            grid_cells[code] += grid[5].count(code)
            grid_holes[code] += 1
        plant = None
        for e in entries:
            if "\\plant\\plant_" in e["name"].lower():
                plant = xb.read_entry(data, e)
                break
        envir = entry(data, entries, "envir_c%02d_h%02d.dat" % (course, hole_index))
        if envir and len(envir) >= 0x50:
            for slot in range(4):
                x, y, z, length = struct.unpack_from("<4f", envir, 0x10 + 16 * slot)
                envir_rows.append({
                    "season": season, "course_id": course, "hole": hole_index + 1,
                    "hole_index": hole_index, "record": slot,
                    "x": round(x, 4), "y": round(y, 4), "z": round(z, 4),
                    "length_m": round(length, 4),
                    "length_yards": int(length * 1.0936 + 0.99999) if length else "",
                    "confidence": "Candidate",
                    "source": path.replace(ROOT + os.sep, "").replace("\\", "/"),
                })
        if plant is None:
            continue

        records = pd.parse_records(plant, {})
        target_index = 0
        for r in records:
            if r["category"] != "marker:target":
                continue
            target_count += 1
            sample = cell_at(grid, r["x"], r["z"], cell)
            if sample is None:
                # Keep the five-record ordering even if a marker falls outside
                # the HMP grid; the selection index is array order, not material.
                if target_index < 5:
                    cup_candidate_count += 1
                    cup_candidate_holes.add((season, course, hole_index + 1))
                    pin_rows.append({
                        "season": season, "course_id": course, "hole": hole_index + 1,
                        "hole_index": hole_index,
                        "hole_kind": "extra" if hole_index == (18 if course <= 12 else 9) else "regular",
                        "cup_index": target_index, "plant_record": r["rec"],
                        "plant_id": r["id"], "plant_sub": r["sub"], "category": r["category"],
                        "x": round(r["x"], 4), "y": round(r["y"], 4), "z": round(r["z"], 4),
                        "hmp_material": "", "hmp_height": "", "bilinear_height": "",
                        "height_error": "", "confidence": "Confirmed record; Unresolved HMP sample",
                        "selection_status": "Candidate index %d; round cup index is 0x6CDABC (0..4)" % target_index,
                        "source": path.replace(ROOT + os.sep, "").replace("\\", "/"),
                    })
                target_index += 1
                continue
            _, _, material, cell_height = sample
            surface_cells[material] += 1
            surface_min[material] = min(surface_min.get(material, cell_height), cell_height)
            surface_max[material] = max(surface_max.get(material, cell_height), cell_height)
            sampled_height = bilinear_height(grid, r["x"], r["z"], cell)
            if target_index < 5:
                cup_candidate_count += 1
                cup_candidate_holes.add((season, course, hole_index + 1))
                error = abs(sampled_height - r["y"]) if sampled_height is not None else ""
                pin_rows.append({
                    "season": season, "course_id": course, "hole": hole_index + 1,
                    "hole_index": hole_index,
                    "hole_kind": "extra" if hole_index == (18 if course <= 12 else 9) else "regular",
                    "cup_index": target_index, "plant_record": r["rec"],
                    "plant_id": r["id"], "plant_sub": r["sub"], "category": r["category"],
                    "x": round(r["x"], 4), "y": round(r["y"], 4), "z": round(r["z"], 4),
                    "hmp_material": material,
                    "hmp_height": round(cell_height, 4),
                    "bilinear_height": round(sampled_height, 4) if sampled_height is not None else "",
                    "height_error": round(error, 5) if error != "" else "",
                    "confidence": "Confirmed record; Inferred round selection",
                    "selection_status": ("Candidate index %d of 0..4; selected only when "
                                         "0x6CDABC == %d (FUN_0055B4A0/0x0055B4A0)" %
                                         (target_index, target_index)),
                    "source": path.replace(ROOT + os.sep, "").replace("\\", "/"),
                })
            target_index += 1
            if material != 4:
                continue
            green_target_count += 1
            green_candidate_rows.add((season, course, hole_index + 1))
            if sampled_height is not None:
                error = abs(sampled_height - r["y"])
                height_checked += 1
                if error < 0.05:
                    height_matches += 1
                max_green_error = max(max_green_error, error)

    # Material counts use only target markers above, not the whole grid. The
    # separate holes.csv already carries the full-grid histograms.
    surface_rows = []
    for code in sorted(set(grid_cells) | set(surface_cells)):
        label, confidence, evidence = SURFACE_LABELS.get(
            code, ("unresolved material", "Unresolved",
                   UNRESOLVED.get(code, "no address-backed semantic label located")))
        code_targets = surface_cells.get(code, 0)
        surface_rows.append({
            "material_code": code,
            "grid_cells": grid_cells.get(code, 0),
            "grid_holes": grid_holes.get(code, 0),
            "target_markers": code_targets,
            "target_height_min": round(surface_min[code], 4) if code_targets else "",
            "target_height_max": round(surface_max[code], 4) if code_targets else "",
            "surface_label": label,
            "confidence": confidence,
            "lie_code": LIE_CODES.get(code, ""),
            "evidence": evidence,
        })

    for name, rows, fields in (
        (args.pin_out, pin_rows,
         ["season", "course_id", "hole", "hole_index", "hole_kind", "cup_index",
          "plant_record", "plant_id", "plant_sub", "category", "x", "y", "z",
          "hmp_material", "hmp_height", "bilinear_height", "height_error",
          "confidence", "selection_status", "source"]),
        (args.surface_out, surface_rows,
         ["material_code", "grid_cells", "grid_holes", "target_markers",
          "target_height_min", "target_height_max", "surface_label", "confidence",
          "lie_code", "evidence"]),
        (args.envir_out, envir_rows,
         ["season", "course_id", "hole", "hole_index", "record", "x", "y", "z",
          "length_m", "length_yards", "confidence", "source"]),
    ):
        with open(name, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    proof = {
        "cell_size_m": CELL,
        "cell_size_by_course": {str(k): v for k, v in sorted(CELL_BY_COURSE.items())},
        "holes_scanned": holes,
        "cup_candidates": cup_candidate_count,
        "cup_candidate_holes": len(cup_candidate_holes),
        "cup_index_min": 0,
        "cup_index_max": 4,
        "cup_index_source": "GAME FUN_0055B4A0 @0x55B4A0: LCG seed 0x51BCD8, ((rand>>16 & 0x7fff)*5)>>15",
        "cup_selector": "GAME FUN_0055BB50 copies 0x6CDDF0[hole] to 0x6CDABC; SYSTEM FUN_002E9CD0 selects category-7 record[index]",
        "present_rows_with_green_target_marker": len(green_candidate_rows),
        "present_rows_without_green_target_marker": holes - len(green_candidate_rows),
        "target_markers": target_count,
        "green_target_markers": green_target_count,
        "grid_material_cells": dict(sorted(grid_cells.items())),
        "grid_material_holes": dict(sorted(grid_holes.items())),
        "green_height_checked": height_checked,
        "green_height_matches_0_05m": height_matches,
        "green_height_match_ratio": round(height_matches / height_checked, 6) if height_checked else 0,
        "green_height_max_error_m": round(max_green_error, 6),
        "evidence": {
            "loader": "GAME FUN_00575500 @0x575500 (path and cell size)",
            "grid_builder": "GAME FUN_0053ed40 @0x53ED40 (minX/minZ/width/height/heights/materials)",
            "query": "GAME FUN_0053f5d0 @0x53F5D0 (bilinear height + nearest material)",
            "material_to_lie": "GAME FUN_00557510 @0x557510",
            "pin_model": "GAME FUN_00541260 @0x541260 loads data/ge/flag/crs%d/pin.mdl",
            "pin_caller": "SYSTEM FUN_002e6bb0 @0x2E6BB0 stores the pin object at course+0x13c",
            "cup_selector": "SYSTEM FUN_002e9cd0 @0x2E9CD0 selects category-7 record[0x6CDABC], raycasts +0x100, writes pin node +0x110..+0x11C",
            "cup_index_init": "GAME FUN_0055b4a0 @0x55B4A0 fills 0x6CDDF0[hole] with an LCG value in 0..4",
        },
    }
    with open(args.proof_out, "w", encoding="utf-8") as f:
        json.dump(proof, f, indent=2)
        f.write("\n")
    print("holes=%d target=%d green=%d cup_candidates=%d/%d heights=%d/%d max_error=%.4f" % (
        holes, target_count, green_target_count, cup_candidate_count,
        len(cup_candidate_holes), height_matches, height_checked, max_green_error))


if __name__ == "__main__":
    main()
