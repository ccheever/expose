"""Join raw judge outputs with ballots.json into a votes file.

Raw judge files live in fonts/exciting/tournament/<round>/votes-raw/ named
<judge>--<anything>.json, each containing
{"pres-000": {"presence": {"winner": "A", "evidence": "..."}, ...}, ...}.
Output: fonts/exciting/tournament/<round>/votes.json for bradley_terry.py.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--round", required=True)
    args = ap.parse_args()

    round_dir = REPO / "fonts" / "exciting" / "tournament" / args.round
    ballots = json.loads((round_dir / "ballots.json").read_text())
    by_pres = {p["pres_id"]: p for p in ballots["presentations"]}
    questions = set(ballots["questions"])

    votes = []
    seen = set()
    problems = []
    for raw in sorted((round_dir / "votes-raw").glob("*.json")):
        judge = raw.name.split("--")[0]
        data = json.loads(raw.read_text())
        for pres_id, answers in data.items():
            pres = by_pres.get(pres_id)
            if pres is None:
                problems.append("%s: unknown %s" % (raw.name, pres_id))
                continue
            key = (judge, pres_id)
            if key in seen:
                problems.append("%s: duplicate %s for %s" % (raw.name, pres_id, judge))
                continue
            seen.add(key)
            for q, ans in answers.items():
                if q not in questions:
                    problems.append("%s: unknown question %r" % (raw.name, q))
                    continue
                w = ans.get("winner", "").strip().upper()
                if w not in ("A", "B"):
                    problems.append("%s: %s/%s bad winner %r" % (raw.name, pres_id, q, w))
                    continue
                votes.append({
                    "pair_id": pres["pair_id"],
                    "left": pres["left"],
                    "right": pres["right"],
                    "order": pres["order"],
                    "judge": judge,
                    "question": q,
                    "winner": "left" if w == "A" else "right",
                    "evidence": ans.get("evidence", ""),
                    "pres_id": pres_id,
                })

    expected = len(by_pres) * len(questions)
    out = {"round": args.round, "votes": votes}
    (round_dir / "votes.json").write_text(json.dumps(out, indent=2) + "\n")
    judges = sorted({v["judge"] for v in votes})
    for j in judges:
        n = sum(1 for v in votes if v["judge"] == j)
        print("%s: %d votes (expected %d)" % (j, n, expected))
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  " + p)
    print("wrote %d votes to %s" % (len(votes), round_dir / "votes.json"))


if __name__ == "__main__":
    main()
