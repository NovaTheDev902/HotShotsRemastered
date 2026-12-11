#!/usr/bin/env python3
"""Dump the static encounter tables from the locally extracted disc.

No game process, no rendering. Reads the already-extracted SYSTEM.BIN and
OFFMN.BIN. Writes encounters.csv, vs-presets.csv and tournament-stages.csv
next to this tool's parent folder.

Addresses used:
  SYSTEM load 0x22CC80: character table 0x32BC40 (24 x u32),
      course table 0x32BCD0 (13 x u32), tournament stage table 0x364E7C
      (20-byte records; stage code reads record (be9c + 1)).
  OFFMN load 0x55FB80: VS preset table 0x5BE530 (16-byte records; entries
      0..19 normal, 20..39 hard; index is (a + b*20) from FUN_0056BC60).
  GAME/MENU strings: cited by guest address in the output.
"""
from pathlib import Path
import csv
import struct
import sys

HERE = Path(__file__).resolve()
ROOT = HERE.parents[5]
OUT = HERE.parents[1]
ZB = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN"
SYS = (ZB / "SYSTEM.BIN").read_bytes()
OFF = (ZB / "OFFMN.BIN").read_bytes()
SYS_LOAD = 0x22CC80
OFF_LOAD = 0x55FB80


def cstr(buf, load, addr):
    o = addr - load
    if o < 0 or o >= len(buf):
        return "<out of range 0x%X>" % addr
    end = buf.find(b"\0", o)
    if end < 0:
        end = len(buf)
    return buf[o:end].decode("latin-1", "replace")


def table_strings(buf, load, addr, count):
    out = []
    for i in range(count):
        p = struct.unpack_from("<I", buf, addr - load + 4 * i)[0]
        out.append(cstr(buf, load, p))
    return out


CHARS = table_strings(SYS, SYS_LOAD, 0x32BC40, 24)
CADDIES = table_strings(SYS, SYS_LOAD, 0x32BCA0, 10)
COURSES = table_strings(SYS, SYS_LOAD, 0x32BCD0, 13)


def char_name(i):
    return CHARS[i] if 0 <= i < len(CHARS) else "char_id %d (unresolved)" % i


def course_name(i):
    return COURSES[i] if 0 <= i < len(COURSES) else "course_id %d (unresolved)" % i


def rec(buf, load, base, index, size):
    o = base - load + index * size
    return buf[o:o + size]


def u32(b, off):
    return struct.unpack_from("<I", b, off)[0]


def u32s(b, off):
    return struct.unpack_from("<I", b, off)[0]


def vs_presets():
    rows = []
    for difficulty, start in (("normal", 0), ("hard", 20)):
        for i in range(20):
            b = rec(OFF, OFF_LOAD, 0x5BE530, start + i, 16)
            rows.append({
                "index": start + i,
                "difficulty": difficulty,
                "slot": i,
                "char_id": b[0],
                "character": char_name(b[0]),
                "byte1": b[1],
                "byte2": b[2],
                "field3": b[3],
                "byte4": b[4],
                "byte5": b[5],
                "course_id": b[6],
                "course": course_name(b[6]),
                "flags_hex": b[7:].hex(),
                "raw_hex": b.hex(),
            })
    return rows


def tournament_stages():
    rows = []
    for stage in range(0, 9):
        b = rec(SYS, SYS_LOAD, 0x364E7C, stage + 1, 20)
        rows.append({
            "stage": stage,
            "record": stage + 1,
            "char_id": b[0],
            "featured_character": char_name(b[0]),
            "bytes": " ".join("%02X" % x for x in b),
            "u32_4": "0x%08X" % u32(b, 4),
            "u32_8": "0x%08X" % u32(b, 8),
            "u32_12": "0x%08X" % u32(b, 12),
            "u32_16": "0x%08X" % u32(b, 16),
        })
    return rows


def add(rows, eid, mode, fmt, participants, rules, reward, source, confidence):
    rows.append({
        "encounter_id": eid,
        "mode": mode,
        "format": fmt,
        "participants_slots": participants,
        "rules": rules,
        "reward": reward,
        "source": source,
        "confidence": confidence,
    })


