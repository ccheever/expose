#!/usr/bin/env python3
"""Run and retain the universal FontBakery reports; never hide tool failures."""
import json
from pathlib import Path
import subprocess
import sys
from build import DEFAULT_OUT, PREFIX, STYLES


def check():
    summary={}
    tool=Path(sys.executable).parent/'fontbakery'
    for kind in ('ttf','otf','variable'):
        files=[DEFAULT_OUT/f'{PREFIX}-{s}.{kind}'for s in STYLES] if kind!='variable' else [DEFAULT_OUT/f'{PREFIX}-{s}.ttf'for s in ('Variable','Italic-Variable')]
        dest=DEFAULT_OUT/f'fontbakery-{kind}'
        with dest.with_suffix('.txt').open('w')as log:
            result=subprocess.run([str(tool),'check-universal',*[str(p)for p in files],'--loglevel','WARN','--json',str(dest.with_suffix('.json')),'--no-colors'],stdout=log,stderr=subprocess.STDOUT)
        report=json.loads(dest.with_suffix('.json').read_text())
        failures=[{'check':c['key'][1],'logs':c['logs']}for s in report['sections']for c in s['checks']if c['result'] in ('FAIL','ERROR')]
        summary[kind]={'counts':report['result'],'exit_code':result.returncode,'failures':failures}
        # Version freshness is a known limitation of the repository-pinned
        # tool. Any font-data failure requires investigation, not an exemption.
        assert all(f['check']=='<FontBakeryCheck:com.google.fonts/check/fontbakery_version>'for f in failures),(kind,failures)
    (DEFAULT_OUT/'fontbakery-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v['counts']for k,v in summary.items()},indent=2))


if __name__=='__main__':check()
