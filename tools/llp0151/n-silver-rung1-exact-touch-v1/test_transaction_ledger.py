#!/usr/bin/env python3

from __future__ import annotations

import argparse
import contextlib
import io
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


TOOL_PATH = Path(__file__).with_name("transaction_ledger.py")
SPEC = importlib.util.spec_from_file_location("transaction_ledger", TOOL_PATH)
assert SPEC is not None and SPEC.loader is not None
TOOL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TOOL)


class CloseEvidenceTests(unittest.TestCase):
    def make_run(self, parent: Path) -> tuple[Path, str]:
        transaction_id = "n-silver-rung1-exact-touch-v1-20260805T120000Z-0123456789abcdef"
        run_root = parent / transaction_id
        run_root.mkdir()
        (run_root / "acm").mkdir()
        prepared = {
            "event": "prepared",
            "profile_id": TOOL.PROFILE_ID,
            "transaction_id": transaction_id,
        }
        (run_root / "ledger.v1.jsonl").write_bytes(TOOL.canonical_line(prepared))
        return run_root, transaction_id

    @staticmethod
    def close_args(run_root: Path, transaction_id: str) -> argparse.Namespace:
        return argparse.Namespace(
            run_root=str(run_root),
            transaction_id=transaction_id,
            outcome="aborted",
            classification="fixture-abort",
            human_observation="not-observed",
        )

    def test_close_rejects_empty_evidence_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_root, transaction_id = self.make_run(Path(temporary))
            with self.assertRaisesRegex(
                SystemExit, "closure requires at least one regular evidence file"
            ):
                TOOL.close(self.close_args(run_root, transaction_id))
            rows = [
                json.loads(line)
                for line in (run_root / "ledger.v1.jsonl").read_text().splitlines()
            ]
            self.assertEqual([row["event"] for row in rows], ["prepared"])

    def test_close_records_nonempty_evidence_set(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            run_root, transaction_id = self.make_run(Path(temporary))
            (run_root / "acm" / "capture.txt").write_text("fixture\n")
            with contextlib.redirect_stdout(io.StringIO()):
                TOOL.close(self.close_args(run_root, transaction_id))
            rows = [
                json.loads(line)
                for line in (run_root / "ledger.v1.jsonl").read_text().splitlines()
            ]
            self.assertEqual(rows[1]["event"], "closed")
            self.assertEqual(
                [entry["path"] for entry in rows[1]["evidence"]],
                ["acm/capture.txt"],
            )


if __name__ == "__main__":
    unittest.main()
