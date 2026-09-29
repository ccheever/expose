#!/usr/bin/env python3
"""Check preservation, desktop/web parity and an isolated v17 source rebuild."""
# @ref LLP 0164#v17-optical-finish-and-portable-latin — delivered sources reproduce delivered fonts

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


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(rebuild=False):
    release = json.loads((OUT/'release-v17.json').read_text())
    assert sha((OUT/'Exciting-v17-sources.zip').read_bytes()) == release['archive_sha256']
    for version in (16, 17):
        with zipfile.ZipFile(OUT/f'Exciting-v{version}-sources.zip') as z:
            manifest = json.loads(z.read(f'MANIFEST-v{version}.json'))
            files = manifest['sha256'] if version == 16 else manifest
            for name, expected in files.items():
                assert sha(z.read(name)) == expected, (version, name)
    for name, expected in release['sources'].items():
        assert sha((ROOT/name).read_bytes()) == expected, name
    old_hash = '5cbc7534cf98adabff72b3b4aeb10dd19be75453e810295061d0bfb5b1bb9b57'
    assert sha((OUT/'Exciting-Black-v16.ttf').read_bytes()) == old_hash
    assert release['preserved_v16_sha256'] == old_hash
    ttf = TTFont(OUT/'Exciting-Black-v17.ttf', recalcTimestamp=False)
    web = TTFont(OUT/'Exciting-Black-v17.woff2', recalcTimestamp=False)
    assert ttf.getGlyphOrder() == web.getGlyphOrder()
    assert set(ttf.keys()) == set(web.keys())
    for tag in ttf.keys():
        if tag in {'GlyphOrder', 'head', 'loca', 'glyf'}:
            continue
        assert ttf.getTableData(tag) == web.getTableData(tag), tag
    for name in ttf.getGlyphOrder():
        assert ttf['glyf'][name].getCoordinates(ttf['glyf']) == web['glyf'][name].getCoordinates(web['glyf']), name
    assert (OUT/'Exciting-Black.ttf').read_bytes() == (OUT/'Exciting-Black-v17.ttf').read_bytes()
    if rebuild:
        with tempfile.TemporaryDirectory(prefix='exciting-v17-rebuild-') as temporary:
            directory = Path(temporary)
            with zipfile.ZipFile(OUT/'Exciting-v17-sources.zip') as z:
                z.extractall(directory)
            subprocess.run([sys.executable, '-u', 'scripts/fonts/exciting/build_exciting.py', 'all',
                            '--id', 'archive-rebuild', '--report', str(directory/'build-report.json')],
                           check=True, cwd=directory)
            build = directory/'fonts/exciting/build/archive-rebuild'
            assert (build/'Exciting-Regular.ttf').read_bytes() == (OUT/'Exciting-Black-v17.ttf').read_bytes()
            original = directory/'fonts/exciting/handoff/Exciting-Black.ufo'
            generated = build/'Exciting-Regular.ufo'
            original_files = {p.relative_to(original): p.read_bytes() for p in original.rglob('*') if p.is_file()}
            generated_files = {p.relative_to(generated): p.read_bytes() for p in generated.rglob('*') if p.is_file()}
            assert original_files == generated_files, 'generated UFO differs from archive'
    print('PASS: v16 preservation; v17 source hashes, desktop/web tables and outlines, canonical font'
          + ('; isolated source archive rebuild is byte-identical for TTF and UFO' if rebuild else ''))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuild', action='store_true')
    check(parser.parse_args().rebuild)
