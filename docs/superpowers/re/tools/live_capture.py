#!/usr/bin/env python3
"""One-shot live capture batch for Hot Shots Golf Fore!.

Runs the native port under tools/smoke_native.py for each named capture in
CAPTURES, then reads the resulting 32 MiB RDRAM dump and extracts every address
the open gap register needs into one manifest.

Static-only rule no longer applies to this tool: it deliberately boots the game.
It never writes to the disc, never patches guest code, and never commits.

Usage (from the repository root):
    py -3 docs/superpowers/re/tools/live_capture.py --all
    py -3 docs/superpowers/re/tools/live_capture.py --only tee-armed
    py -3 docs/superpowers/re/tools/live_capture.py --parse-only tee-armed
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EXE = ROOT / "port/work/clean/build-slot-callback/Release/HotShotsRemastered.exe"
SEED_DIR = ROOT / "port/work/clean/fps-cmsar-swing-attribution"
SMOKE = ROOT / "port/outputs/HotShotsRemastered/tools/smoke_native.py"
ISO = ROOT / "Hot Shots Golf Fore!.iso"
CD_ROOT = Path("C:/Users/Brayd/Documents/Codex/2026-10-20/i-w/work/hotshots-disc")
OUT = ROOT / "port/work/live-captures-20261208"

# Proven 1P-stroke baseline: reaches the tee and completes one 3-click swing.
BASELINE = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1560:cross;"
            "t=1720:cross;t=1860:cross;t=2000:cross;t=2150:cross;t=2400:cross;"
            "t=3850:cross;t=3895:cross;t=3940:cross")

# M1 menu recipe truncated before the GAME handoff (reaches the settings screen).
MENU = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;"
        "t=1624:cross;t=1910:cross;t=2244:cross")

# Mode-select guesses: the M1 recipe has a list navigation at ~2630.
TOUR_A = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;"
          "t=1624:cross;t=1860:down;t=1900:down;t=1960:cross")
TOUR_B = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;"
          "t=1624:cross;t=1910:cross;t=2244:cross;t=2600:down;t=2660:down;"
          "t=2740:cross")

# Menu stages, calibrated from the batch run: ~23 guest ticks per wall second.
# 1910 = profile confirmed (Load screen is 85-95 s); 2244 = first hub selection.
HUB = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;"
       "t=1624:cross;t=1910:cross")
SETTINGS = ("t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;"
            "t=1624:cross;t=1910:cross;t=2244:cross")

# The loaded profile opens a demo replay of its saved round ("Demo Press X To
# Exit").  These probes press a button after that overlay is up.
DEMO_EXIT = HUB + ";t=2600:cross"
DEMO_START = HUB + ";t=2600:start"
DEMO_LATE = HUB + ";t=3000:cross"

# The proven 10-press New Game script (slot-one-menu-entry/reload.json) reaches
# the real Character Select at ~148 s.  Character Select returns to the top menu
# on any input, so one more Cross should show the top menu.
SLOT_ONE = ("t=30:cross;t=39:cross;t=50:cross;t=60:cross;t=75:cross;"
            "t=86:cross;t=98:cross;t=110:cross;t=127:cross;t=140:cross")
TOP_MENU = SLOT_ONE + ";t=150:cross"
TOP_MENU_RIGHT = (SLOT_ONE + ";t=150:right;t=153:right;t=158:cross")
TOP_MENU_DOWN = (SLOT_ONE + ";t=150:down;t=153:down;t=158:cross")
# MAINMENU icon order (archive materials): 1P, 4P, Data, Shop, Options,
# Tournament, VS, Training, Mini, Guide, Stroke, Match.  Two Rights reached
# Data, so five Rights should reach the Tournament icon.
TOP_MENU_TOUR = (SLOT_ONE + ";t=150:right;t=151:right;t=152:right;"
                 "t=153:right;t=154:right;t=160:cross")
TOP_MENU_TOUR_LATE = (SLOT_ONE + ";t=150:right;t=151:right;t=152:right;"
                      "t=153:right;t=154:right;t=165:cross")
# The Right row cycles back to 1P after five steps, while Down reaches the
# deeper list.  Two Downs already reached Data, so five Downs should reach the
# sixth icon (Tournament).
TOP_MENU_TOUR_DOWN = (SLOT_ONE + ";t=150:down;t=151:down;t=152:down;"
                      "t=153:down;t=154:down;t=165:cross")
TOP_MENU_TOUR_DOWN_EARLY = (SLOT_ONE + ";t=150:down;t=151:down;t=152:down;"
                            "t=153:down;t=154:down;t=160:cross")
# MAINMENU has 12 icons in three pages; the first page is 1P, 4P, Data, Shop,
# Options.  The second page starts with Tournament, so page-right (R1) then
# Cross should select it.
TOP_MENU_R1 = SLOT_ONE + ";t=150:r1;t=160:cross"
TOP_MENU_R1_LATE = SLOT_ONE + ";t=150:r1;t=165:cross"
TOP_MENU_R1_158 = SLOT_ONE + ";t=150:r1;t=158:cross"
TOP_MENU_R1_159 = SLOT_ONE + ";t=150:r1;t=159:cross"
TOP_MENU_L1 = SLOT_ONE + ";t=150:l1;t=160:cross"
TOP_MENU_L1_159 = SLOT_ONE + ";t=150:l1;t=159:cross"
# The page change only holds while the page button is down.  Keep the proven
# wall-clock schedule for the ten setup presses, then use guest ticks for a
# Cross four ticks into the R1/L1 press.
PAGE_HOLD_TICKS = "t=3480:r1;t=3484:cross"
PAGE_HOLD_L1_TICKS = "t=3480:l1;t=3484:cross"
# Page change happens on the page-button release, not the press.  Cross after.
PAGE_REL_TICKS = "t=3480:r1;t=3490:cross"
PAGE_REL2_TICKS = "t=3480:r1;t=3492:cross"

CAPTURES = {
    # name          ticks     delay  seconds
    "menu-hub": dict(ticks=MENU, delay=70, seconds=95),
    "tee-armed": dict(ticks=BASELINE, delay=170, seconds=195),
    "tour-a": dict(ticks=TOUR_A, delay=85, seconds=110),
    "tour-b": dict(ticks=TOUR_B, delay=95, seconds=120),
    "hub-menu": dict(ticks=HUB, delay=108, seconds=130),
    "settings": dict(ticks=SETTINGS, delay=122, seconds=145),
    # Mid-flight: the 3-click swing ends at tick 3940, so 176 s is past launch.
    "flight": dict(ticks=BASELINE, delay=176, seconds=200),
    # Pause menu at the hole-9 board, to find the quit-to-hub path.
    "pause": dict(ticks=BASELINE + ";t=4200:start", delay=160, seconds=185),
    # Exit the saved-round demo, then look for the top menu / pause path.
    "demo-exit": dict(ticks=DEMO_EXIT, delay=125, seconds=145,
                      env={"HOTSHOTS_TRACE_MENU_TICK": "2600",
                           "HOTSHOTS_TRACE_PAD_STATE": "1"}),
    "demo-start": dict(ticks=DEMO_START, delay=125, seconds=145),
    "demo-exit-late": dict(ticks=DEMO_LATE, delay=140, seconds=160),
    # Card-read trace: does the full save load, or does the game fall back to
    # the attract demo?
    "card-trace": dict(ticks=HUB, delay=108, seconds=130,
                       env={"HOTSHOTS_TRACE_MC_RPC": "1",
                            "HOTSHOTS_TRACE_IOP_MEMCARD": "1"}),
    # Same trace after the profile confirm (Cross at 2244): this is the full
    # 127,380-byte save read that decides whether the top menu appears.
    "card-trace-confirm": dict(ticks=SETTINGS, delay=122, seconds=145,
                               env={"HOTSHOTS_TRACE_MC_RPC": "1",
                                    "HOTSHOTS_TRACE_IOP_MEMCARD": "1"}),
    # New Game path: the M1 recipe reaches the Confirmation screen, and the
    # Cross at 2244 presses Go Play.  This is a real round, not the attract demo.
    "newgame-tee": dict(ticks=MENU, delay=170, seconds=190),
    "newgame-pause": dict(ticks=MENU + ";t=3800:start", delay=175, seconds=195),
    # The proven 10-press script confirms the profile at wall-clock 98 s, which
    # is guest tick 2254, ten ticks later than the failing SETTINGS recipe.
    "confirm-2254": dict(ticks=HUB + ";t=2254:cross", delay=120, seconds=140),
    "confirm-2254-circle": dict(ticks=HUB + ";t=2254:circle", delay=120, seconds=140),
    # Real Character Select via the proven New Game script, then top menu.
    "newgame-menu": dict(ticks=None, script=TOP_MENU, delay=165, seconds=185),
    # Move the top-menu cursor from the default 1P item toward item 0x12
    # (Tournament).  The top menu is only up for ~2 s before the Cross.
    "tour-right": dict(ticks=None, script=TOP_MENU_RIGHT, delay=195, seconds=215),
    "tour-down": dict(ticks=None, script=TOP_MENU_DOWN, delay=195, seconds=215),
    "tour-5right": dict(ticks=None, script=TOP_MENU_TOUR, delay=200, seconds=220),
    "tour-5right-late": dict(ticks=None, script=TOP_MENU_TOUR_LATE, delay=205, seconds=225),
    "tour-5down": dict(ticks=None, script=TOP_MENU_TOUR_DOWN, delay=205, seconds=225),
    "tour-5down-early": dict(ticks=None, script=TOP_MENU_TOUR_DOWN_EARLY, delay=200, seconds=220),
    "tour-r1": dict(ticks=None, script=TOP_MENU_R1, delay=200, seconds=220),
    "tour-r1-late": dict(ticks=None, script=TOP_MENU_R1_LATE, delay=205, seconds=225),
    "tour-r1-158": dict(ticks=None, script=TOP_MENU_R1_158, delay=200, seconds=220),
    "tour-r1-159": dict(ticks=None, script=TOP_MENU_R1_159, delay=200, seconds=220),
    "tour-l1": dict(ticks=None, script=TOP_MENU_L1, delay=200, seconds=220),
    "tour-l1-159": dict(ticks=None, script=TOP_MENU_L1_159, delay=200, seconds=220),
    "tour-r1-hold": dict(script=SLOT_ONE, ticks=PAGE_HOLD_TICKS, delay=200, seconds=220),
    "tour-l1-hold": dict(script=SLOT_ONE, ticks=PAGE_HOLD_L1_TICKS, delay=200, seconds=220),
    "tour-r1-rel": dict(script=SLOT_ONE, ticks=PAGE_REL_TICKS, delay=200, seconds=220),
    "tour-r1-rel2": dict(script=SLOT_ONE, ticks=PAGE_REL2_TICKS, delay=200, seconds=220),
}


def u8(d, a):
    return d[a]


def u16(d, a):
    return struct.unpack_from("<H", d, a)[0]


def s16(d, a):
    return struct.unpack_from("<h", d, a)[0]


def u32(d, a):
    return struct.unpack_from("<I", d, a)[0]


def f32(d, a):
    return round(struct.unpack_from("<f", d, a)[0], 6)


def hexbytes(d, a, n):
    return d[a:a + n].hex()


def extract(d: bytes) -> dict:
    """Every live value the open gaps name, plus the pointer-chased meter object."""
    out: dict = {}

    # --- mode / settings block (GAP-M2-01, GAP-ENC-03/04) ---
    out["mode_0x51BC91"] = u8(d, 0x51BC91)
    out["settings_0x51BC90_16"] = hexbytes(d, 0x51BC90, 0x10)
    out["bc92_0x51BC92"] = u8(d, 0x51BC92)
    out["bc93_0x51BC93"] = u8(d, 0x51BC93)
    out["bc80_0x51BC80_16"] = hexbytes(d, 0x51BC80, 0x10)

    # --- tournament event record (GAP-TOUR-01) ---
    out["record_0x51BAC0_0x58"] = hexbytes(d, 0x51BAC0, 0x58)
    out["sibling_0x51BAC8"] = u8(d, 0x51BAC8)
    out["event_index_0x51BACC"] = u32(d, 0x51BACC)
    out["bb20_0x51BB20"] = u32(d, 0x51BB20)
    out["bcd0_0x51BCD0_8"] = hexbytes(d, 0x51BCD0, 8)
    out["be9c_0x51BE9C"] = u32(d, 0x51BE9C)
    out["bf0e_0x51BF0E"] = u8(d, 0x51BF0E)

    # --- round / hole (GAP-COURSE-01, GAP-HOLE-03) ---
    out["round_count_0x51BCE0"] = u8(d, 0x51BCE0)
    out["round_variant_0x51BCE1"] = u8(d, 0x51BCE1)
    out["bce8_0x51BCE8_16"] = hexbytes(d, 0x51BCE8, 0x10)
    out["cell_table_0x513370_4"] = hexbytes(d, 0x513370, 4)
    out["cell_flag_0x513371"] = u8(d, 0x513371)

    # --- progression (GAP-PROG-01/02/03) ---
    out["prog_bits_0x51C030_11"] = hexbytes(d, 0x51C030, 11)
    out["prog_0x51C03B"] = u8(d, 0x51C03B)

    # --- board (GAP-TOUR-01 sibling) ---
    out["board_count_0x51BA42"] = u16(d, 0x51BA42)
    out["board_0x51BA50_0x24"] = hexbytes(d, 0x51BA50, 0x24)

    # --- runtime club record and constants (GAP-SIM-02) ---
    out["club_record_0x68B520_0x6C"] = hexbytes(d, 0x68B520, 0x6C)
    out["club_record_dwords"] = [u32(d, 0x68B520 + 4 * i) for i in range(27)]
    out["consts_0x687B20_0x20"] = hexbytes(d, 0x687B20, 0x20)
    out["consts_0x6BACC0_0x18"] = hexbytes(d, 0x6BACC0, 0x18)
    out["sample_count_0x6BAC24"] = u32(d, 0x6BAC24)
    out["aim_index_0x6CD7B0"] = u32(d, 0x6CD7B0)

    # --- score counters (GAP-SIM-01) ---
    out["stroke_counter_0x5124E2"] = u16(d, 0x5124E2)
    out["stroke_total_0x5124E4"] = u32(d, 0x5124E4)
    out["par_total_0x5124E6"] = u16(d, 0x5124E6)

    # --- pointer-chased objects (GAP-STATE-01/02/03) ---
    ball = u32(d, 0x6D0C48)
    out["ball_ptr_0x6D0C48"] = f"0x{ball:08X}" if ball < len(d) else f"0x{ball:08X} (out of range)"
    round_ptr = u32(d, 0x6CDCD0)
    out["round_ptr_0x6CDCD0"] = f"0x{round_ptr:08X}" if round_ptr < len(d) else f"0x{round_ptr:08X} (out of range)"

    if 0 < ball < len(d) - 0x60:
        out["ball_0x6D0C48_0x60"] = hexbytes(d, ball, 0x60)
        meter = u32(d, ball + 0x44)
        clubobj = u32(d, ball + 0x48)
        out["meter_ptr_ball_0x44"] = f"0x{meter:08X}"
        out["clubobj_ptr_ball_0x48"] = f"0x{clubobj:08X}"
        if clubobj < len(d) - 0x50:
            out["club_index_clubobj_0x41"] = u8(d, clubobj + 0x41)
        if 0 < meter < len(d) - 0x300:
            out["meter_state_0x40"] = u8(d, meter + 0x40)
            out["meter_armed_0x41"] = u8(d, meter + 0x41)
            out["meter_block_flag_0x43"] = u8(d, meter + 0x43)
            out["meter_max_power_0x48"] = f32(d, meter + 0x48)
            out["meter_shottype_0x50"] = u8(d, meter + 0x50)
            out["meter_shottype_0x51"] = u8(d, meter + 0x51)
            out["meter_action_0x68"] = u32(d, meter + 0x68)
            out["meter_flags_0x6C"] = u32(d, meter + 0x6C)
            out["meter_result_0x90"] = u8(d, meter + 0x90)
            out["meter_power_0x94"] = f32(d, meter + 0x94)
            out["meter_putting_0x101"] = u8(d, meter + 0x101)
            out["meter_putt_phase_0x102"] = u8(d, meter + 0x102)
            out["meter_import_0x104_0x18"] = hexbytes(d, meter + 0x104, 0x18)
            out["meter_putt_input_0x114"] = s16(d, meter + 0x114)
            out["meter_0x116"] = u8(d, meter + 0x116)
            out["meter_0x124"] = u32(d, meter + 0x124)
            out["meter_class_0x30"] = f"0x{u32(d, meter + 0x30):08X}"
            out["meter_size_probe_0x13C"] = u32(d, meter + 0x13C)
    return out


def prepare(name: str) -> Path:
    d = OUT / name
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SEED_DIR / "SCUS_974.01", d / "SCUS_974.01")
    for card in ("mc0", "mc1"):
        src, dst = SEED_DIR / card, d / card
        if not dst.exists():
            shutil.copytree(src, dst)
    return d


def run(name: str) -> dict:
    spec = CAPTURES[name]
    d = prepare(name)
    dump, shot = d / "rdram.bin", d / "frame.png"
    env = os.environ.copy()
    env["HOTSHOTS_SKIP_MOVIES"] = "1"
    env["PS2X_GS_HW_SCALE"] = "1"
    env["HOTSHOTS_TRACE_PAD"] = "1"
    env.update(spec.get("env", {}))
    cmd = [sys.executable, str(SMOKE), str(EXE), str(d / "SCUS_974.01"),
           "--log", str(d / "run.log"), "--seconds", str(spec["seconds"]),
           "--cd-image", str(ISO), "--cd-root", str(CD_ROOT), "--game-dir", str(d),
           "--screenshot", str(shot),
           "--screenshot-delay", str(spec["delay"]), "--memory-dump", str(dump)]
    if spec.get("script"):
        cmd += ["--input-script", spec["script"]]
    if spec.get("ticks"):
        cmd += ["--input-ticks", spec["ticks"]]
    print(f"[capture] {name}: delay={spec['delay']}s timeout={spec['seconds']}s", flush=True)
    subprocess.run(cmd, env=env, check=False, stdout=subprocess.DEVNULL,
                   stderr=subprocess.STDOUT)
    return parse(name)


def parse(name: str) -> dict:
    d = OUT / name
    dump = d / "rdram.bin"
    if not dump.is_file():
        return {"capture": name, "error": "no rdram.bin"}
    data = dump.read_bytes()
    result = {"capture": name, "dump_bytes": len(data),
              "input": CAPTURES[name].get("ticks") or CAPTURES[name].get("script")}
    result.update(extract(data))
    (d / "fields.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", action="append", choices=sorted(CAPTURES))
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--parse-only", action="store_true")
    args = ap.parse_args()
    names = args.only or (sorted(CAPTURES) if args.all else [])
    if not names:
        ap.error("pass --all or --only NAME")

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []
    for name in names:
        print(f"\n=== {name} ===", flush=True)
        row = parse(name) if args.parse_only else run(name)
        manifest.append(row)
        print(json.dumps({k: row[k] for k in row if k in (
            "capture", "mode_0x51BC91", "event_index_0x51BACC", "meter_state_0x40",
            "meter_putt_input_0x114", "meter_ptr_ball_0x44", "error")}, indent=2), flush=True)

    path = OUT / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nmanifest: {path}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
