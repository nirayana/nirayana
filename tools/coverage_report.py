# SPDX-License-Identifier: MIT
"""Report exact sizes, hashes and common native TDB coverage for supplied kernels."""
import argparse
import hashlib
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'python'))
from nirayana import Ephemeris

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernels',type=Path,nargs='+');args=parser.parse_args()
    print('| Kernel | Bytes | SHA-256 | Native supported TDB range |\n| --- | ---: | --- | --- |')
    for path in args.kernels:
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        eph=Ephemeris(path)
        print(f'| {path.name} | {path.stat().st_size:,} | `{digest}` | {eph.coverage.description} |')
