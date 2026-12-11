#!/usr/bin/env python3
"""Metadata-only parsers for Hot Shots Golf Fore! model-adjacent formats.

This tool never writes decoded payloads. It reads XB entries in memory through the
shared ``Easter Eggs/tools/xb_extract.py`` decoder and prints structural metadata.

Proven here
-----------
MTL
  +0x00 u32 material_count (relation to descriptor count not claimed)
  +0x10 u32 texture_count
  +0x20 texture_count * 0x50-byte descriptors:
      +0x00 u16 0x10
      +0x02 u16 width
      +0x04 u16 height
      +0x06 u16 width (repeat)
      +0x08 u16 height (repeat)
      +0x0A u8 log2(width)
      +0x0B u8 log2(height)
      +0x0C u16 0x14 in sampled files
      +0x0E u16 flags
      +0x10 u32 pixel_bytes
      +0x14 u16 width (repeat)
      +0x16 u16 height (repeat)

MTI
  Pixels are the concatenation of the MTL descriptor pixel_bytes, in descriptor order.
  Each texture is followed by a 64-byte CLUT (4bpp) or 1024-byte CLUT (8bpp), stored in
  reverse texture order. The equation is exact for the representative pin and douzou
  pairs; BG pairs carry extra payload and are reported as ``extra_payload``, not guessed.

0x50-prefixed animation/motion family (.ani/.mor/.cam/.mta/.uva/.vca)
  +0x00 u32 0x50 header size
  +0x04 u32 object/group count (semantic name Inferred)
  +0x10 u32 name length including NUL (for ASCII-named records)
  +0x14 u32 record kind/type
  +0x20 ASCII name, zero-padded to the 0x50 boundary
  +0x50 payload start
  The payload grammar differs by kind and is intentionally not claimed.

MDL
  No fixed magic and no proven section table. The parser exposes only the first word,
  file size, the 16 floats at +0x10, and printable strings. It does not claim vertices,
  bones, indices, or a section count.
"""
from __future__ import annotations

import argparse
import csv
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
XB_TOOLS = ROOT / "Easter Eggs" / "tools"
sys.path.insert(0, str(XB_TOOLS))
import xb_extract as xb  # noqa: E402

KNOWN_50 = {".ani", ".mor", ".cam", ".mta", ".uva", ".vca"}
KNOWN_SOUND = {".hd", ".bd", ".sq"}
KNOWN = {".mdl", ".mtl", ".mti"} | KNOWN_50 | KNOWN_SOUND


class FormatError(ValueError):
    pass


def _u32(data: bytes, off: int) -> int:
    if off + 4 > len(data):
        raise FormatError("u32 at 0x%x beyond %d bytes" % (off, len(data)))
    return struct.unpack_from("<I", data, off)[0]


def _u16(data: bytes, off: int) -> int:
    if off + 2 > len(data):
        raise FormatError("u16 at 0x%x beyond %d bytes" % (off, len(data)))
    return struct.unpack_from("<H", data, off)[0]


def _ascii(data: bytes, off: int, size: int) -> str | None:
    raw = data[off:off + size]
    if not raw:
        return None
    raw = raw.split(b"\0", 1)[0]
    if not raw:
        return ""
    if all(0x20 <= b < 0x7F for b in raw):
        return raw.decode("ascii")
    return None


def parse_mtl(data: bytes) -> dict:
    """Return MTL header and validated texture descriptors."""
    if len(data) < 0x20:
        raise FormatError("MTL shorter than 0x20")
    material_count = _u32(data, 0)
    texture_count = _u32(data, 0x10)
    max_count = (len(data) - 0x20) // 0x50
    if texture_count > max_count:
        raise FormatError("texture_count %d exceeds descriptor space %d" % (texture_count, max_count))
    textures = []
    for k in range(texture_count):
        off = 0x20 + 0x50 * k
        hdr = _u16(data, off)
        width = _u16(data, off + 2)
        height = _u16(data, off + 4)
        width2 = _u16(data, off + 6)
        height2 = _u16(data, off + 8)
        logw = data[off + 0x0A]
        logh = data[off + 0x0B]
        kind = _u16(data, off + 0x0C)
        flags = _u16(data, off + 0x0E)
        pixel_bytes = _u32(data, off + 0x10)
        width3 = _u16(data, off + 0x14)
        height3 = _u16(data, off + 0x16)
        if not (width == width2 == width3 and height == height2 == height3):
            raise FormatError("MTL descriptor %d dimensions disagree" % k)
        bpp = None
        if pixel_bytes * 2 == width * height:
            bpp = 4
        elif pixel_bytes == width * height:
            bpp = 8
        if bpp is None:
            raise FormatError("MTL descriptor %d size %d does not match %dx%d" %
                              (k, pixel_bytes, width, height))
        # The log fields are the allocation/tile exponent; a 64x56 texture uses
        # log2(height)=6, i.e. ceil to the next power of two rather than exact equality.
        if logw < 31 and not (width <= (1 << logw) < max(1, width * 2)):
            raise FormatError("MTL descriptor %d log2(width) mismatch" % k)
        if logh < 31 and not (height <= (1 << logh) < max(1, height * 2)):
            raise FormatError("MTL descriptor %d log2(height) mismatch" % k)
        textures.append({
            "index": k,
            "offset": off,
            "descriptor_header": hdr,
            "width": width,
            "height": height,
            "log2_width": logw,
            "log2_height": logh,
            "kind": kind,
            "flags": flags,
            "bpp": bpp,
            "pixel_bytes": pixel_bytes,
            "clut_bytes": 64 if bpp == 4 else 1024,
        })
    return {
        "format": "MTL",
        "material_count": material_count,
        "texture_count": texture_count,
        "textures": textures,
        "pixel_bytes_total": sum(t["pixel_bytes"] for t in textures),
        "clut_bytes_total": sum(t["clut_bytes"] for t in textures),
        "expected_mti_bytes": sum(t["pixel_bytes"] + t["clut_bytes"] for t in textures),
    }


