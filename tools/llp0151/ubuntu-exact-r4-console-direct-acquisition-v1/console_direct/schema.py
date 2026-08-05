"""Closed schemas for config, authority, snapshots, and result evidence."""

from __future__ import annotations

import ipaddress
from pathlib import PurePosixPath
from typing import Any, Mapping

from .common import (
    CLAIM_LIMIT,
    EXECUTION_BUILD_DISABLED,
    PROFILE,
    TRANSPORT_UNIT,
    UNCOMMISSIONED,
    CandidateError,
    contains_uncommissioned,
    is_exact_int,
    require,
    require_exact_keys,
    valid_sha256,
)


RUN_CONFIG_KEYS = frozenset(
    {
        "schema",
        "profile",
        "hard_disabled",
        "claim_limit",
        "provenance",
        "expected_host_and_fleet",
        "channel_endpoints_and_deadlines",
        "loader_and_runtime_contract",
        "package_project_transaction_scope",
        "systemd_query_contract",
        "filesystem_noatime_contract",
        "resource_and_process_bounds",
        "result_and_privacy_schema",
        "historical_retirement_roles",
        "transport_unit",
    }
)

PIN_KEYS = frozenset({"sha256", "size"})
ENDPOINT_KEYS = frozenset(
    {"address", "bearer", "byte_cap", "nonce", "port", "subprofile"}
)
CHANNELS = ("source", "control", "result")
CHANNEL_SUBPROFILES = {
    "source": (
        "llp0151-r4-console-direct-read-only-acquisition-a1-v1-source-config-v1"
    ),
    "control": (
        "llp0151-r4-console-direct-read-only-acquisition-a1-v1-"
        "prestate-operator-control-v1"
    ),
    "result": (
        "llp0151-r4-console-direct-read-only-acquisition-a1-v1-"
        "canonical-result-v1"
    ),
}
FRAMEWORK_PIN = {
    "sha256": "ee9f471a421c866ea47bc39905c6f4210e73e4915e4a7b8b76f781085f74f12c",
    "size": 55_849,
}


def validate_pin(value: Any, label: str, *, allow_sentinel: bool) -> None:
    require_exact_keys(value, PIN_KEYS, label)
    require(
        is_exact_int(value["size"], 1) and value["size"] <= 64 * 1024 * 1024,
        f"{label} size differs",
    )
    if allow_sentinel and value["sha256"] == UNCOMMISSIONED:
        return
    require(valid_sha256(value["sha256"]), f"{label} digest differs")


def _validate_endpoint(value: Any, label: str, *, commissioned: bool) -> None:
    require_exact_keys(value, ENDPOINT_KEYS, label)
    require(is_exact_int(value["byte_cap"], 1), f"{label} cap differs")
    require(
        is_exact_int(value["port"], 1) and value["port"] <= 65535,
        f"{label} port differs",
    )
    for field in ("bearer", "nonce"):
        require(
            isinstance(value[field], str) and 16 <= len(value[field]) <= 256,
            f"{label} {field} differs",
        )
    require(isinstance(value["address"], str), f"{label} address differs")
    channel = label.split(" ", 1)[0]
    require(
        value["subprofile"] == CHANNEL_SUBPROFILES[channel],
        f"{label} subprofile differs",
    )
    if commissioned:
        try:
            parsed = ipaddress.IPv4Address(value["address"])
        except ipaddress.AddressValueError as exc:
            raise CandidateError(f"{label} address differs") from exc
        require(
            not (
                parsed.is_unspecified
                or parsed.is_loopback
                or parsed.is_multicast
                or parsed.is_private
                or parsed.is_reserved
            ),
            f"{label} address class differs",
        )
        require(not contains_uncommissioned(value), f"{label} retains sentinel")
    else:
        require(contains_uncommissioned(value), f"{label} lacks hard-disable sentinel")


