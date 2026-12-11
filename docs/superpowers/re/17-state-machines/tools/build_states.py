#!/usr/bin/env python3
"""Build the GAME gameplay state-machine inventory.

Every row is derived from the saved Ghidra decompilation in
``Full Disassembly/04-overlays/GAME/decompiled-all``. No game execution,
replay or screenshot is used.

Run from anywhere:
    py -3 docs/superpowers/re/17-state-machines/tools/build_states.py
"""

from __future__ import annotations

import csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "states.csv"

FIELDS = [
    "machine",
    "object",
    "field",
    "value",
    "meaning",
    "transition",
    "evidence",
    "confidence",
]

ROWS: list[dict[str, str]] = []


def add(
    machine: str,
    obj: str,
    field: str,
    value: str,
    meaning: str,
    transition: str,
    evidence: str,
    confidence: str,
) -> None:
    ROWS.append(
        {
            "machine": machine,
            "object": obj,
            "field": field,
            "value": value,
            "meaning": meaning,
            "transition": transition,
            "evidence": evidence,
            "confidence": confidence,
        }
    )


# ---------------------------------------------------------------------------
# Round/hole controller: FUN_00565890, state at round_object + 0x1D0.
# ---------------------------------------------------------------------------
R = "round/hole controller FUN_00565890"
O = "round object"
add(R, O, "+0x1D0", "0", "setup: clears uRam006cdf70, calls FUN_0064e6a0, clears the ball camera lock", "0 -> 1", "FUN_00565890:225-233", "Confirmed")
add(R, O, "+0x1D0", "1", "checks participant +0x7F8 and advances", "1 -> 2", "FUN_00565890:234-239", "Confirmed")
add(R, O, "+0x1D0", "2", "calls FUN_0055fc40; if ball data +0x28 != 1, advances", "2 -> 3", "FUN_00565890:240-248", "Confirmed")
add(R, O, "+0x1D0", "3", "calls FUN_0055fc40; ball data +0x28 == 4 or FUN_00552ee0 != 0 opens the transition branch", "3 -> 4", "FUN_00565890:249-457", "Confirmed")
add(R, O, "+0x1D0", "4", "candidate shot setup/address; switch FUN_00596010: 1-3 -> phase 1 at 498, 4 -> phase 1 with param3=1 at 501, 5 -> phase 0 at 505", "4 -> 5", "FUN_00565890:458-510, 498/501/505", "Inferred")
add(R, O, "+0x1D0", "5", "post-shot/hole-result branch with mode and player checks; exact screen label unresolved", "5 -> 6", "FUN_00565890:899-1009", "Inferred")
add(R, O, "+0x1D0", "6", "transition/confirm branch; the state counter is incremented or decremented", "6 -> 7", "FUN_00565890:1010-1022", "Inferred")
add(R, O, "+0x1D0", "7", "transition/next branch; switch FUN_00596010: 1-3 -> phase 1, 4 -> phase 1 with param3=1, 5 -> phase 0", "7 -> 8", "FUN_00565890:1023-1112", "Confirmed")
add(R, O, "+0x1D0", "8", "candidate hole-transition reset: sets +0x1D0=8, clears uRam006cd976/uRam006cd974, calls FUN_00557d90", "8 -> 9", "FUN_00565890:57-65, 1113-1114", "Inferred")
add(R, O, "+0x1D0", "9", "next-hole setup: checks bRam006cd608 against cRam0051bc93 and loops players", "9 -> 10", "FUN_00565890:66-170, 1115-1116", "Inferred")
add(R, O, "+0x1D0", "0xA", "round/scorecard transition: calls FUN_0058ea40 and checks mode/player", "0xA -> 0xB", "FUN_00565890:1117-1166", "Inferred")
add(R, O, "+0x1D0", "0xB", "round-end/return path; state counter increments", "0xB -> 0xC", "FUN_00565890:1167-1205", "Inferred")
add(R, O, "+0x1D0", "0xC", "final/default path", "0xC -> end", "FUN_00565890:1206-1228", "Inferred")

