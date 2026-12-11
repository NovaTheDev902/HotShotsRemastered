#!/usr/bin/env python3
"""Build the caddie inventory for docs/superpowers/re/04-caddies.

Read-only static extraction. It reads the local disc extraction, the existing
XB/CSV evidence, and the decompiled tables; it never runs the game and never
writes outside this owner's folder.

Confirmed inputs:
  SYSTEM 0x32BCA0        ten caddie-name pointers (load 0x22CC80)
  GAME file 0x188040     ten 16-byte records: name at +0, abbreviation at +8
                         (GAME load 0x53CD80 -> guest 0x6C4DC0)
  GAME 0x6BBCB2..        shop table type 3, caddie ids 0..9 (id at +1)
  SND/CA_HONOR/CY_*1..3  three voice banks per caddie
  CY/MDL0i*, ANI0i, SE0i* caddie models, animation set, 18 SE files each
  OFFMN FUN_0058F090     case 4 = caddie store unlock, case 8 = caddie love
  OFFMN FUN_0058F8F0(4)  unlock-all caddies 0..9
  SYSTEM FUN_002E55C0    caddie availability byte at 0x51BED0+0x8C+id
  MENU 0x1B181..0x1B4F1  caddie bio strings (leading 'Z' is a text control)
  Easter Eggs/passwords.csv  the 102 generated option passwords

Inferred, not confirmed: the bio-to-name mapping (the MENU block has no name
field), and the claim that no numeric caddie stat table exists. Both are marked
in the CSV.
"""
import csv
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "Easter Eggs" / "tools"))
import xb_extract as xb  # noqa: E402
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
OUT = Path(__file__).resolve().parents[1]
SYSTEM_LOAD = 0x22CC80
GAME_LOAD = 0x53CD80
MENU_LOAD = 0x53CD80
SYSTEM_TABLE = 0x32BCA0
GAME_NAME_TABLE = 0x188040  # file offset
GAME_SHOP_TABLE = 0x6BBCB2  # guest address, first caddie record (type 3, id 0)
CADDIE_AVAILABILITY = "0x51BED0+0x8C+id"
CADDIE_STORE_FLAG = "0x51BED0+0x96+id"

# MENU text offsets are the start of the text; the byte before is 'Z', a text
# control seen on every bio string in this block. The block has no name field;
# this mapping is by content and the known roster. Marked Inferred in the CSV.
BIOS = {
    "Bertha": [("You can count on this big momma for great advice.", 0x1B182)],
    "Kayla": [("Returning favorite from Hot Shots 3.", 0x1B1C2)],
    "Amy": [
        ("7-year old who loves to help out as a caddie.", 0x1B1F2),
        ("She will give you sweet and honest advice.", 0x1B222),
    ],
    "Simon": [
        ("50-year old pro with a trademark mustache.", 0x1B252),
        ("The man golfers can count on.", 0x1B282),
    ],
    "Greg": [
        ("68-year old butler with a handlebar mustache.", 0x1B2A2),
        ("Gentleman manners bring maturity.", 0x1B2D2),
    ],
    "Sophie": [
        ("27-year old returning caddie from Hot Shots 3.", 0x1B302),
        ("Don't let her costume distract you!", 0x1B342),
    ],
    "Kaz": [
        ("A 55-year old veteran sushi chef.", 0x1B372),
        ("Might seem like a grouch but loves the game.", 0x1B3A2),
    ],
    "Mochi": [
        ("A 2-year old Boston Terrier caddie.", 0x1B3D2),
        ("Wanders the courses looking for a golf-loving master.", 0x1B402),
    ],
    "Clank": [
        ("The perfect robot side-kick for golfers looking to", 0x1B442),
        ("get a technological edge over the competition!", 0x1B482),
    ],
    "Daxter": [
        ("Professional side-kick and fur meister.", 0x1B4C2),
        ("Loves jokes, animals, and hair conditioner.", 0x1B4F2),
    ],
}


def first_entry(path):
    _, entries = xb.parse(path.read_bytes())
    return entries[0]["name"] if entries else ""


