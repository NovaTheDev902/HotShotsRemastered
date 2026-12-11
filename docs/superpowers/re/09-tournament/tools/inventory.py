#!/usr/bin/env python3
"""Static tournament-layer inventory for Hot Shots Golf Fore! (SCUS-97401).

No game execution. Reads the extracted disc tree, the tracked decompilation
metadata, the existing RDRAM dumps, and the password table. Writes the owner
CSVs next to this tool's parent directory.

Evidence map
  SYSTEM load 0x22CC80
    0x32BD90  10 X char*  Tourney Stage names (Rookie..King)
    0x32BCD0  13 X char*  selectable course names
    0x3657E8  first rank string ("Rookie")
  MENU load 0x53CD80
    0x554E48  mode description pointers; [0] = Tournament description
    0x555EE0  message pointer table; 150 = "The Tourney Stage was downed."
  GAME load 0x53CD80
    0x6CB0B8..0x6CB2B8  result / unlock message strings
    0x6CAE10  "game/pvmnt%03d.xb"
    0x6CAE30  "data/msg/prvw/Zenkoku_Title/sztitle_%03d.tm2"
    0x6CAD10  "result/item/%03d.xb"
    0x6CAD90  "result/banner/rank_%02d.xb"
    0x6CAC10  "data/result/cup.MDL" (trophy)
  OFFMN load 0x55FB80
    0x5BF7E0  password record XKWGFZ, type 6 (stage down)

Critical mode distinction:
  0x51BC91 is the round-mode byte used throughout GAME. FUN_00662190 only
  loads game/pvmnt%03d.xb when it is 6. The saved tourcshot2/tourdown2 dumps
  read 2 (1P stroke) and tourtee reads 0 at its pre-round board; none is a
  captured Tournament (6). Therefore 0x51BACC=0 in those dumps is a default,
  not proof that event 0 is the Rookie tournament.

Event-index status (static): a MIPS64/R5900 literal-address scan over
SYSTEM/MENU/GAME/MOVIE/OFFMN/ONMN finds 14 reads and only two writes in
0x51BAC0..0x51BB20; both writes target the separate 0x51BB20 field.  0x51BACC
has two readers and no writer.  The 0x58-byte record is cleared at 0x51BAC0 by
SYSTEM FUN_002E1A30, but no scalar or literal record-copy destination restores
the index.  See ../event-index.md and ../event-index-access.csv.
"""
from __future__ import annotations

import csv
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parents[1]
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
SYSTEM = DISC / "ZZBIN" / "SYSTEM.BIN"
MENU = DISC / "ZZBIN" / "MENU.BIN"
GAME = DISC / "ZZBIN" / "GAME.BIN"
PVMNT = DISC / "GAME"
CUP = DISC / "GE" / "CUP"
DUMPS = [
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourcshot2.rdram",
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourdown2.rdram",
    ROOT / "port" / "work" / "clean" / "tour-shot2-20261207" / "tourtee.rdram",
]

SYS_LOAD = 0x22CC80
MENU_LOAD = 0x53CD80
GAME_LOAD = 0x53CD80

RANK_TABLE = 0x32BD90
COURSE_TABLE = 0x32BCD0
STAGE_COUNT = 10


def cstr(blob: bytes, load: int, addr: int) -> str:
    off = addr - load
    if off < 0 or off >= len(blob):
        return ""
    end = blob.find(b"\0", off)
    if end < 0:
        end = len(blob)
    return blob[off:end].decode("latin-1", errors="replace")


def ptr_table(blob: bytes, load: int, base: int, count: int) -> list[tuple[int, str]]:
    out = []
    for i in range(count):
        addr = struct.unpack_from("<I", blob, base - load + 4 * i)[0]
        out.append((addr, cstr(blob, load, addr)))
    return out


def read_state(path: Path) -> dict | None:
    if not path.exists():
        return None
    with path.open("rb") as fh:
        fh.seek(0x51BACC)
        block = fh.read(0x51BEE8 - 0x51BACC)
    if len(block) < 0x51BEE8 - 0x51BACC:
        return None
    u8 = lambda a: block[a - 0x51BACC]
    u32 = lambda a: struct.unpack_from("<I", block, a - 0x51BACC)[0]
    return {
        "dump": path.name,
        "mode_51bc91": u8(0x51BC91),
        "round_kind_51bc92": u8(0x51BC92),
        "players_51bc93": u8(0x51BC93),
        "event_index_51bacc": u32(0x51BACC),
        "course_setting_51bcd0": u8(0x51BCD0),
        "setting_51bcd1": u8(0x51BCD1),
        "season_setting_51bcd2": u8(0x51BCD2),
        "setting_51bcd3": u8(0x51BCD3),
        "setting_51bcd4": u8(0x51BCD4),
        "holes_51bce1": u8(0x51BCE1),
        "stage_51be9c": u8(0x51BE9C),
    }


