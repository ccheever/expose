#!/usr/bin/env python3
"""Host/static fixtures for llp0151-r4-selection-recovery.py.

The default suite is self-contained and never opens the live dpkg database.
On an Ubuntu host, ``--copied-admindir`` plus ``--deinstall-selection`` and
``--dpkg`` additionally rehearses the exact production bytes in a second
temporary copy of an already-copied admindir.
"""

from __future__ import annotations

import argparse
import copy
import contextlib
import errno
import hashlib
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import types
import unittest
from unittest import mock
import sys
from typing import Any, Callable, Iterator, Mapping, Sequence


CONTROLLER = Path(__file__).resolve(strict=True).with_name(
    "llp0151-r4-selection-recovery.py"
)
FIXTURE_UMASK = 0o077


def load_controller() -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(
        "llp0151_r4_selection_recovery",
        CONTROLLER,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("controller import spec unavailable")
    module = importlib.util.module_from_spec(spec)
    # Dataclasses consult sys.modules while decorating the imported module.
    import sys

    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


R = load_controller()


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def synthetic_trigger_query(query: bytes) -> bytes:
    rows, _ = R.parse_query(query)
    return b"".join(
        (
            f"{row['binary_package']}\t{row['status']}\t\t\n"
        ).encode("utf-8")
        for row in rows
    )


def synthetic_systemd_show(values: Mapping[str, str]) -> bytes:
    return b"".join(
        f"{key}={values[key]}\n".encode("utf-8")
        for key in sorted(values)
    )


@contextlib.contextmanager
def patched_constants(values: Mapping[str, Any]) -> Iterator[None]:
    previous = {name: getattr(R, name) for name in values}
    try:
        for name, value in values.items():
            setattr(R, name, value)
        yield
    finally:
        for name, value in previous.items():
            setattr(R, name, value)


def synthetic_contract() -> dict[str, Any]:
    selected = tuple(f"p{index:03d}:amd64" for index in range(159))
    deinstall = b"".join(
        value.encode("ascii") + b" deinstall\n" for value in selected
    )
    inverse = b"".join(
        value.encode("ascii") + b" install\n" for value in selected
    )
    rows: list[dict[str, str]] = []
    for index in range(815):
        package = f"base{index:03d}"
        rows.append(
            {
                "architecture": "amd64",
                "binary_package": package,
                "identity": f"{package}:amd64",
                "package": package,
                "status": "ii ",
                "version": "1.0",
            }
        )
    for identity in selected:
        package = identity.rsplit(":", 1)[0]
        rows.append(
            {
                "architecture": "amd64",
                "binary_package": package,
                "identity": identity,
                "package": package,
                "status": "ri ",
                "version": "2.0",
            }
        )
    for index in range(16):
        package = f"rcpkg{index:02d}"
        rows.append(
            {
                "architecture": "amd64",
                "binary_package": package,
                "identity": f"{package}:amd64",
                "package": package,
                "status": "rc ",
                "version": "3.0",
            }
        )
    dirty_query = R.query_bytes(rows)
    target_rows = [
        {**row, "status": "ii "}
        if row["identity"] in set(selected)
        else dict(row)
        for row in rows
    ]
    target_query = R.query_bytes(target_rows)
    dirty_trigger = synthetic_trigger_query(dirty_query)
    target_trigger = synthetic_trigger_query(target_query)
    apt_auto = b"".join(
        f"auto{index:03d}\n".encode("ascii")
        for index in range(617)
    )
    apt_manual = b"".join(
        f"manual{index:03d}\n".encode("ascii")
        for index in range(357)
    )
    extended_states = b"fixture extended states\n"
    presenter_records = [{"exists": False, "path": "/fixture"}]
    presenter_sha256 = sha(R.canonical_bytes(presenter_records))
    names = tuple(sorted(value.rsplit(":", 1)[0] for value in selected))
    names_raw = ("\n".join(names) + "\n").encode("ascii")
    original_status = (
        b"Package: libpam0g\n"
        b"Status: install ok installed\n"
        b"Priority: optional\n"
        b"Architecture: amd64\n"
        b"Version: 1.5\n\n"
        b"Package: base000\n"
        b"Status: install ok installed\n"
        b"Priority: optional\n"
        b"Architecture: amd64\n"
        b"Version: 1.0\n"
    )
    repaired_status = original_status.replace(
        b"Package: libpam0g\n"
        b"Status: install ok installed\n"
        b"Priority: optional\n",
        b"Package: libpam0g\n"
        b"Status: install ok installed\n"
        b"Priority: required\n",
    )
    dirty_status = original_status.replace(
        b"Status: install ok installed",
        b"Status: deinstall ok installed",
    )
    constants = {
        "CURRENT_QUERY_SHA256": sha(dirty_query),
        "CURRENT_STATUS_SHA256": sha(dirty_status),
        "CURRENT_STATUS_SIZE": len(dirty_status),
        "DEINSTALL_SELECTION_SHA256": sha(deinstall),
        "DEINSTALL_SELECTION_SIZE": len(deinstall),
        "EXTENDED_STATES_SHA256": sha(extended_states),
        "EXTENDED_STATES_SIZE": len(extended_states),
        "FAILURE_APT_AUTO_SHA256": sha(apt_auto),
        "FAILURE_APT_AUTO_SIZE": len(apt_auto),
        "FAILURE_APT_MANUAL_SHA256": sha(apt_manual),
        "FAILURE_APT_MANUAL_SIZE": len(apt_manual),
        "INVERSE_SELECTION_SHA256": sha(inverse),
        "INVERSE_SELECTION_SIZE": len(inverse),
        "ORIGINAL_STATUS_OLD_SHA256": sha(original_status),
        "ORIGINAL_STATUS_OLD_SIZE": len(original_status),
        "PACKAGE_NAMES_SHA256": sha(names_raw),
        "PACKAGE_NAMES_SIZE": len(names_raw),
        "CURRENT_PATH_COUNT": len(presenter_records),
        "CURRENT_PATH_SNAPSHOT_SHA256": presenter_sha256,
        "REPAIRED_STATUS_SHA256": sha(repaired_status),
        "REPAIRED_STATUS_SIZE": len(repaired_status),
        "TARGET_QUERY_SHA256": sha(target_query),
    }
    return {
        "constants": constants,
        "apt_auto": apt_auto,
        "apt_manual": apt_manual,
        "deinstall": deinstall,
        "dirty_query": dirty_query,
        "dirty_status": dirty_status,
        "dirty_trigger": dirty_trigger,
        "extended_states": extended_states,
        "inverse": inverse,
        "names": names,
        "original_status": original_status,
        "presenter_records": presenter_records,
        "presenter_sha256": presenter_sha256,
        "repaired_status": repaired_status,
        "selected": selected,
        "target_query": target_query,
        "target_trigger": target_trigger,
    }


def synthetic_python_runtime_record() -> dict[str, Any]:
    expected = R.PINNED_EXECUTABLES[str(R.PYTHON_PATH)]
    return {
        "flags": {
            "ignore_environment": 1,
            "isolated": 1,
            "no_site": 1,
            "no_user_site": 1,
            "safe_path": True,
        },
        "identity": {
            "device": 66_308,
            "gid": 0,
            "inode": 52_168_518,
            "mode": 0o755,
            "nlink": 1,
            "path": str(R.PYTHON_PATH),
            "sha256": expected["sha256"],
            "size": expected["size"],
            "uid": 0,
            "xattrs": [],
        },
        "proc_self_exe": str(R.PYTHON_PATH),
        "status": "PASS",
        "sys_executable": str(R.PYTHON_PATH),
    }


def synthetic_repair_transaction(
    data: Mapping[str, Any],
) -> dict[str, Any]:
    names = tuple(data["names"])
    root = Path(
        "/var/lib/expose-llp0151-r4-restore/"
        "20260727T000000Z-fixture-repair"
    )
    controller_sha256 = "a" * 64
    controller_path = (
        "/var/lib/expose-llp0151-r4-restore/"
        "llp0151-r4-selection-recovery-"
        f"{controller_sha256}.py"
    )
    controller_record = {
        "argv": [
            controller_path,
            "--mode",
            "repair",
            "--evidence-root",
            str(root),
            "--expected-controller-sha256",
            controller_sha256,
        ],
        "controller": {
            "device": 66_308,
            "gid": 0,
            "inode": 90_001,
            "mode": 0o755,
            "mtime_ns": 1_784_349_643_175_488_314,
            "nlink": 1,
            "path": controller_path,
            "sha256": controller_sha256,
            "size": 150_000,
            "uid": 0,
            "xattrs": [],
        },
        "evidence_root": str(root),
        "failure_controller_sha256": R.FAILURE_CONTROLLER_SHA256,
        "failure_launcher_sha256": R.FAILURE_LAUNCHER_SHA256,
        "failure_root": str(R.FAILURE_ROOT),
        "interpreter": synthetic_python_runtime_record(),
        "mode": "repair",
    }
    lock_authority: list[dict[str, Any]] = []
    for index, path in enumerate(R.LOCK_PATHS):
        lock_authority.append(
            {
                "device": 2_049,
                "gid": 0,
                "inode": 80_000 + index,
                "mode": 0o640,
                "nlink": 1,
                "path": str(path),
                "rdev": 0,
                "size": 0,
                "uid": 0,
                "xattrs": [],
            }
        )
    frontend_identity = lock_authority[0]
    holder_pid = 4_242
    owner = {
        "access": "WRITE",
        "blocked": False,
        "device": frontend_identity["device"],
        "end": "EOF",
        "inode": frontend_identity["inode"],
        "lock_id": 17,
        "pid": holder_pid,
        "scope": "ADVISORY",
        "start": "0",
        "type": "POSIX",
    }
    lock_acquired = {
        "holder_pid": holder_pid,
        "identity": frontend_identity,
        "owner": owner,
        "posix_contender": "BLOCKED",
        "status": "PASS",
    }
    required_seals = R.MEMFD_REQUIRED_SEALS
    memfd_record = {
        "seals": required_seals,
        "selection": "same_sealed_fd",
        "sha256": R.INVERSE_SELECTION_SHA256,
        "size": R.INVERSE_SELECTION_SIZE,
        "status": "PASS",
    }
    mutation_armed = {
        "argv": list(R.MUTATION_ARGV),
        "failure_root": str(R.FAILURE_ROOT),
        "frontend_lock": {
            key: lock_acquired[key]
            for key in (
                "holder_pid",
                "identity",
                "owner",
                "posix_contender",
            )
        },
        "input": {
            key: memfd_record[key]
            for key in ("seals", "sha256", "size")
        },
        "status": "DURABLE_BEFORE_MUTATION",
    }
    expected_commands = R._expected_dirty_repair_commands(names)
    manifested_raw: dict[str, bytes] = {}
    command_records: list[dict[str, Any]] = []
    stdout_by_label: dict[str, bytes] = {}
    failure_state = {
        "ActiveState": "inactive",
        "ControlGroup": "",
        "Job": "",
        "LoadState": "not-found",
        "MainPID": "0",
        "SubState": "dead",
    }
    for phase in ("initial", "armed", "postrepair"):
        for index, unit in enumerate(R.PACKAGE_UNITS):
            stdout_by_label[
                f"service-{phase}-{index:02d}"
            ] = synthetic_systemd_show(
                R.QUARANTINE_SERVICE_STATES[unit]
            )
        stdout_by_label[
            f"failure-unit-{phase}"
        ] = synthetic_systemd_show(failure_state)
        repaired_phase = phase == "postrepair"
        stdout_by_label[f"dpkg-query-{phase}"] = (
            data["target_query"]
            if repaired_phase
            else data["dirty_query"]
        )
        stdout_by_label[f"dpkg-trigger-query-{phase}"] = (
            data["target_trigger"]
            if repaired_phase
            else data["dirty_trigger"]
        )
        stdout_by_label[f"apt-mark-auto-{phase}"] = data["apt_auto"]
        stdout_by_label[f"apt-mark-manual-{phase}"] = data["apt_manual"]
        stdout_by_label[f"dpkg-audit-{phase}"] = b""
        stdout_by_label[f"dpkg-verify-{phase}"] = b""
    for index, unit in enumerate(R.PACKAGE_UNITS):
        stdout_by_label[
            f"service-terminal-{index:02d}"
        ] = synthetic_systemd_show(
            R.QUARANTINE_SERVICE_STATES[unit]
        )
    stdout_by_label["dpkg-set-selections"] = b""
    for label, argv in expected_commands:
        stdout = stdout_by_label[label]
        stderr = b""
        result = {
            "argv": list(argv),
            "label": label,
            "returncode": 0,
            "stderr_sha256": sha(stderr),
            "stdout_sha256": sha(stdout),
        }
        command_records.append(result)
        manifested_raw[f"{label}.result.v1.json"] = R.canonical_bytes(
            result
        )
        manifested_raw[f"{label}.stdout.bin"] = stdout
        manifested_raw[f"{label}.stderr.bin"] = stderr
    command_graph = {
        "commands": command_records,
        "count": len(command_records),
    }
    mutation_result = next(
        value
        for value in command_records
        if value["label"] == "dpkg-set-selections"
    )
    verify = ("/usr/bin/dpkg", "--verify", *tuple(names))
    invocation_claim = {
        "argv": [
            list(value)
            for value in (
                R.AUDIT_ARGV,
                verify,
                R.AUDIT_ARGV,
                verify,
                R.MUTATION_ARGV,
                R.AUDIT_ARGV,
                verify,
            )
        ],
        "maintainer_scripts": "NOT_INVOKED",
        "package_configure": "NOT_INVOKED",
        "package_remove": "NOT_INVOKED",
        "profile": "dirty-repair",
        "triggers": "NOT_INVOKED",
    }
    lock_released = {
        "holder_exit_code": 0,
        "holder_pid": holder_pid,
        "identity": frontend_identity,
        "postrelease_locks": lock_authority,
        "status": "PASS",
    }
    presenter = {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": R.CURRENT_PATH_COUNT,
        "records": data["presenter_records"],
        "snapshot_sha256": data["presenter_sha256"],
    }
    for phase in ("initial", "armed", "postrepair"):
        repaired_phase = phase == "postrepair"
        query = (
            data["target_query"]
            if repaired_phase
            else data["dirty_query"]
        )
        trigger = (
            data["target_trigger"]
            if repaired_phase
            else data["dirty_trigger"]
        )
        status = (
            data["repaired_status"]
            if repaired_phase
            else data["dirty_status"]
        )
        status_old = (
            data["dirty_status"]
            if repaired_phase
            else data["original_status"]
        )
        gate = {
            "apt_auto_sha256": sha(data["apt_auto"]),
            "apt_manual_sha256": sha(data["apt_manual"]),
            "extended_states_sha256": sha(data["extended_states"]),
            "inverse_selection_sha256": sha(data["inverse"]),
            "lock_authority": lock_authority,
            "package_count": len(names),
            "package_names_sha256": R.PACKAGE_NAMES_SHA256,
            "package_processes": [],
            "path_count": R.CURRENT_PATH_COUNT,
            "path_snapshot_sha256": data["presenter_sha256"],
            "query_sha256": sha(query),
            "state": "repaired" if repaired_phase else "dirty",
            "status_old_sha256": sha(status_old),
            "status_sha256": sha(status),
            "trigger_query_sha256": sha(trigger),
        }
        for artifact, raw in (
            (f"gate-{phase}.v1.json", R.canonical_bytes(gate)),
            (
                f"presenter-path-{phase}.v1.json",
                R.canonical_bytes(presenter),
            ),
            (f"status-{phase}.bin", status),
            (f"status-old-{phase}.bin", status_old),
            (f"inverse-selections-{phase}.bin", data["inverse"]),
            (f"extended-states-{phase}.bin", data["extended_states"]),
        ):
            manifested_raw[artifact] = raw
    terminal = {
        "lock_owner": {
            key: lock_acquired[key]
            for key in (
                "holder_pid",
                "identity",
                "owner",
                "posix_contender",
            )
        },
        "policy": {
            "source": {
                "device": R.POLICY_SOURCE_DEVICE,
                "inode": R.POLICY_SOURCE_INODE,
                "path": str(R.POLICY_SOURCE),
            },
            "target": {
                "device": R.POLICY_TARGET_DEVICE,
                "inode": R.POLICY_TARGET_INODE,
                "path": str(R.POLICY_TARGET),
            },
        },
        "service_states": R.QUARANTINE_SERVICE_STATES,
        "status": "PASS_UNDER_FRONTEND_LOCK",
    }
    semantic_records = {
        "command-graph.v1.json": command_graph,
        "controller.v1.json": controller_record,
        "dpkg-invocation-claim.v1.json": invocation_claim,
        "frontend-lock-acquired.v1.json": lock_acquired,
        "frontend-lock-released.v1.json": lock_released,
        "mutation-armed.v1.json": mutation_armed,
        "selection-memfd.v1.json": memfd_record,
        "terminal-quarantine-under-lock.v1.json": terminal,
    }
    for artifact, value in semantic_records.items():
        manifested_raw[artifact] = R.canonical_bytes(value)
    return {
        "command_graph": command_graph,
        "controller_record": controller_record,
        "expected_controller_sha256": controller_sha256,
        "invocation_claim": invocation_claim,
        "lock_acquired": lock_acquired,
        "lock_authority": lock_authority,
        "lock_released": lock_released,
        "manifested_raw": manifested_raw,
        "memfd_record": memfd_record,
        "mutation_armed": mutation_armed,
        "mutation_result": mutation_result,
        "names": tuple(names),
        "root": root,
        "terminal_record": terminal,
    }


def remanifest_transaction_record(
    bundle: dict[str, Any],
    *,
    key: str,
    artifact: str,
    mutate: Callable[[dict[str, Any]], None],
) -> None:
    value = copy.deepcopy(bundle[key])
    mutate(value)
    raw = R.canonical_bytes(value)
    bundle[key] = R._parse_canonical_json_bytes(raw, artifact)
    bundle["manifested_raw"][artifact] = raw
    bundle.setdefault("_fixture_manifest", {})[artifact] = {
        "sha256": sha(raw),
        "size": len(raw),
    }


def remanifest_command_stdout(
    bundle: dict[str, Any],
    *,
    label: str,
    stdout: bytes,
    gate_phase: str | None = None,
    gate_digest_key: str | None = None,
) -> None:
    graph_record = next(
        value
        for value in bundle["command_graph"]["commands"]
        if value["label"] == label
    )
    graph_record["stdout_sha256"] = sha(stdout)
    result_name = f"{label}.result.v1.json"
    stdout_name = f"{label}.stdout.bin"
    bundle["manifested_raw"][stdout_name] = stdout
    bundle["manifested_raw"][result_name] = R.canonical_bytes(
        graph_record
    )
    bundle["manifested_raw"]["command-graph.v1.json"] = (
        R.canonical_bytes(bundle["command_graph"])
    )
    if label == "dpkg-set-selections":
        bundle["mutation_result"] = graph_record
    fixture_manifest = bundle.setdefault("_fixture_manifest", {})
    for name in (
        stdout_name,
        result_name,
        "command-graph.v1.json",
    ):
        raw = bundle["manifested_raw"][name]
        fixture_manifest[name] = {
            "sha256": sha(raw),
            "size": len(raw),
        }
    if gate_phase is not None or gate_digest_key is not None:
        if gate_phase is None or gate_digest_key is None:
            raise AssertionError("gate remanifest join is incomplete")
        gate_name = f"gate-{gate_phase}.v1.json"
        gate = R._parse_canonical_json_bytes(
            bundle["manifested_raw"][gate_name],
            gate_name,
        )
        gate[gate_digest_key] = sha(stdout)
        gate_raw = R.canonical_bytes(gate)
        bundle["manifested_raw"][gate_name] = gate_raw
        fixture_manifest[gate_name] = {
            "sha256": sha(gate_raw),
            "size": len(gate_raw),
        }


def validate_synthetic_repair_transaction(
    bundle: Mapping[str, Any],
) -> None:
    R._validate_repair_transaction_records(
        command_graph=bundle["command_graph"],
        controller_record=bundle["controller_record"],
        expected_controller_sha256=bundle[
            "expected_controller_sha256"
        ],
        invocation_claim=bundle["invocation_claim"],
        lock_acquired=bundle["lock_acquired"],
        lock_authority=bundle["lock_authority"],
        lock_released=bundle["lock_released"],
        manifested_raw=bundle["manifested_raw"],
        memfd_record=bundle["memfd_record"],
        mutation_armed=bundle["mutation_armed"],
        mutation_result=bundle["mutation_result"],
        names=bundle["names"],
        root=bundle["root"],
    )


def tree_manifest(root: Path) -> dict[str, tuple[str, bytes | str, int]]:
    records: dict[str, tuple[str, bytes | str, int]] = {}
    for path in sorted(root.rglob("*"), key=lambda item: os.fsencode(str(item))):
        relative = str(path.relative_to(root))
        metadata = path.lstat()
        if stat.S_ISDIR(metadata.st_mode):
            records[relative] = (
                "directory",
                b"",
                stat.S_IMODE(metadata.st_mode),
            )
        elif stat.S_ISREG(metadata.st_mode):
            records[relative] = (
                "regular",
                path.read_bytes(),
                stat.S_IMODE(metadata.st_mode),
            )
        elif stat.S_ISLNK(metadata.st_mode):
            records[relative] = (
                "symlink",
                os.readlink(path),
                stat.S_IMODE(metadata.st_mode),
            )
        else:
            raise AssertionError(f"unsupported fixture object: {path}")
    return records


def assert_only_status_delta(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    *,
    repaired: bytes,
    old: bytes,
) -> None:
    R.compare_admin_trees(before, after)
    before_by_path = {
        item["path"]: item for item in before["records"]
    }
    after_by_path = {
        item["path"]: item for item in after["records"]
    }
    if not (
        before_by_path["status"]["size"] == len(old)
        and before_by_path["status"]["sha256"] == sha(old)
        and after_by_path["status-old"]["size"] == len(old)
        and after_by_path["status-old"]["sha256"] == sha(old)
        and after_by_path["status"]["size"] == len(repaired)
        and after_by_path["status"]["sha256"] == sha(repaired)
    ):
        raise R.RecoveryError(
            "copied admindir status delta bytes differ"
        )


def fixture_mount_authority(root: Path) -> dict[str, Any]:
    return {
        "covering": {
            "device": root.lstat().st_dev,
            "filesystem_type": "fixture",
            "major": os.major(root.lstat().st_dev),
            "minor": os.minor(root.lstat().st_dev),
            "mount_id": 1,
            "mount_options": "rw",
            "mount_point": str(root.anchor),
            "mount_source": "fixture",
            "optional_fields": [],
            "parent_id": 0,
            "root": "/",
            "super_options": "rw",
        },
        "nested": [],
    }


def capture_fixture_admin(root: Path) -> dict[str, Any]:
    tree = R.capture_admin_tree(root)
    for record in tree["records"]:
        record["uid"] = 0
        record["gid"] = 0
    authority = {
        "mount_authority": tree["mount_authority"],
        "records": tree["records"],
        "root": tree["root"],
    }
    tree["sha256"] = R.sha256_bytes(R.canonical_bytes(authority))
    return tree


class Sink:
    def __init__(self, fail_on: str | None = None):
        self.fail_on = fail_on
        self.records: list[str] = []

    def write(self, label: str) -> None:
        if self.fail_on == label:
            raise OSError(f"injected evidence failure: {label}")
        self.records.append(label)


class FakeDpkg:
    def __init__(
        self,
        *,
        repaired: bytes,
        returncode: int = 0,
        stdout: bytes = b"",
        stderr: bytes = b"",
        evil_path: str | None = None,
        evil_empty_directory: bool = False,
        evil_same_bytes_replacement: str | None = None,
    ):
        self.calls: list[tuple[tuple[str, ...], bytes]] = []
        self.repaired = repaired
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.evil_path = evil_path
        self.evil_empty_directory = evil_empty_directory
        self.evil_same_bytes_replacement = evil_same_bytes_replacement

    def __call__(
        self,
        admindir: Path,
        argv: Sequence[str],
        stdin: bytes,
    ) -> tuple[int, bytes, bytes]:
        self.calls.append((tuple(argv), stdin))
        if self.returncode == 0:
            status = admindir / "status"
            status_old = admindir / "status-old"
            replacement = admindir / "status-new.fixture"
            replacement.write_bytes(self.repaired)
            replacement.chmod(stat.S_IMODE(status.stat().st_mode))
            os.replace(status, status_old)
            os.replace(replacement, status)
            if self.evil_path is not None:
                target = admindir / self.evil_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"evil\n")
            if self.evil_empty_directory:
                (admindir / "unexpected-empty-directory").mkdir()
            if self.evil_same_bytes_replacement is not None:
                target = admindir / self.evil_same_bytes_replacement
                original = target.read_bytes()
                replacement = target.with_name(target.name + ".replacement")
                replacement.write_bytes(original)
                replacement.chmod(stat.S_IMODE(target.stat().st_mode))
                os.replace(replacement, target)
        return self.returncode, self.stdout, self.stderr


