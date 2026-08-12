"""Uniform advance-width scaling for the degraded Exposure Sans anchor.

@ref fonts/exposure-sans/SPEC.md#the-degraded-anchor — make the calibration
anchor visibly cramped without changing outlines or composite offsets.
"""

from __future__ import annotations

import math
from typing import Any, MutableMapping

from fontTools.misc.roundTools import otRound


def _rounded(value: float) -> int:
    return int(otRound(value))


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    del context
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("tracking must be a numeric advance-scale factor")
    scale = float(value)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("tracking must be a finite positive advance-scale factor")

    hmtx = font["hmtx"]
    advances_before = [advance for advance, _ in hmtx.metrics.values()]
    lsbs_before = [lsb for _, lsb in hmtx.metrics.values()]
    for glyph_name in font.getGlyphOrder():
        advance, lsb = hmtx.metrics[glyph_name]
        hmtx.metrics[glyph_name] = (
            _rounded(advance * scale),
            _rounded(lsb * scale),
        )

    # hhea is also recalculated by TTFont.save when recalcBBoxes is enabled,
    # but update both derived tables here so the in-memory report is coherent.
    font["hhea"].recalc(font)
    font["OS/2"].recalcAvgCharWidth(font)

    return {
        "status": "applied",
        "value": scale,
        "glyph_count": len(hmtx.metrics),
        "advance_width_max_before": max(advances_before),
        "advance_width_max_after": font["hhea"].advanceWidthMax,
        "x_avg_char_width": font["OS/2"].xAvgCharWidth,
        "lsb_min_before": min(lsbs_before),
        "lsb_min_after": min(lsb for _, lsb in hmtx.metrics.values()),
    }


__all__ = ["apply"]
