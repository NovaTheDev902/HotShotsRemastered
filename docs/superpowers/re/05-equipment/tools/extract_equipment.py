#!/usr/bin/env python3
"""Extract club/ball names, model records, numeric stat records, and coupons.

Static only; no game execution. Guest load addresses:
  SYSTEM 0x22CC80, MENU/GAME 0x53CD80, OFFMN 0x55FB80.

Numeric stat records (SYSTEM):
  0x363470 + club_id*0x60 + class_id*0x20   (8 sets x 3 classes, B/A/Special)
  0x363770 + ball_id*0x20                   (8 balls)
Fields +0x00 Power, +0x04 Control (lower is better), +0x08 Impact,
+0x0C Spin, +0x10 extra sidespin modifier (Inferred), +0x14 straight-ball
flag (ball only). Consumers: GAME FUN_00581800, FUN_00582A20, FUN_00581960,
FUN_00584160; OFFMN FUN_00588A50 draws the four stat bars from the same fields.

Outputs (in the parent folder):
  equipment.csv
  equipment-stats.csv
  club-model-records.csv
  shop-items-crossref.csv
"""
from __future__ import annotations

import csv
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
ROOT = HERE.parents[4]
EXTRACTED = ROOT / "Full Disassembly" / "01-iso-extraction"
LOAD = {
    "SYSTEM": ("ZZBIN/SYSTEM.BIN", 0x22CC80),
    "MENU": ("ZZBIN/MENU.BIN", 0x53CD80),
    "GAME": ("ZZBIN/GAME.BIN", 0x53CD80),
    "OFFMN": ("ZZBIN/OFFMN.BIN", 0x55FB80),
}
CLUB_STATS = 0x363470
BALL_STATS = 0x363770
STAT_CLASSES = ("B-class", "A-class", "Special")


def load(name: str) -> tuple[bytes, int]:
    rel, base = LOAD[name]
    return (EXTRACTED / rel).read_bytes(), base


def cstr(data: bytes, base: int, addr: int) -> str:
    off = addr - base
    end = data.find(b"\0", off)
    return data[off:end].decode("latin-1", "replace")


def pointers(data: bytes, base: int, addr: int, count: int) -> list[int]:
    off = addr - base
    return list(struct.unpack_from(f"<{count}I", data, off))


def table_strings(name: str, addr: int, count: int) -> list[str]:
    data, base = load(name)
    return [cstr(data, base, p) for p in pointers(data, base, addr, count)]


def clean_description(text: str) -> str:
    return text.replace("\x07Z", "").replace("\x07", "").strip()


def stat_record(data: bytes, base: int, addr: int) -> dict[str, str | int]:
    off = addr - base
    rec = data[off:off + 0x20]
    power, control, impact, spin, curve = struct.unpack_from("<5f", rec, 0)
    return {
        "address": f"0x{addr:X}",
        "power": f"{power:.6f}",
        "control": f"{control:.6f}",
        "impact": f"{impact:.6f}",
        "spin": f"{spin:.6f}",
        "curve_modifier": f"{curve:.6f}",
        "straight_flag": rec[0x14],
    }


