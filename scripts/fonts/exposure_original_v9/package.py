#!/usr/bin/env python3
"""Package the independent Original 09 candidate, sources and compiler."""
import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from build import DEFAULT_OUT, PREFIX, STYLES


def package():
    out=DEFAULT_OUT
    validation=json.loads((out/'validation.json').read_text())
    assert all(v['status']=='PASS'for v in validation['styles'].values())
    assert validation['small_size_counters']['status']=='PASS'
    assert validation['reproducibility'].startswith('PASS:')
    for r in ('source-validation.json','revision-validation.json','fontbakery-summary.json'):
        assert (out/r).is_file(),r
    packages=['fonttools','ufoLib2','ufo2ft','fontMath','skia-pathops','ttfautohint-py',
              'fontbakery','uharfbuzz','freetype-py','Pillow','brotli']
    versions={n:importlib.metadata.version(n)for n in packages}
    (out/'toolchain.json').write_text(json.dumps({'python':platform.python_version(),
        'platform':platform.platform(),'packages':versions},indent=2)+'\n')
    (out/'requirements-rebuild.txt').write_text('\n'.join(f'{n}=={v}'for n,v in versions.items())+'\n')
    for p in out.glob('fontbakery-*.txt'):
        p.write_text('\n'.join(line.rstrip()for line in p.read_text().splitlines())+'\n')
    for style in STYLES:
        assert hashlib.sha256((out/f'{PREFIX}-{style}.ttf').read_bytes()).hexdigest()==validation['styles'][style]['sha256']
    files={str(p.relative_to(out)):p.read_bytes()for p in sorted(out.rglob('*'))
        if p.is_file()and p.suffix not in ('.zip','.pyc')and p.name!='delivery-manifest.json'}
    files.update({'build-source/'+p.name:p.read_bytes()for p in sorted(Path(__file__).parent.glob('*.py'))})
    manifest={'family':'Exposure Sans Original 09','version':'0.009','font_binaries':28,
        'mapped_characters_per_style':1107,'canonical_sources':'Four integer-coordinate UFO masters and two designspaces.',
        'files_sha256':{n:hashlib.sha256(b).hexdigest()for n,b in files.items()},
        'limits':'Aesthetic candidate; no physical-device or native-reader acceptance. Product baseline is unchanged.'}
    (out/'delivery-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    files['delivery-manifest.json']=(out/'delivery-manifest.json').read_bytes()
    archive=out/'ExposureSansOriginal-09.zip'
    with ZipFile(archive,'w',ZIP_DEFLATED,compresslevel=9)as z:
        for name,data in files.items():
            info=ZipInfo('ExposureSansOriginal-09/'+name,(2026,9,29,0,0,0))
            info.compress_type=ZIP_DEFLATED;info.external_attr=0o644<<16
            z.writestr(info,data)
    with ZipFile(archive)as z:
        assert z.testzip()is None
        for name,data in files.items():assert z.read('ExposureSansOriginal-09/'+name)==data,name
    print(json.dumps({'archive':str(archive),'bytes':archive.stat().st_size,'files':len(files),
        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()},indent=2))


if __name__=='__main__':package()