# ---------------------------------------------------------------------------
# Setup/intro controller: FUN_00560010, same +0x1D0 counter.
# ---------------------------------------------------------------------------
S = "round/setup controller FUN_00560010"
add(S, O, "+0x1D0", "0", "round start/init: zeroes the 0x240 vector, calls FUN_0055bb50 and FUN_00597e10, advances", "0 -> 1", "FUN_00560010:44-70", "Confirmed")
add(S, O, "+0x1D0", "1", "per-frame setup: resets camera/ball flags, calls FUN_0058f650/FUN_005870b0; advances when iRam006cd7b4 != 0", "1 -> 2", "FUN_00560010:72-130", "Confirmed")
add(S, O, "+0x1D0", "2", "live turn: waits the turn timer and round conditions; if cRam006cda44 == 0, calls phase 1", "2 -> 2 or 2 -> 3", "FUN_00560010:132-267", "Confirmed")
add(S, O, "+0x1D0", "3", "wait state: if the 3,0 widget query is non-zero, calls phase 1", "3 -> 2", "FUN_00560010:27-40", "Confirmed")

# ---------------------------------------------------------------------------
# Per-stroke phase: FUN_0055DF50 writes round_object + 0x1CD.
# ---------------------------------------------------------------------------
P = "per-stroke phase FUN_0055DF50"
add(P, O, "+0x1CD", "0", "reset/idle; several init and exit paths pass 0", "0 -> 1", "FUN_0055DF50:88; FUN_00559FA0:410; FUN_0055B9A0:22; FUN_0055E2C0:53/64/119; FUN_00560010:227; FUN_00565890:505/655/703/732/1101", "Confirmed")
add(P, O, "+0x1CD", "1", "in progress / address (label inferred); set when a turn starts and while the stroke is live", "1 -> 2", "FUN_0055DF50:88; FUN_00560010:39/178/190/221/268/271; FUN_0055E2C0:123; FUN_00560C70:913/1071/1140; FUN_00565890:498/501/1094/1097/1251", "Inferred")
add(P, O, "+0x1CD", "2", "ball in flight/landing (label inferred); set at the end of the live frame and on the landing handoff", "2 -> 3", "FUN_0055DF50:88; FUN_00560C70:1630; FUN_00568EC0:36", "Inferred")
add(P, O, "+0x1CD", "3", "result/score (label inferred); set when the shot-completion check returns non-zero or the result camera is entered", "3 -> 0/1", "FUN_0055DF50:88; FUN_00560C70:252/1144/1192; FUN_00564C10:442", "Inferred")

