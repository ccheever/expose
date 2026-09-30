#!/usr/bin/env python3
"""Run and retain FontBakery's universal profile for both Lilt TTFs; never hide tool failures."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'fonts/exciting-lilt'


STYLES = ('Bold', 'Semibold')


def check(directory=OUT):
    tool = Path(sys.executable).parent / 'fontbakery'
    # Both styles in one run, so FontBakery's family checks see them together.
    fonts = [directory / f'ExcitingLilt-{style}.ttf' for style in STYLES]
    version = subprocess.run([str(tool), '--version'], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='lilt-fontbakery-') as td:
        report_path = Path(td) / 'report.json'
        with (directory / 'fontbakery.txt').open('w') as log:
            result = subprocess.run([str(tool), 'check-universal', '--no-progress', '--loglevel', 'WARN',
                                     '--json', str(report_path), '--no-colors', *map(str, fonts)],
                                    stdout=log, stderr=subprocess.STDOUT)
        report = json.loads(report_path.read_text())
    nonpassing, per_font = {}, {}
    for section in report['sections']:
        for entry in section['checks']:
            if entry['result'] not in ('PASS', 'SKIP', 'INFO'):
                name = entry['key'][1].split(':')[1].rstrip('>')
                nonpassing[name] = entry['result']
                per_font.setdefault(name, {})[entry.get('filename') or 'family'] = entry['result']
    failures = sorted({name for name, level in nonpassing.items() if level in ('FAIL', 'ERROR')})
    # Version freshness is a known limitation of the repository-pinned tool.
    # Any font-data failure requires investigation, not an exemption.
    assert failures == ['com.google.fonts/check/fontbakery_version'], failures
    # Every remaining finding applies to both styles alike; neither has one of its own.
    assert all(set(fonts_) == {font.name for font in fonts} for fonts_ in per_font.values()), per_font
    summary = {'tool': f'FontBakery {version} (repository-pinned)',
               'command': 'fontbakery check-universal --no-progress --loglevel WARN '
                          + ' '.join(str(font.relative_to(ROOT)) for font in fonts),
               'exit_code': result.returncode, 'counts': report['result'],
               'nonpassing_checks': dict(sorted(nonpassing.items())),
               'nonpassing_by_font': dict(sorted(per_font.items())),
               'font_sha256': {font.name: hashlib.sha256(font.read_bytes()).hexdigest() for font in fonts},
               'observations': 'Both styles report the same results. The only FAIL is the pinned tool-version check; '
                               'WARNs are the decomposed side carons, the deliberately drawn soft hyphen and the '
                               'contour-count heuristic. The family checks pass.'}
    (directory / 'fontbakery-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'counts': summary['counts'], 'nonpassing': summary['nonpassing_checks']}, indent=2))
    return summary


if __name__ == '__main__':
    check()
