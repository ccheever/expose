"""Preserve identical 1x/2x product scenes and a native-size phone comparison."""
# @ref LLP 0092#original-02-optical-masters — the actual compositor is the deciding context
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image,ImageDraw
from build import ROOT,DEFAULT_OUT,PREFIX


def main():
    out=DEFAULT_OUT/'comparisons';out.mkdir(exist_ok=True)
    candidates={'original-01':ROOT/'fonts/exposure-sans/original',
        'v2':ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf',
        'original-02':DEFAULT_OUT/f'{PREFIX}-Variable.ttf'}
    with tempfile.TemporaryDirectory(prefix='exposure02-product-') as td:
        for name,font in candidates.items():
            folder=Path(td)/name
            subprocess.run(['cargo','run','--quiet','--locked','-p','expose-backend-headless','--features','font-harness',
                '--example','render_font_versions','--',str(folder),str(font)],cwd=ROOT,check=True)
            dest=out if name=='original-02' else out/'before';dest.mkdir(exist_ok=True)
            for p in folder.glob('*.ppm'):
                Image.open(p).save(dest/(name+'-'+p.stem.replace('trial-','')+'.png'),optimize=True)
    for theme in ['light','dark']:
        im=Image.new('RGB',(1312,657),'#e8eae5');d=ImageDraw.Draw(im)
        for i,(name,label) in enumerate([('original-01','Original 01'),('original-02','Original 02'),('v2','Exposure Sans V2')]):
            x=16+i*432;p=(out if name=='original-02' else out/'before')/f'{name}-{theme}-1x.png'
            im.paste(Image.open(p).crop((0,0,416,530)),(x,51));d.text((x+22,22),label,fill='#29362e')
        d.text((36,604),'Identical product scene. Native 1x pixels. Original 02 is rendered from the variable font.',fill='#29362e')
        d.text((36,630),'V2 derives from Inter, by Rasmus Andersson and The Inter Project Authors. Copyright 2016. SIL OFL 1.1.',fill='#546256')
        im.save(out/f'phone-comparison-{theme}-1x.png')
    inputs=[p for p in candidates.values() if p.is_file()]+list(candidates['original-01'].glob('*.ttf'))
    record={'comparison':'Same preserved versions scenes, layout, colors, requested weights, logical sizes, and compositor.',
        'scales':[1,2],'font_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        'images_sha256':{str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*.png')}}
    (out/'renders.json').write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':main()
