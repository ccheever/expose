#!/usr/bin/python3.12 -BIS
"""Terminal evidence consumer for the LLP 0151 R4 selection recovery.

This module never creates evidence and never exposes a finalization mode.  It
validates a sealed dirty/repaired preflight, delegates the exhaustive repair
evidence replay to the exact frozen controller, and independently re-attests
that the repaired live host remains under the original quarantine.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import types
from typing import Any, Mapping, Sequence


PROFILE = "ubuntu-exact-r4-selection-recovery-v1"
RESTORE_PARENT = Path("/var/lib/expose-llp0151-r4-restore")
CONTROLLER_SIZE = 223_478
CONTROLLER_SHA256 = (
    "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d"
)
DIRTY_QUERY_SHA256 = (
    "28a00a026dfaab78ba2468becc45708571e80851a9588d72660fe84f481a5cd3"
)
REPAIRED_QUERY_SHA256 = (
    "7861f596b503c8e2570aa8573f4b7efdf93332ae84de4d0b4097229a64356e21"
)
DIRTY_STATUS_SHA256 = (
    "2bb399f0c01cfcfe41449b7a5c54a260d5bb0a06d873b5fa2e5680f64c4bd708"
)
ORIGINAL_STATUS_OLD_SHA256 = (
    "066f6e8c30fa69753de106c029e329fd025a60f0c3da2fad3d7089ccdd2eea72"
)
REPAIRED_STATUS_SHA256 = (
    "ef9124ceffe54fd99ee078a7d0a7f134495468f1bb211a569eaf528a6589fe82"
)
EXTENDED_STATES_SHA256 = (
    "4ff822e7c7f280d27cfbbe577a849cab7338701295196396822ca694575d333c"
)
PATH_SNAPSHOT_SHA256 = (
    "bce7f2ea013a164eaa979bd52f4103acd5bfeabd45b107bf200699a43bcaf69f"
)
POLICY_HOLD = Path("/usr/sbin/.expose-llp0151-r4-policy-rc.d-held")
CONTROLLER_PATH = RESTORE_PARENT / (
    f"llp0151-r4-selection-recovery-{CONTROLLER_SHA256}.py"
)
MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_JSON_BYTES = 64 * 1024 * 1024
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ValidationError(RuntimeError):
    """Terminal evidence or live quarantine differs."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        + b"\n"
    )


def exact_json_equal(left: Any, right: Any) -> bool:
    """Compare JSON values without Python bool/int/float coercion."""
    try:
        return canonical_bytes(left) == canonical_bytes(right)
    except (TypeError, ValueError):
        return False


def stable_identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_nlink,
        metadata.st_rdev,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def read_regular(
    path: Path,
    *,
    maximum: int,
    uid: int | None = None,
    gid: int | None = None,
    mode: int | None = None,
    nlink: int | None = 1,
) -> tuple[bytes, os.stat_result]:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode) and before.st_size <= maximum,
            f"{path}: regular identity differs",
        )
        chunks: list[bytes] = []
        remaining = maximum + 1
        while remaining:
            block = os.read(descriptor, min(1024 * 1024, remaining))
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        raw = b"".join(chunks)
        after = os.fstat(descriptor)
        require(
            len(raw) == before.st_size
            and stable_identity(before) == stable_identity(after)
            and os.listxattr(descriptor) == [],
            f"{path}: unstable or attributed evidence",
        )
    finally:
        os.close(descriptor)
    locator = os.stat(path, follow_symlinks=False)
    require(
        stable_identity(locator) == stable_identity(after),
        f"{path}: locator changed",
    )
    if uid is not None:
        require(after.st_uid == uid, f"{path}: owner differs")
    if gid is not None:
        require(after.st_gid == gid, f"{path}: group differs")
    if mode is not None:
        require(
            stat.S_IMODE(after.st_mode) == mode,
            f"{path}: mode differs",
        )
    if nlink is not None:
        require(after.st_nlink == nlink, f"{path}: link count differs")
    return raw, after


def parse_canonical_json(raw: bytes, label: str) -> Any:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"{label}: JSON differs") from exc
    require(canonical_bytes(value) == raw, f"{label}: JSON is not canonical")
    return value


