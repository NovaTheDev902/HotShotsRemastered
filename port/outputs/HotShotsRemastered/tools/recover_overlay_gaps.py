"""Translate overlay routines the function list missed and add them to a staged build.

Scans an overlay's text for non-zero words that no staged translation covers,
splits them into routines, recompiles those, and appends them to an existing
supplement component (new source file, prototypes and dispatch entries).
Run again after restaging; staging does not keep these additions.
"""
import argparse
import csv
from pathlib import Path
import re
import struct

from recompile_overlay import recompile
from stage_recompiled import patch_vu0_q_semantics
from upgrade_signed_branches import upgrade

JR_RA = 0x03E00008
OP_J = 2
FILE_NAME = 'recovered_gaps.cpp'


def branch_target(address, instruction):
    """Target of a MIPS conditional branch at address, or None."""
    op, rs, rt = instruction >> 26, (instruction >> 21) & 31, (instruction >> 16) & 31
    if not (op in (4, 5, 6, 7, 20, 21, 22, 23) or (op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19))
            or (op in (16, 17, 18) and rs == 8)):
        return None
    offset = instruction & 0xFFFF
    return address + 4 + ((offset - 0x10000 if offset & 0x8000 else offset) << 2)


def split_routines(begin, end, word, limit=None):
    """Routines in [begin, end): each stops at a jr ra or j that no earlier branch passes.

    A routine whose branches run past end (a tail shared with translated code) is followed
    up to limit, so the whole body is translated.
    """
    # Shared tails are short; a longer run means the bytes are not code.
    limit = end if limit is None else min(limit, end + 0x1000)
    routines = []
    start = begin
    while start < end:
        if word(start) == 0:
            start += 4
            continue
        reach = start
        for address in range(start, limit, 4):
            instruction = word(address)
            target = branch_target(address, instruction)
            if target is not None and address < target < limit:
                reach = max(reach, target)
            if (instruction == JR_RA or instruction >> 26 == OP_J) and reach < address + 8 <= limit:
                routines.append((start, address + 8))
                start = address + 8
                break
        else:
            print(f'skipping unterminated code at 0x{start:X}-0x{end:X}')
            break
    return routines


