"""Piecewise lowercase vertical remap for Exposure Sans candidates.

@ref fonts/exposure-sans/SPEC.md#knob-2-x_height--piecewise-vertical-remap —
descenders and cap-height ascenders hold while the lowercase body scales.
@ref LLP 0092#design-targets — lower x-height without moving cap height or
descenders.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from typing import Any, Iterable, MutableMapping

from fontTools.misc.roundTools import otRound


IDENTITY_EPSILON = 5e-4
LATIN_RANGES = ((0x0061, 0x024F), (0x1E00, 0x1EFF))
LOWERCASE_LIGATURE_NAMES = {
    "ff",
    "ffi",
    "ffl",
    "fi",
    "fl",
    "f_f",
    "f_f_i",
    "f_f_l",
    "f_i",
    "f_l",
}
_MARK_NAME_PARTS = (
    "accent",
    "acute",
    "breve",
    "caron",
    "cedilla",
    "circumflex",
    "comb",
    "commaaccent",
    "dieresis",
    "dotaccent",
    "grave",
    "hookabove",
    "hungarumlaut",
    "macron",
    "ogonek",
    "ring",
    "tilde",
)


def ot_iround(value: float) -> int:
    """Return OpenType's prescribed round-to-nearest-toward-positive-infinity."""

    return int(otRound(value))


def glyph_bounds(font: Any, glyph_name: str) -> tuple[float, float, float, float]:
    glyf = font["glyf"]
    glyph = glyf[glyph_name]
    glyph.recalcBounds(glyf)
    if not hasattr(glyph, "xMin"):
        raise ValueError(f"glyph {glyph_name!r} has no outline bounds")
    return glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax


def measure_geometry(font: Any) -> dict[str, float]:
    """Measure the flat references and round overshoots from actual outlines."""

    x_bounds = glyph_bounds(font, "x")
    o_bounds = glyph_bounds(font, "o")
    l_bounds = glyph_bounds(font, "l")
    return {
        "x_height": x_bounds[3],
        "cap_height": l_bounds[3],
        "overshoot_top": o_bounds[3] - x_bounds[3],
        "overshoot_bottom": -o_bounds[1],
    }


def _gsub_subtables(font: Any) -> Iterable[tuple[int, Any]]:
    if "GSUB" not in font:
        return
    lookup_list = getattr(font["GSUB"].table, "LookupList", None)
    if lookup_list is None:
        return
    for lookup in lookup_list.Lookup:
        for subtable in lookup.SubTable:
            if lookup.LookupType == 7:
                yield subtable.ExtensionLookupType, subtable.ExtSubTable
            else:
                yield lookup.LookupType, subtable


def _unicode_is_latin_lower(codepoint: int) -> bool:
    return any(start <= codepoint <= end for start, end in LATIN_RANGES) and (
        unicodedata.category(chr(codepoint)) == "Ll"
    )


def _mark_classifier(font: Any) -> Callable[[str], bool]:
    mark_names: set[str] = set()
    for codepoint, glyph_name in font.getBestCmap().items():
        if unicodedata.category(chr(codepoint)).startswith("M"):
            mark_names.add(glyph_name)

    if "GDEF" in font:
        glyph_class_def = getattr(font["GDEF"].table, "GlyphClassDef", None)
        if glyph_class_def is not None:
            mark_names.update(
                name for name, glyph_class in glyph_class_def.classDefs.items() if glyph_class == 3
            )

    def is_mark(glyph_name: str) -> bool:
        if glyph_name in mark_names:
            return True
        lowered = glyph_name.lower()
        return any(part in lowered for part in _MARK_NAME_PARTS)

    return is_mark