# ---------------------------------------------------------------------------
# Swing meter: FUN_00647180, state at shot_object + 0x40.
# ---------------------------------------------------------------------------
M = "swing meter FUN_00647180"
SO = "shot object (ball object + 0x44)"
add(M, SO, "+0x40", "0", "reset: clears the +0x64..+0x140 work area; if not suppressed, calls FUN_00647060 to choose +0x50/+0x51; falls through to state 1", "0 -> 1", "FUN_00647180:640-652", "Confirmed")
add(M, SO, "+0x40", "1", "prepare: state=2, +0x90=0, +0x129=0, seeds RNG byte +0x100, +0x130=0", "1 -> 2", "FUN_00647180:653-661", "Confirmed")
add(M, SO, "+0x40", "2", "armed/wait for gate: +0x41 active, +0x43 clear, nested +0x2E4->+0x44 clear, FUN_0015C0B0==0, 0x6D0B60+0xD0==0; putting +0x101 sets +0x102=1; +0x128/putting waits for +0x129 release latch, 0x29E000&0x20 and 0x29E080(0,5)>0xF; then +0x90=1, state=3, +0xEC=2, +0x130=1..4", "2 -> 3", "FUN_00647180:662-690", "Confirmed")
add(M, SO, "+0x40", "3", "power fill: +0x94 rises toward +0x48; club 0xD (PT) takes the +0xEC countdown path; when full, state=4", "3 -> 4", "FUN_00647180:691-717; 0x6BAAC0 table", "Confirmed")
add(M, SO, "+0x40", "4", "immediate pre-impact step; state=5", "4 -> 5", "FUN_00647180:718-722", "Confirmed")
add(M, SO, "+0x40", "5", "downswing: +0x94 decreases by 1 per update; if +0x74==0 and +0x94<=0, state=1 and putting +0x101/+0x102 clear; if +0x94 <= -DAT_006bab20, +0x70=4, +0x78/-+0x80 set, +0x68=0, state=6", "5 -> 1 or 5 -> 6", "FUN_00647180:723-739", "Confirmed")
add(M, SO, "+0x40", "6", "impact/accuracy sampling: samples 0x29E080(0,5)/255 into +0xC0[+0xA8] (0x3E99999A = 0.3 fixed for putting); after DAT_006bac24 samples computes min/max/avg; sets +0x68 bits 0x80/0x100; after +3 more samples, state=7", "6 -> 7", "FUN_00647180:740-815", "Confirmed")
add(M, SO, "+0x40", "7", "finalize: +0x124++, +0x101=0, +0x102=0, +0x90=2, state=8", "7 -> 8", "FUN_00647180:816-822", "Confirmed")
add(M, SO, "+0x40", "8", "result/cleanup: if +0x70==4, writes participant +0x50=1; +0xBC++ when state>5", "8 -> 8 (or external reset)", "FUN_00647180:823-830", "Confirmed")

# ---------------------------------------------------------------------------
# Shot result byte + 0x90.
# ---------------------------------------------------------------------------
Q = "shot result byte"
add(Q, SO, "+0x90", "0", "ready/not swinging; state 1 and FUN_0064D620 reset it to 0", "0 -> 1", "FUN_00647180:655; FUN_0064D620", "Confirmed")
add(Q, SO, "+0x90", "1", "swing started; written when the state-2 gate succeeds", "1 -> 2", "FUN_00647180:678", "Confirmed")
add(Q, SO, "+0x90", "2", "result/finished; written by state 7", "2 -> 0 next arm", "FUN_00647180:817; FUN_0064D690 reads it", "Confirmed")

# ---------------------------------------------------------------------------
# Putting flag and substate.
# ---------------------------------------------------------------------------
T = "putting branch"
add(T, SO, "+0x101", "0", "not putting: full-swing path; state machine samples the analog channel and the button table", "0 -> 1 when putting starts", "FUN_0064D7F0; FUN_00647180:332/350/390/409/426/548/616/727/817", "Confirmed")
add(T, SO, "+0x101", "1", "putting: state 2 sets +0x102=1 and takes the putting gate/impact path; state 7 clears it", "1 -> 0 on finalize", "FUN_00647180:666-668, 727-729, 817", "Confirmed")
add(T, SO, "+0x102", "0", "putting idle; state 2 promotes it to 1", "0 -> 1", "FUN_00647180:666-668", "Confirmed")
add(T, SO, "+0x102", "1", "putting ready/power; when +0x10C <= computed power, it becomes 2", "1 -> 2", "FUN_00647180:332-340", "Confirmed")
add(T, SO, "+0x102", "2", "putting impact; when |+0x110 - -+0x94/DAT_006bab20| <= half a step, it becomes 3", "2 -> 3", "FUN_00647180:407-417", "Confirmed")
add(T, SO, "+0x102", "3", "putting result; the state-5 downswing path has passed its impact check", "3 -> 0/clear", "FUN_00647180:407-417, 727-729", "Inferred")
add(T, SO, "+0x114", "short", "16-bit value copied into +0x68 at the putting impact. Written by the GAME helper at 0x64D790 (`sh $v1,0x114($a0)`) from the signed 16-bit at shot-record +0x10; SYSTEM FUN_002f8390 calls that helper with the ball object and a record, and the helper dereferences ball+0x44 to reach this object. State 0 still clears +0x64..+0x140, so the value is imported per shot, not accumulated.", "written from record+0x10 before impact; read at impact", "FUN_00647180:390-391, 616; GAME 0x64D790; SYSTEM FUN_002f8390; trace-meter-0x114-report.txt", "Confirmed")
add(T, SO, "+0x110", "short", "putt target magnitude used by the +0x102==2 impact test; label inferred", "compared at impact", "FUN_00647180:410-416", "Inferred")
add(T, SO, "+0x10C", "float", "putt power threshold compared with the computed power at +0x102==1; label inferred", "compared at ready->impact", "FUN_00647180:332-339", "Inferred")
add(T, SO, "+0x112", "short", "trajectory event interval; on the FUN_0059DF20/FE10 object it is copied from club-record +0x28 and tested modulo +0x108. It is not the shot object's putt field.", "written by FUN_0059FE10", "FUN_0059FE10:222-231; FUN_0059E2A0:548", "Inferred")

