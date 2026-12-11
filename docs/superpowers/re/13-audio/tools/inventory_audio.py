#!/usr/bin/env python3
"""Inventory Hot Shots Golf Fore! audio containers without running the game.

Reads the extracted disc tree, parses every audio XB container with the existing
Easter Eggs/tools/xb_extract.py decoder, and writes:

  audio.csv          one row per bank/track/container group
  audio-summary.csv  counts and bytes by group
  audio-entries.csv  one row per XB entry (auditable entry names/sizes)

No audio payload is written; only names, sizes and SShd/SSsq header facts.
"""
from __future__ import annotations

import csv
import os
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[5]  # docs/superpowers/re/13-audio/tools -> repo root
DISC = REPO / "Full Disassembly" / "01-iso-extraction"
RE = REPO / "docs" / "superpowers" / "re"
sys.path.insert(0, str(REPO / "Easter Eggs" / "tools"))
import xb_extract as xb  # noqa: E402

OUT = HERE.parents[1]


def load_csv(name: str) -> list[dict[str, str]]:
    with (RE / name).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


COURSES = {row["course_id"].strip(): row for row in load_csv("01-courses/courses.csv")}
CHARACTERS = load_csv("03-characters/characters.csv")
CADDIES = load_csv("04-caddies/caddies.csv")

CHAR_BY_CODE: dict[str, dict[str, str]] = {}
for row in CHARACTERS:
    for key in (row.get("voice_folder", ""), Path(row.get("pc_game_dir", "")).name):
        if key:
            CHAR_BY_CODE[key.upper()] = row
CADDIE_BY_CODE = {row["internal_abbrev"].strip().upper(): row for row in CADDIES}


def course_name(course_id: str) -> str:
    row = COURSES.get(course_id.zfill(2))
    return row["display_name"] if row else f"course {course_id}"


def owner_for_course(course_id: str) -> tuple[str, str, str]:
    return ("course", course_id.zfill(2), course_name(course_id))


def owner_for_character(code: str) -> tuple[str, str, str]:
    row = CHAR_BY_CODE.get(code.upper())
    if row:
        return ("character", row["id"], row["name"])
    if code.upper() == "ALL":
        return ("shared", "ALL", "all characters")
    return ("unresolved", code, f"unknown character code {code}")


def owner_for_caddie(code: str) -> tuple[str, str, str]:
    row = CADDIE_BY_CODE.get(code.upper())
    if row:
        return ("caddie", row["id"], row["name"])
    return ("unresolved", code, f"unknown caddie code {code}")


def parse_hd(blob: bytes) -> dict[str, object]:
    """SShd = 12-byte block prefix + magic; capture only fields proven by matching sizes."""
    out: dict[str, object] = {"magic": blob[12:16].decode("latin-1", "replace") if len(blob) >= 16 else ""}
    if len(blob) >= 12:
        out["header_size"] = struct.unpack_from("<I", blob, 0)[0]
        out["body_size"] = struct.unpack_from("<I", blob, 4)[0]
        out["flags"] = struct.unpack_from("<I", blob, 8)[0]
    return out


def parse_sq(blob: bytes) -> dict[str, object]:
    out: dict[str, object] = {"magic": blob[12:16].decode("latin-1", "replace") if len(blob) >= 16 else ""}
    if len(blob) >= 12:
        out["field0"] = struct.unpack_from("<I", blob, 0)[0]
        out["field4"] = struct.unpack_from("<I", blob, 4)[0]
        out["field8"] = struct.unpack_from("<I", blob, 8)[0]
    return out


def read_xb(path: Path) -> list[dict[str, object]]:
    data = path.read_bytes()
    _, entries = xb.parse(data)
    for entry in entries:
        name = entry["name"].lower()
        if name.endswith(".hd") or name.endswith(".sq"):
            blob = xb.read_entry(data, entry)
            entry["header"] = parse_hd(blob) if name.endswith(".hd") else parse_sq(blob)
        entry["suffix"] = name.rsplit(".", 1)[-1] if "." in name else ""
        entry["basename"] = name.replace("\\", "/").rsplit("/", 1)[-1]
    return entries


