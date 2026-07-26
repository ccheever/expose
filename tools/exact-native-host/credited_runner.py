#!/usr/bin/env python3
"""Fail-closed credited-run admission for the LLP 0143 host vertical.

This command deliberately has no Cargo/build implementation.  It verifies the
owner-approved integration inputs and explicit source roots, then requires the
approved byte set to bind a bootstrap-covering filesystem/process admission
launcher with complete successful read/execute observation.  The V5 input set
does not contain that authority, so the current deterministic result is the
LLP 0143 source/admission Outcome 2 boundary.

@ref LLP 0143#hermetic-integration-build — a credited command may not compile
or execute behind an ambient, unapproved, or observation-incomplete wrapper.
@ref LLP 0143#outcomes — an incapable host/input set stops at the earliest
named boundary with exact expected and observed values.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, MutableSequence, Sequence


SCRIPT_PATH = Path(__file__).absolute()
ROOT = SCRIPT_PATH.parent.resolve()
REPOSITORY_ROOT = ROOT.parents[1]
PLAN_BLOB = "c0417a5ddb810bebbb71c2f82393273fde3f7535"
PLAN_SHA256 = "a81021127f15ef5c48939b872fbe6c8e1618790296237ba71be528c29283798c"
PLAN_SIZE = 52_596
APPROVAL_BLOB = "d1452ae10d3f4382fe601638ce414ab425261238"
APPROVAL_SHA256 = "a205686f9f9dce7bded8fab5d6469e5809888e2a76003fc800e39e78708f5b2d"
APPROVAL_SIZE = 12_116
APPROVED_AT = "2026-07-26T02:01:55.272Z"
PREAPPROVAL_STATUS = "AWAITING_OWNER_APPROVAL"
FROZEN_INPUT_COMMIT = "544fc76c5f7efd591d9cfaf86eae169eb1d01735"
ACCEPTANCE_RECORD = Path(
    "llp/acceptance-records/2026-07-26-llp-0143-integration-inputs.md"
)
CURRENT_APPROVAL_RECORD_BLOB = "5daed4cd4ade3abc4bc5dd928b8e6849ced0c137"
CURRENT_APPROVAL_RECORD_SHA256 = (
    "5b5306765eb3f327e7977f8bf06ae05e62fdb55a5742ae8ba2c9c5ef1bc0c6de"
)
CURRENT_APPROVAL_RECORD_SIZE = 12_146
INPUT_RELATIVE = Path("tools/exact-native-host")
INPUT_LOCK_SHA256 = "051b73c116ddc33c00569bfe31ed72c42d4d18a7e230612b45eb881475537f9b"
INPUT_LOCK_SIZE = 8_110
INPUT_FILE_IDENTITIES = {
    "Cargo.integration.toml.in": (
        1_564,
        "c9b953d56b36f24bd35b6b7a947f1df361ae50079fe6fa740e05f5a707e050ae",
    ),
    "Cargo.lock": (
        60_113,
        "90c1f15ab71b4eb6a90a1a48708b14cc33b0d8171914667e5ee2f59b3f04661e",
    ),
    "input.lock": (INPUT_LOCK_SIZE, INPUT_LOCK_SHA256),
    "resolved-graph.v1.json": (
        532_286,
        "e744a2553309efeb7f3db88ac862faa91fc2b4211136e179cf0647a8c055a321",
    ),
    "native-toolchains/expo-build-1000-x86_64-unknown-linux-gnu.v1.json": (
        28_045,
        "21425de0d19d3f360bf630976ac0e2555fa7e976194a398b05a2d8e11d78e28d",
    ),
    "native-toolchains/m5-macbook-pro-aarch64-apple-darwin.v1.json": (
        31_396,
        "a35fca5d96a801952ef6a1315ad789a9d936403f8b89d9b779eac2ee4d8b8242",
    ),
}
APPROVAL_QUOTE = (
    "> I approve the exact LLP 0143 integration-input byte set identified by\n"
    "> acceptance-record blob\n"
    "> d1452ae10d3f4382fe601638ce414ab425261238, and authorize the offline\n"
    "> integration build and evidence run under the Accepted Plan."
)
REQUIRED_ENFORCEMENT = (
    "bootstrap",
    "descendant-directory-enumeration",
    "descendant-executable-mapping",
    "descendant-filesystem-read",
    "descendant-process-execution",
    "inherited-file-descriptors",
    "network-deny",
)
REQUIRED_OBSERVATION = (
    "successful-directory-enumeration",
    "successful-executable-mapping",
    "successful-filesystem-read",
    "successful-process-execution",
)
MAX_RECORD_BYTES = 2 * 1024 * 1024
MAX_INPUT_BYTES = 512 * 1024 * 1024
MAX_ERROR_BYTES = 16 * 1024
FORMAT_RECEIPT = "exact-native-host-credit-receipt-v1"
FORMAT_STARTED = "exact-native-host-credit-started-v1"
FORMAT_ADMISSION = "exact-native-credited-admission-v1"
LAUNCHER_ROLE = "credited_admission_launcher"
EVIDENCE_CLASS = "ReproducibleBlockerNonCredit"


class GateError(Exception):
    """One deterministic, machine-readable fail-closed boundary."""

    def __init__(
        self,
        code: str,
        phase: str,
        expected: Any,
        observed: Any,
        *,
        boundary: str = "source/admission",
    ) -> None:
        super().__init__(code)
        self.code = code
        self.phase = phase
        self.boundary = boundary
        self.expected = expected
        self.observed = observed


def load_local_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise GateError(
            "VERIFIER_MODULE_UNAVAILABLE",
            "verifier-bootstrap",
            {"module": str(path), "loadable": True},
            {"module": str(path), "loadable": False},
        )
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


acquire = load_local_module("llp0143_credit_acquire", ROOT / "acquire.py")
capture = load_local_module("llp0143_credit_capture", ROOT / "capture_toolchain.py")


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def require(
    condition: bool,
    code: str,
    phase: str,
    expected: Any,
    observed: Any,
) -> None:
    if not condition:
        raise GateError(code, phase, expected, observed)


def read_regular(path: Path, maximum: int, label: str) -> bytes:
    try:
        metadata = path.lstat()
    except OSError as exc:
        raise GateError(
            "INPUT_READ_FAILED",
            "approved-input-verification",
            {"label": label, "regular_file": True, "maximum_bytes": maximum},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    require(
        stat.S_ISREG(metadata.st_mode),
        "INPUT_NOT_REGULAR",
        "approved-input-verification",
        {"label": label, "regular_file": True},
        {
            "label": label,
            "path": str(path),
            "mode": stat.S_IFMT(metadata.st_mode),
        },
    )
    require(
        not path.is_symlink(),
        "INPUT_SYMLINK_REJECTED",
        "approved-input-verification",
        {"label": label, "symlink": False},
        {"label": label, "path": str(path), "symlink": True},
    )
    require(
        metadata.st_size <= maximum,
        "INPUT_OVERSIZED",
        "approved-input-verification",
        {"label": label, "maximum_bytes": maximum},
        {"label": label, "path": str(path), "bytes": metadata.st_size},
    )
    try:
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(descriptor, "rb") as source:
            before = os.fstat(source.fileno())
            value = source.read(maximum + 1)
            after = os.fstat(source.fileno())
    except OSError as exc:
        raise GateError(
            "INPUT_READ_FAILED",
            "approved-input-verification",
            {"label": label, "readable": True},
            {"label": label, "path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    require(
        len(value) <= maximum,
        "INPUT_OVERSIZED",
        "approved-input-verification",
        {"label": label, "maximum_bytes": maximum},
        {"label": label, "path": str(path), "bytes_read": len(value)},
    )
    stable = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    ) == (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    require(
        stable and len(value) == before.st_size,
        "INPUT_CHANGED_DURING_READ",
        "approved-input-verification",
        {"label": label, "stable_read": True},
        {"label": label, "path": str(path), "stable_read": stable},
    )
    return value


def parse_canonical_json(raw: bytes, label: str) -> Any:
    def reject_duplicates(pairs: Sequence[tuple[str, Any]]) -> dict[str, Any]:
        output: dict[str, Any] = {}
        for key, value in pairs:
            if key in output:
                raise GateError(
                    "JSON_DUPLICATE_KEY",
                    "approved-input-verification",
                    {"label": label, "duplicate_keys": False},
                    {"label": label, "duplicate_key": key},
                )
            output[key] = value
        return output

    try:
        value = json.loads(
            raw,
            object_pairs_hook=reject_duplicates,
            parse_constant=lambda item: (_ for _ in ()).throw(
                GateError(
                    "JSON_NONFINITE",
                    "approved-input-verification",
                    {"label": label, "finite_numbers": True},
                    {"label": label, "value": item},
                )
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GateError(
            "JSON_INVALID",
            "approved-input-verification",
            {"label": label, "canonical_json": True},
            {"label": label, "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    require(
        canonical_bytes(value) == raw,
        "JSON_NONCANONICAL",
        "approved-input-verification",
        {"label": label, "canonical_json": True},
        {"label": label, "canonical_json": False},
    )
    return value


def verify_identity(
    path: Path,
    expected_size: int,
    expected_sha256: str,
    label: str,
    maximum: int = MAX_INPUT_BYTES,
) -> bytes:
    value = read_regular(path, maximum, label)
    observed = {"bytes": len(value), "sha256": sha256_bytes(value)}
    expected = {"bytes": expected_size, "sha256": expected_sha256}
    require(
        observed == expected,
        "APPROVED_INPUT_IDENTITY_MISMATCH",
        "approved-input-verification",
        {"label": label, **expected},
        {"label": label, **observed},
    )
    return value


def verify_git_blob(
    repository: Any,
    blob: str,
    expected_size: int,
    expected_sha256: str,
    label: str,
) -> bytes:
    try:
        raw = repository.command("cat-file", "blob", blob, maximum=MAX_RECORD_BYTES)
    except Exception as exc:
        raise GateError(
            "APPROVED_GIT_BLOB_MISSING",
            "authority-verification",
            {"label": label, "git_blob": blob},
            {"label": label, "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    observed = {
        "bytes": len(raw),
        "git_blob": acquire.git_blob_sha1(raw),
        "sha256": sha256_bytes(raw),
    }
    expected = {
        "bytes": expected_size,
        "git_blob": blob,
        "sha256": expected_sha256,
    }
    require(
        observed == expected,
        "APPROVED_GIT_BLOB_IDENTITY_MISMATCH",
        "authority-verification",
        {"label": label, **expected},
        {"label": label, **observed},
    )
    return raw


def reject_injection_environment(environment: Mapping[str, str]) -> None:
    try:
        acquire.reject_injection_environment(environment)
    except Exception as exc:
        detail = str(exc)
        prefix = "ambient build-injection environment is set: "
        rejected = (
            detail.removeprefix(prefix).split(", ")
            if detail.startswith(prefix)
            else []
        )
        raise GateError(
            "AMBIENT_BUILD_INJECTION",
            "environment-admission",
            {"rejected_names": []},
            {
                "rejected_names": rejected,
                "detail": detail[:MAX_ERROR_BYTES],
            },
        ) from exc


def admit_sources(
    expose_root: Path,
    exact_root: Path,
    git: Path,
    phases: MutableSequence[dict[str, Any]],
) -> tuple[Any, Any]:
    try:
        expose_root = acquire.canonical_existing_dir(expose_root, "Expose source")
        exact_root = acquire.canonical_existing_dir(exact_root, "Exact source")
        git = acquire.canonical_existing_file(git, "Git executable", executable=True)
        expose_repository = acquire.GitRepository(git, expose_root, "Expose")
        expose_repository.admit()
        exact_repository = acquire.GitRepository(git, exact_root, "Exact")
        exact_repository.admit(
            expected_commit=acquire.EXACT_COMMIT,
            expected_tree=acquire.EXACT_TREE,
            allowed_gitlinks={"vendor/ibex"},
        )
        exact_lock = read_regular(
            exact_root / "Cargo.lock", acquire.MAX_LOCK_BYTES, "Exact Cargo.lock"
        )
        acquire.require(
            sha256_bytes(exact_lock) == acquire.EXACT_LOCK_SHA256,
            "Exact Cargo.lock identity differs",
        )
        taffy_tree = exact_repository.text("rev-parse", "HEAD:vendor/taffy")
        acquire.require(taffy_tree == acquire.TAFFY_TREE, "Exact Taffy tree differs")
    except GateError:
        raise
    except Exception as exc:
        raise GateError(
            "SOURCE_ADMISSION_FAILED",
            "source-admission",
            {
                "Expose": "pristine explicit Git root",
                "Exact": {
                    "commit": acquire.EXACT_COMMIT,
                    "tree": acquire.EXACT_TREE,
                    "cargo_lock_sha256": acquire.EXACT_LOCK_SHA256,
                    "taffy_tree": acquire.TAFFY_TREE,
                },
            },
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    phases.append(
        {
            "phase": "source-admission",
            "status": "PASS",
            "Expose": {
                "commit": expose_repository.commit,
                "tree": expose_repository.tree,
            },
            "Exact": {
                "cargo_lock_sha256": acquire.EXACT_LOCK_SHA256,
                "commit": exact_repository.commit,
                "taffy_tree": taffy_tree,
                "tree": exact_repository.tree,
            },
        }
    )
    return expose_repository, exact_repository


def verify_authority(
    expose_repository: Any,
    phases: MutableSequence[dict[str, Any]],
) -> None:
    plan = verify_git_blob(
        expose_repository, PLAN_BLOB, PLAN_SIZE, PLAN_SHA256, "Accepted Plan"
    )
    require(
        b"**Status:** Draft" in plan,
        "ACCEPTED_PLAN_BLOB_INVALID",
        "authority-verification",
        {"pre_acceptance_status": "Draft"},
        {"pre_acceptance_status": "not found"},
    )
    preapproval = verify_git_blob(
        expose_repository,
        APPROVAL_BLOB,
        APPROVAL_SIZE,
        APPROVAL_SHA256,
        "integration-input pre-approval record",
    )
    require(
        f"**Status:** `{PREAPPROVAL_STATUS}`".encode("ascii") in preapproval
        and b"## Owner approval" in preapproval
        and b"**Pending.**" in preapproval
        and APPROVAL_QUOTE.encode("utf-8") not in preapproval,
        "PREAPPROVAL_RECORD_INVALID",
        "authority-verification",
        {
            "status": PREAPPROVAL_STATUS,
            "owner_approval_present": False,
            "pending_request_present": True,
        },
        {
            "status_marker_present": (
                f"**Status:** `{PREAPPROVAL_STATUS}`".encode("ascii")
                in preapproval
            ),
            "pending_request_present": b"**Pending.**" in preapproval,
            "owner_approval_present": APPROVAL_QUOTE.encode("utf-8") in preapproval,
        },
    )
    try:
        expose_repository.command(
            "merge-base", "--is-ancestor", FROZEN_INPUT_COMMIT, "HEAD", maximum=1024
        )
    except Exception as exc:
        raise GateError(
            "FROZEN_INPUT_COMMIT_NOT_ANCESTOR",
            "authority-verification",
            {"ancestor": FROZEN_INPUT_COMMIT, "descendant": "HEAD"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    record_path = expose_repository.root / ACCEPTANCE_RECORD
    record = verify_identity(
        record_path,
        CURRENT_APPROVAL_RECORD_SIZE,
        CURRENT_APPROVAL_RECORD_SHA256,
        "integration-input approval record",
        maximum=MAX_RECORD_BYTES,
    )
    current_blob = expose_repository.blob_id(ACCEPTANCE_RECORD.as_posix())
    require(
        current_blob == CURRENT_APPROVAL_RECORD_BLOB,
        "OWNER_APPROVAL_RECORD_BLOB_MISMATCH",
        "authority-verification",
        {"git_blob": CURRENT_APPROVAL_RECORD_BLOB},
        {"git_blob": current_blob},
    )
    try:
        text = record.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise GateError(
            "APPROVAL_RECORD_INVALID_UTF8",
            "authority-verification",
            {"utf8": True},
            {"error": str(exc)},
        ) from exc
    required_markers = {
        "status": "**Status:** `APPROVED`",
        "approved_at": f"**Approved at:** `{APPROVED_AT}`",
        "approved_blob": APPROVAL_BLOB,
        "approved_sha256": APPROVAL_SHA256,
        "approval_quote": APPROVAL_QUOTE,
    }
    missing = sorted(name for name, marker in required_markers.items() if marker not in text)
    duplicate_markers = sorted(
        name
        for name, marker in required_markers.items()
        if text.count(marker) != 1 and name in {"status", "approved_at", "approval_quote"}
    )
    require(
        not missing and not duplicate_markers,
        "OWNER_APPROVAL_RECORD_MISMATCH",
        "authority-verification",
        {
            "status": "APPROVED",
            "approved_at": APPROVED_AT,
            "approved_blob": APPROVAL_BLOB,
            "verbatim_approval": True,
        },
        {"duplicate_or_unanchored_markers": duplicate_markers, "missing_markers": missing},
    )
    phases.append(
        {
            "phase": "authority-verification",
            "status": "PASS",
            "accepted_plan": {
                "git_blob": PLAN_BLOB,
                "sha256": PLAN_SHA256,
            },
            "integration_input_approval": {
                "approved_at": APPROVED_AT,
                "git_blob": APPROVAL_BLOB,
                "sha256": APPROVAL_SHA256,
            },
        }
    )


def load_approved_inputs(
    expose_repository: Any,
    phases: MutableSequence[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]]:
    input_root = expose_repository.root / INPUT_RELATIVE
    raw_files: dict[str, bytes] = {}
    for relative, (expected_size, expected_sha256) in sorted(
        INPUT_FILE_IDENTITIES.items()
    ):
        raw_files[relative] = verify_identity(
            input_root / relative,
            expected_size,
            expected_sha256,
            f"approved input {relative}",
        )
    input_lock = parse_canonical_json(raw_files["input.lock"], "input.lock")
    graph = parse_canonical_json(raw_files["resolved-graph.v1.json"], "resolved graph")
    require(
        isinstance(input_lock, dict)
        and input_lock.get("format") == acquire.FORMAT_INPUT
        and input_lock.get("status") == acquire.STATUS_AWAITING_OWNER,
        "INPUT_LOCK_SCHEMA_MISMATCH",
        "approved-input-verification",
        {
            "format": acquire.FORMAT_INPUT,
            "status": acquire.STATUS_AWAITING_OWNER,
        },
        {
            "format": input_lock.get("format") if isinstance(input_lock, dict) else None,
            "status": input_lock.get("status") if isinstance(input_lock, dict) else None,
        },
    )
    require(
        isinstance(graph, dict) and graph.get("format") == acquire.FORMAT_GRAPH,
        "RESOLVED_GRAPH_SCHEMA_MISMATCH",
        "approved-input-verification",
        {"format": acquire.FORMAT_GRAPH},
        {"format": graph.get("format") if isinstance(graph, dict) else None},
    )
    embedded = {
        "manifest_template": input_lock.get("manifest_template"),
        "integration_lock": input_lock.get("integration_lock"),
        "resolved_graph": input_lock.get("resolved_graph"),
    }
    expected_embedded = {
        "manifest_template": {
            "git_blob_sha1": "cb2cd98508d188b3821397dc1ff10e7a00871cdd",
            "sha256": INPUT_FILE_IDENTITIES["Cargo.integration.toml.in"][1],
            "size": INPUT_FILE_IDENTITIES["Cargo.integration.toml.in"][0],
        },
        "integration_lock": {
            "sha256": INPUT_FILE_IDENTITIES["Cargo.lock"][1],
            "size": INPUT_FILE_IDENTITIES["Cargo.lock"][0],
        },
        "resolved_graph": {
            "byte_size": INPUT_FILE_IDENTITIES["resolved-graph.v1.json"][0],
            "format": acquire.FORMAT_GRAPH,
            "sha256": INPUT_FILE_IDENTITIES["resolved-graph.v1.json"][1],
        },
    }
    require(
        embedded == expected_embedded,
        "INPUT_LOCK_EMBEDDED_IDENTITY_MISMATCH",
        "approved-input-verification",
        expected_embedded,
        embedded,
    )
    host_manifests: dict[str, dict[str, Any]] = {}
    native_records = input_lock.get("native_toolchains")
    require(
        isinstance(native_records, list) and len(native_records) == 2,
        "NATIVE_HOST_SET_MISMATCH",
        "approved-input-verification",
        {
            "host_ids": [
                "expo-build-1000-x86_64-unknown-linux-gnu",
                "m5-macbook-pro-aarch64-apple-darwin",
            ]
        },
        {
            "host_ids": sorted(
                item.get("host_id")
                for item in native_records or []
                if isinstance(item, dict) and isinstance(item.get("host_id"), str)
            )
        },
    )
    for record in native_records:
        host_id = record.get("host_id")
        relative = f"native-toolchains/{host_id}.v1.json"
        require(
            relative in raw_files,
            "NATIVE_HOST_MANIFEST_UNAPPROVED",
            "approved-input-verification",
            {"host_id": host_id, "approved_manifest": True},
            {"host_id": host_id, "approved_manifest": False},
        )
        manifest = parse_canonical_json(raw_files[relative], relative)
        require(
            isinstance(manifest, dict)
            and manifest.get("host_id") == host_id
            and manifest.get("target_triple") == record.get("target_triple")
            and manifest.get("closure") == record.get("closure"),
            "NATIVE_HOST_MANIFEST_BINDING_MISMATCH",
            "approved-input-verification",
            {
                "host_id": host_id,
                "target_triple": record.get("target_triple"),
                "closure": record.get("closure"),
            },
            {
                "host_id": manifest.get("host_id") if isinstance(manifest, dict) else None,
                "target_triple": (
                    manifest.get("target_triple") if isinstance(manifest, dict) else None
                ),
                "closure": manifest.get("closure") if isinstance(manifest, dict) else None,
            },
        )
        host_manifests[str(host_id)] = manifest
    phases.append(
        {
            "phase": "approved-input-verification",
            "status": "PASS",
            "input_lock": {
                "bytes": INPUT_LOCK_SIZE,
                "sha256": INPUT_LOCK_SHA256,
            },
            "resolved_graph": {
                "bytes": INPUT_FILE_IDENTITIES["resolved-graph.v1.json"][0],
                "sha256": INPUT_FILE_IDENTITIES["resolved-graph.v1.json"][1],
            },
            "host_ids": sorted(host_manifests),
        }
    )
    return input_lock, graph, host_manifests


def verify_dependency_manifests(
    input_lock: Mapping[str, Any],
    expose_repository: Any,
    exact_repository: Any,
    phases: MutableSequence[dict[str, Any]],
) -> None:
    records = input_lock.get("dependency_manifests")
    require(
        isinstance(records, list) and records,
        "DEPENDENCY_MANIFEST_SET_INVALID",
        "dependency-manifest-verification",
        {"nonempty": True},
        {"type": type(records).__name__},
    )
    checked: list[str] = []
    identities: list[str] = []
    for index, record in enumerate(records):
        require(
            isinstance(record, dict)
            and isinstance(record.get("id"), str)
            and isinstance(record.get("manifest_path"), str)
            and isinstance(record.get("manifest"), dict),
            "DEPENDENCY_MANIFEST_RECORD_INVALID",
            "dependency-manifest-verification",
            {"index": index, "valid_record": True},
            {"index": index, "record": record},
        )
        logical = record["manifest_path"]
        identity = record["manifest"]
        if logical.startswith("<EXPOSE>/"):
            relative = logical.removeprefix("<EXPOSE>/")
            repository = expose_repository
            path = expose_repository.root / relative
        elif logical.startswith("<EXACT>/"):
            relative = logical.removeprefix("<EXACT>/")
            repository = exact_repository
            path = exact_repository.root / relative
        elif logical == "<INTEGRATION>/Cargo.toml":
            relative = "tools/exact-native-host/Cargo.integration.toml.in"
            repository = expose_repository
            path = expose_repository.root / relative
        else:
            raise GateError(
                "DEPENDENCY_MANIFEST_PATH_OUTSIDE_ROOTS",
                "dependency-manifest-verification",
                {"prefixes": ["<EXPOSE>/", "<EXACT>/", "<INTEGRATION>/Cargo.toml"]},
                {"manifest_path": logical},
            )
        raw = read_regular(path, acquire.MAX_TEMPLATE_BYTES, f"dependency manifest {logical}")
        observed = {
            "git_blob_sha1": repository.blob_id(relative),
            "sha256": sha256_bytes(raw),
        }
        if logical == "<INTEGRATION>/Cargo.toml":
            observed["identity_basis"] = "canonical-template"
        require(
            observed == identity,
            "DEPENDENCY_MANIFEST_IDENTITY_MISMATCH",
            "dependency-manifest-verification",
            {"manifest_path": logical, **identity},
            {"manifest_path": logical, **observed},
        )
        checked.append(logical)
        identities.append(record["id"])
    require(
        identities == sorted(set(identities)),
        "DEPENDENCY_MANIFEST_ORDER_INVALID",
        "dependency-manifest-verification",
        {"identity_order": "sorted_unique"},
        {"identity_order": identities},
    )
    phases.append(
        {
            "phase": "dependency-manifest-verification",
            "status": "PASS",
            "count": len(checked),
        }
    )


def verify_cargo_closure(
    input_lock: Mapping[str, Any],
    cargo_cas_root: Path,
    phases: MutableSequence[dict[str, Any]],
) -> None:
    record = input_lock.get("registry_closure")
    require(
        isinstance(record, dict),
        "CARGO_CLOSURE_BINDING_MISSING",
        "cargo-closure-verification",
        {"binding": True},
        {"binding": False},
    )
    digest = record.get("sha256")
    unresolved_root = cargo_cas_root / "cargo" / "sha256" / str(digest)
    try:
        closure_root = acquire.canonical_existing_dir(
            unresolved_root, "Cargo closure root"
        )
    except Exception as exc:
        raise GateError(
            "CARGO_CLOSURE_ROOT_INVALID",
            "cargo-closure-verification",
            {"path": str(unresolved_root), "canonical_directory": True},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    manifest_path = closure_root / "manifest.v1.json"
    raw = verify_identity(
        manifest_path,
        int(record.get("byte_size", -1)),
        str(digest),
        "Cargo closure manifest",
    )
    manifest = parse_canonical_json(raw, "Cargo closure manifest")
    try:
        acquire.verify_registry_closure(closure_root / "vendor", manifest)
    except Exception as exc:
        raise GateError(
            "CARGO_CLOSURE_CONTENT_MISMATCH",
            "cargo-closure-verification",
            {
                "manifest_sha256": digest,
                "vendor_tree": "exact manifest match",
            },
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    phases.append(
        {
            "phase": "cargo-closure-verification",
            "status": "PASS",
            "manifest_bytes": len(raw),
            "manifest_sha256": digest,
            "vendor_entries": len(manifest.get("entries", [])),
        }
    )


def launcher_like_entries(manifest: Mapping[str, Any]) -> list[dict[str, Any]]:
    needles = (
        "bwrap",
        "dtruss",
        "fs_usage",
        "landlock",
        "opensnoop",
        "sandbox",
        "seccomp",
        "strace",
    )
    output: list[dict[str, Any]] = []
    entries = manifest.get("entries")
    if not isinstance(entries, list):
        return output
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        root = entry.get("root")
        relative = entry.get("path")
        if not isinstance(root, str) or not isinstance(relative, str):
            continue
        logical = f"{root}:{relative}"
        if not any(
            needle in logical.casefold() for needle in needles
        ):
            continue
        mode = entry.get("mode")
        output.append(
            {
                "entry": logical,
                "executable": (
                    isinstance(mode, int)
                    and not isinstance(mode, bool)
                    and bool(mode & 0o111)
                    and entry.get("type") == "regular"
                ),
                "mode": mode,
                "type": entry.get("type"),
            }
        )
    return output[:64]


def verify_native_closures(
    input_lock: Mapping[str, Any],
    host_manifests: Mapping[str, Mapping[str, Any]],
    expose_root: Path,
    native_cas_root: Path,
    phases: MutableSequence[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    records = input_lock.get("native_toolchains")
    assert isinstance(records, list)
    matches: dict[str, list[dict[str, Any]]] = {}
    for record in records:
        assert isinstance(record, dict)
        host_id = str(record["host_id"])
        digest = str(record["closure"]["sha256"])
        unresolved_root = (
            native_cas_root
            / "native-toolchain"
            / "sha256"
            / digest
        )
        try:
            closure_root = acquire.canonical_existing_dir(
                unresolved_root, f"native closure root {host_id}"
            )
        except Exception as exc:
            raise GateError(
                "NATIVE_CLOSURE_ROOT_INVALID",
                "native-closure-verification",
                {
                    "host_id": host_id,
                    "path": str(unresolved_root),
                    "canonical_directory": True,
                },
                {"host_id": host_id, "error": str(exc)[:MAX_ERROR_BYTES]},
            ) from exc
        closure_path = closure_root / "manifest.v1.json"
        raw = verify_identity(
            closure_path,
            int(record["closure"]["byte_size"]),
            digest,
            f"native closure manifest {host_id}",
        )
        closure = parse_canonical_json(raw, f"native closure manifest {host_id}")
        spec_path = (
            expose_root
            / INPUT_RELATIVE
            / "native-toolchain-specs"
            / f"{host_id}.v1.json"
        )
        host_path = (
            expose_root
            / INPUT_RELATIVE
            / "native-toolchains"
            / f"{host_id}.v1.json"
        )
        try:
            capture.validate_capture_artifacts(
                spec_path,
                host_path,
                native_cas_root,
                require_physical_roots=False,
            )
        except Exception as exc:
            raise GateError(
                "NATIVE_CLOSURE_STRUCTURE_MISMATCH",
                "native-closure-verification",
                {
                    "host_id": host_id,
                    "manifest_sha256": digest,
                    "approved_structure": True,
                },
                {"host_id": host_id, "error": str(exc)[:MAX_ERROR_BYTES]},
            ) from exc
        matches[host_id] = launcher_like_entries(closure)
    phases.append(
        {
            "phase": "native-closure-verification",
            "status": "PASS",
            "hosts": [
                {
                    "host_id": host_id,
                    "launcher_like_entries": matches[host_id],
                    "tool_roles": [
                        tool.get("name")
                        for tool in host_manifests[host_id].get("tools", [])
                        if isinstance(tool, dict)
                    ],
                }
                for host_id in sorted(host_manifests)
            ],
            "physical_re_attestation": "not-started-before-prior-admission-decision",
        }
    )
    return matches


def exact_fields(
    value: Any,
    fields: set[str],
    label: str,
) -> Mapping[str, Any]:
    require(
        isinstance(value, dict) and set(value) == fields,
        "CREDITED_ADMISSION_SCHEMA_INVALID",
        "credited-admission-binding",
        {"label": label, "fields": sorted(fields)},
        {
            "label": label,
            "fields": sorted(value) if isinstance(value, dict) else None,
        },
    )
    return value


def validate_credited_admission_binding(
    input_lock: Mapping[str, Any],
    host_manifests: Mapping[str, Mapping[str, Any]],
    launcher_matches: Mapping[str, Sequence[Mapping[str, Any]]],
) -> dict[str, Any]:
    """Validate only owner-approved launcher authority, never ambient tools.

    The positive schema is intentionally strict so fixture tests can prove
    that a basename, PATH entry, deny-only sandbox, or trace-only observer
    cannot satisfy the gate.  Adding this field changes ``input.lock`` bytes
    and therefore requires a fresh exact-byte approval.
    """

    binding = input_lock.get("credited_admission")
    if binding is None:
        observed_hosts = []
        for host_id in sorted(host_manifests):
            manifest = host_manifests[host_id]
            tools = [
                tool
                for tool in manifest.get("tools", [])
                if isinstance(tool, dict)
            ]
            observed_hosts.append(
                {
                    "approved_launcher_count": sum(
                        tool.get("name") == LAUNCHER_ROLE for tool in tools
                    ),
                    "host_id": host_id,
                    "launcher_like_closure_entries": list(
                        launcher_matches.get(host_id, ())
                    ),
                    "tool_roles": [tool.get("name") for tool in tools],
                }
            )
        raise GateError(
            "SANDBOX_CAPABILITY_UNAPPROVED",
            "credited-admission-binding",
            {
                "input_lock_field": "credited_admission",
                "format": FORMAT_ADMISSION,
                "launcher_role": LAUNCHER_ROLE,
                "enforcement": list(REQUIRED_ENFORCEMENT),
                "observation": list(REQUIRED_OBSERVATION),
                "read_set_format": "read-set.v1.json",
                "exec_set_format": "exec-set.v1.json",
                "loss_detection": "fail-closed-zero-drop-counter",
                "owner_approved": True,
            },
            {
                "input_lock_field": "absent",
                "hosts": observed_hosts,
                "read_set": None,
                "exec_set": None,
                "owner_approved": False,
            },
        )

    binding = exact_fields(binding, {"format", "hosts"}, "credited_admission")
    require(
        binding["format"] == FORMAT_ADMISSION,
        "CREDITED_ADMISSION_FORMAT_INVALID",
        "credited-admission-binding",
        {"format": FORMAT_ADMISSION},
        {"format": binding["format"]},
    )
    hosts = binding["hosts"]
    require(
        isinstance(hosts, list),
        "CREDITED_ADMISSION_HOSTS_INVALID",
        "credited-admission-binding",
        {"hosts": "list"},
        {"hosts": type(hosts).__name__},
    )
    validated: list[dict[str, Any]] = []
    expected_host_ids = sorted(host_manifests)
    for index, item in enumerate(hosts):
        item = exact_fields(
            item,
            {
                "enforcement",
                "evidence_formats",
                "host_id",
                "launcher",
                "loss_detection",
                "observation",
            },
            f"credited_admission.hosts[{index}]",
        )
        host_id = item["host_id"]
        require(
            isinstance(host_id, str) and host_id in host_manifests,
            "CREDITED_ADMISSION_HOST_UNKNOWN",
            "credited-admission-binding",
            {"host_id": expected_host_ids},
            {"host_id": host_id},
        )
        launcher = exact_fields(
            item["launcher"],
            {"declared_entry", "role", "sha256"},
            f"credited_admission.hosts[{index}].launcher",
        )
        tools = [
            tool
            for tool in host_manifests[host_id].get("tools", [])
            if isinstance(tool, dict) and tool.get("name") == LAUNCHER_ROLE
        ]
        require(
            len(tools) == 1
            and launcher["role"] == LAUNCHER_ROLE
            and launcher["declared_entry"] == tools[0].get("declared_entry")
            and launcher["sha256"] == tools[0].get("sha256"),
            "CREDITED_ADMISSION_LAUNCHER_UNBOUND",
            "credited-admission-binding",
            {
                "host_id": host_id,
                "one_approved_launcher": True,
                "launcher": launcher,
            },
            {
                "host_id": host_id,
                "matching_approved_tools": tools,
            },
        )
        require(
            item["enforcement"] == list(REQUIRED_ENFORCEMENT),
            "CREDITED_ADMISSION_ENFORCEMENT_INCOMPLETE",
            "credited-admission-binding",
            {"host_id": host_id, "enforcement": list(REQUIRED_ENFORCEMENT)},
            {"host_id": host_id, "enforcement": item["enforcement"]},
        )
        require(
            item["observation"] == list(REQUIRED_OBSERVATION),
            "CREDITED_ADMISSION_OBSERVATION_INCOMPLETE",
            "credited-admission-binding",
            {"host_id": host_id, "observation": list(REQUIRED_OBSERVATION)},
            {"host_id": host_id, "observation": item["observation"]},
        )
        require(
            item["evidence_formats"]
            == ["exec-set.v1.json", "read-set.v1.json"],
            "CREDITED_ADMISSION_EVIDENCE_FORMATS_INCOMPLETE",
            "credited-admission-binding",
            {
                "host_id": host_id,
                "evidence_formats": ["exec-set.v1.json", "read-set.v1.json"],
            },
            {"host_id": host_id, "evidence_formats": item["evidence_formats"]},
        )
        require(
            item["loss_detection"] == "fail-closed-zero-drop-counter",
            "CREDITED_ADMISSION_LOSS_DETECTION_INCOMPLETE",
            "credited-admission-binding",
            {
                "host_id": host_id,
                "loss_detection": "fail-closed-zero-drop-counter",
            },
            {"host_id": host_id, "loss_detection": item["loss_detection"]},
        )
        validated.append(dict(item))
    require(
        [item["host_id"] for item in validated] == expected_host_ids,
        "CREDITED_ADMISSION_HOST_SET_MISMATCH",
        "credited-admission-binding",
        {"host_ids": expected_host_ids},
        {"host_ids": [item["host_id"] for item in validated]},
    )
    return {"format": FORMAT_ADMISSION, "hosts": validated}


def blocker_fingerprint(error: GateError) -> str:
    stable = {
        "boundary": error.boundary,
        "code": error.code,
        "expected": error.expected,
        "observed": error.observed,
        "phase": error.phase,
    }
    return sha256_bytes(canonical_bytes(stable))


def verify_preflight(
    options: argparse.Namespace,
    phases: MutableSequence[dict[str, Any]],
) -> dict[str, Any]:
    admit_invocation(options, phases)
    reject_injection_environment(os.environ)
    phases.append(
        {
            "phase": "environment-admission",
            "status": "PASS",
            "rejected_build_injection_names": [],
        }
    )
    try:
        options.cargo_cas_root = acquire.canonical_existing_dir(
            options.cargo_cas_root, "Cargo CAS root"
        )
        options.native_cas_root = acquire.canonical_existing_dir(
            options.native_cas_root, "native CAS root"
        )
    except Exception as exc:
        raise GateError(
            "CAS_ROOT_ADMISSION_FAILED",
            "input-store-admission",
            {
                "cargo_cas_root": "canonical existing directory",
                "native_cas_root": "canonical existing directory",
            },
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    phases.append(
        {
            "phase": "input-store-admission",
            "status": "PASS",
            "cargo_cas_root": str(options.cargo_cas_root),
            "native_cas_root": str(options.native_cas_root),
        }
    )
    expose_repository, exact_repository = admit_sources(
        options.expose_root, options.exact_root, options.git, phases
    )
    verify_authority(expose_repository, phases)
    input_lock, _, host_manifests = load_approved_inputs(expose_repository, phases)
    verify_dependency_manifests(
        input_lock, expose_repository, exact_repository, phases
    )
    verify_cargo_closure(input_lock, options.cargo_cas_root, phases)
    launcher_matches = verify_native_closures(
        input_lock,
        host_manifests,
        expose_repository.root,
        options.native_cas_root,
        phases,
    )
    admission = validate_credited_admission_binding(
        input_lock, host_manifests, launcher_matches
    )
    phases.append(
        {
            "phase": "credited-admission-binding",
            "status": "PASS",
            "binding": admission,
        }
    )
    return {
        "Expose": {
            "commit": expose_repository.commit,
            "tree": expose_repository.tree,
        },
        "Exact": {
            "commit": exact_repository.commit,
            "tree": exact_repository.tree,
        },
        "host_ids": sorted(host_manifests),
        "input_lock_sha256": INPUT_LOCK_SHA256,
    }


def directory_open_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )


def fsync_directory_fd(descriptor: int) -> None:
    os.fsync(descriptor)


def fsync_directory(path: Path) -> None:
    descriptor = os.open(path, directory_open_flags())
    try:
        fsync_directory_fd(descriptor)
    finally:
        os.close(descriptor)


def same_inode(first: os.stat_result, second: os.stat_result) -> bool:
    return (
        first.st_dev == second.st_dev
        and first.st_ino == second.st_ino
        and stat.S_IFMT(first.st_mode) == stat.S_IFMT(second.st_mode)
    )


def write_exclusive_json_at(directory_fd: int, name: str, value: Any) -> None:
    """Create one durable record without deleting a raced pre-existing inode."""

    require(
        name not in ("", ".", "..") and "/" not in name,
        "EVIDENCE_RECORD_NAME_INVALID",
        "evidence-write",
        {"single_path_component": True},
        {"name": name},
    )
    raw = canonical_bytes(value)
    created: os.stat_result | None = None
    try:
        descriptor = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o600,
            dir_fd=directory_fd,
        )
        os.fchmod(descriptor, 0o600)
        created = os.fstat(descriptor)
        require(
            stat.S_ISREG(created.st_mode),
            "EVIDENCE_RECORD_NOT_REGULAR",
            "evidence-write",
            {"regular_file": True},
            {"name": name, "mode": stat.S_IFMT(created.st_mode)},
        )
        with os.fdopen(descriptor, "wb") as destination:
            destination.write(raw)
            destination.flush()
            os.fsync(destination.fileno())
        fsync_directory_fd(directory_fd)
    except BaseException:
        if created is not None:
            try:
                current = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                if same_inode(created, current):
                    os.unlink(name, dir_fd=directory_fd)
                    fsync_directory_fd(directory_fd)
            except OSError:
                pass
        raise


def write_exclusive_json(path: Path, value: Any) -> None:
    """Path convenience wrapper for fixtures; credited writes retain a dirfd."""

    parent_fd = os.open(path.parent, directory_open_flags())
    try:
        write_exclusive_json_at(parent_fd, path.name, value)
    finally:
        os.close(parent_fd)


def validate_evidence_path(path: Path) -> tuple[Path, str]:
    require(
        path.is_absolute(),
        "EVIDENCE_ROOT_NOT_ABSOLUTE",
        "evidence-start",
        {"absolute": True},
        {"path": str(path)},
    )
    normalized = Path(os.path.normpath(str(path)))
    require(
        normalized == path,
        "EVIDENCE_ROOT_NOT_CANONICAL",
        "evidence-start",
        {"canonical": True},
        {"path": str(path)},
    )
    try:
        parent = path.parent.resolve(strict=True)
    except OSError as exc:
        raise GateError(
            "EVIDENCE_PARENT_UNSAFE",
            "evidence-start",
            {"canonical_existing_parent": True},
            {"requested_parent": str(path.parent), "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    require(
        path.parent == parent and parent.is_dir() and not parent.is_symlink(),
        "EVIDENCE_PARENT_UNSAFE",
        "evidence-start",
        {
            "canonical": True,
            "regular_directory": True,
            "symlink": False,
        },
        {
            "requested_parent": str(path.parent),
            "resolved_parent": str(parent),
        },
    )
    require(
        not path.exists() and not path.is_symlink(),
        "EVIDENCE_ROOT_REUSED",
        "evidence-start",
        {"exists": False, "symlink": False},
        {"path": str(path), "exists": path.exists(), "symlink": path.is_symlink()},
    )
    return parent, path.name


def reject_evidence_overlap(path: Path, protected_roots: Mapping[str, Path]) -> None:
    overlaps = sorted(
        label
        for label, root in protected_roots.items()
        if acquire.paths_overlap(path, root)
    )
    require(
        not overlaps,
        "EVIDENCE_ROOT_OVERLAPS_APPROVED_INPUT",
        "evidence-start",
        {"overlaps": []},
        {"path": str(path), "overlaps": overlaps},
    )


def admit_invocation(
    options: argparse.Namespace,
    phases: MutableSequence[dict[str, Any]] | None = None,
) -> dict[str, Path]:
    """Bind the executing bytes to the admitted checkout before evidence/build.

    @ref LLP 0143#hermetic-integration-build — a copied or site-injected
    verifier cannot attest a different pristine checkout.
    """

    require(
        bool(sys.flags.isolated),
        "PYTHON_RUNTIME_NOT_ISOLATED",
        "runner-admission",
        {"isolated_python": True},
        {"isolated_python": bool(sys.flags.isolated)},
    )
    try:
        roots = {
            "Expose": acquire.canonical_existing_dir(
                options.expose_root, "Expose source"
            ),
            "Exact": acquire.canonical_existing_dir(options.exact_root, "Exact source"),
            "Cargo CAS": acquire.canonical_existing_dir(
                options.cargo_cas_root, "Cargo CAS root"
            ),
            "native CAS": acquire.canonical_existing_dir(
                options.native_cas_root, "native CAS root"
            ),
        }
        options.git = acquire.canonical_existing_file(
            options.git, "Git executable", executable=True
        )
    except Exception as exc:
        raise GateError(
            "INVOCATION_PATH_ADMISSION_FAILED",
            "runner-admission",
            {"roots": "canonical existing directories", "git": "canonical executable"},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    expected_script = roots["Expose"] / INPUT_RELATIVE / SCRIPT_PATH.name
    try:
        script_metadata = SCRIPT_PATH.lstat()
        resolved_script = SCRIPT_PATH.resolve(strict=True)
    except OSError as exc:
        raise GateError(
            "RUNNER_SOURCE_UNAVAILABLE",
            "runner-admission",
            {"script": str(expected_script), "regular_non_symlink": True},
            {"script": str(SCRIPT_PATH), "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    require(
        roots["Expose"] == REPOSITORY_ROOT
        and SCRIPT_PATH == expected_script
        and resolved_script == expected_script
        and stat.S_ISREG(script_metadata.st_mode)
        and not SCRIPT_PATH.is_symlink(),
        "RUNNER_SOURCE_ROOT_MISMATCH",
        "runner-admission",
        {
            "repository_root": str(roots["Expose"]),
            "script": str(expected_script),
            "regular_non_symlink": True,
        },
        {
            "repository_root": str(REPOSITORY_ROOT),
            "script": str(SCRIPT_PATH),
            "resolved_script": str(resolved_script),
            "mode": stat.S_IFMT(script_metadata.st_mode),
            "symlink": SCRIPT_PATH.is_symlink(),
        },
    )
    options.expose_root = roots["Expose"]
    options.exact_root = roots["Exact"]
    options.cargo_cas_root = roots["Cargo CAS"]
    options.native_cas_root = roots["native CAS"]
    if phases is not None:
        phases.append(
            {
                "phase": "runner-admission",
                "status": "PASS",
                "isolated_python": True,
                "repository_root": str(roots["Expose"]),
                "script": str(SCRIPT_PATH.relative_to(roots["Expose"])),
            }
        )
    return roots


class EvidenceDirectory:
    def __init__(
        self,
        path: Path,
        parent_fd: int,
        directory_fd: int,
        metadata: os.stat_result,
    ) -> None:
        self.path = path
        self.parent_fd = parent_fd
        self.directory_fd = directory_fd
        self.metadata = metadata

    def verify_identity(self) -> None:
        opened = os.fstat(self.directory_fd)
        named = os.stat(
            self.path.name,
            dir_fd=self.parent_fd,
            follow_symlinks=False,
        )
        require(
            stat.S_ISDIR(opened.st_mode)
            and same_inode(self.metadata, opened)
            and same_inode(self.metadata, named),
            "EVIDENCE_ROOT_CHANGED",
            "evidence-write",
            {
                "path": str(self.path),
                "same_opened_and_named_directory": True,
            },
            {
                "opened_inode": [opened.st_dev, opened.st_ino],
                "named_inode": [named.st_dev, named.st_ino],
                "started_inode": [self.metadata.st_dev, self.metadata.st_ino],
            },
        )

    def write(self, name: str, value: Any) -> None:
        self.verify_identity()
        write_exclusive_json_at(self.directory_fd, name, value)
        self.verify_identity()

    def close(self) -> None:
        os.close(self.directory_fd)
        os.close(self.parent_fd)


def create_evidence_root(path: Path, started: Mapping[str, Any]) -> EvidenceDirectory:
    parent, name = validate_evidence_path(path)
    parent_fd = os.open(parent, directory_open_flags())
    directory_fd = -1
    try:
        parent_before = os.fstat(parent_fd)
        parent_named = parent.lstat()
        require(
            stat.S_ISDIR(parent_before.st_mode)
            and same_inode(parent_before, parent_named),
            "EVIDENCE_PARENT_CHANGED",
            "evidence-start",
            {"same_opened_and_named_directory": True},
            {
                "opened_inode": [parent_before.st_dev, parent_before.st_ino],
                "named_inode": [parent_named.st_dev, parent_named.st_ino],
            },
        )
        os.mkdir(name, 0o700, dir_fd=parent_fd)
        fsync_directory_fd(parent_fd)
        directory_fd = os.open(name, directory_open_flags(), dir_fd=parent_fd)
        metadata = os.fstat(directory_fd)
        evidence = EvidenceDirectory(path, parent_fd, directory_fd, metadata)
        evidence.verify_identity()
        evidence.write("started.v1.json", started)
        return evidence
    except OSError as exc:
        if directory_fd >= 0:
            os.close(directory_fd)
        os.close(parent_fd)
        raise GateError(
            "EVIDENCE_START_WRITE_FAILED",
            "evidence-start",
            {"durable_started_record": True},
            {"path": str(path), "error": str(exc)[:MAX_ERROR_BYTES]},
        ) from exc
    except BaseException:
        if directory_fd >= 0:
            os.close(directory_fd)
        os.close(parent_fd)
        raise


def action_absence() -> dict[str, Any]:
    return {
        "activity_claim_scope": "fixed-runner-control-flow-noncredit",
        "build_phase_reached": False,
        "cargo_invocations": None,
        "complete_process_observation": False,
        "device_activity": "not_observed",
        "integration_executions": None,
        "link_invocations": None,
        "network_activity": "not_observed",
        "process_counts_claimed": False,
        "rustc_invocations": None,
        "ssh_invocations": None,
        "worker_executions": None,
    }


def terminal_result(
    error: GateError,
    phases: Sequence[Mapping[str, Any]],
    started_utc: str,
) -> dict[str, Any]:
    return {
        "actions": action_absence(),
        "blocker": {
            "boundary": error.boundary,
            "code": error.code,
            "expected": error.expected,
            "fingerprint_sha256": blocker_fingerprint(error),
            "observed": error.observed,
            "phase": error.phase,
        },
        "evidence_class": EVIDENCE_CLASS,
        "format": FORMAT_RECEIPT,
        "history": [
            {"status": "STARTED", "utc": started_utc},
            {"status": "OUTCOME_2_BLOCKER", "utc": utc_now()},
        ],
        "owner": "Charlie Cheever",
        "outcome": 2,
        "phases": list(phases),
        "remaining_uncertainty": (
            "No integration compilation, Exact external worker, canonical-kernel "
            "projection, receipt path, pixels, window parity, negative corpus, or "
            "teardown received credit."
        ),
        "status": "OUTCOME_2_BLOCKER",
        "next_experiment": (
            "Design and independently review a bootstrap-covering admission launcher; "
            "capture its executable/runtime bytes and capability binding in both "
            "native closures; reacquire the changed lock/manifests; obtain fresh "
            "exact-byte owner approval; then rerun this preflight before Cargo."
        ),
    }


def print_result(value: Mapping[str, Any]) -> None:
    sys.stdout.buffer.write(canonical_bytes(value))
    sys.stdout.buffer.flush()


def execute_preflight(options: argparse.Namespace) -> int:
    phases: list[dict[str, Any]] = []
    started = utc_now()
    try:
        admitted = verify_preflight(options, phases)
    except GateError as error:
        result = {
            "actions": action_absence(),
            "blocker": {
                "boundary": error.boundary,
                "code": error.code,
                "expected": error.expected,
                "fingerprint_sha256": blocker_fingerprint(error),
                "observed": error.observed,
                "phase": error.phase,
            },
            "format": "exact-native-host-credit-preflight-v1",
            "phases": phases,
            "started_utc": started,
            "status": "PREFLIGHT_BLOCKED",
            "would_record_outcome": 2,
        }
        print_result(result)
        return 78 if error.code == "SANDBOX_CAPABILITY_UNAPPROVED" else 2
    except Exception as exc:
        error = GateError(
            "UNEXPECTED_PREFLIGHT_FAILURE",
            "preflight",
            {"exception": None},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
        result = {
            "actions": action_absence(),
            "blocker": {
                "boundary": error.boundary,
                "code": error.code,
                "expected": error.expected,
                "fingerprint_sha256": blocker_fingerprint(error),
                "observed": error.observed,
                "phase": error.phase,
            },
            "format": "exact-native-host-credit-preflight-v1",
            "phases": phases,
            "started_utc": started,
            "status": "PREFLIGHT_FAILED",
        }
        print_result(result)
        return 2
    print_result(
        {
            "actions": action_absence(),
            "admitted": admitted,
            "format": "exact-native-host-credit-preflight-v1",
            "phases": phases,
            "status": "PREFLIGHT_PASS_BUILD_NOT_STARTED",
        }
    )
    return 0


def execute_run(options: argparse.Namespace) -> int:
    started_utc = utc_now()
    started = {
        "actions": action_absence(),
        "format": FORMAT_STARTED,
        "owner": "Charlie Cheever",
        "started_utc": started_utc,
        "status": "STARTED",
    }
    try:
        roots = admit_invocation(options)
        validate_evidence_path(options.evidence_dir)
        reject_evidence_overlap(options.evidence_dir, roots)
    except GateError as error:
        print_result(
            {
                "actions": action_absence(),
                "blocker": {
                    "boundary": error.boundary,
                    "code": error.code,
                    "expected": error.expected,
                    "observed": error.observed,
                    "phase": error.phase,
                },
                "format": FORMAT_RECEIPT,
                "status": "EVIDENCE_NOT_STARTED_NO_TERMINAL_OUTCOME",
            }
        )
        return 2
    try:
        evidence_root = create_evidence_root(options.evidence_dir, started)
    except GateError as error:
        print_result(
            {
                "blocker": {
                    "boundary": error.boundary,
                    "code": error.code,
                    "expected": error.expected,
                    "observed": error.observed,
                    "phase": error.phase,
                },
                "format": FORMAT_RECEIPT,
                "status": "EVIDENCE_START_FAILED_NO_TERMINAL_OUTCOME",
            }
        )
        return 2

    phases: list[dict[str, Any]] = []
    try:
        admitted = verify_preflight(options, phases)
        raise GateError(
            "CREDITED_BUILD_RUNNER_NOT_IMPLEMENTED",
            "build-link",
            {
                "locked_offline_build": True,
                "complete_read_exec_evidence": True,
            },
            {
                "input_admission": admitted,
                "build_invoked": False,
                "reason": "no fail-open placeholder build exists",
            },
            boundary="build/link",
        )
    except GateError as error:
        terminal = terminal_result(error, phases, started_utc)
        try:
            evidence_root.write("receipt.v1.json", terminal)
        except BaseException as exc:
            print_result(
                {
                    "actions": action_absence(),
                    "error": str(exc)[:MAX_ERROR_BYTES],
                    "format": FORMAT_RECEIPT,
                    "started_record": str(evidence_root.path / "started.v1.json"),
                    "status": "EVIDENCE_TERMINAL_WRITE_FAILED_NO_OUTCOME_CLAIM",
                }
            )
            evidence_root.close()
            return 2
        evidence_root.close()
        print_result(terminal)
        return 78 if error.code == "SANDBOX_CAPABILITY_UNAPPROVED" else 2
    except Exception as exc:
        error = GateError(
            "UNEXPECTED_RUN_FAILURE",
            "run",
            {"exception": None},
            {"error": str(exc)[:MAX_ERROR_BYTES]},
        )
        terminal = terminal_result(error, phases, started_utc)
        try:
            evidence_root.write("receipt.v1.json", terminal)
        except BaseException as write_exc:
            print_result(
                {
                    "actions": action_absence(),
                    "error": str(write_exc)[:MAX_ERROR_BYTES],
                    "format": FORMAT_RECEIPT,
                    "started_record": str(evidence_root.path / "started.v1.json"),
                    "status": "EVIDENCE_TERMINAL_WRITE_FAILED_NO_OUTCOME_CLAIM",
                }
            )
            evidence_root.close()
            return 2
        evidence_root.close()
        print_result(terminal)
        return 2


def parser() -> argparse.ArgumentParser:
    output = argparse.ArgumentParser(
        description=(
            "Verify LLP 0143 owner-approved inputs and stop unless an approved, "
            "bootstrap-covering, completely observable admission launcher exists."
        )
    )
    subcommands = output.add_subparsers(dest="command", required=True)
    for name in ("preflight", "run"):
        command = subcommands.add_parser(name)
        command.add_argument("--expose-root", type=Path, required=True)
        command.add_argument("--exact-root", type=Path, required=True)
        command.add_argument("--cargo-cas-root", type=Path, required=True)
        command.add_argument("--native-cas-root", type=Path, required=True)
        command.add_argument("--git", type=Path, required=True)
        if name == "run":
            command.add_argument("--evidence-dir", type=Path, required=True)
    return output


def main(arguments: Sequence[str] | None = None) -> int:
    options = parser().parse_args(arguments)
    if options.command == "preflight":
        return execute_preflight(options)
    return execute_run(options)


if __name__ == "__main__":
    raise SystemExit(main())
