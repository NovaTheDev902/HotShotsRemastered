"""Put the display patches' instruction changes into the staged translation.

The PCSX2 patch file for SCUS-97401 changes six instructions. A translation is C++, so a
memory patch has no effect on it; instead each listed instruction becomes
`if (PS2Runtime::displayPatch(...)) { patched } else { original }`, and the runtime setting
decides at run time. Data changes are applied by PS2Runtime::applyDisplayPatches.

Run after staging (and after recover_overlay_gaps.py); running it again changes nothing.
"""
import argparse
from pathlib import Path
import re

MARK = '// HOTSHOTS_DISPLAY_PATCH'

# component, address, original instruction word, switch, patched statement
PATCHES = [
    # No interlace: daddiu v0, v0, 8 becomes nop in both field-offset routines.
    ('system_init', 0x12A49C, 0x64420008, 'NoInterlace', ''),
    ('system_init', 0x12A704, 0x64420008, 'NoInterlace', ''),
    # Widescreen, menu horizontal field of view: lwc1 f4,0x708(a0) / swc1 f4,0x10c(a0)
    # become lui at,0x43f0 / sw at,0x10c(a0) (a fixed 480.0).
    ('menu', 0x545900, 0xC4840708, 'Widescreen', 'SET_GPR_S32(ctx, 1, (int32_t)((uint32_t)0x43F0u << 16));'),
    ('menu', 0x545924, 0xE484010C, 'Widescreen', 'WRITE32(ADD32(GPR_U32(ctx, 4), 268), GPR_U32(ctx, 1));'),
    # Widescreen, gameplay zoom: lui v0,0x3c0e / ori v0,v0,0xfa35 load 0x3c39a4ec instead.
    ('boot', 0x154328, 0x3C023C0E, 'Widescreen', 'SET_GPR_S32(ctx, 2, (int32_t)((uint32_t)0x3C39u << 16));'),
    ('boot', 0x15432C, 0x3442FA35, 'Widescreen', 'SET_GPR_U64(ctx, 2, GPR_U64(ctx, 2) | (uint64_t)(uint16_t)0xA4ECu);'),
]


def patch_file(path, address, word, switch, statement):
    lines = path.read_text(encoding='utf-8').split('\n')
    comment = re.compile(r'^\s*// 0x%x: 0x([0-9a-f]+)\b' % address)
    for i, line in enumerate(lines):
        match = comment.match(line)
        if not match:
            continue
        if int(match.group(1), 16) != word:
            raise SystemExit(f'{path.name}: 0x{address:X} holds 0x{match.group(1)}, expected 0x{word:08X}')
        if i + 2 < len(lines) and MARK in lines[i + 2]:
            return False  # already patched
        # The instruction's code runs from after its `ctx->pc = ...;` line to the next comment.
        start = i + 2
        end = start
        while end < len(lines) and not re.match(r'^\s*// 0x[0-9a-f]+:', lines[end]) and lines[end].strip() not in ('}', ''):
            end += 1
        original = [l.strip() for l in lines[start:end]]
        replacement = [f'    {MARK} {switch}',
                       f'    if (PS2Runtime::displayPatch(PS2Runtime::DisplayPatch::{switch})) {{ {statement} }}',
                       '    else { ' + ' '.join(original) + ' }']
        lines[start:end] = replacement
        path.write_text('\n'.join(lines), encoding='utf-8')
        return True
    raise SystemExit(f'0x{address:X} not found in {path}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--staged', type=Path, required=True, help='Staged translation folder')
    a = p.parse_args()
    changed = 0
    for component, address, word, switch, statement in PATCHES:
        candidates = [path for path in (a.staged / component).glob('*.cpp')
                      if f'// 0x{address:x}:' in path.read_text(encoding='utf-8', errors='replace')]
        if len(candidates) != 1:
            raise SystemExit(f'0x{address:X}: expected one translation in {component}, found {len(candidates)}')
        changed += patch_file(candidates[0], address, word, switch, statement)
    print(f'{changed} of {len(PATCHES)} instructions patched ({len(PATCHES) - changed} already were)')


if __name__ == '__main__':
    main()