def copied_admindir_repair(
    source: Path,
    destination: Path,
    *,
    deinstall: bytes,
    dirty_query: bytes,
    dpkg: Callable[
        [Path, Sequence[str], bytes],
        tuple[int, bytes, bytes],
    ],
    sink: Sink,
    quarantine_ok: bool = True,
    lock_ok: bool = True,
    path_before: str = "same",
    path_after: str = "same",
) -> dict[str, Any]:
    shutil.copytree(source, destination)
    status = (destination / "status").read_bytes()
    status_old = (destination / "status-old").read_bytes()
    state = R.classify_dpkg_state(dirty_query, status, status_old)
    contract = R.derive_selection_contract(
        deinstall,
        dirty_query,
        state=state,
    )
    if state == "repaired":
        sink.write("idempotent-complete")
        return {"idempotent": True, "mutation_performed": False}
    if not quarantine_ok:
        raise R.RecoveryError("injected quarantine mismatch")
    if not lock_ok:
        raise R.RecoveryError("injected frontend lock contention")
    if path_before != "same":
        raise R.RecoveryError("injected pre-mutation path mismatch")
    expected = R.repaired_status_from_original(status_old)
    before = capture_fixture_admin(destination)
    sink.write("status-copies")
    sink.write("mutation-armed")
    returncode, stdout, stderr = dpkg(
        destination,
        R.MUTATION_ARGV,
        contract.inverse,
    )
    if returncode != 0 or stdout != b"" or stderr != b"":
        raise R.RecoveryError("copied admindir dpkg result differs")
    after = capture_fixture_admin(destination)
    assert_only_status_delta(
        before,
        after,
        repaired=expected,
        old=status,
    )
    if path_after != path_before:
        raise R.RecoveryError("injected post-mutation path mismatch")
    repaired_state = R.classify_dpkg_state(
        contract.target_query,
        (destination / "status").read_bytes(),
        (destination / "status-old").read_bytes(),
    )
    if repaired_state != "repaired":
        raise R.RecoveryError("copied admindir terminal state differs")
    sink.write("repair-complete")
    return {"idempotent": False, "mutation_performed": True}


class ProcessCensusTests(unittest.TestCase):
    def census(
        self,
        executable: str,
        argv: Sequence[bytes],
        *,
        comm: bytes,
        identity_after: tuple[int, ...] = (1, 2, 0, 0),
    ) -> list[dict[str, Any]]:
        identities = iter(((1, 2, 0, 0), identity_after))
        return R.bounded_process_census(
            [101],
            read_identity=lambda _pid: next(identities),
            read_executable=lambda _pid: executable,
            read_cmdline=lambda _pid: b"\0".join(argv) + b"\0",
            read_comm=lambda _pid: comm,
        )

    def test_interpreter_unattended_shutdown_is_forbidden(self) -> None:
        result = self.census(
            "/usr/bin/python3",
            (
                b"/usr/bin/python3",
                (
                    b"/usr/share/unattended-upgrades/"
                    b"unattended-upgrade-shutdown"
                ),
                b"--wait-for-signal",
            ),
            comm=b"unattended-upgr\n",
        )
        self.assertEqual([record["pid"] for record in result], [101])

    def test_native_apt_systemd_daily_is_forbidden(self) -> None:
        result = self.census(
            "/usr/lib/apt/apt.systemd.daily",
            (b"/usr/lib/apt/apt.systemd.daily",),
            comm=b"apt.systemd.daily\n",
        )
        self.assertEqual(len(result), 1)

    def test_shell_wrapped_dpkg_is_forbidden(self) -> None:
        for options in (b"-c", b"-lc"):
            with self.subTest(options=options):
                result = self.census(
                    "/usr/bin/dash",
                    (b"/usr/bin/dash", options, b"dpkg --audit"),
                    comm=b"dash\n",
                )
                self.assertEqual(len(result), 1)

    def test_shell_option_families_wrapping_dpkg_are_forbidden(self) -> None:
        cases = (
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"-o",
                    b"pipefail",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/dash",
                (
                    b"/usr/bin/dash",
                    b"-o",
                    b"errexit",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"dash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--noprofile",
                    b"-O",
                    b"extglob",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--norc",
                    b"-c",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
            (
                "/usr/bin/bash",
                (
                    b"/usr/bin/bash",
                    b"--rcfile",
                    b"/tmp/fixture.rc",
                    b"-ilc",
                    b"/usr/bin/dpkg --audit",
                ),
                b"bash\n",
            ),
        )
        for executable, argv, comm in cases:
            with self.subTest(argv=argv):
                self.assertEqual(
                    len(self.census(executable, argv, comm=comm)),
                    1,
                )

    def test_shell_option_false_positive_controls_are_admitted(self) -> None:
        unrelated = b"printf '%s\\n' ready"
        cases = (
            (
                b"/usr/bin/bash",
                b"-o",
                b"pipefail",
                b"-c",
                unrelated,
            ),
            (
                b"/usr/bin/dash",
                b"-o",
                b"errexit",
                b"-c",
                unrelated,
            ),
            (
                b"/usr/bin/bash",
                b"--noprofile",
                b"-O",
                b"extglob",
                b"-c",
                unrelated,
            ),
            (b"/usr/bin/bash", b"--norc", b"-ilc", unrelated),
            (
                b"/usr/bin/bash",
                b"--",
                b"-c",
                b"/usr/bin/dpkg --audit",
            ),
        )
        for argv in cases:
            with self.subTest(argv=argv):
                executable = os.fsdecode(argv[0])
                comm = os.path.basename(argv[0]) + b"\n"
                self.assertEqual(
                    self.census(executable, argv, comm=comm),
                    [],
                )

    def test_unproved_shell_option_shapes_fail_closed(self) -> None:
        for argv in (
            (
                b"/usr/bin/bash",
                b"--future-option",
                b"-c",
                b"printf ready",
            ),
            (
                b"/usr/bin/dash",
                b"--norc",
                b"-c",
                b"printf ready",
            ),
            (
                b"/usr/bin/bash",
                b"-oc",
                b"printf ready",
            ),
        ):
            with self.subTest(argv=argv):
                with self.assertRaises(R.RecoveryError):
                    self.census(
                        os.fsdecode(argv[0]),
                        argv,
                        comm=os.path.basename(argv[0]) + b"\n",
                    )

    @unittest.skipUnless(
        Path("/bin/bash").is_file(),
        "the real-bash argv control requires /bin/bash",
    )
    def test_empty_shell_option_argument_executes_but_fails_closed(
        self,
    ) -> None:
        for option, marker in (
            ("--rcfile", b"RCFILE_EXECUTED"),
            ("--init-file", b"INIT_EXECUTED"),
        ):
            with self.subTest(option=option):
                completed = subprocess.run(
                    [
                        "/bin/bash",
                        option,
                        "",
                        "-c",
                        f"printf {marker.decode('ascii')}",
                    ],
                    check=False,
                    capture_output=True,
                    env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
                    timeout=5,
                )
                self.assertEqual(completed.returncode, 0)
                self.assertEqual(completed.stdout, marker)
                self.assertEqual(completed.stderr, b"")
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "process argv framing",
                ):
                    self.census(
                        "/usr/bin/bash",
                        (
                            b"/usr/bin/bash",
                            option.encode("ascii"),
                            b"",
                            b"-c",
                            b"/usr/bin/dpkg --audit",
                        ),
                        comm=b"bash\n",
                    )

    def test_deleted_executable_spelling_is_forbidden(self) -> None:
        result = self.census(
            "/usr/bin/dpkg (deleted)",
            (b"/usr/bin/dpkg", b"--audit"),
            comm=b"dpkg\n",
        )
        self.assertEqual(len(result), 1)

    def test_unrelated_interpreter_and_shell_are_admitted(self) -> None:
        self.assertEqual(
            self.census(
                "/usr/bin/python3",
                (b"/usr/bin/python3", b"/srv/example/worker.py"),
                comm=b"python3\n",
            ),
            [],
        )
        self.assertEqual(
            self.census(
                "/usr/bin/dash",
                (b"/usr/bin/dash", b"-c", b"printf '%s\\n' ready"),
                comm=b"dash\n",
            ),
            [],
        )
        self.assertEqual(
            self.census(
                "/usr/bin/python3",
                (
                    b"/usr/bin/python3",
                    b"-c",
                    b"REFERENCE = '/usr/bin/dpkg'; print('ready')",
                ),
                comm=b"python3\n",
            ),
            [],
        )

    def test_vanished_pid_is_ignored(self) -> None:
        def vanished(_pid: int) -> tuple[int, ...]:
            raise FileNotFoundError

        self.assertEqual(
            R.bounded_process_census(
                [101],
                read_identity=vanished,
                read_executable=lambda _pid: "/usr/bin/dpkg",
                read_cmdline=lambda _pid: b"/usr/bin/dpkg\0",
                read_comm=lambda _pid: b"dpkg\n",
            ),
            [],
        )

    def test_permission_failure_is_fail_closed(self) -> None:
        with self.assertRaises(R.RecoveryError):
            R.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=mock.Mock(side_effect=PermissionError),
                read_cmdline=lambda _pid: b"/usr/bin/dpkg\0",
                read_comm=lambda _pid: b"dpkg\n",
            )

    def test_malformed_cmdline_and_shell_are_fail_closed(self) -> None:
        with self.assertRaises(R.RecoveryError):
            R.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=lambda _pid: "/usr/bin/dash",
                read_cmdline=lambda _pid: b"/usr/bin/dash\0-c\0unterminated",
                read_comm=lambda _pid: b"dash\n",
            )
        with self.assertRaises(R.RecoveryError):
            self.census(
                "/usr/bin/dash",
                (b"/usr/bin/dash", b"-c", b"'unterminated"),
                comm=b"dash\n",
            )

    def test_process_identity_race_is_fail_closed(self) -> None:
        with self.assertRaises(R.RecoveryError):
            self.census(
                "/usr/bin/python3",
                (b"/usr/bin/python3", b"/srv/example/worker.py"),
                comm=b"python3\n",
                identity_after=(1, 3, 0, 0),
            )

    def test_process_starttime_parser_handles_parenthesized_comm(self) -> None:
        suffix = b"S " + b" ".join([b"0"] * 18 + [b"123456"]) + b"\n"
        raw = b"101 (worker ) with spaces) " + suffix
        self.assertEqual(R._parse_process_starttime(raw, 101), 123456)
        with self.assertRaises(R.RecoveryError):
            R._parse_process_starttime(raw.replace(b"123456", b"x"), 101)

    def test_process_field_and_result_bounds_are_fail_closed(self) -> None:
        with self.assertRaises(R.RecoveryError):
            R.bounded_process_census(
                [101],
                read_identity=lambda _pid: (1, 2, 0, 0),
                read_executable=lambda _pid: "/usr/bin/python3",
                read_cmdline=lambda _pid: b"x" * (R.PROCESS_CMDLINE_MAX + 1),
                read_comm=lambda _pid: b"python3\n",
            )
        with patched_constants({"PROCESS_MATCH_MAX": 0}):
            with self.assertRaises(R.RecoveryError):
                self.census(
                    "/usr/bin/dpkg",
                    (b"/usr/bin/dpkg", b"--audit"),
                    comm=b"dpkg\n",
                )


class SelectionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = synthetic_contract()
        self.patch = patched_constants(self.data["constants"])
        self.patch.__enter__()

    def tearDown(self) -> None:
        self.patch.__exit__(None, None, None)

    def test_positive_dirty_and_repaired_contract(self) -> None:
        dirty = R.derive_selection_contract(
            self.data["deinstall"],
            self.data["dirty_query"],
            state="dirty",
        )
        repaired = R.derive_selection_contract(
            self.data["deinstall"],
            self.data["target_query"],
            state="repaired",
        )
        self.assertEqual(dirty.inverse, self.data["inverse"])
        self.assertEqual(dirty.target_query, self.data["target_query"])
        self.assertEqual(repaired.identities, dirty.identities)

    def test_truncated_selection_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "selection evidence"):
            R.derive_selection_contract(
                self.data["deinstall"][:-1],
                self.data["dirty_query"],
                state="dirty",
            )

    def test_wrong_selection_order_rejected(self) -> None:
        lines = self.data["deinstall"].splitlines(keepends=True)
        wrong = b"".join(reversed(lines))
        constants = {
            "DEINSTALL_SELECTION_SHA256": sha(wrong),
            "DEINSTALL_SELECTION_SIZE": len(wrong),
        }
        with patched_constants(constants):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "derived inverse selection",
            ):
                R.derive_selection_contract(
                    wrong,
                    self.data["dirty_query"],
                    state="dirty",
                )

    def test_query_identity_mismatch_rejected(self) -> None:
        damaged = self.data["dirty_query"].replace(b"\t1.0\t", b"\t1.1\t", 1)
        with self.assertRaises(R.RecoveryError):
            R.derive_selection_contract(
                self.data["deinstall"],
                damaged,
                state="dirty",
            )

    def test_wrong_selection_status_rejected(self) -> None:
        wrong = self.data["dirty_query"].replace(b"\tri \n", b"\tii \n", 1)
        with self.assertRaisesRegex(
            R.RecoveryError,
            "status partition",
        ):
            R.derive_selection_contract(
                self.data["deinstall"],
                wrong,
                state="dirty",
            )

    def test_status_derivation_and_classification(self) -> None:
        repaired = R.repaired_status_from_original(
            self.data["original_status"]
        )
        self.assertEqual(repaired, self.data["repaired_status"])
        self.assertEqual(
            R.classify_dpkg_state(
                self.data["dirty_query"],
                self.data["dirty_status"],
                self.data["original_status"],
            ),
            "dirty",
        )
        self.assertEqual(
            R.classify_dpkg_state(
                self.data["target_query"],
                repaired,
                self.data["dirty_status"],
            ),
            "repaired",
        )

    def test_wrong_status_old_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "neither"):
            R.classify_dpkg_state(
                self.data["dirty_query"],
                self.data["dirty_status"],
                self.data["original_status"] + b"x",
            )

    def test_wrong_libpam_priority_rejected(self) -> None:
        wrong = self.data["original_status"].replace(
            b"Priority: optional",
            b"Priority: important",
            1,
        )
        constants = {
            "ORIGINAL_STATUS_OLD_SHA256": sha(wrong),
            "ORIGINAL_STATUS_OLD_SIZE": len(wrong),
        }
        with patched_constants(constants):
            with self.assertRaisesRegex(R.RecoveryError, "Priority"):
                R.repaired_status_from_original(wrong)


class CopiedAdminTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = synthetic_contract()
        self.patch = patched_constants(self.data["constants"])
        self.patch.__enter__()
        self.mount_patch = mock.patch.object(
            R,
            "admin_mount_authority",
            side_effect=fixture_mount_authority,
        )
        self.xattr_fd_patch = mock.patch.object(
            R,
            "_xattr_records_fd",
            return_value=[],
        )
        self.xattr_path_patch = mock.patch.object(
            R,
            "_xattr_records_path",
            return_value=[],
        )
        self.mount_patch.start()
        self.xattr_fd_patch.start()
        self.xattr_path_patch.start()
        self.temporary = tempfile.TemporaryDirectory(
            prefix="llp0151-selection-fixture-"
        )
        self.root = Path(self.temporary.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.source.chmod(0o755)
        (self.source / "status").write_bytes(self.data["dirty_status"])
        (self.source / "status-old").write_bytes(
            self.data["original_status"]
        )
        (self.source / "lock").write_bytes(b"")
        (self.source / "lock-frontend").write_bytes(b"")
        (self.source / "info").mkdir()
        (self.source / "info/p000.md5sums").write_bytes(b"abc  /x\n")
        (self.source / "triggers").mkdir()
        (self.source / "triggers/Unincorp").write_bytes(b"")
        # The fixture process deliberately runs with a restrictive umask.
        # Model dpkg's admitted on-disk modes explicitly instead of allowing
        # that process-local safety setting to alter the contract under test.
        for directory in (
            self.source / "info",
            self.source / "triggers",
        ):
            directory.chmod(0o755)
        for regular in (
            self.source / "status",
            self.source / "status-old",
            self.source / "info/p000.md5sums",
            self.source / "triggers/Unincorp",
        ):
            regular.chmod(0o644)
        for lock in (
            self.source / "lock",
            self.source / "lock-frontend",
        ):
            lock.chmod(0o640)

    def tearDown(self) -> None:
        self.temporary.cleanup()
        self.xattr_path_patch.stop()
        self.xattr_fd_patch.stop()
        self.mount_patch.stop()
        self.patch.__exit__(None, None, None)

    def run_fixture(
        self,
        *,
        dpkg: FakeDpkg | None = None,
        sink: Sink | None = None,
        **kwargs: Any,
    ) -> tuple[dict[str, Any], FakeDpkg, Sink]:
        selected_dpkg = dpkg or FakeDpkg(
            repaired=self.data["repaired_status"]
        )
        selected_sink = sink or Sink()
        result = copied_admindir_repair(
            self.source,
            self.root / f"copy-{len(list(self.root.iterdir()))}",
            deinstall=self.data["deinstall"],
            dirty_query=self.data["dirty_query"],
            dpkg=selected_dpkg,
            sink=selected_sink,
            **kwargs,
        )
        return result, selected_dpkg, selected_sink

    def test_positive_copied_admindir(self) -> None:
        result, dpkg, sink = self.run_fixture()
        self.assertEqual(
            result,
            {"idempotent": False, "mutation_performed": True},
        )
        self.assertEqual(len(dpkg.calls), 1)
        self.assertEqual(dpkg.calls[0][0], R.MUTATION_ARGV)
        self.assertEqual(dpkg.calls[0][1], self.data["inverse"])
        self.assertEqual(
            sink.records,
            ["status-copies", "mutation-armed", "repair-complete"],
        )

    def test_idempotent_repair_does_not_call_dpkg(self) -> None:
        (self.source / "status").write_bytes(
            self.data["repaired_status"]
        )
        (self.source / "status-old").write_bytes(
            self.data["dirty_status"]
        )
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        sink = Sink()
        result = copied_admindir_repair(
            self.source,
            self.root / "idempotent-copy",
            deinstall=self.data["deinstall"],
            dirty_query=self.data["target_query"],
            dpkg=dpkg,
            sink=sink,
        )
        self.assertTrue(result["idempotent"])
        self.assertEqual(dpkg.calls, [])
        self.assertEqual(sink.records, ["idempotent-complete"])

    def test_dpkg_failure_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "dpkg result"):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    returncode=1,
                )
            )

    def test_dpkg_stdout_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "dpkg result"):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    stdout=b"surprise\n",
                )
            )

    def test_dpkg_stderr_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "dpkg result"):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    stderr=b"warning\n",
                )
            )

    def test_info_mutation_rejected(self) -> None:
        with self.assertRaisesRegex(
            R.RecoveryError,
            "unadmitted dpkg admin change",
        ):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    evil_path="info/p000.md5sums",
                )
            )

    def test_trigger_mutation_rejected(self) -> None:
        with self.assertRaisesRegex(
            R.RecoveryError,
            "unadmitted dpkg admin change",
        ):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    evil_path="triggers/Unincorp",
                )
            )

    def test_same_byte_inode_substitution_rejected(self) -> None:
        with self.assertRaisesRegex(
            R.RecoveryError,
            "unadmitted dpkg admin change",
        ):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    evil_same_bytes_replacement="info/p000.md5sums",
                )
            )

    def test_empty_directory_addition_rejected(self) -> None:
        with self.assertRaisesRegex(
            R.RecoveryError,
            "pathname set changed",
        ):
            self.run_fixture(
                dpkg=FakeDpkg(
                    repaired=self.data["repaired_status"],
                    evil_empty_directory=True,
                )
            )

    def test_directory_metadata_change_rejected(self) -> None:
        destination = self.root / "metadata-copy"
        shutil.copytree(self.source, destination)
        before = capture_fixture_admin(destination)
        (destination / "info").chmod(0o700)
        after = capture_fixture_admin(destination)
        with self.assertRaisesRegex(
            R.RecoveryError,
            "unadmitted dpkg admin change",
        ):
            R.compare_admin_trees(before, after)

    def test_status_old_inode_provenance_substitution_rejected(self) -> None:
        destination = self.root / "status-old-inode-copy"
        shutil.copytree(self.source, destination)
        before = capture_fixture_admin(destination)
        FakeDpkg(repaired=self.data["repaired_status"])(
            destination,
            R.MUTATION_ARGV,
            self.data["inverse"],
        )
        after = capture_fixture_admin(destination)
        substituted = copy.deepcopy(after)
        status_old = next(
            item
            for item in substituted["records"]
            if item["path"] == "status-old"
        )
        status_old["inode"] += 1
        authority = {
            "mount_authority": substituted["mount_authority"],
            "records": substituted["records"],
            "root": substituted["root"],
        }
        substituted["sha256"] = sha(R.canonical_bytes(authority))
        with self.assertRaisesRegex(
            R.RecoveryError,
            "inode authority",
        ):
            R.compare_admin_trees(before, substituted)

    def test_status_delta_helper_enforces_supplied_bytes(self) -> None:
        destination = self.root / "status-delta-bytes-copy"
        shutil.copytree(self.source, destination)
        before = capture_fixture_admin(destination)
        FakeDpkg(repaired=self.data["repaired_status"])(
            destination,
            R.MUTATION_ARGV,
            self.data["inverse"],
        )
        after = capture_fixture_admin(destination)
        with self.assertRaisesRegex(
            R.RecoveryError,
            "status delta bytes differ",
        ):
            assert_only_status_delta(
                before,
                after,
                repaired=self.data["repaired_status"] + b"x",
                old=self.data["dirty_status"],
            )

    def test_mount_authority_change_rejected(self) -> None:
        destination = self.root / "mount-copy"
        shutil.copytree(self.source, destination)
        before = capture_fixture_admin(destination)
        after = json.loads(json.dumps(before))
        after["mount_authority"]["covering"]["mount_id"] = 2
        authority = {
            "mount_authority": after["mount_authority"],
            "records": after["records"],
            "root": after["root"],
        }
        after["sha256"] = R.sha256_bytes(R.canonical_bytes(authority))
        with self.assertRaisesRegex(
            R.RecoveryError,
            "pathname set changed",
        ):
            R.compare_admin_trees(before, after)

    def test_admin_manifest_numeric_type_confusion_rejected(self) -> None:
        destination = self.root / "admin-numeric-copy"
        shutil.copytree(self.source, destination)
        observed = capture_fixture_admin(destination)
        for label, mutate in (
            (
                "object-device-float",
                lambda value: value["records"][0].__setitem__(
                    "device",
                    float(value["records"][0]["device"]),
                ),
            ),
            (
                "mount-id-float",
                lambda value: value["mount_authority"][
                    "covering"
                ].__setitem__(
                    "mount_id",
                    float(
                        value["mount_authority"]["covering"]["mount_id"]
                    ),
                ),
            ),
            (
                "object-uid-bool",
                lambda value: value["records"][0].__setitem__(
                    "uid",
                    False,
                ),
            ),
        ):
            with self.subTest(label=label):
                substituted = copy.deepcopy(observed)
                mutate(substituted)
                authority = {
                    "mount_authority": substituted["mount_authority"],
                    "records": substituted["records"],
                    "root": substituted["root"],
                }
                substituted["sha256"] = sha(
                    R.canonical_bytes(authority)
                )
                with self.assertRaises(R.RecoveryError):
                    R.compare_admin_trees(substituted, substituted)

    def test_midscan_mount_authority_change_rejected(self) -> None:
        destination = self.root / "midscan-mount-copy"
        shutil.copytree(self.source, destination)
        stable = fixture_mount_authority(destination)
        changed = json.loads(json.dumps(stable))
        changed["covering"]["mount_id"] = 2
        with mock.patch.object(
            R,
            "admin_mount_authority",
            side_effect=(stable, changed),
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "changed during capture",
                ):
                    R.capture_admin_tree(destination)

    def test_walk_eacces_and_eio_are_fail_closed(self) -> None:
        destination = self.root / "walk-error-copy"
        shutil.copytree(self.source, destination)
        for error_number in (errno.EACCES, errno.EIO):
            with self.subTest(errno=error_number):
                error = OSError(
                    error_number,
                    os.strerror(error_number),
                    str(destination / "info"),
                )

                def failing_walk(
                    root: Path,
                    *,
                    topdown: bool,
                    onerror: Callable[[OSError], None],
                    followlinks: bool,
                ) -> Iterator[Any]:
                    del root, topdown, followlinks
                    onerror(error)
                    return iter(())

                with mock.patch.object(
                    R.os,
                    "walk",
                    side_effect=failing_walk,
                ):
                    with self.assertRaisesRegex(
                        R.RecoveryError,
                        f"errno={error_number}",
                    ):
                        R.capture_admin_tree(destination)

    def test_walk_omitted_nested_directory_is_rejected(self) -> None:
        destination = self.root / "walk-omission-copy"
        shutil.copytree(self.source, destination)

        def incomplete_walk(
            root: Path,
            *,
            topdown: bool,
            onerror: Callable[[OSError], None],
            followlinks: bool,
        ) -> Iterator[tuple[str, list[str], list[str]]]:
            del topdown, onerror, followlinks
            yield (
                str(root),
                ["info"],
                ["lock-frontend", "status", "status-old"],
            )

        with mock.patch.object(
            R.os,
            "walk",
            side_effect=incomplete_walk,
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "omitted a nested directory|child-set traversal differs",
            ):
                R.capture_admin_tree(destination)

    def test_walk_nested_directory_replacement_is_rejected(self) -> None:
        destination = self.root / "walk-reattest-copy"
        shutil.copytree(self.source, destination)
        rows = list(
            os.walk(
                destination,
                topdown=True,
                followlinks=False,
            )
        )

        def replacing_walk(
            root: Path,
            *,
            topdown: bool,
            onerror: Callable[[OSError], None],
            followlinks: bool,
        ) -> Iterator[tuple[str, list[str], list[str]]]:
            del root, topdown, onerror, followlinks
            yield rows[0]
            (destination / "info").chmod(0o700)
            yield from rows[1:]

        with mock.patch.object(
            R.os,
            "walk",
            side_effect=replacing_walk,
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "directory traversal differs",
            ):
                R.capture_admin_tree(destination)

    def test_walk_late_nested_child_changes_are_rejected(self) -> None:
        for change in ("insert", "delete", "substitute"):
            with self.subTest(change=change):
                destination = self.root / f"walk-late-{change}"
                shutil.copytree(self.source, destination)
                rows = list(
                    os.walk(
                        destination,
                        topdown=True,
                        followlinks=False,
                    )
                )
                target = destination / "info/p000.md5sums"

                def late_mutation_walk(
                    root: Path,
                    *,
                    topdown: bool,
                    onerror: Callable[[OSError], None],
                    followlinks: bool,
                ) -> Iterator[tuple[str, list[str], list[str]]]:
                    del root, topdown, onerror, followlinks
                    yield from rows
                    if change == "insert":
                        (destination / "info/late").write_bytes(b"late\n")
                    elif change == "delete":
                        target.unlink()
                    else:
                        replacement = target.with_name("replacement")
                        replacement.write_bytes(target.read_bytes())
                        replacement.chmod(
                            stat.S_IMODE(target.stat().st_mode)
                        )
                        os.replace(replacement, target)

                with mock.patch.object(
                    R.os,
                    "walk",
                    side_effect=late_mutation_walk,
                ):
                    with self.assertRaisesRegex(
                        R.RecoveryError,
                        "final directory closure|final object identity",
                    ):
                        R.capture_admin_tree(destination)

    def test_xattr_value_change_rejected(self) -> None:
        destination = self.root / "xattr-copy"
        shutil.copytree(self.source, destination)
        before = capture_fixture_admin(destination)
        after = json.loads(json.dumps(before))
        record = next(
            item
            for item in after["records"]
            if item["path"] == "info/p000.md5sums"
        )
        record["xattrs"] = [{"name": "user.fixture", "value_hex": "01"}]
        authority = {
            "mount_authority": after["mount_authority"],
            "records": after["records"],
            "root": after["root"],
        }
        after["sha256"] = R.sha256_bytes(R.canonical_bytes(authority))
        with self.assertRaisesRegex(
            R.RecoveryError,
            "unadmitted dpkg admin change",
        ):
            R.compare_admin_trees(before, after)

    def test_evidence_failure_before_mutation_stops_dpkg(self) -> None:
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        with self.assertRaisesRegex(OSError, "injected evidence"):
            self.run_fixture(
                dpkg=dpkg,
                sink=Sink(fail_on="mutation-armed"),
            )
        self.assertEqual(dpkg.calls, [])

    def test_lock_failure_stops_dpkg(self) -> None:
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        with self.assertRaisesRegex(R.RecoveryError, "lock contention"):
            self.run_fixture(dpkg=dpkg, lock_ok=False)
        self.assertEqual(dpkg.calls, [])

    def test_quarantine_failure_stops_dpkg(self) -> None:
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        with self.assertRaisesRegex(R.RecoveryError, "quarantine"):
            self.run_fixture(dpkg=dpkg, quarantine_ok=False)
        self.assertEqual(dpkg.calls, [])

    def test_path_precondition_stops_dpkg(self) -> None:
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        with self.assertRaisesRegex(R.RecoveryError, "pre-mutation path"):
            self.run_fixture(dpkg=dpkg, path_before="different")
        self.assertEqual(dpkg.calls, [])

    def test_path_postcondition_rejected(self) -> None:
        dpkg = FakeDpkg(repaired=self.data["repaired_status"])
        with self.assertRaisesRegex(R.RecoveryError, "post-mutation path"):
            self.run_fixture(
                dpkg=dpkg,
                path_before="same",
                path_after="different",
            )
        self.assertEqual(len(dpkg.calls), 1)


