#!/usr/bin/env python3
"""Build the row-10 progression inventory from static disc data only.

No game execution. Reads:
  Full Disassembly/01-iso-extraction/ZZBIN/{SYSTEM,OFFMN}.BIN
  Easter Eggs/tools/dump_passwords.py (regenerates the 102-code table)

Writes:
  docs/superpowers/re/10-progression/passwords.csv
  docs/superpowers/re/10-progression/unlocks.csv

The canonical shop/coupon and tournament rows remain owned by rows 06 and 09;
this file records the unlock trigger, persistent field, and effect, and points
each row at its detail owner.
"""
from __future__ import annotations

import csv
import struct
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "docs" / "superpowers" / "re" / "10-progression"
ZZ = ROOT / "Full Disassembly" / "01-iso-extraction" / "ZZBIN"
PW_TOOL = ROOT / "Easter Eggs" / "tools" / "dump_passwords.py"
SYSTEM = ZZ / "SYSTEM.BIN"
OFFMN = ZZ / "OFFMN.BIN"

L_SYS = 0x22CC80
L_OFF = 0x55FB80

UNLOCK_FIELDS = [
    "unlock_id",
    "category",
    "target",
    "trigger",
    "effect",
    "persistent_field",
    "source",
    "confidence",
    "detail_owner",
]


def cstr(buf: bytes, load: int, addr: int) -> str:
    off = addr - load
    end = buf.index(b"\0", off)
    return buf[off:end].decode("latin-1")


def table(buf: bytes, load: int, addr: int, count: int) -> list[str]:
    return [cstr(buf, load, p) for p in struct.unpack_from(f"<{count}I", buf, addr - load)]


def load_names() -> dict[str, list[str]]:
    sysb = SYSTEM.read_bytes()
    return {
        "characters": table(sysb, L_SYS, 0x32BC40, 24),
        "caddies": table(sysb, L_SYS, 0x32BCA0, 10),
        "courses": table(sysb, L_SYS, 0x32BCD0, 13),
        "clubs": table(sysb, L_SYS, 0x32BD10, 8),
        "balls": table(sysb, L_SYS, 0x32BD30, 8),
        "items": table(sysb, L_SYS, 0x32BDC0, 59),
    }


def build_passwords() -> list[dict[str, str]]:
    raw = OUT / "passwords_raw.csv"
    result = subprocess.run(
        [sys.executable, str(PW_TOOL), str(ZZ), str(raw)],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"dump_passwords.py failed: {result.stderr.strip()}")
    rows = list(csv.DictReader(raw.open(encoding="utf-8", newline="")))
    raw.unlink()
    if len(rows) != 102:
        raise SystemExit(f"expected 102 passwords, got {len(rows)}")

    def owner(row: dict[str, str]) -> str:
        t = int(row["type"])
        if t in (0, 7):
            return "06-shop-items"
        if t in (1, 2):
            return "05-equipment"
        if t == 3:
            return "01-courses"
        if t == 4:
            return "04-caddies"
        if t == 5:
            return "08-encounters"
        if t == 6:
            return "09-tournament"
        if t == 8:
            return "04-caddies" if row["unlocks"].startswith("Caddie ") else "03-characters"
        return "Unresolved"

    for row in rows:
        row["detail_owner"] = owner(row)

    with (OUT / "passwords.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "password",
                "table_addr",
                "seed",
                "type",
                "arg",
                "category",
                "unlocks",
                "in_game_message",
                "detail_owner",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)
    return rows


