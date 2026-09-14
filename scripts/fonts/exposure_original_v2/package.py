#!/usr/bin/env python3
"""Package the original family and its review materials into a portable ZIP."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from build import ROOT, DEFAULT_OUT, PREFIX


def package():
    out=DEFAULT_OUT
    archive=out/'ExposureSansOriginal-02.zip'
    allowed={'.ttf','.otf','.woff2','.md','.html','.png','.txt','.json','.plist','.glif','.fea','.designspace'}
    files=[(p,str(p.relative_to(out))) for p in sorted(out.rglob('*')) if p.is_file() and p.suffix in allowed]
    files += [(p,'build-source/'+str(p.relative_to(Path(__file__).parent))) for p in sorted(Path(__file__).parent.rglob('*')) if p.suffix in ('.py','.json')]
    for filename in ['0092-exposure-sans-system-font.rfc.md','0158-derived-typeface-attribution.principle.md','0160-parametric-type-design-and-tournament-evaluation.plan.md']:
        files.append((ROOT/'llp'/filename,'design/'+filename))
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for file,relative in files:
            info=ZipInfo('ExposureSansOriginal-02/'+relative,(2026,9,14,0,0,0))
            info.compress_type=ZIP_DEFLATED;info.external_attr=0o644<<16
            data=file.read_bytes()
            if relative=='README.md':
                data=data.replace(b'../../../scripts/fonts/exposure_original_v2/drawing.py',b'build-source/drawing.py')
                data=data.replace(b'../../../llp/',b'design/')
                data=data.replace(b'[Download the family](ExposureSansOriginal-02.zip) \xc2\xb7\n',b'')
            if relative=='specimen.html':
                data=data.replace(b'<a class="pill" href="ExposureSansOriginal-02.zip" download>Download the family \xe2\x86\x93</a>',b'')
            if relative=='comparisons/index.html':
                data=data.replace(b'<a href="../ExposureSansOriginal-02.zip">Download the family</a>',
                                  b'<a href="../ExposureSansOriginal02-Variable.ttf">Variable TTF</a>')
            z.writestr(info,data)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for style in ['Regular','Medium','Semibold','Bold']:
            for ext in ['ttf','otf','woff2']:
                filename=f'{PREFIX}-{style}.{ext}'
                assert z.read('ExposureSansOriginal-02/'+filename)==(out/filename).read_bytes()
        for ext in ['ttf','woff2']:
            filename=f'{PREFIX}-Variable.{ext}'
            assert z.read('ExposureSansOriginal-02/'+filename)==(out/filename).read_bytes()
    print(json.dumps({'archive':str(archive),'files':len(files),'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__':package()