def cstr(buf, load, addr):
    off = addr - load
    end = buf.find(b"\0", off)
    if off < 0 or end < 0:
        raise ValueError(f"string outside binary: 0x{addr:x}")
    return buf[off:end].decode("latin-1")


def system_names():
    buf = (DISC / "ZZBIN" / "SYSTEM.BIN").read_bytes()
    ptrs = struct.unpack_from("<10I", buf, SYSTEM_TABLE - SYSTEM_LOAD)
    return [cstr(buf, SYSTEM_LOAD, p) for p in ptrs]


def game_pairs():
    buf = (DISC / "ZZBIN" / "GAME.BIN").read_bytes()
    out = []
    for i in range(10):
        off = GAME_NAME_TABLE + 16 * i
        name = buf[off:buf.index(b"\0", off)].decode("latin-1")
        ab = buf[off + 8:buf.index(b"\0", off + 8)].decode("latin-1")
        out.append((name, ab))
    return out, buf


def bios_for(name):
    menu = (DISC / "ZZBIN" / "MENU.BIN").read_bytes()
    rows = []
    for text, off in BIOS.get(name, []):
        if menu[off:off + len(text)] != text.encode("latin-1"):
            raise ValueError(f"bio text mismatch for {name} at 0x{off:x}")
        if menu[off - 1:off] != b"Z":
            raise ValueError(f"missing Z control before {name} bio at 0x{off:x}")
        rows.append({"text": text, "file_offset": off, "guest": MENU_LOAD + off})
    return rows


def passwords():
    path = ROOT / "Easter Eggs" / "passwords.csv"
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def parse_arg(text):
    return int(text, 16)