def load_controller(path: Path) -> types.ModuleType:
    require(
        path.is_absolute()
        and path.parent == RESTORE_PARENT
        and path.name
        == f"llp0151-r4-selection-recovery-{CONTROLLER_SHA256}.py",
        "controller locator differs",
    )
    raw, metadata = read_regular(
        path,
        maximum=CONTROLLER_SIZE,
        uid=0,
        gid=0,
        mode=0o755,
    )
    require(
        len(raw) == CONTROLLER_SIZE
        and sha256_bytes(raw) == CONTROLLER_SHA256,
        "controller exact bytes differ",
    )
    require(metadata.st_nlink == 1, "controller link count differs")
    specification = importlib.util.spec_from_file_location(
        "llp0151_r4_selection_recovery_terminal",
        path,
    )
    require(
        specification is not None and specification.loader is not None,
        "controller import specification differs",
    )
    module = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = module
    specification.loader.exec_module(module)
    return module


def validate_manifest(root: Path) -> tuple[dict[str, bytes], dict[str, Any]]:
    metadata = root.stat(follow_symlinks=False)
    require(
        root.is_absolute()
        and stat.S_ISDIR(metadata.st_mode)
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o700
        and metadata.st_nlink >= 2
        and os.listxattr(root) == [],
        "evidence root differs",
    )
    manifest_raw, _ = read_regular(
        root / "evidence-manifest.v1.json",
        maximum=MAX_JSON_BYTES,
        uid=0,
        gid=0,
        mode=0o600,
    )
    manifest = parse_canonical_json(manifest_raw, "evidence manifest")
    require(
        isinstance(manifest, dict)
        and set(manifest) == {"files", "root", "status"}
        and manifest.get("root") == str(root)
        and manifest.get("status") == "SEALED"
        and isinstance(manifest.get("files"), list),
        "evidence manifest framing differs",
    )
    names = [record.get("name") for record in manifest["files"]]
    require(
        len(names) == len(set(names))
        and names == sorted(names)
        and set(os.listdir(root))
        == set(names) | {"evidence-manifest.v1.json"},
        "evidence namespace differs",
    )
    payloads: dict[str, bytes] = {}
    for record in manifest["files"]:
        require(
            isinstance(record, dict)
            and set(record) == {"name", "sha256", "size"}
            and isinstance(record["name"], str)
            and isinstance(record["sha256"], str)
            and SHA256_RE.fullmatch(record["sha256"]) is not None
            and type(record["size"]) is int
            and 0 <= record["size"] <= MAX_FILE_BYTES,
            "evidence manifest record differs",
        )
        raw, _ = read_regular(
            root / record["name"],
            maximum=(
                MAX_JSON_BYTES
                if record["name"].endswith(".json")
                else MAX_FILE_BYTES
            ),
            uid=0,
            gid=0,
            mode=0o600,
        )
        require(
            len(raw) == record["size"]
            and sha256_bytes(raw) == record["sha256"],
            f"{record['name']}: manifested bytes differ",
        )
        payloads[record["name"]] = raw
    return payloads, {
        "file_count": len(payloads) + 1,
        "manifest_sha256": sha256_bytes(manifest_raw),
        "root": str(root),
    }


def evidence_json(payloads: Mapping[str, bytes], name: str) -> Any:
    require(name in payloads, f"{name}: evidence is absent")
    return parse_canonical_json(payloads[name], name)