def classify(entries: list[dict[str, object]]) -> tuple[str, int, int, int, int]:
    hd = [e for e in entries if e["suffix"] == "hd"]
    sq = [e for e in entries if e["suffix"] == "sq"]
    bd = [e for e in entries if e["suffix"] == "bd"]
    fmt = "+".join(x for x, n in (("hd", hd), ("sq", sq), ("bd", bd)) if n) or "unknown"
    body = sum(int(e["size"]) for e in bd)
    return fmt, len(hd), len(sq), len(bd), body


def hd_body_size(entries: list[dict[str, object]]) -> int | None:
    for entry in entries:
        if entry["suffix"] == "hd":
            return int(entry["header"].get("body_size", -1))  # type: ignore[union-attr]
    return None


def bd_size(entries: list[dict[str, object]]) -> int | None:
    for entry in entries:
        if entry["suffix"] == "bd":
            return int(entry["size"])
    return None


def make_row(
    *,
    bank: str,
    group: str,
    path: str,
    entries: list[dict[str, object]],
    owner_type: str,
    owner_id: str,
    owner_name: str,
    variant: str,
    trigger: str,
    trigger_confidence: str,
    notes: str = "",
) -> dict[str, object]:
    fmt, hd, sq, bd, body = classify(entries)
    hd_size = hd_body_size(entries)
    body_size = bd_size(entries)
    match = "" if hd_size is None or body_size is None else "yes" if hd_size == body_size else "no"
    names = [str(e["name"]).replace("\\", "/").rsplit("/", 1)[-1] for e in entries]
    return {
        "bank": bank,
        "group": group,
        "path": path,
        "entries": len(entries),
        "formats": fmt,
        "hd": hd,
        "sq": sq,
        "bd": bd,
        "body_bytes": body,
        "hd_declared_body": "" if hd_size is None else hd_size,
        "bd_entry_size": "" if body_size is None else body_size,
        "hd_body_matches_bd": match,
        "internal_names": ";".join(names[:8]) + (";..." if len(names) > 8 else ""),
        "owner_type": owner_type,
        "owner_id": owner_id,
        "owner_name": owner_name,
        "variant": variant,
        "trigger": trigger,
        "trigger_confidence": trigger_confidence,
        "confidence": "Confirmed bank/format; trigger " + trigger_confidence,
        "notes": notes,
    }


def rows_for_bgm() -> list[dict[str, object]]:
    root = DISC / "SND" / "BGM"
    tracks: dict[str, list[Path]] = defaultdict(list)
    for path in sorted(root.glob("*.XB")):
        key = re.sub(r"_(BD|SQ)$", "", path.stem)
        tracks[key].append(path)
    rows = []
    for key, paths in sorted(tracks.items()):
        entries = []
        for path in paths:
            entries.extend(read_xb(path))
        if key.startswith("C") and key[1:3].isdigit():
            cid = key[1:3]
            variant = key.split("_", 1)[1] if "_" in key else "1"
            ot, oid, on = owner_for_course(cid)
            trigger = f"Course {cid} BGM track {variant} (C{cid}_{variant})"
        elif key == "J_ALL":
            ot, oid, on = ("system", "J_ALL", "system jingle")
            trigger = "Jingle/all-purpose BGM (j_all_bd.xb; loaded by FUN_0055BB50)"
        elif key.startswith("S_"):
            ot, oid, on = ("system", key, "system/menu BGM")
            trigger = f"System/menu BGM track {key} (s_{key[2:]})"
        else:
            ot, oid, on = ("unresolved", key, "unknown BGM track")
            trigger = "Unresolved BGM track"
        rows.append(make_row(
            bank=f"BGM/{key}", group="BGM", path=";".join(str(p.relative_to(DISC)).replace("\\", "/") for p in paths),
            entries=entries, owner_type=ot, owner_id=oid, owner_name=on,
            variant=";".join(p.stem for p in paths), trigger=trigger,
            trigger_confidence="Inferred" if ot != "unresolved" else "Unresolved",
        ))
    return rows


