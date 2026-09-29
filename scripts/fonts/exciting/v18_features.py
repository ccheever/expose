"""Opt-in capital context, spacing variants and derived coverage for Exciting v18.

The runtime shapes with default features only, so capital-height punctuation
and wider word spaces between capitals are chosen by `calt` from their
neighbours, the way v16 already chooses the clock colon and case dashes. The
explicit `case` feature gains the same forms for callers that request it.
Every outline here is a translated copy of an original Exciting glyph.
"""
# @ref LLP 0164#v18-weight-construction-spacing-and-capital-context — contextual capital forms need no runtime feature request
# @ref fonts/exciting/SPEC.md#16-v18-components-coverage-and-case — case forms are copies moved to the capital axis

from __future__ import annotations

from pathlib import Path
import unicodedata

from defcon import Font
from fontTools.pens.transformPen import TransformPen

import expand


def _clone(font, source: str, destination: str, dy: int = 0, codepoint: int | None = None):
    glyph = font.newGlyph(destination)
    glyph.width = font[source].width
    font[source].draw(TransformPen(glyph.getPen(), (1, 0, 0, 1, 0, dy)))
    if codepoint is not None:
        glyph.unicodes = [codepoint]
    return glyph


def _class(name: str, members) -> str:
    return f"@{name} = [{' '.join(members)}];"


def apply(ufo_path: Path, knobs: dict, config: dict) -> None:
    """Augment the UFO after the v17 stage and before spacing safety and fontmake."""
    spec = config.get("features_v18")
    if not spec:
        return
    font = Font(ufo_path)
    scale = expand.design_scale(config, knobs)
    order = list(font.glyphOrder)
    cap, xh = font.info.capHeight, font.info.xHeight

    # Dotless j is the dot-removed j used for combining marks, now encoded.
    derived = {}
    if "j.nodot" in font and "uni0237" not in font:
        _clone(font, "j.nodot", "uni0237", codepoint=0x0237)
        derived["uni0237"] = "j"

    # Inverted marks rise so their dot tops the capitals and their foot sits
    # on the baseline; the middle dot moves to the capitals' middle.
    case_forms = {}
    for source in ("exclamdown", "questiondown"):
        if source in font:
            case_forms[source] = _clone(font, source, source + ".case", dy=cap - xh).name
    if "periodcentered" in font:
        y0, y1 = font["periodcentered"].bounds[1::2]
        case_forms["periodcentered"] = _clone(
            font, "periodcentered", "periodcentered.case", dy=round(cap / 2 - (y0 + y1) / 2)).name
    extra = expand._round_upm(expand._finite_number(spec.get("case_space_em", 0), "features_v18.case_space_em"), scale)
    if "space" in font and extra > 0:
        space_case = font.newGlyph("space.case")
        space_case.width = font["space"].width + extra
        case_forms["space"] = "space.case"

    # Alternates keep their source's pairs, as v17's case punctuation does.
    aliases = {**{target: source for target, source in derived.items()},
               **{target: source for source, target in case_forms.items()}}
    for (left, right), value in list(font.kerning.items()):
        for new_left in [left] + [t for t, s in aliases.items() if s == left]:
            for new_right in [right] + [t for t, s in aliases.items() if s == right]:
                if (new_left, new_right) not in font.kerning:
                    font.kerning[new_left, new_right] = value

    caps = sorted(glyph.name for glyph in font if glyph.unicodes
                  and unicodedata.category(chr(glyph.unicodes[0])) in {"Lu", "Nd"})
    features = [font.features.text or "", _class("V18Caps", caps), _class("V18Space", ["space", "space.case"])]
    features += ["feature calt {", " lookup V18CapitalPunctuation {"]
    if "colon.case" in font:
        # Two capitals or figures before: "WARNING:", "PIN:", "ERROR 404:".
        features.append("  sub @V18Caps @V18Caps colon' by colon.case;")
    for source in ("exclamdown", "questiondown"):
        if source in case_forms:
            # Only before an all-caps word; "¡Hola!" keeps its hanging mark.
            features.append(f"  sub {source}' @V18Caps @V18Caps by {case_forms[source]};")
    if "periodcentered" in case_forms:
        features.append("  sub @V18Caps periodcentered' @V18Caps by periodcentered.case;")
        features.append("  sub @V18Caps @V18Space periodcentered' @V18Space @V18Caps by periodcentered.case;")
    features += [" } V18CapitalPunctuation;"]
    if "space" in case_forms:
        # Between capital words a text space reads narrower than a capital
        # counter; a single capital or figure on one side still counts.
        features += [" lookup V18CapitalSpace {",
                     "  sub @V18Caps @V18Caps space' @V18Caps by space.case;",
                     "  sub @V18Caps space' @V18Caps @V18Caps by space.case;"]
        if "periodcentered" in case_forms:
            features += ["  sub @V18Caps space' periodcentered.case by space.case;",
                         "  sub periodcentered.case space' @V18Caps by space.case;"]
        if "colon.case" in font:
            features += ["  sub colon.case space' @V18Caps by space.case;"]
        features += [" } V18CapitalSpace;"]
    features += ["} calt;"]
    if case_forms:
        features += ["feature case {", *[f"  sub {s} by {t};" for s, t in sorted(case_forms.items())], "} case;"]
    font.features.text = "\n".join(features) + "\n"
    categories = dict(font.lib.get("public.openTypeCategories", {}))
    for name in list(derived) + list(case_forms.values()):
        categories[name] = "base"
    font.lib["public.openTypeCategories"] = categories
    font.glyphOrder = order + sorted(set(font.keys()) - set(order))
    font.save()