def validate_preflight_command_graph(
    controller: types.ModuleType,
    payloads: Mapping[str, bytes],
    *,
    names: Sequence[str],
) -> dict[str, Any]:
    expected = controller._repair_gate_command_sequence("initial", names)
    graph = evidence_json(payloads, "command-graph.v1.json")
    require(
        isinstance(graph, dict)
        and set(graph) == {"commands", "count"}
        and type(graph.get("count")) is int
        and graph.get("count") == len(expected) == 12
        and isinstance(graph.get("commands"), list)
        and len(graph["commands"]) == len(expected),
        "preflight command graph shape differs",
    )
    labels = [label for label, _ in expected]
    require(
        len(labels) == len(set(labels))
        and {
            name
            for name in payloads
            if name.endswith(".result.v1.json")
        }
        == {f"{label}.result.v1.json" for label in labels},
        "preflight command-result authority differs",
    )
    for observed, (label, argv) in zip(graph["commands"], expected):
        require(
            isinstance(observed, dict)
            and set(observed)
            == {
                "argv",
                "label",
                "returncode",
                "stderr_sha256",
                "stdout_sha256",
            }
            and observed.get("argv") == list(argv)
            and observed.get("label") == label
            and type(observed.get("returncode")) is int
            and observed.get("returncode") == 0
            and observed.get("stderr_sha256") == sha256_bytes(b""),
            f"preflight command record differs: {label}",
        )
        result_name = f"{label}.result.v1.json"
        stdout_name = f"{label}.stdout.bin"
        stderr_name = f"{label}.stderr.bin"
        require(
            all(name in payloads for name in (result_name, stdout_name, stderr_name))
            and exact_json_equal(
                evidence_json(payloads, result_name),
                observed,
            )
            and sha256_bytes(payloads[stdout_name])
            == observed["stdout_sha256"]
            and sha256_bytes(payloads[stderr_name])
            == observed["stderr_sha256"]
            and payloads[stderr_name] == b"",
            f"preflight command artifact join differs: {label}",
        )
    for index, unit in enumerate(controller.PACKAGE_UNITS):
        observed = controller.parse_systemd_show(
            payloads[f"service-initial-{index:02d}.stdout.bin"]
        )
        require(
            observed == controller.QUARANTINE_SERVICE_STATES[unit],
            f"preflight service state differs: {unit}",
        )
    controller.parse_failure_unit_show(
        payloads["failure-unit-initial.stdout.bin"]
    )
    for family in ("dpkg-audit", "dpkg-verify"):
        require(
            payloads[f"{family}-initial.stdout.bin"] == b"",
            f"preflight {family} stdout differs",
        )
    return graph