def rows_for_menu_bgm() -> list[dict[str, object]]:
    root = DISC / "MENU" / "M_SND"
    rows = []
    for path in sorted(root.glob("*.XB")):
        entries = read_xb(path)
        hd_names = [str(e["name"]).replace("\\", "/").rsplit("/", 1)[-1] for e in entries if e["suffix"] == "hd"]
        track = hd_names[0].rsplit(".", 1)[0] if hd_names else path.stem.lower()
        duplicate = ""
        if re.fullmatch(r"c\d\d_[12]", track, re.I):
            cid = track[1:3]
            ot, oid, on = owner_for_course(cid)
            variant = track.split("_", 1)[1]
            trigger = f"Menu copy of course {cid} BGM track {variant}"
            duplicate = f"BGM/C{cid}_{variant}"
        elif re.fullmatch(r"s_\d\d", track, re.I):
            ot, oid, on = ("system", track.upper(), "system/menu BGM")
            variant = track[-2:]
            trigger = f"System/menu BGM track {track} (s_{variant})"
        else:
            ot, oid, on = ("unresolved", track, "unknown menu BGM")
            variant = track
            trigger = "Unresolved menu BGM track"
        rows.append(make_row(
            bank=f"MENU_BGM/{path.stem}", group="MENU_BGM",
            path=str(path.relative_to(DISC)).replace("\\", "/"), entries=entries,
            owner_type=ot, owner_id=oid, owner_name=on, variant=variant, trigger=trigger,
            trigger_confidence="Inferred" if ot != "unresolved" else "Unresolved",
            notes=f"internal={track}; duplicate_of={duplicate}" if duplicate else f"internal={track}",
        ))
    return rows


def rows_for_pc_game() -> list[dict[str, object]]:
    root = DISC / "SND" / "PC_GAME"
    rows = []
    for path in sorted(root.glob("*/*.XB")):
        code = path.parent.name.upper()
        match = re.fullmatch(r"(CO|JY|YA|SC|VS)_([A-Z]{3})(\d{2})?\.XB", path.name)
        if not match:
            continue
        kind, file_code, index = match.group(1), match.group(2), match.group(3)
        code = file_code
        ot, oid, on = owner_for_character(code)
        if kind == "CO":
            trigger = "Character course/commentary bank (CO prefix; exact event unresolved)"
            variant = "CO"
        elif kind == "JY":
            trigger = "Character joy/celebration bank (JY prefix; variant numbers in entry names)"
            variant = "JY"
        elif kind == "YA":
            trigger = "Character reaction/yell bank (YA prefix)"
            variant = "YA"
        elif kind == "SC":
            trigger = f"Character shot/result voice cue {index} (SC_{code}{index})"
            variant = f"SC {index}"
        else:
            trigger = f"VS-mode character voice cue {index} (VS_{code}{index})"
            variant = f"VS {index}"
        rows.append(make_row(
            bank=f"PC_GAME/{code}/{path.stem}", group="PC_GAME",
            path=str(path.relative_to(DISC)).replace("\\", "/"), entries=read_xb(path),
            owner_type=ot, owner_id=oid, owner_name=on, variant=variant, trigger=trigger,
            trigger_confidence="Inferred" if ot != "unresolved" else "Unresolved",
        ))
    return rows


def rows_for_honor() -> list[dict[str, object]]:
    rows = []
    for group, root, pattern, owner in (
        ("PC_HONOR", DISC / "SND" / "PC_HONOR", r"HY_([A-Z]{3})([12])\.XB", "character"),
        ("CA_HONOR", DISC / "SND" / "CA_HONOR", r"CY_([A-Z]{3})([123])\.XB", "caddie"),
    ):
        for path in sorted(root.glob("*.XB")):
            match = re.fullmatch(pattern, path.name)
            if not match:
                continue
            code, tier = match.group(1), int(match.group(2))
            ot, oid, on = owner_for_character(code) if owner == "character" else owner_for_caddie(code)
            if owner == "character":
                trigger = f"Honor/award voice tier {tier} (hy_{code.lower()}{tier}.xb)"
            else:
                trigger = f"Caddie voice tier {tier} (cy_{code.lower()}{tier}.xb; love-gated by FUN_0067E2A0)"
            rows.append(make_row(
                bank=f"{group}/{path.stem}", group=group,
                path=str(path.relative_to(DISC)).replace("\\", "/"), entries=read_xb(path),
                owner_type=ot, owner_id=oid, owner_name=on, variant=f"tier {tier}",
                trigger=trigger,
                trigger_confidence="Inferred" if ot != "unresolved" else "Unresolved",
                notes="tier rule: caddie FUN_0067E2A0 selects 1..love+1" if group == "CA_HONOR" else "",
            ))
    return rows


