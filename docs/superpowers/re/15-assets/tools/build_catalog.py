#!/usr/bin/env python3
"""Build the row-15 asset/container catalogue from existing scan outputs.

Inputs (read-only):
  Full Disassembly/01-iso-extraction/disc-inventory.json
  Easter Eggs/manifest.csv
  Easter Eggs/xb_entries.csv

Outputs (this folder):
  containers.csv       one row per XB container
  directories.csv      recursive and direct counts per disc directory
  codecs.csv           entry-count and byte totals per XB codec type
  extensions.csv       entry counts and signatures per decoded extension
  reconciliation.json  count/path reconciliation and validation results

No game is run, no disc payload is copied, and no file outside this folder is written.
"""

from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[5]

INVENTORY = REPO / "Full Disassembly" / "01-iso-extraction" / "disc-inventory.json"
MANIFEST = REPO / "Easter Eggs" / "manifest.csv"
ENTRIES = REPO / "Easter Eggs" / "xb_entries.csv"

# Extensions whose payload is understood well enough to name a parser or an owner.
FORMAT = {
    ".bmp": ("Windows BMP bitmap", "BMP header 42 4D; payload is a normal BMP", "row 15 assets; row 12 UI"),
    ".tm2": ("PS2 TIM2 texture", "magic 54 49 4D 32; PS2 TIM2 image/palette", "row 15; decode with a TIM2 reader"),
    ".hmp": ("height map", "16-byte minX/minZ/width/height header, float heights, material bytes", "row 02 holes/schema.md"),
    ".dat": ("plant/environment data", "0x14A envir marker or 64-byte plant record; see row 02", "row 02 holes; Easter Eggs/plant_dump.py"),
    ".mdl": ("model", "custom first word; model payload owned by the model/rebuild work", "row 15 signature; row 03/04 model owners"),
    ".mtl": ("material list", "custom first u32/version; companion to .mdl", "row 15 signature; model owner"),
    ".mti": ("texture image", "raw indexed image/palette; no container magic", "Easter Eggs/mti_to_png.py (heuristic palette)"),
    ".ani": ("animation", "custom 0x50-byte header/version; companion motion data", "row 15 signature; animation owner"),
    ".mor": ("motion", "custom 0x50-byte header/version", "row 15 signature"),
    ".cam": ("camera path", "custom 0x50-byte header/type 2", "row 15 signature"),
    ".mta": ("motion/animation table", "custom 0x50-byte header/type 1", "row 15 signature"),
    ".uva": ("UV animation", "custom 0x50-byte header/type 3", "row 15 signature"),
    ".vca": ("voice/camera animation", "custom 0x50-byte header/type 1", "row 13 audio/row 15 signature"),
    ".noi": ("noise/effect data", "custom first u32 1", "row 15 signature"),
    ".taf": ("texture animation frame", "custom first u32 1, second u32 6", "row 15 signature"),
    ".tai": ("texture animation info", "custom pixel/index data", "row 15 signature"),
    ".hd": ("sound header", "contains SShd at offset 12; companion .bd payload", "row 13 audio"),
    ".bd": ("sound data", "companion .hd payload; often zero-prefixed", "row 13 audio"),
    ".sq": ("BGM sequence", "contains SSq at offset 12; sequence data", "row 13 audio"),
    ".txt": ("editor text list", "ASCII/Shift-JIS path lines; plant entry lists", "row 02/15"),
    ".ico": ("menu icon", "Windows ICO header 00 00 01 00", "row 12 ui-text"),
    ".bin": ("raw binary", "data\\common\\ascii.bin; inspect before use", "row 15"),
}

CODEC_LABEL = {
    "0": "Huffman then LZ (compound)",
    "1": "Huffman",
    "2": "LZ",
    "3": "stored",
}


def norm(path: str) -> str:
    """Normalize a disc path for comparison, dropping the ISO ';1' version."""
    path = path.replace("\\", "/")
    return re.sub(r";1$", "", path)