def main():
    rows = []

    # Confirmed mode formats from MENU text.
    add(rows, "tournament-format", "Tournament",
        "18 holes, stroke play",
        "1 human + CPU field; field size unresolved",
        "MENU 0x556C21: 'Tournament mode. Play 18 holes in a stroke game.'; "
        "Stage Trial progression (be9c 0..9, bea0 100-point bar)",
        "Rank S/A/B/C/D/E; promotion; course, mirror, back tee, Advanced Mode; "
        "next Stage Trial",
        "MENU 0x556C21; GAME 0x6CB088..0x6CB250; GAME 0x6CB0E8/0x6CB0F8; "
        "GAME 0x6CB160..0x6CB250",
        "Format Confirmed; stage-reward mapping Inferred")

    add(rows, "vs-format", "VS",
        "9 holes, match play",
        "1 human + 1 CPU; 20 normal presets and 20 hard presets",
        "MENU 0x556C61: 'Battle the top HSGF! characters in a 9-hole "
        "intensive match.'; MENU 0x559A71: icons change as VS progresses",
        "Normal win: character use; Hard win: costume; loyalty; hard-level "
        "opponent; points",
        "MENU 0x556C61, 0x559A11, 0x559A71, 0x559F81, 0x559FE1; "
        "GAME 0x6CB270; FUN_0056B3A0 (bc91 1/4 = 9 holes)",
        "Format Confirmed; 20/20 preset table Inferred")

    add(rows, "match-play-format", "Match Play",
        "9 holes, match play, most holes won",
        "2 players (local); human/CPU split unresolved",
        "MENU 0x556DB1: 'A 2 player competition to win the most holes in a "
        "match.'; points match, betting, HSGF! rules, handicap, coupon",
        "Match result; points/betting payout unresolved; multiplayer results "
        "do not affect player status",
        "MENU 0x556DB1, 0x55AB61..0x55AEC1, 0x556A91..0x556AD5; "
        "FUN_0056B3A0 (bc91 1/4 = 9 holes)",
        "Format Confirmed; bc91=1 mapping Inferred")

    add(rows, "stroke-format", "Stroke Play",
        "18 holes, stroke play, lowest total",
        "1 human; single-player status updates",
        "MENU 0x556D81: 'Play for the lowest total strokes.'; "
        "MENU 0x556A31: single-player only; results update status",
        "Points/status; best score/records",
        "MENU 0x556D81, 0x556A31, 0x556A61; FUN_005B45E0 (bc91=0, 18 holes)",
        "Format Confirmed; bc91=0 mapping Inferred")

    add(rows, "multiplayer-format", "Multiplayer",
        "1-4 players; stroke or match sub-mode (title_st/title_mt)",
        "1-4 players",
        "MENU 0x556A91: 'Multiplayer mode for 1-4 players'; "
        "MENU 0x556AC1: results do not affect player status",
        "No player-status progression",
        "MENU 0x556A91, 0x556AC1, 0x556AD5; MENU title_4P/title_st/title_mt "
        "0x5565A0/0x5565C0/0x5565E0",
        "Menu text Confirmed; exact sub-mode mapping Inferred")

    add(rows, "training-format", "Training",
        "Practice; Normal Mode or Putter Mode",
        "1 human; no CPU opponent",
        "MENU 0x556CB1: 'Practice mode for overcoming your least favorite-"
        "courses. Play in Normal Mode or Putter Mode.'",
        "Practice only; reward/status unresolved",
        "MENU 0x556CB1, 0x556CF1",
        "Description Confirmed; mode-ID mapping Unresolved")

    add(rows, "mini-format", "Mini Game",
        "Par 3 course or Mini-golf",
        "1 human; no CPU opponent",
        "MENU 0x556D21: 'In the Mini Game mode, you can play either a par 3 "
        "course or Mini-golf.'",
        "Mode records/points; exact reward Unresolved",
        "MENU 0x556D21, 0x556D61",
        "Description Confirmed; mode-ID mapping Unresolved")

    add(rows, "network-vs-format", "Network VS (catalogue only)",
        "Online opponent match; rules unresolved",
        "2 network players",
        "GAME 0x6BD1B0: 'Opponent connection error.'; GAME 0x6BD200: "
        "'Your opponent has exited. Ending game.'",
        "Out of scope for the local rebuild; catalogue only",
        "GAME 0x6BD1B0, 0x6BD200; MENU3/NET* assets",
        "Strings Confirmed; rules Unresolved")

    # Per-opponent VS presets.
    for p in vs_presets():
        rows.append({
            "encounter_id": "vs-%s-%02d" % (p["difficulty"], p["slot"]),
            "mode": "VS",
            "format": "9-hole match play (1 human + 1 CPU)",
            "participants_slots": "CPU: %s (char_id %d); course: %s (id %d)" %
                                  (p["character"], p["char_id"],
                                   p["course"], p["course_id"]),
            "rules": "preset 0x5BE530[%d]; fields 24,8,8; flags %s" %
                     (p["index"], p["flags_hex"]),
            "reward": ("Normal win: character/loyalty (exact mapping unresolved)"
                       if p["difficulty"] == "normal" else
                       "Hard win: costume/hard-level opponent (exact mapping unresolved)"),
            "source": "OFFMN 0x5BE530+0x10*%d; FUN_005782C0; MENU 0x556C61" % p["index"],
            "confidence": "Format Confirmed; preset role Inferred",
        })

    # Tournament stages. Stage code uses 0x364E7C + (be9c+1)*20.
    for s in tournament_stages():
        rows.append({
            "encounter_id": "tournament-stage-%02d" % s["stage"],
            "mode": "Tournament",
            "format": "18-hole stroke; Stage Trial; CPU field",
            "participants_slots": "featured CPU: %s (char_id %d); human + field; "
                                  "exact field size unresolved" %
                                  (s["featured_character"], s["char_id"]),
            "rules": "stage %d; record 0x364E7C+0x14*%d; bytes %s; "
                     "100 stage points, stage 9 clear" %
                     (s["stage"], s["record"], s["bytes"]),
            "reward": "rank S/A/B/C/D/E; promotion; course/tee/mirror/"
                      "Advanced unlock; next Stage Trial",
            "source": "SYSTEM 0x364E7C+0x14*%d; FUN_005787D0; FUN_00598EF0; "
                      "GAME 0x6CB0E8/0x6CB0F8/0x6CB160..0x6CB250" % s["record"],
            "confidence": "Stage table Inferred; 100-point progression Confirmed",
        })

    add(rows, "tournament-final-09", "Tournament",
        "Final stage / clear after stage 9",
        "human + field; no featured stage-table CPU at record 10",
        "be9c reaches 9; FUN_0067C180 stops the stage bar at be9c<9; "
        "FUN_0067B8B0 sets bc9a=1 at stage 9",
        "Stage clear/tournament result; exact final reward Unresolved",
        "GAME FUN_0067C180, FUN_0067B8B0; SYSTEM 0x364E7C record 10 (zeroed)",
        "Clear condition Inferred")

    add(rows, "tournament-128-titles", "Tournament",
        "128 Zenkoku title cards: GAME/PVMNT000..127.XB",
        "n/a (title/event presentation)",
        "GAME 0x6CAE30 path 'data/msg/prvw/Zenkoku_Title/sztitle_%03d.tm2'; "
        "one TIM2 per PVMNT file",
        "Tournament event/title presentation; mapping to stages Unresolved",
        "GAME 0x6CAE30; GAME/PVMNT000.XB..PVMNT127.XB; "
        "GAME/PVM.XB preview textures",
        "Count Confirmed; names/event mapping Unresolved")

    add(rows, "tournament-field", "Tournament",
        "CPU field plus human; field size unresolved",
        "human + CPU participants; stage table adds the featured CPU",
        "FUN_005787D0 adds the stage participant; FUN_0058FE00 sorts "
        "participants for stroke modes; 100-point stage bar",
        "Rank/points; stage promotion",
        "OFFMN FUN_005787D0, FUN_0058FE00; GAME FUN_0067C180, FUN_00663B30",
        "Inferred")

    add(rows, "match-points", "Match Play",
        "Points Match ON/OFF",
        "2 players",
        "MENU 0x55ABF7: 'points match ON/OFF'; MENU 0x55AC41: "
        "'Betting applied. Multiple selections allowed.'",
        "Points/betting payout Unresolved",
        "MENU 0x55ABF7, 0x55AC41",
        "Option text Confirmed; scoring formula Unresolved")

    add(rows, "match-hsgf-rules", "Match Play",
        "HSGF! Rule set; multiple rules allowed",
        "2 players",
        "MENU 0x55AC71; rules: +2 rough (0x55ADC1), penalty (0x55ADF1), "
        "+2 sand (0x55AE11), +2 tree (0x55AE41), backspin ineffective "
        "(0x55AE61), larger cup (0x55AE91), hidden-hole handicap (0x55AEC1)",
        "Custom match modifiers; exact rule IDs/order Unresolved",
        "MENU 0x55AC71, 0x55ADC1..0x55AEC1",
        "Text Confirmed; rule IDs Unresolved")

    add(rows, "match-handicap-coupon", "Match Play",
        "Handicap and Pinch-Hit Coupon options",
        "2 players",
        "MENU 0x55ABB1/0x55AEF1 handicap; MENU 0x55ACA1 coupon; "
        "MENU 0x55AD61 all players Easy Mode",
        "Handicap/coupon effect on match; exact math Unresolved",
        "MENU 0x55ABB1, 0x55ACA1, 0x55AD61, 0x55AEF1",
        "Options Confirmed; math Unresolved")

    add(rows, "tournament-cups", "Tournament reward",
        "54 cup/trophy assets",
        "n/a",
        "SYSTEM 0x346BD0+ load paths '\\GE\\CUP\\CUP0x0y.XB;1'; "
        "GE/CUP contains 54 files (13 courses x 4 variants + 2 extras)",
        "Cup/trophy presentation after tournament wins",
        "SYSTEM 0x346BD0+; GE/CUP/CUP*.XB; GAME 0x6BDAC0 cup path",
        "Files Confirmed; encounter role Inferred")

    OUT.mkdir(parents=True, exist_ok=True)
    fields = ["encounter_id", "mode", "format", "participants_slots",
              "rules", "reward", "source", "confidence"]
    with (OUT / "encounters.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    with (OUT / "vs-presets.csv").open("w", newline="", encoding="utf-8") as f:
        fields2 = ["index", "difficulty", "slot", "char_id", "character",
                   "byte1", "byte2", "field3", "byte4", "byte5", "course_id",
                   "course", "flags_hex", "raw_hex"]
        w = csv.DictWriter(f, fieldnames=fields2)
        w.writeheader()
        w.writerows(vs_presets())

    with (OUT / "tournament-stages.csv").open("w", newline="", encoding="utf-8") as f:
        fields3 = ["stage", "record", "char_id", "featured_character", "bytes",
                   "u32_4", "u32_8", "u32_12", "u32_16"]
        w = csv.DictWriter(f, fieldnames=fields3)
        w.writeheader()
        w.writerows(tournament_stages())

    print("wrote %d encounter rows" % len(rows))
    print("VS presets: %d (20 normal + 20 hard)" % len(vs_presets()))
    print("tournament stages: %d (stage 0..8; stage 9 final row separate)"
          % len(tournament_stages()))
    print("characters: %d; caddies: %d; named courses: %d"
          % (len(CHARS), len(CADDIES), len(COURSES)))
    print("outputs:", OUT / "encounters.csv", OUT / "vs-presets.csv",
          OUT / "tournament-stages.csv")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("error:", exc, file=sys.stderr)
        raise