def translated_addresses(staged, components):
    found = set()
    for component in components:
        for path in (staged / component).glob('*.cpp'):
            if path.name != FILE_NAME:
                text = path.read_text(encoding='utf-8', errors='replace')
                found.update(int(value, 16) for value in re.findall(r'^\s*// 0x([0-9a-f]+):', text, re.M))
    return found


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('overlay', help='Overlay name, e.g. OFFMN')
    p.add_argument('--disc', type=Path, required=True, help='Folder holding ZZBIN')
    p.add_argument('--elf', type=Path, required=True, help='Analysis ELF for the overlay')
    p.add_argument('--recompiler', type=Path, required=True)
    p.add_argument('--staged', type=Path, required=True, help='Staged translation folder')
    p.add_argument('--work', type=Path, required=True, help='Scratch folder for the translation')
    p.add_argument('--image', type=Path, help='Overlay bytes to scan instead of ZZBIN/<overlay>.BIN '
                   '(for example a decoded copy of a self-decrypting overlay)')
    p.add_argument('--functions', type=Path, help='Function list (Name,Start,End) of the image; code inside '
                   'a listed function whose start already has a dispatch entry (a runtime replacement '
                   'such as malloc) is not recovered')
    p.add_argument('--supplement', help='Staged component that receives the routines '
                   '(default <overlay>_init, or the overlay component when that does not exist)')
    a = p.parse_args()

    name = a.overlay.upper()
    boot = name == 'BOOT'
    supplement = a.supplement or ('boot_callbacks' if boot else name.lower() + '_init')
    if not a.supplement and not (a.staged / supplement).is_dir():
        supplement = name.lower()
    dispatch = a.staged / 'hotshots_dispatch.cpp'
    if boot:
        # The main executable: scan its largest executable section in the analysis ELF.
        elf = a.elf.read_bytes()
        shoff = struct.unpack_from('<I', elf, 32)[0]
        shsize, shcount = struct.unpack_from('<HH', elf, 46)
        sections = [struct.unpack_from('<10I', elf, shoff + i * shsize) for i in range(shcount)]
        text = max((s for s in sections if s[2] & 4), key=lambda s: s[5])
        low, high, offset = text[3], text[3] + text[5], text[4]

        def word(address):
            return struct.unpack_from('<I', elf, offset + address - low)[0]
    else:
        overlay = (a.image or a.disc / 'ZZBIN' / (name + '.BIN')).read_bytes()
        _, _, base, text_size = struct.unpack_from('<4I', overlay)
        low, high = base + 0x40, base + 0x40 + text_size

        def word(address):
            return struct.unpack_from('<I', overlay, address - base)[0]

    if boot:
        # Boot addresses are unique, so every staged component counts.
        components = sorted(path.name for path in a.staged.iterdir() if path.is_dir())
    else:
        components = sorted({supplement} | {path.name for path in a.staged.iterdir() if path.is_dir() and
                                            (path.name == name.lower() or path.name.startswith(name.lower() + '_'))})
    covered = {value for value in translated_addresses(a.staged, components) if low <= value < high}
    # Entries this tool added on an earlier run are replaced, so they do not count as existing.
    dispatch_text = re.sub(r'// HOTSHOTS_GAPS_%s_BEGIN\n.*?// HOTSHOTS_GAPS_%s_END\n' % (name, name), '',
                           dispatch.read_text(encoding='utf-8'), flags=re.S)
    # Addresses this image's own tables already dispatch (translations and runtime
    # replacements). Overlays share load addresses, so only this image's tables count.
    dispatched = set()
    for table in re.findall(r'(\w+)Entries\[\] = \{\n(.*?)\n\};', dispatch_text, re.S):
        if table[0] in components:
            # Only a function's own start counts. A row that sends a mid-function address to
            # an enclosing translation is a fallback that may not contain that instruction.
            for value, function in re.findall(r'\{0x([0-9A-Fa-f]+)u, 0x[0-9A-Fa-f]+u, (\w+)\}', table[1]):
                own = re.search(r'_0x([0-9a-fA-F]+)$', function)
                if own and int(own.group(1), 16) == int(value, 16):
                    dispatched.add(int(value, 16))
    routines = []
    if a.functions:
        with a.functions.open() as file:
            listed = [(int(row['Start'], 16), int(row['End'], 16)) for row in csv.DictReader(file)]
        # A dispatched function with no translated instruction is a runtime replacement
        # (malloc, sceDma* and so on): its original body stays unused. Functions that are
        # only partly translated keep their gaps, so those still get recovered.
        replaced = [(start, end) for start, end in listed if start in dispatched and low <= start < high
                    and not covered.intersection(range(start, end, 4))]
        for start, end in replaced:
            covered.update(range(start, end, 4))
        # A listed function with no translation at all is recovered with its listed bounds,
        # because the scan below cannot separate code from the data around it.
        for start, end in listed:
            body = range(start, end, 4)
            if low <= start < end <= high and start not in dispatched and not covered.intersection(body):
                routines.append((start, end))
                covered.update(body)
    listed_routines = list(routines)
    # Call targets inside untranslated bytes start a routine of their own, so a function
    # that sits right after data is not merged into that data.
    called = set()
    for address in range(low, high, 4):
        instruction = word(address)
        if instruction >> 26 == 3:
            target = (instruction & 0x3FFFFFF) << 2
            if low <= target < high and target not in covered:
                called.add(target)
    address = low
    while address < high:
        if address in covered or word(address) == 0:
            address += 4
            continue
        end = address + 4
        while end < high and end not in covered and end not in called:
            end += 4
        routines += split_routines(address, end, word, high)
        address = end
    # A piece that starts where the runtime already dispatches (a replacement) stays as it is.
    routines = [r for r in routines if r[0] not in dispatched]
    if not routines:
        print('no missing routines')
        return
    print('recovering', len(routines), 'routines,', sum(e - s for s, e in routines), 'bytes,',
          len(listed_routines), 'of them listed functions')

    # The recompiler needs the ELF entry in every map; its copy is discarded below.
    entry = struct.unpack_from('<I', a.elf.read_bytes(), 24)[0]
    a.work.mkdir(parents=True, exist_ok=True)
    function_map = a.work / 'gaps.csv'
    component = name.lower() + '_gaps'
    log = a.work / (component + '-recompile.log')
    dropped = []
    while True:
        with function_map.open('w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['Name', 'Start', 'End', 'Size'])
            for start, end in routines + [(entry, entry + 8)]:
                writer.writerow([f'FUN_{start:08x}', f'0x{start:08X}', f'0x{end:08X}', end - start])
        try:
            recompile(name, a.disc, a.work, a.recompiler, function_map, a.elf, component)
            break
        except RuntimeError:
            # Bytes that do not decode as instructions are data or still-encrypted code:
            # leave those pieces out and translate the rest.
            # Cut the undecodable words out of each failing piece and split what is left.
            failures = re.findall(r'unhandled-instruction function=%s_FUN_([0-9a-f]{8})\w* addr=(0x[0-9a-fA-F]+)'
                                  % component, log.read_text())
            bad_words = {}
            for function, address in failures:
                bad_words.setdefault(int(function, 16), set()).add(int(address, 16))
            if not bad_words.keys() & {start for start, _ in routines}:
                raise
            kept = []
            for start, end in routines:
                if start not in bad_words:
                    kept.append((start, end))
                    continue
                dropped.extend((address, address + 4) for address in sorted(bad_words[start]))
                piece = start
                for address in sorted(bad_words[start]) + [end]:
                    if piece < address:
                        kept += [r for r in split_routines(piece, address, word)
                                 if not any(b in bad_words[start] for b in range(r[0], r[1], 4))]
                    piece = max(piece, address + 4)
            longest = {}
            for start, end in kept:
                if start not in dispatched and start not in covered:
                    longest[start] = max(end, longest.get(start, 0))
            routines = sorted(longest.items())
            if not routines:
                print('every piece failed to decode; nothing added')
                return
    if dropped:
        # Merge the left-out words into ranges for the report.
        merged = []
        for start, end in sorted(set(dropped)):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(merged[-1][1], end))
            else:
                merged.append((start, end))
        dropped = merged
        print('left out', len(dropped), 'ranges that do not decode as code,',
              sum(e - s for s, e in dropped), 'bytes; listed in', a.work / 'left-out.csv')
        with (a.work / 'left-out.csv').open('w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['Start', 'End', 'Size'])
            writer.writerows([f'0x{s:08X}', f'0x{e:08X}', e - s] for s, e in dropped)

    output = a.work / (component + '-output')
    wanted = {f'{component}_FUN_{start:08x}' for start, _ in routines}
    registration = (output / 'register_functions.cpp').read_text(encoding='utf-8')
    entries = [(function, int(value, 16)) for function, value in re.findall(
        r'g_ps2RecompiledFunctionTable\[\d+\] = (\w+); // (0x[0-9a-fA-F]+)', registration)
        if any(function.startswith(prefix) for prefix in wanted)]
    # A routine that runs into translated code keeps that code's existing entries.
    entries = [(function, value) for function, value in entries
               if value not in covered and value not in dispatched]
    missing = [start for start, _ in routines if start not in {value for _, value in entries}]
    if missing:
        raise SystemExit('No dispatch entry generated for 0x%X' % missing[0])

    bodies = []
    functions = sorted({function for function, _ in entries})
    for function in functions:
        text = (output / (function + '.cpp')).read_text(encoding='utf-8')
        bodies.append(patch_vu0_q_semantics(upgrade(text[text.index('// Function: '):])))
    sample = next(path for path in (a.staged / supplement).glob('*.cpp') if path.name != FILE_NAME)
    preamble = sample.read_text(encoding='utf-8').split('// Function: ')[0]
    prototypes = ''.join(f'void {f}(uint8_t* rdram, R5900Context* ctx, PS2Runtime *runtime);\n' for f in functions)
    (a.staged / supplement / FILE_NAME).write_text(preamble + prototypes + '\n' + '\n'.join(bodies), encoding='utf-8')

    text = dispatch.read_text(encoding='utf-8')
    begin_mark, end_mark = '// HOTSHOTS_GAPS_%s_BEGIN\n' % name, '// HOTSHOTS_GAPS_%s_END\n' % name
    text = re.sub(re.escape(begin_mark) + '.*?' + re.escape(end_mark), '', text, flags=re.S)
    rows = ''.join(f' {{0x{value:X}u, 0x{value + 4:X}u, {function}}},\n' for function, value in entries)
    table = f'{supplement}Entries[] = {{\n'
    if text.count(table) != 1:
        raise SystemExit(table + 'not found in the dispatch source')
    # Rows apply in order, so recovered rows go last and replace fallback rows for the same address.
    close = text.index('\n};', text.index(table)) + 1
    text = text[:close] + begin_mark + rows + end_mark + text[close:]
    declarations = begin_mark + prototypes + end_mark
    anchor = 'static const struct {'
    text = text.replace(anchor, declarations + anchor, 1)
    dispatch.write_text(text, encoding='utf-8')
    print('added', len(functions), 'functions and', len(entries), 'dispatch entries to', supplement)


if __name__ == '__main__':
    main()
