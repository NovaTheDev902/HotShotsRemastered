"""Extract executable/overlay inputs from a local ISO without mounting or changing it.

Usage: python prepare_disc.py GAME.iso --out analysis/disc
Only the ISO9660 primary filesystem is read. No third-party packages required.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct


def prepare(iso, output, all_files=False):
    output.mkdir(parents=True, exist_ok=True)
    with iso.open('rb') as stream:
        def read(lba, size):
            if lba * 2048 + size > iso.stat().st_size:
                raise ValueError('Disc record extends beyond the image')
            stream.seek(lba * 2048)
            data = stream.read(size)
            if len(data) != size:
                raise ValueError('Truncated image')
            return data

        def record(data):
            if len(data) < 34:
                raise ValueError('Invalid ISO directory record')
            return dict(lba=struct.unpack_from('<I', data, 2)[0],
                        size=struct.unpack_from('<I', data, 10)[0],
                        directory=bool(data[25] & 2),
                        name=data[33:33 + data[32]].decode('ascii'))

        descriptor = read(16, 2048)
        if descriptor[:7] != b'\x01CD001\x01':
            raise ValueError('Expected a 2048-byte-sector ISO9660 image')
        entries, visited = [], set()

        def walk(directory, prefix=''):
            key = directory['lba'], directory['size']
            if key in visited:
                raise ValueError('Repeated directory extent')
            visited.add(key)
            data = read(*key)
            position = 0
            while position < len(data):
                length = data[position]
                if length == 0:
                    position = (position // 2048 + 1) * 2048
                    continue
                item = record(data[position:position + length])
                position += length
                if item['name'] in ('\x00', '\x01'):
                    continue
                item['path'] = prefix + item['name']
                entries.append(item)
                if item['directory']:
                    walk(item, item['path'] + '/')

        walk(record(descriptor[156:190]))
        boot = next(item for item in entries if item['path'] == 'SYSTEM.CNF;1')
        boot_text = read(boot['lba'], boot['size']).decode('ascii')
        if 'SCUS_974.01' not in boot_text:
            raise ValueError('This workbench expects Hot Shots Golf Fore SCUS-97401')
        selected = [item for item in entries if not item['directory'] and (all_files or
            item['path'] in ('SYSTEM.CNF;1', 'SCUS_974.01;1', 'NTGUI2.ELF;1')
            or item['path'].startswith('ZZBIN/'))]
        extracted = []
        for item in selected:
            data = read(item['lba'], item['size'])
            relative = Path(item['path'].split(';')[0])
            destination = (output / relative).resolve()
            if not destination.is_relative_to(output.resolve()):
                raise ValueError('Unsafe disc path')
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(data)
            details = dict(path=str(relative), size=len(data),
                           sha256=hashlib.sha256(data).hexdigest())
            if data[:4] == b'MWo3' and len(data) >= 64:
                words = struct.unpack('<16I', data[:64])
                details['overlay'] = dict(
                    header_words=[f'0x{word:08X}' for word in words],
                    candidate_load_address=f'0x{words[2]:08X}',
                    payload_sizes_match=64 + words[3] + words[4] == len(data),
                    interpretation='Provisional; verify against the overlay loader')
            extracted.append(details)
            print(relative, len(data))
        (output / 'disc-inventory.json').write_text(json.dumps(entries, indent=2))
        (output / 'manifest.json').write_text(json.dumps(dict(
            iso_size=iso.stat().st_size, boot_configuration=boot_text,
            files=extracted), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--all-files', action='store_true', help='Also extract course, sound and module assets')
    args = parser.parse_args()
    prepare(args.iso, args.out, args.all_files)
