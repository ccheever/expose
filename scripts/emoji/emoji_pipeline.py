#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

# @ref LLP 0097#data-model — The manifest is the control plane for the whole
# pipeline, so every step shares one normalized row schema.

EMOJI_TEST_ENTRY_RE = re.compile(
    r"^(?P<codepoints>[0-9A-F ]+)\s*;\s*(?P<status>[^#]+?)\s*#\s*"
    r"(?P<emoji>\S+)\s+E(?P<emoji_version>[0-9.]+)\s+(?P<name>.+)$"
)

SOURCE_VERSION_RE = re.compile(r"^# Version:\s*(?P<value>.+)$")
SOURCE_DATE_RE = re.compile(r"^# Date:\s*(?P<value>.+)$")

SUPPORTED_STATUSES = {"fully-qualified", "component"}
SKIN_TONE_CODEPOINTS = {"1F3FB", "1F3FC", "1F3FD", "1F3FE", "1F3FF"}
GENDER_SIGN_CODEPOINTS = {"2640", "2642"}
VARIATION_SELECTOR_16 = "FE0F"
ZERO_WIDTH_JOINER = "200D"
KEYCAP_ENCLOSING_MARK = "20E3"
BLACK_FLAG = "1F3F4"
TAG_TERMINATOR = "E007F"

GENDERED_TO_NEUTRAL_BASES = {
    "1F468": "1F9D1",  # man -> person
    "1F469": "1F9D1",  # woman -> person
    "1F466": "1F9D2",  # boy -> child
    "1F467": "1F9D2",  # girl -> child
    "1F474": "1F9D3",  # old man -> older person
    "1F475": "1F9D3",  # old woman -> older person
    "1F930": "1FAC4",  # pregnant woman -> pregnant person
    "1FAC3": "1FAC4",  # pregnant man -> pregnant person
}

GROUP_PRIORITY = {
    "Smileys & Emotion": 130,
    "People & Body": 120,
    "Symbols": 115,
    "Objects": 90,
    "Travel & Places": 78,
    "Food & Drink": 74,
    "Animals & Nature": 70,
    "Activities": 58,
    "Flags": -40,
}

SUBGROUP_PRIORITY = {
    "face-smiling": 34,
    "face-affection": 33,
    "face-hand": 31,
    "face-neutral-skeptical": 29,
    "face-concerned": 31,
    "face-negative": 29,
    "emotion": 24,
    "cat-face": 18,
    "hand-fingers-open": 33,
    "hand-fingers-partial": 31,
    "hand-single-finger": 31,
    "hand-fingers-closed": 31,
    "hands": 30,
    "hand-prop": 27,
    "body-parts": 18,
    "person-gesture": 18,
    "person-role": 12,
    "person-sport": 10,
    "person-resting": 10,
    "transport-ground": 14,
    "transport-air": 11,
    "hotel": 9,
    "sky & weather": 19,
    "food-prepared": 16,
    "food-fruit": 15,
    "food-sweet": 15,
    "animal-mammal": 15,
    "animal-bird": 13,
    "animal-bug": 10,
    "plant-other": 10,
    "event": 18,
    "award-medal": 16,
    "game": 11,
    "arts & crafts": 11,
    "clothing": 10,
    "light & video": 11,
    "money": 14,
    "tool": 13,
    "computer": 16,
    "phone": 16,
    "medical": 13,
    "household": 9,
    "other-object": 8,
    "transport-sign": 17,
    "warning": 21,
    "arrow": 20,
    "religion": 8,
    "zodiac": 3,
    "av-symbol": 21,
    "gender": 8,
    "geometric": 17,
    "punctuation": 14,
    "currency": 8,
    "keycap": -10,
    "country-flag": -35,
    "subdivision-flag": -45,
}

NAME_KEYWORD_PRIORITY = {
    "heart": 16,
    "fire": 16,
    "sparkles": 15,
    "star": 11,
    "warning": 12,
    "check": 12,
    "cross mark": 12,
    "thumbs": 16,
    "folded hands": 16,
    "eyes": 13,
    "party": 14,
    "rocket": 12,
    "camera": 10,
    "phone": 11,
    "money": 11,
    "pizza": 10,
    "house": 9,
    "car": 10,
    "dog": 9,
    "cat": 9,
    "crying": 10,
    "laugh": 10,
    "thinking": 10,
    "face with tears of joy": 18,
    "red heart": 18,
    "smiling": 6,
    "grinning": 6,
}