def derive_lowercase_glyphs(font: Any) -> dict[str, object]:
    """Derive lowercase glyphs, GSUB descendants, and structural components."""

    glyph_order = font.getGlyphOrder()
    glyph_set = set(glyph_order)
    cmap_lowercase = {
        glyph_name
        for codepoint, glyph_name in font.getBestCmap().items()
        if _unicode_is_latin_lower(codepoint)
    }
    affected = set(cmap_lowercase)

    # Single and ligature substitutions are the straightforward reachability
    # cases called out by the candidate spec. Iterate to a fixed point so a
    # stylistic form of a decomposed lowercase remains in the same family.
    substitutions = tuple(_gsub_subtables(font))
    changed = True
    while changed:
        changed = False
        for lookup_type, subtable in substitutions:
            if lookup_type == 1 and hasattr(subtable, "mapping"):
                for source, destination in subtable.mapping.items():
                    if source in affected and destination in glyph_set and destination not in affected:
                        affected.add(destination)
                        changed = True
            elif lookup_type == 4 and hasattr(subtable, "ligatures"):
                for first, ligatures in subtable.ligatures.items():
                    for ligature in ligatures:
                        inputs = (first, *ligature.Component)
                        if (
                            all(name in affected for name in inputs)
                            and ligature.LigGlyph in glyph_set
                            and ligature.LigGlyph not in affected
                        ):
                            affected.add(ligature.LigGlyph)
                            changed = True

    for glyph_name in glyph_order:
        if glyph_name in LOWERCASE_LIGATURE_NAMES or re.fullmatch(
            r"f(?:_?f)?_?[ijl]", glyph_name
        ):
            affected.add(glyph_name)

    is_mark = _mark_classifier(font)
    component_glyphs: set[str] = set()
    pending = list(affected)
    glyf = font["glyf"]
    while pending:
        glyph_name = pending.pop()
        glyph = glyf[glyph_name]
        if not glyph.isComposite():
            continue
        for component in glyph.components:
            component_name = component.glyphName
            # Accent/combining outlines remain untouched; only their placement
            # is remapped. Structural components are shared and move once.
            if is_mark(component_name):
                continue
            if component_name not in affected:
                affected.add(component_name)
                component_glyphs.add(component_name)
                pending.append(component_name)

    simple_glyphs = {
        name for name in affected if not glyf[name].isComposite() and not is_mark(name)
    }
    composite_glyphs = {name for name in affected if glyf[name].isComposite()}
    return {
        "affected": affected,
        "cmap_lowercase": cmap_lowercase,
        "component_glyphs": component_glyphs,
        "composite_glyphs": composite_glyphs,
        "is_mark": is_mark,
        "simple_glyphs": simple_glyphs,
    }


def _piecewise_remap(scale: float, boundary: float, cap_height: float) -> Callable[[float], float]:
    if not 0 < boundary < cap_height:
        raise ValueError(
            f"x_height remap requires 0 < body boundary < cap height, got {boundary} and {cap_height}"
        )
    upper_slope = (cap_height - scale * boundary) / (cap_height - boundary)

    def remap(y: float) -> float:
        if y <= 0:
            return y
        if y <= boundary:
            return scale * y
        if y < cap_height:
            return scale * boundary + (y - boundary) * upper_slope
        return y

    return remap


def _component_center_y(font: Any, component: Any) -> float:
    x_min, y_min, x_max, y_max = glyph_bounds(font, component.glyphName)
    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2
    xx, xy, yx, yy, dx, dy = component.getComponentInfo()[1]
    del xx, yx, dx
    return xy * center_x + yy * center_y + dy


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("x_height must be a numeric em value")
    target_em = float(value)
    if not 0.45 <= target_em <= 0.65:
        raise ValueError(f"x_height {target_em}em is outside the supported safety range")

    geometry_before = measure_geometry(font)
    units_per_em = font["head"].unitsPerEm
    scale = target_em * units_per_em / geometry_before["x_height"]
    context["x_height_scale"] = scale
    old_sx_height = font["OS/2"].sxHeight

    if abs(scale - 1.0) < IDENTITY_EPSILON:
        # @ref fonts/exposure-sans/SPEC.md#knob-2-x_height--piecewise-vertical-remap —
        # the 0.5459 anchor must preserve the instancer's outline bytes.
        new_sx_height = ot_iround(scale * old_sx_height)
        if new_sx_height != old_sx_height:
            raise ValueError(
                "identity x_height tolerance would change OS/2.sxHeight; tighten the candidate value"
            )
        return {
            "status": "identity-noop",
            "value": target_em,
            "s": scale,
            "boundary": None,
            "mark_components_adjusted": 0,
            "points_remapped": 0,
        }

    boundary = (
        geometry_before["x_height"]
        + geometry_before["overshoot_top"]
        + 28
    )
    cap_height = geometry_before["cap_height"]
    remap = _piecewise_remap(scale, boundary, cap_height)
    lower = context["lowercase"]
    glyf = font["glyf"]

    points_remapped = 0
    for glyph_name in sorted(lower["simple_glyphs"]):
        glyph = glyf[glyph_name]
        coordinates, _, _ = glyph.getCoordinates(glyf)
        for point_index, (x, y) in enumerate(coordinates):
            coordinates[point_index] = (x, remap(y))
            points_remapped += 1

    mark_components_adjusted = 0
    is_mark = lower["is_mark"]
    for glyph_name in sorted(lower["composite_glyphs"]):
        glyph = glyf[glyph_name]
        for component in glyph.components:
            if not is_mark(component.glyphName):
                continue
            if not hasattr(component, "y"):
                raise ValueError(
                    f"lowercase composite {glyph_name} uses point-matched mark component {component.glyphName}"
                )
            center_y = _component_center_y(font, component)
            component.y += remap(center_y) - center_y
            mark_components_adjusted += 1

    font["OS/2"].sxHeight = ot_iround(scale * old_sx_height)
    return {
        "status": "applied",
        "value": target_em,
        "s": scale,
        "boundary": boundary,
        "mark_components_adjusted": mark_components_adjusted,
        "points_remapped": points_remapped,
    }


__all__ = [
    "IDENTITY_EPSILON",
    "apply",
    "derive_lowercase_glyphs",
    "glyph_bounds",
    "measure_geometry",
    "ot_iround",
]