def validate_run_config(value: Any, *, commissioned: bool = False) -> Mapping[str, Any]:
    require_exact_keys(value, RUN_CONFIG_KEYS, "run config")
    require(value["schema"] == "llp0152-run-config-v1", "config schema differs")
    require(value["profile"] == PROFILE, "config profile differs")
    require(value["claim_limit"] == CLAIM_LIMIT, "config claim differs")
    require(value["transport_unit"] == TRANSPORT_UNIT, "transport differs")
    require(
        type(value["hard_disabled"]) is bool,
        "config hard-disabled value has wrong type",
    )
    require(
        value["hard_disabled"] is (not commissioned),
        "config hard-disabled value differs",
    )
    require(
        "config_sha256" not in value and "self_digest" not in value,
        "cyclic config digest is forbidden",
    )

    provenance = value["provenance"]
    require_exact_keys(
        provenance,
        {"expose_commit", "framework", "loader_template", "verifier_source"},
        "provenance",
    )
    validate_pin(provenance["framework"], "framework pin", allow_sentinel=False)
    require(provenance["framework"] == FRAMEWORK_PIN, "framework pin differs")
    validate_pin(
        provenance["loader_template"],
        "loader-template pin",
        allow_sentinel=not commissioned,
    )
    validate_pin(
        provenance["verifier_source"],
        "verifier-source pin",
        allow_sentinel=not commissioned,
    )
    if commissioned:
        require(valid_sha256(provenance["expose_commit"], nonzero=True), "commit differs")
    else:
        require(provenance["expose_commit"] == UNCOMMISSIONED, "commit sentinel differs")

    endpoints = value["channel_endpoints_and_deadlines"]
    require_exact_keys(
        endpoints,
        {
            "channels",
            "connect_deadline_ms",
            "frame_deadline_ms",
            "result_deadline_ms",
            "terminal_validator_budget_ms",
        },
        "channel contract",
    )
    require_exact_keys(endpoints["channels"], set(CHANNELS), "channels")
    for channel in CHANNELS:
        _validate_endpoint(
            endpoints["channels"][channel],
            f"{channel} endpoint",
            commissioned=commissioned,
        )
    ports = [endpoints["channels"][name]["port"] for name in CHANNELS]
    nonces = [endpoints["channels"][name]["nonce"] for name in CHANNELS]
    bearers = [endpoints["channels"][name]["bearer"] for name in CHANNELS]
    require(len(set(ports)) == 3, "channel ports are not distinct")
    require(len(set(nonces)) == 3, "channel nonces are not distinct")
    require(len(set(bearers)) == 3, "channel bearers are not distinct")
    for field in (
        "connect_deadline_ms",
        "frame_deadline_ms",
        "result_deadline_ms",
        "terminal_validator_budget_ms",
    ):
        require(
            is_exact_int(endpoints[field], 1) and endpoints[field] <= 300_000,
            f"{field} differs",
        )
    require(
        endpoints["result_deadline_ms"]
        >= endpoints["frame_deadline_ms"]
        + endpoints["terminal_validator_budget_ms"],
        "result deadline excludes terminal-validator budget",
    )

    _validate_runtime(value["loader_and_runtime_contract"], commissioned)
    _validate_scope(value["package_project_transaction_scope"], commissioned)
    _validate_systemd(value["systemd_query_contract"], commissioned)
    _validate_noatime(value["filesystem_noatime_contract"])
    _validate_bounds(value["resource_and_process_bounds"])
    _validate_result_schema(value["result_and_privacy_schema"])
    _validate_retirements(value["historical_retirement_roles"])

    require(
        isinstance(value["expected_host_and_fleet"], Mapping),
        "host/fleet contract differs",
    )
    if commissioned:
        require(
            not contains_uncommissioned(value),
            "commissioned config retains sentinel",
        )
        require(
            not EXECUTION_BUILD_DISABLED,
            "commissioning cannot override build hard-disable",
        )
    else:
        require(
            value["hard_disabled"] is True and contains_uncommissioned(value),
            "static config is not visibly disabled",
        )
    return value


def _validate_runtime(value: Any, commissioned: bool) -> None:
    require_exact_keys(
        value,
        {
            "config_pin",
            "executable",
            "faulthandler_disabled_before_protected_work",
            "late_import_gate",
            "python_argv",
            "source_pin",
        },
        "runtime contract",
    )
    validate_pin(value["config_pin"], "config pin", allow_sentinel=not commissioned)
    validate_pin(value["source_pin"], "source pin", allow_sentinel=not commissioned)
    require(value["late_import_gate"] is True, "late import gate differs")
    require(
        value["faulthandler_disabled_before_protected_work"] is True,
        "faulthandler disable contract differs",
    )
    require(
        isinstance(value["python_argv"], list)
        and value["python_argv"][:8]
        == ["/usr/bin/python3.12", "-B", "-I", "-S", "-X", "dev", "-W", "error"],
        "Python argv differs",
    )
    require(isinstance(value["executable"], Mapping), "runtime executable differs")