MANUAL_PRIORITY_BOOSTS = {
    "1F602": 60,
    "2764 FE0F": 60,
    "1F44D": 56,
    "1F64F": 54,
    "1F525": 50,
    "2728": 50,
    "1F44B": 48,
    "1F44E": 48,
    "1F440": 48,
    "1F389": 47,
    "1F4AF": 47,
    "1F680": 46,
    "1F62D": 46,
    "1F97A": 45,
    "1F62C": 45,
    "1F605": 45,
    "1F914": 44,
    "1F644": 44,
    "1F923": 44,
    "1F622": 44,
    "1F60D": 43,
    "1F642": 43,
    "1F970": 42,
    "1F90D": 42,
    "1F90E": 42,
    "1F525": 42,
    "1F44C": 41,
    "1F91D": 41,
    "1F4AA": 41,
    "1F4A5": 40,
    "1F389": 40,
    "2B50": 38,
    "1F680": 38,
    "1F37F": 35,
    "1F355": 35,
    "1F354": 34,
    "1F381": 34,
    "1F31F": 34,
    "1F4F1": 33,
    "1F4B0": 33,
    "1F4B8": 33,
    "1F680": 33,
    "1F6A8": 32,
    "2705": 32,
    "274C": 32,
    "1F7E2": 31,
    "1F7E1": 31,
    "1F7E0": 31,
    "1F7E3": 31,
    "1F7E0": 31,
    "1F308": 30,
    "1F31E": 30,
    "2600 FE0F": 30,
    "2601 FE0F": 30,
    "26A1": 30,
}

