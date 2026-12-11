# M2 note — no captured Tournament mode

The three existing `tour-shot2-20261207` dumps are **not** Tournament mode:

- `tourcshot2.rdram`: `0x51BC91=2` (1P stroke), 1 player, stage 0.
- `tourdown2.rdram`: `0x51BC91=2` (1P stroke), 1 player, stage 0.
- `tourtee.rdram`: `0x51BC91=0` at the pre-round 3-player board, 3 players,
  course setting 8 (Silk Road), stage 0.

`GAME FUN_00662190` and boot `FUN_0016EDD0` only load
`game/pvmnt%03d.xb` when `cRam0051bc91 == 6`. None of these dumps is mode 6.

Therefore the `tour-shot2` swing probes are **1P stroke**, not Tournament.
The older `fps-cmsar` baseline has no RDRAM/mode dump, so its mode is
unrecorded. No existing capture proves a Tournament (mode 6) swing. Do not use
`0x51BACC=0` from these dumps as proof that `PVMNT000` is the Rookie
tournament, and do not cite the 3-player board as a confirmed Tournament field.

Next live step (future wave, not this static one): reach `0x51BC91=6` and dump
`0x51BACC`/`0x51BCD0..4`/`0x51BE9C` before claiming the Tournament event map.
