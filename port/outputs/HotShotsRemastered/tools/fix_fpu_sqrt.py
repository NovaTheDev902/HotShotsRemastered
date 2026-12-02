"""Correct SQRT.S in an existing staged translation.

The R5900 encodes SQRT.S fd, ft with the source in the ft field (bits 16-20); the fs field
is unused and normally 0. Translations made before the fix in ps2xRecomp's
fpu_translator.cpp read fs, so every square root of a register other than f0 used f0
instead. This rewrites those statements in place, using the instruction word in the
comment above each one. Running it again changes nothing.
"""
import argparse
from pathlib import Path
import re

COMMENT = re.compile(r'^\s*// 0x([0-9a-f]+): 0x([0-9a-f]+)\b')
SQRT = re.compile(r'(ctx->f\[(\d+)\] = FPU_SQRT_S\(ctx->f\[)(\d+)(\]\);)')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('staged', type=Path, help='Staged translation folder')
    a = p.parse_args()
    changed = files = 0
    for path in a.staged.rglob('*.cpp'):
        text = path.read_text(encoding='utf-8', errors='surrogateescape')
        if 'FPU_SQRT_S' not in text:
            continue
        lines = text.split('\n')
        word = None
        dirty = False
        for i, line in enumerate(lines):
            match = COMMENT.match(line)
            if match:
                word = int(match.group(2), 16)
                continue
            if word is None or 'FPU_SQRT_S' not in line:
                continue
            if word >> 26 != 0x11 or (word >> 21) & 31 != 0x10 or word & 63 != 4:
                continue
            ft, fd = (word >> 16) & 31, (word >> 6) & 31
            sqrt = SQRT.search(line)
            if not sqrt or int(sqrt.group(2)) != fd:
                raise SystemExit(f'{path.name}:{i + 1}: unexpected SQRT.S statement: {line.strip()}')
            if int(sqrt.group(3)) != ft:
                lines[i] = line[:sqrt.start()] + f'{sqrt.group(1)}{ft}{sqrt.group(4)}' + line[sqrt.end():]
                changed += 1
                dirty = True
        if dirty:
            path.write_text('\n'.join(lines), encoding='utf-8', errors='surrogateescape')
            files += 1
    print(f'{changed} SQRT.S statements corrected in {files} files')


if __name__ == '__main__':
    main()
