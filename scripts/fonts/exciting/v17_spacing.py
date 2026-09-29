"""Keep authored spacing, adding clearance only to pairs that need it.

The safety margin includes the full display tracking allowance. It is measured
on facing ink at shared heights, including accents and contextual alternates,
not on rectangular glyph bounds. Optical kerning remains the starting point.
"""
# @ref LLP 0164#v17-optical-finish-and-portable-latin — spacing is gated after the maximum display tracking

from __future__ import annotations

import math
from pathlib import Path

from defcon import Font
from fontPens.flattenPen import FlattenPen
from fontTools.pens.recordingPen import DecomposingRecordingPen


class Edges:
    def __init__(self):
        self.edges = []

    def moveTo(self, point):
        self.start = self.last = point

    def lineTo(self, point):
        self.edges.append((self.last, point))
        self.last = point

    def closePath(self):
        self.lineTo(self.start)

    def endPath(self):
        pass


def ink_rows(glyphset, name: str, step: int = 1) -> dict[int, tuple[float, float]]:
    """Facing outline extents at half-unit scanlines, with short curve chords."""
    recording = DecomposingRecordingPen(glyphset)
    glyphset[name].draw(recording)
    pen = Edges()
    recording.replay(FlattenPen(pen, approximateSegmentLength=2))
    rows = {}
    for (x0, y0), (x1, y1) in pen.edges:
        if y0 == y1:
            continue
        low, high = sorted((y0, y1))
        first = math.ceil((low - 0.5) / step) * step
        for y in range(first, math.ceil(high - 0.5), step):
            x = x0 + (x1 - x0) * (y + 0.5 - y0) / (y1 - y0)
            left, right = rows.get(y, (math.inf, -math.inf))
            rows[y] = min(left, x), max(right, x)
    return rows


def effective_kern(font, left: str, right: str) -> float:
    left_group = next((n for n, members in font.groups.items()
                       if n.startswith('public.kern1.') and left in members), None)
    right_group = next((n for n, members in font.groups.items()
                        if n.startswith('public.kern2.') and right in members), None)
    for pair in ((left, right), (left, right_group), (left_group, right), (left_group, right_group)):
        if pair in font.kerning:
            return font.kerning[pair]
    return 0


def apply(ufo_path: Path, config: dict) -> dict:
    spec = config.get('spacing_safety')
    if not spec:
        return {}
    font = Font(str(ufo_path))
    minimum = float(spec['minimum_units'])
    tracking = float(spec['maximum_tracking_em']) * font.info.unitsPerEm
    if minimum + tracking <= 0:
        raise ValueError('spacing_safety must leave positive clearance after tracking')
    step = int(spec.get('scan_step_units', 1))
    if step < 1:
        raise ValueError('scan_step_units must be positive')
    names = sorted(g.name for g in font if g.width > 0 and g.bounds and g.name != '.notdef')
    rows = {name: ink_rows(font, name, step) for name in names}
    fixes = []
    protected = {'zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
                 'colon', 'colon.clock'}
    checked = 0
    for left in names:
        a = rows[left]
        for right in names:
            b = rows[right]
            shared = a.keys() & b.keys()
            if not shared:
                continue
            checked += 1
            adjustment = effective_kern(font, left, right)
            gap = font[left].width + adjustment + min(b[y][0] - a[y][1] for y in shared)
            if gap >= minimum:
                continue
            if left in protected and right in protected:
                raise ValueError(f'tabular clock pair {left}/{right} lacks clearance: {gap:.2f}')
            extra = math.ceil(minimum - gap)
            font.kerning[left, right] = adjustment + extra
            fixes.append({'left': left, 'right': right, 'before': round(gap, 3),
                          'added': extra, 'kern': adjustment + extra})
    report = {'minimum_units': minimum, 'maximum_tracking_units': tracking,
              'remaining_clearance_units': minimum + tracking, 'scan_step_units': step,
              'glyphs_checked': len(names), 'pairs_checked': checked, 'fixes': fixes}
    font.lib['com.expose.exciting.spacingSafety'] = report
    font.save()
    return report
