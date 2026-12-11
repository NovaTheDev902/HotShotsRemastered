#!/usr/bin/env python3
"""Build the Phase 0 row-level worklists from the owner inventories.

Static only. These are worklists, not completed truth; unresolved fields keep their
`Unresolved` labels from the owner CSVs.
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
RE = HERE.parents[1]


def read(rel: str) -> list[dict[str, str]]:
    with (RE / rel).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name: str, fields: list[str], rows: list[dict[str, str]]) -> None:
    with (HERE / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main() -> int:
    courses = read("01-courses/courses.csv")
    holes = read("02-holes/holes.csv")
    summaries = {r["course_id"].zfill(2): r for r in read("02-holes/course-summary.csv")}
    shape = []
    for r in courses:
        cid = r["course_id"].zfill(2)
        s = summaries.get(cid, {})
        extra = next((h for h in holes
                      if h.get("course_id", "").zfill(2) == cid
                      and h.get("hole_kind") == "extra"), {})
        extra_source = extra.get("source", "")
        extra_id = Path(extra_source).stem if extra_source else \
            f"HOL{cid}{'09' if r['playable_holes'] == '9' else '18'}"
        shape.append({
            "course_id": cid,
            "display_name": r["display_name"],
            "slots": s.get("holes_present", str(r.get("hol_files", ""))),
            "playable_holes": r["playable_holes"],
            "regular_total_yards": s.get("regular_total_yards", r["yardage_total"]),
            "par_total": s.get("par_total", r.get("par_total", "")),
            "par_confidence": "Confirmed from 02-holes/par-table.csv" if s.get("par_total") else "Unresolved",
            "extra_hole_id": extra_id,
            "extra_hole_yards": s.get("extra_hole_yards", ""),
            "round_includes_extra": "No",
            "confidence": ("Confirmed slot/playable count, par, and round exclusion; "
                           "Inferred yardage; extra asset's separate-mode role Unresolved"),
            "source": ("01-courses/round-structure.csv (0x513370); "
                       "GAME FUN_0055B4A0/FUN_0056B3A0; 02-holes/course-summary.csv"),
        })
    write("course-shape.csv", ["course_id", "display_name", "slots", "playable_holes",
                               "regular_total_yards", "par_total", "par_confidence",
                               "extra_hole_id", "extra_hole_yards", "round_includes_extra",
                               "confidence", "source"], shape)

    hole_rows = []
    for r in holes:
        if r.get("present") != "1":
            continue
        par = r.get("par", "")
        hole_rows.append({
            "course": r.get("course_id", "").zfill(2),
            "season": r.get("season", ""),
            "hole": r.get("hole", ""),
            "hole_kind": r.get("hole_kind", ""),
            "par": par,
            "yardage_yards": r.get("yardage_yards", ""),
            "par_confidence": r.get("par_confidence", "Unresolved"),
            "yardage_confidence": r.get("yardage_confidence", ""),
            "confidence": (f"par={r.get('par_confidence', 'Unresolved')}; "
                           f"yardage={r.get('yardage_confidence', 'Unresolved')}"),
            "source": r.get("source", ""),
            "notes": ("par Confirmed from 02-holes/par-table.csv (0x513390)" if par else
                      "extra slot: no par entry in the course table"),
        })
    write("holes-truth.csv", ["course", "season", "hole", "hole_kind", "par",
                              "yardage_yards", "par_confidence", "yardage_confidence",
                              "confidence", "source", "notes"], hole_rows)

    chars = read("03-characters/characters.csv")
    char_rows = []
    for r in chars:
        char_rows.append({
            "id": r.get("id", ""), "name": r.get("name", ""),
            "voice_folder": r.get("voice_folder", ""), "club_type": r.get("club_type", ""),
            "stat_source": r.get("stat_source", "Unresolved"),
            "stat_power": r.get("stat_power", ""), "stat_control": r.get("stat_control", ""),
            "stat_impact": r.get("stat_impact", ""), "stat_spin": r.get("stat_spin", ""),
            "stat_curve_modifier": r.get("stat_curve_modifier", ""),
            "unlock_status": r.get("unlock_status", ""), "ai_profile": r.get("ai_profile", ""),
            "confidence": r.get("confidence", "Unresolved"),
            "source": (f"{r.get('stat_address', '')}; {r.get('stat_source', '')}").strip("; "),
            "notes": ("numeric fields Confirmed at SYSTEM 0x363110; Power/Control names "
                      "Confirmed, Impact/Spin labels Inferred"),
        })
    write("characters-truth.csv", ["id", "name", "voice_folder", "club_type", "stat_source",
                                   "stat_power", "stat_control", "stat_impact", "stat_spin",
                                   "stat_curve_modifier", "unlock_status", "ai_profile",
                                   "confidence", "source", "notes"], char_rows)

    equip = read("05-equipment/equipment.csv")
    equip_rows = []
    for r in equip:
        equip_rows.append({
            "kind": r.get("kind", ""), "id": r.get("id", ""), "name": r.get("name", ""),
            "price_points": r.get("price_points", ""), "shop_id": r.get("shop_id", ""),
            "stats": r.get("stats", "Unresolved"), "confidence": r.get("confidence", ""),
            "source": r.get("evidence", ""),
        })
    write("equipment-truth.csv", ["kind", "id", "name", "price_points", "shop_id", "stats",
                                  "confidence", "source"], equip_rows)

    events = read("09-tournament/events.csv")
    event_rows = []
    for r in events:
        event_rows.append({
            "event_id": r.get("event_id", ""), "title_asset": r.get("title_asset", ""),
            "title_text": r.get("title_text", ""), "stage": r.get("stage", ""),
            "course": r.get("course", ""), "season_setting": r.get("season_setting", ""),
            "tee_setting": r.get("tee_setting", ""), "holes": r.get("holes", ""),
            "index_writer_status": r.get("index_writer_status", "Unresolved"),
            "confidence": r.get("confidence", "Unresolved"),
            "source": r.get("source", ""), "notes": r.get("notes", ""),
        })
    write("events-128.csv", ["event_id", "title_asset", "title_text", "stage", "course",
                             "season_setting", "tee_setting", "holes", "index_writer_status",
                             "confidence", "source", "notes"], event_rows)

    print(f"course-shape={len(shape)} holes={len(hole_rows)} characters={len(char_rows)} "
          f"equipment={len(equip_rows)} events={len(event_rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
