"""Deferred Exposure Sans aperture knob.

@ref fonts/exposure-sans/SPEC.md#knob-4-aperture--deferred-stub — fail loudly
until the round-03 aperture geometry is specified.
"""

from __future__ import annotations

from typing import Any, MutableMapping


def apply(font: Any, value: object, context: MutableMapping[str, Any]) -> dict[str, object]:
    del font, value, context
    raise ValueError("aperture not implemented — see SPEC.md")


__all__ = ["apply"]
