"""Ordered Exposure Sans candidate knob registry.

@ref fonts/exposure-sans/SPEC.md#architecture-the-candidate-fast-path — candidate
knobs are deterministic transforms over pinned static instances.
@ref LLP 0160#the-knob-layer — knobs are composable and order-declared.
"""

from __future__ import annotations

from collections import OrderedDict
from typing import Any, Mapping, MutableMapping

from . import aperture, bar_weight, overshoot, tracking, x_height


APPLICATION_ORDER = (
    "bar_weight",
    "x_height",
    "overshoot",
    "aperture",
    "tracking",
)

REGISTRY = OrderedDict(
    (
        ("bar_weight", bar_weight),
        ("x_height", x_height),
        ("overshoot", overshoot),
        ("aperture", aperture),
        ("tracking", tracking),
    )
)


def apply_all(
    font: Any,
    values: Mapping[str, object],
    context: MutableMapping[str, Any],
) -> dict[str, object]:
    """Apply every non-null knob in the one permitted order."""

    unknown = sorted(set(values) - set(REGISTRY))
    if unknown:
        raise ValueError(f"unknown knob(s): {', '.join(unknown)}")

    reports: dict[str, object] = {}
    for name, module in REGISTRY.items():
        value = values.get(name)
        if value is None:
            reports[name] = {"status": "skipped", "value": None}
            continue
        reports[name] = module.apply(font, value, context)
    return reports


__all__ = ["APPLICATION_ORDER", "REGISTRY", "apply_all"]
