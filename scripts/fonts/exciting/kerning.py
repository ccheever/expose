"""Write authored pair adjustments into UFO kerning for OpenType compilation."""
# @ref LLP 0164#optical-polish-and-kerning — pair spacing is original, explicit, and accent-aware

from __future__ import annotations

from collections import defaultdict

import accents
import expand


def apply(font, config: dict, scale: float = 1.0) -> None:
    families = defaultdict(list)
    for name, (_, base, _) in accents.recipes(config).items():
        families[base].append(name)
    # Letters that are not canonical compositions (barred, stroked, joined)
    # declare the letter whose exposed edges they share.
    for name, base in sorted(config.get('kerning_inherit', {}).items()):
        families[base].append(name)
    declared = {name for names in config.get('inventory', {}).values() for name in names}
    pairs = {}
    for index, rule in enumerate(config.get('kerning', [])):
        if not isinstance(rule, dict) or set(rule) != {'left', 'right', 'adjust'}:
            raise expand.ExpansionError(f'kerning rule {index}: expected left, right, adjust')
        sides = []
        for side in ('left', 'right'):
            names = rule[side]
            if not isinstance(names, list) or not names or any(not isinstance(n, str) or n not in declared for n in names):
                raise expand.ExpansionError(f'kerning rule {index}: invalid {side} glyph names')
            expanded = {member for name in names for member in [name] + families[name]}
            sides.append(sorted(expanded & set(font.keys())))
        adjustment = expand._round_upm(expand._finite_number(rule['adjust'], f'kerning rule {index}.adjust'), scale)
        for left in sides[0]:
            for right in sides[1]:
                pair = (left, right)
                if pair in pairs and pairs[pair] != adjustment:
                    raise expand.ExpansionError(f'conflicting kerning rules for {left}/{right}')
                pairs[pair] = adjustment
    for pair, adjustment in sorted(pairs.items()):
        font.kerning[pair] = adjustment