def rows_for_menu_voice() -> list[dict[str, object]]:
    root = DISC / "MENU" / "M_VOICE"
    rows = []
    for path in sorted(root.glob("*.XB")):
        match = re.fullmatch(r"(MEPC|TST)(\d{2})\.XB", path.name)
        if not match:
            continue
        kind, cid = match.group(1), int(match.group(2))
        row = CHARACTERS[cid] if 0 <= cid < len(CHARACTERS) else None
        ot, oid, on = ("character", str(cid), row["name"]) if row else ("unresolved", str(cid), f"character {cid}")
        if kind == "MEPC":
            trigger = "Menu character voice (MEPC menu bank; a/b variants in entries)"
            variant = "MEPC a/b"
        else:
            trigger = "Per-character voice test bundle (TST; 90 entries, debug/sound-test role inferred)"
            variant = "TST bundle"
        rows.append(make_row(
            bank=f"MENU_VOICE/{path.stem}", group="MENU_VOICE",
            path=str(path.relative_to(DISC)).replace("\\", "/"), entries=read_xb(path),
            owner_type=ot, owner_id=oid, owner_name=on, variant=variant, trigger=trigger,
            trigger_confidence="Inferred" if ot != "unresolved" else "Unresolved",
            notes="TST bundles duplicate menu+PC voice entries; runtime trigger unresolved" if kind == "TST" else "",
        ))
    return rows


def rows_for_se() -> list[dict[str, object]]:
    path = DISC / "SND" / "SE" / "MESE1.XB"
    entries = read_xb(path)
    return [make_row(
        bank="SE/MESE1", group="SE", path=str(path.relative_to(DISC)).replace("\\", "/"), entries=entries,
        owner_type="system", owner_id="MESE1", owner_name="menu/common SE bank",
        variant="MESE1", trigger="Menu/common SE bank loaded by FUN_0055BB50 (snd/se/mese1.xb)",
        trigger_confidence="Confirmed" if any("mese1.hd" in str(e["name"]).lower() for e in entries) else "Inferred",
    )]


def main() -> int:
    rows = []
    rows += rows_for_bgm()
    rows += rows_for_menu_bgm()
    rows += rows_for_se()
    rows += rows_for_pc_game()
    rows += rows_for_honor()
    rows += rows_for_menu_voice()
    rows.sort(key=lambda r: (str(r["group"]), str(r["bank"])))

    fields = list(rows[0].keys())
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "audio.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    # One row per entry for auditability.
    entry_rows = []
    for row in rows:
        for path_text in str(row["path"]).split(";"):
            path = DISC / path_text
            if not path.exists():
                continue
            for entry in read_xb(path):
                entry_rows.append({
                    "bank": row["bank"], "path": path_text, "index": entry["index"],
                    "name": entry["name"], "type": entry["type"], "size": entry["size"],
                    "suffix": entry["suffix"],
                    "magic": entry.get("header", {}).get("magic", "") if entry.get("header") else "",
                })
    with (OUT / "audio-entries.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(entry_rows[0].keys()))
        writer.writeheader()
        writer.writerows(entry_rows)

    summary = []
    for group in sorted({str(r["group"]) for r in rows}):
        subset = [r for r in rows if r["group"] == group]
        summary.append({
            "group": group, "banks": len(subset),
            "files": sum(len(str(r["path"]).split(";")) for r in subset),
            "entries": sum(int(r["entries"]) for r in subset),
            "hd": sum(int(r["hd"]) for r in subset), "sq": sum(int(r["sq"]) for r in subset),
            "bd": sum(int(r["bd"]) for r in subset),
            "body_bytes": sum(int(r["body_bytes"]) for r in subset),
            "owners": len({str(r["owner_name"]) for r in subset}),
        })
    with (OUT / "audio-summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    print("wrote", OUT / "audio.csv", len(rows), "bank rows")
    print("wrote", OUT / "audio-entries.csv", len(entry_rows), "entry rows")
    for item in summary:
        print(item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