# ---------------------------------------------------------------------------
# Putt calculators and their separate object.
# ---------------------------------------------------------------------------
U = "trajectory calculator FUN_0059DF20/FUN_0059FE10"
PO = "trajectory object (separate +0x40 club index)"
add(U, PO, "+0x40", "0x87..0x93", "club-type index used to select a 0x6C-byte record at DAT_0068b520; this is NOT the swing meter state", "indexes the trajectory profile table", "FUN_0059DF20:17-27; FUN_0059FE10:66-70", "Confirmed")
add(U, PO, "+0x114", "short", "active trajectory-segment frame total: FUN_0059DF20 copies club-record +0x0E; FUN_0059FE10 uses club-record +0x30 for later segments. +0x116 is the frames-remaining counter, so this is a frame count, not the shot object's putt strength.", "written by FUN_0059DF20:80-87 and FUN_0059FE10:231-239; consumed as denominator at FUN_0059E2A0:558-579", "FUN_0059DF20:80-87; FUN_0059FE10:231-239; FUN_0059E2A0:558-579", "Confirmed")
add(U, PO, "+0x116", "short", "frames remaining in the active trajectory segment; decremented each update and divided by +0x114", "copied from +0x114 and decremented", "FUN_0059DF20:87; FUN_0059FE10:326/356; FUN_0059E2A0:558-579", "Confirmed")
add(U, PO, "+0x250", "byte", "gimme/in-range flag: set to 1 with +0x10D=0 when the distance to the hole is below the table radius", "set when close to hole", "FUN_0059DF20:69-74", "Inferred")
add(U, PO, "+0x120..+0x128", "vec4", "putt aim direction vector written by FUN_0059FE10", "written during aim update", "FUN_0059FE10:591-593; normalized at 241-243", "Confirmed")
add(U, PO, "+0x130..+0x13c", "vec4", "putt aim point/target vector written by FUN_0059FE10", "written during aim update", "FUN_0059FE10:480-483", "Confirmed")
add(U, PO, "+0x164/+0x168", "float", "derived aim angles; exact units unresolved", "written during aim update", "FUN_0059FE10:550/556, 618/624", "Inferred")
add(U, PO, "+0x110", "short", "putt target magnitude/segment count used by the impact test", "written during aim update", "FUN_0059FE10:574-579; read at 410-416", "Inferred")

