#!/usr/bin/env python3
"""Geometry and shaping checks for the full variable font, including axis edges."""
import math
import unittest

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
import uharfbuzz as hb

from build_exposure_versions import OUTPUT, STUDIES, V1, V1_SHA, sha


def bounds(glyphs, name):
    pen = BoundsPen(glyphs)
    glyphs[name].draw(pen)
    return pen.bounds


def shape(data, text, weight, size, features=None):
    font = hb.Font(hb.Face(data))
    font.set_variations({"wght": weight, "opsz": size})
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, features)
    return [(i.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]


class VersionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = TTFont(V1, recalcTimestamp=False)
        cls.data = {"v1": V1.read_bytes()}
        cls.fonts = {}
        for version in STUDIES:
            path = OUTPUT / ("ExposureSans-" + version.upper() + ".ttf")
            cls.fonts[version] = TTFont(path, recalcTimestamp=False)
            cls.data[version] = path.read_bytes()

    def test_original_is_preserved_exactly(self):
        self.assertEqual(sha(V1), V1_SHA)

    def test_identity_coverage_axes_and_named_instances_survive(self):
        identities = set()
        for version, font in self.fonts.items():
            self.assertEqual(font.getBestCmap(), self.base.getBestCmap())
            self.assertEqual(font.getGlyphOrder(), self.base.getGlyphOrder())
            self.assertEqual([(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes],
                             [("opsz", 14, 14, 32), ("wght", 100, 400, 900)])
            self.assertEqual([i.coordinates for i in font["fvar"].instances],
                             [i.coordinates for i in self.base["fvar"].instances])
            for record in font["name"].names:
                if record.nameID in [1, 3, 4, 6, 16, 25]:
                    self.assertIn(version.upper(), record.toUnicode())
            identities.add(font["name"].getDebugName(6))
            self.assertIn("2016 The Inter Project Authors", font["name"].getDebugName(0))
            self.assertIn("SIL Open Font License", font["name"].getDebugName(13))
        self.assertEqual(len(identities), 2)

    def test_variable_geometry_matches_coordinated_transform(self):
        # Capitals, rounds, punctuation, composites and non-Latin glyphs catch
        # missed component offsets or deltas that a default-master test cannot.
        names = {self.base.getBestCmap()[ord(c)] for c in "Hxnoag@()éÅïßΩЖьй"}
        for version, font in self.fonts.items():
            lower, upper = STUDIES[version]["source_opsz"]
            scale = STUDIES[version]["scale_units"] / 2048
            for size in [14, 17, 24, 28, 32]:
                mapped = lower + (size - 14) / 18 * (upper - lower)
                for weight in [100, 400, 600, 900]:
                    base = self.base.getGlyphSet(location={"opsz": mapped, "wght": weight})
                    actual = font.getGlyphSet(location={"opsz": size, "wght": weight})
                    for name in names:
                        with self.subTest(version=version, size=size, weight=weight, glyph=name):
                            for expected, observed in zip(bounds(base, name), bounds(actual, name)):
                                self.assertTrue(math.isfinite(observed))
                                self.assertAlmostEqual(expected * scale, observed, delta=3)
                            self.assertAlmostEqual(base[name].width * scale, actual[name].width, delta=3)

    def test_shaping_preserves_kerning_marks_and_tabular_figures(self):
        for version in STUDIES:
            lower, upper = STUDIES[version]["source_opsz"]
            scale = STUDIES[version]["scale_units"] / 2048
            for size in [14, 24, 32]:
                mapped = lower + (size - 14) / 18 * (upper - lower)
                for weight in [100, 400, 600, 900]:
                    for text in ["AV To Té Wa", "X\u0301 a\u0308 café", "Settings & notifications 09:41"]:
                        old = shape(self.data["v1"], text, weight, mapped)
                        new = shape(self.data[version], text, weight, size)
                        self.assertEqual([p[0] for p in old], [p[0] for p in new])
                        for a, b in zip(old, new):
                            for expected, actual in zip(a[1:], b[1:]):
                                self.assertAlmostEqual(expected * scale, actual, delta=3)
                    digits = shape(self.data[version], "0123456789", weight, size, {"tnum": True})
                    self.assertEqual(len({p[1] for p in digits}), 1)


if __name__ == "__main__":
    unittest.main()
