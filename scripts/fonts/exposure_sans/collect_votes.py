"""Join raw Exposure Sans judge outputs with ballots.json into a votes file.

Raw judge files live in fonts/exposure-sans/tournament/<round>/votes-raw/ named
<judge>--<anything>.json, each containing
{"pres-000": {"invisibility": {"winner": "A", "evidence": "..."}, ...}, ...}.
Output: fonts/exposure-sans/tournament/<round>/votes.json for the shared
scripts/fonts/exciting/bradley_terry.py aggregator.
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

    round_dir = REPO / "fonts" / "exposure-sans" / "tournament" / args.round
    ballots = json.loads((round_dir / "ballots.json").read_text())
    by_pres = {presentation["pres_id"]: presentation for presentation in ballots["presentations"]}
    questions = set(ballots["questions"])

    votes = []
    seen = set()
    problems = []
    for raw in sorted((round_dir / "votes-raw").glob("*.json")):
        judge = raw.name.split("--")[0]
        data = json.loads(raw.read_text())
        for pres_id, answers in data.items():
            presentation = by_pres.get(pres_id)
            if presentation is None:
                problems.append("%s: unknown %s" % (raw.name, pres_id))
                continue
            key = (judge, pres_id)
            if key in seen:
                problems.append("%s: duplicate %s for %s" % (raw.name, pres_id, judge))
                continue
            seen.add(key)
            missing = questions - answers.keys()
            if missing:
                problems.append("%s: %s missing questions %s" % (raw.name, pres_id, sorted(missing)))
            for question, answer in answers.items():
                if question not in questions:
                    problems.append("%s: unknown question %r" % (raw.name, question))
                    continue
                winner = answer.get("winner", "").strip().upper()
                if winner not in ("A", "B", "TIE"):
                    problems.append(
                        "%s: %s/%s bad winner %r"
                        % (raw.name, pres_id, question, winner)
                    )
                    continue
                votes.append({
                    "pair_id": presentation["pair_id"],
                    "left": presentation["left"],
                    "right": presentation["right"],
                    "order": presentation["order"],
                    "judge": judge,
                    "question": question,
                    "winner": {"A": "left", "B": "right", "TIE": "tie"}[winner],
                    "evidence": answer.get("evidence", ""),
                    "pres_id": pres_id,
                })

    expected = len(by_pres) * len(questions)
    judges = sorted({judge for judge, _ in seen})
    if not judges:
        problems.append("no judge presentations received")
    for judge in judges:
        missing = set(by_pres) - {pres for who, pres in seen if who == judge}
        if missing:
            problems.append("%s: missing presentations %s" % (judge, sorted(missing)))
    if problems:
        raise SystemExit("Incomplete or invalid votes; no output written:\n" + "\n".join(problems))
    out = {"round": args.round, "votes": votes}
    (round_dir / "votes.json").write_text(json.dumps(out, indent=2) + "\n")
    judges = sorted({vote["judge"] for vote in votes})
    for judge in judges:
        count = sum(1 for vote in votes if vote["judge"] == judge)
        print("%s: %d votes (expected %d)" % (judge, count, expected))
    print("wrote %d votes to %s" % (len(votes), round_dir / "votes.json"))


if __name__ == "__main__":
    main()
