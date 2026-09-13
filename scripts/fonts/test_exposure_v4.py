#!/usr/bin/env python3
"""Check V4 behavior across axes, including composition and positioning."""
import io
import unittest

import uharfbuzz as hb
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

from build_exposure_v4 import OUTPUT, ROMAN, ITALIC, SOURCES, digest, source_font


def encoded(font):
    stream = io.BytesIO()
    font.save(stream)
    return stream.getvalue()


def shape(data, text, size, weight=400, features=None):
    font = hb.Font(hb.Face(data))
    font.set_variations({"opsz": size, "wght": weight})
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(font, buffer, features)
    return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buffer.glyph_infos, buffer.glyph_positions)]


def glyph_bounds(glyphs, name):
    pen = BoundsPen(glyphs)
    glyphs[name].draw(pen)
    return pen.bounds


class V4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = {italic: source_font(italic) for italic in [False, True]}
        cls.source_data = {key: encoded(font) for key, font in cls.sources.items()}
        cls.fonts = {italic: TTFont(OUTPUT / ("ExposureSans-V4Italic.ttf" if italic else "ExposureSans-V4.ttf"), recalcTimestamp=False)
                     for italic in [False, True]}
        cls.data = {key: encoded(font) for key, font in cls.fonts.items()}

    def test_preserved_sources_and_product_baseline(self):
        for path, expected in SOURCES.items():
            self.assertEqual(digest(path), expected)
        self.assertEqual((OUTPUT.parents[2] / "product/backend-headless/fonts/ExposureSansVariable.ttf").read_bytes(), ROMAN.read_bytes())

    def test_family_identity_coverage_and_style_metadata(self):
        for italic, font in self.fonts.items():
            self.assertEqual(font.getBestCmap(), self.sources[italic].getBestCmap())
            self.assertEqual(font.getGlyphOrder(), self.sources[italic].getGlyphOrder())
            self.assertEqual([(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in font["fvar"].axes],
                             [("opsz", 11, 14, 32), ("wght", 100, 400, 900)])
            self.assertEqual(len(font["fvar"].instances), 18)
            self.assertEqual(font["name"].getDebugName(1), "Exposure Sans V4")
            self.assertEqual(font["name"].getDebugName(2), "Italic" if italic else "Regular")
            self.assertEqual(bool(font["OS/2"].fsSelection & 1), italic)
            self.assertIn("2016 The Inter Project Authors", font["name"].getDebugName(0))
            self.assertIn("Inter", font["name"].getDebugName(10))
            self.assertIn("SIL Open Font License", font["name"].getDebugName(13))
            self.assertGreater(font["STAT"].table.AxisValueCount, 0)
            stat = font["STAT"].table
            ids = [a.axisNameID for a in font["fvar"].axes]
            ids += [i.subfamilyNameID for i in font["fvar"].instances]
            ids += [a.AxisNameID for a in stat.DesignAxisRecord.Axis]
            ids += [v.ValueNameID for v in stat.AxisValueArray.AxisValue]
            ids.append(stat.ElidedFallbackNameID)
            for name_id in ids:
                self.assertTrue(font["name"].getDebugName(name_id), (italic, name_id))
            self.assertEqual(len({font["name"].getDebugName(i.subfamilyNameID) for i in font["fvar"].instances}), 18)
            for glyph in font["glyf"].glyphs.values():
                glyph.expand(font["glyf"])
                if glyph.numberOfContours > 0:
                    self.assertFalse(any(flag & 0x40 for flag in glyph.flags[1:]))
            for tag in ["GSUB", "GPOS"]:
                self.assertEqual([r.FeatureTag for r in font[tag].table.FeatureList.FeatureRecord],
                                 [r.FeatureTag for r in self.sources[italic][tag].table.FeatureList.FeatureRecord])
        public_cmap = lambda f: {c for c in f.getBestCmap() if not 0xE000 <= c <= 0xF8FF}
        self.assertEqual(public_cmap(self.fonts[False]), public_cmap(self.fonts[True]))

    def test_body_proportions_and_display_advances_stay_v2(self):
        for italic, font in self.fonts.items():
            source = self.sources[italic]
            for size in [14, 17, 24, 32]:
                for weight in [100, 400, 600, 900]:
                    location = {"opsz": size, "wght": weight}
                    before = source.getGlyphSet(location=location)
                    after = font.getGlyphSet(location=location)
                    for name in ["H", "x", "n", "o", "d", "q", "a", "e", "s", "c", "zero", "parenleft", "Aacute"]:
                        a, b = glyph_bounds(before, name), glyph_bounds(after, name)
                        with self.subTest(italic=italic, size=size, weight=weight, name=name):
                            self.assertAlmostEqual(a[1], b[1], delta=1.5)
                            self.assertAlmostEqual(a[3], b[3], delta=1.5)
                            self.assertAlmostEqual(a[2] - a[0], b[2] - b[0], delta=1.5)
                            if size == 32:
                                self.assertAlmostEqual(before[name].width, after[name].width, delta=1)

    def test_caption_has_more_ink_and_spacing_without_smaller_caps(self):
        for italic, font in self.fonts.items():
            small = font.getGlyphSet(location={"opsz": 11, "wght": 400})
            body = font.getGlyphSet(location={"opsz": 14, "wght": 400})
            areas = []
            for glyphs in [small, body]:
                pen = AreaPen(glyphs)
                glyphs["H"].draw(pen)
                areas.append(abs(pen.value))
            self.assertGreater(areas[0], areas[1] * 1.01)
            self.assertAlmostEqual(glyph_bounds(small, "H")[3], glyph_bounds(body, "H")[3], delta=1)
            advances = [sum(p[1] for p in shape(self.data[italic], "Notifications (Wi-Fi)", size)) for size in [11, 12, 13, 14]]
            self.assertTrue(all(a > b for a, b in zip(advances, advances[1:])))

    def test_numbers_contextual_colons_marks_and_accented_kerning(self):
        for italic, font in self.fonts.items():
            for size in [11, 12, 14, 17, 24, 32]:
                for weight in [100, 400, 500, 600, 700, 900]:
                    data = self.data[italic]
                    digits = shape(data, "0123456789", size, weight, {"tnum": True})
                    self.assertEqual(len({p[1] for p in digits}), 1)
                    self.assertNotEqual(sum(p[1] for p in shape(data, "1111", size, weight, {"pnum": True})),
                                        sum(p[1] for p in shape(data, "8888", size, weight, {"pnum": True})))
                    clock = shape(data, "9:41", size, weight)
                    self.assertEqual(font.getGlyphName(clock[1][0]), "colon.case")
                    self.assertEqual(font.getGlyphName(shape(data, "word: text", size, weight)[4][0]), "colon")
                    self.assertEqual(shape(data, "ŕn café", size, weight), shape(data, "r\u0301n cafe\u0301", size, weight))
                    self.assertTrue(all(p[0] != 0 for p in shape(data, "ÉÅΐΩ Йё café €£¥ X\u0301", size, weight)))
            old = shape(self.source_data[italic], "X\u0301", 14)
            new = shape(self.data[italic], "X\u0301", 14)
            self.assertEqual(len(old), 2)
            self.assertEqual(new[1][1], 0)
            # Extra eight-unit tracking centers the base four units right;
            # its mark must move by the same amount in absolute coordinates.
            self.assertAlmostEqual(new[0][1] + new[1][2] - old[0][1] - old[1][2], 4, delta=1)
            self.assertEqual(new[1][3], old[1][3])
            # These accents cannot compose to a precomposed r/f glyph. The
            # new pair lookup must skip the retained combining mark.
            for plain, marked in [("rn", "r\u0308n"), ("ri", "r\u0300i"), ("ft", "f\u0308t")]:
                for size in [11, 14, 24, 32]:
                    advances = [sum(p[1] for p in shape(self.data[italic], text, size)) for text in [plain, marked]]
                    self.assertEqual(*advances)

    def test_metrics_and_variable_outlines_cover_axis_grid(self):
        for italic, font in self.fonts.items():
            source = self.sources[italic]
            for size in [11, 12, 13, 14, 17, 24, 32]:
                for weight in [100, 400, 600, 900]:
                    glyphs = font.getGlyphSet(location={"opsz": size, "wght": weight})
                    hb_font = hb.Font(hb.Face(self.data[italic]))
                    hb_font.set_variations({"opsz": size, "wght": weight})
                    extents = hb_font.get_font_extents("ltr")
                    self.assertEqual((extents.ascender, extents.descender, extents.line_gap),
                                     (source["hhea"].ascent, source["hhea"].descent, source["hhea"].lineGap))
                    for name in font.getGlyphOrder():
                        box = glyph_bounds(glyphs, name)
                        if box:
                            self.assertLessEqual(box[3], font["OS/2"].usWinAscent)
                            self.assertGreaterEqual(box[1], -font["OS/2"].usWinDescent)
                        self.assertGreaterEqual(glyphs[name].width, 0)


if __name__ == "__main__":
    unittest.main()
