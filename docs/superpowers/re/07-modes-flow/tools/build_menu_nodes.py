#!/usr/bin/env python3
"""Write menu-nodes.csv from the static transition table in FUN_0053F7E0.

Every transition row is grounded in the decompiled function. Screen names in
parentheses come from the matching XB archive/material file names and are
marked Inferred; archive existence is Confirmed by the SYSTEM.BIN manifest.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "menu-nodes.csv")
F = "FUN_0053f7e0_0053F7E0.c"
M1 = "MENU/M_MENU1/"
M2 = "MENU/M_MENU2/"
ROOT = "MENU2/MAINMENU.XB + MENU2/MAINMEN2.XB"

# state, event, item_code, bc90, next_state, next_sub, effect,
# screen_asset, screen_name, name_confidence, transition_confidence, source
rows = [
    ("S0", "default/any", "", "", "3", "0", "fallback to root state",
     M2 + "MENU00.XB", "Title (MENU00/title_01)", "Inferred (asset name)", "Confirmed", F + " default"),
    ("S1", "1", "", "", "2", "0", "",
     M2 + "MENU00.XB", "Title / press-start", "Inferred", "Confirmed", F + " case 1"),
    ("S1", "other", "", "", "", "", "bc78=1; func_002b7710(2); state not advanced",
     M2 + "MENU00.XB", "Title / attract loop", "Inferred", "Confirmed", F + " case 1 else"),

    ("S2", "-1", "", "", "GAME (conditional)", "", "if baa6!=0: bc78=1; clear 0x51bc90 (0x1b4); bc92=3; bc80=1; else baa6=(baa6+4)%3; func_002b7710(0)",
     M2 + "MENU02.XB", "Data / load-save / memory card", "Inferred (MENU02 assets: load_01, load_02, makedata, title_load, title_save)", "Confirmed", F + " case 2"),
    ("S2", "2", "", "", "0xF", "0x43", "",
     M2 + "MENU02.XB", "Data / load-save / memory card", "Inferred", "Confirmed", F + " case 2"),
    ("S2", "1", "", "", "0xF", "3", "",
     M2 + "MENU02.XB", "Data / load-save / memory card", "Inferred", "Confirmed", F + " case 2"),
    ("S2", "other", "", "", "0xF", "2", "",
     M2 + "MENU02.XB", "Data / load-save / memory card", "Inferred", "Confirmed", F + " case 2"),

    ("S3", "select", "0x10", "0", "9", "0", "bc90=0",
     ROOT, "Top Menu; 1P-family code 0x10", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x11", "2", "0xB", "0", "bc90=2",
     ROOT, "Top Menu; 1P-family code 0x11", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x12", "3", "9", "0", "bc90=3",
     ROOT, "Top Menu; 1P-family code 0x12", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x13", "4", "9", "0", "bc90=4",
     ROOT, "Top Menu; 1P-family code 0x13", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x14", "7", "4", "0", "bc90=7",
     ROOT, "Top Menu; 1P-family code 0x14", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x20", "8", "7", "", "bc90=8",
     ROOT, "Top Menu; 4P-family code 0x20", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x21", "9", "7", "", "bc90=9",
     ROOT, "Top Menu; 4P-family code 0x21", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x22", "10", "7", "", "bc90=10",
     ROOT, "Top Menu; 4P-family code 0x22", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "0x30", "", "0xC", "", "direct GAME-launch path",
     M1 + "MENU0C.XB", "Round (MENU0C/title_round)", "Inferred (asset name)", "Confirmed", F + " case 3"),
    ("S3", "select", "0x31", "", "0xD", "0", "then S0xD -> S0x11",
     M1 + "MENU11.XB", "Option (MENU11/title_option)", "Inferred (asset name)", "Confirmed", F + " case 3"),
    ("S3", "select", "0x32", "", "0xE", "0", "S0xE immediately returns to S3",
     ROOT, "Guide-like loop-back (top_guide)", "Inferred", "Confirmed", F + " case 3"),
    ("S3", "select", "3", "", "6", "0", "character-select branch",
     M1 + "MENU06.XB", "Character Select (MENU06/chara_chipset)", "Inferred (asset name)", "Confirmed", F + " case 3"),
    ("S3", "select", "4", "", "5", "0", "player-select branch",
     M1 + "MENU05.XB", "Player Select (MENU05/playerselect)", "Inferred (asset name)", "Confirmed", F + " case 3"),
    ("S3", "other", "", "", "2", "0", "back to data/title screen",
     M2 + "MENU02.XB", "Data / load-save", "Inferred", "Confirmed", F + " case 3 else"),

    ("S4", "default/any", "", "", "3", "0", "no explicit FUN_0053F7E0 case; return-to-root default. FUN_0053D930 also has no case 4 and uses its generic 0x1e0-byte object",
     "", "generic/default screen object (target of code 0x14)", "Inferred", "Confirmed", F + " default; FUN_0053d930 default"),
    ("S0A", "default/any", "", "", "3", "0", "no explicit FUN_0053F7E0 case; return-to-root default. FUN_0053D930 also has no case 0xA and uses its generic 0x1e0-byte object",
     "", "generic/default screen object (no writer found)", "Inferred", "Confirmed", F + " default; FUN_0053d930 default"),

    ("S5", "2", "", "", "MENU", "", "bc80=0; bc78=7 (return to MENU/title)",
     M1 + "MENU05.XB", "Player Select (MENU05)", "Inferred (asset name)", "Confirmed", F + " case 5"),
    ("S5", "1", "", "", "0xF", "0x10", "",
     M1 + "MENU05.XB", "Player Select", "Inferred", "Confirmed", F + " case 5"),
    ("S5", "0", "", "", "0xF", "0x11", "",
     M1 + "MENU05.XB", "Player Select", "Inferred", "Confirmed", F + " case 5"),
    ("S5", "other", "", "", "3", "4", "",
     M1 + "MENU05.XB", "Player Select; back to root item 4", "Inferred", "Confirmed", F + " case 5"),

    ("S6", "any", "", "", "3", "3", "always returns to root item 3",
     M1 + "MENU06.XB", "Character Select (MENU06)", "Inferred (asset name)", "Confirmed", F + " case 6"),

    ("S7", "0", "", "", "9", "0", "leave 4P setup into setup list",
     "", "4P-family setup", "Inferred", "Confirmed", F + " case 7"),
    ("S7", "other", "", "", "3", "0x22", "bc90 in {0xb,0xc,10}",
     "", "back to root, 0x22", "Inferred", "Confirmed", F + " case 7"),
    ("S7", "other", "", "", "3", "0x21", "bc90 == 9",
     "", "back to root, 0x21", "Inferred", "Confirmed", F + " case 7"),
    ("S7", "other", "", "", "3", "0x20", "other bc90",
     "", "back to root, 0x20", "Inferred", "Confirmed", F + " case 7"),

    ("S8", "-1/nonzero", "", "", "4", "1", "bc90 == 7",
     "", "setup step 8 (bc90=7)", "Inferred", "Confirmed", F + " case 8"),
    ("S8", "-1/nonzero", "", "", "9", "1", "bc90 != 7",
     "", "setup step 8", "Inferred", "Confirmed", F + " case 8"),
    ("S8", "0", "", "", "10", "0", "",
     "", "setup step 8 -> confirm", "Inferred", "Confirmed", F + " case 8"),

    ("S9", "-1/nonzero", "", "", "3", "0x10", "bc90 0 or 1",
     "", "setup list -> root 0x10", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "-1/nonzero", "", "", "0xB", "0xFFFFFFFF", "bc90 == 2",
     "", "setup list -> S0xB", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "-1/nonzero", "", "", "3", "0x12", "bc90 == 3",
     "", "setup list -> root 0x12", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "-1/nonzero", "", "", "3", "0x13", "bc90 4,5,6",
     "", "setup list -> root 0x13", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "-1/nonzero", "", "", "3", "0x14", "bc90 == 7",
     "", "setup list -> root 0x14", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "-1/nonzero", "", "", "7", "0", "bc90 >= 8",
     "", "setup list -> 4P setup", "Inferred", "Confirmed", F + " case 9"),
    ("S9", "0", "", "", "8", "0", "",
     "", "setup list -> step 8", "Inferred", "Confirmed", F + " case 9"),

    ("S10", "-1", "", "", "8", "", "",
     "", "confirm -> step 8", "Inferred", "Confirmed", F + " case 10"),
    ("S10", "other", "", "", "0x11", "0", "",
     "", "confirm -> options/launch", "Inferred", "Confirmed", F + " case 10"),

    ("S0B", "0", "", "", "9", "0", "",
     "", "detail -> setup list", "Inferred", "Confirmed", F + " case 0xb"),
    ("S0B", "other", "", "", "3", "0x11", "",
     "", "detail -> root item 0x11", "Inferred", "Confirmed", F + " case 0xb"),

    ("S0C", "1", "", "", "GAME", "", "bc80=1; bc78=6 (direct round launch)",
     M1 + "MENU0C.XB", "Round (MENU0C)", "Inferred (asset name)", "Confirmed", F + " case 0xc"),
    ("S0C", "other", "", "", "3", "0x30", "",
     M1 + "MENU0C.XB", "Round (MENU0C); back to root", "Inferred", "Confirmed", F + " case 0xc"),
    ("S0D", "1", "", "", "0x11", "1", "",
     "", "Option entry -> S0x11", "Inferred", "Confirmed", F + " case 0xd"),
    ("S0D", "other", "", "", "3", "0x31", "",
     "", "Option entry -> root", "Inferred", "Confirmed", F + " case 0xd"),
    ("S0E", "any", "", "", "3", "0x32", "loop-back item",
     "", "Guide-like loop-back", "Inferred", "Confirmed", F + " case 0xe"),

    ("S0F", "0x41", "", "", "0x13", "0", "",
     M1 + "MENU13.XB", "submenu -> VTR/gallery", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "0x31 or 0x30", "", "", "3", "0", "",
     "", "submenu -> root", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "0x21", "", "", "5", "0xB", "",
     M1 + "MENU05.XB", "submenu -> player select", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "0x20", "", "", "5", "10", "",
     M1 + "MENU05.XB", "submenu -> player select", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "0x11/0x10/1", "", "", "3", "0", "",
     "", "submenu -> root", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "0", "", "", "0x10", "0", "",
     "", "submenu -> confirm", "Inferred", "Confirmed", F + " case 0xf"),
    ("S0F", "other", "", "", "2", "0", "",
     M2 + "MENU02.XB", "submenu -> data screen", "Inferred", "Confirmed", F + " case 0xf"),

    ("S10", "1", "", "", "0xF", "0x22", "",
     "", "confirm -> submenu", "Inferred", "Confirmed", F + " case 0x10"),
    ("S10", "other", "", "", "0xF", "2", "",
     "", "confirm -> submenu", "Inferred", "Confirmed", F + " case 0x10"),

    ("S11", "1", "", "", "GAME", "", "bc80=1; bc78=5",
     M1 + "MENU11.XB", "Options (MENU11)", "Inferred (asset name)", "Confirmed", F + " case 0x11"),
    ("S11", "0", "", "", "GAME", "", "bc90<0xd: func_002e1bd0; bc78=4; bc80=1; func_0029e820; else bc78=10; bc80=1; func_0029e820(0)",
     M1 + "MENU11.XB", "Options -> default launch", "Inferred", "Confirmed", F + " case 0x11"),

    ("S12", "entry via bc78=4", "", "", "0x12", "0", "FUN_0053CFF0 maps return code 4 to state 0x12; FUN_0053F7E0 state 0x11 writes bc78=4 for bc90<0xd",
     M1 + "MENU12.XB", "Status entry edge", "Inferred (asset name)", "Confirmed", "FUN_0053cff0 case 4; FUN_0053f7e0 case 0x11"),
    ("S12", "2", "", "", "3", "0", "",
     M1 + "MENU12.XB", "Status (MENU12)", "Inferred (asset name)", "Confirmed", F + " case 0x12"),
    ("S12", "1", "", "", "0xF", "4", "bc80=0; bc78=8; FUN_0053CFF0 case 8 then enters S0F/4",
     M1 + "MENU12.XB", "Status (MENU12)", "Inferred", "Confirmed", F + " case 0x12; FUN_0053cff0 case 8"),
    ("S12", "other", "", "", "0xF", "4", "",
     M1 + "MENU12.XB", "Status (MENU12)", "Inferred", "Confirmed", F + " case 0x12"),
    ("S13", "entry via bc78=10", "", "", "0x13", "0", "FUN_0053CFF0 maps return code 10 to state 0x13",
     M1 + "MENU13.XB", "VTR entry edge", "Inferred (asset name)", "Confirmed", "FUN_0053cff0 case 10; FUN_0053f7e0 case 0x11"),
    ("S13", "1", "", "", "", "", "func_002a8440(uRam00513d10,0); func_0023b7b0(); func_0022d650()",
     M1 + "MENU13.XB", "VTR / movie gallery (MENU13)", "Inferred (asset name)", "Confirmed", F + " case 0x13"),
    ("S13", "0", "", "", "0x11", "0", "",
     M1 + "MENU13.XB", "VTR -> options", "Inferred", "Confirmed", F + " case 0x13"),
    ("S13", "-1", "", "", "0xF", "0x43", "",
     M1 + "MENU13.XB", "VTR -> submenu", "Inferred", "Confirmed", F + " case 0x13"),

    ("EXT", "n/a", "", "", "?", "", "archive exists; entry edge not found in FUN_0053f7e0",
     M1 + "MENU14.XB", "Shop (MENU14: ShopMenu, ShopGirl)", "Confirmed asset / unresolved entry", "Unresolved", "SYSTEM.BIN archive manifest; MENU14 entries"),
    ("EXT", "n/a", "", "", "?", "", "archive exists; entry edge not found in FUN_0053f7e0",
     M1 + "MENU19.XB", "Items/inventory (MENU19: item_01..09, title_item)", "Confirmed asset / unresolved entry", "Unresolved", "SYSTEM.BIN archive manifest; MENU19 entries"),
    ("EXT", "n/a", "", "", "?", "", "archive exists; entry edge not found in FUN_0053f7e0",
     M1 + "MENU21.XB", "VS Select (MENU21: VSChip*)", "Confirmed asset / unresolved entry", "Unresolved", "SYSTEM.BIN archive manifest; MENU21 entries"),
    ("S0F", "entry via bc78=8", "", "", "0xF", "4", "FUN_0053CFF0 maps return code 8 to state 0xF/4",
     M2 + "MENU02.XB", "Data/profile screen entry edge", "Inferred (asset name)", "Confirmed", "FUN_0053cff0 case 8; FUN_0053f7e0 case 0x12"),
]

net = [
    ("NETLOGIN", "NETLOGIN.XB", "DNAS/network login"),
    ("NETLOGI2", "NETLOGI2.XB", "network login secondary"),
    ("NETMAIN", "NETMAIN.XB", "network main menu"),
    ("NETLOBBY", "NETLOBBY.XB", "network lobby"),
    ("NETROOM", "NETROOM.XB", "network room"),
    ("NETCHAR", "NETCHAR.XB", "network character select"),
    ("NETGAME", "NETGAME.XB", "network game setup"),
    ("NETSWIN", "NETSWIN.XB", "network results"),
]
for nid, fname, label in net:
    rows.append(("NET", "n/a", "", "", "?", "", "catalogue only; ONMN/network overlay owns entry",
                 "MENU3/" + fname, label, "Confirmed asset / unresolved entry", "Unresolved",
                 "MENU3/" + fname))

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["state", "event", "item_code", "bc90", "next_state", "next_sub",
                "effect", "screen_asset", "screen_name", "name_confidence",
                "transition_confidence", "source"])
    w.writerows(rows)

# state, alloc_size, vtable, case, screen candidate, archive candidate, confidence
objects = [
    ("0", "0x1e0", "0x1f8170", "default", "boot/default object", "", "Confirmed generic object"),
    ("1", "0x60", "0x1f41a0", "1", "Title / press-start", "MENU/M_MENU2/MENU00.XB", "Inferred"),
    ("2", "0x80", "0x1f42c0", "2", "Data / load-save", "MENU/M_MENU2/MENU02.XB", "Inferred"),
    ("3", "0x180", "0x1f77a0", "3", "Top Menu", "MENU2/MAINMENU.XB", "Inferred"),
    ("4", "0x1e0", "0x1f8170", "default", "generic/default object", "", "Confirmed generic object"),
    ("5", "0x1e0", "0x1f8170", "5", "Player Select", "MENU/M_MENU1/MENU05.XB", "Inferred"),
    ("6", "0xc30", "external 0x5a3830", "6", "Character Select", "MENU/M_MENU1/MENU06.XB", "Inferred"),
    ("7", "0x170", "0x1f81d0", "7", "4P setup", "", "Confirmed object"),
    ("8", "0x3d0", "0x1f7800", "8", "setup step", "", "Confirmed object"),
    ("9", "0x280", "0x1f7860", "9", "1P setup list", "", "Confirmed object"),
    ("0xA", "0x1e0", "0x1f8170", "default", "generic/default object", "", "Confirmed generic object"),
    ("0xB", "0x3e0", "0x1f76e0", "0xb", "VS/opponent setup", "", "Confirmed object"),
    ("0xC", "0x52b0", "0x1f8730", "0xc", "Round", "MENU/M_MENU1/MENU0C.XB", "Inferred"),
    ("0xD", "0x450", "0x1f8790", "0xd", "Options entry", "MENU/M_MENU1/MENU11.XB", "Inferred"),
    ("0xE", "0x6d0", "0x1f7920", "0xe", "Guide-like loop-back", "", "Inferred"),
    ("0xF", "0x1fcf0", "0x1f4260", "0xf", "Data/profile and save block", "", "Confirmed object; screen archive Unresolved"),
    ("0x10", "0x70", "0x1f4080", "0x10", "confirm dialog", "", "Inferred"),
    ("0x11", "0x60", "0x1f4380", "0x11", "Options", "MENU/M_MENU1/MENU11.XB", "Inferred"),
    ("0x12", "0x80", "0x1f78c0", "0x12", "Status", "MENU/M_MENU1/MENU12.XB", "Inferred"),
    ("0x13", "0x70", "0x1f8a30", "0x13", "VTR / movie gallery", "MENU/M_MENU1/MENU13.XB", "Inferred"),
]
obj_out = os.path.join(os.path.dirname(HERE), "screen-objects.csv")
with open(obj_out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["state", "alloc_size", "vtable_or_ctor", "switch_case",
                "screen_candidate", "archive_candidate", "confidence"])
    for state, size, vtable, case, screen, archive, conf in objects:
        w.writerow([state, size, vtable, case, screen, archive, conf])

print(f"wrote {OUT}: {len(rows)} rows")
print(f"wrote {obj_out}: {len(objects)} rows")