def validate_preflight(
    root: Path,
    *,
    expected_state: str,
) -> dict[str, Any]:
    require(expected_state in {"dirty", "repaired"}, "preflight state differs")
    controller_module = load_controller(CONTROLLER_PATH)
    payloads, manifest = validate_manifest(root)
    require(
        "failure.v1.json" not in payloads
        and not any("finalize" in name for name in payloads)
        and "dpkg-set-selections.result.v1.json" not in payloads,
        "preflight contains a mutation/finalization artifact",
    )
    completion = evidence_json(payloads, "preflight-complete.v1.json")
    require(
        exact_json_equal(
            completion,
            {
                "failure_root": (
                    "/var/lib/expose-llp0151-r4-restore/"
                    "20260728T042418Z-c1eaa35d16d0688e-execute"
                ),
                "mode": "preflight",
                "mutation_performed": False,
                "state": expected_state,
                "status": "PASS",
            },
        ),
        "preflight completion differs",
    )
    started = evidence_json(payloads, "started.v1.json")
    require(
        exact_json_equal(
            started,
            {
                "failure_root": str(controller_module.FAILURE_ROOT),
                "mode": "preflight",
                "status": "STARTED",
            },
        ),
        "preflight start record differs",
    )
    controller = evidence_json(payloads, "controller.v1.json")
    controller_identity = controller_module.verify_controller_self(
        CONTROLLER_PATH,
        CONTROLLER_SHA256,
    )
    require(
        isinstance(controller, dict)
        and set(controller)
        == {
            "argv",
            "controller",
            "evidence_root",
            "failure_controller_sha256",
            "failure_launcher_sha256",
            "failure_root",
            "interpreter",
            "mode",
        }
        and controller.get("argv")
        == [
            str(CONTROLLER_PATH),
            "--mode",
            "preflight",
            "--evidence-root",
            str(root),
            "--expected-controller-sha256",
            CONTROLLER_SHA256,
        ]
        and controller.get("mode") == "preflight"
        and controller.get("evidence_root") == str(root)
        and controller.get("failure_root")
        == str(controller_module.FAILURE_ROOT)
        and controller.get("failure_controller_sha256")
        == controller_module.FAILURE_CONTROLLER_SHA256
        and controller.get("failure_launcher_sha256")
        == controller_module.FAILURE_LAUNCHER_SHA256
        and isinstance(controller.get("controller"), dict)
        and exact_json_equal(
            controller["controller"],
            controller_identity,
        ),
        "preflight controller provenance differs",
    )
    controller_module._validate_python_runtime_record(
        controller["interpreter"]
    )
    runtime_record = evidence_json(payloads, "runtime.v1.json")
    runtime = controller_module.Runtime.open()
    try:
        expected_executables = {
            str(executable.path): executable.identity
            for executable in (
                runtime.apt_mark,
                runtime.dpkg,
                runtime.dpkg_query,
                runtime.systemctl,
            )
        }
    finally:
        runtime.close()
    require(
        exact_json_equal(
            runtime_record,
            {"executables": expected_executables, "status": "PASS"},
        ),
        "preflight runtime authority differs",
    )

    provenance = controller_module.verify_failure_provenance()
    provenance_record = evidence_json(
        payloads,
        "failure-provenance.v1.json",
    )
    require(
        exact_json_equal(
            provenance_record,
            {
                key: value
                for key, value in provenance.items()
                if key != "deinstall"
            },
        ),
        "preflight failure provenance differs",
    )
    gate = evidence_json(payloads, "gate-initial.v1.json")
    gate_keys = {
        "apt_auto_sha256",
        "apt_manual_sha256",
        "extended_states_sha256",
        "inverse_selection_sha256",
        "lock_authority",
        "package_count",
        "package_names_sha256",
        "package_processes",
        "path_count",
        "path_snapshot_sha256",
        "query_sha256",
        "state",
        "status_old_sha256",
        "status_sha256",
        "trigger_query_sha256",
    }
    query = payloads["dpkg-query-initial.stdout.bin"]
    trigger = payloads["dpkg-trigger-query-initial.stdout.bin"]
    apt_auto = payloads["apt-mark-auto-initial.stdout.bin"]
    apt_manual = payloads["apt-mark-manual-initial.stdout.bin"]
    status = payloads["status-initial.bin"]
    status_old = payloads["status-old-initial.bin"]
    inverse = payloads["inverse-selections-initial.bin"]
    extended = payloads["extended-states-initial.bin"]
    expected_query_sha = (
        controller_module.CURRENT_QUERY_SHA256
        if expected_state == "dirty"
        else controller_module.TARGET_QUERY_SHA256
    )
    expected_status_size = (
        controller_module.CURRENT_STATUS_SIZE
        if expected_state == "dirty"
        else controller_module.REPAIRED_STATUS_SIZE
    )
    expected_status_sha = (
        controller_module.CURRENT_STATUS_SHA256
        if expected_state == "dirty"
        else controller_module.REPAIRED_STATUS_SHA256
    )
    expected_old_size = (
        controller_module.ORIGINAL_STATUS_OLD_SIZE
        if expected_state == "dirty"
        else controller_module.CURRENT_STATUS_SIZE
    )
    expected_old_sha = (
        controller_module.ORIGINAL_STATUS_OLD_SHA256
        if expected_state == "dirty"
        else controller_module.CURRENT_STATUS_SHA256
    )
    require(
        controller_module.classify_dpkg_state(query, status, status_old)
        == expected_state,
        "preflight raw dpkg state differs",
    )
    contract = controller_module.derive_selection_contract(
        provenance["deinstall"],
        query,
        state=expected_state,
    )
    controller_module.validate_trigger_query(trigger, query_raw=query)
    controller_module.parse_mark_output(
        apt_auto,
        expected_count=controller_module.EXPECTED_AUTOMATIC_COUNT,
    )
    controller_module.parse_mark_output(
        apt_manual,
        expected_count=controller_module.EXPECTED_MANUAL_COUNT,
    )
    lock_authority = controller_module.probe_locks()
    require(
        isinstance(gate, dict)
        and set(gate) == gate_keys
        and gate.get("state") == expected_state
        and type(gate.get("package_count")) is int
        and gate.get("package_count") == 159
        and gate.get("package_names_sha256")
        == controller_module.PACKAGE_NAMES_SHA256
        and gate.get("package_processes") == []
        and exact_json_equal(gate.get("lock_authority"), lock_authority)
        and type(gate.get("path_count")) is int
        and gate.get("path_count") == 17_354
        and gate.get("path_snapshot_sha256") == PATH_SNAPSHOT_SHA256
        and gate.get("query_sha256") == sha256_bytes(query)
        and gate.get("query_sha256") == expected_query_sha
        and gate.get("trigger_query_sha256") == sha256_bytes(trigger)
        and gate.get("apt_auto_sha256") == sha256_bytes(apt_auto)
        and gate.get("apt_auto_sha256")
        == controller_module.FAILURE_APT_AUTO_SHA256
        and len(apt_auto) == controller_module.FAILURE_APT_AUTO_SIZE
        and gate.get("apt_manual_sha256") == sha256_bytes(apt_manual)
        and gate.get("apt_manual_sha256")
        == controller_module.FAILURE_APT_MANUAL_SHA256
        and len(apt_manual) == controller_module.FAILURE_APT_MANUAL_SIZE
        and gate.get("extended_states_sha256") == sha256_bytes(extended)
        and gate.get("extended_states_sha256")
        == controller_module.EXTENDED_STATES_SHA256
        and len(extended) == controller_module.EXTENDED_STATES_SIZE
        and gate.get("inverse_selection_sha256") == sha256_bytes(inverse)
        and inverse == contract.inverse
        and len(inverse) == controller_module.INVERSE_SELECTION_SIZE
        and gate.get("status_sha256") == sha256_bytes(status)
        and gate.get("status_sha256") == expected_status_sha
        and len(status) == expected_status_size
        and gate.get("status_old_sha256") == sha256_bytes(status_old)
        and gate.get("status_old_sha256") == expected_old_sha
        and len(status_old) == expected_old_size,
        "preflight live gate differs",
    )
    controller_module._authority_by_path(gate["lock_authority"])
    presenter = evidence_json(payloads, "presenter-path-initial.v1.json")
    require(
        isinstance(presenter, dict)
        and set(presenter)
        == {"claim_scope", "path_count", "records", "snapshot_sha256"}
        and presenter.get("claim_scope")
        == (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        )
        and type(presenter.get("path_count")) is int
        and presenter.get("path_count") == 17_354
        and isinstance(presenter.get("records"), list)
        and len(presenter["records"]) == 17_354
        and presenter.get("snapshot_sha256")
        == sha256_bytes(canonical_bytes(presenter["records"]))
        and presenter.get("snapshot_sha256") == PATH_SNAPSHOT_SHA256
        and gate.get("path_snapshot_sha256")
        == presenter.get("snapshot_sha256"),
        "preflight presenter snapshot differs",
    )
    live_presenter = controller_module.capture_presenter_snapshot(
        controller_module.load_presenter_paths()
    )
    require(
        exact_json_equal(live_presenter, presenter),
        "preflight presenter live re-attestation differs",
    )
    admin = evidence_json(payloads, "dpkg-admin-initial.v1.json")
    require(
        exact_json_equal(admin, controller_module.capture_admin_tree()),
        "preflight dpkg admin-tree join differs",
    )
    validate_preflight_command_graph(
        controller_module,
        payloads,
        names=contract.names,
    )
    expected_names = {
        "command-graph.v1.json",
        "controller.v1.json",
        "dpkg-admin-initial.v1.json",
        "extended-states-initial.bin",
        "failure-provenance.v1.json",
        "gate-initial.v1.json",
        "inverse-selections-initial.bin",
        "preflight-complete.v1.json",
        "presenter-path-initial.v1.json",
        "runtime.v1.json",
        "started.v1.json",
        "status-initial.bin",
        "status-old-initial.bin",
    }
    for label, _ in controller_module._repair_gate_command_sequence(
        "initial",
        contract.names,
    ):
        expected_names.update(
            {
                f"{label}.result.v1.json",
                f"{label}.stderr.bin",
                f"{label}.stdout.bin",
            }
        )
    require(
        set(payloads) == expected_names,
        "preflight manifested artifact set differs",
    )
    return {
        **manifest,
        "completion_sha256": sha256_bytes(
            payloads["preflight-complete.v1.json"]
        ),
        "gate_sha256": sha256_bytes(payloads["gate-initial.v1.json"]),
        "state": expected_state,
        "status": "PASS",
    }


