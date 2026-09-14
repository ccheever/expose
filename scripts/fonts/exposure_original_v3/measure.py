"""Reproduce the review's design-unit measurements and matched reference settings."""
from __future__ import annotations
import json
from pathlib import Path
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.misc.bezierTools import solveCubic
from build import ROOT,DEFAULT_OUT,PREFIX
from edit_geometry import curves
sys.path.insert(0,str(ROOT/'scripts/fonts/exciting'))
import gates


def scan(font,ch,coordinate,axis=1,location=None):
    if location:
        import pathops
        outline=pathops.Path();font.getGlyphSet(location=location)[font.getBestCmap()[ord(ch)]].draw(outline.getPen())
    else:outline=gates._glyph_path(font,font.getBestCmap()[ord(ch)])
    hits=[]
    for contour in curves(outline):
        for seg in contour:
            v=[pt[axis] for pt in seg]
            roots=solveCubic(-v[0]+3*v[1]-3*v[2]+v[3],3*v[0]-6*v[1]+3*v[2],-3*v[0]+3*v[1],v[0]-coordinate)
            for t in roots:
                if 0<=t<1:
                    values=[pt[1-axis] for pt in seg]
                    x=sum(a*b for a,b in zip(values,[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3]))
                    if not any(abs(x-q)<.001 for q in hits):hits.append(x)
    return sorted(hits)


def measurements(font):
    upm=font['head'].unitsPerEm;n=scan(font,'n',upm*.25);e=scan(font,'e',upm*.30,axis=0)
    return {'x_height_em':font['OS/2'].sxHeight/upm,'vertical_stem_em':(n[1]-n[0])/upm,
        'e_crossbar_em':(e[3]-e[2])/upm,'n_counter_em':(n[2]-n[1])/upm,
        'n_advance_em':font['hmtx'][font.getBestCmap()[ord('n')]][0]/upm,
        'word_space_em':font['hmtx'][font.getBestCmap()[32]][0]/upm,
        'hhea_line_em':(font['hhea'].ascent-font['hhea'].descent+font['hhea'].lineGap)/upm}


def main():
    reference=TTFont(ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf');report={};matched={}
    for style,w in [('Regular',400),('Bold',700)]:
        old=TTFont(ROOT/f'fonts/exposure-sans/original-02/ExposureSansOriginal02-{style}.ttf')
        new=TTFont(DEFAULT_OUT/f'{PREFIX}-{style}.ttf')
        v2=instantiateVariableFont(reference,{'wght':w,'opsz':14},inplace=False)
        a,b,c=measurements(old),measurements(new),measurements(v2)
        report[style]={'original02':a,'original03':b,'v2':c}
        scale=b['x_height_em']/c['x_height_em'];target=b['vertical_stem_em']/scale
        lo,hi=300.,800.
        # V2 master geometry is the reference only; none enters our build.
        for _ in range(12):
            mid=(lo+hi)/2
            upm=reference['head'].unitsPerEm
            n=scan(reference,'n',upm*.25,location={'wght':mid,'opsz':14})
            stem=(n[1]-n[0])/upm
            if stem<target:lo=mid
            else:hi=mid
        matched[str(w)]={'size_scale':scale,'reference_weight':round((lo+hi)/2,3),'optical_size':14,
            'match':'x-height and vertical n stem, not a claim of matched reading performance'}
    out={'measurements':report,'matched_v2_settings':matched}
    (DEFAULT_OUT/'measurements.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))


if __name__=='__main__':main()
