"""Recover unmapped MENU .text code into the menu_init supplement and re-integrate it into the staged build."""
import csv
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

W = Path(os.environ.get('HOTSHOTS_WORKSPACE', Path(__file__).resolve().parents[3]))
H = W / 'work' / 'hot-shots-fore'
GEN = W / 'work' / 'hotshots-generated'
from upgrade_signed_branches import upgrade

JR_RA = 0x03E00008


def branch_target(address, instruction):
    """Target of a MIPS conditional branch at address, or None."""
    op, rs, rt = instruction >> 26, (instruction >> 21) & 31, (instruction >> 16) & 31
    if not (op in (4, 5, 6, 7, 20, 21, 22, 23) or (op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19))
            or (op in (16, 17, 18) and rs == 8)):
        return None
    offset = instruction & 0xFFFF
    return address + 4 + ((offset - 0x10000 if offset & 0x8000 else offset) << 2)


def function_end(start, limit, word):
    """End of the routine at start: the first jr ra that no earlier branch jumps past."""
    reach = start
    for address in range(start, limit, 4):
        instruction = word(address)
        target = branch_target(address, instruction)
        if target is not None and address < target < limit:
            reach = max(reach, target)
        if instruction == JR_RA and reach < address + 8:
            return address + 8
    return None


def load_text():
    data = (H / 'analysis-elf' / 'MENU-init-targets.elf').read_bytes()
    shoff = struct.unpack_from('<I', data, 32)[0]
    size, count = struct.unpack_from('<HH', data, 46)
    for index in range(count):
        section = struct.unpack_from('<10I', data, shoff + index * size)
        if section[3] == 0x53CDC0:
            return data, section
    raise SystemExit('MENU .text not found')


def known_ranges(snapshot):
    ranges = []
    for name in ('menu-functions.csv', 'menu_callbacks-functions.csv'):
        ranges += [(int(r['Start'], 16), int(r['End'], 16)) for r in csv.DictReader((H / name).open())]
    base = list(csv.DictReader((snapshot / 'menu_init-functions.before.csv').open()))
    ranges += [(int(r['Start'], 16), int(r['End'], 16)) for r in base]
    return sorted(ranges), base


def add_explicit_segment(argument, lo, hi, ranges, segments):
    begin, end = (int(value, 16) for value in argument.split('-'))
    if not lo <= begin < end <= hi or begin % 4 or end % 4:
        raise ValueError(f'Invalid MENU instruction range: {argument}')
    for start, stop in [*ranges, *segments]:
        if start <= begin and end <= stop:
            return
        if begin < stop and start < end:
            raise ValueError(f'MENU range {argument} overlaps 0x{start:X}-0x{stop:X}')
    segments.append((begin, end))


