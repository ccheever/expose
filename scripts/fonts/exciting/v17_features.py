"""Opt-in Latin combining marks and case punctuation for Exciting v17.

The drawings come only from Exciting's authored mark skeletons. This does not
extend the face's script claim: attachments are provided on its Latin letters.
"""
# @ref LLP 0164#v17-optical-finish-and-portable-latin — shared original marks, Latin attachment and dot replacement
# @ref fonts/exciting/SPEC.md#14-spaces-and-contextual-forms — case is explicit; the default clock remains contextual

from __future__ import annotations

from dataclasses import replace
import math
from pathlib import Path
import unicodedata

from defcon import Font
from fontTools.pens.transformPen import TransformPen

import accents
import expand


PROFILES = {"text": "a", "cap": "A", "narrow": "i", "tall": "h", "narrow.tall": "l"}
CASE_PUNCTUATION = (
    "colon", "hyphen", "endash", "emdash", "parenleft", "parenright",
    "bracketleft", "bracketright", "braceleft", "braceright",
    "guillemotleft", "guillemotright", "guilsinglleft", "guilsinglright",
)


def _clone(font, source: str, destination: str, dy: float = 0):
    glyph = font.newGlyph(destination)
    glyph.width = font[source].width
    font[source].draw(TransformPen(glyph.getPen(), (1, 0, 0, 1, 0, dy)))
    return glyph


def _class(name: str, members) -> str:
    return f"@{name} = [{' '.join(sorted(members))}];"


def _mark_name(codepoint: int, profile: str = "text") -> str:
    return f"uni{codepoint:04X}" + (f".{profile}" if profile != "text" else "")


def _draw_mark(font, name, mark, scale, attachment, limit=None, height_limit=None):
    x0, y0, x1, y1 = accents.bounds(mark.contours)
    sx = min(1.0, limit / (x1 - x0)) if limit is not None else 1.0
    sy = min(1.0, height_limit / (y1 - y0)) if height_limit is not None else 1.0
    origin_x = accents.OGONEK_ROOT_X if attachment == "ogonek" else (x0 + x1) / 2
    origin_y = y0 if attachment == "top" else y1 if attachment in {"bottom", "side"} else 0
    if attachment == "side":
        origin_x = x0
    glyph = font.newGlyph(name)
    glyph.width = 0
    pen = glyph.getPen()
    rounded = []
    for contour in mark.contours:
        def point(p):
            return (expand._round_upm((p[0] - origin_x) * sx, scale),
                    expand._round_upm((p[1] - origin_y) * sy, scale))
        transformed = expand.Contour(point(contour.start), tuple(
            expand.Segment(segment.kind, tuple(point(p) for p in segment.points))
            for segment in contour.segments
        ))
        rounded.append(transformed)
    for contour in expand._cleanup_rounded_contours(rounded, name):
        polished = expand._merge_collinear_lines(expand._snap_axis_flanks(contour))
        if not expand.contour_self_intersects(expand.flatten_contour(polished, tolerance=0.1)):
            contour = polished
        expand._draw_ufo_contour(pen, contour)
    return glyph