def main() -> int:
    system, sys_base = load("SYSTEM")
    menu, menu_base = load("MENU")
    game, game_base = load("GAME")

    club_names = table_strings("SYSTEM", 0x32BD10, 8)
    ball_names = table_strings("SYSTEM", 0x32BD30, 8)
    item_names = table_strings("SYSTEM", 0x32BDC0, 59)
    club_dirs = [cstr(menu, menu_base, p) for p in pointers(menu, menu_base, 0x555EA0, 8)]
    ball_dirs = [cstr(game, game_base, p) for p in pointers(game, game_base, 0x6BFC00, 8)]

    club_desc_ptrs = pointers(menu, menu_base, 0x554F48, 15)
    ball_desc_ptrs = pointers(menu, menu_base, 0x554F84, 17)
    club_descs = [clean_description(cstr(menu, menu_base, p)) for p in club_desc_ptrs]
    ball_descs = [clean_description(cstr(menu, menu_base, p)) for p in ball_desc_ptrs]

    club_records = []
    rec_off = 0x555D80 - menu_base
    for i in range(8):
        scale = struct.unpack_from("<f", menu, rec_off + 12 * i)[0]
        flags = menu[rec_off + 12 * i + 4:rec_off + 12 * i + 12].hex()
        club_records.append((i, club_names[i], club_dirs[i], scale, flags))

    coupons_path = OUT.parent / "06-shop-items" / "coupons.csv"
    coupons = list(csv.DictReader(coupons_path.open(encoding="utf-8"))) if coupons_path.exists() else []
    catalog_path = OUT.parent / "06-shop-items" / "catalog.csv"
    catalog = {(r["type_name"], r["name"]): r
               for r in csv.DictReader(catalog_path.open(encoding="utf-8"))} \
        if catalog_path.exists() else {}
    club_coupons = [r for r in coupons if r["category"] == "club set"]
    ball_coupons = [r for r in coupons if r["category"] == "ball"]

    def class_for(arg: str) -> str:
        hi = (int(arg, 16) >> 8) & 0xFF
        return {1: "B-class", 2: "A-class", 3: "Special"}.get(hi, "")

    dir_by_name = {}
    for name, model_dir in zip(club_names, club_dirs):
        dir_by_name[name] = model_dir
    for name, model_dir in zip(ball_names, ball_dirs):
        dir_by_name[name] = model_dir

    def model_for(unlock: str) -> str:
        base = unlock.split(" (", 1)[0]
        return dir_by_name.get(base, "")

    stat_rows: list[dict[str, str | int]] = []
    for club_id, name in enumerate(club_names):
        for class_id, class_name in enumerate(STAT_CLASSES):
            addr = CLUB_STATS + club_id * 0x60 + class_id * 0x20
            rec = stat_record(system, sys_base, addr)
            stat_rows.append({
                "kind": "club_set", "id": club_id, "name": name,
                "class_id": class_id, "class": class_name,
                **rec,
                "confidence": "Power/Control/Impact/Spin Confirmed by four consumers; curve Inferred; class names Confirmed",
                "evidence": "SYSTEM 0x363470; GAME FUN_00581800/FUN_00582A20/FUN_00581960/FUN_00584160; OFFMN FUN_00588A50",
            })
    for ball_id, name in enumerate(ball_names):
        addr = BALL_STATS + ball_id * 0x20
        rec = stat_record(system, sys_base, addr)
        stat_rows.append({
            "kind": "ball", "id": ball_id, "name": name,
            "class_id": "", "class": "",
            **rec,
            "confidence": "Power/Control/Impact/Spin Confirmed by four consumers; curve Inferred; straight flag Confirmed",
            "evidence": "SYSTEM 0x363770; GAME FUN_00581800/FUN_00582A20/FUN_00581960/FUN_00584160; OFFMN FUN_00588A50",
        })

    def summary(rec: dict[str, str | int]) -> str:
        return "P=%s C=%s I=%s S=%s" % (rec["power"], rec["control"], rec["impact"], rec["spin"])

    club_summary = {
        club_id: "; ".join(f"{STAT_CLASSES[c]}: {summary(next(r for r in stat_rows if r['kind'] == 'club_set' and r['id'] == club_id and r['class_id'] == c))}"
                            for c in range(3))
        for club_id in range(8)
    }
    ball_summary = {
        ball_id: summary(next(r for r in stat_rows if r['kind'] == 'ball' and r['id'] == ball_id))
        for ball_id in range(8)
    }

    rows: list[dict[str, str]] = []
    for i, (idx, name, model_dir, scale, flags) in enumerate(club_records):
        cat = catalog.get(("club", name), {})
        rows.append({
            "kind": "club_set", "id": str(idx), "name": name, "class": "",
            "stats": club_summary[idx],
            "catalog_id": cat.get("inv_id", ""), "model_dir": model_dir, "model_scale": f"{scale:.3f}",
            "model_flags_hex": flags, "description_slot": "", "description": "",
            "price_points": cat.get("price", "Not sold"), "shop_id": cat.get("slot", "Not sold"),
            "unlock": "default or coupon", "coupon_codes": "",
            "confidence": ("Confirmed names/models; numeric class stats in equipment-stats.csv; price from 06 catalog" if cat
                           else "Confirmed names/models; numeric class stats in equipment-stats.csv; no 06 sold-catalog slot"),
            "evidence": ("SYSTEM 0x32BD10; MENU 0x555EA0; MENU 0x555D80; SYSTEM 0x363470"
                         + ("; 06-shop-items/catalog.csv" if cat else "")),
        })
    for i, name in enumerate(ball_names):
        cat = catalog.get(("ball", name), {})
        rows.append({
            "kind": "ball", "id": str(i), "name": name, "class": "",
            "stats": ball_summary[i],
            "catalog_id": cat.get("inv_id", ""), "model_dir": ball_dirs[i], "model_scale": "",
            "model_flags_hex": "", "description_slot": "", "description": "",
            "price_points": cat.get("price", "Not sold"), "shop_id": cat.get("slot", "Not sold"),
            "unlock": "default or coupon", "coupon_codes": "",
            "confidence": ("Confirmed name/model; numeric stats in equipment-stats.csv; price from 06 catalog" if cat
                           else "Confirmed name/model; numeric stats in equipment-stats.csv; no 06 sold-catalog slot"),
            "evidence": ("SYSTEM 0x32BD30; GAME 0x6BFC00; SYSTEM 0x363770"
                         + ("; 06-shop-items/catalog.csv" if cat else "")),
        })
    for i, (desc, ptr) in enumerate(zip(club_descs, club_desc_ptrs)):
        rows.append({
            "kind": "club_description", "id": str(i), "name": "", "class": "",
            "catalog_id": "", "model_dir": "", "model_scale": "", "model_flags_hex": "",
            "description_slot": str(i), "description": desc, "price_points": "",
            "shop_id": "", "unlock": "", "coupon_codes": "",
            "confidence": "Confirmed text; item mapping Unresolved",
            "evidence": f"MENU 0x554F48+{4*i}=0x{ptr:08X}",
        })
    for i, (desc, ptr) in enumerate(zip(ball_descs, ball_desc_ptrs)):
        rows.append({
            "kind": "ball_description", "id": str(i), "name": "", "class": "",
            "catalog_id": "", "model_dir": "", "model_scale": "", "model_flags_hex": "",
            "description_slot": str(i), "description": desc, "price_points": "",
            "shop_id": "", "unlock": "", "coupon_codes": "",
            "confidence": "Confirmed text; item mapping Unresolved",
            "evidence": f"MENU 0x554F84+{4*i}=0x{ptr:08X}",
        })
    for r in club_coupons:
        arg = int(r["arg"], 16)
        rows.append({
            "kind": "club_coupon", "id": str(arg & 0xFF), "name": r["unlocks"],
            "class": class_for(r["arg"]), "catalog_id": str(arg & 0xFF),
            "model_dir": model_for(r["unlocks"]), "model_scale": "", "model_flags_hex": "",
            "description_slot": "", "description": "", "price_points": "",
            "shop_id": "", "unlock": r["password"], "coupon_codes": r["password"],
            "confidence": "Confirmed password table",
            "evidence": f"OFFMN 0x5BF4C0+{r['table_addr']} type 1 arg {r['arg']}",
        })
    for r in ball_coupons:
        arg = int(r["arg"], 16)
        rows.append({
            "kind": "ball_coupon", "id": str(arg & 0xFF), "name": r["unlocks"],
            "class": "", "catalog_id": str(arg & 0xFF),
            "model_dir": model_for(r["unlocks"]), "model_scale": "", "model_flags_hex": "",
            "description_slot": "", "description": "", "price_points": "",
            "shop_id": "", "unlock": r["password"], "coupon_codes": r["password"],
            "confidence": "Confirmed password table",
            "evidence": f"OFFMN 0x5BF4C0+{r['table_addr']} type 2 arg {r['arg']}",
        })

    for r in rows:
        if r["kind"] in ("club_set", "ball"):
            pass
        elif r["kind"].endswith("description"):
            r["stats"] = ""
        else:
            r["stats"] = "class is Confirmed; numeric record in equipment-stats.csv"
        if r["kind"].endswith("coupon"):
            r["shop_id"] = "Unresolved (shop record +0x04)"

    fieldnames = ["kind", "id", "name", "class", "stats", "catalog_id", "model_dir",
                  "model_scale", "model_flags_hex", "description_slot", "description",
                  "price_points", "shop_id", "unlock", "coupon_codes", "confidence", "evidence"]
    base = [r for r in rows if r["kind"] in ("club_set", "ball")]
    descriptions = [r for r in rows if r["kind"].endswith("description")]
    coupon_rows = [r for r in rows if r["kind"].endswith("coupon")]
    for filename, data in (("equipment.csv", base),
                           ("equipment-descriptions.csv", descriptions),
                           ("equipment-coupons.csv", coupon_rows)):
        with (OUT / filename).open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

    stat_fields = ["kind", "id", "name", "class_id", "class", "address", "power",
                   "control", "impact", "spin", "curve_modifier", "straight_flag",
                   "confidence", "evidence"]
    with (OUT / "equipment-stats.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=stat_fields)
        writer.writeheader()
        writer.writerows(stat_rows)

    with (OUT / "club-model-records.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["id", "name", "model_dir", "model_scale", "flags_hex", "evidence"])
        for idx, name, model_dir, scale, flags in club_records:
            writer.writerow([idx, name, model_dir, f"{scale:.3f}", flags,
                             f"MENU 0x{0x555D80 + 12*idx:08X}"])

    with (OUT / "shop-items-crossref.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["catalog_id", "name", "category", "coupon_codes", "evidence"])
        for i, name in enumerate(item_names):
            codes = [r["password"] for r in coupons if r["category"] == "shop item" and int(r["arg"], 16) == i]
            writer.writerow([i, name, "costume" if i < 24 else "capsule" if i < 35 else "other",
                             ";".join(codes), f"SYSTEM 0x{0x32BDC0 + 4*i:08X}"])

    # Anchor checks: 24 club class records + 8 ball records, exact known fields.
    assert len(stat_rows) == 32
    assert len([r for r in stat_rows if r["kind"] == "club_set"]) == 24
    assert len([r for r in stat_rows if r["kind"] == "ball"]) == 8
    assert stat_rows[0]["class"] == "B-class" and stat_rows[2]["class"] == "Special"
    pin_b = next(r for r in stat_rows if r["kind"] == "club_set" and r["name"] == "Pin Hole" and r["class"] == "B-class")
    assert pin_b["control"] == "-0.200000", pin_b["control"]
    big_air = next(r for r in stat_rows if r["kind"] == "club_set" and r["name"] == "Big Air" and r["class"] == "B-class")
    assert big_air["control"] == "0.000000" and big_air["impact"] == "-0.150000"
    straight = next(r for r in stat_rows if r["kind"] == "ball" and r["name"] == "Straight")
    assert straight["straight_flag"] == 1

    print(f"base={len(base)} descriptions={len(descriptions)} coupons={len(coupon_rows)} "
          f"stats={len(stat_rows)} clubs={len(club_names)} balls={len(ball_names)} "
          f"club_descs={len(club_descs)} ball_descs={len(ball_descs)} "
          f"club_coupons={len(club_coupons)} ball_coupons={len(ball_coupons)} "
          f"priced={sum(1 for r in base if r['price_points'] != 'Not sold')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