def main():
    S = Path(sys.argv[1])
    data, text = load_text()
    lo, hi = text[3], text[3] + text[5]

    def word(address):
        return struct.unpack_from('<I', data, text[4] + address - lo)[0]

    ranges, base_rows = known_ranges(S)
    gaps, cursor = [], lo
    for begin, end in ranges:
        if lo <= begin < hi:
            if begin > cursor:
                gaps.append((cursor, begin))
            cursor = max(cursor, end)
    if cursor < hi:
        gaps.append((cursor, hi))

    segments = []
    for begin, end in gaps:
        address = begin
        while address < end:
            while address < end and word(address) == 0:
                address += 4
            if address >= end:
                break
            stop = function_end(address, end, word)
            if stop is None or stop > end:
                break
            segments.append((address, stop))
            address = stop

    # Explicit segments (hex START-END args): code the scan misses, such as
    # functions that end in a tail jump instead of jr ra.
    for argument in sys.argv[2:]:
        add_explicit_segment(argument, lo, hi, ranges, segments)

    rows = list(base_rows)
    for begin, end in segments:
        rows.append({'Name': f'menu_init_extra_FUN_{begin:08x}', 'Start': f'0x{begin:08X}', 'End': f'0x{end:08X}',
                     'Size': str(end - begin), 'Ranges': f'0x{begin:08X}-0x{end:08X}'})
    with (H / 'menu_init-functions.csv').open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['Name', 'Start', 'End', 'Size', 'Ranges'])
        writer.writeheader()
        writer.writerows(rows)
    print('recovering', len(segments), 'segments:', ', '.join(f'0x{b:X}-0x{e:X}' for b, e in segments))

    output = H / 'menu_init-output'
    # OFFMN calls 0x5401b0 directly. It is inside a recovered MENU range,
    # so translating the range alone does not make the entry callable.
    config = (H / 'menu_init.toml').read_text(encoding='utf-8')
    entry_points = re.compile(r'(?m)^(entry_points\s*=\s*\[)([^\]]*)(\])')
    if entry_points.search(config):
        def include_menu_entry(match):
            entries = match[2].strip().rstrip(',')
            return match[1] + ', '.join(filter(None, (entries, '"0x5401b0"'))) + match[3]

        config = entry_points.sub(include_menu_entry, config, count=1)
    else:
        config = config.replace('[general]\n', '[general]\nentry_points = ["0x5401b0"]\n', 1)
    recompile_config = S / 'menu_init-recompile.toml'
    recompile_config.write_text(config, encoding='utf-8')
    for old in output.glob('*.cpp'):
        old.unlink()
    log = S / 'menu_init-recompile.log'
    with log.open('w') as file:
        result = subprocess.run([str(W / 'work' / 'ps2recomp-build' / 'ps2xRecomp' / 'Release' / 'ps2_recomp.exe'),
                                 str(recompile_config)], stdout=file, stderr=subprocess.STDOUT)
    text_log = log.read_text()
    summaries = re.findall(r'^Warnings: (\d+), errors: (\d+)', text_log, re.M)
    unhandled = re.findall(r'^Unhandled instructions: (\d+)', text_log, re.M)
    print('recompiler exit', result.returncode, 'summaries', summaries, 'unhandled', unhandled)
    if result.returncode or not summaries or any(e != '0' for _, e in summaries):
        raise SystemExit('translation failed; see ' + str(log))

    # Rebuild the staged component from its pre-recovery copy: original files unchanged, recovered
    # functions appended to one existing translation unit (incremental unity batches are fixed).
    staged = GEN / 'menu_init'
    before = S / 'staged-menu_init.before'
    for item in before.iterdir():
        shutil.copy2(item, staged / item.name)
    original_names = {p.name for p in before.glob('*.cpp')}
    host = staged / 'menu_init_extra_FUN_0054a050_0x54a050.cpp'
    if not host.exists():
        raise SystemExit('staged menu_init has no ' + host.name + ' to append recovered code to')
    appended = host.read_text(encoding='utf-8').rstrip() + '\n'
    for path in sorted(output.glob('menu_init_extra_FUN_*.cpp')):
        if path.name in original_names:
            continue
        body = path.read_text(encoding='utf-8')
        body = body[body.index('// Function: '):]
        appended += '\n// Recovered MENU code (appended for incremental builds).\n' + upgrade(body)
    host.write_text(appended, encoding='utf-8')
    for header in ('ps2_recompiled_functions.h', 'ps2_recompiled_stubs.h'):
        content = (output / header).read_text(encoding='utf-8').replace('PS2_RECOMPILED_', 'HOTSHOTS_MENU_INIT_')
        (staged / header).write_text(content, encoding='utf-8')

    registration = (output / 'register_functions.cpp').read_text()
    entries = re.findall(r'g_ps2RecompiledFunctionTable\[\d+\] = (\w+); // (0x[0-9a-fA-F]+)', registration)
    entries = [(f, a) for f, a in entries if not f.startswith('menu_init_entry')]
    runs = []
    for function, address in entries:
        pc = int(address, 16)
        if runs and runs[-1][2] == function and runs[-1][1] == pc:
            runs[-1][1] = pc + 4
        else:
            runs.append([pc, pc + 4, function])
    table = ''.join(f' {{0x{b:X}u, 0x{e:X}u, {f}}},\n' for b, e, f in runs)

    dispatch_path = GEN / 'hotshots_dispatch.cpp'
    current = dispatch_path.read_text(encoding='utf-8')
    # Keep later adapter refreshes: take the current file and replace only the menu_init table.
    pattern = re.compile(r'(menu_initEntries\[\] = \{\n)(.*?)(\};)', re.S)
    if not pattern.search(current):
        raise SystemExit('menu_initEntries table not found')
    current = pattern.sub(lambda m: m.group(1) + table + m.group(3), current, count=1)
    dispatch_path.write_text(current, encoding='utf-8')
    print('dispatch menu_init runs:', len(runs), 'functions:', len({f for _, _, f in runs}))


if __name__ == '__main__':
    main()