# ---------------------------------------------------------------------------
# Aim/club cycling before the swing gate.
# ---------------------------------------------------------------------------
A = "aim/club selection"
AO = "ball object + 0x48"
add(A, AO, "+0x41", "byte", "club index 0..0xD (1W..PT), confirmed by the 0x6BAAC0 HUD table; FUN_0064D800 writes it and FUN_00582cf0 updates distance. The allowed-value arrays 0x6BAC80/0x6BACA0 gate the aim cycle.", "changed by aim inputs; read by FUN_0064D6A0/FUN_006493D0", "FUN_00647180:183-264; FUN_006493D0:75-78; GAME 0x6BAAC0", "Confirmed")
add("aim inputs", "input", "0x29E230(0,2)/(0,3)", "negative/alternate-table select", "axis/button pair that selects the aim/club table; negative values enter the alternate table", "read before the gate", "FUN_00647180:185-200", "Inferred")
add("aim inputs", "input", "0x29EC70(0,3)/(0,2)", "edge-triggered up/down", "adjusts uVar30 and then calls FUN_0064D800/FUN_00582cf0", "read before the gate", "FUN_00647180:212-260", "Confirmed")
add("aim inputs", "input", "0x29E230(0,7)", "non-zero", "club/aim selection gate used when bVar4 is set and the shot result byte +0x90 is zero", "read before the gate", "FUN_00647180:98-180", "Inferred")

# ---------------------------------------------------------------------------
# Camera/aim byte and shot-type selectors.
# ---------------------------------------------------------------------------
C = "club index FUN_0064D820 (not camera)"
BO = "ball object + 0x48"
add(C, BO, "+0x41", "0xD", "PT (putter): confirmed by 0x6BAAC0; FUN_0064D6A0 selects shot type +0x51 instead of +0x50", "read by the swing and aim paths", "FUN_0064D820; FUN_0064D6A0; FUN_006493D0:75-78; GAME 0x6BAAC0", "Confirmed")
add(C, BO, "+0x41", "0..0xC", "club index 1W..SW from the 0x6BAAC0 table; these are clubs, not camera states", "written by FUN_0064D800", "FUN_0064D820; FUN_0064D800; GAME 0x6BAAC0", "Confirmed")
add("shot-type selector", SO, "+0x50", "0", "distance >= 54.864 m: first shot-type bucket", "chosen by FUN_00647060 / inline selector", "FUN_00647060:4-14; FUN_00647180:98-180", "Confirmed")
add("shot-type selector", SO, "+0x50", "3", "27.432 <= distance < 54.864 m", "chosen by FUN_00647060 / inline selector", "FUN_00647060:4-14", "Confirmed")
add("shot-type selector", SO, "+0x50", "4", "13.716 <= distance < 27.432 m, or FUN_005861e0 < 0", "chosen by FUN_00647060 / inline selector", "FUN_00647060:4-14", "Confirmed")
add("shot-type selector", SO, "+0x50", "5", "distance < 13.716 m", "chosen by FUN_00647060 / inline selector", "FUN_00647060:4-14", "Confirmed")
add("shot-type selector", SO, "+0x51", "0", "distance >= 21.336 m: second shot-type bucket", "chosen by FUN_00647060", "FUN_00647060:16-27", "Confirmed")
add("shot-type selector", SO, "+0x51", "3", "12.192 <= distance < 21.336 m", "chosen by FUN_00647060", "FUN_00647060:16-27", "Confirmed")
add("shot-type selector", SO, "+0x51", "4", "distance < 12.192 m", "chosen by FUN_00647060", "FUN_00647060:16-27", "Confirmed")

