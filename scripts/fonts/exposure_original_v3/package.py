#!/usr/bin/env python3
"""Package the family, canonical UFOs, compiler and recorded review evidence."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from build import ROOT, DEFAULT_OUT, PREFIX, STYLES


def package():
    out=DEFAULT_OUT
    # Remove terminal padding from display reports; the structured FontBakery
    # reports and raw model-response JSON remain unchanged.
    display_reports=list(out.glob('fontbakery-*.txt'))+list((out/'reviews').glob('round-*/claude-review.md'))
    for p in display_reports:
        p.write_text('\n'.join(line.rstrip() for line in p.read_text().splitlines())+'\n')
    validation=json.loads((out/'validation.json').read_text())
    assert all(v['status']=='PASS' for v in validation['styles'].values())
    assert validation['small_size_counters']['status']=='PASS'
    assert validation['reproducibility'].startswith('PASS:')
    bakery={}
    for kind in ['ttf','otf','variable']:
        report=json.loads((out/f'fontbakery-{kind}.json').read_text())
        counts=report['result']
        assert not counts.get('FAIL',0) and not counts.get('ERROR',0),(kind,counts)
        bakery[kind]=counts
    (out/'fontbakery-summary.json').write_text(json.dumps(bakery,indent=2)+'\n')
    packages=['fonttools','ufoLib2','ufo2ft','fontMath','skia-pathops','ttfautohint-py',
              'fontbakery','uharfbuzz','freetype-py','Pillow','brotli']
    versions={name:importlib.metadata.version(name) for name in packages}
    (out/'toolchain.json').write_text(json.dumps({'python':platform.python_version(),
        'platform':platform.platform(),'packages':versions},indent=2)+'\n')
    binaries=[out/f'{PREFIX}-{s}.{ext}' for s in STYLES for ext in ['ttf','otf','woff2']]
    binaries += [out/f'{PREFIX}-{v}.{ext}' for v in ['Variable','Italic-Variable'] for ext in ['ttf','woff2']]
    assert len(binaries)==28 and all(p.is_file() for p in binaries)
    for style in STYLES:
        assert hashlib.sha256((out/f'{PREFIX}-{style}.ttf').read_bytes()).hexdigest()==validation['styles'][style]['sha256']
    allowed={'.ttf','.otf','.woff2','.md','.html','.png','.txt','.json','.plist','.glif','.fea','.designspace'}
    files=[(p,str(p.relative_to(out))) for p in sorted(out.rglob('*'))
           if p.is_file() and p.suffix in allowed and p.name!='delivery-manifest.json']
    files += [(p,'build-source/'+p.name) for p in sorted(Path(__file__).parent.glob('*.py'))]
    files.append((ROOT/'scripts/fonts/requirements.txt','build-source/requirements.txt'))
    for name in ['0092-exposure-sans-system-font.rfc.md','0158-derived-typeface-attribution.principle.md',
                 '0160-parametric-type-design-and-tournament-evaluation.plan.md']:
        files.append((ROOT/'llp'/name,'design/'+name))
    payload={name:p.read_bytes() for p,name in files}
    # The extracted specimen already sits beside the fonts; avoid a dead link
    # to its own containing ZIP. Frozen review inputs remain byte-exact.
    payload['README.md']=payload['README.md'].replace(
        b'[Download](ExposureSansOriginal-03.zip)',b'[Rebuild the fonts](REBUILD.md)')
    payload['specimen.html']=payload['specimen.html'].replace(
        '<a class="pill" href="ExposureSansOriginal-03.zip" download>Download the family ↓</a>'.encode(),b'')
    payload['comparisons/index.html']=payload['comparisons/index.html'].replace(
        b'<a href="../ExposureSansOriginal-03.zip">Download the family</a>',
        b'<a href="../ExposureSansOriginal03-Variable.ttf">Upright variable TTF</a>')
    manifest={'family':'Exposure Sans Original 03','version':'0.003','font_binaries':28,
        'mapped_characters_per_style':validation['styles']['Regular']['mapped_characters'],
        'canonical_sources':'Four integer UFO masters and two designspaces.',
        'files_sha256':{name:hashlib.sha256(p.read_bytes()).hexdigest() for p,name in files},
        'archive_files_sha256':{name:hashlib.sha256(data).hexdigest() for name,data in payload.items()},
        'archive_document_rewrites':'Remove enclosing-ZIP links from root README, specimen and comparisons page. Font/source/review bytes are unchanged.',
        'limits':'Candidate delivery. No optical-size axis, all-extended-Cyrillic parity, native-reader acceptance or physical-device photo pass. V2 remains embedded.'}
    (out/'delivery-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    files.append((out/'delivery-manifest.json','delivery-manifest.json'))
    payload['delivery-manifest.json']=(out/'delivery-manifest.json').read_bytes()
    archive=out/'ExposureSansOriginal-03.zip'
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=9) as z:
        for file,relative in files:
            info=ZipInfo('ExposureSansOriginal-03/'+relative,(2026,9,14,0,0,0))
            info.compress_type=ZIP_DEFLATED;info.external_attr=0o644<<16
            z.writestr(info,payload[relative])
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for file,relative in files:
            assert z.read('ExposureSansOriginal-03/'+relative)==payload[relative],relative
    print(json.dumps({'archive':str(archive),'files':len(files),'bytes':archive.stat().st_size,
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__':package()
