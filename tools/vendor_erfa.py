# SPDX-License-Identifier: MIT
"""Select unchanged routines from the already downloaded pinned ERFA source."""
import argparse
import hashlib
from pathlib import Path
import re

ROOTS = ('ab', 'ld', 'pfw06', 'fw2m', 'nut06a', 'obl06', 'p06e', 'faom03')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--milestone', choices=('M2', 'M3'), default='M2')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    selected = set()
    def include(name):
        if name in selected:
            return
        path = args.source / (name + '.c')
        content = path.read_bytes()
        selected.add(name)
        code = re.sub(r'/\*.*?\*/', '', content.decode(), flags=re.S)
        for dependency in re.findall(r'\bera([A-Z][A-Za-z0-9]*)\s*\(', code):
            include(dependency.lower())
        (root / 'Sources/CERFA' / path.name).write_bytes(content)
    for name in ROOTS + (('gmst06', 'gst06a') if args.milestone == 'M3' else ()):
        include(name)
    lines = [f'# {args.milestone} ERFA inventory', '',
             'All files below are unchanged from ERFA 2.0.1, commit',
             '`9915ba38c9365f8b0738269b8c2ac1fdd5f8dee3`, BSD-3-Clause.',
             'Obtained from the official pinned GitHub release archive; no clone.',
             'Existing headers, licence and dtdb remain unchanged. bridge.c/bridge.h',
             'are original MIT adapters, not vendored ERFA routines.', '',
             '| File | SHA-256 |', '| --- | --- |']
    for name in sorted(selected):
        path = root / 'Sources/CERFA' / (name + '.c')
        lines.append(f'| {path.name} | {hashlib.sha256(path.read_bytes()).hexdigest()} |')
    (root / f'docs/PROVENANCE-ERFA-{args.milestone}.md').write_text('\n'.join(lines)+'\n')
    print(f'{len(selected)} unchanged routines')


if __name__ == '__main__':
    main()
