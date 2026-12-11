#!/usr/bin/env python3
"""Regression checks for the row-15 metadata-only asset parsers.

Run from the repository root:
    py -3 docs/superpowers/re/15-assets/tools/test_asset_formats.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parse_asset_formats as paf  # noqa: E402


def check(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    rows = paf.sample_rows(paf.ROOT)
    by_name = {r["entry_name"].lower(): r for r in rows}
    check(len(rows) == 17, "expected 17 representative rows, got %d" % len(rows))

    pin_mtl = by_name["pin.mtl"]
    check(pin_mtl["texture_count"] == 3, "pin MTL texture count")
    check(pin_mtl["pixel_bytes_total"] == 3968, "pin MTL pixel total")
    check(pin_mtl["clut_bytes_total"] == 192, "pin MTL CLUT total")
    check(pin_mtl["expected_mti_bytes"] == 4160, "pin MTL expected MTI size")

    pin_mti = by_name["pin.mti"]
    check(pin_mti["declared_by_equation"] is True, "pin MTI equation")
    check(pin_mti["extra_payload"] == 0, "pin MTI extra payload")
    check([t["pixel_offset"] for t in pin_mti["textures"]] == [0, 2048, 2176],
          "pin MTI pixel offsets")
    check([t["clut_offset"] for t in pin_mti["textures"]] == [3968, 4032, 4096],
          "pin MTI reverse CLUT offsets")

    douzou_mtl = by_name["douzou.mtl"]
    check(douzou_mtl["texture_count"] == 3, "douzou texture count")
    check(douzou_mtl["expected_mti_bytes"] == 6592, "douzou expected MTI size")
    douzou_mti = by_name["douzou.mti"]
    check(douzou_mti["declared_by_equation"] is True, "douzou MTI equation")
    check(douzou_mti["extra_payload"] == 0, "douzou extra payload")

    target_mtl = by_name["target.mtl"]
    check(target_mtl["texture_count"] == 0, "target MTL has no texture descriptors")
    check(target_mtl["expected_mti_bytes"] == 0, "target MTL expected size")

    target_mdl = by_name["target.mdl"]
    check(target_mdl["format"] == "MDL" and target_mdl["size"] == 3568, "target MDL size")
    check(target_mdl["first_u32"] == 0xE0, "target MDL first word")
    check(target_mdl["geometry_layout"] == "unresolved", "MDL body must stay unresolved")
    check(target_mdl["matrix_at_0x10_finite"] is True, "target MDL header floats")

    flag00 = by_name["flag00.mor"]
    check(flag00["header_bytes"] == 0x50, "flag00 0x50 header")
    check(flag00["object_count"] == 1 and flag00["name_is_ascii"] is False,
          "flag00 binary name envelope")

    flag05 = by_name["flag05.mor"]
    check(flag05["object_count"] == 3, "flag05 object count")
    check(flag05["payload_bytes"] == 304 - 0x50, "flag05 payload size")

    ani = by_name["i-16_s1111_w110.ani"]
    check(ani["object_count"] == 1, "ANI object count")
    check(ani["name_is_ascii"] is False, "ANI must not invent an ASCII name")
    check(ani["payload_bytes"] == 1536 - 0x50, "ANI payload size")

    cam = by_name["ca_pc00_ea_r00.cam"]
    check(cam["name"] == "Camera01", "CAM ASCII name")
    check(cam["object_count"] == 2, "CAM object count")
    check(cam["kind"] == 0x1B2CD601, "CAM +0x14 is a type/hash word, not a small enum")

    mta = by_name["jungle_h01_s1111.mta"]
    check(mta["name"] == "Material #878", "MTA ASCII name")
    uva = by_name["hakone_h03.uva"]
    check(uva["name"] == "Line04" and uva["object_count"] == 3, "UVA envelope")
    vca = by_name["ga_pc07_bi_r01.vca"]
    check(vca["name"] == "surprise_mark" and vca["object_count"] == 1, "VCA envelope")

    hd = by_name["cp_01.hd"]
    check(hd["magic_at_0x0c"] == "SShd", "HD SShd marker")
    check(hd["header_word1"] == 19712, "HD header word points at BD payload size")
    check(hd["codec"] == "unresolved (row 13)", "HD codec must stay row-13 owned")
    bd = by_name["cp_01.bd"]
    check(bd["size"] == 19712, "BD companion size")
    sq = by_name["j_01.sq"]
    check(sq["magic_at_0x0c"] == "SSsq", "SQ SSsq marker")
    check(sq["codec"] == "unresolved (row 13)", "SQ codec must stay row-13 owned")

    # A missing MTL must not cause a guessed MTI layout.
    unresolved = paf.parse_mti(b"\0" * 16)
    check(unresolved["layout"].startswith("unresolved"), "standalone MTI stays unresolved")

    print("PASS: 17 representative entries; pin/douzou MTI equations exact; "
          "MDL body, 0x50 payloads, and HD/BD/SQ codecs explicitly unresolved")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(1)