def validate_live_quarantine(
    controller: types.ModuleType,
    *,
    expected_admin_sha256: str,
) -> dict[str, Any]:
    require(not os.path.lexists(POLICY_HOLD), "policy hold path exists")
    provenance = controller.verify_failure_provenance()
    policy = controller.verify_exact_policy()
    runtime = controller.Runtime.open()
    try:
        services = controller.verify_quarantine_services(
            runtime.systemctl,
            None,
            phase="terminal-validator",
        )
        first = controller.process_snapshot()
        second = controller.process_snapshot()
        controller.probe_locks()
        query_result = controller.run_pinned(
            runtime.dpkg_query,
            controller.QUERY_ARGV,
            environment=controller.BASE_ENVIRONMENT,
        )
        controller.require_clean_command(
            query_result,
            label="terminal dpkg query",
            empty_stdout=False,
        )
    finally:
        runtime.close()
    status_raw, status_old_raw = controller.read_status_pair()
    state = controller.classify_dpkg_state(
        query_result.stdout,
        status_raw,
        status_old_raw,
    )
    tree = controller.capture_admin_tree()
    require(
        state == "repaired"
        and first == []
        and second == []
        and services == controller.QUARANTINE_SERVICE_STATES
        and tree.get("sha256") == expected_admin_sha256,
        "terminal repaired quarantine differs",
    )
    snapshot = controller.capture_presenter_snapshot(
        controller.load_presenter_paths()
    )
    require(
        type(snapshot.get("path_count")) is int
        and snapshot.get("path_count") == 17_354
        and snapshot.get("snapshot_sha256") == PATH_SNAPSHOT_SHA256,
        "terminal presenter path snapshot differs",
    )
    return {
        "admin_sha256": tree["sha256"],
        # @ref LLP 0151#routine-successor-transaction-binding — The admitted
        # deinstall bytes were replayed above; export only their exact evidence
        # digest family so the canonical terminal record remains JSON.
        "failure_provenance": {
            key: value for key, value in provenance.items() if key != "deinstall"
        },
        "path_snapshot_sha256": snapshot["snapshot_sha256"],
        "policy": policy,
        "service_states": services,
        "state": state,
        "status": "PASS",
    }