# ---------------------------------------------------------------------------
# Shot flags / values.
# ---------------------------------------------------------------------------
F = "swing flags and values"
add(F, SO, "+0x6C", "bit 0x1", "set when the captured power is at or below the target; exact shot-quality label unresolved", "written after gate release", "FUN_00647180:357-383", "Inferred")
add(F, SO, "+0x6C", "bit 0x2", "set when power equals the target exactly", "written after gate release", "FUN_00647180:369-371", "Inferred")
add(F, SO, "+0x6C", "bit 0x4", "set when power is above the target", "written after gate release", "FUN_00647180:379-381", "Inferred")
add(F, SO, "+0x6C", "bit 0x8", "set when power equals target + DAT_006bab04", "written after gate release", "FUN_00647180:380-381", "Inferred")
add(F, SO, "+0x6C", "bit 0x10", "set when target minus captured power is <= 3.0", "written after gate release", "FUN_00647180:373-374", "Inferred")
add(F, SO, "+0x70", "bit 0x1/0x2/0x4/0x8", "impact-meter zone bitmask; 0x4 is the below-threshold state, 0x8 the zero crossing", "written by states 5-6; read by FUN_0064D6E0", "FUN_00647180:504-537, 733", "Inferred")
add(F, SO, "+0x68", "bits 0x40/0x80/0x100/0x200/0x400", "impact/accuracy result bitmask; 0x80/0x100 are accuracy-window bonuses, 0x200/0x400 are swing modifiers", "written by states 5-6", "FUN_00647180:551-616, 789-801", "Inferred")
add(F, SO, "+0x74", "float", "captured accuracy value; zero means the downswing has not captured a result", "set after gate release; read in state 5", "FUN_00647180:306, 376/383, 725", "Confirmed")
add(F, SO, "+0x94", "float", "live meter value; rises in state 3, falls in state 5; zero crossing triggers impact", "state 3/5", "FUN_00647180:691-739", "Confirmed")
add(F, SO, "+0xEC", "2", "click/impact countdown used by the PT (club 0xD) branch", "set on gate success; decremented in state 3", "FUN_00647180:681, 700-705; GAME 0x6BAAC0", "Confirmed")
add(F, SO, "+0x130", "1..4", "start delay before the meter begins", "set on gate success; decremented in state 3", "FUN_00647180:683-690, 697-699", "Confirmed")
add(F, SO, "+0xA8", "0..DAT_006bac24+3", "accuracy-sample index/array cursor", "incremented in state 6", "FUN_00647180:740-762", "Confirmed")
add(F, SO, "+0xC0", "float[N]", "accuracy samples; state 6 computes min/max/mean into +0xB0/+0xB4/+0xB8", "written in state 6", "FUN_00647180:742-780", "Confirmed")

# ---------------------------------------------------------------------------
# Requested global pointers and guest addresses.
# ---------------------------------------------------------------------------
add("requested globals", "ball object", "0x6D0C48", "global pointer", "global ball object; +0x44 is the shot object and +0x48 is the club/player object whose +0x41 is the club index", "n/a", "FUN_0064D620; FUN_0064D820; FUN_0064D6A0; GAME 0x6BAAC0", "Confirmed")
add("requested globals", "round object", "0x6CDCD0", "global pointer", "global round object; +0x44 is the participant and +0x2E4 is the nested block checked by the gate", "n/a", "FUN_00647180:51-83; FUN_00560C70", "Inferred")
add(M, SO, "0x647180", "function entry", "entry point of FUN_00647180; contains the state-2 gate and the +0x101/+0x114 putting branch. It is virtual method slot 4 (+0x10) of the 0x1F7100 class table at SCUS 0x001F7100; seven static sites dispatch slot 4 and GAME FUN_0064D5E0 is the arming path (sets +0x41=1, +0x90=0, +0x40=0, then calls it). The earlier 'no caller' reading came from the call being indirect.", "n/a", "find-meter-caller-report.txt; FUN_0064D5E0; FUN_0064D360", "Confirmed")
add(M, SO, "0x647EF8", "state-2 gate address", "guest address inside the state-2 gate branch; the decompiled gate is FUN_00647180:662-690; the exact instruction mapping is inferred", "gate -> +0x40=3", "FUN_00647180:662-690; PINCH-HIT", "Inferred")

