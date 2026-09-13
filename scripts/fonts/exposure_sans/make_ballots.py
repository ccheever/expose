"""Ballot generation for Exposure Sans tournament rounds.

@ref LLP 0096#part-6--stage-d-the-tournament — neutral pairwise judging
@ref LLP 0160#the-tournament — blinded pairs, both orders, and anchor policy

Takes candidate ids whose harness renders exist under
fonts/exposure-sans/harness/<id>/unlabeled/, and emits:

  fonts/exposure-sans/tournament/<round>/ballots.json
  fonts/exposure-sans/tournament/<round>/blind/<pres_id>/A-<cell>.png
  fonts/exposure-sans/tournament/<round>/blind/<pres_id>/B-<cell>.png

Judges are shown only the blind/ copies. The mapping back to candidates lives
only in ballots.json, which judges never read.
"""
from __future__ import annotations

import argparse
import itertools
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HARNESS = REPO / "fonts" / "exposure-sans" / "harness"
TOURNAMENT = REPO / "fonts" / "exposure-sans" / "tournament"

DEFAULT_CELLS = (
    "long-form:12:w400:dark,long-form:14:w400:dark,"
    "long-form:24:w400:dark,system-ui:12:w400:dark,"
    "system-ui:14:w400:dark,system-ui:17:w400:dark,"
    "clock-status:12:w400:light,clock-status:14:w400:light,"
    "clock-status:24:w400:light"
)

QUESTIONS = {
    "invisibility": (
        "Read both paragraph samples. In which does the typeface call less "
        "attention to itself while remaining easy to read — nothing to "
        "notice, just text?"),
    "wordshape": (
        "In which do word shapes resolve faster at the smallest sizes — you "
        "recognize whole words at a glance rather than letter by letter?"),
    "color": (
        "Which paragraph has more even typographic color — a uniform gray "
        "when you squint, with fewer dark, light, or spotty patches?"),
    "openness": (
        "In which do c, e, s, and a stay more open and clearly "
        "distinguishable at the smallest sizes (12–14px)?"),
}


def parse_cells(raw: str) -> list[tuple[str, int, str, str]]:
    """Parse slug:size:weight:polarity tuples, preserving caller order."""
    cells = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        parts = item.split(":")
        if len(parts) != 4:
            raise ValueError("cell %r must be slug:size:weight:polarity" % item)
        slug, raw_size, weight, polarity = parts
        try:
            size = int(raw_size)
        except ValueError as error:
            raise ValueError("cell %r has non-integer size %r" % (item, raw_size)) from error
        if not slug or size <= 0:
            raise ValueError("cell %r must have a slug and a positive size" % item)
        if weight not in ("w400", "w700"):
            raise ValueError("cell %r has invalid weight %r" % (item, weight))
        if polarity not in ("dark", "light"):
            raise ValueError("cell %r has invalid polarity %r" % (item, polarity))
        cell = (slug, size, weight, polarity)
        if cell in cells:
            raise ValueError("duplicate cell %r" % item)
        cells.append(cell)
    if not cells:
        raise ValueError("--cells must contain at least one cell")
    return cells


def parse_cell_filename(path: Path) -> tuple[str, int, str, str] | None:
    """Return the selection tuple encoded by a weighted harness filename."""
    parts = path.stem.split("-", 3)
    if len(parts) != 4 or not parts[0].endswith("px"):
        return None
    try:
        size = int(parts[0][:-2])
    except ValueError:
        return None
    weight, polarity, slug = parts[1:]
    if weight not in ("w400", "w700") or polarity not in ("dark", "light"):
        return None
    return slug, size, weight, polarity


