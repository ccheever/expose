#!/usr/bin/env python3
"""Rebuild preserved v8 without editing its original source snapshot."""
import argparse
from pathlib import Path
import sys

ARCHIVE = Path(__file__).resolve().parent
ROOT = ARCHIVE.parents[3]
sys.path.insert(0, str(ARCHIVE / 'source'))
import build

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ARCHIVE):
        parser.error('Choose an output outside the preserved archive.')
    # The exact source was originally under scripts/fonts/exciting_lilt. Its
    # repository LICENSE lookup must keep that original meaning when archived.
    build.ROOT = ROOT
    build.build(args.out)