def write_csv(name: str, fieldnames: list[str], rows: list[dict]) -> None:
    path = OUT / name
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def main() -> int:
    for path in (SYSTEM, MENU, GAME):
        if not path.exists():
            raise SystemExit(f"missing {path}")
    sys.path.insert(0, str(ROOT / "Easter Eggs" / "tools"))
    import xb_extract as xb

    system = SYSTEM.read_bytes()
    menu = MENU.read_bytes()
    ranks = ptr_table(system, SYS_LOAD, RANK_TABLE, STAGE_COUNT)
    courses = ptr_table(system, SYS_LOAD, COURSE_TABLE, 13)
    tour_desc = cstr(menu, MENU_LOAD, 0x556C20).lstrip("\x07Z")
    stage_down = cstr(menu, MENU_LOAD, 0x55EB60)
    states = [s for s in (read_state(p) for p in DUMPS) if s]

    # 0. Dump states: proves whether a Tournament capture exists.
    write_csv(
        "dump-states.csv",
        [
            "dump",
            "mode_51bc91",
            "round_kind_51bc92",
            "players_51bc93",
            "event_index_51bacc",
            "course_setting_51bcd0",
            "setting_51bcd1",
            "season_setting_51bcd2",
            "setting_51bcd3",
            "setting_51bcd4",
            "holes_51bce1",
            "stage_51be9c",
            "tournament_mode",
        ],
        [
            {
                **s,
                "tournament_mode": "yes (mode 6)" if s["mode_51bc91"] == 6 else "no",
            }
            for s in states
        ],
    )

    # 1. Tourney Stages.
    tournaments = []
    for i, (rank_addr, name) in enumerate(ranks):
        next_name = ranks[i + 1][1] if i + 1 < len(ranks) else ""
        previous = ranks[i - 1][1] if i > 0 else ""
        entry = (
            "Available from a new profile (stage 0)"
            if i == 0
            else f"Pass the {name} Stage Trial (available at {previous})"
        )
        rewards = (
            "Stage promotion; points/shop/items; "
            + (f"unlock the {next_name} Stage Trial" if next_name else "final stage")
        )
        tournaments.append(
            {
                "stage_index": i,
                "stage_name": name,
                "next_stage": next_name,
                "format": "18-hole stroke (from MENU 0x556C20)",
                "holes": 18,
                "field": "1 human + CPU slots (cRam0051bc93: 1 in the 1P dump, 3 in the 3P stroke board); Tournament field not captured",
                "entry": entry,
                "rewards": rewards,
                "unlocks": (f"{next_name} Stage Trial" if next_name else "career completion"),
                "source": f"SYSTEM 0x{rank_addr:08X} (table 0x{RANK_TABLE:08X}[{i}])",
                "confidence": "Confirmed name/table; Inferred gate/reward/field",
                "notes": (
                    "No captured Tournament (mode 6) state at this stage yet"
                    if i == 0
                    else "Gate inferred from FUN_0066a1e0 cases 1/5/7"
                ),
            }
        )
    write_csv(
        "tournaments.csv",
        [
            "stage_index",
            "stage_name",
            "next_stage",
            "format",
            "holes",
            "field",
            "entry",
            "rewards",
            "unlocks",
            "source",
            "confidence",
            "notes",
        ],
        tournaments,
    )

    # 2. Event-title assets (128). None is mapped to a tournament yet.
    events = []
    for i in range(128):
        path = PVMNT / f"PVMNT{i:03d}.XB"
        entry_name = ""
        if path.exists():
            try:
                _, entries = xb.parse(path.read_bytes())
                entry_name = entries[0]["name"] if entries else ""
            except Exception as exc:
                entry_name = f"<parse error: {exc}>"
        known = next((s for s in states if s["event_index_51bacc"] == i), None)
        event_note = (
            f"seen as default 0x51BACC={i} in {known['dump']} "
            f"(mode {known['mode_51bc91']}, {known['players_51bc93']} players); "
            "not proof of a Tournament event"
            if known
            else "no captured state references this index"
        )
        events.append(
            {
                "event_id": i,
                "title_asset": f"GAME/PVMNT{i:03d}.XB",
                "title_entry": entry_name,
                "title_text": "Japanese image title (TM2 224x40 4bpp); not OCR'd",
                "stage": "",
                "course": "",
                "season_setting": "",
                "tee_setting": "",
                "holes": "",
                "source": "GAME/PVMNT###.XB entry 0; index field 0x51BACC",
                "confidence": "Unresolved: title asset only; no event table or index writer",
                "index_writer_status": (
                    "Unresolved: MIPS64 literal scan finds 0x51BACC read by GAME "
                    "FUN_00662190 and SYSTEM FUN_0016EDD0/FUN_002C0590, but no store "
                    "to 0x51BAC8/0x51BACC in BOOT/SYSTEM/MENU/GAME/MOVIE/OFFMN/ONMN. "
                    "The only writes in 0x51BAC0..0x51BB20 are separate 0x51BB20 "
                    "fields. Do not assign an event."
                ),
                "course_status": "Unresolved: no event record table or course field located",
                "season_status": "Unresolved: no event record table or season field located",
                "tee_status": "Unresolved: no event record table or tee field located",
                "stage_status": "Unresolved: no event record table or stage field located",
                "holes_status": "Unresolved: no event record table or hole-count field located",
                "field_status": "Unresolved: no event record table or opponent-field data located",
                "reward_status": "Unresolved: per-event reward table not located",
                "notes": event_note,
            }
        )
    write_csv(
        "events.csv",
        [
            "event_id",
            "title_asset",
            "title_entry",
            "title_text",
            "stage",
            "course",
            "season_setting",
            "tee_setting",
            "holes",
            "source",
            "confidence",
            "index_writer_status",
            "course_status",
            "season_status",
            "tee_status",
            "stage_status",
            "holes_status",
            "field_status",
            "reward_status",
            "notes",
        ],
        events,
    )

    # 3. Result / unlock messages.
    result = [
        (0, 0x6CB0C0, "round quality", "round quality text; exact S/A..E accessor not traced"),
        (1, 0x6CB0E8, "stage trial failed", "next rank's Stage Trial failed"),
        (2, 0x6CB110, "character unlocked", "new playable character"),
        (3, 0x6CB130, "loyalty up", "character/caddie love increased"),
        (4, 0x6CB160, "promoted", "career rank/stage promotion"),
        (5, 0x6CB180, "stage trial available", "next Stage Trial unlocked"),
        (6, 0x6CB1C0, "course acquired", "new course unlocked"),
        (7, 0x6CB1E8, "stage unlocked", "next Tourney Stage unlocked"),
        (8, 0x6CB1F0, "course variant unlocked", "mirrored, back tee, or Advanced Mode"),
        (9, 0x6CB270, "hard VS opponent", "VS hard-level character unlocked"),
        (10, 0x6CB2A0, "continue prompt", "result screen continue"),
        (11, 0x6CB0C0, "rank / quality", "rank banner path (FUN_0066a1e0 case 0xb; PTR_s_S_Rank_006bb9c0)"),
    ]
    write_csv(
        "result-messages.csv",
        ["case", "string_addr", "kind", "meaning", "source"],
        [
            {
                "case": c,
                "string_addr": f"0x{addr:08X}",
                "kind": kind,
                "meaning": meaning,
                "source": "GAME FUN_0066a1e0 / strings at the given address",
            }
            for c, addr, kind, meaning in result
        ],
    )

    # 4. Cup assets: per-course hole cup models, not tournament trophies.
    cups = []
    for path in sorted(CUP.glob("CUP*.XB")):
        m = re.fullmatch(r"CUP(\d{2})(\d)\.XB", path.name)
        if not m:
            continue
        course_id, season = int(m.group(1)), int(m.group(2))
        entry_name = ""
        try:
            _, entries = xb.parse(path.read_bytes())
            entry_name = next((e["name"] for e in entries if "cup.mdl" in e["name"].lower()), "")
        except Exception:
            pass
        cups.append(
            {
                "file": path.name,
                "course_id": course_id,
                "course_name": courses[course_id - 1][1] if 0 < course_id <= len(courses) else f"course {course_id}",
                "season": season,
                "entry": entry_name,
                "source": f"GE/CUP/{path.name}",
                "confidence": "Confirmed asset; season folder interpretation Inferred",
            }
        )
    write_csv(
        "cup-assets.csv",
        ["file", "course_id", "course_name", "season", "entry", "source", "confidence"],
        cups,
    )

    # 5. Stage-down password.
    pw_rows = []
    pw_path = ROOT / "Easter Eggs" / "passwords.csv"
    if pw_path.exists():
        with pw_path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                if row.get("type") == "6":
                    pw_rows.append(row)
    write_csv(
        "stage-password.csv",
        ["password", "table_addr", "seed", "type", "arg", "category", "unlocks", "in_game_message"],
        pw_rows,
    )

    print(f"rank names: {[n for _, n in ranks]}")
    print(f"courses: {[n for _, n in courses]}")
    print(f"tournament description: {tour_desc}")
    print(f"stage-down message: {stage_down}")
    for s in states:
        print(f"{s['dump']}: mode={s['mode_51bc91']} players={s['players_51bc93']} event={s['event_index_51bacc']} stage={s['stage_51be9c']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
