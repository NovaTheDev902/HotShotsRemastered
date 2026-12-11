# Overlay recovery method

Scope: static files only. No game executable, replay, emulator, screenshot, input schedule,
build, or shared build tree was used.

## 1. SYSTEM boundary classification

The 4,667 rows in `Full Disassembly/04-overlays/SYSTEM/decompile-index.csv` are **not**
one image. The first split is by the SYSTEM load address `0x0022CC80`:

- `address < 0x0022CC80`: outside the SYSTEM image, so the row cannot be a SYSTEM body.
- `address >= 0x0022CC80`: inside the SYSTEM image.

For every below-load row:

1. Look up the same address in
   `Full Disassembly/02-boot-SCUS_974.01/decompile-index.csv`.
2. If address, name and size all match exactly, label `boot-duplicate` / `Confirmed`.
3. Otherwise, look for a generated `.cpp` in
   `port/work/hotshots-generated/system_init` whose filename contains `0x<address>`.
   A match is `reachable` / `Inferred`, basis `SYSTEM init supplement staged`.
4. Otherwise label `dead` / `Unresolved`. None remained.

For the 15 curated rows absent from the decompile index:

1. Look for a generated `.cpp` in `port/work/hotshots-generated/system`.
2. A match is `reachable` / `Inferred`, basis `SYSTEM main staged`.
3. Otherwise, search the decompiled GAME/overlay C for a direct `func_0x...` call or an
   `0x...` function-pointer literal. A match is `reachable` / `Confirmed` as a reference,
   but still counts as an unstaged body until a `.cpp` exists.

The set comparison also lists staged `.cpp` files whose address is in neither map. This is
how `0x0026F5A0` was found. The count `1,843` alone would have hidden it.

`system-coverage.csv` contains the union of the below-load rows, the curated-only rows and
the staged-only row, so every boundary address is represented once.

## 2. Symbol-map recovery

For each of the 215 `symbol-map-only` rows:

- `contained-alias`: the start lies strictly inside a decompile-index function range. The
  parent function is recorded; the symbol row is a split/label of the larger body.
- `partial-overlap`: the symbol range intersects a decompile-index range but is not wholly
  contained. The parent is recorded as a caution, not an alias proof.
- `entry-body`: the symbol name is an overlay entry body (`menu_entry`, `offmn_entry`,
  `onmn_entry`).
- `unique-body`: none of the above.

Staged status is a filename lookup in the component's generated directory. A body >64 bytes
with a staged `.cpp` is marked `staged-cpp`; a unique body without one is `not-staged`.
`symbol-body-reachability.csv` then scans decompiled C and the raw GAME image for a direct
reference. The 25 unstaged bodies split into 3 referenced (`0x00549440`, `0x0061ABA0`,
`0x00628420`) and 22 `symbol-map-only-unresolved`; a symbol-map row is not by itself proof
of reachability. Cross-overlay ranges are not coverage even when the guest address is
inside a staged MENU/OFFMN/ONMN function: those overlays share a load address but not the
same bytes, so the audit only accepts a parent in the same component.

`symbol-bodies-disassembly.txt` gives the raw word and decoded MIPS64/R5900 instruction for
every byte in each >64-byte symbol range. The bytes are read from the matching ELF program
segment for BOOT/NTGUI and from the MWo3 payload for overlays. Decoder failures are emitted
as `.word`, never guessed.

## 3. Recovered-entry audit

`recovered-entry-audit.csv` covers the 42 `recovered-callback-missing` and 13
`recovered-callback-decompiled` rows. Rules, in order:

1. No non-zero file bytes at the address: `no-file-bytes`.
2. A `recovered-callback-decompiled` address that is an exact decompile-index start:
   `decompiled-entry`.
3. Address lies strictly inside a decompile-index range: `inside-existing-function`.
4. First instruction is `jr $ra` and the next instruction restores the stack with a
   positive `addiu $sp, $sp, N`: `function-epilogue`.
5. First instruction is `jr $ra` otherwise: `tiny-return`.
6. First instruction is `jr $t9`: `indirect-dispatch`.
7. First instruction is `addiu $sp, $sp, -N`: `prologue-body`.
8. Otherwise: `candidate-body`.

The status is a shape classification, not proof that the address is a callable entry. The
same pass checks the real build inputs for each address:

- standalone `.cpp` in the component or init supplement;
- `case 0x...u:` / function-table patch in `tools/stage_recompiled.py`;
- range in `native/offmn-recovered.csv`;
- `case 0x...u:` label in the SYSTEM init supplement;
- explicit `0x5401b0` entry in `tools/recover_menu_gaps.py`.

A hit is `staged-cpp` or `staged-external`; no hit is `not-staged`. This is why the
38 apparent recovered-entry gaps reduce to zero: the old audit counted only standalone
`.cpp` files and missed 39 addresses already supplied by dispatch patches or init maps.
`recovered-entry-callers.csv` independently records decompile caller references,
inside-function/range-end relationships, and the staging mechanism. The six range-end
labels are callable addresses, not new body starts; the one inside-function address is a
label inside `FUN_0012d190`.

## 4. What is not claimed

- `reachable` means a staged file exists or a direct reference exists. It does not mean the
  function has been executed in this pass.
- A `contained-alias` does not prove the alias is semantically distinct; it only proves the
  symbol start is inside a larger decompile-index range.
- The 25 unstaged GAME bodies are disassembled but not translated or staged here. They are a
  concrete backlog, not a claim of build coverage.
- The 42 recovered-missing rows are covered as build inputs, but that does not prove they
  are semantically distinct functions: six are range-end labels and one is an
  inside-function label. They are callable addresses, not new body starts.
- `0x002AA1D0` is the only proven curated SYSTEM build gap. `0x0026F5A0` is staged but absent
  from both maps; neither map is complete in both directions.
- `staging-manifest.csv` is a dry-run plan, not generated C++. It proves each pending range
  is in-image, non-overlapping, and not already staged. The actual bodies still require the
  recompiler to emit and the build to register them.
