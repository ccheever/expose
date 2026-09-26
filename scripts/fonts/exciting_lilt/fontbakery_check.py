#!/usr/bin/env python3
"""Run and retain FontBakery's universal profile for the Lilt TTF; never hide tool failures."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'fonts/exciting-lilt'


def check(directory=OUT):
    tool = Path(sys.executable).parent / 'fontbakery'
    font = directory / 'ExcitingLilt-Bold.ttf'
    version = subprocess.run([str(tool), '--version'], capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory(prefix='lilt-fontbakery-') as td:
        report_path = Path(td) / 'report.json'
        with (directory / 'fontbakery.txt').open('w') as log:
            result = subprocess.run([str(tool), 'check-universal', '--no-progress', '--loglevel', 'WARN',
                                     '--json', str(report_path), '--no-colors', str(font)],
                                    stdout=log, stderr=subprocess.STDOUT)
        report = json.loads(report_path.read_text())
    nonpassing = {}
    for section in report['sections']:
        for entry in section['checks']:
            if entry['result'] not in ('PASS', 'SKIP', 'INFO'):
                nonpassing[entry['key'][1].split(':')[1].rstrip('>')] = entry['result']
    failures = [name for name, level in nonpassing.items() if level in ('FAIL', 'ERROR')]
    # Version freshness is a known limitation of the repository-pinned tool.
    # Any font-data failure requires investigation, not an exemption.
    assert failures == ['com.google.fonts/check/fontbakery_version'], failures
    summary = {'tool': f'FontBakery {version} (repository-pinned)',
               'command': f'fontbakery check-universal --no-progress --loglevel WARN {font.relative_to(ROOT)}',
               'exit_code': result.returncode, 'counts': report['result'],
               'nonpassing_checks': dict(sorted(nonpassing.items())),
               'font_sha256': hashlib.sha256(font.read_bytes()).hexdigest(),
               'observations': 'The only FAIL is the pinned tool-version check; WARNs are the decomposed side carons, '
                               'the deliberately drawn soft hyphen and the contour-count heuristic.'}
    (directory / 'fontbakery-summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'counts': summary['counts'], 'nonpassing': summary['nonpassing_checks']}, indent=2))
    return summary


if __name__ == '__main__':
    check()
