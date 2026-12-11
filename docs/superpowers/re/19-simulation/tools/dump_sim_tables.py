#!/usr/bin/env python3
"""Dump the static Hot Shots Golf Fore! simulation tables from GAME.BIN.

Derived scalars only: no game payload is copied into the repository. The
addresses are GAME-overlay guest addresses; the overlay load address is
0x53CD80 (Full Disassembly/05-symbols-labels/overlay-headers.json).

Outputs (relative to this script):
  derived/button-actions.csv
  derived/physics-constants.csv
  derived/wind-tables.csv
  derived/club-records.csv
"""
import csv
import os
import struct
import sys

BASE = 0x53CD80
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
GAME = os.path.join(
    ROOT, "Full Disassembly", "01-iso-extraction", "ZZBIN", "GAME.BIN"
)
OUT = os.path.join(os.path.dirname(__file__), "..", "derived")

# Raw PS2 pad bits used by the 0x6BAC50 action table.
PAD = {
    0x0000: "(always)",
    0x1000: "Triangle",
    0x4000: "Cross",
    0x8000: "Square",
    0x2000: "Circle",
    0x0010: "Up",
    0x0020: "Right",
    0x0040: "Down",
    0x0080: "Left",
    0x0100: "L2",
    0x0200: "R2",
    0x0400: "L1",
    0x0800: "R1",
}


def read(blob, addr, size):
    off = addr - BASE
    if off < 0 or off + size > len(blob):
        raise ValueError("address outside GAME.BIN: 0x%X" % addr)
    return blob[off:off + size]


def pad_name(mask):
    if mask in PAD:
        return PAD[mask]
    return "0x%04X" % mask


def button_actions(blob):
    rows = []
    # 8 records of {u16 always?; u16 button; s16 action}. FUN_00647180 indexes
    # the record at stride 6 and reads the button mask at +2 and action at +4.
    for i in range(8):
        rec = read(blob, 0x6BAC50 + i * 6, 6)
        first, button, action = struct.unpack("<HHh", rec)
        rows.append(
            dict(
                index=i,
                address="0x%08X" % (0x6BAC50 + i * 6),
                first_mask="0x%04X" % first,
                first_name=pad_name(first),
                button_mask="0x%04X" % button,
                button_name=pad_name(button),
                action_bit="0x%04X" % (action & 0xFFFF),
                raw=rec.hex(),
            )
        )
    return rows


def physics_constants(blob):
    # The table at 0x687A60 has a float every 8 bytes; the zero dwords at
    # +4 are padding/other. Values are the static GAME.BIN data.
    rows = []
    for i in range(16):
        addr = 0x687A60 + i * 8
        value = struct.unpack("<f", read(blob, addr, 4))[0]
        rows.append(
            dict(
                index=i,
                address="0x%08X" % addr,
                value=("%.9g" % value),
                raw="0x" + read(blob, addr, 4).hex(),
            )
        )
    return rows


def wind_tables(blob):
    rows = []
    # FUN_0055AE30 indexes 0x6BCF9F as [course * 0xf + level]; dump a
    # conservative 15x15 window. FUN_0055AE30 also reads the 15x0x12
    # signed-byte bias table at 0x6BCFDF.
    for row in range(15):
        for col in range(15):
            value = read(blob, 0x6BCF9F + row * 15 + col, 1)[0]
            rows.append(
                dict(
                    table="0x6BCF9F",
                    row=row,
                    col=col,
                    address="0x%08X" % (0x6BCF9F + row * 15 + col),
                    value=value,
                    signed=value - 256 if value >= 128 else value,
                )
            )
    for row in range(15):
        for col in range(0x12):
            value = read(blob, 0x6BCFDF + row * 0x12 + col, 1)[0]
            rows.append(
                dict(
                    table="0x6BCFDF",
                    row=row,
                    col=col,
                    address="0x%08X" % (0x6BCFDF + row * 0x12 + col),
                    value=value,
                    signed=value - 256 if value >= 128 else value,
                )
            )
    return rows


def club_records(blob):
    rows = []
    # FUN_0059DF20/FE10 read 27 floats from
    # DAT_0068B520 + (club_byte - 0x87) * 0x6C. The table is zero in the
    # static image; the runtime initializer was not found.
    for i in range(13):
        rec = read(blob, 0x68B520 + i * 0x6C, 0x6C)
        vals = struct.unpack("<27f", rec)
        row = dict(index=i, club_byte="0x%02X" % (0x87 + i), address="0x%08X" % (0x68B520 + i * 0x6C))
        for j, value in enumerate(vals):
            row["f%02d" % j] = "%.9g" % value
        rows.append(row)
    return rows


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    if not os.path.exists(GAME):
        print("missing GAME.BIN: %s" % GAME, file=sys.stderr)
        return 1
    with open(GAME, "rb") as handle:
        blob = handle.read()
    actions = button_actions(blob)
    physics = physics_constants(blob)
    wind = wind_tables(blob)
    clubs = club_records(blob)

    write_csv(
        os.path.join(OUT, "button-actions.csv"),
        actions,
        ["index", "address", "first_mask", "first_name", "button_mask",
         "button_name", "action_bit", "raw"],
    )
    write_csv(
        os.path.join(OUT, "physics-constants.csv"),
        physics,
        ["index", "address", "value", "raw"],
    )
    write_csv(
        os.path.join(OUT, "wind-tables.csv"),
        wind,
        ["table", "row", "col", "address", "value", "signed"],
    )
    write_csv(
        os.path.join(OUT, "club-records.csv"),
        clubs,
        ["index", "club_byte", "address"] + ["f%02d" % i for i in range(27)],
    )
    print("button-actions=%d" % len(actions))
    print("physics-constants=%d" % len(physics))
    print("wind-table-entries=%d" % len(wind))
    print("club-records=%d" % len(clubs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