def _validate_scope(value: Any, commissioned: bool) -> None:
    require_exact_keys(
        value,
        {"credited_roots", "derived_absent_paths", "lock_paths"},
        "observation scope",
    )
    for field in ("credited_roots", "derived_absent_paths", "lock_paths"):
        paths = value[field]
        require(
            isinstance(paths, list)
            and len(paths) == len(set(paths))
            and paths == sorted(paths),
            f"{field} ordering differs",
        )
        for path in paths:
            require(
                isinstance(path, str)
                and PurePosixPath(path).is_absolute()
                and "\x00" not in path,
                f"{field} path differs",
            )
    require(bool(value["credited_roots"]), "credited root set is empty")
    if commissioned:
        require(not contains_uncommissioned(value), "scope retains sentinel")


def _validate_systemd(value: Any, commissioned: bool) -> None:
    require_exact_keys(
        value,
        {"allowed_error", "allowed_member", "bus_path", "unit_names", "wire_codec"},
        "systemd contract",
    )
    require(value["allowed_member"] == "GetUnit", "systemd member differs")
    require(
        value["allowed_error"] == "org.freedesktop.systemd1.NoSuchUnit",
        "systemd error differs",
    )
    require(value["bus_path"] == "/run/systemd/private", "systemd bus path differs")
    require(
        isinstance(value["unit_names"], list)
        and value["unit_names"] == sorted(set(value["unit_names"])),
        "unit name set differs",
    )
    if commissioned:
        require(
            value["wire_codec"] != UNCOMMISSIONED,
            "systemd wire codec remains unimplemented",
        )


def _validate_noatime(value: Any) -> None:
    require_exact_keys(
        value,
        {
            "mandatory",
            "openat2_resolve",
            "reject_path_enumeration",
            "symlink_disposition",
        },
        "no-atime contract",
    )
    require(value["mandatory"] is True, "O_NOATIME is not mandatory")
    require(value["reject_path_enumeration"] is True, "path enumeration allowed")
    require(
        value["openat2_resolve"]
        == ["RESOLVE_BENEATH", "RESOLVE_NO_MAGICLINKS", "RESOLVE_NO_XDEV"],
        "openat2 resolve set differs",
    )
    require(
        value["symlink_disposition"]
        == "METADATA_ONLY_TARGET_PREBOUNDARY_NOT_CREDITED",
        "symlink disposition differs",
    )


def _validate_bounds(value: Any) -> None:
    require_exact_keys(
        value,
        {
            "max_file_bytes",
            "max_json_bytes",
            "max_tree_bytes",
            "max_tree_entries",
            "one_task_only",
            "pseudo_file_role_caps",
        },
        "resource bounds",
    )
    for field in set(value) - {"one_task_only", "pseudo_file_role_caps"}:
        require(is_exact_int(value[field], 1), f"{field} differs")
    require(value["one_task_only"] is True, "task bound differs")
    from .snapshots import PSEUDO_FILE_CAPS

    require(
        value["pseudo_file_role_caps"] == PSEUDO_FILE_CAPS,
        "pseudo-file role/cap set differs",
    )


def _validate_result_schema(value: Any) -> None:
    require_exact_keys(
        value,
        {"privacy_schema", "result_schema"},
        "result/privacy schema",
    )
    require(
        value["result_schema"] == "llp0152-console-result-v1",
        "result schema differs",
    )
    require(
        value["privacy_schema"] == "llp0152-console-result-privacy-v1",
        "privacy schema differs",
    )


def _validate_retirements(value: Any) -> None:
    require_exact_keys(value, {"a3", "a5", "retired_candidate"}, "retirements")
    require(value["a3"] == "RETIRED_BEFORE_EXECUTION", "A3 role differs")
    require(
        value["a5"] == "RETIRED_UNTRUSTED_DIAGNOSTIC_ONLY",
        "A5 role differs",
    )
    require(
        value["retired_candidate"] == "SOURCE_ORACLE_ONLY_NEVER_EXECUTE",
        "retired candidate role differs",
    )


