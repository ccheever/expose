#!/usr/bin/env python3
"""Check Latin coverage, accent composition, and declared baseline compatibility."""
# @ref fonts/exciting/SPEC.md#12-accent-composition [tests] — accents preserve base drawing and spacing

from __future__ import annotations

import argparse
import unicodedata
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

import accents
import build_exciting
import expand


ACCENT_CHARACTERS = "ÀÁÂÃÄÅÇÈÉÊËÌÍÎÏÑÒÓÔÕÖÙÚÛÜÝàáâãäåçèéêëìíîïñòóôõöùúûüýÿŸ"
EXTRA_SYMBOLS = "–—−…•‘’“”€¥¢£←↑→↓¿¡"


def outline(font: TTFont, name: str) -> list:
    pen = RecordingPen()
    font.getGlyphSet()[name].draw(pen)
    return pen.value


def shape(font: hb.Font, text: str) -> list:
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer)
    return [(info.codepoint, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset)
            for info, pos in zip(buffer.glyph_infos, buffer.glyph_positions)]


def check(font_path: Path, baseline_path: Path, allowed_changes=frozenset()) -> None:
    font = TTFont(font_path)
    baseline = TTFont(baseline_path)
    cmap = font.getBestCmap()
    required = set(range(0x20, 0x7F)) | set(map(ord, ACCENT_CHARACTERS + EXTRA_SYMBOLS))
    assert required <= set(cmap), f"missing codepoints: {sorted(required - set(cmap))}"
    assert len(ACCENT_CHARACTERS) == 54
    for name in baseline.getGlyphOrder():
        if name in allowed_changes:
            continue
        assert outline(font, name) == outline(baseline, name), f"approved outline changed: {name}"
        assert font['hmtx'][name] == baseline['hmtx'][name], f"approved spacing changed: {name}"
    for codepoint, name in baseline.getBestCmap().items():
        assert cmap[codepoint] == name, f"existing mapping changed: U+{codepoint:04X}"

    hb_font = hb.Font(hb.Face(font_path.read_bytes()))
    for character in ACCENT_CHARACTERS:
        precomposed = shape(hb_font, character)
        decomposed = shape(hb_font, unicodedata.normalize('NFD', character))
        assert precomposed == decomposed and len(precomposed) == 1
        assert precomposed[0][0] != 0, f"missing shaped accent: {character}"
        base = unicodedata.normalize('NFD', character)[0]
        assert font['hmtx'][cmap[ord(character)]][0] == font['hmtx'][cmap[ord(base)]][0]
    for codepoint in required:
        assert all(item[0] != 0 for item in shape(hb_font, chr(codepoint)))

    for ascender, descender in [(font['hhea'].ascent, font['hhea'].descent),
                               (font['OS/2'].sTypoAscender, font['OS/2'].sTypoDescender),
                               (font['OS/2'].usWinAscent, -font['OS/2'].usWinDescent)]:
        assert ascender >= font['head'].yMax and descender <= font['head'].yMin, 'clipped line metrics'

    names = ['e', 'i', 'c', 'eacute', 'idieresis', 'ccedilla']
    glyphs = {g.name: g for g in expand.expand_all(glyph_names=names)}
    assert all(c in glyphs['eacute'].contours for c in glyphs['e'].contours)
    assert len(glyphs['idieresis'].contours) == 3, 'accented i retained its dot'
    assert len(glyphs['ccedilla'].contours) == 1, 'cedilla neck is detached'
    for name in ('eacute', 'idieresis', 'ccedilla'):
        subset = expand.expand_all(glyph_names=[name])
        assert len(subset) == 1 and subset[0] == glyphs[name], 'subset lost composite dependencies'
    config = expand.load_config()
    assert set(accents.recipes(config)) == {cmap[ord(c)] for c in ACCENT_CHARACTERS}
    print(f'PASS: {len(cmap)} codepoints, 54 NFC/NFD accent pairs, complete ASCII, '
          f'{len(set(baseline.getGlyphOrder()) - set(allowed_changes))} preserved outlines/metrics, '
          'accent subsets, and line clearance')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--font', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, default=build_exciting.REPO_ROOT /
                        'fonts/exciting/handoff/Exciting-Regular-v9.ttf')
    args = parser.parse_args()
    check(args.font, args.baseline)