def cells_for(candidate: str, wanted: list[tuple[str, int, str, str]]) -> list[dict]:
    """Pick the explicitly configured cell images for one candidate."""
    root = HARNESS / candidate / "unlabeled"
    if not root.is_dir():
        raise SystemExit("no harness renders for candidate %r (%s)" % (candidate, root))

    available = {}
    for png in sorted(root.glob("*.png")):
        key = parse_cell_filename(png)
        if key is not None:
            available[key] = png

    missing = [cell for cell in wanted if cell not in available]
    if missing:
        formatted = ["%s:%d:%s:%s" % cell for cell in missing]
        raise SystemExit(
            "candidate %r is missing configured cells: %s"
            % (candidate, ", ".join(formatted))
        )

    return [
        {
            "slug": slug,
            "size_px": size,
            "weight": weight,
            "polarity": polarity,
            "path": available[(slug, size, weight, polarity)],
        }
        for slug, size, weight, polarity in wanted
    ]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--round", required=True, help="e.g. round-01")
    ap.add_argument("--candidates", required=True,
                    help="comma-separated candidate ids (harness dirs)")
    ap.add_argument("--anchors", default="",
                    help="comma-separated anchor ids; paired against every candidate")
    ap.add_argument("--cells", default=DEFAULT_CELLS,
                    help="comma-separated slug:size:weight:polarity tuples")
    ap.add_argument(
        "--questions", default="invisibility,wordshape,color,openness",
        help="comma-separated question ids",
    )
    args = ap.parse_args()

    cands = [candidate.strip() for candidate in args.candidates.split(",") if candidate.strip()]
    anchors = [anchor.strip() for anchor in args.anchors.split(",") if anchor.strip()]
    if not cands:
        ap.error("--candidates must contain at least one candidate")
    if len(cands) != len(set(cands)) or len(anchors) != len(set(anchors)):
        ap.error("candidate and anchor ids must not contain duplicates")
    overlap = sorted(set(cands) & set(anchors))
    if overlap:
        ap.error("ids cannot be both candidates and anchors: %s" % ", ".join(overlap))
    try:
        cells = parse_cells(args.cells)
        questions = {q: QUESTIONS[q] for q in args.questions.split(",")}
    except (ValueError, KeyError) as error:
        ap.error(str(error))

    pairs = [tuple(sorted(pair)) for pair in itertools.combinations(cands, 2)]
    pairs += [tuple(sorted((candidate, anchor))) for candidate in cands for anchor in anchors]
    pairs = sorted(set(pairs))
    # @ref LLP 0160#the-tournament — an identical-image control must permit an honest tie.
    pairs.append((cands[0], cands[0]))

    round_dir = TOURNAMENT / args.round
    blind = round_dir / "blind"
    if blind.exists():
        shutil.rmtree(blind)
    blind.mkdir(parents=True)

    ballots = []
    pres_n = 0
    for pair_n, (x, y) in enumerate(pairs):
        pair_id = "p%02d" % pair_n
        for order, (left, right) in (("AB", (x, y)), ("BA", (y, x))):
            pres_id = "pres-%03d" % pres_n
            pres_n += 1
            pres_dir = blind / pres_id
            pres_dir.mkdir()
            images = []
            for side, candidate in (("A", left), ("B", right)):
                for cell in cells_for(candidate, cells):
                    name = "%s-%dpx-%s-%s-%s.png" % (
                        side,
                        cell["size_px"],
                        cell["weight"],
                        cell["polarity"],
                        cell["slug"],
                    )
                    shutil.copyfile(cell["path"], pres_dir / name)
                    images.append(name)
            ballots.append({
                "pres_id": pres_id, "pair_id": pair_id,
                "left": left, "right": right, "order": order,
                "dir": str(pres_dir.relative_to(REPO)),
                "images": sorted(images),
            })

    out = {
        "round": args.round,
        "questions": questions,
        "candidates": cands,
        "anchors": anchors,
        "sizes_px": list(dict.fromkeys(size for _, size, _, _ in cells)),
        "polarities": list(dict.fromkeys(polarity for _, _, _, polarity in cells)),
        "strings": list(dict.fromkeys(slug for slug, _, _, _ in cells)),
        "presentations": ballots,
    }
    round_dir.mkdir(parents=True, exist_ok=True)
    (round_dir / "ballots.json").write_text(json.dumps(out, indent=2) + "\n")
    print("wrote %d presentations (%d pairs) to %s"
          % (len(ballots), len(pairs), round_dir / "ballots.json"))


if __name__ == "__main__":
    main()
