"""Ballot generation for Exciting tournament rounds.

@ref LLP 0164#part-5-tournament — blinded pairwise ballots, both presentation
orders, anchors mixed in, Chicago never present.

Takes candidate ids whose harness renders exist under
fonts/exciting/harness/<id>/unlabeled/, and emits:

  fonts/exciting/tournament/<round>/ballots.json
  fonts/exciting/tournament/<round>/blind/<pres_id>/A-<size>px-<slug>.png
  fonts/exciting/tournament/<round>/blind/<pres_id>/B-<size>px-<slug>.png

Judges are shown only the blind/ copies: filenames carry specimen size and
string slug but nothing identifying the candidate. The mapping back to
candidates lives only in ballots.json, which judges never read.
"""
from __future__ import annotations

import argparse
import itertools
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
HARNESS = REPO / "fonts" / "exciting" / "harness"
TOURNAMENT = REPO / "fonts" / "exciting" / "tournament"

QUESTIONS = {
    "presence": "At a glance, which sample reads as more confident?",
    "deliberate": (
        "Which looks like a typeface someone chose deliberately for a new "
        "product, rather than one borrowed from another era?"
    ),
    "counters": (
        "In which do the enclosed white shapes inside the letters stay open "
        "and distinct, especially at the smallest size?"
    ),
    "evenness": (
        "Which has more even dark weight across the whole string, with no "
        "clogged dark spots where strokes meet?"
    ),
}


def cells_for(candidate: str, sizes: list, polarities: list, slugs: list) -> list:
    """Pick the unlabeled cell images for a candidate, sorted deterministically."""
    root = HARNESS / candidate / "unlabeled"
    if not root.is_dir():
        raise SystemExit("no harness renders for candidate %r (%s)" % (candidate, root))
    picked = []
    for png in sorted(root.glob("*.png")):
        # filename convention: <size>px-<polarity>-<slug>.png
        stem = png.stem
        parts = stem.split("-", 2)
        if len(parts) != 3:
            continue
        size, polarity, slug = parts[0].rstrip("px"), parts[1], parts[2]
        if int(size) in sizes and polarity in polarities and slug in slugs:
            picked.append({"size_px": int(size), "polarity": polarity,
                           "slug": slug, "path": png})
    if not picked:
        raise SystemExit(
            "candidate %r has no cells matching sizes=%s polarities=%s slugs=%s"
            % (candidate, sizes, polarities, slugs))
    return picked


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--round", required=True, help="e.g. round-01")
    ap.add_argument("--candidates", required=True,
                    help="comma-separated candidate ids (harness dirs)")
    ap.add_argument("--anchors", default="",
                    help="comma-separated anchor ids; paired against every candidate")
    ap.add_argument("--sizes", default="17,24,48")
    ap.add_argument("--polarities", default="dark,light")
    ap.add_argument("--strings", default="nnoonn,HHOO,HOOnnoOH",
                    help="string slugs to include")
    ap.add_argument("--questions", default="presence,deliberate,counters,evenness")
    args = ap.parse_args()

    cands = [c for c in args.candidates.split(",") if c]
    anchors = [a for a in args.anchors.split(",") if a]
    sizes = [int(s) for s in args.sizes.split(",")]
    polarities = args.polarities.split(",")
    slugs = args.strings.split(",")
    questions = {q: QUESTIONS[q] for q in args.questions.split(",")}

    pairs = [tuple(sorted(p)) for p in itertools.combinations(cands, 2)]
    pairs += [tuple(sorted((c, a))) for c in cands for a in anchors]
    pairs = sorted(set(pairs))

    round_dir = TOURNAMENT / args.round
    blind = round_dir / "blind"
    if blind.exists():
        shutil.rmtree(blind)
    blind.mkdir(parents=True)

    ballots = []
    pres_n = 0
    for pi, (x, y) in enumerate(pairs):
        pair_id = "p%02d" % pi
        for order, (left, right) in (("AB", (x, y)), ("BA", (y, x))):
            pres_id = "pres-%03d" % pres_n
            pres_n += 1
            pres_dir = blind / pres_id
            pres_dir.mkdir()
            images = []
            for side, cand in (("A", left), ("B", right)):
                for cell in cells_for(cand, sizes, polarities, slugs):
                    name = "%s-%dpx-%s-%s.png" % (side, cell["size_px"],
                                                   cell["polarity"], cell["slug"])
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
        "sizes_px": sizes,
        "polarities": polarities,
        "strings": slugs,
        "presentations": ballots,
    }
    round_dir.mkdir(parents=True, exist_ok=True)
    (round_dir / "ballots.json").write_text(json.dumps(out, indent=2) + "\n")
    print("wrote %d presentations (%d pairs) to %s"
          % (len(ballots), len(pairs), round_dir / "ballots.json"))


if __name__ == "__main__":
    main()