def validate_postrepair(
    controller_path: Path,
    repair_root: Path,
    postflight_root: Path,
) -> dict[str, Any]:
    controller = load_controller(controller_path)
    repair = controller.validate_repair_evidence(
        repair_root,
        expected_controller_sha256=CONTROLLER_SHA256,
    )
    repair_payloads, repair_manifest = validate_manifest(repair_root)
    require(
        not any("finalize" in name for name in repair_payloads)
        and "failure.v1.json" not in repair_payloads,
        "repair evidence contains failure/finalization",
    )
    completion = evidence_json(repair_payloads, "repair-complete.v1.json")
    require(
        completion.get("status") == "PASS"
        and completion.get("mode") == "repair"
        and completion.get("mutation_performed") is True
        and completion.get("idempotent") is False
        and completion.get("finalize_eligible") is True
        and completion.get("quarantine_retained") is True,
        "repair terminal completion differs",
    )
    postflight = validate_preflight(
        postflight_root,
        expected_state="repaired",
    )
    live = validate_live_quarantine(
        controller,
        expected_admin_sha256=repair["admin_after_sha256"],
    )
    return {
        "controller_sha256": CONTROLLER_SHA256,
        "live": live,
        "postflight": postflight,
        "profile": PROFILE,
        "repair": repair,
        "repair_manifest": repair_manifest,
        "status": "PASS",
    }


def parser() -> argparse.ArgumentParser:
    output = argparse.ArgumentParser(description=__doc__)
    output.add_argument("--controller", type=Path, required=True)
    output.add_argument("--repair-root", type=Path, required=True)
    output.add_argument("--postflight-root", type=Path, required=True)
    return output


def main(argv: Sequence[str] | None = None) -> int:
    options = parser().parse_args(argv)
    print(
        canonical_bytes(
            validate_postrepair(
                options.controller,
                options.repair_root,
                options.postflight_root,
            )
        ).decode("utf-8"),
        end="",
    )
    return 0


# @ref LLP 0151#routine-successor-transaction-binding — Consume the exact
# profile evidence and re-attest its deliberately narrow terminal claim.
# @ref LLP 0151#human-stop-boundary — This consumer exposes no finalize path.
if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValidationError as exc:
        raise SystemExit(f"selection-recovery evidence rejected: {exc}")
