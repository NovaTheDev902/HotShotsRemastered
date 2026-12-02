"""Migrate signed branch conditions emitted by the older 32-bit branch generator."""
import argparse
from pathlib import Path
import re

PATTERN = re.compile(r'(const bool branch_taken_[^=]+=[ \t]*\()GPR_S32'
                     r'(\(ctx,[ \t]*[0-9]+\)[ \t]*[<>]=?[ \t]*0\);)')


def upgrade(text):
    return PATTERN.sub(r'\1GPR_S64\2', text)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('roots', type=Path, nargs='+')
    args = parser.parse_args()
    for root in args.roots:
        changed = []
        for path in root.rglob('*.cpp'):
            old = path.read_text(encoding='utf-8')
            new = upgrade(old)
            if new != old:
                path.write_text(new, encoding='utf-8')
                changed.append(str(path))
        print(root, len(changed), 'files upgraded')