def parse_mti(data: bytes, mtl: dict | None = None) -> dict:
    """Validate MTI against MTL descriptors; return offsets, never pixel data."""
    if mtl is None:
        return {"format": "MTI", "size": len(data), "layout": "unresolved (no MTL)"}
    expected = mtl["expected_mti_bytes"]
    pixel_total = mtl["pixel_bytes_total"]
    textures = []
    cursor = 0
    for t in mtl["textures"]:
        textures.append({
            "index": t["index"],
            "pixel_offset": cursor,
            "pixel_bytes": t["pixel_bytes"],
        })
        cursor += t["pixel_bytes"]
    clut_cursor = len(data)
    clut_offsets = {}
    for t in reversed(mtl["textures"]):
        clut_cursor -= t["clut_bytes"]
        clut_offsets[t["index"]] = clut_cursor
    exact = len(data) == expected
    for t in textures:
        t["clut_offset"] = clut_offsets[t["index"]] if exact else None
    return {
        "format": "MTI",
        "size": len(data),
        "pixel_bytes_total": pixel_total,
        "clut_bytes_total": mtl["clut_bytes_total"],
        "expected_bytes": expected,
        "declared_by_equation": exact,
        "extra_payload": len(data) - expected,
        "layout": "pixels+reverse-cluts" if exact else "unresolved",
        "textures": textures,
    }


def parse_50(data: bytes, ext: str) -> dict:
    """Parse the common 0x50-byte animation/motion header."""
    if len(data) < 0x50:
        raise FormatError("%s shorter than 0x50" % ext)
    if _u32(data, 0) != 0x50:
        raise FormatError("%s first word is not 0x50" % ext)
    name_len = _u32(data, 0x10)
    kind = _u32(data, 0x14)
    name = _ascii(data, 0x20, min(32, max(0, len(data) - 0x20)))
    if name_len > 64:
        raise FormatError("%s name length %d is implausible" % (ext, name_len))
    return {
        "format": "0x50-family",
        "extension": ext,
        "header_bytes": 0x50,
        "object_count": _u32(data, 4),
        "name_len": name_len,
        "kind": kind,
        "name": name,
        "name_is_ascii": name is not None,
        "payload_bytes": len(data) - 0x50,
        "payload_layout": "unresolved",
    }


def parse_mdl(data: bytes) -> dict:
    """Shallow MDL metadata; the geometry body is deliberately not interpreted."""
    if len(data) < 0x20:
        raise FormatError("MDL shorter than 0x20")
    floats = struct.unpack_from("<16f", data, 0x10)
    finite = all(math.isfinite(v) for v in floats)
    strings = []
    start = 0
    while start < len(data):
        end = data.find(b"\0", start)
        if end < 0:
            break
        raw = data[start:end]
        if len(raw) >= 4 and all(0x20 <= b < 0x7F for b in raw):
            strings.append(raw.decode("ascii"))
        start = end + 1
    return {
        "format": "MDL",
        "size": len(data),
        "first_u32": _u32(data, 0),
        "matrix_at_0x10_finite": finite,
        "matrix_at_0x10": list(floats) if finite else None,
        "printable_strings": strings[:16],
        "geometry_layout": "unresolved",
    }