class RealXattrCaptureTests(unittest.TestCase):
    def test_real_fd_path_and_admin_record_capture_xattr_value(self) -> None:
        if not all(
            hasattr(os, name)
            for name in ("setxattr", "listxattr", "getxattr")
        ):
            self.skipTest("host xattr APIs unavailable")
        with tempfile.TemporaryDirectory(
            prefix="llp0151-real-xattr-"
        ) as raw:
            path = Path(raw) / "object"
            path.write_bytes(b"xattr fixture\n")
            name = (
                "user.expose.llp0151"
                if sys.platform.startswith("linux")
                else "com.expose.llp0151"
            )
            value = b"\x00exact-xattr-value\xff"
            try:
                os.setxattr(path, name, value)
            except OSError as exc:
                if exc.errno in {
                    errno.EACCES,
                    errno.ENOTSUP,
                    errno.EOPNOTSUPP,
                    errno.EPERM,
                }:
                    self.skipTest(f"host filesystem xattrs unavailable: {exc}")
                raise
            expected = {
                "name": name,
                "value_hex": value.hex(),
            }
            descriptor = os.open(
                path,
                os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
            )
            try:
                self.assertIn(
                    expected,
                    R._xattr_records_fd(descriptor),
                )
            finally:
                os.close(descriptor)
            self.assertIn(
                expected,
                R._xattr_records_path(
                    path,
                    follow_symlinks=True,
                ),
            )
            self.assertIn(
                expected,
                R._admin_object_record(path, "object")["xattrs"],
            )


class ProductionFinalizeTests(unittest.TestCase):
    class RetainedLockHalt(RuntimeError):
        pass

    class FakeEvidence:
        def __init__(self, fail_name: str | None = None) -> None:
            self.fail_name = fail_name
            self.records: list[str] = []
            self.values: dict[str, Any] = {}
            self.sealed = False

        def write_json(self, name: str, value: Any) -> None:
            if name == self.fail_name:
                raise OSError(f"injected evidence failure: {name}")
            self.records.append(name)
            self.values[name] = value

        def write(self, name: str, raw: bytes) -> None:
            del raw
            if name == self.fail_name:
                raise OSError(f"injected evidence failure: {name}")
            self.records.append(name)

        def seal(self) -> None:
            self.sealed = True

    class FakeFrontend:
        def __init__(self, identity: Mapping[str, Any]) -> None:
            self.identity = dict(identity)
            self.released = False
            self.abort_calls = 0
            self.release_calls = 0

        def reattest(self) -> dict[str, Any]:
            if self.released:
                raise R.RecoveryError("fixture frontend already released")
            return {
                "holder_pid": 4_242,
                "identity": self.identity,
                "owner": {"pid": 4_242, "status": "FIXTURE"},
                "posix_contender": "BLOCKED",
            }

        def abort(self) -> None:
            self.abort_calls += 1
            self.released = True

        def release(self) -> dict[str, Any]:
            self.release_calls += 1
            self.released = True
            return {
                "holder_exit_code": 0,
                "holder_pid": 4_242,
                "identity": self.identity,
                "postrelease_locks": [],
                "status": "PASS",
            }

    class FakeRuntime:
        def __init__(self, invocations: Sequence[Sequence[str]]) -> None:
            self.systemctl = object()
            self.lock_authority: tuple[dict[str, Any], ...] = ()
            self.dpkg_invocations = [
                tuple(value) for value in invocations
            ]

    def setUp(self) -> None:
        self.data = synthetic_contract()
        self.contract_patch = patched_constants(self.data["constants"])
        self.contract_patch.__enter__()
        self.temporary = tempfile.TemporaryDirectory(
            prefix="llp0151-production-finalize-"
        )
        self.root = Path(self.temporary.name)
        self.source = self.root / "policy-source"
        self.target = self.root / "policy-rc.d"
        self.hold = self.root / ".policy-held"
        self.source.write_bytes(R.POLICY_RAW)
        self.source.chmod(0o755)
        self.target.write_bytes(R.POLICY_RAW)
        self.target.chmod(0o755)
        source_metadata = self.source.stat()
        target_metadata = self.target.stat()
        self.original_inode = target_metadata.st_ino
        self.policy_patch = patched_constants(
            {
                "POLICY_HOLD": self.hold,
                "POLICY_SOURCE": self.source,
                "POLICY_SOURCE_DEVICE": source_metadata.st_dev,
                "POLICY_SOURCE_INODE": source_metadata.st_ino,
                "POLICY_TARGET": self.target,
                "POLICY_TARGET_DEVICE": target_metadata.st_dev,
                "POLICY_TARGET_INODE": target_metadata.st_ino,
            }
        )
        self.policy_patch.__enter__()
        self.started = {
            unit: False for unit in R.FINAL_START_ORDER
        }
        self.lock_authority = tuple(
            {
                "device": 2_049,
                "gid": 0,
                "inode": 80_000 + index,
                "mode": 0o640,
                "nlink": 1,
                "path": str(path),
                "rdev": 0,
                "size": 0,
                "uid": 0,
                "xattrs": [],
            }
            for index, path in enumerate(R.LOCK_PATHS)
        )
        contract = R.derive_selection_contract(
            self.data["deinstall"],
            self.data["target_query"],
            state="repaired",
        )
        self.gate = R.GateState(
            apt_auto=self.data["apt_auto"],
            apt_manual=self.data["apt_manual"],
            contract=contract,
            extended_states=self.data["extended_states"],
            lock_authority=self.lock_authority,
            package_processes=(),
            path_snapshot={
                "claim_scope": (
                    "complete package-declared plus reviewed-generated-output "
                    "path union"
                ),
                "path_count": R.CURRENT_PATH_COUNT,
                "records": self.data["presenter_records"],
                "snapshot_sha256": self.data["presenter_sha256"],
            },
            query=self.data["target_query"],
            state="repaired",
            status=self.data["repaired_status"],
            status_old=self.data["dirty_status"],
            trigger_query=self.data["target_trigger"],
        )
        admin_authority = {
            "mount_authority": fixture_mount_authority(Path("/")),
            "records": [],
            "root": str(R.DPKG_ADMIN),
        }
        self.admin = {
            **admin_authority,
            "sha256": sha(R.canonical_bytes(admin_authority)),
        }
        self.repair = {
            "admin_after_sha256": self.admin["sha256"],
            "lock_authority": list(self.lock_authority),
            "root": "/fixture/repair",
        }
        self.options = argparse.Namespace(
            expected_controller_sha256="a" * 64,
            mode="finalize",
            repair_evidence_root=Path(
                "/var/lib/expose-llp0151-r4-restore/"
                "20260727T000000Z-fixture-repair"
            ),
        )

    def tearDown(self) -> None:
        self.policy_patch.__exit__(None, None, None)
        self.temporary.cleanup()
        self.contract_patch.__exit__(None, None, None)

    def _policy_identity(
        self,
        path: Path,
        *,
        admitted_nlinks: tuple[int, ...] = (1,),
    ) -> dict[str, Any]:
        if (
            self.failure == "ambiguous_final_unlink_read"
            and self.final_unlink_attempted
            and path == self.hold
        ):
            raise OSError(
                "injected ambiguous final-unlink policy read failure"
            )
        metadata = path.stat()
        raw = path.read_bytes()
        self.assertIn(metadata.st_nlink, admitted_nlinks)
        self.assertEqual(raw, R.POLICY_RAW)
        return {
            "device": metadata.st_dev,
            "gid": 0,
            "inode": metadata.st_ino,
            "mode": stat.S_IMODE(metadata.st_mode),
            "mtime_ns": metadata.st_mtime_ns,
            "nlink": metadata.st_nlink,
            "path": str(path),
            "sha256": sha(raw),
            "size": len(raw),
            "uid": 0,
            "xattrs": [],
        }

    def _systemctl_action(
        self,
        systemctl: Any,
        action: str,
        units: Sequence[str],
        evidence: Any,
        label: str,
    ) -> None:
        del systemctl, evidence, label
        if action == "start":
            unit = units[0]
            if (
                self.failure
                in {"start", "rollback_service_incomplete"}
                and unit == R.FINAL_START_ORDER[1]
            ):
                raise R.RecoveryError(
                    "injected production service start failure"
                )
            if unit in self.started:
                self.started[unit] = True
            return
        self.assertEqual(action, "stop")
        if self.failure == "rollback_service_incomplete":
            raise R.RecoveryError(
                "injected rollback service-stop failure"
            )
        for unit in units:
            if unit in self.started:
                self.started[unit] = False

    def _service_states(
        self,
        systemctl: Any,
        evidence: Any = None,
        *,
        phase: str,
    ) -> dict[str, dict[str, str]]:
        del systemctl, evidence
        if (
            self.failure == "absent_entry_service_read"
            and phase == "entry-final"
        ):
            raise R.RecoveryError(
                "injected absent-entry service read failure"
            )
        if self.failure == "service_state" and phase == "finalize-credit":
            return copy.deepcopy(R.QUARANTINE_SERVICE_STATES)
        if (
            self.failure == "postrelease_service_state"
            and phase == "post-policy-release-credit"
        ):
            return copy.deepcopy(R.QUARANTINE_SERVICE_STATES)
        return copy.deepcopy(
            R.FINAL_SERVICE_STATES
            if all(self.started.values())
            else R.QUARANTINE_SERVICE_STATES
        )

    def _verify_quarantine_services(
        self,
        systemctl: Any,
        evidence: Any = None,
        *,
        phase: str,
    ) -> dict[str, dict[str, str]]:
        if (
            self.failure == "entry_service_read"
            and phase == "entry-quarantine"
        ):
            raise R.RecoveryError(
                "injected entry quarantine service read failure"
            )
        observed = self._service_states(
            systemctl,
            evidence,
            phase=phase,
        )
        if observed != R.QUARANTINE_SERVICE_STATES:
            raise R.RecoveryError(
                "injected package-manager service quarantine differs"
            )
        return observed

    def _collect_gate_state(self, *args: Any, **kwargs: Any) -> Any:
        del args
        phase = kwargs["phase"]
        if self.failure == "postrelease_gate" and (
            phase == "post-policy-release"
        ):
            raise R.RecoveryError(
                "injected production postrelease gate failure"
            )
        if self.failure == "repaired_gate_equality" and (
            phase == "post-policy-release"
        ):
            return R.dataclasses.replace(
                self.gate,
                apt_auto=self.gate.apt_auto + b"changed\n",
            )
        return self.gate

    def _invoke(self, failure: str | None = None) -> dict[str, Any]:
        self.failure = failure
        fail_name = (
            "finalize-irreversible-boundary.v1.json"
            if failure == "evidence"
            else "finalize-partial-entry.v1.json"
            if failure == "partial_entry_evidence"
            else "finalize-complete.v1.json"
            if failure == "postcommit_evidence"
            else None
        )
        self.evidence = self.FakeEvidence(fail_name)
        verify_argv = (
            "/usr/bin/dpkg",
            "--verify",
            *self.data["names"],
        )
        invocations = (
            (R.AUDIT_ARGV, verify_argv)
            if not self.target.exists()
            else (
                R.AUDIT_ARGV,
                verify_argv,
                R.AUDIT_ARGV,
                verify_argv,
            )
        )
        self.runtime = self.FakeRuntime(invocations)
        self.frontend = self.FakeFrontend(self.lock_authority[0])
        self.sync_calls = 0
        self.fsync_calls = 0
        self.hold_checks = 0
        self.safe_halt_calls = 0
        self.final_unlink_attempted = False
        real_link = R.os.link
        real_unlink = R.os.unlink
        real_fsync_directory = R._fsync_directory
        real_verify_hold = R._verify_policy_release_hold
        real_path_lexists = R._path_lexists

        def sync() -> None:
            self.sync_calls += 1
            if failure == "sync" and self.sync_calls == 2:
                raise OSError("injected production sync failure")
            if (
                failure == "partial_entry_sync"
                and self.sync_calls == 1
            ):
                raise OSError("injected partial-entry sync failure")

        def fsync_directory(path: Path) -> None:
            self.fsync_calls += 1
            if (
                failure == "fsync_after_link"
                and self.fsync_calls == 1
            ):
                raise OSError("injected fsync after policy link")
            if (
                failure == "fsync_after_target_unlink"
                and self.fsync_calls == 2
            ):
                raise OSError("injected fsync after target unlink")
            real_fsync_directory(path)

        link_raised = False

        def link(
            source: Path,
            destination: Path,
            *,
            follow_symlinks: bool = True,
        ) -> None:
            nonlocal link_raised
            real_link(
                source,
                destination,
                follow_symlinks=follow_symlinks,
            )
            if (
                failure == "link_foreign_then_raise"
                and not link_raised
            ):
                link_raised = True
                real_unlink(destination)
                destination.write_bytes(
                    b"#!/bin/sh\nexit 0\n# foreign safety link\n"
                )
                destination.chmod(0o755)
                raise OSError(
                    "injected foreign post-link topology"
                )
            if failure == "link_performed_then_raise" and not link_raised:
                link_raised = True
                raise OSError(
                    "injected post-link pre-publication failure"
                )

        target_unlink_raised = False
        final_unlink_raised = False

        def unlink(path: Path) -> None:
            nonlocal target_unlink_raised, final_unlink_raised
            if (
                failure == "target_unlink_foreign_then_raise"
                and path == self.target
                and not target_unlink_raised
            ):
                target_unlink_raised = True
                real_unlink(path)
                path.write_bytes(
                    b"#!/bin/sh\nexit 0\n# foreign target unlink\n"
                )
                path.chmod(0o755)
                raise OSError(
                    "injected foreign post-target-unlink topology"
                )
            if (
                failure == "target_unlink_performed_then_raise"
                and path == self.target
                and not target_unlink_raised
            ):
                target_unlink_raised = True
                real_unlink(path)
                raise OSError(
                    "injected post-target-unlink pre-publication failure"
                )
            if (
                failure
                in {
                    "ambiguous_final_unlink_read",
                    "ambiguous_final_unlink_topology",
                }
                and path == self.hold
                and not self.target.exists()
            ):
                self.final_unlink_attempted = True
                if failure == "ambiguous_final_unlink_topology":
                    real_link(
                        self.hold,
                        self.target,
                        follow_symlinks=False,
                    )
                raise OSError(
                    "injected ambiguous final-unlink failure"
                )
            if (
                failure == "final_unlink_not_performed"
                and path == self.hold
                and not self.target.exists()
                and not final_unlink_raised
            ):
                final_unlink_raised = True
                self.final_unlink_attempted = True
                raise OSError(
                    "injected final-HOLD unlink failure"
                )
            if (
                failure == "final_unlink_performed_then_raise"
                and path == self.hold
                and not self.target.exists()
                and not final_unlink_raised
            ):
                final_unlink_raised = True
                real_unlink(path)
                raise OSError(
                    "injected final-unlink delivery failure"
                )
            real_unlink(path)

        def verify_hold() -> dict[str, Any]:
            self.hold_checks += 1
            if (
                failure == "pre_last_unlink"
                and self.hold_checks == 3
            ):
                raise R.RecoveryError(
                    "injected pre-last-unlink authority failure"
                )
            return real_verify_hold()

        def path_lexists(path: Path) -> bool:
            if failure == "entry_path_read" and path == self.target:
                raise OSError("injected entry pathname read failure")
            return real_path_lexists(path)

        def safe_halt(frontend: Any) -> None:
            self.safe_halt_calls += 1
            self.assertIs(frontend, self.frontend)
            self.assertFalse(frontend.released)
            raise self.RetainedLockHalt(
                "fixture retained frontend lock"
            )

        def capture_admin() -> dict[str, Any]:
            return copy.deepcopy(self.admin)

        with contextlib.ExitStack() as stack:
            stack.enter_context(
                mock.patch.object(
                    R,
                    "validate_repair_evidence",
                    return_value=copy.deepcopy(self.repair),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "verify_failure_provenance",
                    return_value={
                        "deinstall": self.data["deinstall"]
                    },
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "load_presenter_paths",
                    return_value=(),
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R.FrontendLock,
                    "acquire",
                    return_value=self.frontend,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "collect_gate_state",
                    side_effect=self._collect_gate_state,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "capture_admin_tree",
                    side_effect=capture_admin,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "verify_failure_unit_quiescent",
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "policy_identity",
                    side_effect=self._policy_identity,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "_systemctl_action",
                    side_effect=self._systemctl_action,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "service_states",
                    side_effect=self._service_states,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "verify_quarantine_services",
                    side_effect=self._verify_quarantine_services,
                )
            )
            stack.enter_context(
                mock.patch.object(R.os, "sync", side_effect=sync)
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "_fsync_directory",
                    side_effect=fsync_directory,
                )
            )
            stack.enter_context(
                mock.patch.object(R.os, "link", side_effect=link)
            )
            stack.enter_context(
                mock.patch.object(R.os, "unlink", side_effect=unlink)
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "_verify_policy_release_hold",
                    side_effect=verify_hold,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "_path_lexists",
                    side_effect=path_lexists,
                )
            )
            stack.enter_context(
                mock.patch.object(
                    R,
                    "_safe_halt_retaining_frontend_lock",
                    side_effect=safe_halt,
                )
            )
            self.quarantine = stack.enter_context(
                mock.patch.object(
                    R,
                    "ensure_quarantine",
                    wraps=R.ensure_quarantine,
                )
            )
            return R.run_finalize(
                self.options,
                self.evidence,
                self.runtime,
            )

    def _assert_exact_rollback(
        self,
        failure: str,
        *,
        authority: str,
        message: str,
    ) -> None:
        with self.assertRaisesRegex(Exception, message):
            self._invoke(failure)
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertEqual(self.target.read_bytes(), R.POLICY_RAW)
        self.assertTrue(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 1)
        self.assertEqual(self.safe_halt_calls, 0)
        self.assertTrue(all(not value for value in self.started.values()))
        self.assertEqual(self.quarantine.call_count, 1)
        self.assertEqual(
            self.quarantine.call_args.kwargs["classified_policy"]["kind"],
            authority,
        )
        self.assertEqual(
            self.options._quarantine_result["status"],
            "QUARANTINED",
        )

    def test_positive_production_finalize_removes_exact_inode(self) -> None:
        result = self._invoke()
        self.assertFalse(result["idempotent"])
        self.assertFalse(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertTrue(all(self.started.values()))
        self.assertTrue(self.frontend.released)
        self.assertEqual(self.frontend.release_calls, 1)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertTrue(self.evidence.sealed)

    def test_start_failure_restores_same_policy_inode(self) -> None:
        self._assert_exact_rollback(
            "start",
            authority="TARGET_AND_HOLD",
            message="service start failure",
        )

    def test_service_state_gate_restores_same_policy_inode(self) -> None:
        self._assert_exact_rollback(
            "service_state",
            authority="TARGET_AND_HOLD",
            message="final package-manager service state differs",
        )

    def test_postrelease_gate_restores_same_policy_inode(self) -> None:
        self._assert_exact_rollback(
            "postrelease_gate",
            authority="HOLD_ONLY",
            message="postrelease gate failure",
        )

    def test_repaired_gate_equality_restores_same_policy_inode(self) -> None:
        self._assert_exact_rollback(
            "repaired_gate_equality",
            authority="HOLD_ONLY",
            message="finalize release changed",
        )

    def test_postrelease_service_gate_restores_same_inode(self) -> None:
        self._assert_exact_rollback(
            "postrelease_service_state",
            authority="HOLD_ONLY",
            message="post-policy-release service state differs",
        )

    def test_boundary_evidence_failure_restores_same_inode(self) -> None:
        self._assert_exact_rollback(
            "evidence",
            authority="HOLD_ONLY",
            message="injected evidence failure",
        )

    def test_boundary_sync_failure_restores_same_inode(self) -> None:
        self._assert_exact_rollback(
            "sync",
            authority="HOLD_ONLY",
            message="injected production sync failure",
        )

    def test_pre_last_unlink_failure_restores_same_inode(self) -> None:
        self._assert_exact_rollback(
            "pre_last_unlink",
            authority="HOLD_ONLY",
            message="pre-last-unlink authority failure",
        )

    def test_fsync_after_link_uses_refreshed_authority(self) -> None:
        self._assert_exact_rollback(
            "fsync_after_link",
            authority="TARGET_AND_HOLD",
            message="fsync after policy link",
        )

    def test_fsync_after_target_unlink_uses_refreshed_authority(self) -> None:
        self._assert_exact_rollback(
            "fsync_after_target_unlink",
            authority="HOLD_ONLY",
            message="fsync after target unlink",
        )

    def test_link_performed_then_raise_is_reclassified_exactly(self) -> None:
        self._assert_exact_rollback(
            "link_performed_then_raise",
            authority="TARGET_AND_HOLD",
            message="post-link pre-publication failure",
        )

    def test_target_unlink_then_raise_is_reclassified_exactly(self) -> None:
        self._assert_exact_rollback(
            "target_unlink_performed_then_raise",
            authority="HOLD_ONLY",
            message="post-target-unlink pre-publication failure",
        )

    def test_final_hold_unlink_failure_rolls_back_exact_hold(self) -> None:
        self._assert_exact_rollback(
            "final_unlink_not_performed",
            authority="HOLD_ONLY",
            message="final-HOLD unlink failure",
        )
        self.assertEqual(
            self.options._irreversible_unlink_resolution["status"],
            "ROLLBACK_EXACT_HOLD",
        )

    def test_target_only_entry_read_fault_rolls_back_under_lock(
        self,
    ) -> None:
        self._assert_exact_rollback(
            "entry_service_read",
            authority="TARGET_ONLY",
            message="entry quarantine service read failure",
        )

    def _assert_foreign_transition_retains_lock(
        self,
        failure: str,
        *,
        original_path: Path,
        foreign_path: Path,
        authority: str,
    ) -> None:
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke(failure)
        self.assertTrue(original_path.exists())
        self.assertTrue(foreign_path.exists())
        self.assertEqual(
            original_path.stat().st_ino,
            self.original_inode,
        )
        self.assertNotEqual(
            foreign_path.stat().st_ino,
            self.original_inode,
        )
        self.assertEqual(original_path.read_bytes(), R.POLICY_RAW)
        self.assertIn(b"foreign", foreign_path.read_bytes())
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 1)
        self.assertEqual(
            self.quarantine.call_args.kwargs[
                "classified_policy"
            ]["kind"],
            authority,
        )
        self.assertEqual(
            self.options._quarantine_result["status"],
            "QUARANTINE_INCOMPLETE",
        )
        self.assertTrue(self.options._frontend_lock_retained)
        self.assertTrue(all(not value for value in self.started.values()))

    def test_foreign_safety_link_topology_retains_frontend_lock(
        self,
    ) -> None:
        self._assert_foreign_transition_retains_lock(
            "link_foreign_then_raise",
            original_path=self.target,
            foreign_path=self.hold,
            authority="TARGET_ONLY",
        )

    def test_foreign_target_unlink_topology_retains_frontend_lock(
        self,
    ) -> None:
        self._assert_foreign_transition_retains_lock(
            "target_unlink_foreign_then_raise",
            original_path=self.hold,
            foreign_path=self.target,
            authority="TARGET_AND_HOLD",
        )

    def test_incomplete_quarantine_retains_frontend_lock(self) -> None:
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke("rollback_service_incomplete")
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertTrue(self.options._frontend_lock_retained)
        self.assertEqual(
            self.options._quarantine_result["status"],
            "QUARANTINE_INCOMPLETE",
        )

    def _prepare_exact_partial_entry(self, shape: str) -> None:
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.options._rollback_authorized = False
        self.options._irreversible_unlink_attempted = False
        if shape == "TARGET_AND_HOLD":
            os.link(self.target, self.hold)
        elif shape == "HOLD_ONLY":
            os.rename(self.target, self.hold)
        else:
            raise AssertionError(f"unknown partial shape: {shape}")

    def _assert_partial_entry_fault_rolls_back_under_lock(
        self,
        *,
        shape: str,
        failure: str,
        message: str,
    ) -> None:
        self._prepare_exact_partial_entry(shape)
        with self.assertRaisesRegex(Exception, message):
            self._invoke(failure)
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertEqual(self.target.read_bytes(), R.POLICY_RAW)
        self.assertTrue(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 1)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 0)
        self.assertEqual(self.quarantine.call_count, 1)
        self.assertEqual(
            self.quarantine.call_args.kwargs[
                "classified_policy"
            ]["kind"],
            shape,
        )
        self.assertEqual(
            self.options._quarantine_result["status"],
            "QUARANTINED",
        )

    def test_partial_entry_evidence_fault_rolls_back_under_lock(self) -> None:
        for shape in ("TARGET_AND_HOLD", "HOLD_ONLY"):
            with self.subTest(shape=shape):
                self._assert_partial_entry_fault_rolls_back_under_lock(
                    shape=shape,
                    failure="partial_entry_evidence",
                    message="partial-entry",
                )

    def test_partial_entry_sync_fault_rolls_back_under_lock(self) -> None:
        for shape in ("TARGET_AND_HOLD", "HOLD_ONLY"):
            with self.subTest(shape=shape):
                self._assert_partial_entry_fault_rolls_back_under_lock(
                    shape=shape,
                    failure="partial_entry_sync",
                    message="partial-entry sync failure",
                )

    def test_partial_entry_quarantine_fault_retains_lock(self) -> None:
        self._prepare_exact_partial_entry("HOLD_ONLY")
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke("rollback_service_incomplete")
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 1)
        self.assertEqual(
            self.options._quarantine_result["status"],
            "QUARANTINE_INCOMPLETE",
        )

    def test_foreign_partial_entry_retains_lock_without_mutation(
        self,
    ) -> None:
        self.hold.write_bytes(
            b"#!/bin/sh\nexit 0\n# foreign partial entry\n"
        )
        self.hold.chmod(0o755)
        foreign_inode = self.hold.stat().st_ino
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke("foreign_partial_entry")
        self.assertTrue(self.target.exists())
        self.assertTrue(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertEqual(self.hold.stat().st_ino, foreign_inode)
        self.assertNotEqual(foreign_inode, self.original_inode)
        self.assertEqual(self.target.read_bytes(), R.POLICY_RAW)
        self.assertIn(b"foreign", self.hold.read_bytes())
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertFalse(self.options._rollback_authorized)
        self.assertTrue(self.options._ambiguous_entry_topology)
        self.assertTrue(self.options._frontend_lock_retained)
        self.assertIn(
            "finalize-ambiguous-entry-topology.v1.json",
            self.evidence.records,
        )

    def test_foreign_hold_only_entry_retains_lock_without_mutation(
        self,
    ) -> None:
        original_guard = self.root / ".original-policy-inode"
        os.link(self.target, original_guard)
        self.target.unlink()
        self.hold.write_bytes(R.POLICY_RAW)
        self.hold.chmod(0o755)
        foreign_inode = self.hold.stat().st_ino
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke("foreign_hold_only_entry")
        self.assertFalse(self.target.exists())
        self.assertTrue(self.hold.exists())
        self.assertTrue(original_guard.exists())
        self.assertEqual(
            original_guard.stat().st_ino,
            self.original_inode,
        )
        self.assertEqual(original_guard.read_bytes(), R.POLICY_RAW)
        self.assertEqual(self.hold.stat().st_ino, foreign_inode)
        self.assertNotEqual(foreign_inode, self.original_inode)
        self.assertEqual(self.hold.read_bytes(), R.POLICY_RAW)
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertFalse(self.options._rollback_authorized)
        self.assertTrue(self.options._ambiguous_entry_topology)
        self.assertTrue(self.options._frontend_lock_retained)

    def test_entry_path_read_failure_retains_lock_without_mutation(
        self,
    ) -> None:
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke("entry_path_read")
        self.assertTrue(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.target.stat().st_ino, self.original_inode)
        self.assertEqual(self.target.read_bytes(), R.POLICY_RAW)
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertFalse(self.options._rollback_authorized)
        self.assertTrue(self.options._ambiguous_entry_topology)
        self.assertTrue(self.options._frontend_lock_retained)

    def _assert_ambiguous_final_unlink_retains_lock(
        self,
        failure: str,
        *,
        target_present: bool,
    ) -> None:
        with self.assertRaisesRegex(
            self.RetainedLockHalt,
            "retained frontend lock",
        ):
            self._invoke(failure)
        self.assertEqual(self.target.exists(), target_present)
        self.assertTrue(self.hold.exists())
        if target_present:
            self.assertEqual(
                self.target.stat().st_ino,
                self.hold.stat().st_ino,
            )
        self.assertFalse(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 0)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 1)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertTrue(all(self.started.values()))
        self.assertFalse(self.options._rollback_authorized)
        self.assertTrue(self.options._irreversible_state_ambiguous)
        self.assertTrue(self.options._frontend_lock_retained)
        self.assertIn(
            "finalize-ambiguous-last-unlink.v1.json",
            self.evidence.records,
        )

    def test_ambiguous_final_unlink_read_retains_frontend_lock(
        self,
    ) -> None:
        self._assert_ambiguous_final_unlink_retains_lock(
            "ambiguous_final_unlink_read",
            target_present=False,
        )

    def test_ambiguous_final_unlink_topology_retains_frontend_lock(
        self,
    ) -> None:
        self._assert_ambiguous_final_unlink_retains_lock(
            "ambiguous_final_unlink_topology",
            target_present=True,
        )

    def test_postcommit_evidence_failure_does_not_fabricate_policy(self) -> None:
        with self.assertRaisesRegex(
            OSError,
            "injected evidence failure",
        ):
            self._invoke("postcommit_evidence")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertTrue(self.frontend.released)

    def test_final_unlink_then_raise_does_not_fabricate_policy(self) -> None:
        with self.assertRaisesRegex(
            OSError,
            "final-unlink delivery failure",
        ):
            self._invoke("final_unlink_performed_then_raise")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertTrue(self.options._finalization_committed)
        self.assertTrue(self.frontend.released)

    def test_idempotent_finalize_has_no_policy_mutation(self) -> None:
        self.target.unlink()
        for unit in self.started:
            self.started[unit] = True
        result = self._invoke()
        self.assertTrue(result["idempotent"])
        self.assertFalse(result["mutation_performed"])
        self.assertFalse(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertEqual(self.quarantine.call_count, 0)

    def test_policy_absent_entry_read_fault_remains_observation_only(
        self,
    ) -> None:
        self.target.unlink()
        with self.assertRaisesRegex(
            R.RecoveryError,
            "absent-entry service read failure",
        ):
            self._invoke("absent_entry_service_read")
        self.assertFalse(self.target.exists())
        self.assertFalse(self.hold.exists())
        self.assertTrue(self.options._policy_absent_at_entry)
        self.assertFalse(self.options._entry_topology_ambiguous)
        self.assertFalse(self.options._rollback_authorized)
        self.assertEqual(self.quarantine.call_count, 0)
        self.assertTrue(self.frontend.released)
        self.assertEqual(self.frontend.abort_calls, 1)
        self.assertEqual(self.frontend.release_calls, 0)
        self.assertEqual(self.safe_halt_calls, 0)

    def test_transition_signal_masks_cover_mutation_and_publish(self) -> None:
        source = inspect.getsource(R.run_finalize)
        link = source.index("os.link(")
        linked_publish = source.index(
            "options._rollback_policy_authority = "
            "target_and_hold_authority"
        )
        target_unlink = source.index("os.unlink(POLICY_TARGET)")
        hold_publish = source.index(
            "options._rollback_policy_authority = hold_only_authority"
        )
        self.assertLess(
            source.rfind("signal.pthread_sigmask(", 0, link),
            link,
        )
        self.assertLess(link, linked_publish)
        self.assertLess(
            source.rfind("signal.pthread_sigmask(", 0, target_unlink),
            target_unlink,
        )
        self.assertLess(target_unlink, hold_publish)
        self.assertGreaterEqual(
            source.count("_reattest_transition_rollback_authority("),
            2,
        )
        halt_source = inspect.getsource(
            R._safe_halt_retaining_frontend_lock
        )
        self.assertIn("signal.pthread_sigmask(", halt_source)
        self.assertIn("FINAL_UNLINK_BLOCKED_SIGNALS", halt_source)
        self.assertIn("signal.SIGSTOP", halt_source)


class LockAuthorityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.expected = {
            "device": os.makedev(8, 1),
            "inode": 12345,
            "path": "/var/lib/dpkg/lock-frontend",
        }
        self.record = {
            "access": "WRITE",
            "blocked": False,
            "device": self.expected["device"],
            "end": "EOF",
            "inode": self.expected["inode"],
            "lock_id": 7,
            "pid": 4242,
            "scope": "ADVISORY",
            "start": "0",
            "type": "POSIX",
        }

    def test_proc_lock_parser_and_exact_owner_positive(self) -> None:
        raw = b"7: POSIX  ADVISORY  WRITE 4242 08:01:12345 0 EOF\n"
        records = R.parse_proc_locks(raw)
        self.assertEqual(records, [self.record])
        self.assertEqual(
            R.validate_lock_holder(
                self.expected,
                pid=4242,
                pidfd_alive=True,
                records=records,
            ),
            self.record,
        )

    def test_dead_holder_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "not alive"):
            R.validate_lock_holder(
                self.expected,
                pid=4242,
                pidfd_alive=False,
                records=[self.record],
            )

    def test_substituted_holder_rejected(self) -> None:
        substituted = {**self.record, "pid": 4343}
        with self.assertRaisesRegex(R.RecoveryError, "owner differs"):
            R.validate_lock_holder(
                self.expected,
                pid=4242,
                pidfd_alive=True,
                records=[substituted],
            )

    def test_second_same_inode_owner_rejected(self) -> None:
        second = {**self.record, "lock_id": 8, "pid": 4343}
        with self.assertRaisesRegex(R.RecoveryError, "owner differs"):
            R.validate_lock_holder(
                self.expected,
                pid=4242,
                pidfd_alive=True,
                records=[self.record, second],
            )

    def test_owner_extra_field_and_boolean_pid_rejected(self) -> None:
        for substituted in (
            {**self.record, "unexpected": "field"},
            {**self.record, "pid": True},
        ):
            with self.subTest(substituted=substituted):
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "owner differs",
                ):
                    R.validate_lock_holder(
                        self.expected,
                        pid=4242,
                        pidfd_alive=True,
                        records=[substituted],
                    )

    @unittest.skipUnless(
        sys.platform.startswith("linux") and os.geteuid() == 0,
        "real lock-owner fixture requires Linux root",
    )
    def test_real_holder_pid_owns_temp_lock(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-lock-owner-"
        ) as raw:
            lock_path = Path(raw) / "lock-frontend"
            lock_path.write_bytes(b"")
            lock_path.chmod(0o640)
            descriptor = os.open(
                lock_path,
                os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
            )
            try:
                authority = R._lock_identity(lock_path, descriptor)
            finally:
                os.close(descriptor)
            with patched_constants(
                {
                    "FRONTEND_LOCK_PATH": lock_path,
                    "LOCK_PATHS": (lock_path,),
                }
            ):
                token = R.FrontendLock.acquire((authority,))
                try:
                    proof = token.reattest()
                    self.assertEqual(proof["owner"]["pid"], token.pid)
                finally:
                    if not token.released:
                        token.release()


