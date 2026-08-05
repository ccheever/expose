#!/usr/bin/env python3
"""Create and close the N-SILVER rung-1 append-only transaction ledger."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path


PROFILE_ID = "n-silver-rung1-exact-touch-v1"
EXACT_COMMIT = "fc8775a9a5abed8cbcb9a64b2d4803f8cfe8ff4f"
EXPECTED_SERIAL = "00339362A000940"
EXPECTED_PRODUCT = "FroggerPro"
EXPECTED_BUILD = "2601281407"
EXPECTED_SLOT = "a"
TX_RE = re.compile(
    rf"{re.escape(PROFILE_ID)}-[0-9]{{8}}T[0-9]{{6}}Z-[0-9a-f]{{16}}"
)
CLASS_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
HEX40_RE = re.compile(r"[0-9a-f]{40}")
HEX64_RE = re.compile(r"[0-9a-f]{64}")


def fail(message: str) -> "NoReturn":
    raise SystemExit(f"ERROR: {message}")


def canonical_line(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def validate_transaction(run_root_text: str, transaction_id: str) -> Path:
    if TX_RE.fullmatch(transaction_id) is None:
        fail("transaction ID does not match the frozen profile format")
    run_root = Path(run_root_text)
    if not run_root.is_absolute() or run_root.name != transaction_id:
        fail("run root must be absolute and end in the exact transaction ID")
    return run_root


def fsync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def prepare(args: argparse.Namespace) -> None:
    run_root = validate_transaction(args.run_root, args.transaction_id)
    if HEX40_RE.fullmatch(args.expose_commit) is None:
        fail("Expose commit must be canonical 40-hex")
    if HEX64_RE.fullmatch(args.expected_boot_sha256) is None:
        fail("expected boot SHA-256 must be canonical 64-hex")

    boot_image = Path(args.boot_image)
    profile_file = Path(args.profile_file)
    payload_file = Path(args.payload_file)
    module_list_file = Path(args.module_list_file)
    for label, path in (
        ("boot image", boot_image),
        ("profile", profile_file),
        ("payload", payload_file),
        ("module list", module_list_file),
    ):
        if not path.is_absolute() or path.is_symlink() or not path.is_file():
            fail(f"{label} must be an absolute, existing, non-symlink regular file")

    boot_sha256, boot_size = sha256_file(boot_image)
    if boot_sha256 != args.expected_boot_sha256:
        fail("boot image SHA-256 differs from the frozen profile")
    profile_sha256, profile_size = sha256_file(profile_file)
    payload_sha256, payload_size = sha256_file(payload_file)
    module_list_sha256, module_list_size = sha256_file(module_list_file)
    ledger_tool = Path(__file__).resolve(strict=True)
    ledger_tool_sha256, ledger_tool_size = sha256_file(ledger_tool)

    # The root creation consumes this transaction identity even if a later
    # durability operation fails. Reusing a partial root is forbidden.
    run_root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.mkdir(run_root, mode=0o700)
    os.mkdir(run_root / "acm", mode=0o700)
    ledger_path = run_root / "ledger.v1.jsonl"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(ledger_path, flags, 0o600)
    try:
        prepared = {
            "artifacts": {
                "boot_image": {
                    "path": str(boot_image),
                    "sha256": boot_sha256,
                    "size": boot_size,
                },
                "module_list": {
                    "path": str(module_list_file),
                    "sha256": module_list_sha256,
                    "size": module_list_size,
                },
                "ledger_tool": {
                    "path": str(ledger_tool),
                    "sha256": ledger_tool_sha256,
                    "size": ledger_tool_size,
                },
                "payload": {
                    "path": str(payload_file),
                    "sha256": payload_sha256,
                    "size": payload_size,
                },
                "profile": {
                    "path": str(profile_file),
                    "sha256": profile_sha256,
                    "size": profile_size,
                },
            },
            "claim_ceiling": "n-silver-attended-stage0-noncredit",
            "event": "prepared",
            "expected_device": {
                "build": EXPECTED_BUILD,
                "product": EXPECTED_PRODUCT,
                "serial": EXPECTED_SERIAL,
                "slot": EXPECTED_SLOT,
            },
            "identities": {
                "acm_label": f"{args.transaction_id}-acm",
                "boot_label": f"{args.transaction_id}-boot",
                "nonce": args.transaction_id.rsplit("-", 1)[1],
            },
            "profile_id": PROFILE_ID,
            "source": {
                "exact_commit": EXACT_COMMIT,
                "expose_commit": args.expose_commit,
            },
            "transaction_id": args.transaction_id,
            "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        os.write(fd, canonical_line(prepared))
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_directory(run_root)
    fsync_directory(run_root.parent)
    print(f"prepared transaction ledger: {ledger_path}")


def read_ledger(ledger_path: Path) -> list[object]:
    flags = os.O_RDONLY | os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(ledger_path, flags)
    try:
        status = os.fstat(fd)
        if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
            fail("ledger must be a single-link regular file")
        with os.fdopen(fd, "r", encoding="utf-8", closefd=False) as source:
            rows = [json.loads(line) for line in source if line.strip()]
    finally:
        os.close(fd)
    return rows


def evidence_manifest(run_root: Path) -> list[dict[str, object]]:
    evidence = []
    for path in sorted(run_root.rglob("*")):
        relative = path.relative_to(run_root)
        if path.is_symlink():
            fail(f"evidence contains a symlink: {relative}")
        if relative == Path("ledger.v1.jsonl") or path.is_dir():
            continue
        if not path.is_file():
            fail(f"evidence contains a non-regular path: {relative}")
        digest, size = sha256_file(path)
        evidence.append({"path": str(relative), "sha256": digest, "size": size})
    return evidence


# @ref LLP 0151#routine-successor-transaction-binding — A profile transaction
# closes with retained evidence, never as an empty structural shell.
def close(args: argparse.Namespace) -> None:
    run_root = validate_transaction(args.run_root, args.transaction_id)
    if CLASS_RE.fullmatch(args.classification) is None:
        fail("classification must be a bounded lowercase hyphenated token")
    if args.outcome == "passed" and args.human_observation != "count-1-seen":
        fail("passed closure requires human observation count-1-seen")
    ledger_path = run_root / "ledger.v1.jsonl"
    rows = read_ledger(ledger_path)
    if len(rows) != 1 or not isinstance(rows[0], dict):
        fail("ledger must contain exactly one prepared record before closure")
    prepared = rows[0]
    if (
        prepared.get("event") != "prepared"
        or prepared.get("profile_id") != PROFILE_ID
        or prepared.get("transaction_id") != args.transaction_id
    ):
        fail("prepared ledger identity does not match this closure")

    evidence = evidence_manifest(run_root)
    if not evidence:
        fail("closure requires at least one regular evidence file")

    record = {
        "classification": args.classification,
        "event": "closed",
        "evidence": evidence,
        "human_observation": args.human_observation,
        "outcome": args.outcome,
        "profile_id": PROFILE_ID,
        "transaction_id": args.transaction_id,
        "utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    flags = os.O_WRONLY | os.O_APPEND | os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(ledger_path, flags)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        status = os.fstat(fd)
        if not stat.S_ISREG(status.st_mode) or status.st_nlink != 1:
            fail("ledger changed before closure")
        os.write(fd, canonical_line(record))
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_directory(run_root)
    print(f"closed {args.transaction_id} as {args.outcome}: {args.classification}")


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    subparsers = result.add_subparsers(dest="command", required=True)

    prepare_parser = subparsers.add_parser("prepare")
    prepare_parser.add_argument("--run-root", required=True)
    prepare_parser.add_argument("--transaction-id", required=True)
    prepare_parser.add_argument("--expose-commit", required=True)
    prepare_parser.add_argument("--boot-image", required=True)
    prepare_parser.add_argument("--expected-boot-sha256", required=True)
    prepare_parser.add_argument("--profile-file", required=True)
    prepare_parser.add_argument("--payload-file", required=True)
    prepare_parser.add_argument("--module-list-file", required=True)
    prepare_parser.set_defaults(function=prepare)

    close_parser = subparsers.add_parser("close")
    close_parser.add_argument("--run-root", required=True)
    close_parser.add_argument("--transaction-id", required=True)
    close_parser.add_argument(
        "--outcome", choices=("passed", "failed", "aborted"), required=True
    )
    close_parser.add_argument("--classification", required=True)
    close_parser.add_argument(
        "--human-observation",
        choices=("count-1-seen", "count-0-only", "not-observed"),
        required=True,
    )
    close_parser.set_defaults(function=close)
    return result


def main() -> None:
    args = parser().parse_args()
    try:
        args.function(args)
    except (FileExistsError, FileNotFoundError, OSError, ValueError, json.JSONDecodeError) as error:
        fail(str(error))


if __name__ == "__main__":
    main()
