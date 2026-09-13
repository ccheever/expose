#!/usr/bin/env python3
"""Build V4's upright/italic family over preserved V2 proportions.

@ref LLP 0092#v4-refinement-candidate — optical spacing and a caption master.
Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import unicodedata

import fontTools
from fontTools import varLib
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.misc.roundTools import otRound
from fontTools.otlLib.builder import buildLookup, buildPairPosGlyphsSubtable, buildStatTable, buildValue
from fontTools.ttLib import TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.ttProgram import Program
from fontTools.varLib.instancer import instantiateVariableFont

from build_exposure_sans import enforce_attribution, name_table_report
from exposure_sans.knobs import aperture

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "fonts/exposure-sans/versions"
ROMAN = OUTPUT / "ExposureSans-V2.ttf"
ITALIC = OUTPUT / "sources/ExposureSans-UpstreamItalic.ttf"
SOURCES = {
    ROMAN: "3b3b8bee05347277c9b75c38fd3186eda3646528649066d10240caf3f4d58816",
    ITALIC: "4608fb1115171bb4298603b92f9fa8bcd9b6c433d0b569966e137cafd2448050",
}
WEIGHTS = [100, 400, 900]
SIZES = [11, 14, 32]
TRACKING = {11: 20, 14: 8, 32: 0}
SPACE = {11: 28, 14: 14, 32: 0}
BRACKETS = {11: 10, 14: 6, 32: 0}
PAIR_CHANGES = {("r", "n"): 4, ("r", "i"): 2, ("f", "t"): 2}
WEIGHT_NAMES = ["Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold", "Black"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_font(italic):
    path = ITALIC if italic else ROMAN
    if digest(path) != SOURCES[path]:
        raise ValueError("preserved source hash mismatch: " + str(path))
    font = TTFont(path, recalcTimestamp=False)
    if italic:
        # The pinned genuine italic predates V2. Apply the identical V2
        # proportional transform; do not synthesize an oblique from upright.
        instances = copy.deepcopy(font["fvar"].instances)
        instantiateVariableFont(font, {"opsz": (14.75, 14.75, 29.5)}, inplace=True)
        axis = next(a for a in font["fvar"].axes if a.axisTag == "opsz")
        axis.minValue = axis.defaultValue = 14
        axis.maxValue = 32
        font["fvar"].instances = instances
        scale_upem(font, 2015)
        font["head"].unitsPerEm = 2048
    return font


def shift_anchors(font, shifts):
    """Translate positioning anchors with each glyph, including ligatures/marks."""
    def move(anchor, name):
        if anchor is not None:
            anchor.XCoordinate += shifts.get(name, 0)

    for lookup in font["GPOS"].table.LookupList.Lookup:
        for subtable in lookup.SubTable:
            sub = subtable.ExtSubTable if lookup.LookupType == 9 else subtable
            kind = sub.LookupType
            if kind == 3:
                for name, record in zip(sub.Coverage.glyphs, sub.EntryExitRecord):
                    move(record.EntryAnchor, name)
                    move(record.ExitAnchor, name)
            if kind in (4, 5, 6):
                coverage = sub.Mark1Coverage if kind == 6 else sub.MarkCoverage
                array = sub.Mark1Array if kind == 6 else sub.MarkArray
                for name, record in zip(coverage.glyphs, array.MarkRecord):
                    move(record.MarkAnchor, name)
            if kind == 4:
                for name, record in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
                    for anchor in record.BaseAnchor:
                        move(anchor, name)
            elif kind == 5:
                for name, attach in zip(sub.LigatureCoverage.glyphs, sub.LigatureArray.LigatureAttach):
                    for record in attach.ComponentRecord:
                        for anchor in record.LigatureAnchor:
                            move(anchor, name)
            elif kind == 6:
                for name, record in zip(sub.Mark2Coverage.glyphs, sub.Mark2Array.Mark2Record):
                    for anchor in record.Mark2Anchor:
                        move(anchor, name)


def space_master(font, size, strength):
    """Center the new sidebearings without double-shifting composite children."""
    glyf = font["glyf"]
    cmap = font.getBestCmap()
    bracket_names = {cmap[ord(c)] for c in "()[]{}"}
    bracket_names |= {n + ".case" for n in bracket_names if n + ".case" in glyf}
    space_names = {cmap[c] for c in (0x20, 0xA0) if c in cmap}
    marks = {name for cp, name in cmap.items() if unicodedata.category(chr(cp)).startswith("M")}
    marks |= {name for name, value in font["GDEF"].table.GlyphClassDef.classDefs.items() if value == 3}
    shifts, additions = {}, {}
    for name in font.getGlyphOrder():
        width, _ = font["hmtx"][name]
        if width == 0 or name in marks:
            additions[name] = shifts[name] = 0
            continue
        delta = SPACE[size] if name in space_names else TRACKING[size]
        if name in bracket_names:
            delta += BRACKETS[size]
        delta = otRound(delta * strength)
        additions[name] = delta
        shifts[name] = otRound(delta / 2) if glyf[name].numberOfContours != 0 else 0
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        shift = shifts[name]
        if glyph.isComposite():
            for component in glyph.components:
                if not hasattr(component, "x"):
                    raise ValueError("point-attached composite requires explicit handling: " + name)
                child_shift = shifts[component.glyphName]
                _, (xx, xy, _, _, _, _) = component.getComponentInfo()
                component.x += shift - xx * child_shift
                component.y -= xy * child_shift
        elif glyph.numberOfContours:
            glyph.coordinates.translate((shift, 0))
        width, lsb = font["hmtx"][name]
        font["hmtx"][name] = (width + additions[name], lsb + shift)
    shift_anchors(font, shifts)
    return additions


def kern_master(font, size, strength):
    # Expand only canonically decomposed Latin equivalents. This keeps
    # accented r/n/i combinations consistent with their unaccented bases.
    aliases = {c: set() for pair in PAIR_CHANGES for c in pair}
    for codepoint, name in font.getBestCmap().items():
        decomposed = unicodedata.normalize("NFD", chr(codepoint))
        if decomposed[0] in aliases and all(unicodedata.combining(c) for c in decomposed[1:]):
            aliases[decomposed[0]].add(name)
    pairs = {}
    factor = {11: 2, 14: 1, 32: 0}[size] * strength
    for (left, right), amount in PAIR_CHANGES.items():
        for a in sorted(aliases[left]):
            for b in sorted(aliases[right]):
                pairs[a, b] = (buildValue({"XAdvance": otRound(amount * factor)}), None)
    # Explicit formats keep the display master structurally compatible even
    # when its additional adjustments are zero. Existing kerning is retained.
    sub = buildPairPosGlyphsSubtable(pairs, font.getReverseGlyphMap(), valueFormat1=4, valueFormat2=0)
    table = font["GPOS"].table
    index = len(table.LookupList.Lookup)
    table.LookupList.Lookup.append(buildLookup([sub], flags=8))  # IgnoreMarks
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    for record in table.FeatureList.FeatureRecord:
        if record.FeatureTag == "kern":
            record.Feature.LookupListIndex.append(index)
            record.Feature.LookupCount = len(record.Feature.LookupListIndex)


def rename(font, italic):
    family = "Exposure Sans V4"
    style = "Italic" if italic else "Regular"
    prefix = "ExposureSansV4"
    replacements = {
        1: family, 2: style, 3: "4.000;EXPO;" + prefix + "-" + style,
        4: family + (" Italic" if italic else ""), 5: "Version 4.000",
        6: prefix + "-" + style, 16: family, 17: style,
        25: prefix + "Variable" + ("Italic" if italic else ""),
        10: (family + " is derived from Inter, designed by Rasmus Andersson and "
             "The Inter Project Authors, used under SIL OFL 1.1. "
             "V4 retains V2 proportions, adds optical spacing and a caption "
             "master, and preserves Inter's OpenType features and genuine italic design."),
    }
    for record in font["name"].names:
        if record.nameID in replacements:
            record.string = replacements[record.nameID].encode(record.getEncoding())
    font["head"].fontRevision = 4.0
    font.recalcTimestamp = False


def finish_metadata(font, italic, clipping):
    # Enclose every master's control points plus a rounding guard. main() then
    # harmonizes the two styles; hhea/typo line spacing remains V2's.
    font["OS/2"].usWinAscent, font["OS/2"].usWinDescent = clipping
    # Partial instancing can remove the original named-instance strings.
    # Allocate fresh IDs rather than copying dangling source references.
    for instance in font["fvar"].instances:
        name = WEIGHT_NAMES[round(instance.coordinates["wght"] / 100) - 1]
        if instance.coordinates["opsz"] == 32:
            name = "Display " + name
        if italic:
            name = "Italic" if name == "Regular" else name + " Italic"
        instance.subfamilyNameID = font["name"].addName(name)
        instance.postscriptNameID = 65535
    values = [{"value": n * 100, "name": name, "flags": 2 if n == 4 else 0}
              for n, name in enumerate(WEIGHT_NAMES, 1)]
    values[3]["linkedValue"] = 700
    buildStatTable(font, [
        {"tag": "opsz", "name": "Optical size", "ordering": 1, "values": [
            {"value": 11, "name": "Caption"}, {"value": 14, "name": "Text", "flags": 2},
            {"value": 32, "name": "Display"}]},
        {"tag": "wght", "name": "Weight", "ordering": 0, "values": values},
        {"tag": "ital", "name": "Italic", "ordering": 2, "values": [
            {"value": 1, "name": "Italic"} if italic else
            {"value": 0, "linkedValue": 1, "name": "Roman", "flags": 2}]},
    ], elidedFallbackName="Regular")


def decompose_transformed(font):
    # Reflected components are valid OpenType, but flattening them avoids
    # renderer-dependent winding/transform behavior without changing outlines.
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        old = glyf[name]
        if old.isComposite() and any(c.getComponentInfo()[1][:4] != (1, 0, 0, 1) for c in old.components):
            coordinates, ends, flags = old.getCoordinates(glyf)
            glyph = Glyph()
            glyph.numberOfContours = len(ends)
            glyph.coordinates = copy.deepcopy(coordinates)
            glyph.endPtsOfContours = list(ends)
            glyph.flags = copy.deepcopy(flags)
            # OVERLAP_SIMPLE may occur on the first point only. Decomposed
            # children each carried their own flag, which OTS rejects here.
            overlap = any(flag & 0x40 for flag in glyph.flags)
            for index in range(len(glyph.flags)):
                glyph.flags[index] &= ~0x40
            if overlap and glyph.flags:
                glyph.flags[0] |= 0x40
            glyph.program = Program()
            glyph.program.fromBytecode([])
            glyf[name] = glyph


def build_style(italic, path, strength=1.0, caption_weight=True, aperture_amount=3.0):
    source = source_font(italic)
    document = DesignSpaceDocument()
    for tag, minimum, default, maximum in [("opsz", 11, 14, 32), ("wght", 100, 400, 900)]:
        axis = AxisDescriptor()
        axis.tag = axis.name = tag
        axis.minimum, axis.default, axis.maximum = minimum, default, maximum
        document.addAxis(axis)
    reports = []
    ymax, ymin = 0, 0
    for size in SIZES:
        for weight in WEIGHTS:
            donor = {100: 110, 400: 420, 900: 900}[weight] if size == 11 and caption_weight else weight
            font = instantiateVariableFont(source, {"opsz": max(14, size), "wght": donor},
                                           inplace=False, optimize=False)
            # Keep the family metric system stable across optical size/weight.
            for tag in ("hhea", "OS/2"):
                for field in ({"hhea": ["ascent", "descent", "lineGap"],
                               "OS/2": ["sTypoAscender", "sTypoDescender", "sTypoLineGap"]}[tag]):
                    setattr(font[tag], field, getattr(source[tag], field))
            report = {"opsz": size, "wght": weight, "source_weight": donor}
            # The existing terminal detector is calibrated for upright text
            # weights. Its guards reject the heavy endpoint; do not bypass
            # them or apply the upright declarations to italic geometry.
            if size == 11 and weight == 400 and not italic and aperture_amount:
                report["aperture"] = aperture.apply(font, aperture_amount, {})
            space_master(font, size, strength)
            kern_master(font, size, strength)
            decompose_transformed(font)
            for name in font.getGlyphOrder():
                glyph = font["glyf"][name]
                if glyph.isComposite():
                    for component in glyph.components:
                        component.x, component.y = otRound(component.x), otRound(component.y)
                elif glyph.numberOfContours:
                    glyph.coordinates.toInt()
                glyph.recalcBounds(font["glyf"])
                if glyph.numberOfContours:
                    ymax = max(ymax, glyph.yMax)
                    ymin = min(ymin, glyph.yMin)
            master = SourceDescriptor()
            master.name = f"{size}-{weight}"
            master.location = {"opsz": size, "wght": weight}
            master.font = font
            document.addSource(master)
            reports.append(report)
    variable, _, _ = varLib.build(document, optimize=True)
    # Preserve V2's non-linear weight mapping and complete named style menu.
    # opsz gains a negative interval for 11..14 and remains linear thereafter.
    variable["avar"] = copy.deepcopy(source["avar"])
    variable["fvar"].instances = copy.deepcopy(source["fvar"].instances)
    # USE_TYPO_METRICS plus fixed family ascender/descender keeps lines steady.
    variable["OS/2"].fsSelection |= 1 << 7
    rename(variable, italic)
    finish_metadata(variable, italic, (math.ceil(ymax) + 2, math.ceil(-ymin) + 2))
    variable.save(path)
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--spacing-strength", type=float, default=1.0, choices=[0.0, 0.5, 1.0, 1.5])
    parser.add_argument("--no-caption-weight", action="store_true")
    parser.add_argument("--aperture", type=float, default=3.0, choices=[0.0, 3.0, 6.0])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    fonts, reports = {}, {}
    for italic in [False, True]:
        style = "italic" if italic else "upright"
        path = args.output / ("ExposureSans-V4Italic.ttf" if italic else "ExposureSans-V4.ttf")
        reports[style] = build_style(italic, path, args.spacing_strength, not args.no_caption_weight, args.aperture)
        fonts[style] = {"file": path.name}
    built = {style: TTFont(args.output / info["file"], recalcTimestamp=False) for style, info in fonts.items()}
    clipping = {field: max(getattr(font["OS/2"], field) for font in built.values())
                for field in ["usWinAscent", "usWinDescent"]}
    for style, font in built.items():
        for field, value in clipping.items():
            setattr(font["OS/2"], field, value)
        path = args.output / fonts[style]["file"]
        font.save(path)
        fonts[style].update(sha256=digest(path), bytes=path.stat().st_size)
        print(style, fonts[style], flush=True)
    enforce_attribution([name_table_report(args.output / info["file"]) for info in fonts.values()])
    manifest = {
        "credit": "Derived from Inter, © 2016 The Inter Project Authors, SIL OFL 1.1",
        "fonttools_version": fontTools.__version__,
        "status": "V4 candidate; V2 remains the product baseline",
        "sources_sha256": {str(p.relative_to(ROOT)): h for p, h in SOURCES.items()},
        "axes": {"opsz": [11, 14, 32], "wght": [100, 400, 900]},
        "clipping_metrics": clipping,
        "parameters": {"spacing_strength": args.spacing_strength, "caption_weight": not args.no_caption_weight,
                       "aperture_per_1000em": args.aperture, "tracking_units": TRACKING,
                       "space_units": SPACE, "bracket_padding_units": BRACKETS,
                       "pair_adjustments_at_14": {a + b: v for (a, b), v in PAIR_CHANGES.items()}},
        "fonts": fonts, "masters": reports,
    }
    (args.output / "v4-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