class FrontendLockLifecycleTests(unittest.TestCase):
    def test_bounded_reap_kills_stopped_child_without_blocking(self) -> None:
        with mock.patch.object(
            R,
            "_waitpid_until",
            side_effect=(None, (4242, 9)),
        ), mock.patch.object(
            R.os,
            "kill",
        ) as kill:
            wait_status, forced = R._bounded_reap_child(
                4242,
                graceful_seconds=5,
                kill_seconds=5,
                label="stopped fixture",
            )
        self.assertEqual(wait_status, 9)
        self.assertTrue(forced)
        kill.assert_called_once_with(4242, R.signal.SIGKILL)

    def test_bounded_reap_rejects_d_state_like_child(self) -> None:
        with mock.patch.object(
            R,
            "_waitpid_until",
            side_effect=(None, None),
        ), mock.patch.object(
            R.os,
            "kill",
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "remained unreaped",
            ):
                R._bounded_reap_child(
                    4242,
                    graceful_seconds=5,
                    kill_seconds=5,
                    label="D-state fixture",
                )

    def test_acquire_pidfd_failure_uses_bounded_cleanup(self) -> None:
        lock = Path("/fixture/lock-frontend")
        authority = {
            "device": 2_049,
            "gid": 0,
            "inode": 80_000,
            "mode": 0o640,
            "nlink": 1,
            "path": str(lock),
            "rdev": 0,
            "size": 0,
            "uid": 0,
            "xattrs": [],
        }
        bounded = mock.Mock(return_value=(9, True))
        with patched_constants(
            {
                "FRONTEND_LOCK_PATH": lock,
                "LOCK_PATHS": (lock,),
            }
        ), mock.patch.object(
            R.os,
            "open",
            return_value=10,
        ), mock.patch.object(
            R.os,
            "close",
        ), mock.patch.object(
            R,
            "_lock_identity",
            return_value=authority,
        ), mock.patch.object(
            R.os,
            "pipe2",
            side_effect=((11, 12), (13, 14)),
            create=True,
        ), mock.patch.object(
            R.os,
            "fork",
            return_value=4242,
        ), mock.patch.object(
            R.os,
            "pidfd_open",
            side_effect=OSError("injected pidfd failure"),
            create=True,
        ), mock.patch.object(
            R,
            "_bounded_reap_child",
            bounded,
        ):
            with self.assertRaisesRegex(OSError, "pidfd failure"):
                R.FrontendLock.acquire((authority,))
        bounded.assert_called_once()
        self.assertEqual(
            bounded.call_args.kwargs["label"],
            "frontend lock acquire cleanup",
        )

    def test_abort_timeout_is_bounded_and_marks_token_released(self) -> None:
        token = R.FrontendLock(
            expected={},
            all_authority=(),
            pid=4242,
            pidfd=15,
            control_fd=16,
            status_fd=17,
        )
        with mock.patch.object(
            R,
            "_write_pipe_all",
        ), mock.patch.object(
            R.os,
            "close",
        ), mock.patch.object(
            R,
            "_bounded_reap_child",
            side_effect=R.RecoveryError("D-state abort fixture"),
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "D-state abort",
            ):
                token.abort()
        self.assertTrue(token.released)
        self.assertEqual(token.pidfd, -1)

    def test_release_stopped_after_released_is_not_success(self) -> None:
        token = R.FrontendLock(
            expected={},
            all_authority=(),
            pid=4242,
            pidfd=15,
            control_fd=16,
            status_fd=17,
        )
        with mock.patch.object(
            token,
            "reattest",
            return_value={"status": "FIXTURE"},
        ), mock.patch.object(
            R,
            "_write_pipe_all",
        ), mock.patch.object(
            R,
            "_read_line",
            return_value=b"RELEASED\n",
        ), mock.patch.object(
            R.os,
            "close",
        ), mock.patch.object(
            R,
            "_bounded_reap_child",
            return_value=(9, True),
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "lock-holder exit",
            ):
                token.release()
        self.assertTrue(token.released)
        self.assertEqual(token.pidfd, -1)

    def test_frontend_lock_source_has_no_blocking_waitpid(self) -> None:
        source = inspect.getsource(R.FrontendLock)
        self.assertNotIn("waitpid(", source)
        self.assertNotIn("os.waitpid(", inspect.getsource(R._bounded_reap_child))

    def test_holder_masks_signals_and_retains_on_control_loss(self) -> None:
        source = inspect.getsource(R._lock_holder_child)
        mask = source.index("signal.pthread_sigmask(")
        close_children = source.index("_close_child_descriptors(")
        acquire = source.index("fcntl.lockf(")
        ready = source.index('b"READY\\n"')
        read = source.index("command = os.read(")
        release = source.index("fcntl.LOCK_UN")
        self.assertLess(mask, close_children)
        self.assertLess(close_children, acquire)
        self.assertLess(acquire, ready)
        self.assertLess(ready, read)
        self.assertLess(read, release)
        self.assertIn("FINAL_UNLINK_BLOCKED_SIGNALS", source)
        self.assertIn('if command != b"R":', source)
        self.assertGreaterEqual(
            source.count("_retain_lock_holder_until_sigkill()"),
            2,
        )
        retain = inspect.getsource(
            R._retain_lock_holder_until_sigkill
        )
        self.assertIn("while True:", retain)
        self.assertIn("except BaseException:", retain)
        self.assertIn("signal.pause()", retain)


