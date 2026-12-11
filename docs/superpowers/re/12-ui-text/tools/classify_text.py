#!/usr/bin/env python3
"""Classify the MENU text tables into screens and write the root CSVs.

The text itself is decoded by dump_text.py; this script only adds block and
screen labels.  Ranges are inferred from the table's own text and from the
menu/asset names, except the direct-caller ranges noted below.
"""
from __future__ import annotations

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"


def block_555ee0(i: int):
    if i == 0:
        return ("exit", "System / Exit to Title")
    if 1 <= i <= 29:
        return ("network-setup", "Network Setup & Error Dialogs")
    if 30 <= i <= 59:
        return ("network-lobby", "Network Lobby / Game Errors")
    if 60 <= i <= 95:
        return ("network-dnas", "Network Authentication (DNAS) Errors")
    if 96 <= i <= 99:
        return ("network-info", "Network Universe / Information")
    if i == 100:
        return ("loading", "Loading")
    if 101 <= i <= 102:
        return ("shop-coupon", "Shop / Pinch-Hit Coupon Prompt")
    if i == 103:
        return ("replay", "Replay / VTR - Delete Video")
    if 104 <= i <= 106:
        return ("save-load", "Save / Load - Memory Card Checks")
    if 107 <= i <= 143:
        return ("options", "Options Menu Help")
    if 144 <= i <= 145:
        return ("password", "Password Entry Errors")
    if 146 <= i <= 152:
        return ("notifications", "Store / Unlock / Love Notifications")
    if 153 <= i <= 165:
        return ("shop", "Shop Dialog & Name Formats")
    if 166 <= i <= 169:
        return ("vs-unlock", "VS Mode Unlock Notices")
    return ("unclassified", "Unclassified")


def block_554e20(i: int):
    ranges = [
        (0, 9, "mode-help", "Main Menu / Mode Help"),
        (10, 19, "mode-help", "Mode Descriptions (Tournament/VS/Practice/Mini)"),
        (20, 29, "round-rules", "Round Settings / Mode Rules Help"),
        (30, 41, "data-menu", "Data Menu (Status / Replay / Items / Back)"),
        (42, 55, "shop", "Shop Prompts & Help"),
        (56, 73, "inventory", "Inventory Lists (Clubs/Balls/Courses/Caddies/Costumes/Capsules/Items)"),
        (74, 105, "equipment", "Club & Ball Descriptions"),
        (106, 135, "course-select", "Course Select Descriptions"),
        (136, 155, "caddie-select", "Caddie Select Bios"),
        (156, 157, "training-practice", "Training / Mini-Golf / Practice Descriptions"),
        (158, 205, "costume-select", "Costume Select Descriptions"),
        (206, 227, "item-detail", "Capsule Item Descriptions"),
        (228, 235, "item-detail", "Wallpaper / Music / Voice Item Descriptions"),
        (236, 241, "multiplayer", "Multiplayer Rules & Jeers"),
        (242, 255, "item-detail", "Grid & Replay Camera Items"),
        (256, 265, "item-detail", "Hot Tips"),
        (266, 273, "character-menu", "Menu Characters & VS Coupons"),
        (274, 293, "equipment", "A-Class Club & Ball Descriptions"),
        (294, 315, "capsule-detail", "Capsule Rare Sightings"),
        (316, 325, "help", "Hidden Moves & Tips"),
        (326, 337, "item-vs", "Item / VS Selection Help"),
        (338, 357, "vs-character", "VS Opponent Bios"),
        (358, 361, "unlock", "Normal / Hard Mode Unlock Notices"),
        (362, 409, "character-select", "Character Stats & Bios"),
        (410, 419, "character-select", "Character / Caddie / Costume / Wind"),
        (420, 439, "round-settings", "Handicap / Points / Rules / Coupon / Confirm"),
        (440, 459, "rules", "HSGF Rules & Handicap",
         ),
        (460, 463, "round-settings", "Pinch-Hit Coupon Count"),
        (464, 525, "save-load", "Play Data Load / Save / Format / Create"),
        (526, 577, "status", "Overall Status & Course Records"),
        (578, 607, "network-setup", "Multiplayer / Network Game Setup"),
        (608, 637, "network-game", "Create / Change Game & Course Select"),
        (638, 642, "vs-character", "VS Unlock Status"),
        (643, 678, "network", "Network Menus (Universe / Config / DNAS / Connect)"),
    ]
    for a, b, block, screen in ranges:
        if a <= i <= b:
            return (block, screen)
    return ("unclassified", "Unclassified")


DIRECT_CALLERS = {
    # (table, index) -> evidence
    ("0x554E20", 464): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 470): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 472): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 474): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 476): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 478): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 480): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 482): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 484): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 496): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 498): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 500): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 502): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 504): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 506): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 508): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 510): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 520): "FUN_0054dcb0 (load/save state machine)",
    ("0x554E20", 522): "FUN_00545ed0 (name play data)",
    ("0x555EE0", 104): "FUN_0054a060 (save/load memory-card status)",
    ("0x555EE0", 105): "FUN_0054a060 (save/load memory-card status)",
    ("0x555EE0", 106): "FUN_0054a060 (save/load memory-card status)",
    ("0x555EE0", 1): "FUN_00551fa0 (network error)",
    ("0x555EE0", 101): "PINCH-HIT/M1 coupon prompt (0x555EE0[0x65])",
    ("0x555EE0", 102): "PINCH-HIT/M1 coupon prompt (0x555EE0[0x65])",
}


def main():
    with (DATA / "menu-messages.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    blocks = {}
    for r in rows:
        table = r["table"]
        idx = int(r["index"])
        block, screen = block_555ee0(idx) if table == "0x555EE0" else block_554e20(idx)
        evidence = DIRECT_CALLERS.get((table, idx), "")
        mapping = "Confirmed (direct caller)" if evidence else "Inferred"
        out.append({
            "table": table,
            "index": idx,
            "entry_addr": r["entry_addr"],
            "text_addr": r["text_addr"],
            "block": block,
            "screen": screen,
            "text": r["text"],
            "text_len": r["text_len"],
            "encoding": r["encoding"],
            "mapping_confidence": mapping,
            "mapping_evidence": evidence,
        })
        key = (table, block, screen)
        blocks[key] = blocks.get(key, 0) + 1
    with (HERE / "messages.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("wrote messages.csv (%d rows)" % len(out))

    with (DATA / "system-names.csv").open(encoding="utf-8") as fh:
        names = list(csv.DictReader(fh))
    with (HERE / "names.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["table", "index", "name", "entry_addr", "text_addr", "source", "confidence"])
        for n in names:
            source = "SYSTEM 0x32BC40" if n["table"] == "characters" else \
                     "SYSTEM 0x32BCA0" if n["table"] == "caddies" else \
                     "SYSTEM 0x32BCD0" if n["table"] == "password_courses" else \
                     "SYSTEM 0x32BD10" if n["table"] == "clubs" else \
                     "SYSTEM 0x32BD30" if n["table"] == "balls" else \
                     "SYSTEM 0x32BDC0"
            w.writerow([n["table"], n["index"], n["text"], n["entry_addr"], n["text_addr"], source, "Confirmed"])
    print("wrote names.csv (%d rows)" % len(names))

    with (DATA / "blocks.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["table", "block", "screen", "count"])
        for (table, block, screen), count in sorted(blocks.items()):
            w.writerow([table, block, screen, count])
    print("wrote data/blocks.csv (%d blocks)" % len(blocks))


if __name__ == "__main__":
    main()
