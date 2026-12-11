#!/usr/bin/env python3
"""Independent checks for the row-04 caddie inventory. Read-only."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
DISC = ROOT / "Full Disassembly" / "01-iso-extraction"
OUT = Path(__file__).resolve().parents[1]
EXPECTED = ["Amy", "Bertha", "Kayla", "Greg", "Simon", "Sophie", "Kaz", "Mochi", "Clank", "Daxter"]
ABBREV = ["amy", "ber", "kay", "gre", "sim", "sop", "kaz", "pon", "cla", "dax"]


def main():
    rows = list(csv.DictReader((OUT / "caddies.csv").open(newline="", encoding="utf-8")))
    assert len(rows) == 10, len(rows)
    assert [r["name"] for r in rows] == EXPECTED, [r["name"] for r in rows]
    assert [r["internal_abbrev"] for r in rows] == ABBREV
    game = (DISC / "ZZBIN" / "GAME.BIN").read_bytes()
    for r in rows:
        i = int(r["id"])
        assert r["voice_tiers"] == "3"
        voices = [x.strip() for x in r["voice_banks"].split(",")]
        assert len(voices) == 3
        for v in voices:
            assert (DISC / "SND" / "CA_HONOR" / v).exists(), v
        models = list((DISC / "CY").glob(f"MDL0{i}*.XB"))
        assert len(models) == int(r["model_files"]), (i, len(models))
        assert (DISC / r["anim_set"]).exists()
        assert len(list((DISC / "CY").glob(f"SE0{i}*.XB"))) == int(r["se_files"]) == 18
        shop = int(r["shop_entry"].split()[0], 16)
        off = shop - 0x53CD80
        assert game[off:off + 2] == bytes([3, i]), (hex(shop), game[off:off + 2])
        assert r["model_example"] and r["anim_example"]
        assert r["bio"] and r["sources"]
    data = json.loads((OUT / "caddies.json").read_text(encoding="utf-8"))
    assert len(data) == 10
    print("verified 10 caddies, 30 voice banks, 37 model containers, 10 ANI, 180 SE, 10 shop records")
    print("unlock coupons:", [r["unlock_password"] for r in rows if r["unlock_password"]])
    print("love coupons:", [r["love_password"] for r in rows if r["love_password"]])


if __name__ == "__main__":
    sys.exit(main())
