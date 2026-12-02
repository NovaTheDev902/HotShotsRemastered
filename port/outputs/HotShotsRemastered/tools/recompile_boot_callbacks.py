"""Translate newly recovered boot-image callback entry points."""
import argparse
import csv
import json
from pathlib import Path
import struct
import subprocess
from recompile_overlay import translation_succeeded


def executable_ranges(elf):
    data = elf.read_bytes()
    shoff = struct.unpack_from('<I', data, 32)[0]
    shsize, shcount = struct.unpack_from('<HH', data, 46)
    ranges = []
    for index in range(shcount):
        section = struct.unpack_from('<10I', data, shoff + index * shsize)
        if section[2] & 4 and section[5]:
            ranges.append((section[3], section[3] + section[5]))
    return ranges


def compile_targets(analysis, elf, function_map, recompiler, targets, bounds=None):
    with function_map.open() as source:
        functions = list(csv.DictReader(source))
    starts = sorted(int(row['Start'], 16) for row in functions)
    ranges = executable_ranges(elf)
    bounds = bounds or {}
    additions = []
    for start in targets:
        if any(int(row['Start'], 16) == start for row in functions):
            continue
        containing = next(((begin, end) for begin, end in ranges if begin <= start < end), None)
        following = bounds.get(start, next((address for address in starts if address > start), None))
        if containing is None or following is None or following > containing[1]:
            raise ValueError(f'No safe executable bound for callback 0x{start:08X}')
        end = following
        if start & 3 or end & 3 or end <= start:
            raise ValueError(f'Invalid instruction-aligned callback range 0x{start:08X}-0x{end:08X}')
        additions.append({'Name': f'FUN_{start:08x}', 'Start': f'0x{start:08X}',
                          'End': f'0x{end:08X}', 'Size': str(end-start),
                          'Ranges': f'0x{start:08X}-0x{end:08X}'})

    # PS2Recomp expects the ELF entry function to exist in every function map,
    # even for a supplementary component. The base boot component owns it.
    entry = struct.unpack_from('<I', elf.read_bytes(), 24)[0]
    entry_row = next((row for row in functions if int(row['Start'], 16) == entry), None)
    if entry_row is None:
        raise ValueError(f'Base map does not contain ELF entry 0x{entry:08X}')
    additions.insert(0, dict(entry_row))

    component = 'boot_callbacks'
    output = analysis / f'{component}-output'
    output.mkdir(exist_ok=True)
    map_path = analysis / f'{component}-functions.csv'
    with map_path.open('w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=['Name', 'Start', 'End', 'Size', 'Ranges'])
        writer.writeheader()
        writer.writerows(additions)

    config = {'input': elf.resolve().as_posix(), 'output': output.resolve().as_posix() + '/',
              'ghidra_output': map_path.resolve().as_posix(), 'single_file_output': False,
              'patch_syscalls': False, 'patch_cop0': True, 'patch_cache': True, 'stubs': []}
    config_path = analysis / f'{component}.toml'
    config_path.write_text('[general]\n' + '\n'.join(
        key + ' = ' + json.dumps(value) for key, value in config.items()) + '\n')
    for old in output.glob('*.cpp'):
        old.unlink()
    log_path = analysis / f'{component}-recompile.log'
    with log_path.open('w') as log:
        result = subprocess.run([str(recompiler.resolve()), str(config_path.resolve())],
                                stdout=log, stderr=subprocess.STDOUT)
    print(f'Translated {len(additions)} boot callbacks; exit {result.returncode}')
    for line in log_path.read_text().splitlines():
        if line.startswith(('Warnings:', 'Unhandled instructions:')):
            print(line)
    if not translation_succeeded(result.returncode, log_path.read_text()):
        raise RuntimeError(f'Inspect boot callback diagnostics: {log_path}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--elf', type=Path, required=True)
    parser.add_argument('--map', type=Path, required=True)
    parser.add_argument('--recompiler', type=Path, required=True)
    parser.add_argument('--target', type=lambda value: int(value, 0), action='append', required=True)
    parser.add_argument('--bound', action='append', default=[],
                        help='Explicit exclusive function bound as TARGET=END, for a recovered leaf stub')
    args = parser.parse_args()
    bounds = {}
    for value in args.bound:
        target, end = value.split('=', 1)
        bounds[int(target, 0)] = int(end, 0)
    compile_targets(args.analysis, args.elf, args.map, args.recompiler, args.target, bounds)
