#!/usr/bin/env python3
"""Check v17 preservation, v18 sources, desktop/web parity and an isolated v18 source rebuild."""
# @ref LLP 0164#v18-weight-construction-spacing-and-capital-context — delivered sources reproduce delivered fonts

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT/'fonts/exciting/handoff'
V17_HASH = '6d5681681cea56cf2d5487c6ec9135538f02fb15e3aaa85ad9da630a012e4456'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(rebuild=False):
    release = json.loads((OUT/'release-v18.json').read_text())
    assert sha((OUT/'Exciting-v18-sources.zip').read_bytes()) == release['archive_sha256']
    with zipfile.ZipFile(OUT/'Exciting-v18-sources.zip') as z:
        manifest = json.loads(z.read('MANIFEST-v18.json'))
        assert manifest == release['sources']
        for name, expected in manifest.items():
            assert sha(z.read(name)) == expected, name
    for name, expected in release['sources'].items():
        assert sha((ROOT/name).read_bytes()) == expected, name
    # v17 stays exactly as released, with its own archive and manifest.
    preserved = json.loads((OUT/'preserved-v17.json').read_text())
    assert sha((OUT/'Exciting-Black-v17.ttf').read_bytes()) == V17_HASH == release['preserved_v17_sha256']
    assert sha((OUT/'Exciting-v17-sources.zip').read_bytes()) == release['preserved_v17_archive_sha256'] \
        == preserved['archive_sha256']
    for name, expected in preserved['sha256'].items():
        assert sha((ROOT/name).read_bytes()) == expected, name
    ttf = TTFont(OUT/'Exciting-Black-v18.ttf', recalcTimestamp=False)
    web = TTFont(OUT/'Exciting-Black-v18.woff2', recalcTimestamp=False)
    assert ttf.getGlyphOrder() == web.getGlyphOrder()
    assert set(ttf.keys()) == set(web.keys())
    for tag in ttf.keys():
        if tag in {'GlyphOrder', 'head', 'loca', 'glyf'}:
            continue
        assert ttf.getTableData(tag) == web.getTableData(tag), tag
    for name in ttf.getGlyphOrder():
        assert ttf['glyf'][name].getCoordinates(ttf['glyf']) == web['glyf'][name].getCoordinates(web['glyf']), name
    assert (OUT/'Exciting-Black.ttf').read_bytes() == (OUT/'Exciting-Black-v18.ttf').read_bytes()
    if rebuild:
        with tempfile.TemporaryDirectory(prefix='exciting-v18-rebuild-') as temporary:
            directory = Path(temporary)
            with zipfile.ZipFile(OUT/'Exciting-v18-sources.zip') as z:
                z.extractall(directory)
            subprocess.run([sys.executable, '-u', 'scripts/fonts/exciting/build_exciting.py', 'all',
                            '--id', 'archive-rebuild', '--report', str(directory/'build-report.json')],
                           check=True, cwd=directory)
            build = directory/'fonts/exciting/build/archive-rebuild'
            assert (build/'Exciting-Regular.ttf').read_bytes() == (OUT/'Exciting-Black-v18.ttf').read_bytes()
            original = directory/'fonts/exciting/handoff/Exciting-Black.ufo'
            generated = build/'Exciting-Regular.ufo'
            original_files = {p.relative_to(original): p.read_bytes() for p in original.rglob('*') if p.is_file()}
            generated_files = {p.relative_to(generated): p.read_bytes() for p in generated.rglob('*') if p.is_file()}
            assert original_files == generated_files, 'generated UFO differs from archive'
    print('PASS: v17 preservation; v18 source hashes, desktop/web tables and outlines, canonical font'
          + ('; isolated source archive rebuild is byte-identical for TTF and UFO' if rebuild else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild', action='store_true')
    check(parser.parse_args().rebuild)