# ---------------------------------------------------------------------------
# Input gate.
# ---------------------------------------------------------------------------
G = "swing input gate"
add(G, SO, "+0x41", "byte", "shot object active/armed flag; gate requires non-zero", "checked by state 2", "FUN_00647180:77-98, 662-666; FUN_0064D620", "Confirmed")
add(G, SO, "+0x43", "byte", "gate lock; must be zero", "checked by state 2", "FUN_00647180:83", "Confirmed")
add(G, SO, "+0x128", "byte", "swing arm latch; set when analog channel 5 is negative and no gate block is active; cleared on a blocked gate", "checked by state 2", "FUN_00647180:89-93, 670", "Confirmed")
add(G, SO, "+0x129", "byte", "button-release latch; 0 when 0x29E000&0x20 is held, 1 when released; gate requires 1 before accepting the press", "set/cleared in states 2-3/5; checked at 346/452", "FUN_00647180:342-348, 419-421, 452-457", "Confirmed")
add(G, "input", "0x29E000(0)&0x20", "bit", "primary swing button bit; gate requires it non-zero together with pressure > 0xF", "read in state 2 and state 5", "FUN_00647180:342-348, 452-454", "Confirmed")
add(G, "input", "0x29E080(0,5)>0xF", "pressure", "pressure/analog value for the same channel 5; gate requires > 0xF; state 6 samples it as accuracy", "read in state 2 and state 6", "FUN_00647180:346-348, 742-748", "Confirmed")
add(G, "input", "0x29E230(0,5)<0", "axis", "analog channel 5 must be negative to set the arm latch +0x128; label of the physical axis unresolved", "read before state 2", "FUN_00647180:78-93", "Confirmed")
add(G, "input", "0x29E080(0,4)/0x29E080(0,6)", "pressure", "secondary power/loft adjusters while the ball is in the air; +0x9C is incremented/decremented", "read in state 5/result branch", "FUN_00647180:432-470", "Inferred")
add(G, "input", "0x29E000", "bit 0x20", "logical button bit; PINCH-HIT maps bit 5 to physical Right, but that physical mapping is an external note, not re-proven here", "same gate", "FUN_00647180; PINCH-HIT control map", "Inferred")

# ---------------------------------------------------------------------------
# Phase call-site groups (the table is explicit about which value goes where).
# ---------------------------------------------------------------------------
H = "phase call-site groups"
add(H, O, "+0x1CD", "0", "reset/idle: round init, mode exit, player switch, setup, and the hole-transition paths", "enters 0", "FUN_00559FA0:410; FUN_0055B9A0:22; FUN_0055E2C0:53/64/119; FUN_00560010:227; FUN_00565890:505/655/703/732/1101", "Confirmed")
add(H, O, "+0x1CD", "1", "in-progress: turn start, live shot checks, and the hole-controller's 1-4 branches", "enters 1", "FUN_00560010:39/178/190/221/268/271; FUN_0055E2C0:123; FUN_00560C70:913/1071/1140; FUN_00565890:498/501/1094/1097/1251", "Confirmed")
add(H, O, "+0x1CD", "2", "flight/landing: end of the live frame and the landing handoff", "enters 2", "FUN_00560C70:1630; FUN_00568EC0:36", "Confirmed")
add(H, O, "+0x1CD", "3", "result: shot-completion/score branches and the result camera function", "enters 3", "FUN_00560C70:252/1144/1192; FUN_00564C10:442", "Confirmed")

# ---------------------------------------------------------------------------
# Explicit object-identity warning row.
# ---------------------------------------------------------------------------
add("object identity warning", "shot vs trajectory vs flight", "+0x114", "three owners", "shot/meter +0x114 is a 16-bit record field written by GAME 0x64D790 from shot-record +0x10; flight/ball +0x114 is the float Y spin component pfVar25[0x45], written randomly by FUN_0054B370:3288 and zeroed at 3298; trajectory +0x114 is a 16-bit segment frame total. Do not use one owner's value for another.", "not a transition", "GAME 0x64D790; FUN_00647180:390-391/616; FUN_0054B370:3288/3298; FUN_0059DF20:80-87; FUN_0059FE10:231-239", "Confirmed")


def main() -> None:
    if len(ROWS) < 70:
        raise SystemExit(f"expected at least 70 rows, got {len(ROWS)}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(ROWS)
    print(f"wrote {OUT} rows={len(ROWS)}")


if __name__ == "__main__":
    main()
