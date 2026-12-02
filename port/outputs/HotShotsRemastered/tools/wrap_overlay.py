"""Wrap an MWo3 overlay and the boot image in an analysis ELF (never a retail disc patch).

The runtime loader reads the complete overlay at header word 2 and clears word 5
bytes after the file. The code/data split represented here is a hypothesis based
on words 3 and 4; function discovery must still be checked against disassembly.
"""
import argparse
from pathlib import Path
import struct


def build(boot_path, overlay_path, output):
    boot, overlay = boot_path.read_bytes(), overlay_path.read_bytes()
    if boot[:6] != b'\x7fELF\x01\x01' or overlay[:4] != b'MWo3':
        raise ValueError('Expected ELF32 little-endian boot and MWo3 overlay')
    words = struct.unpack_from('<16I', overlay)
    if 64 + words[3] + words[4] != len(overlay):
        raise ValueError('Overlay payload sizes do not match')
    phoff = struct.unpack_from('<I', boot, 28)[0]
    phsize, phcount = struct.unpack_from('<HH', boot, 42)
    segments = []
    for index in range(phcount):
        segment = struct.unpack_from('<8I', boot, phoff + index * phsize)
        if segment[0] == 1 and segment[4]:
            segments.append(segment)
    if len(segments) != 1:
        raise ValueError('Expected one nonempty boot segment')
    segment = segments[0]
    sections = [('.boot', 1, 7, segment[2], boot[segment[1]:segment[1]+segment[4]], segment[4]),
                ('.boot.bss', 8, 3, segment[2]+segment[4], b'', segment[5]-segment[4]),
                ('.overlay.header', 1, 3, words[2], overlay[:64], 64),
                ('.text', 1, 6, words[2]+64, overlay[64:64+words[3]], words[3])]
    data_start = words[2]+64+words[3]
    file_end = words[2]+len(overlay)
    ctor_begin, ctor_end = words[6:8]
    if ctor_begin != ctor_end:
        if not data_start <= ctor_begin < ctor_end <= file_end or (ctor_end-ctor_begin)%4:
            raise ValueError('Constructor table outside overlay data')
        constructors = struct.unpack_from('<'+'I'*((ctor_end-ctor_begin)//4),overlay,ctor_begin-words[2])
        if any(pc%4 or not words[2]+64 <= pc < ctor_begin for pc in constructors):
            raise ValueError('Constructor target outside initialized overlay payload')
        late = [pc for pc in constructors if pc >= data_start]
    else:
        late = []
    if late:
        # The runtime constructor table proves that this trailing region contains
        # executable code despite lying in the second payload-size field.
        # Keep the preceding resources/data non-executable for analysis.
        init_start = min(late)
        for name,flags,begin,end in [('.data',3,data_start,init_start),
                                     ('.init',6,init_start,ctor_begin),
                                     ('.ctors',3,ctor_begin,file_end)]:
            if end > begin:
                sections.append((name,1,flags,begin,overlay[begin-words[2]:end-words[2]],end-begin))
    else:
        sections.append(('.data',1,3,data_start,overlay[data_start-words[2]:],words[4]))
    sections.append(('.bss',8,3,file_end,b'',words[5]))
    names = b'\0'; name_offsets = {}
    for name in [s[0] for s in sections] + ['.shstrtab']:
        name_offsets[name] = len(names); names += name.encode()+b'\0'
    sections.append(('.shstrtab', 3, 0, 0, names, len(names)))
    result = bytearray(52); headers = [bytes(40)]
    for name, kind, flags, address, data, size in sections:
        result += bytes((-len(result)) % 16)
        offset = len(result)
        result += data
        headers.append(struct.pack('<10I', name_offsets[name], kind, flags,
                                   address, offset, size, 0, 0, 16, 0))
    result += bytes((-len(result)) % 16)
    shoff = len(result)
    result += b''.join(headers)
    entry = words[2] + 0x80
    ident = b'\x7fELF\x01\x01\x01'+bytes(9)
    result[:52] = struct.pack('<16sHHIIIIIHHHHHH', ident, 2, 8, 1,
                              entry, 0, shoff, 0x20924001, 52, 0, 0, 40,
                              len(headers), len(headers)-1)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(result)
    print(output, f'overlay base=0x{words[2]:08X} entry candidate=0x{entry:08X}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('boot', type=Path)
    parser.add_argument('overlay', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.boot, args.overlay, args.output)