def main():
    names = system_names()
    pairs, game = game_pairs()
    if names != [n for n, _ in pairs]:
        raise SystemExit("SYSTEM and GAME caddie name tables disagree")
    passwords_rows = passwords()
    by_type = {}
    for row in passwords_rows:
        by_type.setdefault(int(row["type"]), []).append(row)

    voice_files = sorted((DISC / "SND" / "CA_HONOR").glob("CY_*.XB"))
    rows = []
    for i, (name, ab) in enumerate(pairs):
        voices = [
            p for p in voice_files
            if p.name.upper().startswith(f"CY_{ab.upper()}") and p.suffix.upper() == ".XB"
        ]
        models = sorted((DISC / "CY").glob(f"MDL0{i}*.XB"))
        anim = DISC / "CY" / f"ANI0{i}.XB"
        se = sorted((DISC / "CY").glob(f"SE0{i}*.XB"))
        model_example = first_entry(models[0]) if models else ""
        anim_example = first_entry(anim) if anim.exists() else ""
        shop_guest = GAME_SHOP_TABLE + 2 * i
        shop_off = shop_guest - GAME_LOAD
        if game[shop_off:shop_off + 2] != bytes([3, i]):
            raise SystemExit(f"shop table mismatch at 0x{shop_guest:x} (id {i})")

        unlock_rows = [
            r for r in by_type.get(4, [])
            if parse_arg(r["arg"]) == i
        ]
        love_rows = [
            r for r in by_type.get(8, [])
            if parse_arg(r["arg"]) == 0x18 + i
        ]
        bios = bios_for(name)
        bio_text = " / ".join(b["text"] for b in bios)
        bio_sources = "; ".join(
            f"MENU file 0x{b['file_offset']:x}/guest 0x{b['guest']:x}" for b in bios
        )
        sources = (
            f"SYSTEM 0x32BCA0[{i}] -> 0x{struct.unpack_from('<I', (DISC / 'ZZBIN' / 'SYSTEM.BIN').read_bytes(), SYSTEM_TABLE - SYSTEM_LOAD + 4 * i)[0]:x}; "
            f"GAME file 0x{GAME_NAME_TABLE + 16 * i:x}/guest 0x{GAME_LOAD + GAME_NAME_TABLE + 16 * i:x}; "
            f"GAME shop 0x{shop_guest:x}; {bio_sources}; "
            f"SND/CA_HONOR/{', '.join(p.name for p in voices)}; "
            f"CY/MDL0{i}* ({len(models)} files; {model_example}); "
            f"CY/ANI0{i}.XB ({anim_example}); CY/SE0{i}* ({len(se)} files); "
            f"OFFMN FUN_0058F090 case 4/8 (case 8 love field 0x51C050+index); "
            f"OFFMN FUN_0058F8F0(4); SYSTEM FUN_002E55C0; "
            f"GAME FUN_0067E2A0 voice-tier selection (FUN_002E4230(0x51C050)); "
            f"GAME display table 0x690E88"
        )
        rows.append({
            "id": i,
            "name": name,
            "internal_abbrev": ab,
            "voice_banks": ", ".join(p.name for p in voices),
            "voice_tiers": len(voices),
            "model_set": f"data\\cc\\cc{i:02d}\\cm_ca{i:02d}_c00",
            "model_files": len(models),
            "model_example": model_example,
            "anim_set": f"CY/ANI0{i}.XB",
            "anim_example": anim_example,
            "se_files": len(se),
            "shop_entry": f"0x{shop_guest:x} (type 3, id {i})",
            "availability_field": CADDIE_AVAILABILITY,
            "store_flag_field": CADDIE_STORE_FLAG,
            "unlock_password": unlock_rows[0]["password"] if unlock_rows else "",
            "unlock_effect": (
                f"type 4 arg 0x{i:02x}: \"{unlock_rows[0]['in_game_message']}\"; "
                f"FUN_002E55C0 sets availability 2 (store display)"
                if unlock_rows else
                "No type-4 password. The GAME shop table still has a type-3 entry; "
                "default stock/other unlock is Unresolved."
            ),
            "love_password": love_rows[0]["password"] if love_rows else "",
            "love_id": f"0x{0x18 + i:02x}" if love_rows else "",
            "love_field": f"0x51C050+{i} (index id-0x18)",
            "love_cap": (
                "2; FUN_0058F090 case 8 loops FUN_002E40D0 until "
                "FUN_002E4230 returns 2"
            ),
            "love_effect": (
                f"type 8 arg 0x{0x18 + i:02x}: \"{love_rows[0]['in_game_message']}\"; "
                f"the case-8 loop increments until love level 2"
                if love_rows else
                "No type-8 love password; Clank/Daxter have no love coupon."
            ),
            "bio": bio_text,
            "honor_tiers": (
                f"{len(voices)} voice banks (1..{len(voices)}); "
                "GAME FUN_0067E2A0 selects tier = (rand>>8) % (love_level+1) + 1; "
                "love cap 2 confirmed by FUN_0058F090 case 8"
            ),
            "stats_status": (
                "Progression stat: love level 0-2 at 0x51C050+index; cap 2 is "
                "confirmed by the case-8 coupon loop. No numeric golf stats "
                "found; GAME 0x690E88 holds display scale/flags, not golf stats. "
                "A hidden stat table is Unresolved."
            ),
            "advice_profile": (
                "CA_HONOR voice bank is selected by the love-gated tier "
                "(1..love+1); the bio is narrative. Exact club-selection/advice "
                "effect is Unresolved."
            ),
            "confidence": (
                "Confirmed: id/name/abbrev/voice/model/shop entry; voice-tier "
                "selection rule in FUN_0067E2A0; love cap 2 in FUN_0058F090 "
                "case 8. Inferred: bio-to-name mapping; exact love thresholds. "
                "Unresolved: advice effect and default unlock for Amy/Bertha/Greg."
            ),
            "sources": sources,
        })

    OUT.mkdir(parents=True, exist_ok=True)
    csv_path = OUT / "caddies.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    json_path = OUT / "caddies.json"
    json_path.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {csv_path} ({len(rows)} caddies)")
    print(f"wrote {json_path}")
    print("voice files:", len(voice_files), "passwords:", len(passwords_rows))
    for r in rows:
        print(
            f"{r['id']} {r['name']:<7} {r['internal_abbrev']:<4} "
            f"voices={r['voice_tiers']} models={r['model_files']} "
            f"unlock={r['unlock_password'] or '-':<6} love={r['love_password'] or '-':<6}"
        )


if __name__ == "__main__":
    sys.exit(main())
