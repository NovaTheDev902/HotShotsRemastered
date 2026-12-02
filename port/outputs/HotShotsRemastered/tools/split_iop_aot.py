"""Split emitted IOP translations into small source files.

HOTSHOTS_IOP_AOT_EMIT writes one file per module, up to 6,000 blocks. Each instruction
inlines the whole interpreter step, so one of those files needs several GB to compile.
This rewrites every iop_aot_<hash>.cpp in the folder as iop_aot_<hash>_pNN.cpp files of
at most --blocks blocks each, each registering its own blocks. Originals move to
<folder>/unsplit, which the build does not read. Running it again re-splits from there.
"""
import argparse
from pathlib import Path
import re

BLOCK = re.compile(r'^const uint32_t w_([0-9A-F]{6})\[\] = \{.*?\n\}\n\n', re.S | re.M)
ROW = re.compile(r'^\{0x([0-9A-F]{6})u, (\d+)u, w_\1, b_\1\},$', re.M)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('--blocks', type=int, default=250)
    a = p.parse_args()
    unsplit = a.folder / 'unsplit'
    unsplit.mkdir(exist_ok=True)
    for path in a.folder.glob('iop_aot_*.cpp'):
        if '_p' in path.stem:
            path.unlink()
        else:
            path.replace(unsplit / path.name)
    files = 0
    for source in sorted(unsplit.glob('iop_aot_*.cpp')):
        text = source.read_text(encoding='utf-8')
        module = source.stem[len('iop_aot_'):]
        first_line = text.split('\n', 1)[0]
        bodies = {pc: match.group(0) for match in BLOCK.finditer(text) for pc in [match.group(1)]}
        rows = ROW.findall(text)
        if len(rows) != len(bodies):
            raise SystemExit(f'{source.name}: {len(rows)} table rows but {len(bodies)} blocks')
        for part in range(0, len(rows), a.blocks):
            chunk = rows[part:part + a.blocks]
            index = part // a.blocks
            name = f'module_{module}_p{index:02d}'
            out = [first_line, '#include "iop_aot.h"', '', 'namespace', '{',
                   'using namespace ps2x::iop::aot;', f'namespace {name}', '{']
            out += [bodies[pc].rstrip('\n') + '\n' for pc, _ in chunk]
            out.append('const KeyedBlock keyed[] = {')
            out += [f'{{0x{pc}u, {count}u, w_{pc}, b_{pc}}},' for pc, count in chunk]
            out += ['};', '}', '',
                    f'const bool registered_{module}_p{index:02d} = (registerBlocks({name}::keyed, '
                    f'sizeof({name}::keyed) / sizeof({name}::keyed[0])), true);', '}', '']
            (a.folder / f'iop_aot_{module}_p{index:02d}.cpp').write_text('\n'.join(out), encoding='utf-8')
            files += 1
    print(files, 'files of at most', a.blocks, 'blocks')


if __name__ == '__main__':
    main()