SUBGROUP_BRIEF_TEMPLATES = {
    "face-smiling": "Friendly positive energy. Reads clearly as {name}, not generic happiness.",
    "face-affection": "Warm, affectionate, or flirty reaction. Keep the intent clear at text size.",
    "face-tongue": "Playful teasing expression. Should feel mischievous without turning mean.",
    "face-hand": "Reaction face plus hand gesture. Expression and hand shape both need to read instantly.",
    "face-neutral-skeptical": "Flat, skeptical, or side-eye reaction. Prioritize brows, eyes, and mouth clarity.",
    "face-sleepy": "Low-energy or sleepy reaction. Keep it distinct from sad or sick faces.",
    "face-unwell": "Sick or uncomfortable reaction. It should read as physical unwellness, not ordinary sadness.",
    "face-hat": "Face whose accessory carries meaning as much as the expression. Preserve the accessory silhouette.",
    "face-glasses": "Face where the eyewear helps define the mood. Keep both face and glasses legible at 16 px.",
    "face-concerned": "Negative or stressed reaction. It must stay distinct from nearby concern faces.",
    "face-negative": "Harsh negative emotion or threat display. Preserve clear emotional separation from angry and shocked.",
    "face-costume": "Character or costume face. Strong silhouette matters more than surface detail.",
    "cat-face": "Cat-face version of a human reaction. Keep the same emotion while preserving cat construction.",
    "emotion": "Simple symbol-style emotion marker for {name}. Readable immediately in text.",
    "hand-fingers-open": "Hand gesture that should read from silhouette first. Keep finger spacing and palm shape simple.",
    "hand-fingers-partial": "Partial-hand gesture where finger grouping carries the meaning. Avoid ambiguous anatomy.",
    "hand-single-finger": "Single-finger gesture. The intended finger and direction must read instantly.",
    "hand-fingers-closed": "Closed-hand or fist gesture. Preserve strong thumb logic and clear silhouette.",
    "hands": "Two-hand gesture. The relationship between the hands is the meaning, so spacing matters.",
    "hand-prop": "Hand plus held object. Keep the object readable without crowding the hand.",
    "body-parts": "Literal body-part symbol. Simple construction and legibility matter more than realism.",
    "person": "Readable person symbol for {name}. Favor clear pose over detail.",
    "person-gesture": "Person whose pose carries the meaning. Keep the gesture clear even at small size.",
    "person-role": "Occupation or role glyph. The defining prop or costume should read immediately.",
    "person-activity": "Activity glyph where motion and pose are more important than detail.",
    "person-sport": "Sports glyph. Silhouette and equipment need to stay clear in one glance.",
    "person-resting": "Resting or sitting person glyph. Prioritize posture and emotional read.",
    "family": "Multi-person composition. Grouping and relationships must stay understandable without clutter.",
    "person-symbol": "Bust or person-related symbol. Keep it simple and immediately scannable.",
    "animal-mammal": "Literal {name}. Favor a strong, simplified silhouette over texture.",
    "animal-bird": "Bird glyph with clear head, beak, and body read at text size.",
    "animal-amphibian": "Literal {name}. Keep the form simple and recognizable.",
    "animal-reptile": "Literal {name}. Preserve the identifying body shape.",
    "animal-marine": "Marine animal glyph. Prioritize silhouette and motion arc.",
    "animal-bug": "Tiny creature glyph. Use simple geometry so it survives at 16 px.",
    "plant-flower": "Flower glyph with clear petal structure and a clean center.",
    "plant-other": "Plant glyph. Reduce detail until the silhouette stays legible in text.",
    "sky & weather": "Weather icon that needs to read instantly in a message thread.",
    "food-fruit": "Literal fruit glyph. Simple shape and appetizing color blocking.",
    "food-prepared": "Prepared food glyph. Focus on the iconic silhouette, not garnish.",
    "food-sweet": "Sweet or dessert glyph. Keep the shape charming but not overly detailed.",
    "drink": "Drink glyph with clear vessel shape and contents read.",
    "dishware": "Object glyph for tableware. Crisp silhouette matters more than surface detail.",
    "event": "Celebration symbol that should feel lively and readable inline.",
    "award-medal": "Achievement icon. Keep hierarchy and central symbol clear.",
    "game": "Game-related object. Use a simple front-facing silhouette where possible.",
    "arts & crafts": "Creative tool or art object. Prioritize the distinctive shape.",
    "clothing": "Wearable object glyph. Strong outer silhouette is the key signal.",
    "sound": "Sound-related symbol. The wave or device shape must read cleanly.",
    "music": "Music symbol or instrument. Clear overall geometry matters most.",
    "musical-instrument": "Instrument glyph with immediately recognizable body shape.",
    "phone": "Phone-related object. Keep the device silhouette clear and modern.",
    "computer": "Screen-based device glyph. Simple geometry and legible screen/body split.",
    "light & video": "Media or light object. Favor instantly recognizable hardware shape.",
    "book-paper": "Paper or book object. Use clean page geometry and restrained detail.",
    "money": "Money or commerce symbol. Should read instantly in chat contexts.",
    "mail": "Mail glyph. Clean container plus clear send/receive symbolism.",
    "writing": "Writing tool glyph. Preserve the distinctive tip or tool shape.",
    "office": "Office object. Simplify details until the silhouette survives at text size.",
    "lock": "Security object. Clear body and shackle read with minimal detail.",
    "tool": "Tool glyph. The tool head and handle should read on first glance.",
    "science": "Science object. Keep the iconic lab silhouette, not tiny instrument detail.",
    "medical": "Medical symbol or tool. Make the medical signal impossible to miss.",
    "household": "Everyday object. Favor the most iconic view over perspective.",
    "other-object": "Literal {name}. Keep the silhouette simple, balanced, and warm.",
    "transport-ground": "Vehicle glyph that still reads clearly at inline text size.",
    "transport-water": "Watercraft glyph. Favor hull silhouette and a simple cabin read.",
    "transport-air": "Aircraft glyph. Prioritize wing/body silhouette over detail.",
    "hotel": "Building glyph. Use only the architectural cues needed for recognition.",
    "time": "Time-related symbol. Preserve the simplest legible clock or hourglass read.",
    "place-building": "Place or building glyph. Recognizable outline beats detail.",
    "place-geographic": "Landscape or landmark glyph with a simple silhouette.",
    "transport-sign": "Wayfinding symbol. Readability matters more than decoration.",
    "warning": "Alert symbol. Needs to pop immediately in a text-sized context.",
    "arrow": "Directional symbol. Strong geometry and clear direction are the whole point.",
    "religion": "Religious symbol. Respectful, simple, and immediately recognizable.",
    "av-symbol": "System-style symbol. Balance and stroke clarity matter most.",
    "gender": "Gender symbol. Keep the core symbol clear and uncluttered.",
    "geometric": "Pure shape symbol. Crisp geometry and spacing are the design.",
    "punctuation": "Text-adjacent symbol. Needs to work inline without muddying nearby type.",
    "currency": "Currency symbol. Strong recognizable form with balanced weight.",
    "keycap": "Keycap glyph. The enclosed character needs to stay clear at 16 px.",
    "country-flag": "National flag. Prioritize strong color blocking and instant country recognition.",
    "subdivision-flag": "Subdivision flag. Keep the pattern legible without tiny details.",
}

GROUP_BRIEF_TEMPLATES = {
    "Smileys & Emotion": "Reaction-heavy emoji for {name}. Prioritize emotional clarity over detail.",
    "People & Body": "Human-centered glyph for {name}. Keep pose, anatomy, and silhouette simple.",
    "Animals & Nature": "Literal {name}. Favor recognition, warmth, and a clean silhouette.",
    "Food & Drink": "Literal {name}. Use appetizing forms but avoid tiny garnish detail.",
    "Travel & Places": "Literal {name}. Preserve the most recognizable view and silhouette.",
    "Activities": "Activity glyph for {name}. Keep the central prop or pose clear.",
    "Objects": "Literal {name}. Clear silhouette matters more than surface detail.",
    "Symbols": "Symbol for {name}. Geometry and immediate recognition are the priority.",
    "Flags": "Flag glyph for {name}. Strong color separation and simple geometry matter most.",
}


