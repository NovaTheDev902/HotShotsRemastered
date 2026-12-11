#!/usr/bin/env python3
"""Independent checks for the 16-overlays inventory CSVs."""
from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
EXPECTED_BINARIES = {"BOOT", "NTGUI", "SYSTEM", "GAME", "MENU", "MOVIE", "OFFMN", "ONMN"}
EXPECTED_GAPS = {
    "symbol-map-only": 215,
    "decompile-only": 22,
    "recovered-callback-missing": 42,
    "recovered-callback-decompiled": 13,
}


def rows(name: str):
    with (HERE / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    overlays = rows("overlays.csv")
    entries = rows("entrypoints.csv")
    gaps = rows("function-gaps.csv")
    errors = []

    if len(overlays) != 8:
        errors.append(f"overlays rows {len(overlays)} != 8")
    if {r["binary"] for r in overlays} != EXPECTED_BINARIES:
        errors.append("overlay binary set mismatch")
    total = sum(int(r["decompiled_functions"]) for r in overlays)
    if total != 15091:
        errors.append(f"decompiled total {total} != 15091")
    for r in overlays:
        if int(r["end_address"], 16) < int(r["load_address"], 16):
            errors.append(f"{r['binary']}: end < load")
        if int(r["named_functions"]) + int(r["auto_functions"]) != int(r["decompiled_functions"]):
            errors.append(f"{r['binary']}: named+auto != decompiled")
    by_binary = {r["binary"]: r for r in overlays}
    if int(by_binary["SYSTEM"]["decompiled_functions"]) != 4667:
        errors.append("SYSTEM decompiled != 4667")
    if int(by_binary["SYSTEM"]["staged_cpp"]) != 1843:
        errors.append("SYSTEM staged_cpp != 1843")
    if int(by_binary["SYSTEM"]["init_cpp"]) != 355:
        errors.append("SYSTEM init_cpp != 355")
    if int(by_binary["BOOT"]["callback_cpp"]) != 62:
        errors.append("BOOT callback_cpp != 62")
    if int(by_binary["MENU"]["callback_cpp"]) != 13:
        errors.append("MENU callback_cpp != 13")

    if len(entries) != 30:
        errors.append(f"entrypoints rows {len(entries)} != 30")
    kinds = Counter(r["kind"] for r in entries)
    for kind, expected in (("entry", 8), ("main-entry", 8), ("init-supplement", 4),
                           ("callback-supplement", 2), ("recovered-callback-group", 5),
                           ("analysis-variant", 2), ("overlay-loader", 1)):
        if kinds.get(kind, 0) != expected:
            errors.append(f"entrypoint kind {kind}={kinds.get(kind, 0)} != {expected}")

    if len(gaps) != 292:
        errors.append(f"gap rows {len(gaps)} != 292")
    gap_kinds = Counter(r["kind"] for r in gaps)
    if gap_kinds != Counter(EXPECTED_GAPS):
        errors.append(f"gap kinds {dict(gap_kinds)} != {EXPECTED_GAPS}")
    if len({(r['binary'], r['address']) for r in gaps}) != len(gaps):
        errors.append("duplicate binary/address gap rows")

    # SYSTEM boundary reconciliation.
    coverage = rows("system-coverage.csv")
    if len(coverage) != 2855:
        errors.append(f"system coverage rows {len(coverage)} != 2855")
    coverage_kinds = Counter(r["classification"] for r in coverage)
    if coverage_kinds != Counter({"boot-duplicate": 2810, "reachable": 45}):
        errors.append(f"system coverage kinds {dict(coverage_kinds)} != boot-duplicate 2810 / reachable 45")
    if any(not r["evidence"] for r in coverage):
        errors.append("system coverage row without evidence")
    summary = json.loads((HERE / "system-coverage-summary.json").read_text(encoding="utf-8"))
    if summary.get("decompile_only") != 2839 or summary.get("symbol_only") != 15:
        errors.append("SYSTEM decompile-only/symbol-only count mismatch")
    if summary.get("net_difference") != 2824:
        errors.append("SYSTEM net difference != 2824")
    if summary.get("curated_staged") != 1842:
        errors.append("SYSTEM curated staged != 1842")
    if summary.get("curated_missing") != ["0x002AA1D0"]:
        errors.append("SYSTEM curated missing set mismatch")
    if summary.get("staged_extra") != ["0x0026F5A0"]:
        errors.append("SYSTEM staged extra set mismatch")
    if summary.get("dead") != 0 or summary.get("unexplained") != 0:
        errors.append("SYSTEM dead/unexplained rows remain")

    # Symbol-map-only recovery audit.
    symbol_recovery = rows("symbol-map-recovery.csv")
    if len(symbol_recovery) != 215:
        errors.append(f"symbol recovery rows {len(symbol_recovery)} != 215")
    relations = Counter(r["relation"] for r in symbol_recovery)
    if relations != Counter({"unique-body": 173, "contained-alias": 38, "entry-body": 3, "partial-overlap": 1}):
        errors.append(f"symbol recovery relations {dict(relations)} unexpected")
    bodies = [r for r in symbol_recovery if int(r["size"]) > 64]
    if len(bodies) != 67:
        errors.append(f"symbol recovery >64 rows {len(bodies)} != 67")
    body_staged = Counter(r["staged"] for r in bodies)
    if body_staged != Counter({"staged-cpp": 42, "not-staged": 25}):
        errors.append(f"symbol recovery >64 staged {dict(body_staged)} != 42/25")
    if (HERE / "symbol-bodies-disassembly.txt").stat().st_size < 100000:
        errors.append("symbol body disassembly is unexpectedly small")

    # Recovered entry audit.
    entry_audit = rows("recovered-entry-audit.csv")
    if len(entry_audit) != 55:
        errors.append(f"entry audit rows {len(entry_audit)} != 55")
    audit_kinds = Counter(r["original_kind"] for r in entry_audit)
    if audit_kinds != Counter({"recovered-callback-missing": 42, "recovered-callback-decompiled": 13}):
        errors.append(f"entry audit kinds {dict(audit_kinds)} unexpected")
    audit_status = Counter(r["status"] for r in entry_audit)
    if audit_status != Counter({"candidate-body": 22, "tiny-return": 17, "decompiled-entry": 13,
                               "prologue-body": 2, "inside-existing-function": 1}):
        errors.append(f"entry audit status {dict(audit_status)} unexpected")
    if Counter((r["original_kind"], r["staged"]) for r in entry_audit) != Counter({
        ("recovered-callback-missing", "staged-external"): 39,
        ("recovered-callback-missing", "staged-cpp"): 3,
        ("recovered-callback-decompiled", "staged-cpp"): 13,
    }):
        errors.append("entry audit staged set unexpected")
    if (HERE / "recovery-disassembly.txt").stat().st_size < 30000:
        errors.append("recovered-entry disassembly is unexpectedly small")

    backlog = rows("staging-backlog.csv")
    if len(backlog) != 26:
        errors.append(f"staging backlog rows {len(backlog)} != 26")
    backlog_kinds = Counter(r["kind"] for r in backlog)
    if backlog_kinds != Counter({"symbol-map-body": 25, "system-curated-body": 1}):
        errors.append(f"staging backlog kinds {dict(backlog_kinds)} unexpected")
    manifest = rows("staging-manifest.csv")
    if len(manifest) != 26:
        errors.append(f"staging manifest rows {len(manifest)} != 26")
    if {r["address"] for r in manifest} != {r["address"] for r in backlog}:
        errors.append("staging manifest/backlog address set mismatch")
    entry_manifest = json.loads((HERE / "staging-entrypoints.json").read_text(encoding="utf-8"))
    if entry_manifest.get("pending") != 26:
        errors.append("staging-entrypoints pending != 26")
    if len(entry_manifest.get("game_entry_points", [])) != 25:
        errors.append("staging-entrypoints game count != 25")
    if len(entry_manifest.get("system_init_ranges", [])) != 1:
        errors.append("staging-entrypoints SYSTEM range count != 1")
    callers = rows("recovered-entry-callers.csv")
    if len(callers) != 42:
        errors.append(f"recovered caller rows {len(callers)} != 42")
    if any(r["disposition"] == "unresolved" for r in callers):
        errors.append("recovered caller audit has unresolved entries")
    reach = rows("symbol-body-reachability.csv")
    if len(reach) != 25:
        errors.append(f"symbol reachability rows {len(reach)} != 25")
    reach_counts = Counter(r["reachability"] for r in reach)
    if reach_counts != Counter({"referenced-static": 3,
                                "symbol-map-only-unresolved": 22}):
        errors.append(f"symbol reachability counts {dict(reach_counts)} unexpected")
    if {r["address"] for r in reach} != {r["address"] for r in backlog
                                          if r["kind"] == "symbol-map-body"}:
        errors.append("symbol reachability/backlog address set mismatch")

    if errors:
        for error in errors:
            print("FAIL:", error)
        return 1
    print("PASS: 8 binaries, 15091 decompiled, 30 entry points, 292 gaps")
    print("PASS: SYSTEM 4667 decompiled / 1843 staged / 355 init")
    print("PASS: SYSTEM boundary 2810 BOOT duplicates / 45 reachable / 0 dead")
    print("PASS: 215 symbol-map-only rows; 67 bodies >64 B; 25 unstaged")
    print("PASS: 42 recovered-missing / 13 recovered-decompiled; 26-row staging backlog")
    print("PASS: gap kinds", dict(sorted(gap_kinds.items())))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