def apply(ufo_path: Path, expanded_glyphs, knobs: dict, config: dict, accent_dir: Path) -> None:
    """Augment a freshly expanded UFO, before fontmake writes GDEF/GPOS/GSUB."""
    if not config.get("features_v17"):
        return
    if not accent_dir.is_dir():
        raise expand.ExpansionError("features_v17 requires the original Exciting accents directory")
    font = Font(ufo_path)
    scale = expand.design_scale(config, knobs)
    unit = lambda value: expand._round_upm(value, scale)
    gap_em = expand.evaluate_expression(config.get("accent_top_gap", 0.05),
                                        expand.variable_table(knobs), "accent_top_gap")
    gap = unit(gap_em)
    # A small subset still exports combining marks, so retain the canonical
    # single-mark frame even when that subset contains no accented capitals.
    canonical_ascent = math.ceil(unit(knobs["cap_height"] + gap_em + accents.TALLEST_MARK) / 10) * 10
    font.info.openTypeHheaAscender = max(font.info.openTypeHheaAscender, canonical_ascent)
    original = {glyph.name: glyph for glyph in expanded_glyphs}
    recipes = accents.recipes(config)
    order = list(font.glyphOrder)
    initial_names = set(font.keys())
    classes = {key: [] for key in ("top", "bottom", "cedilla", "ogonek", "side")}
    profile_marks = {key: {} for key in PROFILES}
    # Canonical composites already fit their marks individually. Arbitrary
    # combinations need a shared cap/tall frame, including round overshoots
    # and f's hook: shortening the generated mark avoids inflating every line.
    frame_heights = {}
    for profile in ("cap", "tall", "narrow.tall"):
        heights = [font[name].bounds[3] for name in initial_names
                   if len(name) == 1 and name.isascii() and name.isalpha()
                   and accents.v17_profile(name) == profile and font[name].bounds]
        if heights:
            top_gap = round(gap * 0.7) if "tall" in profile else gap
            frame_heights[profile] = (font.info.openTypeHheaAscender - max(heights) - top_gap - 2) / (1000 * scale)

    # No arbitrary Unicode names or imported glyphs enter the repertoire.
    for codepoint, mark_name in sorted(accents.MARKS.items()):
        attachment = (mark_name if mark_name in accents.ATTACHED_BELOW else
                      "bottom" if mark_name in accents.DETACHED_BELOW else "top")
        profiles = PROFILES if attachment == "top" else {"text": "a"}
        for profile, representative in profiles.items():
            mark = accents.load_mark(accent_dir, representative, mark_name, knobs, config["spacing"], config)
            name = _mark_name(codepoint, profile)
            narrow_limit = min((font[n].width / (1000 * scale) for n in ("i", "j") if n in font),
                               default=knobs["stroke_width"] + 0.06) if "narrow" in profile else None
            glyph = _draw_mark(font, name, mark, scale, attachment, narrow_limit, frame_heights.get(profile))
            if profile == "text":
                glyph.unicodes = [codepoint]
            classes[attachment].append(name)
            profile_marks[profile][codepoint] = name

    # Locale-specific drawings are intrinsic to these Latin letters, matching
    # the precomposed forms; they are not gated on the text's language tag.
    for name, mark_name, attachment, representative in (
        ("uni0327.turned", "commaaccent.turned", "top", "g"),
        ("uni030C.side", "caron.side", "side", "d"),
        ("uni030C.side.t", "caron.side", "side", "t"),
    ):
        mark = accents.load_mark(accent_dir, representative, mark_name, knobs, config["spacing"], config)
        if name.endswith(".t") and "t" in font:
            height = accents.bounds(mark.contours)[3] - accents.bounds(mark.contours)[1]
            available = max(0.05, knobs["ascender"] - knobs["x_height"] - gap_em * 0.8)
            sy = min(1.0, available / height)
            mark = replace(mark, contours=tuple(expand.Contour((c.start[0], c.start[1] * sy), tuple(
                expand.Segment(s.kind, tuple((x, y * sy) for x, y in s.points)) for s in c.segments
            )) for c in mark.contours))
        _draw_mark(font, name, mark, scale, attachment)
        classes[attachment].append(name)

    # Dot removal preserves the stem and advance, including j's hanging foot.
    # Iogonek keeps its dot until an above mark follows it.
    dotted = {}
    for source in ("i", "j", "iogonek"):
        if source not in original:
            continue
        base = original[source]
        retained = tuple(c for c in base.contours if accents.bounds((c,))[3] <= knobs["x_height"] + 0.002)
        if len(retained) == len(base.contours):
            raise expand.ExpansionError(f"{source}: expected a separate dot for combining marks")
        name = source + ".nodot"
        glyph = font.newGlyph(name)
        glyph.width = font[source].width
        for contour in retained:
            expand._draw_ufo_contour(glyph.getPen(), expand._rounded_ufo_contour(contour, base.left_sidebearing, scale))
        dotted[source] = name

    # A glyph's optical attachment follows the base drawing. Precomposed
    # accents retain their own bounds, so another above mark stacks over them.
    bases = []
    profiles = {profile: [] for profile in PROFILES}
    anchors = {}
    for name in sorted(initial_names | set(dotted.values())):
        glyph = font[name]
        source_name = next((source for source, target in dotted.items() if target == name), name)
        source = font[source_name]
        if not source.unicodes or not source.bounds:
            continue
        char = chr(source.unicodes[0])
        if not unicodedata.category(char).startswith("L") or "LATIN" not in unicodedata.name(char, ""):
            continue
        inherited = config.get("kerning_inherit", {}).get(source_name, source_name)
        base_name = recipes.get(source_name, (None, inherited, None))[1]
        profile = "cap" if char.isupper() else accents.v17_profile(base_name)
        profiles[profile].append(name)
        bases.append(name)
        x0, y0, x1, y1 = glyph.bounds
        center = (x0 + x1) / 2
        raw = original.get(source_name)
        centering_raw = original.get(base_name, raw)
        if centering_raw and base_name in {"i", "j", "J", "b", "d", "f", "h", "k", "l", "t"}:
            if base_name in {"i", "j"}:
                dot = [c for c in centering_raw.contours if accents.bounds((c,))[1] > knobs["x_height"]]
                if dot:
                    center = unit(sum(accents.bounds(dot)[::2]) / 2 + centering_raw.left_sidebearing)
            else:
                top = accents.bounds(centering_raw.contours)[3]
                center = unit(sum(accents._band_extent(centering_raw.contours, top - 0.05, top)) / 2 + centering_raw.left_sidebearing)
        top_gap = round(gap * 0.7) if "tall" in profile else gap
        bottom_center = unit(raw.left_sidebearing + knobs["stroke_width"] / 2) if raw and base_name == "r" else (x0 + x1) / 2
        ogonek_x = (x0 + x1) / 2
        side_x = x1
        if raw:
            ogonek_x = unit(accents._ogonek_root(base_name, raw.contours, knobs) + raw.left_sidebearing)
            top = accents.bounds(raw.contours)[3]
            side_x = unit(accents._band_extent(raw.contours, top - 0.06, top)[1] + raw.left_sidebearing)
        anchors[name] = {
            "top": (round(center), round(y1 + top_gap)),
            "bottom": (round(bottom_center), round(y0 - gap * 0.7)),
            "cedilla": (round((x0 + x1) / 2), round(y0)),
            "ogonek": (round(ogonek_x), round(y0)),
            "side": (round(side_x + unit(accents.SIDE_CARON_GAP)),
                     round(max(y1, unit(knobs["ascender"])) if base_name == "t" else y1)),
        }

    case_pairs = []
    for source in CASE_PUNCTUATION:
        if source not in font:
            continue
        target = source + ".case"
        if target not in font:
            _clone(font, source, target)
        # The text colon keeps its own dots and advance. The wider clock colon
        # remains an independent calt choice and is never changed by case.
        y0, y1 = font[target].bounds[1::2]
        font[target].move((0, round(font.info.capHeight / 2 - (y0 + y1) / 2)))
        case_pairs.append((source, target))

    # Alternate bases and punctuation carry their original pair adjustments.
    aliases = {**dotted, **dict(case_pairs)}
    for (left, right), value in list(font.kerning.items()):
        for a in (left, aliases.get(left)):
            for b in (right, aliases.get(right)):
                if a is not None and b is not None:
                    font.kerning[a, b] = value

    all_marks = set().union(*map(set, classes.values()))
    lower_marks = classes["bottom"] + classes["cedilla"] + classes["ogonek"]
    # ufo2ft's generated kern declares Latin explicitly. Declare the same
    # scripts here so selecting latn cannot drop hand-authored mark lookups.
    features = ["languagesystem DFLT dflt;\nlanguagesystem latn dflt;", font.features.text or "", _class("V17TopGlyphs", classes["top"]),
                _class("V17BelowGlyphs", lower_marks)]
    for kind, names in classes.items():
        features.append(f"markClass [{' '.join(sorted(names))}] <anchor 0 0> @V17_{kind};")
    features.append(f"markClass [{' '.join(sorted(lower_marks))}] <anchor 0 0> @V17_belowStack;")
    features += ["table GDEF {",
                 f"  GlyphClassDef [{' '.join(sorted(set(font.keys()) - all_marks))}], , [{' '.join(sorted(all_marks))}], ;",
                 "} GDEF;"]

    substitutions = []
    for base in sorted(accents.LATVIAN_COMMA_BASES & set(font.keys())):
        substitutions.append(f"  sub {base} uni0327' by uni0326;")
    if "g" in font:
        substitutions.append("  sub g uni0327' by uni0327.turned;")
    for base in sorted(accents.SIDE_CARON_BASES & set(font.keys())):
        substitutions.append(f"  sub {base} uni030C' by uni030C.side" + (".t;" if base == "t" else ";"))
    features += ["feature ccmp {", *substitutions]
    if dotted:
        features += [" lookup V17DotRemoval {", "  lookupflag UseMarkFilteringSet @V17TopGlyphs;"]
        features += [f"  sub {source}' @V17TopGlyphs by {target};" for source, target in sorted(dotted.items())]
        features += [" } V17DotRemoval;"]
    for profile in PROFILES:
        if profile == "text" or not profiles[profile]:
            continue
        features += [f" lookup V17Profile_{profile.replace('.', '_')} {{",
                     "  lookupflag UseMarkFilteringSet @V17TopGlyphs;"]
        for codepoint, target in sorted(profile_marks[profile].items()):
            features.append(f"  sub [{' '.join(sorted(profiles[profile]))}] {_mark_name(codepoint)}' by {target};")
        features += [f" }} V17Profile_{profile.replace('.', '_')};"]
    features += ["} ccmp;", "feature mark {"]
    for name in bases:
        values = " ".join(f"<anchor {xy[0]} {xy[1]}> mark @V17_{kind}" for kind, xy in anchors[name].items())
        features.append(f"  pos base {name} {values};")
    features += ["} mark;", "feature mkmk {", " lookup V17AboveStack {",
                 "  lookupflag UseMarkFilteringSet @V17TopGlyphs;"]
    for name in sorted(classes["top"]):
        x0, _, x1, top = font[name].bounds
        features.append(f"  pos mark {name} <anchor {round((x0 + x1) / 2)} {round(top + gap)}> mark @V17_top;")
    features += [" } V17AboveStack;", " lookup V17BelowStack {",
                 "  lookupflag UseMarkFilteringSet @V17BelowGlyphs;"]
    for name in sorted(lower_marks):
        x0, bottom, x1, _ = font[name].bounds
        features.append(f"  pos mark {name} <anchor {round((x0 + x1) / 2)} {round(bottom - gap * 0.7)}> mark @V17_belowStack;")
    features += [" } V17BelowStack;", "} mkmk;"]
    if case_pairs:
        features += ["feature case {", *[f"  sub {a} by {b};" for a, b in case_pairs], "} case;"]
    font.features.text = "\n".join(features) + "\n"
    font.lib["public.openTypeCategories"] = {
        name: "mark" if name in all_marks else "base" for name in font.keys()
    }
    # Enclose encoded outlines and the case alternates. Stacking is positioned
    # by mkmk, but arbitrary repeated marks are not a line-height guarantee.
    ink_y = [point.y for glyph in font for contour in glyph for point in contour]
    ascent = max(font.info.openTypeHheaAscender, math.ceil(max(ink_y, default=0) / 10) * 10)
    descent = min(font.info.openTypeHheaDescender, math.floor(min(ink_y, default=0) / 10) * 10)
    font.info.openTypeHheaAscender = font.info.openTypeOS2TypoAscender = ascent
    font.info.openTypeHheaDescender = font.info.openTypeOS2TypoDescender = descent
    font.info.openTypeOS2WinAscent = max(font.info.openTypeOS2WinAscent, ascent)
    font.info.openTypeOS2WinDescent = max(font.info.openTypeOS2WinDescent, abs(descent))
    font.glyphOrder = order + sorted(set(font.keys()) - set(order))
    font.save()