def parse_sound(data: bytes, ext: str) -> dict:
    """Read only the sound envelope; the SPU/ADPCM codec remains row-13 work."""
    magic = None
    if len(data) >= 0x10:
        raw = data[0x0C:0x10]
        if all(0x20 <= b < 0x7F for b in raw):
            magic = raw.decode("ascii")
    return {
        "format": "sound-envelope",
        "extension": ext,
        "size": len(data),
        "magic_at_0x0c": magic,
        "header_word0": _u32(data, 0) if len(data) >= 4 else None,
        "header_word1": _u32(data, 4) if len(data) >= 8 else None,
        "payload_offset": 0x10 if magic else 0,
        "codec": "unresolved (row 13)",
    }


def parse_entry(data: bytes, name: str) -> dict:
    ext = Path(name).suffix.lower()
    if ext == ".mtl":
        return parse_mtl(data)
    if ext == ".mti":
        return parse_mti(data)
    if ext in KNOWN_50:
        return parse_50(data, ext)
    if ext in KNOWN_SOUND:
        return parse_sound(data, ext)
    if ext == ".mdl":
        return parse_mdl(data)
    raise FormatError("unsupported extension %s" % ext)


def load_sample(root: Path, xb_path: str, entry_name: str) -> tuple[str, bytes, dict]:
    path = root / "Full Disassembly" / "01-iso-extraction" / xb_path
    raw = path.read_bytes()
    _, entries = xb.parse(raw)
    match = next((e for e in entries if e["name"] == entry_name), None)
    if match is None:
        raise FormatError("entry not found: %s in %s" % (entry_name, xb_path))
    return ext_name(entry_name), xb.read_entry(raw, match), match


def ext_name(name: str) -> str:
    return name.rsplit("\\", 1)[-1]


def sample_rows(root: Path) -> list[dict]:
    """Representative, evidence-checked sample set; no bulk extraction."""
    rows = []
    samples = [
        ("CRS/CMN01.XB", "data\\ge\\flag\\crs1\\pin.MTL"),
        ("CRS/CMN01.XB", "data\\ge\\flag\\crs1\\pin.MTI"),
        ("CRS/SSN0/HOL0509.XB", "..\\database\\course05\\structure\\douzou.MTL"),
        ("CRS/SSN0/HOL0509.XB", "..\\database\\course05\\structure\\douzou.MTI"),
        ("CRS/CMN01.XB", "..\\database\\common\\target.mdl"),
        ("CRS/CMN01.XB", "..\\database\\common\\target.MTL"),
        ("CRS/CMN01.XB", "..\\database\\common\\drop.mdl"),
        ("CRS/CMN01.XB", "data\\ge\\flag\\crs1\\flag00.mor"),
        ("CRS/CMN01.XB", "data\\ge\\flag\\crs1\\flag05.mor"),
        ("CRS/SSN0/HOL0101.XB", "..\\database\\course01\\creature\\i-16_s1111_w110.ani"),
        ("PC/PC00/PC000000.XB", "data\\pc\\pc00\\01p\\ca_pc00_ea_r00.cam"),
        ("CRS/SSN0/HOL0801.XB", "..\\database\\course08\\hole\\jungle_h01_s1111.MTA"),
        ("CRS/SSN0/HOL0103.XB", "..\\database\\course01\\hole\\hakone_h03.UVA"),
        ("PC/PC07/PC070004.XB", "data\\pc\\pc07\\01p\\ga_pc07_bi_r01.vca"),
        ("CRS/CMN01.XB", "data\\sound\\se\\cp_01.hd"),
        ("CRS/CMN01.XB", "data\\sound\\se\\cp_01.bd"),
        ("GE/GE.XB", "data\\sound\\bgm\\j_01.sq"),
    ]
    mtls = {}
    for xb_path, entry in samples:
        name, blob, meta = load_sample(root, xb_path, entry)
        ext = Path(name).suffix.lower()
        if ext == ".mtl":
            parsed = parse_mtl(blob)
            mtls[(xb_path, Path(name).stem.lower())] = parsed
        elif ext == ".mti":
            key = (xb_path, Path(name).stem.lower())
            parsed = parse_mti(blob, mtls.get(key))
        else:
            parsed = parse_entry(blob, name)
        parsed.update({"xb_path": xb_path, "entry": entry, "entry_name": name,
                       "decoded_size": len(blob)})
        rows.append(parsed)
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--json", action="store_true", help="emit JSON instead of a table")
    args = ap.parse_args()
    try:
        rows = sample_rows(args.root)
    except (OSError, xb.XBError, FormatError) as exc:
        print("ERROR:", exc, file=sys.stderr)
        return 1
    if args.json:
        import json
        print(json.dumps(rows, indent=2))
        return 0
    fields = ["entry_name", "format", "decoded_size", "texture_count", "expected_mti_bytes",
              "declared_by_equation", "extra_payload", "object_count", "kind", "name",
              "first_u32", "magic_at_0x0c", "header_word1", "codec",
              "geometry_layout", "payload_layout", "layout"]
    w = csv.DictWriter(sys.stdout, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    for row in rows:
        w.writerow(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())