def static_run_config() -> dict[str, Any]:
    """Return the only config shape supplied by this uncommissioned tranche."""

    endpoint = lambda channel, suffix, port: {
        "address": f"{UNCOMMISSIONED}_{suffix}",
        "bearer": f"{UNCOMMISSIONED}_BEARER_{suffix}",
        "byte_cap": 1_048_576,
        "nonce": f"{UNCOMMISSIONED}_NONCE_{suffix}",
        "port": port,
        "subprofile": CHANNEL_SUBPROFILES[channel],
    }
    pin = {"sha256": UNCOMMISSIONED, "size": 1}
    return {
        "channel_endpoints_and_deadlines": {
            "channels": {
                "control": endpoint("control", "CONTROL", 61_002),
                "result": endpoint("result", "RESULT", 61_003),
                "source": endpoint("source", "SOURCE", 61_001),
            },
            "connect_deadline_ms": 60_000,
            "frame_deadline_ms": 60_000,
            "result_deadline_ms": 180_000,
            "terminal_validator_budget_ms": 120_000,
        },
        "claim_limit": CLAIM_LIMIT,
        "expected_host_and_fleet": {
            "fleet_record": UNCOMMISSIONED,
            "hostname": "expo-build-1000",
            "machine_id": UNCOMMISSIONED,
        },
        "filesystem_noatime_contract": {
            "mandatory": True,
            "openat2_resolve": [
                "RESOLVE_BENEATH",
                "RESOLVE_NO_MAGICLINKS",
                "RESOLVE_NO_XDEV",
            ],
            "reject_path_enumeration": True,
            "symlink_disposition": "METADATA_ONLY_TARGET_PREBOUNDARY_NOT_CREDITED",
        },
        "hard_disabled": True,
        "historical_retirement_roles": {
            "a3": "RETIRED_BEFORE_EXECUTION",
            "a5": "RETIRED_UNTRUSTED_DIAGNOSTIC_ONLY",
            "retired_candidate": "SOURCE_ORACLE_ONLY_NEVER_EXECUTE",
        },
        "loader_and_runtime_contract": {
            "config_pin": dict(pin),
            "executable": {"path": "/usr/bin/python3.12", "sha256": UNCOMMISSIONED},
            "faulthandler_disabled_before_protected_work": True,
            "late_import_gate": True,
            "python_argv": [
                "/usr/bin/python3.12",
                "-B",
                "-I",
                "-S",
                "-X",
                "dev",
                "-W",
                "error",
            ],
            "source_pin": dict(pin),
        },
        "package_project_transaction_scope": {
            "credited_roots": [f"/{UNCOMMISSIONED}/CREDITED_ROOT"],
            "derived_absent_paths": [f"/{UNCOMMISSIONED}/DERIVED_ABSENT"],
            "lock_paths": [f"/{UNCOMMISSIONED}/LOCK"],
        },
        "profile": PROFILE,
        "provenance": {
            "expose_commit": UNCOMMISSIONED,
            "framework": dict(FRAMEWORK_PIN),
            "loader_template": dict(pin),
            "verifier_source": dict(pin),
        },
        "resource_and_process_bounds": {
            "max_file_bytes": 16 * 1024 * 1024,
            "max_json_bytes": 16 * 1024 * 1024,
            "max_tree_bytes": 512 * 1024 * 1024,
            "max_tree_entries": 250_000,
            "one_task_only": True,
            "pseudo_file_role_caps": __import__(
                "console_direct.snapshots",
                fromlist=["PSEUDO_FILE_CAPS"],
            ).PSEUDO_FILE_CAPS,
        },
        "result_and_privacy_schema": {
            "privacy_schema": "llp0152-console-result-privacy-v1",
            "result_schema": "llp0152-console-result-v1",
        },
        "schema": "llp0152-run-config-v1",
        "systemd_query_contract": {
            "allowed_error": "org.freedesktop.systemd1.NoSuchUnit",
            "allowed_member": "GetUnit",
            "bus_path": "/run/systemd/private",
            "unit_names": [f"{UNCOMMISSIONED}.service"],
            "wire_codec": UNCOMMISSIONED,
        },
        "transport_unit": TRANSPORT_UNIT,
    }