@unittest.skipUnless(
    sys.platform.startswith("linux")
    and os.geteuid() == 0
    and hasattr(os, "fork")
    and Path("/proc/self/fd").is_dir(),
    "production holder behavior requires Linux root and procfs",
)
class RealFrontendHolderBehaviorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(
            prefix="llp0151-real-holder-"
        )
        self.lock_path = Path(self.temporary.name) / "lock-frontend"
        self.lock_path.write_bytes(b"")
        self.lock_path.chmod(0o640)
        os.chown(self.lock_path, 0, 0)
        descriptor = os.open(
            self.lock_path,
            os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        try:
            self.expected = R._lock_identity(
                self.lock_path,
                descriptor,
            )
        finally:
            os.close(descriptor)
        self.constants = patched_constants(
            {"FRONTEND_LOCK_PATH": self.lock_path}
        )
        self.constants.__enter__()
        self.pid: int | None = None
        self.control_fd = -1
        self.status_fd = -1

    def tearDown(self) -> None:
        for descriptor_name in ("control_fd", "status_fd"):
            descriptor = getattr(self, descriptor_name)
            if descriptor >= 0:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
                setattr(self, descriptor_name, -1)
        if self.pid is not None:
            try:
                os.kill(self.pid, R.signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                R._bounded_reap_child(
                    self.pid,
                    graceful_seconds=0,
                    kill_seconds=5,
                    label="real holder fixture cleanup",
                    allow_already_reaped=True,
                )
            except (ChildProcessError, R.RecoveryError):
                pass
            self.pid = None
        self.constants.__exit__(None, None, None)
        self.temporary.cleanup()

    def _spawn_production_holder(self) -> None:
        control_read, control_write = os.pipe2(os.O_CLOEXEC)
        status_read, status_write = os.pipe2(os.O_CLOEXEC)
        pid = os.fork()
        if pid == 0:
            os.close(control_write)
            os.close(status_read)
            R._lock_holder_child(
                control_read,
                status_write,
                self.expected,
            )
            os._exit(126)
        os.close(control_read)
        os.close(status_write)
        self.pid = pid
        self.control_fd = control_write
        self.status_fd = status_read
        self.assertEqual(
            R._read_line(self.status_fd, timeout_seconds=10),
            b"READY\n",
        )

    def _assert_real_contender_blocked(self) -> None:
        descriptor = os.open(
            self.lock_path,
            os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        try:
            with self.assertRaises(OSError) as observed:
                R.fcntl.lockf(
                    descriptor,
                    R.fcntl.LOCK_EX | R.fcntl.LOCK_NB,
                )
            self.assertIn(
                observed.exception.errno,
                {errno.EACCES, errno.EAGAIN},
            )
        finally:
            os.close(descriptor)

    def _assert_real_contender_acquires(self) -> None:
        descriptor = os.open(
            self.lock_path,
            os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        try:
            R.fcntl.lockf(
                descriptor,
                R.fcntl.LOCK_EX | R.fcntl.LOCK_NB,
            )
            R.fcntl.lockf(descriptor, R.fcntl.LOCK_UN)
        finally:
            os.close(descriptor)

    def test_eof_and_all_catchable_signals_retain_until_sigkill(
        self,
    ) -> None:
        self._spawn_production_holder()
        self._assert_real_contender_blocked()
        os.close(self.control_fd)
        self.control_fd = -1
        assert self.pid is not None
        catchable = tuple(
            sorted(
                R.FINAL_UNLINK_BLOCKED_SIGNALS,
                key=int,
            )
        )
        self.assertEqual(
            set(catchable),
            set(R.signal.valid_signals())
            - {R.signal.SIGKILL, R.signal.SIGSTOP},
        )
        for value in catchable:
            os.kill(self.pid, value)
        observed, wait_status = os.waitpid(self.pid, os.WNOHANG)
        self.assertEqual((observed, wait_status), (0, 0))
        self._assert_real_contender_blocked()
        os.kill(self.pid, R.signal.SIGKILL)
        result = R._waitpid_until(
            self.pid,
            R.time.monotonic() + 5,
        )
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(
            os.waitstatus_to_exitcode(result[1]),
            -int(R.signal.SIGKILL),
        )
        self.pid = None
        self._assert_real_contender_acquires()

    def test_exact_release_command_unlocks_and_exits_cleanly(self) -> None:
        self._spawn_production_holder()
        self._assert_real_contender_blocked()
        R._write_pipe_all(self.control_fd, b"R")
        os.close(self.control_fd)
        self.control_fd = -1
        self.assertEqual(
            R._read_line(self.status_fd, timeout_seconds=10),
            b"RELEASED\n",
        )
        assert self.pid is not None
        result = R._waitpid_until(
            self.pid,
            R.time.monotonic() + 5,
        )
        self.assertIsNotNone(result)
        assert result is not None
        self.assertEqual(os.waitstatus_to_exitcode(result[1]), 0)
        self.pid = None
        self._assert_real_contender_acquires()


@unittest.skipUnless(
    sys.platform.startswith("linux"),
    "sealed-fd runtime fixtures require Linux",
)
class LinuxMechanismTests(unittest.TestCase):
    def test_selection_memfd_is_write_sealed(self) -> None:
        raw = b"fixture:amd64 install\n"
        with patched_constants(
            {
                "INVERSE_SELECTION_SIZE": len(raw),
                "INVERSE_SELECTION_SHA256": sha(raw),
            }
        ):
            descriptor, identity = R.make_sealed_memfd(raw)
            try:
                self.assertEqual(identity["sha256"], sha(raw))
                with self.assertRaises(OSError):
                    os.write(descriptor, b"x")
            finally:
                os.close(descriptor)

    def test_missing_observed_memfd_seal_is_rejected(self) -> None:
        raw = b"fixture:amd64 install\n"
        original = R.fcntl.fcntl

        def altered_fcntl(
            descriptor: int,
            command: int,
            argument: int = 0,
        ) -> int:
            result = original(descriptor, command, argument)
            if command == R.fcntl.F_GET_SEALS:
                return result & ~R.fcntl.F_SEAL_WRITE
            return result

        with patched_constants(
            {
                "INVERSE_SELECTION_SIZE": len(raw),
                "INVERSE_SELECTION_SHA256": sha(raw),
            }
        ), mock.patch.object(
            R.fcntl,
            "fcntl",
            side_effect=altered_fcntl,
        ):
            with self.assertRaisesRegex(
                R.RecoveryError,
                "write-sealed",
            ):
                R.make_sealed_memfd(raw)

    @unittest.skipUnless(
        os.geteuid() == 0,
        "same-fd executable fixture requires Linux root",
    )
    def test_pinned_executable_locator_substitution_rejected(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-pinned-executable-"
        ) as raw:
            path = Path(raw) / "tool"
            source = Path("/usr/bin/true")
            shutil.copyfile(source, path)
            path.chmod(0o755)
            expected = path.read_bytes()
            with patched_constants(
                {
                    "PINNED_EXECUTABLES": {
                        str(path): {
                            "size": len(expected),
                            "sha256": sha(expected),
                        }
                    }
                }
            ):
                executable = R.PinnedExecutable.open(str(path))
                try:
                    replacement = path.with_name("replacement")
                    replacement.write_bytes(expected)
                    replacement.chmod(0o755)
                    os.replace(replacement, path)
                    with self.assertRaisesRegex(
                        R.RecoveryError,
                        "pinned executable changed",
                    ):
                        executable.reattest()
                finally:
                    executable.close()


class ModeAndBoundaryTests(unittest.TestCase):
    def test_full_blockable_signal_set_is_used_for_last_unlink(self) -> None:
        self.assertEqual(
            R.FINAL_UNLINK_BLOCKED_SIGNALS,
            frozenset(
                value
                for value in R.signal.valid_signals()
                if value not in {R.signal.SIGKILL, R.signal.SIGSTOP}
            ),
        )

    def test_repair_terminal_quarantine_is_proved_under_lock(self) -> None:
        source = inspect.getsource(R.run_repair)
        release = source.index("release = frontend.release()")
        for required in (
            "terminal_policy = verify_exact_policy()",
            "terminal_states = verify_quarantine_services(",
            "terminal_owner = frontend.reattest()",
            '"terminal-quarantine-under-lock.v1.json"',
            '"status": "PASS_UNDER_FRONTEND_LOCK"',
        ):
            self.assertLess(source.index(required), release)
        self.assertNotRegex(
            source,
            r"(?m)^\s*mutation_started\s*=",
        )

    def test_policy_absent_flag_precedes_fallible_service_read(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-entry-mode-"
        ) as raw:
            root = Path(raw)
            options = argparse.Namespace(mode="finalize")
            runtime = types.SimpleNamespace(systemctl=object())
            with patched_constants(
                {
                    "POLICY_TARGET": root / "policy-rc.d",
                    "POLICY_HOLD": root / ".policy-held",
                }
            ), mock.patch.object(
                R,
                "service_states",
                side_effect=R.RecoveryError("injected service read"),
            ):
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "injected service read",
                ):
                    R._classify_finalize_entry(options, runtime, object())
            self.assertTrue(options._policy_absent_at_entry)
            self.assertFalse(R.failure_requires_quarantine(options))

    def test_finalize_acquires_frontend_before_entry_classification(
        self,
    ) -> None:
        source = inspect.getsource(R.run_finalize)
        repair = source.index("validate_repair_evidence")
        authority = source.index("_set_runtime_lock_authority")
        acquire = source.index("FrontendLock.acquire")
        classify = source.index("_classify_finalize_entry")
        self.assertLess(repair, authority)
        self.assertLess(authority, acquire)
        self.assertLess(acquire, classify)

    def test_postrelease_gate_precedes_irreversible_boundary(self) -> None:
        source = inspect.getsource(R.run_finalize)
        postgate = source.index('phase="post-policy-release"')
        boundary = source.index("DURABLE_IRREVERSIBLE_BOUNDARY")
        last_unlink = source.index("os.unlink(POLICY_HOLD)")
        committed = source.index("options._finalization_committed = True")
        self.assertLess(postgate, boundary)
        self.assertLess(boundary, last_unlink)
        self.assertLess(last_unlink, committed)
        for required in (
            "_validate_repaired_gate_equality(before, after)",
            "_record_finalize_invocation_graph(",
            "frontend.reattest()",
            "_require_admin_repair_identity(admin_after, repair)",
        ):
            self.assertIn(required, source)

    def test_missing_exact_policy_inode_is_not_overclaimed(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-quarantine-incomplete-"
        ) as raw:
            root = Path(raw)
            source_path = root / "source-policy"
            target_path = root / "policy-rc.d"
            hold_path = root / ".policy-held"
            source_path.write_bytes(R.POLICY_RAW)
            source_path.chmod(0o755)
            source_stat = source_path.stat()

            def fake_identity(
                path: Path,
                *,
                admitted_nlinks: tuple[int, ...] = (1,),
            ) -> dict[str, Any]:
                metadata = path.stat()
                self.assertIn(metadata.st_nlink, admitted_nlinks)
                content = path.read_bytes()
                return {
                    "device": metadata.st_dev,
                    "gid": 0,
                    "inode": metadata.st_ino,
                    "mode": 0o755,
                    "mtime_ns": metadata.st_mtime_ns,
                    "nlink": metadata.st_nlink,
                    "path": str(path),
                    "sha256": sha(content),
                    "size": len(content),
                    "uid": 0,
                    "xattrs": [],
                }

            values = {
                "POLICY_SOURCE": source_path,
                "POLICY_TARGET": target_path,
                "POLICY_HOLD": hold_path,
                "POLICY_SOURCE_DEVICE": source_stat.st_dev,
                "POLICY_SOURCE_INODE": source_stat.st_ino,
                "POLICY_TARGET_DEVICE": source_stat.st_dev,
                "POLICY_TARGET_INODE": source_stat.st_ino + 999_999,
            }
            runtime = types.SimpleNamespace(systemctl=object())
            with patched_constants(values), mock.patch.object(
                R,
                "_systemctl_action",
            ), mock.patch.object(
                R,
                "verify_quarantine_services",
                return_value=R.QUARANTINE_SERVICE_STATES,
            ), mock.patch.object(
                R,
                "policy_identity",
                side_effect=fake_identity,
            ), mock.patch.object(
                R,
                "read_stable_regular",
                return_value=(R.POLICY_RAW, object(), ()),
            ), mock.patch.object(
                R.os,
                "fchown",
            ), mock.patch.object(
                R,
                "_fsync_directory",
            ):
                result = R.ensure_quarantine(runtime, None)
            self.assertEqual(result["status"], "QUARANTINE_INCOMPLETE")
            self.assertFalse(result["policy_exact"])
            self.assertTrue(target_path.exists())

    def test_classified_hold_race_never_fabricates_policy(self) -> None:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-classified-hold-race-"
        ) as raw:
            root = Path(raw)
            target = root / "policy-rc.d"
            hold = root / ".policy-held"
            classified = {
                "held": {
                    "device": 1,
                    "inode": 2,
                    "path": str(hold),
                },
                "kind": "HOLD_ONLY",
            }
            runtime = types.SimpleNamespace(systemctl=object())
            with patched_constants(
                {
                    "POLICY_TARGET": target,
                    "POLICY_HOLD": hold,
                }
            ), mock.patch.object(
                R,
                "_systemctl_action",
            ), mock.patch.object(
                R,
                "verify_quarantine_services",
                return_value=R.QUARANTINE_SERVICE_STATES,
            ):
                result = R.ensure_quarantine(
                    runtime,
                    None,
                    classified_policy=classified,
                )
            self.assertFalse(target.exists())
            self.assertFalse(hold.exists())
            self.assertFalse(result["policy_exact"])
            self.assertEqual(result["status"], "QUARANTINE_INCOMPLETE")
            self.assertTrue(
                any(
                    "classified hold-only rollback state changed" in error
                    for error in result["errors"]
                )
            )


class InvocationAndStaticTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = synthetic_contract()
        self.patch = patched_constants(self.data["constants"])
        self.patch.__enter__()

    def tearDown(self) -> None:
        self.patch.__exit__(None, None, None)

    def test_exact_dpkg_invocation_graph_positive(self) -> None:
        verify = ("/usr/bin/dpkg", "--verify", *self.data["names"])
        audit = R.AUDIT_ARGV
        profiles = {
            "preflight": [audit, verify],
            "idempotent-repair": [audit, verify],
            "dirty-repair": [
                audit,
                verify,
                audit,
                verify,
                R.MUTATION_ARGV,
                audit,
                verify,
            ],
            "idempotent-finalize": [audit, verify],
            "quarantined-finalize": [
                audit,
                verify,
                audit,
                verify,
            ],
        }
        for profile, graph in profiles.items():
            with self.subTest(profile=profile):
                R.verify_dpkg_invocation_graph(
                    graph,
                    names=self.data["names"],
                    profile=profile,
                )

    def test_remove_invocation_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [
                    ("/usr/bin/dpkg", "--audit"),
                    ("/usr/bin/dpkg", "--remove", "p000"),
                ],
                names=self.data["names"],
                profile="preflight",
            )

    def test_configure_invocation_rejected(self) -> None:
        with self.assertRaises(R.RecoveryError):
            R.verify_dpkg_invocation_graph(
                [
                    ("/usr/bin/dpkg", "--audit"),
                    ("/usr/bin/dpkg", "--configure", "-a"),
                ],
                names=self.data["names"],
                profile="preflight",
            )

    def test_trigger_invocation_rejected(self) -> None:
        with self.assertRaises(R.RecoveryError):
            R.verify_dpkg_invocation_graph(
                [
                    ("/usr/bin/dpkg", "--audit"),
                    ("/usr/bin/dpkg", "--triggers-only", "p000"),
                ],
                names=self.data["names"],
                profile="preflight",
            )

    def test_missing_mutation_rejected(self) -> None:
        verify = ("/usr/bin/dpkg", "--verify", *self.data["names"])
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [
                    R.AUDIT_ARGV,
                    verify,
                    R.AUDIT_ARGV,
                    verify,
                    R.AUDIT_ARGV,
                    verify,
                ],
                names=self.data["names"],
                profile="dirty-repair",
            )

    def test_duplicate_invocation_rejected(self) -> None:
        verify = ("/usr/bin/dpkg", "--verify", *self.data["names"])
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [R.AUDIT_ARGV, verify, verify],
                names=self.data["names"],
                profile="preflight",
            )

    def test_reordered_invocation_rejected(self) -> None:
        verify = ("/usr/bin/dpkg", "--verify", *self.data["names"])
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [verify, R.AUDIT_ARGV],
                names=self.data["names"],
                profile="preflight",
            )

    def test_extra_invocation_rejected(self) -> None:
        verify = ("/usr/bin/dpkg", "--verify", *self.data["names"])
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [
                    R.AUDIT_ARGV,
                    verify,
                    ("/usr/bin/dpkg", "--audit"),
                ],
                names=self.data["names"],
                profile="preflight",
            )

    def test_missing_invocation_rejected(self) -> None:
        with self.assertRaisesRegex(R.RecoveryError, "sequence"):
            R.verify_dpkg_invocation_graph(
                [R.AUDIT_ARGV],
                names=self.data["names"],
                profile="preflight",
            )

    def test_source_contains_same_fd_and_sealing_mechanisms(self) -> None:
        source = CONTROLLER.read_text(encoding="utf-8")
        for required in (
            "os.execve(",
            "executable.descriptor",
            "F_ADD_SEALS",
            "F_GET_SEALS",
            "F_SEAL_WRITE",
            "FrontendLock.acquire(runtime.lock_authority)",
            "MUTATION_ARGV",
            "--no-triggers",
            "--set-selections",
            "DURABLE_IRREVERSIBLE_BOUNDARY",
            "PASS_UNDER_FRONTEND_LOCK",
            "finalize-invocation-claim.v1.json",
            "dpkg-admin-post-policy-release.v1.json",
            "FINAL_UNLINK_BLOCKED_SIGNALS",
            "signal.pthread_sigmask(",
            "_classify_final_unlink_state()",
            "options._irreversible_unlink_attempted = True",
            "options._rollback_authorized = False",
            "@ref LLP 0151#ubuntu-r4-presenter-superset-successor",
        ):
            self.assertIn(required, source)
        self.assertEqual(
            R.MUTATION_ARGV,
            (
                "/usr/bin/dpkg",
                "--no-triggers",
                "--set-selections",
            ),
        )
        self.assertNotIn(
            "/var/cache/expose-build",
            inspect.getsource(R.validate_protected_directory),
        )
        self.assertNotIn(
            "_synthetic_query_authority_from_gate",
            source,
        )

    def test_fixture_umask_and_unknown_arguments_are_explicit(self) -> None:
        self.assertEqual(FIXTURE_UMASK, 0o077)
        self.assertIn("os.umask(FIXTURE_UMASK)", inspect.getsource(main))
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                fixture_parser().parse_args(["--unknown-fixture-option"])

    def test_python_runtime_record_positive(self) -> None:
        record = synthetic_python_runtime_record()
        self.assertEqual(
            R._validate_python_runtime_record(record),
            record,
        )
        self.assertEqual(
            CONTROLLER.read_bytes().splitlines()[0],
            b"#!/usr/bin/python3.12 -IS",
        )

    def test_python_runtime_path_substitutions_rejected(self) -> None:
        for key in ("sys_executable", "proc_self_exe"):
            with self.subTest(key=key):
                record = synthetic_python_runtime_record()
                record[key] = "/usr/bin/python3"
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "runtime record",
                ):
                    R._validate_python_runtime_record(record)

    def test_python_runtime_flag_substitutions_rejected(self) -> None:
        for key in (
            "ignore_environment",
            "isolated",
            "no_site",
            "no_user_site",
            "safe_path",
        ):
            with self.subTest(key=key):
                record = synthetic_python_runtime_record()
                record["flags"][key] = False
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "runtime record",
                ):
                    R._validate_python_runtime_record(record)
        record = synthetic_python_runtime_record()
        record["flags"]["isolated"] = True
        with self.assertRaisesRegex(
            R.RecoveryError,
            "runtime record",
        ):
            R._validate_python_runtime_record(record)

    def test_python_runtime_identity_substitutions_rejected(self) -> None:
        for key, value in (
            ("path", "/usr/bin/python3"),
            ("size", 8_020_927),
            ("sha256", "0" * 64),
            ("mode", 0o775),
            ("nlink", 2),
        ):
            with self.subTest(key=key):
                record = synthetic_python_runtime_record()
                record["identity"][key] = value
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "runtime identity",
                ):
                    R._validate_python_runtime_record(record)
        record = synthetic_python_runtime_record()
        record["identity"]["unexpected"] = "field"
        with self.assertRaisesRegex(
            R.RecoveryError,
            "runtime identity",
        ):
            R._validate_python_runtime_record(record)

    def test_waitpid_deadline_does_not_fall_back_to_blocking_wait(self) -> None:
        with mock.patch.object(
            R.os,
            "waitpid",
            return_value=(0, 0),
        ) as waitpid, mock.patch.object(
            R.time,
            "monotonic",
            side_effect=(10.0, 10.5, 11.0),
        ), mock.patch.object(
            R.time,
            "sleep",
        ):
            self.assertIsNone(R._waitpid_until(123, 11.0))
        self.assertEqual(
            [call.args for call in waitpid.call_args_list],
            [
                (123, R.os.WNOHANG),
                (123, R.os.WNOHANG),
                (123, R.os.WNOHANG),
            ],
        )
        self.assertNotIn(
            "os.waitpid(pid, 0)",
            inspect.getsource(R.run_pinned),
        )

    def test_repair_transaction_semantic_join_positive(self) -> None:
        validate_synthetic_repair_transaction(
            synthetic_repair_transaction(self.data)
        )

    def test_repair_transaction_numeric_type_confusion_rejected(
        self,
    ) -> None:
        def graph_count_float(bundle: dict[str, Any]) -> None:
            graph = bundle["command_graph"]
            graph["count"] = float(graph["count"])
            bundle["manifested_raw"]["command-graph.v1.json"] = (
                R.canonical_bytes(graph)
            )

        def command_returncode_float(bundle: dict[str, Any]) -> None:
            graph = bundle["command_graph"]
            record = graph["commands"][0]
            record["returncode"] = float(record["returncode"])
            bundle["manifested_raw"][
                f"{record['label']}.result.v1.json"
            ] = R.canonical_bytes(record)
            bundle["manifested_raw"]["command-graph.v1.json"] = (
                R.canonical_bytes(graph)
            )

        def mutation_returncode_false(bundle: dict[str, Any]) -> None:
            record = bundle["mutation_result"]
            record["returncode"] = False
            bundle["manifested_raw"][
                "dpkg-set-selections.result.v1.json"
            ] = R.canonical_bytes(record)
            bundle["manifested_raw"]["command-graph.v1.json"] = (
                R.canonical_bytes(bundle["command_graph"])
            )

        def memfd_size_float(bundle: dict[str, Any]) -> None:
            record = bundle["memfd_record"]
            record["size"] = float(record["size"])
            bundle["mutation_armed"]["input"]["size"] = record["size"]
            bundle["manifested_raw"]["selection-memfd.v1.json"] = (
                R.canonical_bytes(record)
            )
            bundle["manifested_raw"]["mutation-armed.v1.json"] = (
                R.canonical_bytes(bundle["mutation_armed"])
            )

        def memfd_seals_float(bundle: dict[str, Any]) -> None:
            record = bundle["memfd_record"]
            record["seals"] = float(record["seals"])
            bundle["mutation_armed"]["input"]["seals"] = record["seals"]
            bundle["manifested_raw"]["selection-memfd.v1.json"] = (
                R.canonical_bytes(record)
            )
            bundle["manifested_raw"]["mutation-armed.v1.json"] = (
                R.canonical_bytes(bundle["mutation_armed"])
            )

        def lock_release_exit_float(bundle: dict[str, Any]) -> None:
            record = bundle["lock_released"]
            record["holder_exit_code"] = float(
                record["holder_exit_code"]
            )
            bundle["manifested_raw"][
                "frontend-lock-released.v1.json"
            ] = R.canonical_bytes(record)

        cases = (
            ("command-graph-count-float", graph_count_float),
            ("command-returncode-float", command_returncode_float),
            ("mutation-returncode-false", mutation_returncode_false),
            ("memfd-size-float", memfd_size_float),
            ("memfd-seals-float", memfd_seals_float),
            ("lock-release-exit-float", lock_release_exit_float),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                bundle = synthetic_repair_transaction(self.data)
                mutate(bundle)
                with self.assertRaises(R.RecoveryError):
                    validate_synthetic_repair_transaction(bundle)

    def test_remanifested_command_family_semantic_lies_rejected(
        self,
    ) -> None:
        wrong_service = copy.deepcopy(
            R.QUARANTINE_SERVICE_STATES[R.PACKAGE_UNITS[0]]
        )
        wrong_service["ActiveState"] = "active"
        wrong_failure = {
            "ActiveState": "inactive",
            "ControlGroup": "",
            "Job": "",
            "LoadState": "not-found",
            "MainPID": "1",
            "SubState": "dead",
        }
        wrong_auto = self.data["apt_auto"].replace(
            b"auto000\n",
            b"aaa000\n",
            1,
        )
        cases = (
            (
                "service",
                "service-initial-00",
                synthetic_systemd_show(wrong_service),
                None,
                None,
            ),
            (
                "quiescence",
                "failure-unit-initial",
                synthetic_systemd_show(wrong_failure),
                None,
                None,
            ),
            (
                "query",
                "dpkg-query-initial",
                self.data["target_query"],
                "initial",
                "query_sha256",
            ),
            (
                "trigger",
                "dpkg-trigger-query-initial",
                self.data["target_trigger"],
                "initial",
                "trigger_query_sha256",
            ),
            (
                "apt",
                "apt-mark-auto-initial",
                wrong_auto,
                "initial",
                "apt_auto_sha256",
            ),
            (
                "audit",
                "dpkg-audit-initial",
                b"injected audit output\n",
                None,
                None,
            ),
            (
                "verify",
                "dpkg-verify-initial",
                b"injected verify output\n",
                None,
                None,
            ),
            (
                "mutation",
                "dpkg-set-selections",
                b"injected mutation output\n",
                None,
                None,
            ),
            (
                "terminal-service",
                "service-terminal-00",
                synthetic_systemd_show(wrong_service),
                None,
                None,
            ),
        )
        for (
            family,
            label,
            stdout,
            gate_phase,
            gate_key,
        ) in cases:
            with self.subTest(family=family):
                bundle = synthetic_repair_transaction(self.data)
                remanifest_command_stdout(
                    bundle,
                    label=label,
                    stdout=stdout,
                    gate_phase=gate_phase,
                    gate_digest_key=gate_key,
                )
                with self.assertRaises(R.RecoveryError):
                    validate_synthetic_repair_transaction(bundle)

    def test_remanifested_nonempty_command_stderr_rejected(self) -> None:
        bundle = synthetic_repair_transaction(self.data)
        label = "dpkg-audit-initial"
        stderr = b"injected stderr\n"
        record = next(
            item
            for item in bundle["command_graph"]["commands"]
            if item["label"] == label
        )
        record["stderr_sha256"] = sha(stderr)
        bundle["manifested_raw"][f"{label}.stderr.bin"] = stderr
        bundle["manifested_raw"][f"{label}.result.v1.json"] = (
            R.canonical_bytes(record)
        )
        bundle["manifested_raw"]["command-graph.v1.json"] = (
            R.canonical_bytes(bundle["command_graph"])
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "command graph entry",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_terminal_lock_claim_rejected(self) -> None:
        bundle = synthetic_repair_transaction(self.data)
        remanifest_transaction_record(
            bundle,
            key="terminal_record",
            artifact="terminal-quarantine-under-lock.v1.json",
            mutate=lambda value: value["lock_owner"].__setitem__(
                "holder_pid",
                value["lock_owner"]["holder_pid"] + 1,
            ),
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "terminal quarantine/lock join",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_gate_digest_without_raw_join_rejected(
        self,
    ) -> None:
        bundle = synthetic_repair_transaction(self.data)
        name = "gate-armed.v1.json"
        gate = R._parse_canonical_json_bytes(
            bundle["manifested_raw"][name],
            name,
        )
        gate["status_sha256"] = "0" * 64
        bundle["manifested_raw"][name] = R.canonical_bytes(gate)
        with self.assertRaisesRegex(
            R.RecoveryError,
            "gate digest/raw join",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_lock_acquired_substitution_rejected(
        self,
    ) -> None:
        bundle = synthetic_repair_transaction(self.data)
        remanifest_transaction_record(
            bundle,
            key="lock_acquired",
            artifact="frontend-lock-acquired.v1.json",
            mutate=lambda value: value["owner"].__setitem__(
                "pid",
                value["holder_pid"] + 1,
            ),
        )
        self.assertEqual(
            bundle["_fixture_manifest"][
                "frontend-lock-acquired.v1.json"
            ]["sha256"],
            sha(
                bundle["manifested_raw"][
                    "frontend-lock-acquired.v1.json"
                ]
            ),
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "lock owner",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_mutation_records_substitution_rejected(
        self,
    ) -> None:
        cases = (
            (
                "mutation_armed",
                "mutation-armed.v1.json",
                lambda value: value["input"].__setitem__(
                    "sha256",
                    "0" * 64,
                ),
            ),
            (
                "mutation_result",
                "dpkg-set-selections.result.v1.json",
                lambda value: value.__setitem__("returncode", 1),
            ),
        )
        for key, artifact, mutate in cases:
            with self.subTest(key=key):
                bundle = synthetic_repair_transaction(self.data)
                remanifest_transaction_record(
                    bundle,
                    key=key,
                    artifact=artifact,
                    mutate=mutate,
                )
                self.assertEqual(
                    bundle["_fixture_manifest"][artifact]["sha256"],
                    sha(bundle["manifested_raw"][artifact]),
                )
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "mutation/input/result",
                ):
                    validate_synthetic_repair_transaction(bundle)

    def test_remanifested_lock_release_substitution_rejected(
        self,
    ) -> None:
        bundle = synthetic_repair_transaction(self.data)
        remanifest_transaction_record(
            bundle,
            key="lock_released",
            artifact="frontend-lock-released.v1.json",
            mutate=lambda value: value["postrelease_locks"].reverse(),
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "lock release",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_lock_authority_substitution_rejected(
        self,
    ) -> None:
        bundle = synthetic_repair_transaction(self.data)
        gate_record = {
            "lock_authority": copy.deepcopy(bundle["lock_authority"])
        }
        gate_record["lock_authority"][2]["mode"] = 0o666
        raw = R.canonical_bytes(gate_record)
        parsed = R._parse_canonical_json_bytes(
            raw,
            "gate-postrepair.v1.json",
        )
        bundle["lock_authority"] = parsed["lock_authority"]
        bundle["manifested_raw"]["gate-postrepair.v1.json"] = raw
        with self.assertRaisesRegex(
            R.RecoveryError,
            "lock authority record",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_command_graph_substitution_rejected(
        self,
    ) -> None:
        bundle = synthetic_repair_transaction(self.data)

        def reorder(value: dict[str, Any]) -> None:
            value["commands"][0], value["commands"][1] = (
                value["commands"][1],
                value["commands"][0],
            )

        remanifest_transaction_record(
            bundle,
            key="command_graph",
            artifact="command-graph.v1.json",
            mutate=reorder,
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "command graph entry",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_remanifested_controller_joins_rejected(self) -> None:
        cases = (
            (
                "mode",
                lambda value: value.__setitem__("mode", "finalize"),
            ),
            (
                "root",
                lambda value: value.__setitem__(
                    "evidence_root",
                    value["evidence_root"] + "-substituted",
                ),
            ),
            (
                "argv",
                lambda value: value["argv"].__setitem__(
                    2,
                    "finalize",
                ),
            ),
        )
        for label, mutate in cases:
            with self.subTest(label=label):
                bundle = synthetic_repair_transaction(self.data)
                remanifest_transaction_record(
                    bundle,
                    key="controller_record",
                    artifact="controller.v1.json",
                    mutate=mutate,
                )
                with self.assertRaisesRegex(
                    R.RecoveryError,
                    "controller/evidence-root join",
                ):
                    validate_synthetic_repair_transaction(bundle)

    def test_remanifested_invocation_profile_rejected(self) -> None:
        bundle = synthetic_repair_transaction(self.data)
        remanifest_transaction_record(
            bundle,
            key="invocation_claim",
            artifact="dpkg-invocation-claim.v1.json",
            mutate=lambda value: value.__setitem__(
                "profile",
                "idempotent-repair",
            ),
        )
        with self.assertRaisesRegex(
            R.RecoveryError,
            "invocation claim",
        ):
            validate_synthetic_repair_transaction(bundle)

    def test_finalize_rollback_precedes_frontend_lock_release(self) -> None:
        events: list[str] = []

        class FakeEvidence:
            def write_json(self, name: str, value: Any) -> None:
                del name, value
                events.append("evidence")

        class FakeFrontend:
            released = False

            def abort(self) -> None:
                events.append("release")
                self.released = True

        def quarantine(
            runtime: Any,
            evidence: Any,
            **kwargs: Any,
        ) -> dict[str, Any]:
            del kwargs
            del runtime, evidence
            events.append("quarantine")
            return {
                "errors": [],
                "policy": {"status": "EXACT"},
                "policy_exact": True,
                "service_states": R.QUARANTINE_SERVICE_STATES,
                "status": "QUARANTINED",
            }

        options = argparse.Namespace(
            mode="finalize",
            _rollback_authorized=True,
        )
        frontend = FakeFrontend()
        with mock.patch.object(
            R,
            "ensure_quarantine",
            side_effect=quarantine,
        ), mock.patch.object(
            R.os,
            "sync",
            side_effect=lambda: events.append("sync"),
        ):
            result = R._rollback_finalize_under_frontend_lock(
                options,
                FakeEvidence(),
                object(),
                frontend,
            )
        self.assertEqual(result["status"], "QUARANTINED")
        self.assertEqual(
            events,
            ["quarantine", "evidence", "sync", "release"],
        )
        self.assertTrue(options._quarantine_attempted)
        self.assertEqual(options._quarantine_result, result)

    def test_preflight_failure_path_is_observation_only(self) -> None:
        self.assertFalse(
            R.failure_requires_quarantine(
                argparse.Namespace(mode="preflight")
            )
        )

    def test_production_preflight_never_acquires_or_quarantines(self) -> None:
        contract = R.derive_selection_contract(
            self.data["deinstall"],
            self.data["dirty_query"],
            state="dirty",
        )
        gate = R.GateState(
            apt_auto=b"auto\n",
            apt_manual=b"manual\n",
            contract=contract,
            extended_states=b"extended\n",
            lock_authority=(),
            package_processes=(),
            path_snapshot={
                "path_count": 0,
                "records": [],
                "snapshot_sha256": sha(R.canonical_bytes([])),
            },
            query=self.data["dirty_query"],
            state="dirty",
            status=self.data["dirty_status"],
            status_old=self.data["original_status"],
            trigger_query=b"trigger\n",
        )
        verify_argv = (
            "/usr/bin/dpkg",
            "--verify",
            *self.data["names"],
        )
        runtime = types.SimpleNamespace(
            dpkg_invocations=[
                ("/usr/bin/dpkg", "--audit"),
                verify_argv,
            ]
        )

        class FakeEvidence:
            def __init__(self) -> None:
                self.records: list[str] = []

            def write_json(self, name: str, value: Any) -> None:
                del value
                self.records.append(name)

            def write(self, name: str, raw: bytes) -> None:
                del raw
                self.records.append(name)

            def seal(self) -> None:
                self.records.append("SEALED")

        evidence = FakeEvidence()
        options = argparse.Namespace(mode="preflight")
        with mock.patch.object(
            R,
            "verify_failure_provenance",
            return_value={"deinstall": self.data["deinstall"]},
        ), mock.patch.object(
            R,
            "load_presenter_paths",
            return_value=(),
        ), mock.patch.object(
            R,
            "collect_gate_state",
            return_value=gate,
        ), mock.patch.object(
            R,
            "capture_admin_tree",
            return_value={"status": "FIXTURE"},
        ), mock.patch.object(
            R.FrontendLock,
            "acquire",
            side_effect=AssertionError("preflight acquired lock-holder"),
        ), mock.patch.object(
            R,
            "ensure_quarantine",
            side_effect=AssertionError("preflight changed quarantine"),
        ):
            result = R.run_repair(options, evidence, runtime)
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["mutation_performed"])
        self.assertIn("preflight-complete.v1.json", evidence.records)
        self.assertFalse(
            R.failure_requires_quarantine(
                argparse.Namespace(mode="repair")
            )
        )
        self.assertFalse(
            R.failure_requires_quarantine(
                argparse.Namespace(mode="finalize")
            )
        )
        self.assertTrue(
            R.failure_requires_quarantine(
                argparse.Namespace(
                    mode="repair",
                    _rollback_authorized=True,
                )
            )
        )
        self.assertTrue(
            R.failure_requires_quarantine(
                argparse.Namespace(
                    mode="finalize",
                    _rollback_authorized=True,
                )
            )
        )
        self.assertFalse(
            R.failure_requires_quarantine(
                argparse.Namespace(
                    mode="finalize",
                    _finalization_committed=True,
                )
            )
        )
        self.assertFalse(
            R.failure_requires_quarantine(
                argparse.Namespace(
                    mode="finalize",
                    _policy_absent_at_entry=True,
                )
            )
        )

    def test_exact_json_identity_rejects_substituted_bytes(self) -> None:
        raw = R.canonical_bytes({"status": "PINNED"})
        metadata = types.SimpleNamespace(
            st_gid=0,
            st_mode=stat.S_IFREG | 0o600,
            st_nlink=1,
            st_uid=0,
        )
        with mock.patch.object(
            R,
            "read_stable_regular",
            return_value=(raw, metadata, ()),
        ):
            value, observed = R.read_exact_canonical_json(
                Path("/pinned.json"),
                size=len(raw),
                sha256=sha(raw),
            )
            self.assertEqual(value, {"status": "PINNED"})
            self.assertEqual(observed, raw)
            with self.assertRaisesRegex(
                R.RecoveryError,
                "exact JSON identity",
            ):
                R.read_exact_canonical_json(
                    Path("/pinned.json"),
                    size=len(raw),
                    sha256=sha(raw + b"x"),
                )

    def test_production_constants_exact(self) -> None:
        # Values are captured before setUp's synthetic patch.
        with patched_constants(self.data["constants"]):
            pass
        source = CONTROLLER.read_text(encoding="utf-8")
        for expected in (
            "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118",
            "28a00a026dfaab78ba2468becc45708571e80851a9588d72660fe84f481a5cd3",
            "7861f596b503c8e2570aa8573f4b7efdf93332ae84de4d0b4097229a64356e21",
            "7c874c3469813c5e03b05edd1b430e6558c7d4da9b09aed52faa94513681860c",
            "2bb399f0c01cfcfe41449b7a5c54a260d5bb0a06d873b5fa2e5680f64c4bd708",
            "066f6e8c30fa69753de106c029e329fd025a60f0c3da2fad3d7089ccdd2eea72",
            "ef9124ceffe54fd99ee078a7d0a7f134495468f1bb211a569eaf528a6589fe82",
            "bce7f2ea013a164eaa979bd52f4103acd5bfeabd45b107bf200699a43bcaf69f",
            "c607d4ba8ede6c87fd83ecc419b89a98cd03b3ce4df4364cdc132f6433366e82",
            "14dcfb82c8ddef8b670b1e422c6090c3ea460303d203d4ad7e9d9e95d3e7dc68",
            "66ef6f0b0cbec0af848e5617f29958b74b756fd343c73fca932f381f8dd04ec0",
            "3c9f15d4fe6dac89d12b91aae8d3a14dd0d3ede422abad883f2aff018b06d25d",
            "c438ffe73a91c9f4b898473b9e623a8d4dda412700fddd75d9c62dcb244afeac",
            "53b5ae521b4b1348a103a20d6b0ca04a5fa805ef6dfef07dda84dd29d9d47694",
        ):
            self.assertIn(expected, source)


class ExecutePreludeFailClosedTests(unittest.TestCase):
    class FakeEvidence:
        def __init__(
            self,
            root: Path,
            *,
            mode: str,
            fail_name: str | None = None,
        ) -> None:
            del root, mode
            self.fail_name = fail_name
            self.closed = False
            self.records: list[str] = []
            self.values: dict[str, Any] = {}

        def write_json(self, name: str, value: Any) -> None:
            if name == self.fail_name:
                raise OSError("injected Evidence write failure")
            self.records.append(name)
            self.values[name] = value

        def close(self) -> None:
            self.closed = True

    class FakeRuntime:
        def __init__(self) -> None:
            executable = types.SimpleNamespace(
                path=Path("/fixture/tool"),
                identity={"status": "FIXTURE"},
            )
            self.apt_mark = executable
            self.dpkg = executable
            self.dpkg_query = executable
            self.systemctl = executable
            self.closed = False

        def close(self) -> None:
            self.closed = True

    def _execute_in_absent_final_state(
        self,
        *,
        evidence_factory: Callable[..., Any],
        runtime_open: Callable[[], Any],
    ) -> tuple[int, argparse.Namespace, dict[str, mock.Mock]]:
        with tempfile.TemporaryDirectory(
            prefix="llp0151-final-prelude-"
        ) as raw:
            root = Path(raw)
            options = argparse.Namespace(
                evidence_root=Path(
                    "/var/lib/expose-llp0151-r4-restore/"
                    "20260727T000000Z-fixture-finalize"
                ),
                expected_controller_sha256="a" * 64,
                mode="finalize",
                repair_evidence_root=Path(
                    "/var/lib/expose-llp0151-r4-restore/"
                    "20260727T000000Z-fixture-repair"
                ),
            )
            mutators = {
                "ensure_quarantine": mock.Mock(
                    side_effect=AssertionError(
                        "prelude attempted quarantine"
                    )
                ),
                "run_finalize": mock.Mock(
                    side_effect=AssertionError(
                        "prelude entered finalization"
                    )
                ),
                "systemctl_action": mock.Mock(
                    side_effect=AssertionError(
                        "prelude attempted service mutation"
                    )
                ),
                "link": mock.Mock(
                    side_effect=AssertionError(
                        "prelude attempted policy link"
                    )
                ),
                "unlink": mock.Mock(
                    side_effect=AssertionError(
                        "prelude attempted policy unlink"
                    )
                ),
                "replace": mock.Mock(
                    side_effect=AssertionError(
                        "prelude attempted policy rename"
                    )
                ),
            }
            with patched_constants(
                {
                    "POLICY_TARGET": root / "policy-rc.d",
                    "POLICY_HOLD": root / ".policy-held",
                }
            ), mock.patch.object(
                R.sys,
                "platform",
                "linux",
            ), mock.patch.object(
                R.os,
                "geteuid",
                return_value=0,
            ), mock.patch.object(
                R,
                "verify_python_runtime",
                return_value=synthetic_python_runtime_record(),
            ), mock.patch.object(
                R,
                "validate_options",
            ), mock.patch.object(
                R,
                "verify_controller_self",
                return_value={"status": "FIXTURE"},
            ), mock.patch.object(
                R,
                "Evidence",
                side_effect=evidence_factory,
            ), mock.patch.object(
                R.Runtime,
                "open",
                side_effect=runtime_open,
            ), mock.patch.object(
                R,
                "ensure_quarantine",
                mutators["ensure_quarantine"],
            ), mock.patch.object(
                R,
                "run_finalize",
                mutators["run_finalize"],
            ), mock.patch.object(
                R,
                "_systemctl_action",
                mutators["systemctl_action"],
            ), mock.patch.object(
                R.os,
                "link",
                mutators["link"],
            ), mock.patch.object(
                R.os,
                "unlink",
                mutators["unlink"],
            ), mock.patch.object(
                R.os,
                "replace",
                mutators["replace"],
            ), mock.patch.object(
                R.os,
                "sync",
            ), contextlib.redirect_stderr(io.StringIO()):
                self.assertFalse(R.POLICY_TARGET.exists())
                self.assertFalse(R.POLICY_HOLD.exists())
                result = R.execute(options)
            return result, options, mutators

    def test_evidence_open_failure_on_absent_final_is_nonmutating(
        self,
    ) -> None:
        runtime_open = mock.Mock(
            side_effect=AssertionError(
                "runtime must not open after Evidence failure"
            )
        )
        result, options, mutators = self._execute_in_absent_final_state(
            evidence_factory=lambda *args, **kwargs: (_ for _ in ()).throw(
                OSError("injected Evidence open failure")
            ),
            runtime_open=runtime_open,
        )
        self.assertEqual(result, 2)
        self.assertFalse(options._rollback_authorized)
        runtime_open.assert_not_called()
        for mutation in mutators.values():
            mutation.assert_not_called()

    def test_runtime_open_failure_on_absent_final_is_nonmutating(
        self,
    ) -> None:
        evidence_instances: list[
            ExecutePreludeFailClosedTests.FakeEvidence
        ] = []

        def evidence_factory(
            root: Path,
            *,
            mode: str,
        ) -> ExecutePreludeFailClosedTests.FakeEvidence:
            value = self.FakeEvidence(root, mode=mode)
            evidence_instances.append(value)
            return value

        result, options, mutators = self._execute_in_absent_final_state(
            evidence_factory=evidence_factory,
            runtime_open=lambda: (_ for _ in ()).throw(
                OSError("injected Runtime open failure")
            ),
        )
        self.assertEqual(result, 2)
        self.assertFalse(options._rollback_authorized)
        self.assertEqual(len(evidence_instances), 1)
        self.assertTrue(evidence_instances[0].closed)
        for mutation in mutators.values():
            mutation.assert_not_called()

    def test_runtime_evidence_failure_on_absent_final_is_nonmutating(
        self,
    ) -> None:
        evidence_instances: list[
            ExecutePreludeFailClosedTests.FakeEvidence
        ] = []
        runtime = self.FakeRuntime()

        def evidence_factory(
            root: Path,
            *,
            mode: str,
        ) -> ExecutePreludeFailClosedTests.FakeEvidence:
            value = self.FakeEvidence(
                root,
                mode=mode,
                fail_name="runtime.v1.json",
            )
            evidence_instances.append(value)
            return value

        result, options, mutators = self._execute_in_absent_final_state(
            evidence_factory=evidence_factory,
            runtime_open=lambda: runtime,
        )
        self.assertEqual(result, 2)
        self.assertFalse(options._rollback_authorized)
        self.assertTrue(runtime.closed)
        self.assertTrue(evidence_instances[0].closed)
        self.assertIn(
            "failure.v1.json",
            evidence_instances[0].records,
        )
        for mutation in mutators.values():
            mutation.assert_not_called()

def run_real_copied_admindir(
    admindir: Path,
    deinstall_path: Path,
    dpkg: Path,
) -> dict[str, Any]:
    if not sys_platform_linux():
        raise RuntimeError("real copied-admindir rehearsal requires Linux")
    source_status = (admindir / "status").read_bytes()
    source_old = (admindir / "status-old").read_bytes()
    if (
        len(source_status) != R.CURRENT_STATUS_SIZE
        or sha(source_status) != R.CURRENT_STATUS_SHA256
        or len(source_old) != R.ORIGINAL_STATUS_OLD_SIZE
        or sha(source_old) != R.ORIGINAL_STATUS_OLD_SHA256
    ):
        raise RuntimeError("real copied admindir prestate differs")
    deinstall = deinstall_path.read_bytes()
    if (
        len(deinstall) != R.DEINSTALL_SELECTION_SIZE
        or sha(deinstall) != R.DEINSTALL_SELECTION_SHA256
    ):
        raise RuntimeError("real deinstall evidence differs")
    inverse = deinstall.replace(b" deinstall\n", b" install\n")
    if (
        len(inverse) != R.INVERSE_SELECTION_SIZE
        or sha(inverse) != R.INVERSE_SELECTION_SHA256
    ):
        raise RuntimeError("real inverse selection bytes differ")
    with tempfile.TemporaryDirectory(
        prefix="llp0151-real-admindir-"
    ) as temporary:
        copied = Path(temporary) / "dpkg"
        shutil.copytree(admindir, copied)
        before = R.capture_admin_tree(copied)
        if dpkg != Path("/usr/bin/dpkg"):
            raise RuntimeError("real rehearsal requires pinned /usr/bin/dpkg")
        executable = R.PinnedExecutable.open(str(dpkg))
        memfd, memfd_identity = R.make_sealed_memfd(inverse)
        try:
            completed = R.run_pinned(
                executable,
                (
                    "/usr/bin/dpkg",
                    f"--admindir={copied}",
                    "--no-triggers",
                    "--set-selections",
                ),
                environment={
                    "HOME": "/tmp",
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
                    "TZ": "UTC",
                },
                stdin_fd=memfd,
            )
        finally:
            os.close(memfd)
            executable.close()
        if (
            completed.returncode != 0
            or completed.stdout != b""
            or completed.stderr != b""
            or memfd_identity["sha256"] != R.INVERSE_SELECTION_SHA256
        ):
            raise RuntimeError("real copied dpkg result differs")
        after = R.capture_admin_tree(copied)
        repaired = (copied / "status").read_bytes()
        old = (copied / "status-old").read_bytes()
        if (
            len(repaired) != R.REPAIRED_STATUS_SIZE
            or sha(repaired) != R.REPAIRED_STATUS_SHA256
            or len(old) != R.CURRENT_STATUS_SIZE
            or sha(old) != R.CURRENT_STATUS_SHA256
        ):
            raise RuntimeError("real copied dpkg poststate differs")
        assert_only_status_delta(
            before,
            after,
            repaired=repaired,
            old=source_status,
        )
        return {
            "admindir_source": str(admindir),
            "inverse_selection_sha256": sha(inverse),
            "post_status_old_sha256": sha(old),
            "post_status_sha256": sha(repaired),
            "status": "PASS",
        }


def sys_platform_linux() -> bool:
    import sys

    return sys.platform.startswith("linux")


def fixture_parser() -> argparse.ArgumentParser:
    argument_parser = argparse.ArgumentParser(description=__doc__)
    argument_parser.add_argument("--copied-admindir", type=Path)
    argument_parser.add_argument("--deinstall-selection", type=Path)
    argument_parser.add_argument("--dpkg", type=Path)
    return argument_parser


def main(argv: Sequence[str] | None = None) -> int:
    previous_umask = os.umask(FIXTURE_UMASK)
    try:
        options = fixture_parser().parse_args(argv)
        suite = unittest.defaultTestLoader.loadTestsFromModule(
            __import__(__name__)
        )
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        if not result.wasSuccessful():
            return 1
        requested = (
            options.copied_admindir,
            options.deinstall_selection,
            options.dpkg,
        )
        if any(value is not None for value in requested):
            if not all(value is not None for value in requested):
                raise SystemExit(
                    "real rehearsal requires --copied-admindir, "
                    "--deinstall-selection, and --dpkg together"
                )
            assert options.copied_admindir is not None
            assert options.deinstall_selection is not None
            assert options.dpkg is not None
            receipt = run_real_copied_admindir(
                options.copied_admindir,
                options.deinstall_selection,
                options.dpkg,
            )
            print(
                json.dumps(
                    receipt,
                    sort_keys=True,
                    separators=(",", ":"),
                )
            )
        else:
            print(
                json.dumps(
                    {
                        "real_copied_admindir": "NOT_REQUESTED",
                        "static_tests": result.testsRun,
                        "status": "PASS",
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                )
            )
        return 0
    finally:
        os.umask(previous_umask)


if __name__ == "__main__":
    raise SystemExit(main())