def ext_of(name: str) -> str:
    return (os.path.splitext(name)[1] or "<none>").lower()


def top(counter: Counter, n: int = 6) -> str:
    return "|".join(f"{k}:{v}" for k, v in counter.most_common(n))


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main() -> int:
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    manifest = read_csv(MANIFEST)
    entries = read_csv(ENTRIES)

    inv_dirs = [r for r in inventory if r.get("directory")]
    inv_files = [r for r in inventory if not r.get("directory")]
    inv_paths = {norm(r["path"]): r for r in inv_files}
    inv_dir_paths = {norm(r["path"]) for r in inv_dirs}

    generated = {"disc-inventory.json", "manifest.json"}
    actual = [r for r in manifest if r["path"] not in generated]
    extra = [r for r in manifest if r["path"] in generated]
    xb_rows = [r for r in actual if r["is_xb"] == "1"]
    nonxb_rows = [r for r in actual if r["is_xb"] == "0"]

    # Aggregate the decoded entry table by container path.
    per_path: dict[str, dict] = defaultdict(lambda: {
        "entries": 0,
        "decoded": 0,
        "codecs": Counter(),
        "exts": Counter(),
        "magic": Counter(),
        "signatures": Counter(),
        "decoded_sizes": [],
        "errors": Counter(),
    })
    codec_totals = Counter()
    codec_bytes = Counter()
    codec_files: dict[str, set] = defaultdict(set)
    for r in entries:
        d = per_path[r["xb_path"]]
        d["entries"] += 1
        size = int(r["decoded_size"] or 0)
        d["decoded"] += size
        d["decoded_sizes"].append(size)
        d["codecs"][r["codec_type"]] += 1
        d["exts"][ext_of(r["name"])] += 1
        d["magic"][r["magic"] or "<none>"] += 1
        d["signatures"][r["first16_hex"] or "<none>"] += 1
        if r["error"]:
            d["errors"][r["error"]] += 1
        codec_totals[r["codec_type"]] += 1
        codec_bytes[r["codec_type"]] += size
        codec_files[r["codec_type"]].add(r["xb_path"])

    xb_paths = {r["path"] for r in xb_rows}
    entry_paths = set(per_path)
    missing_entry = sorted(xb_paths - entry_paths)
    extra_entry = sorted(entry_paths - xb_paths)

    containers = []
    mismatch = []
    for r in sorted(xb_rows, key=lambda x: x["path"]):
        d = per_path.get(r["path"])
        if d is None:
            continue
        computed_entries = d["entries"]
        computed_decoded = d["decoded"]
        manifest_entries = int(r["xb_entries"] or 0)
        manifest_decoded = int(r["xb_decoded_size"] or 0)
        if computed_entries != manifest_entries or computed_decoded != manifest_decoded:
            mismatch.append({
                "path": r["path"],
                "manifest_entries": manifest_entries,
                "computed_entries": computed_entries,
                "manifest_decoded": manifest_decoded,
                "computed_decoded": computed_decoded,
            })
        containers.append({
            "path": r["path"],
            "file_size": int(r["size"] or 0),
            "entries": computed_entries,
            "decoded_bytes": computed_decoded,
            "codec_types": "".join(sorted(d["codecs"])),
            "codec_counts": "|".join(f"{k}:{d['codecs'][k]}" for k in sorted(d["codecs"])),
            "extensions": top(d["exts"]),
            "first16_top": top(d["signatures"], 3),
            "errors": top(d["errors"], 2),
        })

    # Per-directory aggregates over actual files (manifest excludes generated JSON).
    actual_paths = [r["path"] for r in actual]
    actual_path_map = {r["path"]: r for r in actual}
    prefixes = set()
    for p in actual_paths:
        parts = p.split("/")
        for i in range(1, len(parts)):
            prefixes.add("/".join(parts[:i]))
    prefixes |= inv_dir_paths

    direct_files = Counter()
    rec_files = Counter()
    rec_xb = Counter()
    rec_nonxb = Counter()
    rec_bytes = Counter()
    rec_entries = Counter()
    rec_decoded = Counter()
    rec_codecs: dict[str, set] = defaultdict(set)
    rec_exts: dict[str, Counter] = defaultdict(Counter)

    for p in actual_paths:
        r = actual_path_map[p]
        parts = p.split("/")
        parents = ["/".join(parts[:i]) for i in range(1, len(parts))] or ["."]
        direct_files[os.path.dirname(p) or "."] += 1
        for pref in parents:
            rec_files[pref] += 1
            rec_bytes[pref] += int(r["size"] or 0)
            d = per_path.get(p, {})
            if r["is_xb"] == "1":
                rec_xb[pref] += 1
                rec_entries[pref] += d.get("entries", 0)
                rec_decoded[pref] += d.get("decoded", 0)
                rec_codecs[pref].update(d.get("codecs", {}))
                rec_exts[pref].update(d.get("exts", {}))
            else:
                rec_nonxb[pref] += 1
                rec_exts[pref][ext_of(p)] += 1

    directories = []
    for pref in sorted(prefixes | set(direct_files)):
        directories.append({
            "directory": pref,
            "direct_files": direct_files[pref],
            "recursive_files": rec_files[pref],
            "recursive_xb": rec_xb[pref],
            "recursive_nonxb": rec_nonxb[pref],
            "file_bytes": rec_bytes[pref],
            "entries": rec_entries[pref],
            "decoded_bytes": rec_decoded[pref],
            "codec_types": "".join(sorted(rec_codecs[pref])),
            "extensions": top(rec_exts[pref], 6),
            "empty_in_inventory": pref in inv_dir_paths and rec_files[pref] == 0,
        })

    codecs = [{
        "codec_type": c,
        "label": CODEC_LABEL.get(c, "unknown"),
        "entries": codec_totals[c],
        "decoded_bytes": codec_bytes[c],
        "containers": len(codec_files[c]),
    } for c in sorted(codec_totals)]

    ext_totals = Counter()
    ext_bytes = Counter()
    ext_files: dict[str, set] = defaultdict(set)
    ext_magic: dict[str, Counter] = defaultdict(Counter)
    ext_sig: dict[str, Counter] = defaultdict(Counter)
    for r in entries:
        e = ext_of(r["name"])
        ext_totals[e] += 1
        ext_bytes[e] += int(r["decoded_size"] or 0)
        ext_files[e].add(r["xb_path"])
        ext_magic[e][r["magic"] or "<none>"] += 1
        ext_sig[e][r["first16_hex"] or "<none>"] += 1
    extensions = []
    for e in sorted(ext_totals):
        fmt, note, owner = FORMAT.get(e, ("custom/unknown", "no documented magic; inspect samples", "row 15 gap"))
        extensions.append({
            "extension": e,
            "entries": ext_totals[e],
            "decoded_bytes": ext_bytes[e],
            "containers": len(ext_files[e]),
            "top_magic": top(ext_magic[e], 4),
            "top_first16": top(ext_sig[e], 5),
            "format": fmt,
            "note": note,
            "owner": owner,
        })

    # Reconciliation and validation.
    manifest_paths = {r["path"] for r in actual}
    inv_only = sorted(set(inv_paths) - manifest_paths)
    manifest_only = sorted(manifest_paths - set(inv_paths))
    inventory_file_bytes = sum(int(r["size"] or 0) for r in inv_files)
    manifest_file_bytes = sum(int(r["size"] or 0) for r in actual)
    xb_file_bytes = sum(int(r["size"] or 0) for r in xb_rows)
    nonxb_file_bytes = sum(int(r["size"] or 0) for r in nonxb_rows)
    empty_dirs = sorted(p for p in inv_dir_paths if rec_files[p] == 0)
    total_entries = sum(d["entries"] for d in per_path.values())
    total_decoded = sum(d["decoded"] for d in per_path.values())
    top_dirs = [r for r in directories if "/" not in r["directory"]]
    directory_totals = {
        "files": sum(int(r["recursive_files"]) for r in top_dirs),
        "entries": sum(int(r["entries"]) for r in top_dirs),
        "decoded_bytes": sum(int(r["decoded_bytes"]) for r in top_dirs),
    }
    extension_totals = {
        "entries": sum(ext_totals.values()),
        "decoded_bytes": sum(ext_bytes.values()),
    }
    codec_checks = {
        "entries": sum(codec_totals.values()),
        "decoded_bytes": sum(codec_bytes.values()),
    }

    reconciliation = {
        "inventory_entries": len(inventory),
        "inventory_directories": len(inv_dirs),
        "inventory_files": len(inv_files),
        "manifest_rows": len(manifest),
        "manifest_generated_rows": len(extra),
        "manifest_actual_files": len(actual),
        "manifest_xb_files": len(xb_rows),
        "manifest_non_xb_files": len(nonxb_rows),
        "xb_entry_rows": len(entries),
        "xb_entry_paths": len(entry_paths),
        "xb_entries_total": total_entries,
        "xb_decoded_bytes_total": total_decoded,
        "inventory_file_bytes": inventory_file_bytes,
        "manifest_file_bytes": manifest_file_bytes,
        "xb_file_bytes": xb_file_bytes,
        "non_xb_file_bytes": nonxb_file_bytes,
        "codec_entries": dict(sorted(codec_totals.items())),
        "directory_totals": directory_totals,
        "extension_totals": extension_totals,
        "codec_totals": codec_checks,
        "empty_inventory_dirs": empty_dirs,
        "inventory_files_absent_from_manifest": inv_only,
        "manifest_files_absent_from_inventory": manifest_only,
        "xb_files_without_entries": missing_entry,
        "entry_files_without_manifest": extra_entry,
        "container_metadata_mismatches": mismatch,
        "checks": {
            "inventory_totals": len(inv_dirs) + len(inv_files) == len(inventory),
            "manifest_actual_plus_generated": len(actual) + len(extra) == len(manifest),
            "actual_split_xb_nonxb": len(xb_rows) + len(nonxb_rows) == len(actual),
            "xb_files_match_entry_paths": xb_paths == entry_paths,
            "entry_total_matches": total_entries == 144138,
            "decoded_total_matches": total_decoded == 4312792376,
            "container_metadata_matches_manifest": not mismatch,
            "no_inventory_manifest_gap": not inv_only and not manifest_only,
            "directory_totals_match": (
                directory_totals["files"] == len(actual)
                and directory_totals["entries"] == total_entries
                and directory_totals["decoded_bytes"] == total_decoded
            ),
            "extension_totals_match": (
                extension_totals["entries"] == total_entries
                and extension_totals["decoded_bytes"] == total_decoded
            ),
            "codec_totals_match": (
                codec_checks["entries"] == total_entries
                and codec_checks["decoded_bytes"] == total_decoded
            ),
        },
    }

    OUT.mkdir(parents=True, exist_ok=True)
    def write_csv(name: str, rows: list[dict]) -> None:
        with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    write_csv("containers.csv", containers)
    write_csv("directories.csv", directories)
    write_csv("codecs.csv", codecs)
    write_csv("extensions.csv", extensions)
    (OUT / "reconciliation.json").write_text(json.dumps(reconciliation, indent=2) + "\n", encoding="utf-8")

    print(json.dumps({k: reconciliation[k] for k in (
        "inventory_entries", "inventory_directories", "inventory_files",
        "manifest_rows", "manifest_generated_rows", "manifest_actual_files",
        "manifest_xb_files", "manifest_non_xb_files", "xb_entry_rows",
        "xb_entries_total", "xb_decoded_bytes_total",
    )}, indent=2))
    print("checks:", json.dumps(reconciliation["checks"], indent=2))
    print("empty inventory dirs:", len(empty_dirs))
    if inv_only:
        print("inventory-only paths:", inv_only[:10])
    if manifest_only:
        print("manifest-only paths:", manifest_only[:10])
    return 0 if all(reconciliation["checks"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
