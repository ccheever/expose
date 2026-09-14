"""Blinded, order-swapped small-text comparisons through the product rasterizer.

The identity key is deliberately outside blind/. Raw judge responses are kept.
"""
# @ref LLP 0160#the-tournament — abstention, identical controls and held-out material
from __future__ import annotations
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import subprocess
import tempfile

from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
from build import ROOT,DEFAULT_OUT,PREFIX

TRAIN=[
    'Mobile data   Personal hotspot   Connections',
    'A new message from Avery. Your list is ready.',
    'We can leave after lunch and walk by the river.',
]
HELDOUT=[
    'The last train leaves at 7:42. Bring a little',
    'time to read, a warm coat, and a book for Billy.',
    'billie@fieldnotes.email   €24.80   Storage: 89%',
]
HELDOUT2=[
    'Your order is confirmed. Delivery on Friday.',
    'Quiet mornings, warm coffee, ordinary errands.',
    'Illinois  minimum  little   9:31   72%   ½ cup',
]
QUESTIONS={
    'invisibility':'Which stays less noticeable while remaining easy to read?',
    'wordshape':'Which has clearer word shapes at the smallest size?',
    'color':'Which has more even text color without weak or clogged patches?',
    'openness':'Which keeps c, e, s, a and the joins open and distinguishable?',
}


