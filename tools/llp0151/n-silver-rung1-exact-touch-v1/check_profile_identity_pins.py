#!/usr/bin/env python3
"""Fail if N-SILVER rung-1 candidate identities drift across operator docs.

@ref LLP 0151#routine-successor-transaction-binding — The reviewed profile and
source actually run must remain exactly bound.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PROFILE = Path(__file__).with_name("README.md")
DEFAULT_RUNBOOK = REPO_ROOT / "docs" / "nothing-rung1-n-silver-attended-run.md"
DEFAULT_BUILD_RECORD = (
    REPO_ROOT / "docs" / "nothing-rung1-noncredit-image-build-record.md"
)


class PinError(ValueError):
    pass


@dataclass(frozen=True)
class Candidate:
    expose_commit: str
    boot_sha256: str


def section(text: str, heading: str, source: Path) -> str:
    match = re.search(
        rf"^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise PinError(f"{source}: missing section '## {heading}'")
    return match.group(1)


def one(pattern: str, text: str, source: Path, label: str) -> str:
    matches = re.findall(pattern, text, flags=re.MULTILINE | re.DOTALL)
    if len(matches) != 1:
        raise PinError(
            f"{source}: expected exactly one {label}, found {len(matches)}"
        )
    return matches[0]


def profile_candidate(path: Path) -> Candidate:
    frozen = section(
        path.read_text(encoding="utf-8"), "Frozen-candidate tuple", path
    )
    return Candidate(
        expose_commit=one(
            r"\| Expose source actually built \| commit `([0-9a-f]{40})`",
            frozen,
            path,
            "frozen Expose commit",
        ),
        boot_sha256=one(
            r"\| Image identity \| SHA-256 `([0-9a-f]{64})`",
            frozen,
            path,
            "frozen boot-image SHA-256",
        ),
    )


def runbook_candidates(path: Path) -> dict[str, Candidate]:
    text = path.read_text(encoding="utf-8")
    checklist = section(text, "Before the owner comes to the phone", path)
    return {
        "pre-session checklist": Candidate(
            expose_commit=one(
                r"clean checkout of built Expose commit\s+`([0-9a-f]{40})`",
                checklist,
                path,
                "checklist Expose commit",
            ),
            boot_sha256=one(
                r"profile-bound boot-image SHA-256\s+`([0-9a-f]{64})`",
                checklist,
                path,
                "checklist boot-image SHA-256",
            ),
        ),
        "shell exports": Candidate(
            expose_commit=one(
                r"^export EXPECTED_EXPOSE_COMMIT=([0-9a-f]{40})$",
                text,
                path,
                "EXPECTED_EXPOSE_COMMIT export",
            ),
            boot_sha256=one(
                r"^export EXPECTED_BOOT_SHA256=([0-9a-f]{64})$",
                text,
                path,
                "EXPECTED_BOOT_SHA256 export",
            ),
        ),
    }


def build_record_candidate(path: Path) -> Candidate:
    text = path.read_text(encoding="utf-8")
    artifact = section(text, "Frozen-candidate artifact", path)
    identities = section(text, "Bound identities", path)
    return Candidate(
        expose_commit=one(
            r"\| Expose \| commit `([0-9a-f]{40})`",
            identities,
            path,
            "bound Expose commit",
        ),
        boot_sha256=one(
            r"\| SHA-256 \| `([0-9a-f]{64})`",
            artifact,
            path,
            "frozen boot-image SHA-256",
        ),
    )


def check(profile: Path, runbook: Path, build_record: Path) -> Candidate:
    expected = profile_candidate(profile)
    observed = runbook_candidates(runbook)
    observed["build record"] = build_record_candidate(build_record)
    mismatches = [
        f"{label}: {candidate} != profile: {expected}"
        for label, candidate in observed.items()
        if candidate != expected
    ]
    if mismatches:
        raise PinError(
            "frozen-candidate identity mismatch:\n  " + "\n  ".join(mismatches)
        )
    return expected


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, default=DEFAULT_PROFILE)
    parser.add_argument("--runbook", type=Path, default=DEFAULT_RUNBOOK)
    parser.add_argument(
        "--build-record", type=Path, default=DEFAULT_BUILD_RECORD
    )
    args = parser.parse_args(argv)
    try:
        candidate = check(args.profile, args.runbook, args.build_record)
    except (OSError, PinError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(
        "PASS: profile, runbook checklist/exports, and build record agree on "
        f"Expose {candidate.expose_commit} and boot SHA-256 {candidate.boot_sha256}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