@dataclass
class EmojiRecord:
    id: str
    order_index: int
    unicode_sequence: str
    emoji: str
    short_name: str
    group: str
    subgroup: str
    category: str
    qualification_status: str
    emoji_version: str
    is_component: bool
    is_base: bool
    base_id: Optional[str]
    variant_kind: str
    derivation_strategy: Optional[str]
    component_ids: List[str]
    priority_tier: Optional[str]
    priority_rank: Optional[int]
    semantic_brief: Optional[str]
    prompt_tokens: List[str]
    negative_prompt_tokens: List[str]
    reference_ids: List[str]
    status: str
    fallback_allowed: bool
    notes: str


def normalize_codepoints(codepoints: Sequence[str]) -> str:
    return " ".join(part.upper() for part in codepoints)


def sequence_id_from_codepoints(codepoints: Sequence[str]) -> str:
    return "emoji_" + "_".join(part.lower() for part in codepoints)


def dedupe_preserving_order(items: Iterable[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            result.append(item)
    return result


def load_json_file(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json_file(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=False, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def ensure_directories(paths: Sequence[Path]) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def fetch_text(url: str) -> str:
    from urllib.request import Request, urlopen

    request = Request(url, headers={"User-Agent": "Expose Emoji Pipeline/0.1"})
    with urlopen(request) as response:
        return response.read().decode("utf-8")


def download_unicode_emoji_test(url: str, output_path: Path, metadata_path: Path) -> Dict[str, Any]:
    from datetime import datetime, timezone

    body = fetch_text(url)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(body, encoding="utf-8")

    metadata = {
        "url": url,
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "size_bytes": len(body.encode("utf-8")),
    }
    write_json_file(metadata_path, metadata)
    return metadata


def is_regional_indicator(codepoint: str) -> bool:
    value = int(codepoint, 16)
    return 0x1F1E6 <= value <= 0x1F1FF


def is_flag_sequence(codepoints: Sequence[str]) -> bool:
    if len(codepoints) == 2 and all(is_regional_indicator(part) for part in codepoints):
        return True
    return bool(
        codepoints
        and codepoints[0] == BLACK_FLAG
        and TAG_TERMINATOR in codepoints
    )


def is_keycap_sequence(codepoints: Sequence[str]) -> bool:
    return bool(codepoints) and codepoints[-1] == KEYCAP_ENCLOSING_MARK


def contains_skin_tone(codepoints: Sequence[str]) -> bool:
    return any(part in SKIN_TONE_CODEPOINTS for part in codepoints)


def strip_skin_tones(codepoints: Sequence[str]) -> List[str]:
    return [part for part in codepoints if part not in SKIN_TONE_CODEPOINTS]


def strip_variation_selectors(codepoints: Sequence[str]) -> List[str]:
    return [part for part in codepoints if part != VARIATION_SELECTOR_16]


def collapse_joiners(codepoints: Sequence[str]) -> List[str]:
    result: List[str] = []
    for part in codepoints:
        if part == ZERO_WIDTH_JOINER and (not result or result[-1] == ZERO_WIDTH_JOINER):
            continue
        result.append(part)
    if result and result[-1] == ZERO_WIDTH_JOINER:
        result.pop()
    return result


def split_zwj_segments(codepoints: Sequence[str]) -> List[List[str]]:
    segments: List[List[str]] = []
    current: List[str] = []
    for part in codepoints:
        if part == ZERO_WIDTH_JOINER:
            if current:
                segments.append(current)
                current = []
            continue
        current.append(part)
    if current:
        segments.append(current)
    return segments


def classify_variant(codepoints: Sequence[str], status: str) -> Tuple[str, bool, Optional[str]]:
    if status == "component":
        return "component", False, None
    if is_flag_sequence(codepoints):
        return "flag", False, "component-composition"
    if is_keycap_sequence(codepoints):
        return "keycap", False, "component-composition"
    if contains_skin_tone(codepoints):
        return "skin-tone", False, "palette-remap"
    if (
        len(codepoints) > 1
        and codepoints[0] in GENDERED_TO_NEUTRAL_BASES
        and ZERO_WIDTH_JOINER in codepoints
    ):
        return "gender", False, "component-substitution"
    if any(part in GENDER_SIGN_CODEPOINTS for part in codepoints):
        return "gender", False, "component-substitution"
    if ZERO_WIDTH_JOINER in codepoints:
        return "zwj", False, "component-composition"
    return "base", True, None


def parse_emoji_test(emoji_test_path: Path) -> Tuple[Dict[str, Any], List[EmojiRecord]]:
    metadata: Dict[str, Any] = {"source_file": str(emoji_test_path)}
    records: List[EmojiRecord] = []
    current_group = ""
    current_subgroup = ""
    order_index = 0

    for raw_line in emoji_test_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.rstrip()
        if not line:
            continue

        version_match = SOURCE_VERSION_RE.match(line)
        if version_match:
            metadata["source_version"] = version_match.group("value").strip()
            continue

        date_match = SOURCE_DATE_RE.match(line)
        if date_match:
            metadata["source_date"] = date_match.group("value").strip()
            continue

        if line.startswith("# group: "):
            current_group = line.split(": ", 1)[1].strip()
            continue

        if line.startswith("# subgroup: "):
            current_subgroup = line.split(": ", 1)[1].strip()
            continue

        if line.startswith("#"):
            continue

        match = EMOJI_TEST_ENTRY_RE.match(line)
        if not match:
            continue

        status = match.group("status").strip()
        if status not in SUPPORTED_STATUSES:
            continue

        codepoints = normalize_codepoints(match.group("codepoints").split()).split()
        unicode_sequence = normalize_codepoints(codepoints)
        variant_kind, is_base, derivation_strategy = classify_variant(codepoints, status)
        order_index += 1

        records.append(
            EmojiRecord(
                id=sequence_id_from_codepoints(codepoints),
                order_index=order_index,
                unicode_sequence=unicode_sequence,
                emoji=match.group("emoji"),
                short_name=match.group("name").strip(),
                group=current_group,
                subgroup=current_subgroup,
                category=f"{current_group} / {current_subgroup}",
                qualification_status=status,
                emoji_version=match.group("emoji_version").strip(),
                is_component=status == "component",
                is_base=is_base,
                base_id=None,
                variant_kind=variant_kind,
                derivation_strategy=derivation_strategy,
                component_ids=[],
                priority_tier=None,
                priority_rank=None,
                semantic_brief=None,
                prompt_tokens=[],
                negative_prompt_tokens=[],
                reference_ids=[],
                status="unstarted",
                fallback_allowed=True,
                notes="",
            )
        )

    metadata["record_count"] = len(records)
    return metadata, records


def candidate_sequence_ids(
    codepoints: Sequence[str],
    id_by_sequence: Dict[str, str],
) -> List[str]:
    candidates = [
        normalize_codepoints(codepoints),
        normalize_codepoints(strip_skin_tones(codepoints)),
        normalize_codepoints(strip_variation_selectors(codepoints)),
        normalize_codepoints(strip_variation_selectors(strip_skin_tones(codepoints))),
    ]
    return [id_by_sequence[candidate] for candidate in dedupe_preserving_order(candidates) if candidate in id_by_sequence]


def derive_gender_base_id(
    codepoints: Sequence[str],
    id_by_sequence: Dict[str, str],
) -> Optional[str]:
    if codepoints and codepoints[0] in GENDERED_TO_NEUTRAL_BASES and ZERO_WIDTH_JOINER in codepoints:
        neutral = [GENDERED_TO_NEUTRAL_BASES[codepoints[0]]] + list(codepoints[1:])
        neutral_key = normalize_codepoints(neutral)
        if neutral_key in id_by_sequence:
            return id_by_sequence[neutral_key]

    stripped: List[str] = []
    for index, part in enumerate(codepoints):
        if part in GENDER_SIGN_CODEPOINTS:
            continue
        if part == VARIATION_SELECTOR_16 and index > 0 and codepoints[index - 1] in GENDER_SIGN_CODEPOINTS:
            continue
        stripped.append(part)

    collapsed = collapse_joiners(stripped)
    collapsed_key = normalize_codepoints(collapsed)
    return id_by_sequence.get(collapsed_key)


def resolve_relationships(records: Sequence[EmojiRecord]) -> None:
    id_by_sequence = {record.unicode_sequence: record.id for record in records}

    for record in records:
        codepoints = record.unicode_sequence.split()
        component_ids: List[str] = []
        base_id: Optional[str] = None

        if record.variant_kind == "skin-tone":
            stripped = normalize_codepoints(strip_skin_tones(codepoints))
            base_id = id_by_sequence.get(stripped)
            for tone in codepoints:
                if tone in SKIN_TONE_CODEPOINTS and normalize_codepoints([tone]) in id_by_sequence:
                    component_ids.append(id_by_sequence[normalize_codepoints([tone])])
            for segment in split_zwj_segments(strip_skin_tones(codepoints)):
                component_ids.extend(candidate_sequence_ids(segment, id_by_sequence))

        elif record.variant_kind == "gender":
            base_id = derive_gender_base_id(codepoints, id_by_sequence)
            for segment in split_zwj_segments(codepoints):
                component_ids.extend(candidate_sequence_ids(segment, id_by_sequence))

        elif record.variant_kind == "zwj":
            for segment in split_zwj_segments(codepoints):
                component_ids.extend(candidate_sequence_ids(segment, id_by_sequence))

        elif record.variant_kind == "flag":
            if len(codepoints) == 2 and all(is_regional_indicator(part) for part in codepoints):
                for part in codepoints:
                    component_ids.extend(candidate_sequence_ids([part], id_by_sequence))
            else:
                component_ids.extend(candidate_sequence_ids([BLACK_FLAG], id_by_sequence))

        elif record.variant_kind == "keycap":
            component_ids.extend(candidate_sequence_ids(codepoints[:1], id_by_sequence))

        record.base_id = base_id
        record.component_ids = dedupe_preserving_order(component_ids)


# @ref LLP 0097#coverage-strategy — Tiers are explicit operating queues:
# Core 100, Core 300, Daily 600, Full Base, then Derived.
def compute_priority_score(record: EmojiRecord) -> float:
    if record.is_component:
        return -10_000
    if not record.is_base:
        return -5_000

    score = 0.0
    score += GROUP_PRIORITY.get(record.group, 0)
    score += SUBGROUP_PRIORITY.get(record.subgroup, 0)
    score += MANUAL_PRIORITY_BOOSTS.get(record.unicode_sequence, 0)

    lowered_name = record.short_name.lower()
    for keyword, bonus in NAME_KEYWORD_PRIORITY.items():
        if keyword in lowered_name:
            score += bonus

    if len(record.unicode_sequence.split()) > 2:
        score -= 7
    if "flag:" in lowered_name:
        score -= 30
    if "skin tone" in lowered_name:
        score -= 40

    score -= record.order_index / 10_000.0
    return score


def assign_priority_tiers(records: Sequence[EmojiRecord]) -> Dict[str, Any]:
    base_records = [record for record in records if record.is_base and not record.is_component]
    ranked_records = sorted(base_records, key=lambda record: compute_priority_score(record), reverse=True)

    tiers = {
        "core-100": [],
        "core-300": [],
        "daily-600": [],
        "full-base": [],
        "derived": [],
    }

    for rank, record in enumerate(ranked_records, start=1):
        record.priority_rank = rank
        if rank <= 100:
            record.priority_tier = "core-100"
        elif rank <= 300:
            record.priority_tier = "core-300"
        elif rank <= 600:
            record.priority_tier = "daily-600"
        else:
            record.priority_tier = "full-base"

        record.fallback_allowed = record.priority_tier not in {"core-100", "core-300"}
        tiers[record.priority_tier].append(record.id)

    for record in records:
        if not record.is_base or record.is_component:
            record.priority_tier = "derived"
            record.priority_rank = None
            record.fallback_allowed = True
            tiers["derived"].append(record.id)

    return {
        "version": 1,
        "description": "Coverage tiers defined by LLP 0097.",
        "counts": {tier: len(ids) for tier, ids in tiers.items()},
        "tiers": [
            {
                "tier": tier,
                "count": len(ids),
                "ids": ids,
            }
            for tier, ids in tiers.items()
        ],
    }


def infer_semantic_brief(
    record: EmojiRecord,
    overrides: Dict[str, str],
) -> str:
    override = overrides.get(record.unicode_sequence)
    if override:
        return override

    template = SUBGROUP_BRIEF_TEMPLATES.get(record.subgroup)
    if template:
        return template.format(name=record.short_name)

    template = GROUP_BRIEF_TEMPLATES.get(record.group)
    if template:
        return template.format(name=record.short_name)

    if record.variant_kind == "flag":
        return f"Flag glyph for {record.short_name}. Use strong color blocking and an instantly readable silhouette."

    if record.variant_kind == "keycap":
        return f"Keycap for {record.short_name}. The enclosed character needs to stay clear at small sizes."

    return f"Literal {record.short_name}. Keep the silhouette simple, warm, and readable at 16 px."


def infer_prompt_tokens(record: EmojiRecord, style_tokens: Dict[str, Any]) -> List[str]:
    tokens: List[str] = []
    tokens.extend(style_tokens.get("style", []))
    tokens.extend(style_tokens.get("group_tokens", {}).get(record.group, []))
    tokens.extend(style_tokens.get("subgroup_tokens", {}).get(record.subgroup, []))
    tokens.append(f"emoji for {record.short_name}")

    if record.variant_kind == "skin-tone":
        tokens.append("tone-aware skin layers")
    if record.variant_kind == "flag":
        tokens.append("clean flag geometry")
    if record.variant_kind == "keycap":
        tokens.append("centered keycap character")
    if record.group == "Smileys & Emotion":
        tokens.append("face centered on canvas")
    if record.group == "People & Body":
        tokens.append("gesture-first silhouette")

    return dedupe_preserving_order(tokens)


def infer_negative_prompt_tokens(
    record: EmojiRecord,
    negative_tokens: Dict[str, Any],
) -> List[str]:
    tokens: List[str] = []
    tokens.extend(negative_tokens.get("default", []))
    tokens.extend(negative_tokens.get("group_tokens", {}).get(record.group, []))
    tokens.extend(negative_tokens.get("subgroup_tokens", {}).get(record.subgroup, []))

    if record.variant_kind == "flag":
        tokens.append("micro-details in flag pattern")
    if record.group == "Symbols":
        tokens.append("decorative backgrounds")
    if record.group == "Smileys & Emotion":
        tokens.append("uncanny realistic portrait")

    return dedupe_preserving_order(tokens)


# @ref LLP 0097#semantic-brief-generation — Start from Unicode names, then add
# handcrafted semantic overrides only for the highest-value ambiguous emoji.
def assign_briefs_and_prompts(
    records: Sequence[EmojiRecord],
    semantic_overrides: Dict[str, str],
    style_tokens: Dict[str, Any],
    negative_tokens: Dict[str, Any],
) -> None:
    for record in records:
        record.semantic_brief = infer_semantic_brief(record, semantic_overrides)
        record.prompt_tokens = infer_prompt_tokens(record, style_tokens)
        record.negative_prompt_tokens = infer_negative_prompt_tokens(record, negative_tokens)


def build_categories_artifact(records: Sequence[EmojiRecord]) -> Dict[str, Any]:
    groups: Dict[str, Dict[str, Any]] = {}

    for record in records:
        group_entry = groups.setdefault(
            record.group,
            {
                "group": record.group,
                "count": 0,
                "base_count": 0,
                "derived_count": 0,
                "subgroups": {},
            },
        )
        group_entry["count"] += 1
        if record.is_base:
            group_entry["base_count"] += 1
        else:
            group_entry["derived_count"] += 1

        subgroup_entry = group_entry["subgroups"].setdefault(
            record.subgroup,
            {
                "subgroup": record.subgroup,
                "count": 0,
                "base_count": 0,
                "derived_count": 0,
            },
        )
        subgroup_entry["count"] += 1
        if record.is_base:
            subgroup_entry["base_count"] += 1
        else:
            subgroup_entry["derived_count"] += 1

    serialized_groups = []
    for group_name, payload in groups.items():
        serialized_groups.append(
            {
                "group": group_name,
                "count": payload["count"],
                "base_count": payload["base_count"],
                "derived_count": payload["derived_count"],
                "subgroups": sorted(
                    payload["subgroups"].values(),
                    key=lambda subgroup_payload: subgroup_payload["subgroup"],
                ),
            }
        )

    return {
        "groups": sorted(serialized_groups, key=lambda payload: payload["group"]),
        "total_groups": len(serialized_groups),
    }


def build_manifest_artifact(metadata: Dict[str, Any], records: Sequence[EmojiRecord]) -> Dict[str, Any]:
    return {
        "manifest_version": 1,
        "source": metadata,
        "records": [asdict(record) for record in records],
    }


# @ref LLP 0097#automation-heuristics — Keep a small benchmark of ambiguous
# reaction-heavy emoji to test candidate ranking and prompt quality.
def build_reaction_benchmark_artifact(
    records: Sequence[EmojiRecord],
    benchmark_seed: Dict[str, Any],
) -> Dict[str, Any]:
    by_sequence = {record.unicode_sequence: record for record in records}
    samples = []

    for sample in benchmark_seed.get("samples", []):
        unicode_sequence = normalize_codepoints(sample["unicode_sequence"].split())
        record = by_sequence.get(unicode_sequence)
        if record is None:
            raise ValueError(f"Benchmark sample {unicode_sequence} not present in manifest.")

        confusables = []
        for confusable_sequence in sample.get("confusable_with", []):
            normalized = normalize_codepoints(confusable_sequence.split())
            confusable_record = by_sequence.get(normalized)
            if confusable_record is None:
                raise ValueError(
                    f"Benchmark confusable {normalized} for {unicode_sequence} not present in manifest."
                )
            confusables.append(
                {
                    "unicode_sequence": confusable_record.unicode_sequence,
                    "id": confusable_record.id,
                    "short_name": confusable_record.short_name,
                    "emoji": confusable_record.emoji,
                }
            )

        samples.append(
            {
                "label": sample["label"],
                "unicode_sequence": record.unicode_sequence,
                "id": record.id,
                "short_name": record.short_name,
                "emoji": record.emoji,
                "notes": sample.get("notes", ""),
                "confusable_with": confusables,
            }
        )

    return {
        "version": benchmark_seed.get("version", 1),
        "description": benchmark_seed.get("description", ""),
        "samples": samples,
    }


def write_sqlite_database(
    database_path: Path,
    metadata: Dict[str, Any],
    records: Sequence[EmojiRecord],
) -> None:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    if database_path.exists():
        database_path.unlink()

    connection = sqlite3.connect(database_path)
    try:
        cursor = connection.cursor()
        cursor.executescript(
            """
            CREATE TABLE manifest_metadata (
              key TEXT PRIMARY KEY,
              value TEXT NOT NULL
            );

            CREATE TABLE emoji_sequences (
              id TEXT PRIMARY KEY,
              order_index INTEGER NOT NULL,
              unicode_sequence TEXT NOT NULL,
              emoji TEXT NOT NULL,
              short_name TEXT NOT NULL,
              group_name TEXT NOT NULL,
              subgroup_name TEXT NOT NULL,
              category TEXT NOT NULL,
              qualification_status TEXT NOT NULL,
              emoji_version TEXT NOT NULL,
              is_component INTEGER NOT NULL,
              is_base INTEGER NOT NULL,
              base_id TEXT,
              variant_kind TEXT NOT NULL,
              derivation_strategy TEXT,
              component_ids_json TEXT NOT NULL,
              priority_tier TEXT NOT NULL,
              priority_rank INTEGER,
              semantic_brief TEXT NOT NULL,
              prompt_tokens_json TEXT NOT NULL,
              negative_prompt_tokens_json TEXT NOT NULL,
              reference_ids_json TEXT NOT NULL,
              status TEXT NOT NULL,
              fallback_allowed INTEGER NOT NULL,
              notes TEXT NOT NULL
            );

            CREATE INDEX idx_emoji_priority_tier ON emoji_sequences(priority_tier);
            CREATE INDEX idx_emoji_group_subgroup ON emoji_sequences(group_name, subgroup_name);
            CREATE INDEX idx_emoji_base_id ON emoji_sequences(base_id);
            CREATE INDEX idx_emoji_variant_kind ON emoji_sequences(variant_kind);
            """
        )

        cursor.executemany(
            "INSERT INTO manifest_metadata(key, value) VALUES(?, ?)",
            [(key, json.dumps(value)) for key, value in sorted(metadata.items())],
        )

        cursor.executemany(
            """
            INSERT INTO emoji_sequences (
              id, order_index, unicode_sequence, emoji, short_name,
              group_name, subgroup_name, category, qualification_status,
              emoji_version, is_component, is_base, base_id, variant_kind,
              derivation_strategy, component_ids_json, priority_tier, priority_rank,
              semantic_brief, prompt_tokens_json, negative_prompt_tokens_json,
              reference_ids_json, status, fallback_allowed, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    record.id,
                    record.order_index,
                    record.unicode_sequence,
                    record.emoji,
                    record.short_name,
                    record.group,
                    record.subgroup,
                    record.category,
                    record.qualification_status,
                    record.emoji_version,
                    int(record.is_component),
                    int(record.is_base),
                    record.base_id,
                    record.variant_kind,
                    record.derivation_strategy,
                    json.dumps(record.component_ids),
                    record.priority_tier,
                    record.priority_rank,
                    record.semantic_brief,
                    json.dumps(record.prompt_tokens),
                    json.dumps(record.negative_prompt_tokens),
                    json.dumps(record.reference_ids),
                    record.status,
                    int(record.fallback_allowed),
                    record.notes,
                )
                for record in records
            ],
        )
        connection.commit()
    finally:
        connection.close()


def validate_records(records: Sequence[EmojiRecord]) -> Dict[str, Any]:
    ids = [record.id for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate emoji IDs found in manifest.")

    sequences = [record.unicode_sequence for record in records]
    if len(sequences) != len(set(sequences)):
        raise ValueError("Duplicate unicode sequences found in manifest.")

    id_set = set(ids)
    base_records = [record for record in records if record.is_base and not record.is_component]

    for record in records:
        if record.base_id and record.base_id not in id_set:
            raise ValueError(f"{record.id} has missing base_id {record.base_id}.")
        for component_id in record.component_ids:
            if component_id not in id_set:
                raise ValueError(f"{record.id} has missing component_id {component_id}.")
        if not record.priority_tier:
            raise ValueError(f"{record.id} is missing a priority tier.")
        if not record.semantic_brief:
            raise ValueError(f"{record.id} is missing a semantic brief.")

    tier_counts = {
        "core-100": len([record for record in records if record.priority_tier == "core-100"]),
        "core-300": len([record for record in records if record.priority_tier == "core-300"]),
        "daily-600": len([record for record in records if record.priority_tier == "daily-600"]),
        "full-base": len([record for record in records if record.priority_tier == "full-base"]),
        "derived": len([record for record in records if record.priority_tier == "derived"]),
    }

    if tier_counts["core-100"] != min(100, len(base_records)):
        raise ValueError("Core 100 tier does not contain the expected number of records.")
    if tier_counts["core-300"] != max(0, min(len(base_records), 300) - min(len(base_records), 100)):
        raise ValueError("Core 300 tier does not contain the expected number of records.")
    if tier_counts["daily-600"] != max(0, min(len(base_records), 600) - min(len(base_records), 300)):
        raise ValueError("Daily 600 tier does not contain the expected number of records.")

    return {
        "record_count": len(records),
        "base_count": len(base_records),
        "derived_count": len(records) - len(base_records),
        "tier_counts": tier_counts,
    }