def make_round(out,fonts,pairs,strings=TRAIN,sizes=(12,14,16),weights=(400,),seed=260914):
    out.mkdir(parents=True,exist_ok=True);blind=out/'blind';blind.mkdir(exist_ok=True)
    binary=ROOT/'target/debug/font_harness'
    font_metrics={};axes={}
    for name,config in fonts.items():
        f=TTFont(config['font']);font_metrics[name]=(f['hhea'].ascent/f['head'].unitsPerEm)
        axes[name]=[a.axisTag for a in f['fvar'].axes] if 'fvar' in f else []
    with tempfile.TemporaryDirectory(prefix='exposure02-ballots-') as td:
        temp=Path(td);jobs=[];keys=[]
        for name,config in fonts.items():
            for theme,weight,size,index in itertools.product(('dark','light'),weights,sizes,range(len(strings))):
                actual_size=size*config.get('size_scale',1)
                delta=size-actual_size*font_metrics[name]
                frac=delta-math.floor(delta)
                file=config.get('files_by_weight',{}).get(str(weight),config['font'])
                job={'font':str(file),'text':strings[index],'size_px':actual_size,
                     'polarity':theme,'padding_px':12,'origin_y_px':frac,
                     'out':str(temp/f'{len(jobs)}.ppm')}
                if 'wght' in axes[name]:job['weight']=config.get('weight_map',{}).get(str(weight),weight)
                if 'opsz' in axes[name]:job['optical_size']=14
                jobs.append(job);keys.append((name,theme,weight,size,index,math.floor(delta)))
        (temp/'jobs.json').write_text(json.dumps({'jobs':jobs}))
        result=subprocess.run([str(binary),'--batch',str(temp/'jobs.json')],capture_output=True,text=True)
        if result.returncode:raise RuntimeError(result.stderr)
        images={key[:5]:(Image.open(job['out']).copy(),key[5]) for key,job in zip(keys,jobs)}
        for key,(im,dy) in images.items():
            assert im.convert('L').getextrema()[1]-im.convert('L').getextrema()[0]>64,('blank raster',key)
        line_step=32 if max(sizes)>16 else 27
        row_h=20+len(strings)*line_step;blocks=len(sizes)*len(weights)*2
        columns={}
        label_font=ImageFont.load_default()
        for name in fonts:
            col=Image.new('RGB',(510,row_h*blocks),'#eeeeeb');d=ImageDraw.Draw(col)
            for block,(theme,weight,size) in enumerate(itertools.product(('dark','light'),weights,sizes)):
                y=block*row_h;d.text((12,y+5),f'{size}px / {weight}',font=label_font,fill='#555b57')
                bg='white' if theme=='dark' else 'black'
                d.rectangle((0,y+20,509,y+row_h-1),fill=bg)
                for index in range(len(strings)):
                    im,dy=images[name,theme,weight,size,index]
                    assert im.width<=510,(name,size,im.width)
                    # Crop only the constant padding; pixels are never scaled.
                    im=im.crop((0,6,im.width,min(im.height,6+line_step)))
                    col.paste(im,(0,y+20+index*line_step+dy))
            columns[name]=col
        presentations=[];rng=random.Random(seed);orders=[]
        for i,(left,right) in enumerate(pairs):
            orders.extend([(f'p{i:02d}',left,right,'AB'),(f'p{i:02d}',right,left,'BA')])
        rng.shuffle(orders)
        for i,(pair,left,right,order) in enumerate(orders):
            pres=f'pres-{i:03d}';im=Image.new('RGB',(1044,row_h*blocks+30),'#eeeeeb');d=ImageDraw.Draw(im)
            d.text((12,9),'A',font=label_font,fill='#303730');d.text((546,9),'B',font=label_font,fill='#303730')
            im.paste(columns[left],(0,30));im.paste(columns[right],(534,30));im.save(blind/f'{pres}.png')
            presentations.append({'pres_id':pres,'pair_id':pair,'left':left,'right':right,'order':order,'image':f'blind/{pres}.png'})
    record={'round':out.name,'questions':QUESTIONS,'presentations':presentations,'strings':strings,'sizes':sizes,'weights':weights,
        'fonts':{name:{**c,'font':str(c['font']),'sha256':hashlib.sha256(Path(c['font']).read_bytes()).hexdigest()} for name,c in fonts.items()},
        'rendering':'Native product rasterizer, same baseline and subpixel phase, no scaling of pixels, opsz14 for reference, two polarities.',
        'harness_sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}
    (out/'ballots.json').write_text(json.dumps(record,indent=2,default=str)+'\n')
    (blind/'INSTRUCTIONS.txt').write_text(
        'Judge each pres-NNN.png independently. A is left; B is right. Images are native-size product rasterization. '
        'Compare both polarities and all sizes. Zoom/crop with nearest-neighbor enlargement when needed; do not infer identities. '
        'Return A, B or TIE for every question. TIE is encouraged if the visible difference is not reliable. '
        'There are identical-image controls and a deliberately degraded attention check. Do not favor larger or darker automatically. '
        'Save a JSON object keyed by pres-NNN, each value mapping invisibility, wordshape, color, openness to '
        '{"winner":"A|B|TIE","evidence":"brief visible evidence"}.\n'+json.dumps(QUESTIONS,indent=2)+'\n')
    print(out,len(presentations),'presentations')


def ladder():
    fonts={f'h{height}':{'font':(DEFAULT_OUT if height==535 else Path('/tmp/exposure02-ladder')/str(height))/f'{PREFIX}-Variable.ttf'}
           for height in (520,527,535,542,550)}
    fonts.update({'v2':{'font':ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf'},
        'original01':{'font':ROOT/'fonts/exposure-sans/original/ExposureSansOriginal-Regular.ttf'},
        'degraded':{'font':DEFAULT_OUT/f'{PREFIX}-Variable.ttf','size_scale':.72}})
    pairs=list(zip(['h520','h527','h535','h542'],['h527','h535','h542','h550']))
    pairs += [(f'h{h}','v2') for h in (520,527,535,542,550)]
    pairs += [('original01','v2'),('h535','h535'),('degraded','h535')]
    make_round(DEFAULT_OUT/'evaluation/x-height',fonts,pairs)


def heldout():
    matched=json.loads((DEFAULT_OUT/'measurements.json').read_text())['matched_v2_settings']
    fonts={'original02':{'font':DEFAULT_OUT/f'{PREFIX}-Variable.ttf'},
        'v2':{'font':ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf'},
        'original01':{'font':ROOT/'fonts/exposure-sans/original/ExposureSansOriginal-Regular.ttf',
                      'files_by_weight':{str(w):ROOT/f'fonts/exposure-sans/original/ExposureSansOriginal-{s}.ttf' for s,w in [('Regular',400),('Bold',700)]}},
        'v2matched':{'font':ROOT/'fonts/exposure-sans/versions/ExposureSans-V2.ttf',
                     'size_scale':matched['400']['size_scale'],
                     'weight_map':{w:c['reference_weight'] for w,c in matched.items()}},
        'degraded':{'font':DEFAULT_OUT/f'{PREFIX}-Variable.ttf','size_scale':.72}}
    pairs=[('original02','v2'),('original02','original01'),('original02','v2matched'),
           ('original02','original02'),('degraded','original02')]
    for i,(strings,sizes) in enumerate([(HELDOUT,(12,16,18)),(HELDOUT2,(14,17,18))],1):
        make_round(DEFAULT_OUT/f'evaluation/heldout-{i}',fonts,pairs,strings,sizes,(400,700),seed=260914+i)


def collect(out):
    import sys
    sys.path.insert(0,str(ROOT/'scripts/fonts/exciting'))
    from bradley_terry import analyze
    ballots=json.loads((out/'ballots.json').read_text());votes=[]
    for file in sorted(out.glob('judge-*.json')):
        raw=json.loads(file.read_text())
        assert set(raw)=={r['pres_id'] for r in ballots['presentations']},file
        for r in ballots['presentations']:
            assert set(raw[r['pres_id']])==set(ballots['questions'])
            for q,a in raw[r['pres_id']].items():
                votes.append({**{k:r[k] for k in ['pres_id','pair_id','left','right','order']},
                    'judge':file.stem,'question':q,'winner':{'A':'left','B':'right','TIE':'tie'}[a['winner']],
                    'evidence':a['evidence']})
    assert votes,'No votes received'
    failures=set()
    for v in votes:
        chosen=v['left'] if v['winner']=='left' else v['right'] if v['winner']=='right' else None
        if chosen=='degraded':failures.add(v['judge'])
    (out/'votes.json').write_text(json.dumps({'round':out.name,'votes':votes},indent=2)+'\n')
    result=analyze(out/'votes.json');failures.update(result['identity_controls']['failed_judges'])
    result['attention_control_failed_judges']=sorted(failures)
    (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    design=[v for v in votes if 'degraded' not in [v['left'],v['right']] and v['judge'] not in failures]
    (out/'design-votes.json').write_text(json.dumps({'round':out.name,'votes':design},indent=2)+'\n')
    summary=analyze(out/'design-votes.json')
    (out/'design-results.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(out.name,summary['n_decisive_votes'],'decisive,',summary['n_ties'],'ties; failed controls:',sorted(failures))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('mode',choices=['ladder','heldout','collect']);args=parser.parse_args()
    if args.mode=='ladder':ladder()
    elif args.mode=='heldout':heldout()
    else:
        for out in sorted((DEFAULT_OUT/'evaluation').iterdir()):
            if (out/'ballots.json').exists() and list(out.glob('judge-*.json')):collect(out)
