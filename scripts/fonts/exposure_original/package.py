#!/usr/bin/env python3
"""Package the original family and its review materials into a portable ZIP."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from build import ROOT, DEFAULT_OUT


def package():
    out=DEFAULT_OUT
    archive=out/'ExposureSansOriginal-01.zip'
    allowed={'.ttf','.otf','.woff2','.md','.html','.png','.txt','.json','.plist','.glif','.fea'}
    files=[(p,str(p.relative_to(out))) for p in sorted(out.rglob('*')) if p.is_file() and p.suffix in allowed]
    files += [(p,'build-source/'+p.name) for p in sorted(Path(__file__).parent.glob('*.py'))]
    for filename in ['0092-exposure-sans-system-font.rfc.md','0158-derived-typeface-attribution.principle.md']:
        files.append((ROOT/'llp'/filename,'design/'+filename))
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for file,relative in files:
            info=ZipInfo('ExposureSansOriginal-01/'+relative,(2026,9,14,0,0,0))
            info.compress_type=ZIP_DEFLATED;info.external_attr=0o644<<16
            data=file.read_bytes()
            if relative=='README.md':
                data=data.replace(b'../../../scripts/fonts/exposure_original/drawing.py',b'build-source/drawing.py')
                data=data.replace(b'../../../llp/',b'design/')
            z.writestr(info,data)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for style in ['Regular','Medium','Semibold','Bold']:
            for ext in ['ttf','otf','woff2']:
                filename=f'ExposureSansOriginal-{style}.{ext}'
                assert z.read('ExposureSansOriginal-01/'+filename)==(out/filename).read_bytes()
    print(json.dumps({'archive':str(archive),'files':len(files),'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__':package()
