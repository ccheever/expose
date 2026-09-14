"""Exercise the actual ballot -> collector -> ranking path, including null controls."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


HERE = Path(__file__).resolve().parent
ballots = load(HERE / "make_ballots.py")
collect = load(HERE / "collect_votes.py")
bt = load(HERE.parent / "exciting/bradley_terry.py")


class VoteControls(unittest.TestCase):
    def test_identical_control_and_abstentions_survive_the_full_pipeline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            harness = root / "fonts/exposure-sans/harness"
            tournament = root / "fonts/exposure-sans/tournament"
            for candidate in ("alpha", "beta"):
                d = harness / candidate / "unlabeled"
                d.mkdir(parents=True)
                (d / "14px-w400-dark-long-form.png").write_bytes(candidate.encode())
            with patch.object(ballots, "REPO", root), patch.object(ballots, "HARNESS", harness), patch.object(ballots, "TOURNAMENT", tournament), patch("sys.argv", ["ballots", "--round", "test", "--candidates", "alpha,beta", "--cells", "long-form:14:w400:dark"]), contextlib.redirect_stdout(io.StringIO()):
                ballots.main()
            round_dir = tournament / "test"
            generated = json.loads((round_dir / "ballots.json").read_text())
            self.assertEqual(len(generated["presentations"]), 4)
            raw = round_dir / "votes-raw"
            raw.mkdir()
            answers = {}
            for presentation in generated["presentations"]:
                if presentation["left"] == presentation["right"]:
                    d = root / presentation["dir"]
                    self.assertEqual(next(d.glob("A-*.png")).read_bytes(), next(d.glob("B-*.png")).read_bytes())
                answers[presentation["pres_id"]] = {q: {"winner": "TIE", "evidence": "No clear difference"} for q in generated["questions"]}
            (raw / "judge--test.json").write_text(json.dumps(answers))
            with patch.object(collect, "REPO", root), patch("sys.argv", ["collect", "--round", "test"]), contextlib.redirect_stdout(io.StringIO()):
                collect.main()
            result = bt.analyze(round_dir / "votes.json")
            self.assertEqual(result["n_ties"], 8)
            self.assertEqual(result["identity_controls"]["correct_ties"], 8)
            self.assertEqual(result["n_decisive_votes"], 0)
            self.assertEqual(result["pair_tally"], {})
            self.assertEqual(result["ranking"], [])
            self.assertFalse(result["ranking_identified"])
            # A judge cannot bypass calibration by omitting the control.
            answers.pop(generated["presentations"][-1]["pres_id"])
            (raw / "judge--test.json").write_text(json.dumps(answers))
            with patch.object(collect, "REPO", root), patch("sys.argv", ["collect", "--round", "test"]):
                with self.assertRaisesRegex(SystemExit, "missing presentations"):
                    collect.main()

    def test_failed_control_discards_judge_and_swapped_orders_preserve_winner(self):
        def vote(left, right, winner, judge="good", order="AB"):
            return dict(pair_id="p", left=left, right=right, winner=winner, judge=judge, order=order)
        data = {"votes": [vote("a", "b", "left"), vote("b", "a", "right", order="BA"),
                          vote("a", "a", "left", judge="bad"),
                          vote("a", "b", "right", judge="bad")]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "votes.json"
            path.write_text(json.dumps(data))
            result = bt.analyze(path)
        self.assertEqual(result["ranking"], [])
        self.assertFalse(result["ranking_identified"])
        self.assertTrue(result["decisive_graph_connected"])
        self.assertIn("below_decisive_vote_floor", result["ranking_withheld_reasons"])
        self.assertEqual(result["pair_tally"], {"a>b": 2})
        self.assertEqual(result["position_bias"]["rate"], 0)
        self.assertEqual(result["identity_controls"]["failed_judges"], ["bad"])
        self.assertEqual(result["identity_controls"]["excluded_comparison_votes"], 1)

    def analyze_votes(self, votes):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "votes.json"
            path.write_text(json.dumps({"votes": votes}))
            return bt.analyze(path)

    def test_six_decisions_cannot_publish_extreme_strengths(self):
        votes = [dict(pair_id="p", left="a", right="b", winner="left", judge="one", order="AB") for _ in range(6)]
        votes += [dict(pair_id="p", left="a", right="b", winner="tie", judge="two", order="AB") for _ in range(90)]
        result = self.analyze_votes(votes)
        self.assertEqual(result["n_decisive_votes"], 6)
        self.assertEqual(result["n_ties"], 90)
        self.assertEqual(result["ranking"], [])
        self.assertEqual(result["strengths"], {})
        self.assertIsNone(result["log_strength_span"])

    def test_well_supported_graph_can_rank_but_weak_bridge_cannot(self):
        def edge(a,b,n):
            return [dict(pair_id=a+b,left=a,right=b,winner="left",judge="one",order="AB") for _ in range(n)]
        weak = self.analyze_votes(edge("a","b",30)+edge("b","c",2))
        self.assertTrue(weak["decisive_graph_connected"])
        self.assertFalse(weak["ranking_identified"])
        self.assertIn("insufficient_pair_support",weak["ranking_withheld_reasons"])
        supported = self.analyze_votes(edge("a","b",16)+edge("b","c",16))
        self.assertTrue(supported["ranking_identified"])
        self.assertEqual(supported["ranking"],["a","b","c"])


if __name__ == "__main__":
    unittest.main()
