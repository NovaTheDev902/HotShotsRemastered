# Pinch-Hit verification map

This map covers the NTSC SCUS-97401 disc. Addresses are guest virtual addresses. Keep the overlay name with each address because MENU and GAME both load at `0x53CD80`.

## Verification order

Verify the original flow first: obtain a coupon through Shop, select it during VS Mode or duel setup, and confirm the round. Use a disposable profile for the transaction. Treat Tournament autoplay as a separate test mod until the original game's mode restrictions are verified.

The saved VS Mode probe under `port/work/clean/menu-tour/v-go` reached the final settings confirmation. Its log ends without GAME overlay activation or a coupon transaction. The existing Tournament tee and shot captures serve as gameplay reference points.

## Menu text and confirmation

- **MENU `0x544910`** indexes the text table at `0x554E20`. Entries `0x1AC` and `0x1CC` select coupon help. This is a display path.
- **MENU `0x554D30`** indexes a second text table at `0x555EE0`. Entry `0x65` is the coupon prompt that includes the inventory count. The visible direct callers (MENU `0x54a060`: entries `0x68`/`0x69`/`0x6a`; MENU `0x551fa0`: entry `1`) use other, literal entries — entry `0x65` is reached only through a dynamically computed index, which is why a direct reference scan misses it (confirmed independently; matches `static-verification.md`'s own finding).
- **The confirmation action: OFFMN `0x59b070`'s widget-read loop, not a separate confirm button.** This function iterates every widget on the round-settings screen (`param_1+0x148`, count at `+0x144`), switching on each widget's type byte at `+0x54`. Type `6`'s widget reads its current value through the widget's own vtable getter at slot `0x60`, stores it in `cRam0051bc98` (the shared byte already named below), **and calls `func_0x002e4f10(0x51bed0, uVar3)` with that value on every pass** — this is the coupon-spend call `0x59B34C` is also known to make. There is no separate "confirm" input for the coupon specifically: the selected count is read and applied continuously while the settings screen is live, from whichever widget type `6` is (almost certainly the coupon-count spinner, not yet independently confirmed on-screen — Task 5 can check this). Commitment becomes permanent only when the settings screen is exited and the round launches (OFFMN `0x57AF80 → 0x5816D0`, already documented below).
- **Open — not independently re-verifiable right now:** `0x2E4ED0`/`0x2E4EE0`/`0x2E4F10`'s own internal read/increment/spend behavior (their semantics below are as an earlier session documented them) has no decompiled or disassembled source in any locally saved Ghidra export for SYSTEM — the address range between the function ending at `0x2e4e9c` and the next recognized function at `0x2e4f70` isn't covered by any export checked (`ghidra-system`, `ghidra-system-callbacks`, `ghidra-system-deep`, `ghidra-system-init`). Re-verifying this needs a live Ghidra session re-analyzing SYSTEM, which is the same build/staging-scale effort M0 already flagged as out of this milestone's budget.
- **OFFMN `0x576FA0`** handles character confirmation states in a saved trace. States 3 and 4 both write `120` (`0x78`) to the menu object's `+0x118` field — confirmed directly in `FUN_00576fa0`'s decompiled body; the dispatch to `0x5770C0` the original trace also recorded isn't shown inside this function itself, so it's left as the prior trace's own observation, not independently re-confirmed here. `FUN_00576fa0`'s object uses a cursor at `+0x108` into a per-entry table at `+0x126` with stride `0x12` — the same `0x12` stride `SYSTEM 0x2E1D34`–`0x2E1D4C` uses for participant descriptors below, corroborating that this is the character-select screen's own controller object.
- **MENU's state-3 item codes `0x10`–`0x22` (8 of 13) don't map to 8 separate screens.** They all route into one shared OFFMN entry point, `FUN_00571b00` (the round-setup wizard), which picks one of two sub-layouts based only on whether `bRam0051bc90 > 7`. See `MODE-CATALOGUE.md`'s state-3 table for the exact mapping; character/course/equipment/shop are very likely pages within that one wizard, not independent top-level menu items. Items `0x30`–`0x32`, `3`, `4` don't set `bc90` and don't reach `FUN_00571b00` at all — better candidates for the non-gameplay items (Options/Load/Save/Exit/Credits).

## Coupon catalog

- **SYSTEM `0x32BEA8`** holds the pointer to the coupon's display name at `0x365CE0`. It follows the menu-character names in a contiguous list that starts at `0x32BDC0`. Its zero-based position in that list is 58. The position alone does not establish an inventory item ID or save offset.
- **SYSTEM `0x2F3CB0`** takes an 8-bit catalog ID and returns the name at index `ID % 59`. Coupon name ID `0x3A` follows from the lookup and the pointer table.
- **OFFMN `0x58F090`** has an item path that feeds the same low-byte ID into SYSTEM `0x2E52A0` at `0x58F0E8` and the name resolver at `0x58F0FC`. The generic item byte for ID `0x3A` is `0x51BF0E`. The saved hub and Tournament dumps have value 2 there and zero in the spendable count.
- **SYSTEM `0x2E4ED0`, `0x2E4EE0`, and `0x2E4F10`** read, increment, and spend the coupon count at `record + 0x3F` (`0x51BF0F` for the active record). The increment caps at 99. OFFMN `0x58F720` explicitly routes ID `0x3A` through the increment routine, separately from the generic item update — `FUN_0058f720` confirmed: a loop over catalog IDs `0`–`0x3A`, generic update (`0x2E52A0`) for every ID except `0x3A`, increment (`0x2E4EE0`) looped until it returns 0 (the cap) for `0x3A` specifically. This looks like a bulk max-out/unlock routine, not a per-transaction spend. **The actual spend trigger is OFFMN `0x59b070`'s widget-read loop** — see "Menu text and confirmation" above.
- **MENU `0x51BEA8`** is a separate halfword with a similar-looking address. MENU routines at `0x54F610`, `0x550344`, and `0x550EC4` copy it between records — these sit inside the larger functions `FUN_0054f500` (loads a whole profile record into the live `0x51be50`-`0x51c0xx`/`0x52b7xx`/`0x52fbxx`/`0x538dxx`/`0x53a6xx`/`0x53afxx` region, in the order the record stores it), `FUN_00550100`, and `FUN_00550da0` (the save-back mirror of `FUN_0054f500`, confirmed line-for-line: `0x52` of the destination record ← `uRam0051be9c`, `0x58` ← `uRam0051bea8`, same offsets `FUN_0054f500` reads from). **Confirmed: `0x51BEA8` is a 2-byte field inside the player/profile save record, positioned immediately after three 13-byte name-sized fields (`0x51be50`, `0x51be5e`, `0x51be6b`) and a 33-byte field (`0x51be78`), among several small counters (`0x51be99`/`0x9a`/`0x9c`/`0xa0`/`0xa4`) — this is real evidence it belongs to general profile/character data (names and stat counters), not to the coupon/inventory system described above, which lives at a different base (`0x51BF0x`/`0x51BF1x`) entirely.** Its specific meaning within that counter group (which stat it is) is not resolved by this trace.

## Round settings and launch

- **OFFMN `0x57AF80` → `0x5816D0`** transfers menu state into shared settings starting at `0x51BC90`. GAME reads this block. Existing Tournament snapshots have `00 02 00 01` in its first four bytes at both the tee and after the first shot.
- **OFFMN `0x59B34C`** spends the selected count through SYSTEM `0x2E4F10`. Immediately before the call, it copies the same selection into the shared byte `0x51BC98`. The selection comes from the menu object's virtual slot `0x60`. OFFMN `0x59AA68` checks the available count while constructing menu options.
- **OFFMN `0x59B45C`–`0x59B490`** derives flags from the selected count. A positive count sets bits 0 and 3 of the halfword at `0x51BA50`. A zero count clears both.
- **SYSTEM `0x2E1D34`–`0x2E1D4C`**, within `0x2E1BD0`, sign-extends each participant's menu flag halfword from `0x51BA50 + index * 0x12` into the descriptor word at `0x51BCE8 + index * 0x38`. GAME's constructor copies that word into the live participant.
- **SYSTEM `0x22E380`** reads `0x004F9BA8` to select the overlay. Mode 0 loads MENU and calls `0x53CE00`. Mode 1 loads GAME and calls `0x559400`. This field selects the overlay.
- **GAME `0x559400` → `0x56B3A0`** can override portions of the shared settings. For example, it writes `0x51BC91` if the override flag at `0x6CDCE0` is set.

## Gameplay state

- **GAME `0x58E1EC` → `0x577F80`** initializes participants using descriptors 0x38 bytes apart, starting at `0x51BCE8`. The constructor copies the first descriptor word into the participant at `+0x110C`.
- **GAME `0x58E350` → `0x58E500` → `0x587F10`** computes participant results during setup. `0x587F10` reads `0x51BC98` if the participant's `+0x110C` word has bit 3 set. `0x548160` subtracts the count from an intermediate value and clamps it. The caller combines the generated per-hole values with course data and accumulates the total at `+0x1084`. This path calculates a full set of hole results during initialization. No link to live swing or putt input has been identified.

- **GAME `0x6CDCD0`** holds a pointer to the active gameplay object. It is zero in the saved menu hub dump and points to `0x920210` in the saved Tournament tee and shot dumps.
- **GAME `0x55DF50`** writes the object's byte at `+0x1CD`. It is 1 at the tee and 3 in the shot capture after the out-of-bounds penalty. This makes it a candidate for tracking stroke progression. The snapshots do not establish its exact meaning or identify the human/CPU control flag.

## Live control candidates

- **GAME `0x57FE94`** checks participant `+0x110C` bit 0. When clear, the following branch can query SYSTEM `0x29E230`. When set, it skips that query. **GAME `0x5625F4`** also branches on bit 0, bypassing a call to `0x55E2C0` that contains several calls into the same SYSTEM input routine. These branches distinguish input-related behavior. Their downstream swing and putt transitions still need verification.
- **GAME `0x5881D0` and `0x588250`** can set or clear both low bits together during gameplay. Inspect the live flags when comparing control paths because the constructor value can change after initialization.
- **GAME `0x56279C`–`0x5627F0`** also checks bit 0. With the bit set, this path decrements a counter and can call `0x64D7F0` after it expires. That setter writes 1 to a nested object's `+0x101` byte and clears `+0x102`.
- **GAME `0x647180`** reads an object byte at `+0x101`. At `0x647F70`, the set branch skips the input query and clears `+0xE8`. At `0x648100`, the set branch copies the halfword at `+0x114` into `+0x68` and advances `+0x40` to state 6. The next check is to identify the producer of `+0x114` and confirm that these reads target the same object as the setter.
- **GAME `0x59DF20` and `0x59FE10`** are candidate producers for `+0x114`. Both write a halfword at that offset on their first-argument object. `0x59DF20` can store a value obtained by float-to-integer conversion and copies it to `+0x116`. Match the object at the call sites before treating these as writes to the state handler's object.
- **Saved human-round baseline.** The pointer at `0x6D0C48` and its nested pointer at `+0x44` resolve to `0xCDDC70` and `0xCDDCD0` respectively in the tee and shot snapshots. The nested `+0x101` flag and `+0x114` value are both zero in those captures.
- The first four descriptors at `0x51BCE8` have zero flag words in the saved hub, Tournament tee, and scripted-shot snapshots. These captures provide a baseline for the human round. A VS opponent snapshot or verified opponent constructor is needed to establish its configuration.

## M1 baseline (character/course/equipment select and the shop/coupon flow)

What's already confirmed, before this milestone's own tracing starts:

- The mode-select chain SYSTEM `0x22E380` → `DAT_0051bc80` → MENU `FUN_0053f7e0`'s 20-state machine, and state 3's 13 unnamed top-level item codes, including the `bRam0051bc90` field with writers outside state 3 in SYSTEM/ONMN/OFFMN. Source: `MODE-CATALOGUE.md` (M0).
- The menu text tables (`0x554E20`/`0x555EE0`) and the coupon catalog chain (SYSTEM `0x32BEA8`/`0x2F3CB0`/`0x2E4ED0`-`0x2E4F10`, OFFMN `0x58F090`/`0x58F720`) above in this document.
- A deeper prior trace of the same coupon/confirmation territory, including a "Required evidence before wiring autoplay" checklist this milestone's Tasks 2–3 pick up directly. Source: `port/work/clean/pinch-hitter/static-verification.md`.
- A **proven working live-replay recipe**: `port/work/clean/character-tick-replay/input.json` (`--input-ticks`, not `--input-script`; schedule `t=739:cross;t=953:cross;t=1266:cross;t=1419:cross;t=1521:cross;t=1624:cross;t=1910:cross;t=2244:cross;t=2630:down;t=2893:cross;t=3188:cross;t=3477:start;t=3712:cross`, `HOTSHOTS_SKIP_MOVIES=1`) reaches a fully readable Character Select screen (`checkpoint.png`) on the same `build-slot-callback` executable M0's deferred live-replay task never got working. `port/work/clean/character-confirmation-trace` uses the same recipe further, with `HOTSHOTS_TRACE_MENU_TICK=2893` added.

Exact open items this milestone resolves:

1. **The coupon confirmation action and inventory write** (this document's "Menu text and confirmation" and "Coupon catalog" sections) — `static-verification.md`'s "Required evidence" items 1–2 cover this in more depth.
2. **MENU `0x51BEA8`'s actual purpose** (this document's "Coupon catalog" section) — currently just "no evidence tying this field to the coupon," not yet resolved to what it actually is.
3. **State-3 item code → screen mapping**: which of `MODE-CATALOGUE.md`'s 13 unnamed item codes are Character Select, Course Select, Equipment, and the Shop, and which of `bRam0051bc90`'s known values (the `0-10` set from state 3, the `0xd`/`0xe` family M0 found in SYSTEM/ONMN) correspond to which.

## Test harness and evidence

- **`tools/smoke_native.py --require-no-input-script`** rejects scheduled input in the CLI, environment, or runtime settings and records the check in the receipt.
- **Local evidence** is under `port/work/clean`. See `pinch-hitter/static-verification.md` for instruction-level notes, `character-preview-confirm/input.log` for the state transition, and `menu-tour/{mem-hub,p3-load,shot1}` for the comparison dumps.
- **Before wiring autoplay**, trace the live opponent's shot and putt transitions. A passing gameplay test must show shots and putts from the guest with no button schedule.