def main() -> int:
    names = load_names()
    passwords = build_passwords()
    rows: list[dict[str, str]] = []

    def add(unlock_id, category, target, trigger, effect, field, source, confidence, owner):
        rows.append(
            {
                "unlock_id": unlock_id,
                "category": category,
                "target": target,
                "trigger": trigger,
                "effect": effect,
                "persistent_field": field,
                "source": source,
                "confidence": confidence,
                "detail_owner": owner,
            }
        )

    # The secret name and every sub-effect of its unlock-all routine.
    add(
        "afgsha-unlock-all",
        "secret-name",
        "all characters, caddies, clubs, balls, courses, shop items, love, course/gallery bitmap, VS arrays",
        "Enter AFGSHA as the profile name at name entry (MENU 0x00546330 compares against 0x0055C9A8; on match calls OFFMN 0x0058FE00)",
        "Runs twelve unlock loops: characters + love, caddies + love, clubs, balls, courses, three course flags, shop items, wallpaper/bitmap, three progress bits, two 24-byte character arrays",
        "0x51BED0..0x51C050; 0x51C030..0x51C03B",
        "MENU FUN_00546330; OFFMN FUN_0058FE00",
        "Confirmed",
        "10-progression",
    )
    add(
        "afgsha-characters",
        "afgsha",
        "24 character base/costume nibbles + love",
        "FUN_0058FE00 -> FUN_0058F870",
        "For ids 0..23: FUN_002E5A60(0x51BED0,id,1) sets both nibbles at +0xA0+id to max(2,current low nibble); then 300 calls to FUN_002E3FB0(0x51C050,id) raise love",
        "0x51BED0+0xA0+id (2..2), 0x51C050",
        "OFFMN FUN_0058F870; SYSTEM FUN_002E5A60, FUN_002E3FB0",
        "Confirmed",
        "03-characters",
    )
    add(
        "afgsha-caddies",
        "afgsha",
        "10 caddies + caddie love",
        "FUN_0058FE00 -> FUN_0058F8F0(4)",
        "For ids 0..9: FUN_002E55C0(0x51BED0,id,4) sets +0x8C+id=4 and secondary +0x96+id=1; then 300 calls to FUN_002E40D0 raise love",
        "0x51BED0+0x8C+id, +0x96+id, 0x51C050",
        "OFFMN FUN_0058F8F0; SYSTEM FUN_002E55C0, FUN_002E40D0",
        "Confirmed",
        "04-caddies",
    )
    add(
        "afgsha-clubs",
        "afgsha",
        "8 club slots at availability 4, class 3",
        "FUN_0058FE00 -> FUN_0058F990(4,3)",
        "For ids 0..7: FUN_002E5330(0x51BED0,id,4,3) sets +0x40+id availability to 4 and +0x48+id class to at least 3",
        "0x51BED0+0x40+id, +0x48+id",
        "OFFMN FUN_0058F990; SYSTEM FUN_002E5330",
        "Confirmed",
        "05-equipment",
    )
    add(
        "afgsha-balls",
        "afgsha",
        "8 balls at availability 4",
        "FUN_0058FE00 -> FUN_0058F9F0(4)",
        "For ids 0..7: FUN_002E54B0(0x51BED0,id,4) sets +0x50+id=4",
        "0x51BED0+0x50+id",
        "OFFMN FUN_0058F9F0; SYSTEM FUN_002E54B0",
        "Confirmed",
        "05-equipment",
    )
    add(
        "afgsha-courses-availability",
        "afgsha",
        "13 selectable course entries at availability 4",
        "FUN_0058FE00 -> FUN_0058FA40(4)",
        "For ids 0..12: FUN_002E54F0(0x51BED0,id,4) sets +0x58+id=4",
        "0x51BED0+0x58+id",
        "OFFMN FUN_0058FA40; SYSTEM FUN_002E54F0",
        "Confirmed",
        "01-courses",
    )
    add(
        "afgsha-course-flag-5530",
        "afgsha",
        "13 course entries, flag set by FUN_002E5530",
        "FUN_0058FE00 -> FUN_0058F7F0",
        "Calls FUN_002E5530(0x51BED0,id) for ids 0..12; function body is missing from the decompiled folder, so the exact field is unresolved",
        "0x51BED0 course block",
        "OFFMN FUN_0058F7F0; SYSTEM FUN_002E5530 (missing body)",
        "Unresolved",
        "01-courses",
    )
    add(
        "afgsha-course-flag-5560",
        "afgsha",
        "13 course entries, flag set by FUN_002E5560",
        "FUN_0058FE00 -> FUN_0058F7B0",
        "Calls FUN_002E5560(0x51BED0,id) for ids 0..12; function body is missing from the decompiled folder, so the exact field is unresolved",
        "0x51BED0 course block",
        "OFFMN FUN_0058F7B0; SYSTEM FUN_002E5560 (missing body)",
        "Unresolved",
        "01-courses",
    )
    add(
        "afgsha-course-flag-5590",
        "afgsha",
        "13 course entries, flag set by FUN_002E5590",
        "FUN_0058FE00 -> FUN_0058F830",
        "Calls FUN_002E5590(0x51BED0,id) for ids 0..12; function body is missing from the decompiled folder, so the exact field is unresolved",
        "0x51BED0 course block",
        "OFFMN FUN_0058F830; SYSTEM FUN_002E5590 (missing body)",
        "Unresolved",
        "01-courses",
    )
    add(
        "afgsha-shop-items",
        "afgsha",
        "58 of 59 shop items at availability 4; item 58 special-cased",
        "FUN_0058FE00 -> FUN_0058F720(4)",
        "For ids 0..58: FUN_002E52A0(0x51BED0,id,4), except id 58 (0x3A, Pinch-hit Coupon), where it waits until FUN_002E4EE0(0x51BED0)==0 instead of setting it",
        "0x51BED0+0x04+id",
        "OFFMN FUN_0058F720; SYSTEM FUN_002E52A0, FUN_002E4EE0",
        "Confirmed",
        "06-shop-items",
    )
    add(
        "afgsha-wallpapers-bitmap",
        "afgsha",
        "Wallpaper Set 1/2 + 83-bit course/gallery bitmap",
        "FUN_0058FE00 -> FUN_0058FA90",
        "Sets shop items 0x24/0x25 (IDs 36/37, Wallpaper Set 1/2) to 4; sets bits 0..0x52 in 0x51C030",
        "0x51BED0+0x04+0x24/0x25; 0x51C030..0x51C036",
        "OFFMN FUN_0058FA90",
        "Confirmed for the writes; per-bit meaning Inferred/Unresolved",
        "06-shop-items",
    )
    add(
        "afgsha-progress-bits",
        "afgsha",
        "three progress bits in 0x51C03B",
        "FUN_0058FE00 -> FUN_0058FD60",
        "0x51C03B |= 7. FUN_005929B0 tests bit 1 to add a menu entry; exact bit meanings unresolved",
        "0x51C03B bits 0..2",
        "OFFMN FUN_0058FD60; FUN_005929B0",
        "Inferred",
        "09-tournament",
    )
    add(
        "afgsha-character-arrays",
        "afgsha",
        "two 24-byte character arrays",
        "FUN_0058FE00 -> FUN_0058FD90(1)",
        "For ids 0..23: FUN_002E5800(0x51BED0,id,0) and FUN_002E5800(...,id,1) set +0xB8+id and +0xD0+id to max(1,current)",
        "0x51BED0+0xB8+id, +0xD0+id",
        "OFFMN FUN_0058FD90; SYSTEM FUN_002E5800",
        "Confirmed writes; semantics Inferred/Unresolved",
        "08-encounters",
    )
    add(
        "vs-roster",
        "vs",
        "24 character IDs (same order as SYSTEM 0x32BC40)",
        "VS Mode roster; password REZTWS sets the first array; AFGSHA sets both arrays",
        "Two 24-byte arrays at +0xB8/+0xD0; exact pairings/difficulty owned by row 08",
        "0x51BED0+0xB8..0xCF, +0xD0..0xE7",
        "SYSTEM 0x32BC40; OFFMN FUN_0058F090 case 5, FUN_0058FD90",
        "Inferred",
        "08-encounters",
    )

    # Per-roster rows. These give the target names without duplicating the
    # shop owner's item/pricing rows.
    pw_by_type: dict[int, list[dict[str, str]]] = defaultdict(list)
    for p in passwords:
        pw_by_type[int(p["type"])].append(p)

    def pw_codes(kind: str, target: str) -> str:
        codes = [p["password"] for p in pw_by_type[kind] if p["unlocks"] == target]
        return ", ".join(codes)

    for i, name in enumerate(names["characters"]):
        codes = [p["password"] for p in pw_by_type[8] if p["unlocks"] == name]
        add(
            f"char-{i:02d}",
            "character",
            name,
            f"base roster path not located; AFGSHA sets both nibbles; love code {codes[0]} raises love only" if codes else "base roster path not located; AFGSHA sets both nibbles",
            "two availability nibbles at +0xA0+id; costume purchase calls FUN_002E5A60(...,1); exact low/high role unresolved; love value in 0x51C050",
            f"0x51BED0+0xA0+{i}",
            f"SYSTEM 0x32BC40[{i}]; SYSTEM FUN_002E5A60; OFFMN FUN_0058F870",
            "Inferred",
            "03-characters",
        )

    for i, name in enumerate(names["caddies"]):
        codes = [p["password"] for p in pw_by_type[4] if p["unlocks"] == name]
        trigger = (
            f"password {codes[0]} (type 4) or AFGSHA"
            if codes
            else "default shop stock; trigger path not located; AFGSHA sets availability 4"
        )
        add(
            f"caddie-{i:02d}",
            "caddie",
            name,
            trigger,
            "availability byte +0x8C+id (2=displayed, 4=owned/unlocked); secondary +0x96+id; love in 0x51C050",
            f"0x51BED0+0x8C+{i}, +0x96+{i}",
            f"SYSTEM 0x32BCA0[{i}]; SYSTEM FUN_002E55C0; OFFMN FUN_0058F090 case 4",
            "Confirmed" if codes else "Inferred",
            "04-caddies",
        )

    for i, name in enumerate(names["clubs"]):
        variants = [p for p in pw_by_type[1] if p["unlocks"] == name or p["unlocks"].startswith(name + " (")]
        trigger = (
            "password " + ", ".join(p["password"] for p in variants) + " (classes " + ", ".join(
                p["arg"][-1] for p in variants
            ) + ") or AFGSHA"
            if variants
            else "default/roster path not located; AFGSHA sets class 3"
        )
        add(
            f"club-{i:02d}",
            "club",
            name,
            trigger,
            "availability +0x40+id; class +0x48+id (0=B,1=A,2=Special,3=AFGSHA max)",
            f"0x51BED0+0x40+{i}, +0x48+{i}",
            f"SYSTEM 0x32BD10[{i}]; SYSTEM FUN_002E5330; OFFMN FUN_0058F990/FUN_0058F090 case 1",
            "Confirmed" if variants else "Inferred",
            "05-equipment",
        )

    for i, name in enumerate(names["balls"]):
        codes = pw_codes(2, name)
        trigger = f"password {codes} (type 2) or AFGSHA" if codes else "default/roster path not located; AFGSHA sets availability 4"
        add(
            f"ball-{i:02d}",
            "ball",
            name,
            trigger,
            "availability +0x50+id; 4 = owned/unlocked after AFGSHA",
            f"0x51BED0+0x50+{i}",
            f"SYSTEM 0x32BD30[{i}]; SYSTEM FUN_002E54B0; OFFMN FUN_0058F9F0/FUN_0058F090 case 2",
            "Confirmed" if codes else "Inferred",
            "05-equipment",
        )

    for i, name in enumerate(names["courses"]):
        codes = pw_codes(3, name)
        trigger = f"password {codes} (type 3) or AFGSHA" if codes else "default/other unlock path not located; AFGSHA sets availability 4"
        add(
            f"course-{i:02d}",
            "course",
            name,
            trigger,
            "availability +0x58+id; 4 = owned/unlocked after AFGSHA",
            f"0x51BED0+0x58+{i}",
            f"SYSTEM 0x32BCD0[{i}]; SYSTEM FUN_002E54F0; OFFMN FUN_0058FA40/FUN_0058F090 case 3",
            "Confirmed" if codes else "Unresolved",
            "01-courses",
        )

    # Normal (non-password) progression paths.
    add(
        "love-character-normal",
        "love",
        "24 characters (character love 0..2)",
        "Round completion path FUN_005827E0 calls FUN_002E43F0(0x51C050,index) when mode 0; exact index/character mapping unresolved",
        "Character love read by FUN_002E41D0 at 0x51C050+0xF7EC+2*id: 0 for <5, 1 for 5..9, 2 for >=10; AFGSHA and type-8 codes raise it",
        "0x51C050 character love array",
        "OFFMN FUN_005827E0; SYSTEM FUN_002E41D0; OFFMN FUN_0058F090 case 8",
        "Inferred for trigger; Confirmed for thresholds",
        "03-characters",
    )
    add(
        "love-caddie-normal",
        "love",
        "10 caddies (caddie love 0..2)",
        "Caddy love path FUN_002E4230/FUN_002E5270 (bodies missing); type-8 caddie codes loop until level 2",
        "Caddie love cap 2; GAME FUN_0067E2A0 selects voice tier 1..love+1",
        "0x51C050 caddie love array",
        "SYSTEM FUN_002E4230/FUN_002E5270 (missing); OFFMN FUN_0058F090 case 8; GAME FUN_0067E2A0",
        "Inferred for normal trigger; Confirmed for cap/tier",
        "04-caddies",
    )
    add(
        "costume-purchase-character",
        "shop",
        "24 character costumes (shop item IDs 1..24)",
        "Buying a costume sets shop availability above 3; FUN_002E52A0 then calls FUN_002E5A60(id-1,1), setting the character's costume nibble",
        "High nibble of +0xA0+character becomes max(2,current); character base low nibble is separate",
        "0x51BED0+0xA0+id",
        "SYSTEM FUN_002E52A0, FUN_002E5A60; MENU shop table",
        "Confirmed code path; shop prices owned by row 06",
        "06-shop-items",
    )
    add(
        "shop-purchase-availability",
        "shop",
        "59 shop items",
        "Shop purchase sets the item's availability byte above 3 (value 4); password type 0 only raises it to 2 (displayed), it does not grant the item",
        "Availability +0x04+id: 0..1 unseen, 2 displayed/revealed, 4 owned/unlocked; AFGSHA sets 58 items to 4",
        "0x51BED0+0x04+id",
        "SYSTEM FUN_002E52A0, FUN_002E5110; OFFMN FUN_0058F720; MENU shop 0x554D30",
        "Confirmed field behavior; purchase UI owned by row 06",
        "06-shop-items",
    )
    add(
        "tournament-stage-progress",
        "tournament",
        "tournament stage index and 0..100 progress",
        "FUN_00663B30 increments 0x51BEA0 and flags the 100% completion event; FUN_0067B8B0 advances 0x51BE9C when the stage completes (next < 10) and resets progress; type-6 password lowers the stage",
        "0x51BE9C = stage (clamped by DAT_005BBAC8/DAT_005BBAD0); 0x51BEA0 = progress; result assets loaded per stage",
        "0x51BE9C, 0x51BEA0",
        "GAME FUN_00663B30, FUN_0067B8B0, FUN_00662190, FUN_0066AA10; OFFMN FUN_0058F090 case 6; MENU FUN_005543E0",
        "Confirmed fields; exact reward table owned by row 09",
        "09-tournament",
    )
    add(
        "tournament-cup-trophy",
        "tournament",
        "cup/trophy containers (54 GE/CUP XB files)",
        "Not fully traced; GE/CUP contains CUP010.XB.. and result assets are the other cup/trophy source",
        "Exact cup-to-stage/reward mapping unresolved; do not infer it from the stage counter",
        "GE/CUP (54 XB containers); result assets",
        "GE/CUP; GAME FUN_00662190; row 09",
        "Unresolved",
        "09-tournament",
    )
    add(
        "course-progress-bitmap",
        "progress",
        "83-bit 0x51C030 course/gallery bitmap",
        "FUN_005543E0 sets one bit after a course/selection; FUN_00592600 filters a 51-entry table at 0x5BBA40 by these bits; AFGSHA sets bits 0..0x52",
        "Bit set = entry available/cleared (Inferred); exact per-bit list unresolved; profile copy at MENU FUN_0054F4F0/FUN_0054F500",
        "0x51C030..0x51C036 (11 bytes)",
        "MENU FUN_005543E0, FUN_00592600, FUN_0054F4F0; OFFMN FUN_0058FA90",
        "Inferred",
        "01-courses",
    )
    add(
        "progress-extra-bits",
        "progress",
        "three bits in 0x51C03B",
        "AFGSHA sets all three; FUN_005929B0 checks bit 1 to add menu entry 0x5BBD20",
        "Exact meaning unresolved; likely tier/stage flags, not a score",
        "0x51C03B",
        "OFFMN FUN_0058FD60, FUN_005929B0",
        "Unresolved",
        "09-tournament",
    )
    add(
        "rank-progress",
        "rank",
        "player rank / honor progression",
        "Not located. PC_HONOR and CA_HONOR are love-gated voice banks, not rank; GE/CUP is the cup/trophy data",
        "Unresolved: do not label the honor voice banks as rank or a trophy table",
        "Unresolved",
        "SND/PC_HONOR, SND/CA_HONOR, GE/CUP",
        "Unresolved",
        "09-tournament",
    )
    add(
        "capsule-rare-sightings",
        "capsule",
        "11 rare-sighting descriptions",
        "Capsule 01..11 purchase/use; descriptions decoded in Easter Eggs/FINDINGS.md",
        "Cosmetic course event text (red-winged bird, panda, space train, etc.); no confirmed gameplay flag",
        "Not located",
        "Easter Eggs/FINDINGS.md capsule section; SYSTEM 0x32BDC0[25..35]",
        "Inferred",
        "06-shop-items",
    )

    # Shop item groups. The 59 individual rows/prices stay with row 06.
    item_groups = [
        (
            "item-group-mini-golf",
            "shop-item",
            "item 0 Mini-golf 2",
            "password RVMIRU (type 0) or AFGSHA",
            "availability +0x04+0=4 after AFGSHA; password only displays it",
            "0x51BED0+0x04+0",
            "SYSTEM 0x32BDC0[0]; OFFMN FUN_0058F090 case 0",
            "Confirmed",
        ),
        (
            "item-group-costumes",
            "shop-item",
            "items 1..24, 24 character costumes",
            "shop purchase; 5 have type-0 passwords; AFGSHA sets all to 4",
            "availability +0x04+id; buying a costume also sets the character costume nibble",
            "0x51BED0+0x04+1..24",
            "SYSTEM 0x32BDC0[1..24]; SYSTEM FUN_002E52A0; OFFMN FUN_0058F720",
            "Confirmed",
        ),
        (
            "item-group-capsules",
            "shop-item",
            "items 25..35, Capsule 01..11",
            "shop purchase; all 11 have type-0 passwords; AFGSHA sets all to 4",
            "availability only; the capsule descriptions are rare-sighting text, not confirmed gameplay unlocks",
            "0x51BED0+0x04+25..35",
            "SYSTEM 0x32BDC0[25..35]; Easter Eggs/FINDINGS.md capsule section",
            "Confirmed items; Inferred effect",
        ),
        (
            "item-group-wallpapers",
            "shop-item",
            "items 36..37, Wallpaper Set 1/2",
            "AFGSHA sets both to 4; password RODDHQ (arg 0x25) reveals Wallpaper Set 2",
            "availability +0x04+36/37; gallery/wallpaper unlock",
            "0x51BED0+0x04+36/37",
            "SYSTEM 0x32BDC0[36..37]; OFFMN FUN_0058FA90; FUN_0058F090 case 0",
            "Confirmed",
        ),
        (
            "item-group-hsg-cd",
            "shop-item",
            "items 38..43 (HSG CD/Music, HSG CD/Voice, HSG Rules, Hecklets, Voice Changer, Landing Grid)",
            "shop/password type 0/AFGSHA",
            "availability; content category details owned by row 06",
            "0x51BED0+0x04+38..43",
            "SYSTEM 0x32BDC0[38..43]; OFFMN FUN_0058F720",
            "Confirmed item presence",
        ),
        (
            "item-group-extra-video",
            "shop-item",
            "item 44 Extra Video",
            "password DPYHIU (type 0) or AFGSHA",
            "availability; movie/gallery unlock detail owned by row 14",
            "0x51BED0+0x04+44",
            "SYSTEM 0x32BDC0[44]; OFFMN FUN_0058F090 case 0",
            "Confirmed item; effect inferred",
        ),
        (
            "item-group-cams",
            "shop-item",
            "items 45..49 (Replay Cam A/B/C, Extra Pose Cam, Extra Swing Cam)",
            "shop/password type 0/AFGSHA",
            "availability; camera features owned by row 06/19",
            "0x51BED0+0x04+45..49",
            "SYSTEM 0x32BDC0[45..49]; OFFMN FUN_0058F720",
            "Confirmed item presence",
        ),
        (
            "item-group-hot-tips",
            "shop-item",
            "items 50..54 Hot Tip 1..5",
            "shop/password type 0/AFGSHA",
            "availability; text content owned by row 12",
            "0x51BED0+0x04+50..54",
            "SYSTEM 0x32BDC0[50..54]; OFFMN FUN_0058F720",
            "Confirmed item presence",
        ),
        (
            "item-group-menu-chars",
            "shop-item",
            "items 55..57 Menu Character Phoebe/Brad/Renee",
            "password type 0 for all three or AFGSHA",
            "availability; menu presentation owned by row 12",
            "0x51BED0+0x04+55..57",
            "SYSTEM 0x32BDC0[55..57]; OFFMN FUN_0058F090 case 0",
            "Confirmed item presence",
        ),
        (
            "item-group-pinch-hit",
            "shop-item",
            "item 58 Pinch-hit Coupon",
            "AFGSHA special-cases it: waits while FUN_002E4EE0(0x51BED0)!=0 instead of setting availability 4",
            "The only shop item not force-set by AFGSHA; exact coupon effect owned by row 06",
            "0x51BED0+0x04+58",
            "SYSTEM 0x32BDC0[58]; OFFMN FUN_0058F720",
            "Confirmed special case; effect Unresolved",
        ),
    ]
    for gid, cat, target, trigger, effect, field, source, conf in item_groups:
        add(gid, cat, target, trigger, effect, field, source, conf, "06-shop-items")

    # All 102 passwords as progression triggers; the detailed coupon/item rows
    # stay with the owner named in detail_owner.
    password_effects = {
        0: "shop availability +0x04+arg = max(current,2) (2=displayed/revealed; an owned 4 stays 4)",
        1: "club availability +0x40+arg = max(current,2); class comes from arg high byte (FUN_002E53F0 body missing; field inferred from FUN_002E5330)",
        2: "ball availability +0x50+arg = max(current,2)",
        3: "course availability +0x58+arg = max(current,2)",
        4: "caddie availability +0x8C+arg = max(current,2) (displayed)",
        5: "FUN_0058FD90(0): +0xB8+id = max(1,current) for 24 ids; the +0xD0 array is not set by this password",
        6: "0x51BE9C = stage-1 clamped into [0,9] (DAT_005BBAC8=0, DAT_005BBAD0=9); 0x51BEA0 = 0 (stage lowered, progress reset)",
        7: "0x51BAB0 = 1 (shop sale flag)",
        8: "target availability is checked first (FUN_002E57A0/FUN_002E5270); a locked target sets status 2 instead of gaining love. Otherwise the love loop runs until FUN_002E41D0 (character) or FUN_002E4230 (caddie) returns 2; character cap 10, caddie cap 2",
    }
    password_confidence = {1: "Inferred (field); Confirmed (code/category/message)"}
    for p in passwords:
        t = int(p["type"])
        cat = f"password-type-{t}"
        target = p["unlocks"] or p["category"]
        add(
            f"password-{p['password']}",
            cat,
            target,
            f"Password {p['password']} entered in Options (6 letters; OFFMN FUN_0058EE00)",
            password_effects[t] + "; in-game message: " + p["in_game_message"],
            f"OFFMN table 0x005BF4C0 record {p['table_addr']}; type {t}; arg {p['arg']}",
            "OFFMN FUN_0058EE00, FUN_0058F090; Easter Eggs/tools/dump_passwords.py",
            password_confidence.get(t, "Confirmed"),
            p["detail_owner"],
        )

    # Shop-item index: names/IDs and the progression trigger only. Prices and
    # purchase flow remain owned by row 06.
    def item_category(i: int) -> str:
        if i == 0:
            return "mini-golf"
        if 1 <= i <= 24:
            return "character-costume"
        if 25 <= i <= 35:
            return "capsule"
        if 36 <= i <= 37:
            return "wallpaper"
        if 38 <= i <= 43:
            return "hsg-cd"
        if i == 44:
            return "extra-video"
        if 45 <= i <= 49:
            return "camera"
        if 50 <= i <= 54:
            return "hot-tip"
        if 55 <= i <= 57:
            return "menu-character"
        return "pinch-hit"

    def item_password(i: int) -> str:
        for p in passwords:
            if int(p["type"]) == 0 and (int(p["arg"], 16) & 0xFF) == i:
                return p["password"]
        return ""

    shop_rows = []
    for i, name in enumerate(names["items"]):
        shop_rows.append(
            {
                "item_id": str(i),
                "name": name,
                "category": item_category(i),
                "password": item_password(i),
                "afgsha": "special: waits for FUN_002E4EE0==0, not set to 4" if i == 58 else "set to 4",
                "detail_owner": "06-shop-items",
            }
        )
    with (OUT / "shop_items.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["item_id", "name", "category", "password", "afgsha", "detail_owner"]
        )
        writer.writeheader()
        writer.writerows(shop_rows)

    # Write unlocks.csv.
    with (OUT / "unlocks.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=UNLOCK_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    # Verification: names/counts and password coverage.
    counts = Counter(r["category"] for r in rows)
    pw_codes = {p["password"] for p in passwords}
    csv_codes = {r["unlock_id"][len("password-"):] for r in rows if r["unlock_id"].startswith("password-")}
    assert len(names["characters"]) == 24
    assert len(names["caddies"]) == 10
    assert len(names["courses"]) == 13
    assert len(names["clubs"]) == 8
    assert len(names["balls"]) == 8
    assert len(names["items"]) == 59
    assert len(shop_rows) == 59
    assert [r["name"] for r in shop_rows] == names["items"]
    assert len(passwords) == 102
    assert pw_codes == csv_codes, (len(pw_codes), len(csv_codes))
    assert sum(1 for r in rows if r["category"] == "character") == 24
    assert sum(1 for r in rows if r["category"] == "caddie") == 10
    assert sum(1 for r in rows if r["category"] == "course") == 13
    assert sum(1 for r in rows if r["category"] == "club") == 8
    assert sum(1 for r in rows if r["category"] == "ball") == 8
    print(f"wrote {len(rows)} unlock rows and {len(passwords)} passwords")
    print("categories:", dict(sorted(counts.items())))
    print("password owners:", dict(Counter(p["detail_owner"] for p in passwords)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
