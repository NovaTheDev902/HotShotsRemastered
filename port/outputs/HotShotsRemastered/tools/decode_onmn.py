"""Decode ONMN code into a separate analysis image using its original transforms.

The game still loads the original overlay at runtime. Its original transformation
routines remain compiled and continue updating guest memory on entry/return.
This file only provides the plaintext instruction map to the static recompiler.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

BASE = 0x55FB80
EXPECTED_SHA256 = '683f998e40599bebe0957a17deb28254f0b4b6130957dfadc1699115869f5702'
MASK = 0xFFFFFFFF


def rol(value, bits):
    return ((value << bits) | (value >> (32-bits))) & MASK


def permutation(value):
    return ((value & 255) << 16 | (value >> 8 & 255) |
            (value & 0xFF0000) << 8 | (value >> 16 & 0xFF00))


def inverse_permutation(value):
    return ((value & 255) << 8 | (value >> 8 & 0xFF0000) |
            (value >> 16 & 255) | (value & 0xFF00) << 16)


def transform(value, operation):
    # Recovered from the function table at 0x006230A8.
    if operation == 0: return value ^ 0x09F8ED17
    if operation == 1: return value ^ 0xA95128C3
    if operation == 2: return rol(value, 19)
    if operation == 3: return rol(value, 24)
    if operation == 4: return inverse_permutation(value)
    if operation == 5: return rol(value ^ 0x09F8ED17, 19)
    if operation == 6: return rol(inverse_permutation(value) ^ 0xA95128C3, 24)
    if operation == 7: return inverse_permutation(rol(value ^ 0x09F8ED17, 11))
    raise ValueError('Unknown transformation')


def inverse_transform(value, operation):
    if operation in (0, 1): return transform(value, operation)
    if operation == 2: return rol(value, 13)
    if operation == 3: return rol(value, 8)
    if operation == 4: return permutation(value)
    if operation == 5: return rol(value, 13) ^ 0x09F8ED17
    if operation == 6: return permutation(rol(value, 8) ^ 0xA95128C3)
    if operation == 7: return rol(permutation(value), 21) ^ 0x09F8ED17
    raise ValueError('Unknown transformation')


def decode(source, output):
    original = source.read_bytes()
    if hashlib.sha256(original).hexdigest() != EXPECTED_SHA256:
        raise ValueError('This decoder is verified only for the SCUS-97401 ONMN image')
    data = bytearray(original)
    def word(address): return struct.unpack_from('<I', original, address-BASE)[0]
    records = []
    ranges = []
    expected_count = 0
    for routine, metadata in [(0x6012E0,0x600A40),(0x5C7580,0x5C8660)]:
        count = word(metadata)
        expected_count += count
        table = {}
        for index in range(count):
            tag = word(metadata+4+8*index)
            offset = word(metadata+8+8*index)
            descriptor = metadata+4 + 8*count + offset
            bias, skip_count = word(descriptor), word(descriptor+4)
            skips = {word(descriptor+8+4*i) for i in range(skip_count)}
            table[tag] = bias, skips
        for offset in range(64, len(original)-64, 4):
            if struct.unpack_from('<I', original, offset)[0] != (0x0C000000 | (routine >> 2)):
                continue
            high, low = struct.unpack_from('<2I',original,offset-16)
            if high >> 16 != 0x3C04 or low >> 16 != 0x2484:
                continue
            immediate = low & 0xFFFF
            if immediate & 0x8000: immediate -= 0x10000
            body = ((high & 0xFFFF) << 16) + immediate
            if body-BASE < 20 or body-BASE >= len(original): continue
            state, key, tag, encoded_size, padding = struct.unpack_from('<5I', original, body-BASE-20)
            if state != 0 or padding != 0 or tag not in table:
                continue
            size = encoded_size ^ key
            if size == 0 or size % 4 or body-BASE+size > len(original):
                raise ValueError('Invalid protected-body length')
            if any(body < end and body+size > start for start, end in ranges):
                raise ValueError('Overlapping protected bodies')
            ranges.append((body,body+size))
            bias, skips = table[tag]
            sequence = [(key >> (4*i)) & 7 for i in range((key >> 28 & 7) or 5)]
            changed = 0
            for delta in range(0,size,4):
                if bias+delta in skips: continue
                address = body+delta
                initial = word(address)
                result = initial
                for operation in sequence: result = transform(result,operation)
                check = result
                for operation in reversed(sequence): check = inverse_transform(check,operation)
                if check != initial: raise ValueError('Transformation round-trip mismatch')
                struct.pack_into('<I',data,address-BASE,result)
                changed += initial != result
            records.append(dict(call=f'0x{BASE+offset:08X}',body=f'0x{body:08X}',size=size,
                                key=f'0x{key:08X}',tag=f'0x{tag:08X}',operations=sequence,
                                skipped_offsets=len(skips),changed_words=changed))
    if len(records) != expected_count:
        raise ValueError(f'Expected {expected_count} protected functions, found {len(records)}')
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(data)
    report = dict(source_sha256=EXPECTED_SHA256,decoded_sha256=hashlib.sha256(data).hexdigest(),
                  purpose='Analysis only; original overlay is loaded at runtime',functions=records)
    output.with_suffix('.json').write_text(json.dumps(report,indent=2))
    print('Decoded',len(records),'protected functions;',sum(r['changed_words'] for r in records),'modified words')


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args();decode(args.source,args.output)
