"""Bradley-Terry aggregation for Exciting tournament rounds.

@ref LLP 0160#the-tournament — pairwise votes, both presentation orders,
aggregated by Bradley-Terry MLE; position bias measured from order disagreement.

Pure python (no numpy in the fonts venv). Input: a votes JSON produced by the
judging pass; output: strengths, ranking, per-pair tallies, and diagnostics.

Vote file format (one JSON with a list of vote records):
{
  "round": "round-01",
  "votes": [
    {"pair_id": "p03", "left": "cand-sw170", "right": "anchor-inter-black",
     "order": "AB",             # AB = canonical order, BA = flipped presentation
     "judge": "opus-primary",
     "question": "presence",    # which decomposed question this vote answers
     "winner": "left"}          # "left"/"right" as PRESENTED, or "tie"
  ]
}
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

MIN_DECISIVE_VOTES = 24
MIN_PAIR_DECISIVE_VOTES = 8


def normalize_votes(votes: list) -> list:
    """Resolve presented left/right back to canonical candidate ids."""
    out = []
    for v in votes:
        a, b = v["left"], v["right"]
        if v["winner"] not in ("left", "right", "tie"):
            raise ValueError("unknown vote winner: %r" % v["winner"])
        winner = None if v["winner"] == "tie" else a if v["winner"] == "left" else b
        loser = None if winner is None else b if winner == a else a
        out.append({**v, "winner_id": winner, "loser_id": loser})
    return out


def bradley_terry(wins: dict, ids: list, iters: int = 2000, tol: float = 1e-10) -> dict:
    """MLE via the standard minorization-maximization iteration.

    wins[(i, j)] = number of times i beat j. Returns id -> strength (sums to 1).
    A tiny prior (0.05 pseudo-wins each way per observed pair) keeps strengths
    finite when a candidate never loses.
    """
    if not ids:
        return {}
    pseudo = defaultdict(float)
    for (i, j), n in wins.items():
        pseudo[(i, j)] += n + 0.05
        pseudo[(j, i)] += 0.05
    p = {i: 1.0 for i in ids}
    for _ in range(iters):
        new = {}
        for i in ids:
            num = sum(n for (a, _), n in pseudo.items() if a == i)
            den = 0.0
            for j in ids:
                if j == i:
                    continue
                nij = pseudo.get((i, j), 0.0) + pseudo.get((j, i), 0.0)
                if nij:
                    den += nij / (p[i] + p[j])
            new[i] = num / den if den else p[i]
        s = sum(new.values())
        new = {k: v / s for k, v in new.items()}
        delta = max(abs(new[k] - p[k]) for k in ids)
        p = new
        if delta < tol:
            break
    return p


def analyze(vote_file: Path) -> dict:
    data = json.loads(vote_file.read_text())
    all_votes = normalize_votes(data["votes"])
    controls = [v for v in all_votes if v["left"] == v["right"]]
    failed_judges = {v["judge"] for v in controls if v["winner_id"] is not None}
    votes = [v for v in all_votes if v["left"] != v["right"] and v["judge"] not in failed_judges]
    ids = sorted({v["left"] for v in votes} | {v["right"] for v in votes})

    wins = defaultdict(float)
    ties = defaultdict(int)
    for v in votes:
        if v["winner_id"] is None:
            ties[tuple(sorted((v["left"], v["right"])))] += 1
        else:
            wins[(v["winner_id"], v["loser_id"])] += 1.0

    # Abstentions must not manufacture equal-strength evidence. Only rank a
    # connected graph of decisive comparisons; disconnected components have
    # no identifiable relative scale under Bradley-Terry.
    reached = set(ids[:1])
    while True:
        extended = reached | {j for i, j in wins if i in reached} | {i for i, j in wins if j in reached}
        if extended == reached:
            break
        reached = extended
    connected = bool(wins) and reached == set(ids)
    decisive_count = int(sum(wins.values()))
    pair_support = defaultdict(int)
    for (i, j), count in wins.items():
        pair_support[tuple(sorted((i, j)))] += int(count)
    supported = {pair for pair, count in pair_support.items() if count >= MIN_PAIR_DECISIVE_VOTES}
    supported_reached = set(ids[:1])
    while True:
        extended = supported_reached | {j for i, j in supported if i in supported_reached} | {i for i, j in supported if j in supported_reached}
        if extended == supported_reached:
            break
        supported_reached = extended
    # @ref LLP 0160#the-tournament — sparse decisive votes do not justify publishing fitted ranks.
    reasons = []
    if not connected:
        reasons.append("disconnected_decisive_graph")
    if decisive_count < MIN_DECISIVE_VOTES:
        reasons.append("below_decisive_vote_floor")
    if not supported or supported_reached != set(ids):
        reasons.append("insufficient_pair_support")
    identified = not reasons
    strengths = bradley_terry(dict(wins), ids) if identified else {}
    ranking = sorted(strengths, key=lambda i: -strengths[i])

    # Position bias: for each (pair, judge, question) seen in both orders,
    # disagreement rate between the AB and BA presentations.
    by_key = defaultdict(dict)
    for v in votes:
        key = (v["pair_id"], v["judge"], v.get("question", ""))
        by_key[key][v["order"]] = v["winner_id"]
    both = [k for k, o in by_key.items() if "AB" in o and "BA" in o]
    disagree = [k for k in both if by_key[k]["AB"] != by_key[k]["BA"]]

    # Judge agreement on canonical winners (majority per judge per pair+question).
    judge_pick = defaultdict(lambda: defaultdict(list))
    for v in votes:
        judge_pick[(v["pair_id"], v.get("question", ""))][v["judge"]].append(v["winner_id"])
    agree_n = agree_yes = 0
    for _, picks in judge_pick.items():
        if len(picks) < 2:
            continue
        # A tied order vote has no majority; never let set iteration choose one.
        def majority(values):
            count = max(values.count(v) for v in values)
            leaders = [v for v in set(values) if values.count(v) == count]
            return leaders[0] if len(leaders) == 1 else "order-disagreement"
        maj = [majority(w) for w in picks.values()]
        agree_n += 1
        if len(set(maj)) == 1 and "order-disagreement" not in maj:
            agree_yes += 1

    pair_tally = {
        "%s>%s" % (w, l): n for (w, l), n in sorted(wins.items(), key=lambda kv: -kv[1])
    }
    return {
        "round": data.get("round"),
        "n_votes": len(votes),
        "ranking_identified": identified,
        "decisive_graph_connected": connected,
        "ranking_withheld_reasons": reasons,
        "ranking_policy": {
            "minimum_decisive_votes": MIN_DECISIVE_VOTES,
            "minimum_decisive_votes_per_connecting_pair": MIN_PAIR_DECISIVE_VOTES,
            "note": "A reporting floor, not a statistical significance test. Repeated questions, orders and same-family judges are correlated.",
        },
        "unranked_candidates": [] if identified else ids,
        "n_ties": sum(ties.values()),
        "n_decisive_votes": int(sum(wins.values())),
        "tie_tally": {"%s=%s" % pair: n for pair, n in sorted(ties.items())},
        "identity_controls": {
            "votes": len(controls),
            "correct_ties": sum(v["winner_id"] is None for v in controls),
            "failed_judges": sorted(failed_judges),
            "excluded_comparison_votes": sum(v["left"] != v["right"] and v["judge"] in failed_judges for v in all_votes),
        },
        "ranking": ranking,
        "strengths": {i: round(strengths[i], 6) for i in ranking},
        "log_strength_span": round(
            math.log(strengths[ranking[0]] / strengths[ranking[-1]]), 3
        ) if len(ranking) > 1 else None,
        "position_bias": {
            "pairs_seen_both_orders": len(both),
            "disagreements": len(disagree),
            "rate": round(len(disagree) / len(both), 3) if both else None,
        },
        "judge_agreement": {
            "compared": agree_n,
            "agreed": agree_yes,
            "rate": round(agree_yes / agree_n, 3) if agree_n else None,
        },
        "pair_tally": pair_tally,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("votes", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    result = analyze(args.votes)
    text = json.dumps(result, indent=2)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
