"""Shared closed data rules for the hard-disabled console-direct candidate."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping


PROFILE = "llp0151-r4-console-direct-read-only-acquisition-a1-v1"
CLAIM_LIMIT = (
    "HOST_STATIC_CANDIDATE_ONLY_NO_R4_CREDIT_NO_REMOTE_CONTACT_NO_PHONE_ACTION"
)
TRANSPORT_UNIT = "NONE_NOT_APPLICABLE_CONSOLE_DIRECT_READ_ONLY"
UNCOMMISSIONED = "UNCOMMISSIONED_REVIEW_REQUIRED_DO_NOT_EXECUTE"
REMOTE_CONTACT = False

# @ref LLP 0152#hard-disable-and-activation-boundary — Activation is a source
# revision and review, never a runtime flag.
EXECUTION_BUILD_DISABLED = True

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
TOKEN_RE = re.compile(r"^[A-Za-z0-9._:+/-]{1,256}$")
MAX_JSON_DEPTH = 32
MAX_JSON_INTEGER = (1 << 63) - 1


class CandidateError(RuntimeError):
    """The candidate or an evidence value differs from its closed contract."""


class ExecutionDisabled(CandidateError):
    """The host/static build refused an execution path."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CandidateError(message)


def require_execution_disabled() -> None:
    """Fail before a caller can create a socket, root, or remote side effect."""

    # Keep this branch deliberately literal. A future activation removes it in
    # reviewed source rather than injecting a token or environment override.
    if EXECUTION_BUILD_DISABLED:
        raise ExecutionDisabled(
            "console-direct candidate is hard-disabled pending commissioning "
            "and independent review"
        )
    raise ExecutionDisabled("unreviewed activation shape")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def is_exact_int(value: Any, minimum: int | None = None) -> bool:
    return type(value) is int and (minimum is None or value >= minimum)


def valid_sha256(value: Any, *, nonzero: bool = True) -> bool:
    return (
        isinstance(value, str)
        and SHA256_RE.fullmatch(value) is not None
        and (not nonzero or value != "0" * 64)
    )


def _validate_json_value(value: Any, depth: int = 0) -> None:
    require(depth <= MAX_JSON_DEPTH, "JSON nesting exceeds bound")
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        require(
            -MAX_JSON_INTEGER <= value <= MAX_JSON_INTEGER,
            "JSON integer exceeds signed-64 bound",
        )
        return
    if isinstance(value, str):
        require("\x00" not in value, "JSON string contains NUL")
        try:
            value.encode("ascii")
        except UnicodeEncodeError as exc:
            raise CandidateError("JSON string is not ASCII") from exc
        return
    if isinstance(value, list):
        for item in value:
            _validate_json_value(item, depth + 1)
        return
    if isinstance(value, dict):
        for key, item in value.items():
            require(isinstance(key, str), "JSON key is not a string")
            _validate_json_value(key, depth + 1)
            _validate_json_value(item, depth + 1)
        return
    raise CandidateError(f"forbidden JSON type: {type(value).__name__}")


def canonical_bytes(value: Any) -> bytes:
    _validate_json_value(value)
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise CandidateError("value is not canonical JSON") from exc


def canonical_line(value: Any) -> bytes:
    return canonical_bytes(value) + b"\n"


def _reject_float(_: str) -> None:
    raise CandidateError("floating-point JSON is forbidden")


def _reject_constant(_: str) -> None:
    raise CandidateError("non-finite JSON is forbidden")


def _strict_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key")
        value[key] = item
    return value


def parse_canonical(
    raw: bytes,
    *,
    maximum: int,
    require_newline: bool = False,
) -> Any:
    require(0 < len(raw) <= maximum, "canonical JSON size differs")
    body = raw
    if require_newline:
        require(raw.endswith(b"\n") and not raw.endswith(b"\n\n"), "line framing differs")
        body = raw[:-1]
    try:
        decoded = body.decode("ascii")
        value = json.loads(
            decoded,
            object_pairs_hook=_strict_pairs,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CandidateError("canonical JSON parsing failed") from exc
    _validate_json_value(value)
    expected = canonical_line(value) if require_newline else canonical_bytes(value)
    require(expected == raw, "JSON bytes are not canonical")
    return value


def require_exact_keys(
    value: Mapping[str, Any],
    keys: set[str] | frozenset[str],
    label: str,
) -> None:
    require(isinstance(value, Mapping), f"{label} is not an object")
    require(set(value) == set(keys), f"{label} key set differs")


def contains_uncommissioned(value: Any) -> bool:
    if isinstance(value, str):
        return UNCOMMISSIONED in value
    if isinstance(value, list):
        return any(contains_uncommissioned(item) for item in value)
    if isinstance(value, Mapping):
        return any(
            contains_uncommissioned(key) or contains_uncommissioned(item)
            for key, item in value.items()
        )
    return False

