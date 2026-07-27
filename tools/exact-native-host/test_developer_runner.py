#!/usr/bin/env python3
"""Host-only fixtures for the LLP 0151 routine-successor runner."""

from __future__ import annotations

import ast
import copy
import errno
import importlib.util
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote
from unittest import mock


ROOT = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location(
    "llp0151_r4_developer_runner", ROOT / "developer_runner.py"
)
assert SPEC is not None and SPEC.loader is not None
runner = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = runner
SPEC.loader.exec_module(runner)

REAL_VALIDATE_SUCCESS_NATIVE_PRESENTER_ARTIFACTS = (
    runner.validate_success_native_presenter_artifacts
)
REAL_VALIDATE_PRESENTER_CONTROL_REPORT_AUTHORITY = (
    runner.validate_presenter_control_report_authority
)
REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY = (
    runner.validate_presenter_native_payload_authority
)
REAL_VALIDATE_REVIEWED_GENERATED_CONTROL_MEMBERS = (
    runner.validate_reviewed_generated_control_members
)
REAL_VALIDATE_PRESENTER_DECLARED_PATH_INVENTORY = (
    runner.validate_presenter_declared_path_inventory
)
REAL_VALIDATE_NATIVE_STRONG_SCAN_RECORD = (
    runner.validate_native_strong_scan_record
)

FIXTURE_EXPOSE_COMMIT = "b" * 40
FIXTURE_EXPOSE_TREE = "c" * 40
FIXTURE_TRANSACTION = "0123456789abcdef"
FIXTURE_IMPLEMENTATION_SOURCES = {}
for _name, _relative in runner.IMPLEMENTATION_SOURCE_PATHS.items():
    _raw = (runner.REPOSITORY_ROOT / _relative).read_bytes()
    FIXTURE_IMPLEMENTATION_SOURCES[_name] = {
        "git_blob": runner.acquire.git_blob_sha1(_raw),
        "path": _relative.as_posix(),
        "sha256": runner.sha256_bytes(_raw),
        "size": len(_raw),
    }


def immutable_union_fixture() -> dict:
    static_toolchain = runner.expected_build_toolchain_static()
    return {
        "Exact": {
            "commit": runner.acquire.EXACT_COMMIT,
            "tree": runner.acquire.EXACT_TREE,
        },
        "Expose": {
            "commit": FIXTURE_EXPOSE_COMMIT,
            "tree": FIXTURE_EXPOSE_TREE,
        },
        "authority": runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
        "build_input_locators": build_input_locators_fixture(),
        "build_toolchain": {
            "identities": {
                name: static_toolchain["identities"][name]
                for name in sorted(static_toolchain["paths"])
            },
            "paths": static_toolchain["paths"],
            "roots": static_toolchain["roots"],
        },
        "cargo_closure": runner.cargo_closure_identity(),
        "implementation_sources": FIXTURE_IMPLEMENTATION_SOURCES,
        "integration_lock": runner.INTEGRATION_LOCK_IDENTITY,
        "native": runner.expected_native_binding(),
        "ordering_proof_sources": runner.ORDERING_PROOF_IDENTITIES,
        "presenter_entries": runner.PRESENTER_ENTRY_COUNT,
        "target_selection": runner.expected_target_selection(),
    }


def identities(count: int = runner.PRESENTER_ENTRY_COUNT) -> tuple:
    return tuple(
        runner.PackageIdentity(
            package=f"fixture-package-{index:03d}",
            version=f"1:{index}.0-1",
            architecture="all" if index % 7 == 0 else "amd64",
            filename=f"fixture-package-{index:03d}_{index}.0-1_amd64.deb",
        )
        for index in range(count)
    )


def fixed_presenter_entries() -> tuple[runner.PresenterEntry, ...]:
    raw = (
        runner.REPOSITORY_ROOT / runner.PRESENTER_MANIFEST
    ).read_bytes()
    _, entries = runner.parse_presenter_manifest(raw)
    return entries


def fixed_presenter_identities(
    entries: tuple[runner.PresenterEntry, ...] | None = None,
) -> tuple[runner.PackageIdentity, ...]:
    values = []
    for entry in entries or fixed_presenter_entries():
        package, version, architecture = entry.filename.removesuffix(
            ".deb"
        ).split("_")
        identity = runner.PackageIdentity(
            package=unquote(package),
            version=unquote(version),
            architecture=unquote(architecture),
            filename=entry.filename,
        )
        assert runner.apt_cache_filename(identity) == entry.filename
        values.append(identity)
    return tuple(sorted(values))


def apt_policy_paths(root: Path = Path("/run/empty")) -> runner.AptPolicyPaths:
    return runner.AptPolicyPaths(
        archives=root / "cache" / "archives",
        bootstrap=root / "policy" / "bootstrap.conf",
        config=root / "policy" / "apt.conf",
        config_parts=root / "policy" / "apt.conf.d",
        dpkg=root / "controllers" / "dpkg",
        lists=root / "lists",
        log=root / "log",
        netrc=root / "policy" / "auth.conf",
        netrc_parts=root / "policy" / "auth.conf.d",
        preferences=root / "policy" / "preferences",
        preferences_parts=root / "policy" / "preferences.d",
        sources=root / "policy" / "sources.list",
        source_parts=root / "policy" / "sources.list.d",
    )


def materialize_apt_policy_fixture(policy: runner.AptPolicyPaths) -> None:
    for path in (
        policy.archives / "partial",
        policy.config_parts,
        policy.lists / "auxfiles",
        policy.lists / "partial",
        policy.log,
        policy.netrc_parts,
        policy.preferences_parts,
        policy.source_parts,
    ):
        path.mkdir(parents=True, exist_ok=True)
    for path in (
        policy.config,
        policy.netrc,
        policy.preferences,
        policy.sources,
    ):
        path.write_bytes(b"")
    policy.bootstrap.write_bytes(runner.apt_policy_bootstrap_bytes(policy))


def runtime_apt_policy_paths(cache_root: Path) -> runner.AptPolicyPaths:
    return runner.AptPolicyPaths(
        archives=cache_root / "archives",
        bootstrap=cache_root / "policy" / "bootstrap.conf",
        config=cache_root / "policy" / "apt.conf",
        config_parts=cache_root / "policy" / "apt.conf.d",
        dpkg=cache_root.parent / "controllers" / "dpkg",
        lists=cache_root / "lists",
        log=cache_root / "log",
        netrc=cache_root / "policy" / "auth.conf",
        netrc_parts=cache_root / "policy" / "auth.conf.d",
        preferences=cache_root / "policy" / "preferences",
        preferences_parts=cache_root / "policy" / "preferences.d",
        sources=cache_root / "policy" / "sources.list",
        source_parts=cache_root / "policy" / "sources.list.d",
    )


def materialize_closed_apt_policy_fixture(
    policy: runner.AptPolicyPaths,
) -> None:
    materialize_apt_policy_fixture(policy)
    for path, mode in (
        (policy.archives.parent, 0o700),
        (policy.archives, 0o700),
        (policy.archives / "partial", 0o700),
        (policy.bootstrap.parent, 0o700),
        (policy.config_parts, 0o500),
        (policy.lists, 0o700),
        (policy.lists / "auxfiles", 0o755),
        (policy.lists / "partial", 0o700),
        (policy.log, 0o700),
        (policy.netrc_parts, 0o500),
        (policy.preferences_parts, 0o500),
        (policy.source_parts, 0o500),
    ):
        path.chmod(mode)
    for path in (
        policy.bootstrap,
        policy.config,
        policy.netrc,
        policy.preferences,
        policy.sources,
    ):
        path.chmod(0o400)


def apt_output(values: tuple, *, extra: runner.PackageIdentity | None = None) -> bytes:
    planned = list(values)
    if extra is not None:
        planned.append(extra)
    lines = [
        "NOTE: This is only a simulation!",
        (
            f"0 upgraded, {len(planned)} newly installed, 0 to remove "
            "and 16 not upgraded."
        ),
    ]
    lines.extend(
        f"Inst {item.package} ({item.version} Fixture:24.04 ["
        f"{item.architecture}])"
        for item in planned
    )
    return ("\n".join(lines) + "\n").encode()


def presenter_payload_fixture(root: Path) -> tuple[runner.PresenterEntry, ...]:
    entries = []
    for index in range(runner.PRESENTER_ENTRY_COUNT):
        filename = f"fixture-{index:03d}_1.0_amd64.deb"
        raw = f"fixture deb {index:03d}\n".encode()
        (root / filename).write_bytes(raw)
        entries.append(
            runner.PresenterEntry(
                filename=filename,
                sha256=runner.sha256_bytes(raw),
                size=len(raw),
            )
        )
    return tuple(entries)


def single_presenter_entry(root: Path) -> runner.PresenterEntry:
    filename = "fixture_1.0_amd64.deb"
    raw = b"fixture deb\n"
    (root / filename).write_bytes(raw)
    return runner.PresenterEntry(
        filename=filename,
        sha256=runner.sha256_bytes(raw),
        size=len(raw),
    )


def canonicalize_gnu_extension_modes(raw: bytes) -> bytes:
    """Match the fixed Debian archives' root-owned GNU extension headers."""

    value = bytearray(raw)
    with tarfile.open(
        fileobj=io.BytesIO(raw),
        mode="r:",
        encoding="utf-8",
        errors="strict",
    ) as archive:
        members = archive.getmembers()
    for member in members:
        cursor = member.offset
        logical_header = member.offset_data - 512
        while cursor < logical_header:
            self_size = int(
                value[cursor + 124 : cursor + 136].strip(b"\0 "), 8
            )
            value[cursor + 100 : cursor + 108] = b"0000644\0"
            rewrite_tar_header_checksum(value, cursor)
            cursor += 512 + ((self_size + 511) // 512) * 512
        assert cursor == logical_header
    return bytes(value)


def canonical_gnu_long_name_tar(
    *,
    archive_format: int = tarfile.GNU_FORMAT,
) -> tuple[bytes, str]:
    """Build one canonical root-owned archive with a GNU long-name record."""

    long_path = "./opt/exact/" + ("long-component-" * 9) + "payload.so"
    output = io.BytesIO()
    with tarfile.open(
        fileobj=output,
        mode="w",
        format=archive_format,
        encoding="utf-8",
        errors="strict",
    ) as archive:
        for name in ("./", "./opt/", "./opt/exact/"):
            directory = tarfile.TarInfo(name)
            directory.type = tarfile.DIRTYPE
            directory.mode = 0o755
            directory.uid = 0
            directory.gid = 0
            directory.uname = "root"
            directory.gname = "root"
            archive.addfile(directory)
        payload = b"exact native fixture\n"
        regular = tarfile.TarInfo(long_path)
        regular.mode = 0o644
        regular.uid = 0
        regular.gid = 0
        regular.uname = "root"
        regular.gname = "root"
        regular.size = len(payload)
        archive.addfile(regular, io.BytesIO(payload))
    assert len(long_path.encode("utf-8")) > 100
    return canonicalize_gnu_extension_modes(output.getvalue()), long_path


def canonical_gnu_long_name_and_link_tar() -> tuple[bytes, str, str]:
    components = [
        f"{index:02d}-" + ("n" * 225)
        for index in range(16)
    ]
    long_path = "./opt/exact/" + "/".join(components)
    long_target = "t" * 4_000
    output = io.BytesIO()
    with tarfile.open(
        fileobj=output,
        mode="w",
        format=tarfile.GNU_FORMAT,
        encoding="utf-8",
        errors="strict",
    ) as archive:
        for name in ("./", "./opt/", "./opt/exact/"):
            directory = tarfile.TarInfo(name)
            directory.type = tarfile.DIRTYPE
            directory.mode = 0o755
            directory.uid = 0
            directory.gid = 0
            directory.uname = "root"
            directory.gname = "root"
            archive.addfile(directory)
        parent = "./opt/exact"
        for component in components[:-1]:
            parent += f"/{component}"
            directory = tarfile.TarInfo(parent + "/")
            directory.type = tarfile.DIRTYPE
            directory.mode = 0o755
            directory.uid = 0
            directory.gid = 0
            directory.uname = "root"
            directory.gname = "root"
            archive.addfile(directory)
        symlink = tarfile.TarInfo(long_path)
        symlink.type = tarfile.SYMTYPE
        symlink.mode = 0o777
        symlink.uid = 0
        symlink.gid = 0
        symlink.uname = "root"
        symlink.gname = "root"
        symlink.linkname = long_target
        archive.addfile(symlink)
    assert 100 < len(long_path.encode("utf-8")) <= 4_096
    assert len(long_target.encode("utf-8")) == 4_000
    return (
        canonicalize_gnu_extension_modes(output.getvalue()),
        long_path,
        long_target,
    )


def gnu_long_name_member(raw: bytes) -> tarfile.TarInfo:
    with tarfile.open(
        fileobj=io.BytesIO(raw),
        mode="r:",
        encoding="utf-8",
        errors="strict",
    ) as archive:
        members = archive.getmembers()
    return next(
        member
        for member in members
        if member.isreg() and len(member.name.encode("utf-8")) > 100
    )


def gnu_extension_layout(
    raw: bytes, member: tarfile.TarInfo
) -> tuple[int, int, int]:
    extension_offset = member.offset
    size_raw = raw[extension_offset + 124 : extension_offset + 136]
    extension_size = int(size_raw.strip(b"\0 "), 8)
    extension_span = 512 + ((extension_size + 511) // 512) * 512
    logical_header_offset = extension_offset + extension_span
    assert member.offset_data == logical_header_offset + 512
    return extension_offset, extension_span, logical_header_offset


def rewrite_tar_header_checksum(raw: bytearray, offset: int) -> None:
    header = bytearray(raw[offset : offset + 512])
    header[148:156] = b"        "
    checksum = sum(header)
    header[148:156] = f"{checksum:06o}\0 ".encode("ascii")
    raw[offset : offset + 512] = header


def write_fake_dpkg_deb(path: Path) -> None:
    path.write_text(
        """#!/bin/sh
if [ "$1" = "--field" ]; then
  tar || exit 71
  rm || exit 72
  printf 'Package: fixture\\nVersion: 1.0\\nArchitecture: amd64\\n'
  exit 0
fi
if [ "$1" = "--contents" ]; then
  tar || exit 73
  printf '%s\\n' '-rw-r--r-- root/root 0 2026-01-01 00:00 ./usr/share/fixture'
  exit 0
fi
exit 74
""",
        encoding="ascii",
    )
    path.chmod(0o755)


def write_fake_presenter_helper(path: Path) -> None:
    path.write_text("#!/bin/sh\nexit 0\n", encoding="ascii")
    path.chmod(0o755)


def blocker_receipt() -> dict:
    value = runner.base_receipt(
        "Reproducible blocker",
        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
    )
    value["blocker"] = {
        "code": "FIXTURE_BLOCKER",
        "expected": {"pass": True},
        "next_experiment": "run one bounded fixture",
        "observed": {"pass": False},
        "phase": "fixture",
        "retained_log": "fixture.log",
    }
    return value


def failure_receipt(error: runner.RunnerError) -> tuple[dict, dict]:
    failure = runner.normalize_failure(error)
    value = runner.base_receipt(
        "Reproducible blocker",
        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
    )
    value["blocker"] = {
        **failure,
        "next_experiment": (
            f"repeat exactly phase {failure['phase']} after correcting only "
            f"blocker {failure['code']}"
        ),
        "retained_log": "failure.v1.json",
    }
    return value, failure


def rewrite_evidence_sums(root: Path) -> None:
    names = sorted(
        item.name for item in root.iterdir() if item.name != "SHA256SUMS"
    )
    (root / "SHA256SUMS").write_text(
        "".join(
            f"{runner.sha256_file(root / name)}  {name}\n"
            for name in names
        ),
        encoding="ascii",
    )


def create_evidence(
    path: Path, started: dict | None = None
) -> runner.EvidenceDirectory:
    return runner.EvidenceDirectory.create(
        path,
        started_record() if started is None else started,
        expected_build_input_locators=build_input_locators_fixture(),
        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
        expected_expose_tree=FIXTURE_EXPOSE_TREE,
        expected_implementation_sources=FIXTURE_IMPLEMENTATION_SOURCES,
    )


def validate_evidence(
    path: Path,
    *,
    expected_expose_commit: str = FIXTURE_EXPOSE_COMMIT,
) -> dict:
    return runner.validate_evidence_directory(
        path,
        expected_build_input_locators=build_input_locators_fixture(),
        expected_expose_commit=expected_expose_commit,
        expected_expose_tree=FIXTURE_EXPOSE_TREE,
        expected_implementation_sources=FIXTURE_IMPLEMENTATION_SOURCES,
    )


def offline_unit_teardown_fixture(unit: str) -> dict:
    return {
        "cgroup_path": f"/sys/fs/cgroup/system.slice/{unit}.service",
        "cgroup_path_present": False,
        "fallback": [],
        "launcher_reaped": True,
        "pre_reset_properties": {
            "ActiveState": "inactive",
            "ControlGroup": "",
            "LoadState": "not-found",
            "MainPID": "0",
            "SubState": "dead",
        },
        "properties": {
            "ActiveState": "inactive",
            "CGroupMembers": {},
            "ControlGroup": "",
            "LoadState": "not-found",
            "MainPID": "0",
            "SubState": "dead",
        },
        "reset_disposition": "already-unloaded",
        "reset_exit": None,
        "status": "PASS",
        "stop_disposition": "stopped",
        "stop_exit": 0,
        "stop_stderr": "",
    }


def presenter_unit_teardown_fixture(unit: str) -> dict:
    return {
        "cgroup_members": {},
        "cgroup_path": f"/sys/fs/cgroup/system.slice/{unit}.service",
        "cgroup_path_present": False,
        "control_errors": [],
        "fields": {
            "ActiveState": "inactive",
            "ControlGroup": "",
            "MainPID": "0",
            "SubState": "dead",
        },
        "kill_fallback": False,
        "status": "PASS",
        "targeted_term_exit": None,
        "unit": unit,
    }


def controller_identities_fixture() -> dict:
    return {
        **{
            name: {
                key: profile[key]
                for key in ("path", "sha256", "size")
            }
            for name, profile in (
                runner.PINNED_PRESENTER_CONTROLLERS.items()
            )
        },
        "git": {
            "path": "/usr/bin/git",
            "sha256": "4" * 64,
            "size": 104,
        },
        "python": {
            "path": "/usr/bin/python3.12",
            "sha256": "5" * 64,
            "size": 105,
        },
        "systemctl": {
            "path": "/usr/bin/systemctl",
            "sha256": "6" * 64,
            "size": 106,
        },
        "systemd_run": {
            "path": "/usr/bin/systemd-run",
            "sha256": "7" * 64,
            "size": 107,
        },
    }


def build_input_locators_fixture() -> dict[str, str]:
    return runner.build_input_locator_evidence(
        expose_root=runner.REPOSITORY_ROOT,
        exact_root=Path("/fixture/exact"),
        cargo_cas_root=Path("/fixture/cargo-cas"),
        native_cas_root=Path("/fixture/native-cas"),
        git=Path(controller_identities_fixture()["git"]["path"]),
        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
    )


def immutable_capabilities_fixture(
    *,
    required: bool = False,
    forbidden_absent: bool = True,
) -> dict:
    forbidden_mask = (
        (1 << runner.CAP_LINUX_IMMUTABLE)
        | (1 << runner.CAP_SYS_ADMIN)
    )
    protected_value = 0 if forbidden_absent else forbidden_mask
    return {
        "forbidden": ["CAP_LINUX_IMMUTABLE", "CAP_SYS_ADMIN"],
        "forbidden_absent": forbidden_absent,
        "no_new_privs": 1,
        "required": required,
        "sets": {
            "CapAmb": "0" * 16,
            "CapBnd": f"{protected_value:016x}",
            "CapEff": f"{protected_value:016x}",
            "CapPrm": f"{protected_value:016x}",
        },
        "status": "PASS",
    }


def offline_boundary_fixture(
    unit: str,
    *,
    main_pid: int,
    namespace: str,
    environment: dict[str, str] | None = None,
    immutable_protection: bool = False,
) -> dict:
    python = controller_identities_fixture()["python"]
    stdio = {
        str(descriptor): {
            "is_socket": False,
            "mode_type": 8192,
        }
        for descriptor in range(3)
    }
    return {
        "address_families": {
            "AF_INET": {
                "denied": True,
                "errno": errno.EAFNOSUPPORT,
            },
            "AF_INET6": {
                "denied": True,
                "errno": errno.EAFNOSUPPORT,
            },
            "AF_NETLINK": {
                "denied": True,
                "errno": errno.EAFNOSUPPORT,
            },
            "AF_UNIX": {
                "socket": "PASS",
                "socketpair": "PASS",
            },
        },
        "cgroup_path": f"/system.slice/{unit}.service",
        "executable": python["path"],
        "executable_device": 41,
        "executable_inode": main_pid + 10_000,
        "executable_sha256": python["sha256"],
        "environment_sha256": (
            runner.sha256_bytes(
                runner.canonical_bytes(
                    runner.boundary_command_environment(environment, unit)
                )
            )
            if environment is not None
            else "a" * 64
        ),
        "format": "expose-offline-boundary-handshake-v2",
        "immutable_capabilities": immutable_capabilities_fixture(
            required=immutable_protection
        ),
        "network_namespace": namespace,
        "nonstdio_descriptors": [],
        "pid": main_pid,
        "process_group": main_pid,
        "start_ticks": main_pid + 20_000,
        "stdio": stdio,
        "unit": unit,
    }


def offline_unit_properties_fixture(
    unit: str,
    boundary: dict,
    teardown: dict,
    *,
    user: str = runner.BUILD_USER,
    immutable_protection: bool = False,
) -> dict:
    value = {
        "ActiveState": "active",
        "ControlGroup": f"/system.slice/{unit}.service",
        "MainPID": str(boundary["pid"]),
        "NoNewPrivileges": "yes",
        "PrivateNetwork": "yes",
        "PrivateTmp": "no",
        "RestrictAddressFamilies": "AF_UNIX",
        "User": user,
        "boundary_python_identity": {
            "device": boundary["executable_device"],
            "inode": boundary["executable_inode"],
            "path": boundary["executable"],
            "sha256": boundary["executable_sha256"],
        },
        "host_network_namespace": "net:[4026531993]",
        "parent_descriptor_readback": boundary["stdio"],
        "teardown": teardown,
    }
    if immutable_protection:
        value.update(
            {
                "AmbientCapabilities": "",
                "CapabilityBoundingSet":
                    "cap_chown cap_dac_override cap_setuid",
            }
        )
    return value


def offline_process_fixture(
    argv: list[str],
    unit: str,
    *,
    environment: dict[str, str],
    main_pid: int,
    namespace: str,
    stdout: bytes = b"",
    stderr: bytes = b"",
    user: str = runner.BUILD_USER,
    immutable_protection: bool = False,
) -> dict:
    boundary = offline_boundary_fixture(
        unit,
        main_pid=main_pid,
        namespace=namespace,
        environment=environment,
        immutable_protection=immutable_protection,
    )
    return {
        "argv": argv,
        "boundary": boundary,
        "returncode": 0,
        "stderr": stderr.decode("utf-8"),
        "stderr_sha256": runner.sha256_bytes(stderr),
        "stdout": stdout.decode("utf-8"),
        "stdout_sha256": runner.sha256_bytes(stdout),
        "unit": unit,
        "unit_properties": offline_unit_properties_fixture(
            unit,
            boundary,
            offline_unit_teardown_fixture(unit),
            user=user,
            immutable_protection=immutable_protection,
        ),
    }


def presenter_success_artifact_fixtures(receipt: dict) -> dict[str, dict]:
    entries = fixed_presenter_entries()
    identities = fixed_presenter_identities(entries)
    gio_rule = next(
        rule
        for rule in runner.GENERATED_NATIVE_OUTPUT_RULES
        if rule["role"] == "gio-modules-cache"
    )
    preexisting_identity = runner.PackageIdentity(
        package=gio_rule["owner"]["package"],
        version=gio_rule["owner"]["version"],
        architecture=gio_rule["owner"]["architecture"],
        filename="",
    )
    before_identities = (preexisting_identity,)
    after_identities = tuple(
        sorted((*before_identities, *identities))
    )
    root_control = Path(
        "/var/lib/expose-llp0151-r4-0123456789abcdef"
    )
    stage_root = root_control / "presenter-debs"
    stage_records = [
        {
            "device": 51,
            "filename": entry.filename,
            "gid": 0,
            "inode": 10_000 + index,
            "mode": 0o444,
            "nlink": 1,
            "sha256": entry.sha256,
            "size": entry.size,
            "uid": 0,
        }
        for index, entry in enumerate(entries)
    ]
    stage = {
        "entry_count": runner.PRESENTER_ENTRY_COUNT,
        "format": "expose-developer-presenter-staged-v2",
        "payload_bytes": runner.PRESENTER_PAYLOAD_BYTES,
        "records": stage_records,
        "root": str(stage_root),
        "root_device": 51,
        "root_gid": 0,
        "root_inode": 9_900,
        "root_mode": "0555",
        "root_nlink": 2,
        "root_uid": 0,
    }
    stage_preinstall = {
        **stage,
        "records": [
            {**record, "nlink": 2} for record in stage_records
        ],
    }

    helper_environment = {
        "HOME": "/fixture/workspace",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TZ": "UTC",
    }
    declared_paths = [
        f"/fixture/presenter-payload/{index:03d}"
        for index in range(len(entries))
    ]
    declared_path_inventory = {
        "format": "expose-developer-presenter-path-inventory-v2",
        "package_count": len(entries),
        "packages": [
            {
                "filename": entry.filename,
                "path_count": 1,
                "paths": [declared_paths[index]],
                "paths_sha256": runner.sha256_bytes(
                    runner.canonical_bytes([declared_paths[index]])
                ),
                "stdout_sha256": runner.sha256_bytes(
                    f"fixture contents {entry.filename}\n".encode()
                ),
            }
            for index, entry in enumerate(entries)
        ],
        "path_count": len(declared_paths),
        "paths": declared_paths,
        "paths_sha256": runner.sha256_bytes(
            runner.canonical_bytes(declared_paths)
        ),
    }
    native_roots = runner.expected_build_toolchain_static()["roots"]
    native_packages = []
    for index, entry in enumerate(entries):
        archive_paths = [f"/fixture/presenter-payload/{index:03d}"]
        native_packages.append(
            {
                "archive_path_count": len(archive_paths),
                "archive_paths": archive_paths,
                "archive_paths_sha256": runner.sha256_bytes(
                    runner.canonical_bytes(archive_paths)
                ),
                "entries": [],
                "entries_sha256": runner.sha256_bytes(
                    runner.canonical_bytes([])
                ),
                "entry_count": 0,
                "filename": entry.filename,
                "member_count": len(archive_paths) + 1,
                "regular_bytes": 0,
                "tar_sha256": runner.sha256_bytes(
                    f"fixture payload tar {entry.filename}\n".encode()
                ),
                "tar_size": 2048,
            }
        )
    native_archive_paths = sorted(
        {
            path
            for package in native_packages
            for path in package["archive_paths"]
        }
    )
    native_payload_authority = {
        "aggregate": {
            "member_count": sum(
                package["member_count"] for package in native_packages
            ),
            "regular_bytes": sum(
                package["regular_bytes"] for package in native_packages
            ),
            "tar_bytes": sum(
                package["tar_size"] for package in native_packages
            ),
        },
        "archive_path_count": len(native_archive_paths),
        "archive_paths": native_archive_paths,
        "archive_paths_sha256": runner.sha256_bytes(
            runner.canonical_bytes(native_archive_paths)
        ),
        "entry_count": 0,
        "entries": [],
        "entries_sha256": runner.sha256_bytes(
            runner.canonical_bytes([])
        ),
        "format": "expose-presenter-native-payload-authority-v1",
        "package_count": len(native_packages),
        "packages": native_packages,
        "roots": native_roots,
    }
    generated_control_records = []
    for rule in runner.GENERATED_NATIVE_OUTPUT_RULES:
        filename = rule["owner"].get("filename")
        if not isinstance(filename, str):
            continue
        members = sorted(
            (
                {
                    "mode": control["mode"],
                    "name": Path(control["path"]).suffix.removeprefix("."),
                    "sha256": control["sha256"],
                    "size": control["size"],
                }
                for control in rule["control_files"]
            ),
            key=lambda item: item["name"],
        )
        generated_control_records.append(
            {
                "filename": filename,
                "members": members,
                "role": rule["role"],
                "tar_sha256": runner.sha256_bytes(
                    f"fixture control tar {filename}\n".encode()
                ),
                "tar_size": 1024,
            }
        )
    generated_control_members = {
        "format": "expose-reviewed-generated-control-members-v1",
        "record_count": len(generated_control_records),
        "records": generated_control_records,
        "records_sha256": runner.sha256_bytes(
            runner.canonical_bytes(generated_control_records)
        ),
    }
    preexisting_records = [
        {
            "exists": True,
            "gid": 0,
            "kind": "regular",
            "mode": source["mode"],
            "nlink": 1,
            "path": source["path"],
            "sha256": source["sha256"],
            "size": source["size"],
            "uid": 0,
        }
        for source in (
            *gio_rule["control_files"],
            gio_rule["generator"],
        )
    ]
    generated_preexisting_authority = {
        "format":
            "expose-generated-output-preexisting-authority-v1",
        "package": dict(gio_rule["owner"]),
        "records": preexisting_records,
        "records_sha256": runner.sha256_bytes(
            runner.canonical_bytes(preexisting_records)
        ),
        "status": "PASS",
    }
    control_report = {
        "declared_path_inventory": declared_path_inventory,
        "format": "expose-developer-presenter-control-identities-v3",
        "generated_control_members": generated_control_members,
        "helper_environment": {
            "environment": runner.presenter_helper_environment(),
            "helper_path_class": "ambient Ubuntu developer-control",
            **runner.NONCREDIT_FIELDS,
        },
        "identities": [
            {
                "architecture": identity.architecture,
                "filename": identity.filename,
                "package": identity.package,
                "version": identity.version,
            }
            for identity in identities
        ],
        "native_payload_authority": native_payload_authority,
        "status": "PASS",
    }
    control_unit = (
        "expose-llp0151-r4-0123456789abcdef-deb-control"
    )
    controller = controller_identities_fixture()
    controller_root = root_control / "controllers"
    controller_filenames = {
        "apt_get": "apt-get",
        "dpkg": "dpkg",
        "dpkg_deb": "dpkg-deb",
        "dpkg_query": "dpkg-query",
    }
    staged_controller_paths = {
        name: controller_root / filename
        for name, filename in controller_filenames.items()
    }
    controller_stage_records = {
        name: {
            "source": {
                "device": 41,
                "gid": 0,
                "inode": 40_000 + index,
                "mode": 0o755,
                "nlink": 1,
                **controller[name],
                "uid": 0,
            },
            "staged": {
                "device": 51,
                "gid": 0,
                "inode": 41_000 + index,
                "mode": 0o555,
                "nlink": 1,
                "path": str(staged_controller_paths[name]),
                "sha256": controller[name]["sha256"],
                "size": controller[name]["size"],
                "uid": 0,
            },
            "version":
                runner.PINNED_PRESENTER_CONTROLLERS[name]["version"],
        }
        for index, name in enumerate(controller_filenames)
    }
    controller_root_identity = {
        "device": 51,
        "gid": 0,
        "inode": 41_100,
        "kind": "directory",
        "mode": 0o555,
        "nlink": 2,
        "path": str(controller_root),
        "uid": 0,
    }
    controller_stage = {
        "controllers": controller_stage_records,
        "format": "expose-developer-presenter-controllers-v2",
        "root": str(controller_root),
        "root_identity": controller_root_identity,
    }
    control_process = offline_process_fixture(
        [
            controller["python"]["path"],
            "-I",
            str(runner.SCRIPT_PATH),
            "_presenter-control-probe",
            "--expose-root",
            str(runner.REPOSITORY_ROOT),
            "--staged-root",
            str(stage_root),
            "--dpkg-deb",
            str(staged_controller_paths["dpkg_deb"]),
        ],
        control_unit,
        environment=helper_environment,
        main_pid=7005,
        namespace="net:[4026533005]",
        stdout=runner.canonical_bytes(control_report),
        user=runner.BUILD_USER,
        immutable_protection=True,
    )

    cache_root = root_control / "apt-cache"
    archives = cache_root / "archives"
    archive_identity = {
        "device": 51,
        "gid": 0,
        "inode": 20_000,
        "mode": 0o700,
        "path": str(archives),
        "uid": 0,
    }
    cache_records = [
        {
            **record,
            "gid": 0,
            "mode": 0o444,
            "nlink": 2,
            "uid": 0,
        }
        for record in stage_records
    ]
    partial_record = {
        "device": 51,
        "entries": [],
        "gid": 0,
        "inode": 20_001,
        "kind": "directory",
        "mode": 0o700,
        "name": "partial",
        "uid": 0,
    }

    def cache_attestation(state: str) -> dict:
        installed = state == "post-install"
        auxiliary_records = [partial_record]
        if installed:
            auxiliary_records.append(
                {
                    "device": 51,
                    "gid": 0,
                    "inode": 20_002,
                    "kind": "regular",
                    "mode": 0o640,
                    "name": "lock",
                    "nlink": 1,
                    "sha256": runner.sha256_bytes(b""),
                    "size": 0,
                    "uid": 0,
                }
            )
        return {
            "archive_identity": archive_identity,
            "archives": str(archives),
            "auxiliary_entries": (
                ["lock", "partial"] if installed else ["partial"]
            ),
            "auxiliary_records": sorted(
                auxiliary_records, key=lambda item: item["name"]
            ),
            "entry_count": runner.PRESENTER_ENTRY_COUNT,
            "format": "expose-developer-presenter-apt-cache-v1",
            "payload_bytes": runner.PRESENTER_PAYLOAD_BYTES,
            "records": cache_records,
            "stage_root": str(stage_root),
            "state": state,
        }

    policy = runner.AptPolicyPaths(
        archives=archives,
        bootstrap=cache_root / "policy" / "bootstrap.conf",
        config=cache_root / "policy" / "apt.conf",
        config_parts=cache_root / "policy" / "apt.conf.d",
        dpkg=staged_controller_paths["dpkg"],
        lists=cache_root / "lists",
        log=cache_root / "log",
        netrc=cache_root / "policy" / "auth.conf",
        netrc_parts=cache_root / "policy" / "auth.conf.d",
        preferences=cache_root / "policy" / "preferences",
        preferences_parts=cache_root / "policy" / "preferences.d",
        sources=cache_root / "policy" / "sources.list",
        source_parts=cache_root / "policy" / "sources.list.d",
    )
    def policy_directory(
        path: Path,
        *,
        entries: list[str],
        inode: int,
        mode: int,
    ) -> dict:
        return {
            "device": 51,
            "entries": sorted(entries),
            "gid": 0,
            "inode": inode,
            "kind": "directory",
            "mode": mode,
            "nlink": 2,
            "path": str(path),
            "uid": 0,
        }

    def policy_file(
        path: Path,
        *,
        inode: int,
        mode: int = 0o400,
        raw: bytes = b"",
    ) -> dict:
        return {
            "device": 51,
            "gid": 0,
            "inode": inode,
            "kind": "regular",
            "mode": mode,
            "nlink": 1,
            "path": str(path),
            "sha256": runner.sha256_bytes(raw),
            "size": len(raw),
            "uid": 0,
        }

    immutable_policy_paths = {
        "bootstrap": policy_file(
            policy.bootstrap,
            inode=30_000,
            raw=runner.apt_policy_bootstrap_bytes(policy),
        ),
        "cache_root": policy_directory(
            cache_root,
            entries=["archives", "lists", "log", "policy"],
            inode=30_001,
            mode=0o700,
        ),
        "config": policy_file(policy.config, inode=30_002),
        "config_parts": policy_directory(
            policy.config_parts,
            entries=[],
            inode=30_003,
            mode=0o500,
        ),
        "lists": policy_directory(
            policy.lists,
            entries=["auxfiles", "partial"],
            inode=30_004,
            mode=0o700,
        ),
        "lists_auxfiles": policy_directory(
            policy.lists / "auxfiles",
            entries=[],
            inode=30_005,
            mode=0o755,
        ),
        "lists_partial": policy_directory(
            policy.lists / "partial",
            entries=[],
            inode=30_006,
            mode=0o700,
        ),
        "log": policy_directory(
            policy.log,
            entries=[],
            inode=30_007,
            mode=0o700,
        ),
        "netrc": policy_file(policy.netrc, inode=30_008),
        "netrc_parts": policy_directory(
            policy.netrc_parts,
            entries=[],
            inode=30_009,
            mode=0o500,
        ),
        "policy_root": policy_directory(
            policy.bootstrap.parent,
            entries=[
                "apt.conf",
                "apt.conf.d",
                "auth.conf",
                "auth.conf.d",
                "bootstrap.conf",
                "preferences",
                "preferences.d",
                "sources.list",
                "sources.list.d",
            ],
            inode=30_010,
            mode=0o700,
        ),
        "preferences": policy_file(
            policy.preferences, inode=30_011
        ),
        "preferences_parts": policy_directory(
            policy.preferences_parts,
            entries=[],
            inode=30_012,
            mode=0o500,
        ),
        "sources": policy_file(policy.sources, inode=30_013),
        "source_parts": policy_directory(
            policy.source_parts,
            entries=[],
            inode=30_014,
            mode=0o500,
        ),
    }

    def policy_attestation(state: str) -> dict:
        return {
            "apt_config_environment": str(policy.bootstrap),
            "cache_archives": str(policy.archives),
            "format": "expose-developer-apt-policy-v2",
            "logs": [],
            "paths": immutable_policy_paths,
            "state": state,
        }
    package_environment = runner.presenter_package_environment()
    apt_environment = {
        **package_environment,
        "APT_CONFIG": str(policy.bootstrap),
    }
    simulation_stdout = apt_output(identities)
    simulation_unit = (
        "expose-llp0151-r4-0123456789abcdef-apt-simulate"
    )
    simulation_process = offline_process_fixture(
        runner.apt_argv(
            staged_controller_paths["apt_get"],
            identities,
            stage_root,
            policy,
            simulate=True,
        ),
        simulation_unit,
        environment=apt_environment,
        main_pid=7006,
        namespace="net:[4026533006]",
        stdout=simulation_stdout,
        user="root",
        immutable_protection=True,
    )
    installation_unit = (
        "expose-llp0151-r4-0123456789abcdef-apt-install"
    )
    installation_process = offline_process_fixture(
        runner.apt_argv(
            staged_controller_paths["apt_get"],
            identities,
            stage_root,
            policy,
            simulate=False,
        ),
        installation_unit,
        environment=apt_environment,
        main_pid=7007,
        namespace="net:[4026533007]",
        user="root",
        immutable_protection=True,
    )
    dpkg_before_unit = (
        "expose-llp0151-r4-0123456789abcdef-dpkg-before"
    )
    dpkg_before = offline_process_fixture(
        runner.dpkg_query_argv(
            staged_controller_paths["dpkg_query"]
        ),
        dpkg_before_unit,
        environment=package_environment,
        main_pid=7008,
        namespace="net:[4026533008]",
        stdout=(
            f"{preexisting_identity.package}\t"
            f"{preexisting_identity.version}\t"
            f"{preexisting_identity.architecture}\tii \n"
        ).encode(),
        user="root",
        immutable_protection=True,
    )
    dpkg_after_stdout = "".join(
        f"{identity.package}\t{identity.version}\t"
        f"{identity.architecture}\tii \n"
        for identity in after_identities
    ).encode()
    dpkg_after_unit = (
        "expose-llp0151-r4-0123456789abcdef-dpkg-after"
    )
    dpkg_after = offline_process_fixture(
        runner.dpkg_query_argv(
            staged_controller_paths["dpkg_query"]
        ),
        dpkg_after_unit,
        environment=package_environment,
        main_pid=7009,
        namespace="net:[4026533009]",
        stdout=dpkg_after_stdout,
        user="root",
        immutable_protection=True,
    )
    dpkg_audit_unit = (
        "expose-llp0151-r4-0123456789abcdef-dpkg-audit"
    )
    dpkg_audit = offline_process_fixture(
        [str(staged_controller_paths["dpkg"]), "--audit"],
        dpkg_audit_unit,
        environment=package_environment,
        main_pid=7010,
        namespace="net:[4026533010]",
        user="root",
        immutable_protection=True,
    )

    def immutable_identity(
        value: dict,
        *,
        kind: str | None = None,
    ) -> dict:
        identity = {
            key: value[key]
            for key in (
                "device",
                "gid",
                "inode",
                "mode",
                "nlink",
                "path",
                "uid",
            )
        }
        identity["kind"] = kind or value["kind"]
        return identity

    def sealed_record(identity: dict) -> dict:
        return {
            **identity,
            "flags": runner.FS_IMMUTABLE_FL,
            "immutable": True,
        }

    controller_seal = {
        "format": "expose-developer-presenter-immutable-seal-v2",
        "label": "presenter-controllers",
        "records": [
            *[
                sealed_record(
                    immutable_identity(
                        controller_stage_records[name]["staged"],
                        kind="regular",
                    )
                )
                for name in controller_filenames
            ],
            sealed_record(controller_root_identity),
        ],
        "status": "SEALED",
    }
    package_seal_identities = [
        *[
            {
                "device": record["device"],
                "gid": record["gid"],
                "inode": record["inode"],
                "kind": "regular",
                "mode": record["mode"],
                "nlink": record["nlink"],
                "path": str(stage_root / record["filename"]),
                "uid": record["uid"],
            }
            for record in stage_preinstall["records"]
        ],
        *[
            immutable_identity(immutable_policy_paths[label])
            for label in (
                "bootstrap",
                "config",
                "netrc",
                "preferences",
                "sources",
                "config_parts",
                "netrc_parts",
                "preferences_parts",
                "source_parts",
                "lists",
                "policy_root",
                "cache_root",
            )
        ],
        {
            "device": stage_preinstall["root_device"],
            "gid": stage_preinstall["root_gid"],
            "inode": stage_preinstall["root_inode"],
            "kind": "directory",
            "mode": 0o555,
            "nlink": stage_preinstall["root_nlink"],
            "path": str(stage_root),
            "uid": stage_preinstall["root_uid"],
        },
    ]
    package_seal = {
        "format": "expose-developer-presenter-immutable-seal-v2",
        "label": "presenter-packages-and-policy",
        "records": [
            sealed_record(identity)
            for identity in package_seal_identities
        ],
        "status": "SEALED",
    }
    seals = [controller_seal, package_seal]

    def seal_set(phase: str) -> dict:
        return {
            "format": "expose-developer-presenter-seal-set-v2",
            "phase": phase,
            "seals": seals,
            "status": "SEALED",
        }

    unseal = {
        "format": "expose-developer-presenter-immutable-unseal-v2",
        "records": [
            {
                **record,
                "flags":
                    record["flags"] & ~runner.FS_IMMUTABLE_FL,
                "immutable": False,
            }
            for record in [
                *reversed(package_seal["records"]),
                *reversed(controller_seal["records"]),
            ]
        ],
        "status": "UNSEALED",
    }
    poststate = runner.require_presenter_poststate(
        before_identities, after_identities, identities
    )
    receipt_presenter = {
        "disposition": "installed packages remain installed",
        "installed_count": runner.PRESENTER_ENTRY_COUNT,
        "installed_path_count": 3,
        "manifest_sha256": runner.PRESENTER_MANIFEST_SHA256,
        "plan_exact": True,
        "poststate": poststate,
        "stage": stage_preinstall,
    }
    receipt["presenter"] = receipt_presenter
    presenter_poststate = {
        **receipt_presenter,
        "dpkg_audit": dpkg_audit,
        "dpkg_poststate": dpkg_after,
    }
    return {
        "apt-install-attempt.v2.json": {
            "argv": installation_process["argv"],
            "environment_sha256": runner.sha256_bytes(
                runner.canonical_bytes(
                    runner.boundary_command_environment(
                        apt_environment, installation_process["unit"]
                    )
                )
            ),
            "format": "expose-developer-apt-install-attempt-v2",
            "state": "ARMED_PRE_EXECUTE",
            "unit": installation_process["unit"],
        },
        "apt-install.raw.v2.json": installation_process,
        "apt-install.v2.json": installation_process,
        "apt-policy-poststate.v2.json":
            policy_attestation("post-install"),
        "apt-policy-preinstall.v2.json":
            policy_attestation("post-simulation-preinstall"),
        "apt-policy.v2.json": policy_attestation("prepared"),
        "apt-simulation.raw.v2.json": simulation_process,
        "apt-simulation.v2.json": {
            "not_upgraded": 16,
            "planned_count": runner.PRESENTER_ENTRY_COUNT,
            "process": simulation_process,
        },
        "dpkg-audit.raw.v2.json": dpkg_audit,
        "dpkg-poststate.raw.v2.json": dpkg_after,
        "dpkg-poststate.v1.json": {
            "installed": [
                {
                    "architecture": identity.architecture,
                    "package": identity.package,
                    "version": identity.version,
                }
                for identity in after_identities
            ],
            "installed_count": len(after_identities),
        },
        "dpkg-prestate.raw.v2.json": dpkg_before,
        "dpkg-prestate.v2.json": {
            "installed_count": len(before_identities),
            "process": dpkg_before,
        },
        "presenter-apt-cache-poststate.v1.json":
            cache_attestation("post-install"),
        "presenter-apt-cache-preinstall.v1.json":
            cache_attestation("post-simulation-preinstall"),
        "presenter-apt-cache.v1.json":
            cache_attestation("prepared"),
        "presenter-controller-seal.v2.json": controller_seal,
        "presenter-controllers.v2.json": controller_stage,
        "presenter-control.v2.json": {
            "process": control_process,
            "report": control_report,
        },
        "presenter-control-process.raw.v2.json": control_process,
        "presenter-generated-control-authority.v1.json":
            generated_control_members,
        "presenter-generated-preexisting-authority.v1.json":
            generated_preexisting_authority,
        "presenter-generated-output-policy.v1.json":
            runner.generated_native_output_policy(),
        "presenter-native-payload-authority.v1.json":
            native_payload_authority,
        "presenter-environment.v2.json": {
            "apt_environment": apt_environment,
            "complete_exec_set_observed": False,
            "environment": package_environment,
            "maintainer_script_path_class":
                "ambient Ubuntu developer-control",
        },
        "presenter-immutable-postinstall.v2.json":
            seal_set("post-install"),
        "presenter-immutable-preinstall.v2.json":
            seal_set("post-simulation-preinstall"),
        "presenter-immutable-unseal.v2.json": unseal,
        "presenter-package-seal.v2.json": package_seal,
        "presenter-path-inventory.v2.json":
            declared_path_inventory,
        "presenter-poststate.v2.json": presenter_poststate,
        "presenter-stage-postinstall.v2.json": stage_preinstall,
        "presenter-stage-preinstall.v2.json": stage_preinstall,
        "presenter-stage.v2.json": stage,
    }


def synthetic_native_mount_topology(
    roots: dict[str, str],
) -> dict:
    records = [
        {
            "filesystem": "ext4",
            "major_minor": "8:1",
            "mount_id": index,
            "mount_point": "/",
            "mount_root": "/",
            "parent_id": 1,
            "root": name,
            "source": "/dev/root",
        }
        for index, name in enumerate(sorted(roots), 1)
    ]
    return {
        "format": "expose-native-mount-topology-v1",
        "records": records,
        "records_sha256": runner.sha256_bytes(
            runner.canonical_bytes(records)
        ),
        "root_count": len(records),
        "status": "PASS",
    }


def synthetic_native_strong_baseline() -> list[dict]:
    """Build the smallest closure accepted by the pinned Ubuntu spec."""

    spec_path = (
        ROOT
        / "native-toolchain-specs"
        / f"{runner.UBUNTU_HOST_ID}.v1.json"
    )
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    roots = runner.expected_build_toolchain_static()["roots"]
    records: dict[tuple[str, str], dict] = {}

    def add(
        root: str,
        path: str,
        entry_type: str,
        **extra: object,
    ) -> None:
        key = (root, path)
        existing = records.get(key)
        if existing is not None:
            if existing["type"] != entry_type:
                raise AssertionError(
                    f"synthetic native type conflict at {root}:{path}"
                )
            return
        record = {
            "device": os.makedev(8, 1),
            "gid": 0,
            "inode": 1_000 + len(records),
            "mode": (
                0o755
                if entry_type == "directory"
                else 0o777
                if entry_type == "symlink"
                else 0o644
            ),
            "nlink": 2 if entry_type == "directory" else 1,
            "path": path,
            "root": root,
            "type": entry_type,
            "uid": 0,
            "xattrs": [],
            **extra,
        }
        records[key] = record

    def add_parents(root: str, path: str) -> None:
        parent = Path(path).parent
        parents = []
        while parent.as_posix() != ".":
            parents.append(parent.as_posix())
            parent = parent.parent
        for value in reversed(parents):
            add(root, value, "directory")

    for root in roots:
        add(root, ".", "directory")
    directory_destinations = {
        "llvm_18:lib/clang/18/include",
        "sysroot_include:llvm-18/llvm",
        "sysroot_include:llvm-c-18/llvm-c",
    }
    for allowed in spec["allowed_cross_root_symlinks"]:
        source_root, source_path = allowed["source"].split(":", 1)
        destination_root, destination_path = allowed[
            "destination"
        ].split(":", 1)
        add_parents(source_root, source_path)
        add_parents(destination_root, destination_path)
        if allowed["destination"] in directory_destinations:
            add(destination_root, destination_path, "directory")
        else:
            payload = allowed["destination"].encode("utf-8")
            add(
                destination_root,
                destination_path,
                "regular",
                sha256=runner.sha256_bytes(payload),
                size=len(payload),
            )
        add(
            source_root,
            source_path,
            "symlink",
            target=allowed["target"],
        )
    return [records[key] for key in sorted(records)]


def synthetic_native_closure_record(closure: dict) -> dict:
    raw = runner.canonical_bytes(closure)
    digest = runner.sha256_bytes(raw)
    return {
        "byte_size": len(raw),
        "format": "exact-native-toolchain-closure-v1",
        "sha256": digest,
        "storage_pointer": f"cas://native-toolchain/sha256/{digest}",
    }


def synthetic_regular_state(
    expected: dict,
    *,
    device: int,
    inode: int,
) -> dict:
    return {
        "device": device,
        "exists": True,
        "gid": 0,
        "inode": inode,
        "kind": "regular",
        "mode": expected["mode"],
        "nlink": 1,
        "path": expected["path"],
        "sha256": expected["sha256"],
        "size": expected["size"],
        "uid": 0,
    }


def patch_native_payload_authority_binding(value: dict) -> object:
    raw = runner.canonical_bytes(value)
    return mock.patch.multiple(
        runner,
        PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SIZE=len(raw),
        PRESENTER_NATIVE_PAYLOAD_AUTHORITY_SHA256=runner.sha256_bytes(raw),
    )


def patch_generated_control_authority_binding(value: dict) -> object:
    raw = runner.canonical_bytes(value)
    return mock.patch.multiple(
        runner,
        PRESENTER_GENERATED_CONTROL_AUTHORITY_SIZE=len(raw),
        PRESENTER_GENERATED_CONTROL_AUTHORITY_SHA256=runner.sha256_bytes(raw),
    )


def patch_declared_path_authority_binding(value: dict) -> object:
    raw = runner.canonical_bytes(value)
    return mock.patch.multiple(
        runner,
        PRESENTER_DECLARED_PATH_AUTHORITY_SIZE=len(raw),
        PRESENTER_DECLARED_PATH_AUTHORITY_SHA256=runner.sha256_bytes(raw),
    )


def patch_control_report_authority_binding(value: dict) -> object:
    raw = runner.canonical_bytes(value)
    return mock.patch.multiple(
        runner,
        PRESENTER_CONTROL_REPORT_V3_SIZE=len(raw),
        PRESENTER_CONTROL_REPORT_V3_SHA256=runner.sha256_bytes(raw),
    )


def validate_synthetic_control_report_authority(
    value: object,
    *,
    phase: str,
) -> dict:
    binding = value if isinstance(value, dict) else {}
    with patch_control_report_authority_binding(binding):
        return REAL_VALIDATE_PRESENTER_CONTROL_REPORT_AUTHORITY(
            value, phase=phase
        )


def validate_synthetic_payload_authority(
    value: object,
    entries: object,
) -> dict:
    binding = value if isinstance(value, dict) else {}
    with patch_native_payload_authority_binding(binding):
        return REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY(
            value, entries
        )


def validate_synthetic_generated_controls(
    value: object,
    entries: object,
) -> dict:
    binding = value if isinstance(value, dict) else {}
    with patch_generated_control_authority_binding(binding):
        return REAL_VALIDATE_REVIEWED_GENERATED_CONTROL_MEMBERS(
            value, entries
        )


def validate_synthetic_declared_path_inventory(
    value: object,
    entries: object,
) -> tuple[str, ...]:
    binding = value if isinstance(value, dict) else {}
    with patch_declared_path_authority_binding(binding):
        return REAL_VALIDATE_PRESENTER_DECLARED_PATH_INVENTORY(
            value, entries
        )


def validate_legacy_mutation_strong_baseline(
    value: object,
    *,
    expected_phase: str,
) -> dict:
    """Keep the real validator live under a fixture-local closure identity."""

    closure = value.get("closure") if isinstance(value, dict) else None
    binding = {
        **runner.expected_native_binding(),
        "closure": closure,
    }
    with mock.patch.object(
        runner, "expected_native_binding", return_value=binding
    ):
        return REAL_VALIDATE_NATIVE_STRONG_SCAN_RECORD(
            value, expected_phase=expected_phase
        )


def synthetic_native_superset_fixture() -> dict:
    """Produce a complete small companion using the production builders."""

    roots = runner.expected_build_toolchain_static()["roots"]
    native_root_name = "sysroot_lib"
    native_root = Path(roots[native_root_name])
    payload_path = str(native_root / "fixture-presenter.so")
    output_path = str(native_root / "fixture-presenter.cache")
    filename = "fixture-native_1.0_amd64.deb"
    presenter_entry = runner.PresenterEntry(
        filename=filename,
        sha256="c" * 64,
        size=123,
    )
    presenter_identity = runner.PackageIdentity(
        package="fixture-native",
        version="1.0",
        architecture="amd64",
        filename=filename,
    )

    baseline_entries = synthetic_native_strong_baseline()
    expected_closure = runner._native_closure_from_strong_entries(
        baseline_entries
    )
    expected_closure_record = synthetic_native_closure_record(
        expected_closure
    )
    expected_binding = {
        **runner.expected_native_binding(),
        "closure": expected_closure_record,
    }

    payload_entry = {
        "mode": 0o644,
        "path": "fixture-presenter.so",
        "root": native_root_name,
        "sha256": "a" * 64,
        "size": 7,
        "type": "regular",
    }
    package_entry = {
        "entry": payload_entry,
        "path": payload_path,
        "payload_gid": 0,
        "payload_uid": 0,
    }
    union_entry = {
        **package_entry,
        "owners": [filename],
    }
    package_entries = [package_entry]
    package = {
        "archive_path_count": 1,
        "archive_paths": [payload_path],
        "archive_paths_sha256": runner.sha256_bytes(
            runner.canonical_bytes([payload_path])
        ),
        "entries": package_entries,
        "entries_sha256": runner.sha256_bytes(
            runner.canonical_bytes(package_entries)
        ),
        "entry_count": 1,
        "filename": filename,
        "member_count": 2,
        "regular_bytes": payload_entry["size"],
        "tar_sha256": "d" * 64,
        "tar_size": 2048,
    }
    payload_authority = {
        "aggregate": {
            "member_count": 2,
            "regular_bytes": payload_entry["size"],
            "tar_bytes": 2048,
        },
        "archive_path_count": 1,
        "archive_paths": [payload_path],
        "archive_paths_sha256": runner.sha256_bytes(
            runner.canonical_bytes([payload_path])
        ),
        "entries": [union_entry],
        "entries_sha256": runner.sha256_bytes(
            runner.canonical_bytes([union_entry])
        ),
        "entry_count": 1,
        "format": "expose-presenter-native-payload-authority-v1",
        "package_count": 1,
        "packages": [package],
        "roots": roots,
    }
    input_record = {
        "mode": payload_entry["mode"],
        "path": payload_path,
        "reviewed_owners": [filename],
        "sha256": payload_entry["sha256"],
        "size": payload_entry["size"],
        "type": "regular",
    }
    generator = {
        "mode": 0o755,
        "path": "/usr/bin/fixture-presenter-generator",
        "sha256": "e" * 64,
        "size": 11,
    }
    output = {
        "mode": 0o644,
        "path": output_path,
        "sha256": "b" * 64,
        "size": 9,
    }
    rule = {
        "control_files": [],
        "generator": generator,
        "input_set": {
            "count": 1,
            "directory": str(native_root),
            "paths": [payload_path],
            "sha256": runner.sha256_bytes(
                runner.canonical_bytes([input_record])
            ),
        },
        "output": output,
        "owner": {
            "architecture": presenter_identity.architecture,
            "filename": filename,
            "package": presenter_identity.package,
            "version": presenter_identity.version,
        },
        "role": "fixture-presenter-cache",
    }
    generated_record = {
        "control_files": [],
        "generator": synthetic_regular_state(
            generator, device=20, inode=2_001
        ),
        "input_directory_entries": [
            "fixture-presenter.cache",
            "fixture-presenter.so",
        ],
        "input_records": [input_record],
        "input_records_sha256": rule["input_set"]["sha256"],
        "legacy_path_state": None,
        "output": synthetic_regular_state(
            output, device=os.makedev(8, 1), inode=9_002
        ),
        "role": rule["role"],
    }
    generated_attestation = {
        "format": "expose-generated-native-output-attestation-v1",
        "records": [generated_record],
        "records_sha256": runner.sha256_bytes(
            runner.canonical_bytes([generated_record])
        ),
        "rule_count": 1,
        "status": "PASS",
    }

    payload_strong = {
        "device": os.makedev(8, 1),
        "gid": 0,
        "inode": 9_001,
        "mode": payload_entry["mode"],
        "nlink": 1,
        "path": payload_entry["path"],
        "root": payload_entry["root"],
        "sha256": payload_entry["sha256"],
        "size": payload_entry["size"],
        "type": "regular",
        "uid": 0,
        "xattrs": [],
    }
    output_strong = {
        "device": os.makedev(8, 1),
        "gid": 0,
        "inode": 9_002,
        "mode": output["mode"],
        "nlink": 1,
        "path": "fixture-presenter.cache",
        "root": native_root_name,
        "sha256": output["sha256"],
        "size": output["size"],
        "type": "regular",
        "uid": 0,
        "xattrs": [],
    }
    observed_entries = sorted(
        [*baseline_entries, output_strong, payload_strong],
        key=lambda item: (item["root"], item["path"]),
    )
    observed_closure = runner._native_closure_from_strong_entries(
        observed_entries
    )
    observed_closure_record = synthetic_native_closure_record(
        observed_closure
    )
    mount_topology = synthetic_native_mount_topology(roots)
    audit_paths = tuple(sorted((output_path, payload_path)))
    prestate_records = [
        {"exists": False, "path": path} for path in audit_paths
    ]
    prestate = {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": len(prestate_records),
        "records": prestate_records,
        "snapshot_sha256": runner.sha256_bytes(
            runner.canonical_bytes(prestate_records)
        ),
    }
    strong_by_path = {
        output_path: output_strong,
        payload_path: payload_strong,
    }
    after_records = [
        {
            "device": strong_by_path[path]["device"],
            "exists": True,
            "gid": strong_by_path[path]["gid"],
            "inode": strong_by_path[path]["inode"],
            "kind": "regular",
            "mode": strong_by_path[path]["mode"],
            "nlink": strong_by_path[path]["nlink"],
            "path": path,
            "sha256": strong_by_path[path]["sha256"],
            "size": strong_by_path[path]["size"],
            "uid": strong_by_path[path]["uid"],
        }
        for path in audit_paths
    ]
    after = {
        "claim_scope": prestate["claim_scope"],
        "path_count": len(after_records),
        "records": after_records,
        "snapshot_sha256": runner.sha256_bytes(
            runner.canonical_bytes(after_records)
        ),
    }
    delta = runner.presenter_path_delta(prestate, after)
    host_path = (
        ROOT
        / "native-toolchains"
        / f"{runner.UBUNTU_HOST_ID}.v1.json"
    )
    expected_host = runner.parse_json(
        host_path.read_bytes(), "synthetic Ubuntu host fixture"
    )
    expected_host = {
        **expected_host,
        "closure": expected_closure_record,
    }
    observed_host = {
        **expected_host,
        "closure": observed_closure_record,
    }
    immutable_union = {
        "native": expected_binding,
        "reattested_at": "2026-07-27T00:00:00.000000Z",
    }
    with (
        mock.patch.object(
            runner, "GENERATED_NATIVE_OUTPUT_RULES", (rule,)
        ),
        mock.patch.object(
            runner,
            "expected_native_binding",
            return_value=expected_binding,
        ),
        mock.patch.object(
            runner,
            "validate_presenter_native_payload_authority",
            REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY,
        ),
        patch_native_payload_authority_binding(payload_authority),
    ):
        companion = runner.native_presenter_superset_attestation(
            expected_host=expected_host,
            expected_closure=expected_closure,
            observed_host=observed_host,
            observed_closure=observed_closure,
            archive_declared_paths=(payload_path,),
            audit_paths=audit_paths,
            path_prestate=prestate,
            path_delta=delta,
            presenter_entries=(presenter_entry,),
            presenter_identities=(presenter_identity,),
            payload_authority=payload_authority,
            generated_attestation=generated_attestation,
            baseline_strong_entries=baseline_entries,
            baseline_mount_topology=mount_topology,
            observed_strong_entries=observed_entries,
            observed_second_strong_entries=observed_entries,
            observed_mount_topology=mount_topology,
            reattested_at=immutable_union["reattested_at"],
        )
    companion["immutable_union_sha256"] = runner.sha256_bytes(
        runner.canonical_bytes(immutable_union)
    )
    baseline_record = runner.native_strong_scan_record(
        baseline_entries,
        closure_record=expected_closure_record,
        mount_topology=mount_topology,
        phase="pre-presenter",
    )
    return {
        "archive_declared_paths": (payload_path,),
        "audit_paths": audit_paths,
        "baseline_entries": baseline_entries,
        "baseline_record": baseline_record,
        "companion": companion,
        "delta": delta,
        "expected_binding": expected_binding,
        "expected_closure": expected_closure,
        "expected_host": expected_host,
        "generated_attestation": generated_attestation,
        "immutable_union": immutable_union,
        "mount_topology": mount_topology,
        "observed_closure": observed_closure,
        "observed_entries": observed_entries,
        "observed_host": observed_host,
        "payload_authority": payload_authority,
        "prestate": prestate,
        "presenter_entries": (presenter_entry,),
        "presenter_identities": (presenter_identity,),
        "rules": (rule,),
    }


def validate_synthetic_native_superset(value: dict, fixture: dict) -> dict:
    with (
        mock.patch.object(
            runner,
            "GENERATED_NATIVE_OUTPUT_RULES",
            fixture["rules"],
        ),
        mock.patch.object(
            runner,
            "expected_native_binding",
            return_value=fixture["expected_binding"],
        ),
        mock.patch.object(
            runner,
            "validate_presenter_native_payload_authority",
            REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY,
        ),
        patch_native_payload_authority_binding(
            fixture["payload_authority"]
        ),
    ):
        return runner.validate_native_presenter_superset_evidence(
            value,
            immutable_union=fixture["immutable_union"],
            baseline_record=fixture["baseline_record"],
            archive_declared_paths=fixture[
                "archive_declared_paths"
            ],
            audit_paths=fixture["audit_paths"],
            path_prestate=fixture["prestate"],
            path_delta=fixture["delta"],
            presenter_entries=fixture["presenter_entries"],
            presenter_identities=fixture["presenter_identities"],
            payload_authority=fixture["payload_authority"],
            generated_attestation=fixture[
                "generated_attestation"
            ],
        )


_LEGACY_MUTATION_BASELINE_CACHE: dict | None = None


def legacy_mutation_baseline_fixture() -> dict:
    global _LEGACY_MUTATION_BASELINE_CACHE
    if _LEGACY_MUTATION_BASELINE_CACHE is None:
        _LEGACY_MUTATION_BASELINE_CACHE = copy.deepcopy(
            synthetic_native_superset_fixture()["baseline_record"]
        )
    return copy.deepcopy(_LEGACY_MUTATION_BASELINE_CACHE)


APT_FAILURE_CONTEXT_ARTIFACTS = (
    "apt-policy-preinstall.v2.json",
    "apt-policy.v2.json",
    "presenter-apt-cache-preinstall.v1.json",
    "presenter-apt-cache.v1.json",
    "presenter-control.v2.json",
    "presenter-controllers.v2.json",
    "presenter-environment.v2.json",
    "presenter-generated-control-authority.v1.json",
    "presenter-generated-output-policy.v1.json",
    "presenter-native-payload-authority.v1.json",
    "presenter-path-inventory.v2.json",
    "presenter-stage-preinstall.v2.json",
    "presenter-stage.v2.json",
)


def failure_root_control_fixture() -> dict:
    return {
        "device": 12,
        "inode": 23,
        "mode": 0o711,
        "path": (
            f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}"
        ),
        "uid": 0,
    }


def failure_workspace_fixture() -> dict:
    return {
        "identities": [
            {
                "device": 11,
                "gid": 1000,
                "inode": 21,
                "mode": 0o700,
                "path": "/fixture/workspace",
                "uid": 1000,
            },
            {
                "device": 11,
                "gid": 1000,
                "inode": 22,
                "mode": 0o700,
                "path": "/fixture/cargo-home",
                "uid": 1000,
            },
            {
                "device": 11,
                "gid": 1000,
                "inode": 23,
                "mode": 0o700,
                "path": "/fixture/target",
                "uid": 1000,
            },
        ],
        "paths": {
            "cargo_home": "/fixture/cargo-home",
            "manifest": "/fixture/workspace/Cargo.toml",
            "target": "/fixture/target",
            "vendor": "/fixture/cargo-cas/vendor",
            "workspace": "/fixture/workspace",
        },
    }


def write_failure_transaction_context(
    evidence: runner.EvidenceDirectory,
    *,
    workspace: bool = False,
) -> None:
    # @ref LLP 0151#routine-successor-transaction-binding — partial blockers
    # derive every process role from this sole root-control namespace.
    evidence.write_json(
        "root-control-namespace.v1.json",
        failure_root_control_fixture(),
    )
    if workspace:
        workspace_value = failure_workspace_fixture()
        evidence.write_json(
            "workspace.v1.json", workspace_value
        )
        static_toolchain = runner.expected_build_toolchain_static()
        toolchain = runner.BuildToolchain(
            paths={
                name: Path(path)
                for name, path in static_toolchain["paths"].items()
            },
            roots={
                name: Path(path)
                for name, path in static_toolchain["roots"].items()
            },
            identities=static_toolchain["identities"],
        )
        evidence.write_json(
            "build-environment.v1.json",
            {
                "environment": runner.clean_environment(
                    Path(workspace_value["paths"]["cargo_home"]),
                    Path(workspace_value["paths"]["target"]),
                    Path(workspace_value["paths"]["workspace"]),
                    toolchain,
                ),
                "owner": {
                    "gid": 1000,
                    "uid": 1000,
                    "user": runner.BUILD_USER,
                },
                "toolchain": static_toolchain,
            },
        )
        evidence.write_json(
            "build-input-locators.v1.json",
            build_input_locators_fixture(),
        )


def session_b_failure_process_fixture(
    *,
    returncode: int = 0,
    stderr: bytes = b"",
    stdout: bytes = b"",
) -> tuple[dict, dict]:
    success = success_receipt()
    unit = runner.transaction_unit(FIXTURE_TRANSACTION, "session-b")
    root_control = Path(failure_root_control_fixture()["path"])
    nonce = success["session_b"]["report"]["session"]["run_nonce"]
    environment = {
        "DISPLAY": success["x11"]["display"],
        "HOME": "/fixture/workspace",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
        "XAUTHORITY": str(root_control / "Xauthority"),
    }
    process = offline_process_fixture(
        [
            controller_identities_fixture()["python"]["path"],
            "-I",
            str(runner.SCRIPT_PATH),
            "_session-b-child",
            "--binary",
            success["binary"]["path"],
            "--display",
            success["x11"]["display"],
            "--home",
            "/fixture/workspace",
            "--run-nonce",
            nonce,
            "--xdpyinfo",
            "/usr/bin/xdpyinfo",
            "--xauthority",
            str(root_control / "Xauthority"),
            "--wrong-xauthority",
            str(root_control / "wrong-Xauthority"),
        ],
        unit,
        environment=environment,
        main_pid=7018,
        namespace="net:[4026533018]",
        stderr=stderr,
        stdout=stdout,
    )
    process["returncode"] = returncode
    return success, process


def write_session_b_failure_context(
    evidence: runner.EvidenceDirectory,
    success: dict,
    process: dict | None,
) -> None:
    evidence.write_json("binary.v1.json", success["binary"])
    evidence.write_json(
        "controller-identities.v1.json",
        controller_identities_fixture(),
    )
    evidence.write_json(
        "presenter-tool-identities.v1.json",
        {
            "xdpyinfo": {
                "path": "/usr/bin/xdpyinfo",
                "sha256": "4" * 64,
                "size": 321,
            }
        },
    )
    write_failure_transaction_context(evidence, workspace=True)
    if process is not None:
        evidence.write_json("session-b-process.v2.json", process)


def write_apt_failure_context(
    evidence: runner.EvidenceDirectory,
    fixtures: dict[str, dict],
) -> None:
    # @ref LLP 0151#routine-successor-transaction-binding — a root APT
    # blocker is credible only when its exact pre-mutation transaction inputs
    # accompany it; omit terminal-success-only artifacts from this fixture.
    for name in APT_FAILURE_CONTEXT_ARTIFACTS:
        evidence.write_json(name, fixtures[name])
    write_failure_transaction_context(evidence, workspace=True)


APT_MUTATION_FAILURE_CONTEXT_ARTIFACTS = (
    "apt-install-attempt.v2.json",
    "apt-policy-poststate.v2.json",
    "apt-simulation.raw.v2.json",
    "apt-simulation.v2.json",
    "dpkg-audit.raw.v2.json",
    "dpkg-poststate.raw.v2.json",
    "dpkg-poststate.v1.json",
    "dpkg-prestate.raw.v2.json",
    "dpkg-prestate.v2.json",
    "presenter-apt-cache-poststate.v1.json",
    "presenter-controller-seal.v2.json",
    "presenter-control-process.raw.v2.json",
    "presenter-generated-preexisting-authority.v1.json",
    "presenter-immutable-postinstall.v2.json",
    "presenter-immutable-preinstall.v2.json",
    "presenter-immutable-unseal.v2.json",
    "presenter-package-seal.v2.json",
    "presenter-stage-postinstall.v2.json",
)


def write_apt_mutation_failure_context(
    evidence: runner.EvidenceDirectory,
    fixtures: dict[str, dict],
    *,
    failure: dict,
    installation: dict | None,
    include_recovery: bool = True,
    include_attempt: bool = True,
    attempt_override: dict | None = None,
) -> None:
    write_apt_failure_context(evidence, fixtures)
    for name in APT_MUTATION_FAILURE_CONTEXT_ARTIFACTS:
        if name == "apt-install-attempt.v2.json":
            if not include_attempt:
                continue
            value = (
                fixtures[name]
                if attempt_override is None
                else attempt_override
            )
        else:
            value = fixtures[name]
        evidence.write_json(name, value)

    declared_paths = fixtures[
        "presenter-path-inventory.v2.json"
    ]["paths"]
    generated_paths = [
        rule["output"]["path"]
        for rule in fixtures[
            "presenter-generated-output-policy.v1.json"
        ]["rules"]
    ]
    audit_paths = sorted(set(declared_paths) | set(generated_paths))
    prestate_records = [
        {"exists": False, "path": path} for path in audit_paths
    ]
    prestate = {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": len(prestate_records),
        "records": prestate_records,
        "snapshot_sha256": runner.sha256_bytes(
            runner.canonical_bytes(prestate_records)
        ),
    }
    evidence.write_json(
        "presenter-path-prestate.v1.json", prestate
    )
    evidence.write_json(
        "presenter-path-delta.v1.json",
        runner.presenter_path_delta(prestate, prestate),
    )
    evidence.write_json(
        "native-prepresenter-baseline.v1.json",
        legacy_mutation_baseline_fixture(),
    )
    evidence.write_json(
        "presenter-helper-environment.v1.json",
        {
            "environment": runner.presenter_helper_environment(),
            "format":
                "expose-developer-presenter-helper-environment-v1",
            "helper_path_class":
                "ambient Ubuntu developer-control",
            **runner.NONCREDIT_FIELDS,
        },
    )
    if include_recovery:
        assert installation is not None
        evidence.write_json(
            "presenter-install-recovery.v1.json",
            {
                "dirty_host_possible": True,
                "disposition": (
                    "stop transaction; inspect retained dpkg poststate "
                    "and audit before any manual recovery"
                ),
                "dpkg_audit_available": True,
                "dpkg_audit_exit": 0,
                "dpkg_audit_stdout_sha256": runner.sha256_bytes(b""),
                "installation_exit": installation["returncode"],
                "poststate_installed_count": fixtures[
                    "dpkg-poststate.v1.json"
                ]["installed_count"],
                "prestate_installed_count": fixtures[
                    "dpkg-prestate.v2.json"
                ]["installed_count"],
            },
        )
    evidence.write_json(
        "presenter-dirty-host-state.v1.json",
        {
            "changed_path_evidence_complete": True,
            "collection_failures": [],
            "dirty_host_possible": True,
            "dpkg_audit_complete": True,
            "dpkg_poststate_complete": True,
            "disposition": (
                "presenter packages may remain installed or partially "
                "configured; preserve host for bounded recovery"
            ),
            "original_failure": failure,
            "post_presenter_union_reattested": False,
            "v5_immutable_union_reattested": False,
        },
    )
    workspace = failure_workspace_fixture()
    evidence.write_json(
        "mutable-root-cleanup.v1.json",
        {
            "roots": [
                {"identity": identity, "removed": True}
                for identity in reversed(workspace["identities"])
            ],
            "status": "PASS",
        },
    )
    root_identity = failure_root_control_fixture()
    evidence.write_json(
        "root-control-cleanup.v1.json",
        {
            "identity": root_identity,
            "path": root_identity["path"],
            "removed": True,
        },
    )


def success_receipt() -> dict:
    report, binary, _, _ = session_b_fixture()
    session_a_report, session_a_binary, _ = session_a_fixture()
    assert session_a_binary == binary
    root_control = (
        runner.ROOT_CONTROL_PARENT
        / f"{runner.ROOT_CONTROL_PREFIX}{FIXTURE_TRANSACTION}"
    )
    workspace = Path("/fixture/workspace")
    session_a_unit = runner.transaction_unit(
        FIXTURE_TRANSACTION, "session-a"
    )
    unit = runner.transaction_unit(FIXTURE_TRANSACTION, "session-b")
    for report_value, report_unit in (
        (session_a_report, session_a_unit),
        (report, unit),
    ):
        for role in ("host_process", "worker_process"):
            report_value["session"][role]["transient_unit"] = report_unit
            report_value["session"][role][
                "cgroup_path"
            ] = f"/system.slice/{report_unit}.service"
    nonce = "d" * 64
    report["session"]["run_nonce"] = nonce
    title = f"Expose · Exact Developer Pixel Proof · {nonce}"
    session_teardown = offline_unit_teardown_fixture(unit)
    session_a_teardown = offline_unit_teardown_fixture(session_a_unit)
    session_boundary = offline_boundary_fixture(
        unit,
        main_pid=7002,
        namespace="net:[4026533002]",
        environment={
            "DISPLAY": ":42",
            "HOME": str(workspace),
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
            "XAUTHORITY": str(root_control / "Xauthority"),
        },
    )
    session_a_boundary = offline_boundary_fixture(
        session_a_unit,
        main_pid=7001,
        namespace="net:[4026533001]",
        environment={
            "HOME": str(workspace),
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
        },
    )
    xvnc_unit = runner.transaction_unit(FIXTURE_TRANSACTION, "xvnc")
    xfce_unit = runner.transaction_unit(FIXTURE_TRANSACTION, "xfce")
    xvnc_teardown = presenter_unit_teardown_fixture(xvnc_unit)
    xfce_teardown = presenter_unit_teardown_fixture(xfce_unit)
    process_teardowns = []
    for session_name, report_value in (
        ("session-a", session_a_report),
        ("session-b", report),
    ):
        for role in ("host", "worker"):
            process = report_value["session"][f"{role}_process"]
            process_teardowns.append(
                {
                    "gone": True,
                    "pid": process["pid"],
                    "recorded_start_ticks":
                        process["proc_start_ticks"],
                    "role": role,
                    "session": session_name,
                }
            )
    process_teardowns[0]["pid_reused_with_start_ticks"] = (
        process_teardowns[0]["recorded_start_ticks"] + 1000
    )
    value = runner.base_receipt("Developer pixel round trip", expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
    value.update(
        {
            "artifacts": {"sha256sums_finalized": True},
            "authority": runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
            "binary": binary,
            "external_transport": {
                "close": transport_close_fixture(transport_start_fixture()),
                "start": transport_start_fixture(),
                "status": "PASS",
            },
            "input_inventory": {"claim_scope": "fixture"},
            "native_input_disposition": {
                "exact_v5_physical_last_phase": "session-a",
                "new_native_build_inputs_admitted": False,
                "post_presenter_state": (
                    "unchanged-v5-plus-attributed-presenter-state"
                ),
            },
            "offline_boundary": {
                "session_a": runner.boundary_receipt_v1_projection(
                    session_a_boundary
                ),
                "session_b": runner.boundary_receipt_v1_projection(
                    session_boundary
                ),
                "verified": True,
            },
            "operator_attestation": {
                "closed": True,
                "native_pointer": True,
                "observed_initial": True,
                "observed_update": True,
            },
            "presenter": {"installed_count": 159, "plan_exact": True},
            "session_a": {
                "report": session_a_report,
                "report_sha256": runner.sha256_bytes(
                    runner.canonical_bytes(session_a_report)
                ),
                "status": "PASS",
            },
            "session_b": {
                "report": report,
                "report_sha256": runner.sha256_bytes(
                    runner.canonical_bytes(report)
                ),
                "status": "PASS",
            },
            "teardown": {
                "display_socket_gone": True,
                "listener_gone": True,
                "mutable_roots_removed": True,
                "root_control_removed": True,
                "status": "PASS",
                "surviving_processes": process_teardowns,
                "surviving_units": [
                    {
                        "status": "PASS",
                        "teardown": session_a_teardown,
                        "unit": session_a_unit,
                    },
                    {
                        "status": "PASS",
                        "teardown": session_teardown,
                        "unit": unit,
                    },
                    xvnc_teardown,
                    xfce_teardown,
                ],
                "units": [xvnc_teardown, xfce_teardown],
                "x11_window_gone": True,
            },
            "x11": {
                "display": ":42",
                "rfb_port": 59042,
                "title": title,
                "window_id": 123,
                "xvnc": {
                    "argv": [
                        "/usr/bin/Xtigervnc",
                        ":42",
                        "-localhost",
                        "yes",
                        "-rfbport",
                        "59042",
                        "-SecurityTypes",
                        "VncAuth",
                        "-nolisten",
                        "tcp",
                    ],
                    "control_group":
                        f"/system.slice/{xvnc_unit}.service",
                    "main_pid": 777,
                    "process": {
                        "cgroup_path":
                            f"/system.slice/{xvnc_unit}.service",
                        "executable": "/usr/bin/Xtigervnc",
                        "executable_device": 51,
                        "executable_inode": 61,
                        "executable_sha256": "e" * 64,
                        "pid": 777,
                        "proc_start_ticks": 888,
                        "process_group": 777,
                        "unit": xvnc_unit,
                    },
                    "status": "active",
                    "unit": xvnc_unit,
                },
                "xfce": {
                    "argv": ["/usr/bin/startxfce4"],
                    "control_group":
                        f"/system.slice/{xfce_unit}.service",
                    "main_pid": 778,
                    "process": {
                        "cgroup_path":
                            f"/system.slice/{xfce_unit}.service",
                        "executable": "/usr/bin/xfce4-session",
                        "executable_device": 52,
                        "executable_inode": 62,
                        "executable_sha256": "c" * 64,
                        "pid": 778,
                        "proc_start_ticks": 889,
                        "process_group": 778,
                        "unit": xfce_unit,
                    },
                    "status": "active",
                    "unit": xfce_unit,
                },
            },
        }
    )
    return value


def session_b_checkpoint_fixtures(
    receipt: dict,
) -> tuple[dict, dict]:
    report = receipt["session_b"]["report"]
    session = report["session"]
    common = {
        "complete_exec_set_observed": False,
        "complete_read_set_observed": False,
        "evidence_class": runner.EVIDENCE_CLASS,
        "format": "exact-developer-pixel-proof-checkpoint-v1",
        "host_process": session["host_process"],
        "human_readability_observed": False,
        "llp_0143_credited_admission": False,
        "pinned_real_producer_host_credit": False,
        "retroactive_credit_permitted": False,
        "run_nonce": session["run_nonce"],
        "window_title": receipt["x11"]["title"],
        "worker_process": session["worker_process"],
    }
    initial = {
        **common,
        "action_receipt": None,
        "checkpoint": "initial-count-0-visible",
        "frame_sha256": session["initial_frame_sha256"],
        "projection": session["initial_projection"],
    }
    updated = {
        **common,
        "action_receipt": session["action_receipt"],
        "checkpoint": "updated-count-1-visible",
        "frame_sha256": session["update_frame_sha256"],
        "projection": session["update_projection"],
    }
    return initial, updated


def write_success_receipt_artifacts(root: Path, receipt: dict) -> None:
    initial, updated = session_b_checkpoint_fixtures(receipt)
    report = receipt["session_b"]["report"]
    unit = report["session"]["host_process"]["transient_unit"]
    root_control = (
        runner.ROOT_CONTROL_PARENT
        / f"{runner.ROOT_CONTROL_PREFIX}{FIXTURE_TRANSACTION}"
    )
    workspace = Path("/fixture/workspace")
    cargo_home = Path("/fixture/cargo-home")
    target = Path("/fixture/target")
    session_a_report = receipt["session_a"]["report"]
    session_a_unit = session_a_report["session"]["host_process"][
        "transient_unit"
    ]
    session_a_environment = {
        "HOME": str(workspace),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
    }
    session_b_environment = {
        "DISPLAY": receipt["x11"]["display"],
        "HOME": str(workspace),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
        "XAUTHORITY": str(root_control / "Xauthority"),
    }
    self_check_report = self_check_fixture()
    self_check_stdout = runner.canonical_bytes(self_check_report)
    self_check_unit = runner.transaction_unit(
        FIXTURE_TRANSACTION, "self-checks"
    )
    metadata_stdout = (
        json.dumps(cargo_metadata_fixture(), separators=(",", ":")) + "\n"
    ).encode()
    metadata_unit = runner.transaction_unit(FIXTURE_TRANSACTION, "metadata")
    static_toolchain = runner.expected_build_toolchain_static()
    toolchain = runner.BuildToolchain(
        paths={
            name: Path(path)
            for name, path in static_toolchain["paths"].items()
        },
        roots={
            name: Path(path)
            for name, path in static_toolchain["roots"].items()
        },
        identities=static_toolchain["identities"],
    )
    build_environment = runner.clean_environment(
        cargo_home, target, workspace, toolchain
    )
    cargo_path = toolchain.paths["cargo"]
    access_environment = {
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "HOME": str(workspace),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "PYTHONDONTWRITEBYTECODE": "1",
        "TZ": "UTC",
    }
    access_report = {
        "effective_gid": 1000,
        "effective_uid": 1000,
        "format": "exact-developer-build-user-access-v1",
        "status": "PASS",
        "toolchain": static_toolchain,
    }
    access_unit = runner.transaction_unit(FIXTURE_TRANSACTION, "access")
    access_argv = [
        controller_identities_fixture()["python"]["path"],
        "-I",
        str(runner.SCRIPT_PATH),
        "_build-user-probe",
        "--expose-root",
        str(runner.REPOSITORY_ROOT),
        "--exact-root",
        "/fixture/exact",
        "--cargo-cas-root",
        "/fixture/cargo-cas",
        "--native-cas-root",
        "/fixture/native-cas",
        "--git",
        "/usr/bin/git",
        "--expected-expose-commit",
        FIXTURE_EXPOSE_COMMIT,
    ]
    access_process = offline_process_fixture(
        access_argv,
        access_unit,
        environment=access_environment,
        main_pid=7006,
        namespace="net:[4026533006]",
        stdout=runner.canonical_bytes(access_report),
    )
    build_unit = runner.transaction_unit(FIXTURE_TRANSACTION, "build")
    build_process = offline_process_fixture(
        runner.cargo_build_argv(
            cargo_path, Path("/fixture/workspace/Cargo.toml")
        ),
        build_unit,
        environment=build_environment,
        main_pid=7007,
        namespace="net:[4026533007]",
    )
    initial_png = b"\x89PNG\r\n\x1a\nfixture-initial"
    updated_png = b"\x89PNG\r\n\x1a\nfixture-updated"
    captures = {
        "initial": {
            "capture_tool_sha256": "f" * 64,
            "frame_sha256": initial["frame_sha256"],
            "projection_sha256": runner.sha256_bytes(
                runner.canonical_bytes(initial["projection"])
            ),
            "sha256": runner.sha256_bytes(initial_png),
            "window_id": receipt["x11"]["window_id"],
        },
        "updated": {
            "capture_tool_sha256": "f" * 64,
            "frame_sha256": updated["frame_sha256"],
            "projection_sha256": runner.sha256_bytes(
                runner.canonical_bytes(updated["projection"])
            ),
            "sha256": runner.sha256_bytes(updated_png),
            "window_id": receipt["x11"]["window_id"],
        },
    }
    xauthority_proof = {
        "correct_authority": {
            "exit": 0,
            "stdout_sha256": "8" * 64,
        },
        "format": "expose-developer-xauthority-proof-v1",
        "wrong_authority": {
            "exit": 1,
            "stderr_sha256": "9" * 64,
        },
    }
    session_b_stdout = (
        runner.canonical_bytes(xauthority_proof)
        + runner.canonical_bytes(initial)
        + runner.canonical_bytes(updated)
        + runner.canonical_bytes(report)
    )
    presenter_tools = {
        "scrot": {
            "path": "/usr/bin/scrot",
            "sha256": "f" * 64,
            "size": 456,
        },
        "startxfce4": {
            "path": "/usr/bin/startxfce4",
            "sha256": "d" * 64,
            "size": 789,
        },
        "xdpyinfo": {
            "path": "/usr/bin/xdpyinfo",
            "sha256": "4" * 64,
            "size": 321,
        },
        "xvnc": {
            "path": "/usr/bin/Xtigervnc",
            "sha256": "e" * 64,
            "size": 123,
        },
    }
    session_b_process = offline_process_fixture(
        [
            controller_identities_fixture()["python"]["path"],
            "-I",
            str(runner.SCRIPT_PATH),
            "_session-b-child",
            "--binary",
            receipt["binary"]["path"],
            "--display",
            receipt["x11"]["display"],
            "--home",
            str(workspace),
            "--run-nonce",
            report["session"]["run_nonce"],
            "--xdpyinfo",
            presenter_tools["xdpyinfo"]["path"],
            "--xauthority",
            str(root_control / "Xauthority"),
            "--wrong-xauthority",
            str(root_control / "wrong-Xauthority"),
        ],
        unit,
        environment=session_b_environment,
        main_pid=7002,
        namespace="net:[4026533002]",
        stdout=session_b_stdout,
    )
    session_a_process = offline_process_fixture(
        runner.fixed_integration_argv(
            Path(receipt["binary"]["path"]), "automated"
        ),
        session_a_unit,
        environment=session_a_environment,
        main_pid=7001,
        namespace="net:[4026533001]",
        stdout=runner.canonical_bytes(session_a_report),
    )
    self_check_process = offline_process_fixture(
        runner.fixed_integration_argv(
            Path(receipt["binary"]["path"]), "self-checks"
        ),
        self_check_unit,
        environment=session_a_environment,
        main_pid=7003,
        namespace="net:[4026533003]",
        stdout=self_check_stdout,
    )
    metadata_process = offline_process_fixture(
        runner.cargo_metadata_argv(
            cargo_path, Path("/fixture/workspace/Cargo.toml")
        ),
        metadata_unit,
        environment=build_environment,
        main_pid=7004,
        namespace="net:[4026533004]",
        stdout=metadata_stdout,
    )
    artifacts = {
        **presenter_success_artifact_fixtures(receipt),
        "binary.v1.json": receipt["binary"],
        "controller-identities.v1.json": controller_identities_fixture(),
        "external-transport-start.v1.json":
            receipt["external_transport"]["start"],
        "external-transport-close.v1.json":
            receipt["external_transport"]["close"],
        "session-b-terminal.v1.json": report,
        "session-b-initial-checkpoint.v1.json": initial,
        "session-b-updated-checkpoint.v1.json": updated,
        "session-b-checkpoint-authority.v1.json":
            runner.checkpoint_authority_record(
                initial,
                updated,
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                run_nonce=report["session"]["run_nonce"],
                unit=unit,
            ),
        "session-b-process.v2.json": session_b_process,
        "session-a-report.v1.json": session_a_report,
        "session-a-process.v2.json": session_a_process,
        "self-checks-report.v1.json": self_check_report,
        "self-checks-process.v2.json": self_check_process,
        "cargo-metadata.v2.json": metadata_process,
        "build-user-access.v2.json": {
            "process": access_process,
            "report": access_report,
        },
        "build-user-access.raw.v2.json": access_process,
        "build-input-locators.v1.json":
            build_input_locators_fixture(),
        "cargo-build.v2.json": build_process,
        "build-environment.v1.json": {
            "environment": build_environment,
            "owner": {
                "gid": 1000,
                "uid": 1000,
                "user": runner.BUILD_USER,
            },
            "toolchain": static_toolchain,
        },
        "presenter-tool-identities.v1.json": presenter_tools,
        "presenter-tool-reattest.v1.json": {
            "identities": presenter_tools,
            "status": "PASS",
        },
        "xauthority-proof.v1.json": xauthority_proof,
        "presenter-installed-paths.v1.json": {
            "records": [
                {
                    "kind": "regular",
                    "path": "/usr/bin/Xtigervnc",
                    "sha256": "e" * 64,
                },
                {
                    "kind": "regular",
                    "path": "/usr/bin/startxfce4",
                    "sha256": "d" * 64,
                },
                {
                    "kind": "regular",
                    "path": "/usr/bin/xfce4-session",
                    "sha256": "c" * 64,
                },
            ]
        },
        "window-captures.v1.json": captures,
        "vnc-listener.v1.json": {
            "listeners": [
                {
                    "address": "0100007F",
                    "inode": "999",
                    "port": 59042,
                    "process_descriptors": ["7"],
                    "table": "tcp",
                }
            ],
            "loopback_connect": "PASS",
            "pid": 777,
            "port": 59042,
            "x11_unix_sockets": ["fixture"],
        },
        "teardown.v1.json": receipt["teardown"],
        "workspace.v1.json": {
            "identities": [
                {
                    "device": 11,
                    "gid": 1000,
                    "inode": 21,
                    "mode": 0o700,
                    "path": "/fixture/workspace",
                    "uid": 1000,
                },
                {
                    "device": 11,
                    "gid": 1000,
                    "inode": 22,
                    "mode": 0o700,
                    "path": "/fixture/cargo-home",
                    "uid": 1000,
                },
                {
                    "device": 11,
                    "gid": 1000,
                    "inode": 23,
                    "mode": 0o700,
                    "path": "/fixture/target",
                    "uid": 1000,
                },
            ],
            "paths": {
                "cargo_home": "/fixture/cargo-home",
                "manifest": "/fixture/workspace/Cargo.toml",
                "target": "/fixture/target",
                "vendor": "/fixture/cargo-cas/vendor",
                "workspace": "/fixture/workspace",
            },
        },
        "mutable-root-cleanup.v1.json": {
            "roots": [
                {
                    "identity": {
                        "device": 11,
                        "gid": 1000,
                        "inode": 23,
                        "mode": 0o700,
                        "path": "/fixture/target",
                        "uid": 1000,
                    },
                    "removed": True,
                },
                {
                    "identity": {
                        "device": 11,
                        "gid": 1000,
                        "inode": 22,
                        "mode": 0o700,
                        "path": "/fixture/cargo-home",
                        "uid": 1000,
                    },
                    "removed": True,
                },
                {
                    "identity": {
                        "device": 11,
                        "gid": 1000,
                        "inode": 21,
                        "mode": 0o700,
                        "path": "/fixture/workspace",
                        "uid": 1000,
                    },
                    "removed": True,
                },
            ],
            "status": "PASS",
        },
        "root-control-namespace.v1.json": {
            "device": 12,
            "inode": 23,
            "mode": 0o711,
            "path": "/var/lib/expose-llp0151-r4-0123456789abcdef",
            "uid": 0,
        },
        "root-control-cleanup.v1.json": {
            "identity": {
                "device": 12,
                "inode": 23,
                "mode": 0o711,
                "path": "/var/lib/expose-llp0151-r4-0123456789abcdef",
                "uid": 0,
            },
            "path": "/var/lib/expose-llp0151-r4-0123456789abcdef",
            "removed": True,
        },
        **{
            name: {
                **immutable_union_fixture(),
                "reattested_at": "2026-07-26T00:00:01.000000Z",
            }
            for name in runner.SUCCESS_REATTESTATION_ARTIFACTS
        },
    }
    for name, value in artifacts.items():
        (root / name).write_bytes(runner.canonical_bytes(value))
    (root / "initial-window.png").write_bytes(initial_png)
    (root / "updated-window.png").write_bytes(updated_png)


def started_record() -> dict:
    return {
        "authority": runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
        "evidence_class": runner.EVIDENCE_CLASS,
        "format": runner.FORMAT_STARTED,
        **runner.NONCREDIT_FIELDS,
        "preflight": immutable_union_fixture(),
        "started_at": "2026-07-26T00:00:00.000000Z",
    }


def success_started_record() -> dict:
    return started_record()


def llp0147_authority_fixture() -> dict:
    return {
        "acceptance_record": {
            "git_blob": "3e4f4ff6aea1f178adfd01df69f74254484216a1",
            "sha256": (
                "c90c3ab3e6e632af4aadfd8b5d930dc81cd5bc9962584d7a2e7db496d2a1edf7"
            ),
        },
        "accepted_plan": {
            "git_blob": "bbe40282b7ef232c333d42a88e35d55a2dd59505",
            "sha256": (
                "09392e0a9a486a8d1190169af9d50092fe5631786523bf48aa58f99b80916d04"
            ),
        },
        "preacceptance_plan": {
            "git_blob": "49459f918f60eb4ffdcef2d98c45e8196dde48ae",
            "sha256": (
                "42b58c15c9a9e05635bda1d5715f0fc081f45fb429135d91160c6b6dda0bef4e"
            ),
        },
    }


def llp0148_authority_fixture() -> dict:
    return {
        "acceptance_record": {
            "git_blob": "9763fb11a5833cea0b36d462cd2e057a190ac071",
            "sha256": (
                "9877e8434055925379e5a7bfe953fa9daddfe03acf109c7734d0eb78395d1bff"
            ),
        },
        "accepted_plan": {
            "git_blob": "b4688597d924d5b1ad8b3d736111b1ee86b8866a",
            "sha256": (
                "9703ed8cb6ac0fe6ef8bf1dcf563d03d9c2e10af0d7116df03f61c41fe1dfee2"
            ),
        },
        "preacceptance_plan": {
            "git_blob": "d14d94c4a4a3da95c16530a12e0b3214ef86b00e",
            "sha256": (
                "1ca02772c37fb7bfe251857d4d970546f6c22bf9fa7eb5058166bc645ce5ea98"
            ),
        },
    }


def llp0149_authority_fixture() -> dict:
    """Return the closed predecessor authority, never the successor."""

    return {
        "acceptance_record": {
            "git_blob": "d440d90ce08a0fb780bbcb0edb5c3b22dcd64375",
            "sha256": (
                "446e8b345900b1a2eca3e2a9537e4cf276de9d536401c8ba05a1d37b3248375b"
            ),
        },
        "accepted_plan": {
            "git_blob": "08a6d6d361da29c67ad4df5da155bff6fc36cc90",
            "sha256": (
                "c6ac7991f38e2be5c91cf22bb92371cc943748fdf251fe95be801ae8390d17cf"
            ),
        },
        "preacceptance_plan": {
            "git_blob": "005ce39812f1c4d9447af4f75a6f600a7a1bf804",
            "sha256": (
                "d41c8d18b64c0ef0ceb44af5232c857def3d742eabdc013769b510a359a496b9"
            ),
        },
    }


def llp0150_consumed_authority_fixture() -> dict:
    """Return LLP 0150's old accepted-Plan authority shape."""

    return {
        "acceptance_record": {
            "git_blob": runner.LLP0150_ACCEPTANCE_RECORD_BLOB,
            "sha256": runner.LLP0150_ACCEPTANCE_RECORD_SHA256,
        },
        "accepted_plan": {
            "git_blob": runner.LLP0150_PLAN_BLOB,
            "sha256": runner.LLP0150_PLAN_SHA256,
        },
        "preacceptance_plan": {
            "git_blob": runner.LLP0150_PREACCEPTANCE_PLAN_BLOB,
            "sha256": runner.LLP0150_PREACCEPTANCE_PLAN_SHA256,
        },
    }


def implementation_repository_fixture() -> tuple[mock.Mock, dict[str, bytes]]:
    raw_by_blob: dict[str, bytes] = {}
    path_blobs: dict[str, str] = {}
    for relative_path in runner.IMPLEMENTATION_SOURCE_PATHS.values():
        relative = relative_path.as_posix()
        raw = (runner.REPOSITORY_ROOT / relative_path).read_bytes()
        blob = runner.acquire.git_blob_sha1(raw)
        raw_by_blob[blob] = raw
        path_blobs[relative] = blob
    repository = mock.Mock()
    repository.commit = FIXTURE_EXPOSE_COMMIT
    repository.root = runner.REPOSITORY_ROOT
    repository.blob_id.side_effect = path_blobs.__getitem__
    repository.command.side_effect = (
        lambda operation, kind, blob, maximum: raw_by_blob[blob]
    )
    return repository, raw_by_blob


def self_check_fixture() -> dict:
    return {
        "checks": list(runner.SELF_CHECKS),
        "evidence_class": runner.EVIDENCE_CLASS,
        "format": runner.SELF_CHECK_FORMAT,
        "human_readability_observed": False,
        **runner.NONCREDIT_FIELDS,
        "status": "passed",
    }


def cargo_metadata_fixture() -> dict:
    return {
        "resolve": {
            "nodes": [
                {
                    "dependencies": [],
                    "deps": [],
                    "features": list(runner.SERDE_JSON_FEATURES),
                    "id": runner.SERDE_JSON_PACKAGE_ID,
                },
                {
                    "features": [],
                    "id": "path+file:///fixture#unrelated@0.1.0",
                },
            ],
            "root": "path+file:///fixture#integration@0.1.0",
        },
        "version": 1,
    }


def synthetic_ordering_proof_repository(
    root: Path,
) -> tuple[mock.Mock, dict[str, dict[str, object]], dict[str, bytes]]:
    identities: dict[str, dict[str, object]] = {}
    blobs: dict[str, bytes] = {}
    path_blobs: dict[str, str] = {}
    for index, relative in enumerate(runner.ORDERING_PROOF_IDENTITIES):
        raw = f"ordering-proof-fixture-{index}:{relative}\n".encode()
        blob = runner.acquire.git_blob_sha1(raw)
        identities[relative] = {
            "git_blob": blob,
            "sha256": runner.sha256_bytes(raw),
            "size": len(raw),
        }
        blobs[blob] = raw
        path_blobs[relative] = blob
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)
    repository = mock.Mock()
    repository.root = root
    repository.command.side_effect = (
        lambda operation, kind, blob, maximum: blobs[blob]
    )
    repository.blob_id.side_effect = path_blobs.__getitem__
    return repository, identities, blobs


def transport_start_fixture() -> dict:
    nonce = "d" * 64
    process = {
        "executable": "/usr/bin/ssh",
        "executable_device": 1,
        "executable_inode": 2,
        "executable_sha256": "a" * 64,
        "pid": 123,
        "popen_owned": True,
        "process_group": 123,
        "start_monotonic_ns": 456,
    }
    return {
        "format": "exact-developer-external-transport-start-v1",
        "identity_agent": {
            "device": 3,
            "inode": 4,
            "mode": 0o600,
            "path": "<ssh-agent-socket>",
            "unix_socket": True,
        },
        "known_hosts_sha256": runner.INPUT_FILE_IDENTITIES[
            "known_hosts.expo-build-1000"
        ][1],
        "lsof_identity": {
            "path": "/usr/sbin/lsof",
            "sha256": "b" * 64,
            "size": 1234,
        },
        "listener": {
            "address": "127.0.0.1",
            "family": "IPv4",
            "port": 15999,
            "protocol": "TCP",
            "process_descriptors": ["7"],
            "process_pid": 123,
        },
        "local_host": "127.0.0.1",
        "local_port": 15999,
        "nonce": nonce,
        "process": process,
        "proof_producer": "developer-runner-tunnel-v1",
        "remote_host": "127.0.0.1",
        "remote_port": 59042,
        "sanitized_argv": [
            "/usr/bin/ssh",
            "-F",
            "/dev/null",
            "-o",
            "BatchMode=yes",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "IdentityAgent=<ssh-agent-socket>",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UserKnownHostsFile=<pinned-known-hosts>",
            "-o",
            "GlobalKnownHostsFile=/dev/null",
            "-o",
            "NumberOfPasswordPrompts=0",
            "-o",
            "KbdInteractiveAuthentication=no",
            "-o",
            "PasswordAuthentication=no",
            "-o",
            "ExitOnForwardFailure=yes",
            "-o",
            "ServerAliveInterval=15",
            "-o",
            "ServerAliveCountMax=3",
            "-o",
            "ConnectTimeout=15",
            "-o",
            "LogLevel=ERROR",
            "-N",
            "-T",
            "-L",
            "127.0.0.1:15999:127.0.0.1:59042",
            "ccheever@100.65.137.99",
        ],
        "started_at": "2026-07-26T07:00:00Z",
        "transport_host": "expo-build-1000",
    }


def transport_close_fixture(start: dict) -> dict:
    return {
        "closed_at": "2026-07-26T07:30:00Z",
        "format": "exact-developer-external-transport-close-v1",
        "listener_absent_tcp": True,
        "listener_absent_tcp6": True,
        "local_host": start["local_host"],
        "local_port": start["local_port"],
        "nonce": start["nonce"],
        "process": start["process"],
        "reaped": True,
        "targeted_stop": True,
    }


def session_a_fixture() -> tuple[dict, dict, str]:
    unit = "expose-llp0151-r4-abcdefgh"
    binary = {
        "device": 11,
        "inode": 22,
        "path": "/run/target/debug/expose-exact-native-host-gate",
        "sha256": "a" * 64,
        "size": 123,
    }

    def process(pid: int) -> dict:
        return {
            "cgroup_path": f"/system.slice/{unit}.service",
            "executable": binary["path"],
            "executable_device": binary["device"],
            "executable_inode": binary["inode"],
            "executable_sha256": binary["sha256"],
            "pid": pid,
            "proc_start_ticks": 1000 + pid,
            "process_group": 90,
            "transient_unit": unit,
        }

    def projection(stage: str, sequence: int, exact_semantics: str) -> dict:
        return {
            "acknowledged_host_sequence": 0 if stage == "ready" else 1,
            "fixture_id": "rust-native-counter-v0",
            "generation": 1,
            "handlers": [
                {
                    "generation": 1,
                    "handler_id": 7,
                    "root_id": "exact.native.counter",
                    "test_id": "increment",
                }
            ],
            "observation_producer_sequence": sequence,
            "producer": "rust-native",
            "protocol_frames": [
                {
                    "acknowledged_host_sequence": (
                        0 if stage == "ready" else 1
                    ),
                    "generation": 1,
                    "kind": (
                        "full-snapshot" if stage == "ready" else "incremental"
                    ),
                    "payload_bytes": 32,
                    "payload_schema": (
                        "pkg:m2/protocol-frame#sha256:"
                        "46542756e962c0215b2d2ed2885047ca27a741e3f35ed8f4c75431dba5d8b217"
                    ),
                    "payload_sha256": f"{sequence:x}" * 64,
                    "producer_sequence": sequence - 1,
                }
            ],
            "root_id": "exact.native.counter",
            "semantics_sha256": runner.sha256_bytes(
                exact_semantics.encode()
            ),
            "stage": stage,
            "state": "count-0" if stage == "ready" else "count-1",
            "terminal_producer_sequence": sequence,
        }

    initial_semantics = "button Count: 0"
    update_semantics = "button Count: 1"
    initial_exact_semantics = '{"text":"Count: 0"}'
    update_exact_semantics = '{"text":"Count: 1"}'
    report = {
        "complete_exec_set_observed": False,
        "complete_read_set_observed": False,
        "evidence_class": runner.EVIDENCE_CLASS,
        "format": runner.FORMAT_RECEIPT,
        "llp_0143_credited_admission": False,
        "pinned_real_producer_host_credit": False,
        "retroactive_credit_permitted": False,
        "session": {
            "action_receipt": {
                "acknowledged_host_sequence": 1,
                "correlation_id": (
                    "expose:00004558504f5345:0000455841435401:"
                    "0000455853555246:0000000000000001:"
                    "0000000000000001:00000007:0000000000000001"
                ),
                "generation": 1,
                "handler_id": 7,
                "handler_projection_ordinal": 1,
                "host_sequence": 1,
                "input_sequence": 1,
                "observation_producer_sequence": 4,
                "ownership": {
                    "app_owner_id": 0x4558_504F_5345,
                    "generation": 1,
                    "root_id": 0x4558_4143_5401,
                    "surface_id": 0x4558_5355_5246,
                },
                "root_id": "exact.native.counter",
                "source": "pointer",
                "terminal_producer_sequence": 4,
                "test_id": "increment",
            },
            "executable": binary["path"],
            "host_process": process(100),
            "initial_exact_semantics": initial_exact_semantics,
            "initial_expose_semantics_sha256": runner.sha256_bytes(
                initial_semantics.encode()
            ),
            "initial_frame_sha256": "b" * 64,
            "initial_projection": projection(
                "ready", 2, initial_exact_semantics
            ),
            "initial_semantics": initial_semantics,
            "name": "DeveloperExactRoundTrip",
            "teardown": {
                "acknowledged_host_sequence": 2,
                "close_authenticated": True,
                "close_producer_sequence": 5,
                "eof_observed": True,
                "exit_success": True,
                "final_handler_count": 0,
                "final_replay_frames": 0,
                "final_semantic_node_count": 0,
                "final_surface_count": 0,
                "owner_removed": True,
                "shutdown_acknowledged": True,
                "shutdown_host_sequence": 2,
                "worker_reaped": True,
            },
            "update_frame_sha256": "c" * 64,
            "update_exact_semantics": update_exact_semantics,
            "update_expose_semantics_sha256": runner.sha256_bytes(
                update_semantics.encode()
            ),
            "update_projection": projection(
                "interactive", 4, update_exact_semantics
            ),
            "update_semantics": update_semantics,
            "window_backend_parity": True,
            "worker_process": process(101),
        },
        "status": "passed",
    }
    return report, binary, unit


def session_b_fixture() -> tuple[dict, dict, str, str]:
    report, binary, unit = session_a_fixture()
    nonce = "b" * 64
    session = report["session"]
    session["name"] = runner.OBSERVATION_NAME
    session.pop("executable")
    session.pop("window_backend_parity")
    session["human_readability_observed"] = False
    session["native_pointer_activation"] = True
    session["run_nonce"] = nonce
    session["teardown"]["window_closed"] = True
    session["teardown"]["window_closed_after_update"] = True
    for projection_name in ("initial_projection", "update_projection"):
        projection = session[projection_name]
        projection["generation"] = 2
        for frame in projection["protocol_frames"]:
            frame["generation"] = 2
        for handler in projection["handlers"]:
            handler["generation"] = 2
    action = session["action_receipt"]
    action["generation"] = 2
    action["ownership"] = {
        "app_owner_id": 0x4558_504F_5346,
        "generation": 2,
        "root_id": 0x4558_4143_5402,
        "surface_id": 0x4558_5355_5247,
    }
    action["correlation_id"] = (
        "expose:"
        f"{action['ownership']['app_owner_id']:016x}:"
        f"{action['ownership']['root_id']:016x}:"
        f"{action['ownership']['surface_id']:016x}:"
        f"{action['ownership']['generation']:016x}:"
        f"{action['input_sequence']:016x}:"
        f"{action['handler_id']:08x}:"
        f"{action['handler_projection_ordinal']:016x}"
    )
    return report, binary, unit, nonce


class DeveloperRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        # The receipt corpus predates R4's large native-superset packet and
        # pinned real presenter authorities. Keep their structural validators
        # live under fixture-local pins; focused tests below exercise the real
        # reviewed-byte pins and full native packet directly.
        patchers = (
            mock.patch.object(
                runner,
                "validate_success_native_presenter_artifacts",
                return_value=None,
            ),
            mock.patch.object(
                runner,
                "validate_presenter_control_report_authority",
                side_effect=validate_synthetic_control_report_authority,
            ),
            mock.patch.object(
                runner,
                "validate_presenter_native_payload_authority",
                side_effect=validate_synthetic_payload_authority,
            ),
            mock.patch.object(
                runner,
                "validate_reviewed_generated_control_members",
                side_effect=validate_synthetic_generated_controls,
            ),
            mock.patch.object(
                runner,
                "validate_presenter_declared_path_inventory",
                side_effect=validate_synthetic_declared_path_inventory,
            ),
        )
        for patcher in patchers:
            patcher.start()
            self.addCleanup(patcher.stop)
        legacy_mutation_tests = {
            "test_apt_mutation_later_failure_rejects_missing_apt_result",
            "test_apt_mutation_pre_result_boundary_failure_is_admitted",
            "test_apt_mutation_pre_result_rejects_missing_or_corrupt_attempt",
            "test_apt_mutation_zero_result_then_display_failure_is_admitted",
            "test_root_presenter_failure_process_join_is_admitted",
        }
        if self._testMethodName in legacy_mutation_tests:
            # The reviewed 2.5 MiB V5 closure is intentionally not copied into
            # this unit fixture. These downstream failure-join tests run the
            # complete baseline validator against a shape-valid synthetic
            # closure under a test-local closure identity.
            baseline_patcher = mock.patch.object(
                runner,
                "validate_native_strong_scan_record",
                side_effect=validate_legacy_mutation_strong_baseline,
            )
            baseline_patcher.start()
            self.addCleanup(baseline_patcher.stop)

    def test_v5_verifier_and_capture_spec_identities_are_exact(self) -> None:
        fixed = {
            "acquire.py": (
                runner.ACQUIRE_PROGRAM_SIZE,
                runner.ACQUIRE_PROGRAM_SHA256,
            ),
            "capture_toolchain.py": (
                runner.CAPTURE_PROGRAM_SIZE,
                runner.CAPTURE_PROGRAM_SHA256,
            ),
            (
                "native-toolchain-specs/"
                "expo-build-1000-x86_64-unknown-linux-gnu.v1.json"
            ): (
                runner.UBUNTU_CAPTURE_SPEC_SIZE,
                runner.UBUNTU_CAPTURE_SPEC_SHA256,
            ),
        }
        for relative, (size, digest) in fixed.items():
            raw = (ROOT / relative).read_bytes()
            self.assertEqual((len(raw), runner.sha256_bytes(raw)), (size, digest))

    def test_actual_acceptance_record_identity_and_markers_are_exact(self) -> None:
        record = ROOT.parents[1] / runner.LLP0150_ACCEPTANCE_RECORD
        raw = record.read_bytes()
        self.assertEqual(len(raw), runner.LLP0150_ACCEPTANCE_RECORD_SIZE)
        self.assertEqual(
            runner.sha256_bytes(raw), runner.LLP0150_ACCEPTANCE_RECORD_SHA256
        )
        self.assertEqual(
            runner.acquire.git_blob_sha1(raw),
            runner.LLP0150_ACCEPTANCE_RECORD_BLOB,
        )
        text = raw.decode("utf-8")
        self.assertEqual(
            [
                marker
                for marker in runner.LLP0150_ACCEPTANCE_RECORD_REQUIRED_MARKERS
                if marker not in text
            ],
            [],
        )

    def test_operating_decision_and_historical_baseline_are_exact(self) -> None:
        decision = ROOT.parents[1] / runner.GOVERNING_DECISION
        decision_raw = decision.read_bytes()
        self.assertEqual(len(decision_raw), runner.GOVERNING_DECISION_SIZE)
        self.assertEqual(
            runner.sha256_bytes(decision_raw),
            runner.GOVERNING_DECISION_SHA256,
        )
        self.assertEqual(
            runner.acquire.git_blob_sha1(decision_raw),
            runner.GOVERNING_DECISION_BLOB,
        )
        plan = ROOT.parents[1] / runner.LLP0150_PLAN
        raw = plan.read_bytes()
        self.assertEqual(len(raw), runner.LLP0150_PLAN_SIZE)
        self.assertEqual(runner.sha256_bytes(raw), runner.LLP0150_PLAN_SHA256)
        self.assertEqual(runner.acquire.git_blob_sha1(raw), runner.LLP0150_PLAN_BLOB)
        authority = runner.authority_identity(FIXTURE_EXPOSE_COMMIT)
        self.assertEqual(authority["format"], runner.AUTHORITY_FORMAT)
        self.assertEqual(authority["profile"], runner.EXECUTION_PROFILE)
        self.assertEqual(
            authority["source"],
            {"Expose": {"commit": FIXTURE_EXPOSE_COMMIT}},
        )
        self.assertEqual(
            authority["governing_decision"],
            {
                "git_blob": runner.GOVERNING_DECISION_BLOB,
                "path": runner.GOVERNING_DECISION.as_posix(),
                "sha256": runner.GOVERNING_DECISION_SHA256,
                "size": runner.GOVERNING_DECISION_SIZE,
            },
        )
        historical = authority["historical_baseline"]
        self.assertTrue(historical["historical_input_only"])
        self.assertTrue(historical["execution_slot_consumed"])
        self.assertEqual(
            historical["terminal_outcome"], "Reproducible blocker"
        )
        self.assertEqual(
            historical["llp_0150"]["accepted_plan"]["git_blob"],
            runner.LLP0150_PLAN_BLOB,
        )
        self.assertEqual(
            historical["llp_0150"]["append_only_ledger"]["git_blob"],
            runner.LLP0150_APPEND_ONLY_LEDGER_BLOB,
        )
        self.assertNotIn("accepted_plan", authority)
        self.assertNotIn("acceptance_record", authority)

    def test_historical_llp0150_ledger_blob_is_exact_and_fail_closed(
        self,
    ) -> None:
        raw = subprocess.check_output(
            [
                "git",
                "cat-file",
                "blob",
                runner.LLP0150_APPEND_ONLY_LEDGER_BLOB,
            ],
            cwd=runner.REPOSITORY_ROOT,
        )
        self.assertEqual(
            (
                len(raw),
                runner.acquire.git_blob_sha1(raw),
                runner.sha256_bytes(raw),
            ),
            (
                runner.LLP0150_APPEND_ONLY_LEDGER_SIZE,
                runner.LLP0150_APPEND_ONLY_LEDGER_BLOB,
                runner.LLP0150_APPEND_ONLY_LEDGER_SHA256,
            ),
        )
        self.assertIn(
            b"### LLP 0150 append-only person-hour ledger", raw
        )
        repository = mock.Mock()
        repository.command.return_value = raw + b"mutation"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.verify_git_blob(
                repository,
                runner.LLP0150_APPEND_ONLY_LEDGER_BLOB,
                runner.LLP0150_APPEND_ONLY_LEDGER_SIZE,
                runner.LLP0150_APPEND_ONLY_LEDGER_SHA256,
                "historical LLP 0150 append-only ledger",
            )
        self.assertEqual(raised.exception.code, "AUTHORITY_BLOB_MISMATCH")
        repository.command.side_effect = OSError("missing fixture blob")
        with self.assertRaises(runner.RunnerError) as raised:
            runner.verify_git_blob(
                repository,
                runner.LLP0150_APPEND_ONLY_LEDGER_BLOB,
                runner.LLP0150_APPEND_ONLY_LEDGER_SIZE,
                runner.LLP0150_APPEND_ONLY_LEDGER_SHA256,
                "historical LLP 0150 append-only ledger",
            )
        self.assertEqual(raised.exception.code, "AUTHORITY_BLOB_MISSING")

    def test_ordering_proof_identity_union_is_exact(self) -> None:
        # @ref LLP 0150#why-the-rust-property-order-is-exact — all eight
        # reviewed objects are independent authority; no five-object subset
        # closes the builder-to-wire ordering proof.
        self.assertEqual(
            runner.ORDERING_PROOF_IDENTITIES,
            {
                "packages/exact-native-ui/src/counter.rs": {
                    "git_blob": "c526c12a8795641e0075824eab6b5f7faa921245",
                    "sha256": (
                        "49da7f9066be56457b89ee7264addcccd29726fceecd79c65132a745e2376095"
                    ),
                    "size": 10_291,
                },
                "packages/exact-native-ui/src/node.rs": {
                    "git_blob": "abf1c07d3a77784f95bd699b4e1551b5bf423055",
                    "sha256": (
                        "f82778fb3958f2bcf041fe54603c35aab48337a18b3ca443340cbabb65b87836"
                    ),
                    "size": 18_978,
                },
                "contract-native/src/lowering.rs": {
                    "git_blob": "b6ee35f038e72d93de7f25a0e015e34e09b4ccbe",
                    "sha256": (
                        "aa1031fba88792750294ee417aaf17faf08c1374d36651867d7fd8c38fd559d4"
                    ),
                    "size": 13_712,
                },
                "packages/exact-native-ui/src/reconcile.rs": {
                    "git_blob": "8f3f2faa304299acf293f2e6ddc804c8d8105d1a",
                    "sha256": (
                        "e5ed19949a06cf32baa625e66d93fa3d7d4fae57a308dea9ca9baa3306e65a21"
                    ),
                    "size": 11_635,
                },
                "contract-native/src/stylenorm.rs": {
                    "git_blob": "f33636d5b2b560096037ef3984e92c7a757da28b",
                    "sha256": (
                        "2280666bc400bd61ffa866d3b5e260a78cfa90312a0c009d31c5da2719acc24c"
                    ),
                    "size": 22_139,
                },
                "contract-native/Cargo.toml": {
                    "git_blob": "599b5b6c481b577d2c4b6e95561accd722cec55b",
                    "sha256": (
                        "167cf5317c332dd3b3c1f001d7eb5b10c6f8bfd883105ef56af3e41cccf5d83b"
                    ),
                    "size": 1_954,
                },
                "contract-native/src/host.rs": {
                    "git_blob": "32cf4f385e610db792c5e8cfdfdc1c51a0ebe45a",
                    "sha256": (
                        "dd7464240948b09c12f1828b3e8bbb6e91e6728bb150723afdd4b40659ff87cb"
                    ),
                    "size": 41_704,
                },
                "contract-native/src/encoder.rs": {
                    "git_blob": "ab7d88b2cd442a0faac8bca8c515363b05e23b91",
                    "sha256": (
                        "0ce97c2c91d7a8b22a1585fdb8b393f3d79fe8fc8f0514168955d35bfe33ca64"
                    ),
                    "size": 54_277,
                },
            },
        )

    def test_ordering_proof_sources_accept_exact_eight_object_union(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            repository, identities_value, _ = (
                synthetic_ordering_proof_repository(Path(directory))
            )
            with mock.patch.object(
                runner, "ORDERING_PROOF_IDENTITIES", identities_value
            ):
                self.assertEqual(
                    runner.verify_ordering_proof_sources(repository),
                    identities_value,
                )
        self.assertEqual(repository.command.call_count, 8)
        self.assertEqual(repository.blob_id.call_count, 8)

    def test_ordering_proof_rejects_each_wrong_path_blob(self) -> None:
        for target in runner.ORDERING_PROOF_IDENTITIES:
            with (
                self.subTest(target=target),
                tempfile.TemporaryDirectory() as directory,
            ):
                repository, identities_value, _ = (
                    synthetic_ordering_proof_repository(Path(directory))
                )
                repository.blob_id.side_effect = (
                    lambda relative, target=target: (
                        "0" * 40
                        if relative == target
                        else identities_value[relative]["git_blob"]
                    )
                )
                with (
                    mock.patch.object(
                        runner,
                        "ORDERING_PROOF_IDENTITIES",
                        identities_value,
                    ),
                    self.assertRaises(runner.RunnerError) as raised,
                ):
                    runner.verify_ordering_proof_sources(repository)
                self.assertEqual(
                    raised.exception.code,
                    "ORDERING_PROOF_PATH_BINDING_MISMATCH",
                )

    def test_ordering_proof_rejects_each_wrong_blob_byte(self) -> None:
        for target in runner.ORDERING_PROOF_IDENTITIES:
            with (
                self.subTest(target=target),
                tempfile.TemporaryDirectory() as directory,
            ):
                repository, identities_value, blobs = (
                    synthetic_ordering_proof_repository(Path(directory))
                )
                target_blob = identities_value[target]["git_blob"]
                repository.command.side_effect = (
                    lambda operation, kind, blob, maximum, target_blob=target_blob: (
                        blobs[blob] + b"tamper"
                        if blob == target_blob
                        else blobs[blob]
                    )
                )
                with (
                    mock.patch.object(
                        runner,
                        "ORDERING_PROOF_IDENTITIES",
                        identities_value,
                    ),
                    self.assertRaises(runner.RunnerError) as raised,
                ):
                    runner.verify_ordering_proof_sources(repository)
                self.assertEqual(
                    raised.exception.code,
                    "AUTHORITY_BLOB_MISMATCH",
                )

    def test_ordering_proof_rejects_each_wrong_worktree_byte(self) -> None:
        for target in runner.ORDERING_PROOF_IDENTITIES:
            with (
                self.subTest(target=target),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                repository, identities_value, _ = (
                    synthetic_ordering_proof_repository(root)
                )
                (root / target).write_bytes(b"worktree-tamper\n")
                with (
                    mock.patch.object(
                        runner,
                        "ORDERING_PROOF_IDENTITIES",
                        identities_value,
                    ),
                    self.assertRaises(runner.RunnerError) as raised,
                ):
                    runner.verify_ordering_proof_sources(repository)
                self.assertEqual(
                    raised.exception.code, "INPUT_IDENTITY_MISMATCH"
                )

    def test_successor_namespace_accepts_only_llp0151_r4(self) -> None:
        self.assertIsNotNone(
            runner.UNIT_PATTERN.fullmatch("expose-llp0151-r4-abcdefgh")
        )
        self.assertIsNotNone(
            runner.UNIT_PATTERN.fullmatch(
                f"expose-llp0151-r4-{'a' * 78}"
            )
        )
        for rejected in (
            "expose-llp0150-abcdefgh",
            "expose-llp0151-r1-abcdefgh",
            "expose-llp0151-r2-abcdefgh",
            "expose-llp0151-r3-abcdefgh",
            "expose-llp0151-r4-",
            "expose-llp0151-r4-abcdefg",
            f"expose-llp0151-r4-{'a' * 79}",
            "expose-llp0151-r4-ABCDefgh",
        ):
            with self.subTest(rejected=rejected):
                self.assertIsNone(runner.UNIT_PATTERN.fullmatch(rejected))

    def test_root_control_parser_accepts_only_fixed_r4_parent(self) -> None:
        admitted = (
            f"/var/lib/{runner.ROOT_CONTROL_PREFIX}"
            f"{FIXTURE_TRANSACTION}"
        )
        self.assertEqual(
            runner.transaction_from_root_control(admitted),
            FIXTURE_TRANSACTION,
        )
        for rejected in (
            admitted.replace("/var/lib/", "/run/"),
            admitted.replace("llp0151-r4", "llp0151-r2"),
            admitted.replace("/var/lib/", "/var/tmp/"),
            f"{admitted}/child",
        ):
            with (
                self.subTest(rejected=rejected),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.transaction_from_root_control(rejected)
            self.assertEqual(raised.exception.code, "TRANSACTION_ROOT_INVALID")

    def test_root_control_parent_requires_root_owned_exec_filesystem(self) -> None:
        metadata = mock.Mock(
            st_dev=1,
            st_gid=0,
            st_ino=2,
            st_mode=runner.stat.S_IFDIR | 0o755,
            st_uid=0,
        )
        filesystem = mock.Mock(f_flag=0)
        with (
            mock.patch.object(runner.Path, "lstat", return_value=metadata),
            mock.patch.object(
                runner.Path, "is_symlink", return_value=False
            ),
            mock.patch.object(
                runner.os, "statvfs", return_value=filesystem
            ),
        ):
            observed = runner.root_control_parent_identity()
        self.assertEqual(observed["path"], "/var/lib")
        self.assertFalse(observed["mount_noexec"])

        filesystem.f_flag = runner.LINUX_ST_NOEXEC
        with (
            mock.patch.object(runner.Path, "lstat", return_value=metadata),
            mock.patch.object(
                runner.Path, "is_symlink", return_value=False
            ),
            mock.patch.object(
                runner.os, "statvfs", return_value=filesystem
            ),
            self.assertRaises(runner.RunnerError) as raised,
        ):
            runner.root_control_parent_identity()
        self.assertEqual(
            raised.exception.code, "ROOT_CONTROL_PARENT_UNSAFE"
        )

    def test_successor_helper_and_cargo_aliases_are_profile_specific(self) -> None:
        self.assertEqual(runner.acquire.__name__, "llp0151_r4_acquire_helpers")
        self.assertEqual(
            runner.capture.__name__, "llp0151_r4_capture_helpers"
        )
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            cargo_closure = parent / "cargo-cas"
            workspace = parent / "workspace"
            cargo_home = parent / "cargo-home"
            target = parent / "target"
            runner.materialize_workspace(
                runner.REPOSITORY_ROOT,
                parent / "exact",
                cargo_closure,
                workspace,
                cargo_home,
                target,
                os.getuid(),
                os.getgid(),
            )
            self.assertEqual(
                (cargo_home / "config.toml").read_text(encoding="utf-8"),
                (
                    "[net]\noffline = true\n\n"
                    "[source.crates-io]\n"
                    'replace-with = "llp0151-r4-vendor"\n\n'
                    "[source.llp0151-r4-vendor]\n"
                    f'directory = "{cargo_closure}/vendor"\n'
                ),
            )

    def test_rust_and_python_successor_namespaces_are_exactly_joined(
        self,
    ) -> None:
        rust = (ROOT / "src/main.rs").read_text(encoding="utf-8")
        declarations = (
            (
                "TRANSIENT_UNIT_ENV",
                runner.TRANSIENT_UNIT_ENV,
            ),
            (
                "PREDECESSOR_TRANSIENT_UNIT_ENV",
                runner.PREDECESSOR_TRANSIENT_UNIT_ENV,
            ),
            (
                "EARLIER_TRANSIENT_UNIT_ENV",
                runner.EARLIER_TRANSIENT_UNIT_ENV,
            ),
            (
                "INITIAL_TRANSIENT_UNIT_ENV",
                runner.INITIAL_TRANSIENT_UNIT_ENV,
            ),
            (
                "LEGACY_TRANSIENT_UNIT_ENV",
                runner.LEGACY_TRANSIENT_UNIT_ENV,
            ),
        )
        for name, value in declarations:
            declaration = f'const {name}: &str = "{value}";'
            with self.subTest(name=name):
                self.assertEqual(rust.count(declaration), 1)
        self.assertEqual(
            rust.count(
                'value.strip_prefix("expose-llp0151-r4-")'
            ),
            1,
        )
        identity = rust.split("fn process_identity(", 1)[1].split(
            "\nfn ", 1
        )[0]
        for name in (
            "PREDECESSOR_TRANSIENT_UNIT_ENV",
            "EARLIER_TRANSIENT_UNIT_ENV",
            "INITIAL_TRANSIENT_UNIT_ENV",
            "LEGACY_TRANSIENT_UNIT_ENV",
        ):
            with self.subTest(forbidden=name):
                self.assertIn(name, identity)

    def test_receipt_rejects_old_or_wrong_successor_authority(self) -> None:
        mutations: list[tuple[str, dict]] = [
            ("llp0147", llp0147_authority_fixture()),
            ("llp0148", llp0148_authority_fixture()),
            ("llp0149", llp0149_authority_fixture()),
            ("llp0150-consumed", llp0150_consumed_authority_fixture()),
        ]
        mutation_paths = (
            ("format", lambda value: value.__setitem__("format", "old")),
            ("profile", lambda value: value.__setitem__("profile", "wrong")),
            (
                "decision",
                lambda value: value["governing_decision"].__setitem__(
                    "git_blob", "0" * 40
                ),
            ),
            (
                "source",
                lambda value: value["source"]["Expose"].__setitem__(
                    "commit", "0" * 40
                ),
            ),
            (
                "historical-terminal",
                lambda value: value["historical_baseline"].__setitem__(
                    "terminal_outcome", "Developer pixel round trip"
                ),
            ),
            (
                "historical-emergency",
                lambda value: value["historical_baseline"]["llp_0150"][
                    "terminal_emergency_artifact"
                ].__setitem__("git_blob", "0" * 40),
            ),
            (
                "historical-ledger",
                lambda value: value["historical_baseline"]["llp_0150"][
                    "append_only_ledger"
                ].__setitem__("git_blob", "0" * 40),
            ),
        )
        for name, mutate in mutation_paths:
            authority = json.loads(
                json.dumps(runner.authority_identity(FIXTURE_EXPOSE_COMMIT))
            )
            mutate(authority)
            mutations.append((name, authority))
        for name, authority in mutations:
            with self.subTest(authority=name):
                value = blocker_receipt()
                value["authority"] = authority
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(
                        value,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )
                self.assertEqual(
                    raised.exception.code,
                    "LLP0151_AUTHORITY_IDENTITY_INVALID",
                )

    def test_implementation_identities_include_runner_and_pinned_verifiers(self) -> None:
        repository, _ = implementation_repository_fixture()
        value = runner.implementation_identities(repository)
        self.assertEqual(
            set(value), {"acquire", "capture_toolchain", "developer_runner"}
        )
        self.assertEqual(
            value["acquire"]["sha256"], runner.ACQUIRE_PROGRAM_SHA256
        )
        self.assertEqual(
            value["capture_toolchain"]["sha256"],
            runner.CAPTURE_PROGRAM_SHA256,
        )
        self.assertEqual(
            value["developer_runner"]["sha256"],
            runner.sha256_file(ROOT / "developer_runner.py"),
        )
        self.assertEqual(
            value["developer_runner"]["git_blob"],
            runner.acquire.git_blob_sha1(
                (ROOT / "developer_runner.py").read_bytes()
            ),
        )

    def test_implementation_identity_rejects_external_or_modified_runner(
        self,
    ) -> None:
        repository, raw_by_blob = implementation_repository_fixture()
        with tempfile.TemporaryDirectory() as directory:
            external = Path(directory) / "developer_runner.py"
            external.write_bytes((ROOT / "developer_runner.py").read_bytes())
            with (
                mock.patch.object(runner, "SCRIPT_PATH", external),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.implementation_identities(repository)
        self.assertEqual(
            raised.exception.code, "IMPLEMENTATION_SOURCE_PATH_MISMATCH"
        )

        repository, raw_by_blob = implementation_repository_fixture()
        runner_blob = repository.blob_id(
            "tools/exact-native-host/developer_runner.py"
        )
        raw_by_blob[runner_blob] += b"modified committed runner"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.implementation_identities(repository)
        self.assertEqual(
            raised.exception.code, "IMPLEMENTATION_SOURCE_BINDING_MISMATCH"
        )

    def test_fixed_known_host_files_match_reviewed_identities(self) -> None:
        for relative in (
            "known_hosts.expo-build-1000",
            "known_hosts.expo-build-450b",
        ):
            raw = (ROOT / relative).read_bytes()
            self.assertEqual(
                (len(raw), runner.sha256_bytes(raw)),
                runner.INPUT_FILE_IDENTITIES[relative],
            )

    def test_source_has_no_duplicate_literal_dict_keys(self) -> None:
        tree = ast.parse((ROOT / "developer_runner.py").read_text(encoding="utf-8"))
        duplicates: list[str] = []
        for node in ast.walk(tree):
            if not isinstance(node, ast.Dict):
                continue
            keys = [
                key.value
                for key in node.keys
                if isinstance(key, ast.Constant) and isinstance(key.value, str)
            ]
            duplicates.extend(
                f"line {node.lineno}: {key}"
                for key in set(keys)
                if keys.count(key) > 1
            )
        self.assertEqual(duplicates, [])

    def test_evidence_write_json_call_arity_is_exact(self) -> None:
        tree = ast.parse(
            (ROOT / "developer_runner.py").read_text(encoding="utf-8")
        )
        invalid = []
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "write_json"
                and len(node.args) != 2
            ):
                invalid.append((node.lineno, len(node.args)))
        self.assertEqual(invalid, [])

    def test_every_fail_call_has_exact_four_positional_arguments(self) -> None:
        tree = ast.parse((ROOT / "developer_runner.py").read_text(encoding="utf-8"))
        invalid = [
            (node.lineno, len(node.args), len(node.keywords))
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "fail"
            and (len(node.args) != 4 or node.keywords)
        ]
        self.assertEqual(invalid, [])

    def test_sha256_file_read_failure_is_structured(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing"
            with self.assertRaises(runner.RunnerError) as raised:
                runner.sha256_file(missing)
        self.assertEqual(raised.exception.code, "INPUT_READ_FAILED")

    def test_source_admission_helper_failure_is_structured(self) -> None:
        with mock.patch.object(
            runner.acquire,
            "canonical_existing_file",
            side_effect=runner.acquire.AcquisitionError("fixture git failure"),
        ):
            with self.assertRaises(runner.RunnerError) as raised:
                runner.admit_sources(
                    Path("/fixture/expose"),
                    Path("/fixture/exact"),
                    Path("/fixture/git"),
                    "a" * 40,
                )
        self.assertEqual(raised.exception.code, "SOURCE_ADMISSION_FAILED")

    def test_fixed_noncredit_fields_are_false(self) -> None:
        self.assertEqual(
            runner.NONCREDIT_FIELDS,
            {
                "complete_exec_set_observed": False,
                "complete_read_set_observed": False,
                "llp_0143_credited_admission": False,
                "pinned_real_producer_host_credit": False,
                "retroactive_credit_permitted": False,
            },
        )

    def test_checked_in_presenter_manifest_parses_whole_file(self) -> None:
        raw = (ROOT / "developer-presenter" /
               "expo-build-1000-ubuntu-24.04-debs.v1.txt").read_bytes()
        headers, entries = runner.parse_presenter_manifest(raw)
        self.assertEqual(headers["format"], runner.PRESENTER_FORMAT)
        self.assertEqual(len(entries), 159)
        self.assertEqual(sum(item.size for item in entries), 89_450_494)
        self.assertEqual(runner.sha256_bytes(raw), runner.PRESENTER_MANIFEST_SHA256)

    def test_presenter_manifest_rejects_truncation(self) -> None:
        raw = (ROOT / "developer-presenter" /
               "expo-build-1000-ubuntu-24.04-debs.v1.txt").read_bytes()
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_presenter_manifest(raw[:-1])
        self.assertEqual(
            raised.exception.code, "PRESENTER_MANIFEST_FRAMING_INVALID"
        )

    def test_presenter_manifest_rejects_complete_package_line_removal(self) -> None:
        raw = (
            ROOT
            / "developer-presenter"
            / "expo-build-1000-ubuntu-24.04-debs.v1.txt"
        ).read_bytes()
        lines = raw.splitlines(keepends=True)
        mutated = b"".join(lines[:19] + lines[20:])
        self.assertTrue(mutated.endswith(b"\n"))
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_presenter_manifest(mutated)
        self.assertEqual(
            raised.exception.code, "PRESENTER_MANIFEST_LINE_COUNT"
        )

    def test_presenter_manifest_rejects_extra_entry(self) -> None:
        raw = (ROOT / "developer-presenter" /
               "expo-build-1000-ubuntu-24.04-debs.v1.txt").read_bytes()
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_presenter_manifest(raw + raw.splitlines()[-1] + b"\n")
        self.assertEqual(raised.exception.code, "PRESENTER_MANIFEST_LINE_COUNT")

    def test_presenter_manifest_rejects_header_drift(self) -> None:
        raw = (ROOT / "developer-presenter" /
               "expo-build-1000-ubuntu-24.04-debs.v1.txt").read_bytes()
        mutated = raw.replace(b"entry_count=159", b"entry_count=158", 1)
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_presenter_manifest(mutated)
        self.assertEqual(raised.exception.code, "PRESENTER_HEADER_MISMATCH")

    def test_r4_payload_tar_accepts_canonical_gnu_long_name(self) -> None:
        # @ref LLP 0151#routine-successor-transaction-binding — GNU long
        # records are admitted only when their raw bytes bind the logical name.
        raw, long_name = canonical_gnu_long_name_tar()
        value = runner.presenter_native_payload_entries_from_tar(
            io.BytesIO(raw),
            filename="fixture_1.0_amd64.deb",
            roots={"fixture": "/opt/exact"},
        )
        absolute_name = "/" + long_name.removeprefix("./")
        self.assertIn(absolute_name, value["archive_paths"])
        record = next(
            item for item in value["entries"]
            if item["path"] == absolute_name
        )
        self.assertEqual(record["entry"]["root"], "fixture")
        self.assertEqual(
            record["entry"]["path"],
            absolute_name.removeprefix("/opt/exact/"),
        )
        self.assertEqual(record["entry"]["type"], "regular")

    def test_r4_payload_tar_rejects_pax_long_name(self) -> None:
        raw, _ = canonical_gnu_long_name_tar(
            archive_format=tarfile.PAX_FORMAT
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.presenter_native_payload_entries_from_tar(
                io.BytesIO(raw),
                filename="fixture_1.0_amd64.deb",
                roots={"fixture": "/opt/exact"},
            )
        self.assertEqual(
            raised.exception.code, "PRESENTER_PAYLOAD_MEMBER_INVALID"
        )

    def test_r4_payload_tar_rejects_malformed_or_duplicate_gnu_record(
        self,
    ) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        member = gnu_long_name_member(raw)
        offset, span, logical_offset = gnu_extension_layout(raw, member)

        malformed = bytearray(raw)
        malformed[offset + 156 : offset + 157] = b"P"
        rewrite_tar_header_checksum(malformed, offset)

        duplicate = (
            raw[:logical_offset]
            + raw[offset:logical_offset]
            + raw[logical_offset:]
        )
        duplicate_member = copy.copy(member)
        duplicate_member.offset_data += span

        for label, candidate, candidate_member in (
            ("malformed", bytes(malformed), member),
            ("duplicate", duplicate, duplicate_member),
        ):
            with (
                self.subTest(case=label),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner._validate_tar_member_extension_chain(
                    io.BytesIO(candidate),
                    candidate_member,
                    filename="fixture_1.0_amd64.deb",
                )
            self.assertEqual(
                raised.exception.code,
                "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
            )

    def test_r4_payload_tar_rejects_truncated_long_name_payload(
        self,
    ) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        member = gnu_long_name_member(raw)
        offset, span, logical_offset = gnu_extension_layout(raw, member)
        payload_span = span - 512
        truncated = (
            raw[: offset + 512]
            + raw[logical_offset:]
        )
        truncated_member = copy.copy(member)
        truncated_member.offset_data -= payload_span
        with self.assertRaises(runner.RunnerError) as raised:
            runner._validate_tar_member_extension_chain(
                io.BytesIO(truncated),
                truncated_member,
                filename="fixture_1.0_amd64.deb",
            )
        self.assertEqual(
            raised.exception.code,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        )

    def test_r4_payload_tar_rejects_mismatched_long_name_value(self) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        member = gnu_long_name_member(raw)
        offset, _, _ = gnu_extension_layout(raw, member)
        mismatched = bytearray(raw)
        mismatched[offset + 512] = ord("/")
        with self.assertRaises(runner.RunnerError) as raised:
            runner._validate_tar_member_extension_chain(
                io.BytesIO(mismatched),
                member,
                filename="fixture_1.0_amd64.deb",
            )
        self.assertEqual(
            raised.exception.code,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        )

    def test_r4_payload_tar_rejects_bad_extension_checksum(self) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        member = gnu_long_name_member(raw)
        offset, _, _ = gnu_extension_layout(raw, member)
        bad_checksum = bytearray(raw)
        bad_checksum[offset] ^= 1
        with self.assertRaises(runner.RunnerError) as raised:
            runner._validate_tar_member_extension_chain(
                io.BytesIO(bad_checksum),
                member,
                filename="fixture_1.0_amd64.deb",
            )
        self.assertEqual(
            raised.exception.code,
            "PRESENTER_PAYLOAD_MEMBER_EXTENSION_FORBIDDEN",
        )

    def test_r4_raw_tar_preparse_accepts_maximum_gnu_name_and_link(
        self,
    ) -> None:
        raw, long_name, long_target = (
            canonical_gnu_long_name_and_link_tar()
        )
        preparse = runner.prevalidate_raw_presenter_tar(
            io.BytesIO(raw), filename="fixture_1.0_amd64.deb"
        )
        parsed = runner.presenter_native_payload_entries_from_tar(
            io.BytesIO(raw),
            filename="fixture_1.0_amd64.deb",
            roots={"fixture": "/opt/exact"},
        )
        self.assertEqual(
            preparse["logical_member_count"], parsed["member_count"]
        )
        self.assertEqual(
            preparse["archive_end_offset"],
            parsed["archive_end_offset"],
        )
        absolute_name = "/" + long_name.removeprefix("./")
        record = next(
            item for item in parsed["entries"]
            if item["path"] == absolute_name
        )
        self.assertEqual(record["entry"]["target"], long_target)

    def test_r4_raw_tar_preparse_rejects_before_tarfile_normalization(
        self,
    ) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        member = gnu_long_name_member(raw)
        extension_offset, extension_span, logical_offset = (
            gnu_extension_layout(raw, member)
        )
        extension = raw[
            extension_offset : extension_offset + extension_span
        ]

        deep_chain = (
            raw[:extension_offset]
            + (extension * 1_100)
            + raw[logical_offset:]
        )

        oversized = bytearray(raw)
        oversized[
            extension_offset + 124 : extension_offset + 136
        ] = f"{4_098:011o}\0".encode("ascii")
        rewrite_tar_header_checksum(oversized, extension_offset)

        hidden_k = bytearray(raw)
        hidden_k[extension_offset + 156 : extension_offset + 157] = b"K"
        rewrite_tar_header_checksum(hidden_k, extension_offset)

        redundant_l = bytearray(raw)
        exact_hundred = member.name.encode("utf-8")[:100]
        redundant_l[
            extension_offset + 124 : extension_offset + 136
        ] = f"{101:011o}\0".encode("ascii")
        payload_offset = extension_offset + 512
        redundant_l[payload_offset : payload_offset + 512] = b"\0" * 512
        redundant_l[
            payload_offset : payload_offset + 101
        ] = exact_hundred + b"\0"
        rewrite_tar_header_checksum(redundant_l, extension_offset)

        with tarfile.open(
            fileobj=io.BytesIO(raw),
            mode="r:",
            encoding="utf-8",
            errors="strict",
        ) as archive:
            opt_directory = next(
                item for item in archive if item.name.rstrip("/") == "./opt"
            )
        multi_slash = bytearray(raw)
        multi_name = b"./opt////"
        multi_slash[
            opt_directory.offset : opt_directory.offset + 100
        ] = multi_name + b"\0" * (100 - len(multi_name))
        rewrite_tar_header_checksum(multi_slash, opt_directory.offset)

        v7_directory_alias = bytearray(raw)
        v7_directory_alias[
            opt_directory.offset + 156 : opt_directory.offset + 157
        ] = b"\0"
        rewrite_tar_header_checksum(
            v7_directory_alias, opt_directory.offset
        )

        base256_uid = bytearray(raw)
        base256_uid[108:116] = b"\x80" + (b"\0" * 7)
        rewrite_tar_header_checksum(base256_uid, 0)

        long_link_raw, _, _ = canonical_gnu_long_name_and_link_tar()
        with tarfile.open(
            fileobj=io.BytesIO(long_link_raw),
            mode="r:",
            encoding="utf-8",
            errors="strict",
        ) as archive:
            symlink = next(item for item in archive if item.issym())
        wrong_link_prefix = bytearray(long_link_raw)
        logical_header = symlink.offset_data - 512
        wrong_link_prefix[
            logical_header + 157 : logical_header + 257
        ] = b"x" * 100
        rewrite_tar_header_checksum(wrong_link_prefix, logical_header)

        pax_raw, _ = canonical_gnu_long_name_tar(
            archive_format=tarfile.PAX_FORMAT
        )
        for label, candidate in (
            ("deep-gnu-chain", deep_chain),
            ("oversized-gnu-record", bytes(oversized)),
            ("hidden-k-on-regular", bytes(hidden_k)),
            ("redundant-long-name", bytes(redundant_l)),
            ("multi-slash-directory", bytes(multi_slash)),
            ("v7-regular-directory-alias", bytes(v7_directory_alias)),
            ("base256-uid", bytes(base256_uid)),
            ("wrong-long-link-prefix", bytes(wrong_link_prefix)),
            ("pax-before-tarfile", pax_raw),
        ):
            with (
                self.subTest(case=label),
                self.assertRaises(runner.RunnerError),
            ):
                runner.prevalidate_raw_presenter_tar(
                    io.BytesIO(candidate),
                    filename="fixture_1.0_amd64.deb",
                )

    def test_r4_payload_tar_helper_timeout_is_structured(self) -> None:
        raw, _ = canonical_gnu_long_name_tar()
        real_timer = runner.threading.Timer

        def accelerated_timer(
            _interval: float,
            function: object,
            args: object = None,
            kwargs: object = None,
        ) -> object:
            return real_timer(
                0.5,
                function,
                args=() if args is None else args,
                kwargs={} if kwargs is None else kwargs,
            )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tar_path = root / "fixture.tar"
            tar_path.write_bytes(raw)
            producer = (
                "import pathlib,sys,time;"
                "sys.stdout.buffer.write(pathlib.Path(sys.argv[1]).read_bytes());"
                "sys.stdout.buffer.flush();"
                "time.sleep(30)"
            )
            with (
                mock.patch.object(
                    runner.threading,
                    "Timer",
                    side_effect=accelerated_timer,
                ),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.read_presenter_payload_tar(
                    argv=[
                        sys.executable,
                        "-I",
                        "-c",
                        producer,
                        str(tar_path),
                    ],
                    cwd=root,
                    filename="fixture_1.0_amd64.deb",
                    roots={"fixture": "/opt/exact"},
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_PAYLOAD_TAR_READ_FAILED"
        )
        self.assertIs(raised.exception.observed.get("timed_out"), True)

    def test_r4_presenter_authority_pins_reject_coherent_rewrites(
        self,
    ) -> None:
        # @ref LLP 0151#routine-successor-transaction-binding — internal
        # hashes make records reconstructable; the reviewed canonical-byte pin
        # separately prevents a coherent rewrite from becoming authority.
        artifacts = presenter_success_artifact_fixtures(success_receipt())
        entries = fixed_presenter_entries()
        report = artifacts["presenter-control.v2.json"]["report"]
        payload = artifacts[
            "presenter-native-payload-authority.v1.json"
        ]
        controls = artifacts[
            "presenter-generated-control-authority.v1.json"
        ]
        inventory = artifacts["presenter-path-inventory.v2.json"]

        with patch_control_report_authority_binding(report):
            self.assertEqual(
                REAL_VALIDATE_PRESENTER_CONTROL_REPORT_AUTHORITY(
                    report, phase="fixture"
                ),
                report,
            )
            changed = copy.deepcopy(report)
            changed["status"] = "COHERENT_REWRITE"
            with self.assertRaises(runner.RunnerError) as raised:
                REAL_VALIDATE_PRESENTER_CONTROL_REPORT_AUTHORITY(
                    changed, phase="fixture"
                )
            self.assertEqual(
                raised.exception.code,
                "PRESENTER_CONTROL_REPORT_AUTHORITY_INVALID",
            )

        with patch_native_payload_authority_binding(payload):
            self.assertEqual(
                REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY(
                    payload, entries
                ),
                payload,
            )
            changed = copy.deepcopy(payload)
            changed["packages"][0]["tar_sha256"] = "f" * 64
            with self.assertRaises(runner.RunnerError) as raised:
                REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY(
                    changed, entries
                )
            self.assertEqual(
                raised.exception.code,
                "PRESENTER_NATIVE_PAYLOAD_AUTHORITY_INVALID",
            )

        with patch_generated_control_authority_binding(controls):
            self.assertEqual(
                REAL_VALIDATE_REVIEWED_GENERATED_CONTROL_MEMBERS(
                    controls, entries
                ),
                controls,
            )
            changed = copy.deepcopy(controls)
            changed["records"][0]["tar_sha256"] = "f" * 64
            changed["records_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(changed["records"])
            )
            with self.assertRaises(runner.RunnerError) as raised:
                REAL_VALIDATE_REVIEWED_GENERATED_CONTROL_MEMBERS(
                    changed, entries
                )
            self.assertEqual(
                raised.exception.code,
                "GENERATED_OUTPUT_CONTROL_AUTHORITY_INVALID",
            )

        with patch_declared_path_authority_binding(inventory):
            self.assertEqual(
                REAL_VALIDATE_PRESENTER_DECLARED_PATH_INVENTORY(
                    inventory, entries
                ),
                tuple(inventory["paths"]),
            )
            changed = copy.deepcopy(inventory)
            changed["packages"][0]["stdout_sha256"] = "e" * 64
            with self.assertRaises(runner.RunnerError) as raised:
                REAL_VALIDATE_PRESENTER_DECLARED_PATH_INVENTORY(
                    changed, entries
                )
            self.assertEqual(
                raised.exception.code,
                "PRESENTER_PATH_INVENTORY_INVALID",
            )

    def test_deb_control_preserves_epoch_from_control_not_filename(self) -> None:
        value = runner.parse_deb_control(
            b"Package: xdotool\nVersion: 1:3.20160805.1-5build1\n"
            b"Architecture: amd64\n",
            "xdotool_1%3a3.20160805.1-5build1_amd64.deb",
        )
        self.assertEqual(value.version, "1:3.20160805.1-5build1")

    def test_deb_control_rejects_duplicate_field(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_deb_control(
                b"Package: foo\nPackage: bar\nVersion: 1\nArchitecture: amd64\n",
                "foo.deb",
            )
        self.assertEqual(raised.exception.code, "DEB_CONTROL_FIELD_INVALID")

    def test_deb_control_rejects_unknown_architecture(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_deb_control(
                b"Package: foo\nVersion: 1\nArchitecture: arm64\n", "foo.deb"
            )
        self.assertEqual(raised.exception.code, "DEB_CONTROL_IDENTITY_INVALID")

    def test_apt_argv_disables_sources_downloads_and_recommendations(self) -> None:
        values = identities()
        argv = runner.apt_argv(
            Path("/usr/bin/apt-get"),
            values,
            Path("/run/debs"),
            apt_policy_paths(),
            simulate=True,
        )
        self.assertIn("--simulate", argv)
        self.assertIn("--no-download", argv)
        self.assertIn("--no-install-recommends", argv)
        self.assertIn(
            "Dir::Etc::sourcelist=/run/empty/policy/sources.list", argv
        )
        self.assertIn(
            "Dir::Etc::sourceparts=/run/empty/policy/sources.list.d/", argv
        )
        self.assertIn("Dir::Etc::main=/run/empty/policy/apt.conf", argv)
        self.assertIn("Dir::Etc::parts=/run/empty/policy/apt.conf.d/", argv)
        self.assertIn(
            "Dir::Cache::archives=/run/empty/cache/archives/", argv
        )
        self.assertIn("Dir::State::lists=/run/empty/lists/", argv)
        self.assertIn("Dir::Cache::pkgcache=", argv)
        self.assertIn("Dir::Cache::srcpkgcache=", argv)
        self.assertIn("APT::Keep-Downloaded-Packages=true", argv)
        self.assertEqual(argv.count("Acquire::Retries=0"), 1)
        self.assertEqual(argv.count("APT::Sandbox::User=root"), 1)
        self.assertLess(
            argv.index("APT::Sandbox::User=root"), argv.index("install")
        )
        self.assertNotIn("APT::Sandbox::User=_apt", argv)
        self.assertEqual(argv[-159:], [f"/run/debs/{item.filename}" for item in values])

    def test_apt_install_argv_is_noninteractive_shape_without_simulate(self) -> None:
        argv = runner.apt_argv(
            Path("/usr/bin/apt-get"),
            identities(),
            Path("/run/debs"),
            apt_policy_paths(),
            simulate=False,
        )
        self.assertNotIn("--simulate", argv)
        self.assertIn("--assume-yes", argv)

    def test_apt_cache_filename_matches_epoch_locator(self) -> None:
        identity = runner.PackageIdentity(
            package="xdotool",
            version="1:3.20160805.1-5build1",
            architecture="amd64",
            filename="xdotool_1%3a3.20160805.1-5build1_amd64.deb",
        )
        self.assertEqual(
            runner.apt_cache_filename(identity),
            identity.filename,
        )
        self.assertNotEqual(
            runner.apt_cache_filename(identity),
            "xdotool_1%3A3.20160805.1-5build1_amd64.deb",
        )

    def test_apt_cache_quote_escapes_percent_underscore_and_colon(self) -> None:
        self.assertEqual(
            runner.apt_cache_quote("1%2:3_4", "_:"),
            "1%252%3a3%5f4",
        )

    def test_private_apt_cache_reattest_rejects_symlink_fifo_or_replacement(
        self,
    ) -> None:
        for mutation in ("cache-symlink", "partial-fifo", "replacement"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve()
                stage = root / "stage"
                archives = root / "archives"
                stage.mkdir(mode=0o755)
                archives.mkdir(mode=0o700)
                partial = archives / "partial"
                partial.mkdir(mode=0o700)
                entry = single_presenter_entry(stage)
                staged = stage / entry.filename
                staged.chmod(0o444)
                cached = archives / entry.filename
                os.link(staged, cached)
                stage.chmod(0o555)

                original_lstat = Path.lstat
                original_fstat = os.fstat

                def root_owned(metadata: os.stat_result) -> os.stat_result:
                    fields = list(metadata)
                    fields[4] = 0
                    fields[5] = 0
                    return os.stat_result(fields)

                def root_owned_lstat(path: Path) -> os.stat_result:
                    return root_owned(original_lstat(path))

                def root_owned_fstat(descriptor: int) -> os.stat_result:
                    return root_owned(original_fstat(descriptor))

                with (
                    mock.patch.object(
                        Path, "lstat", new=root_owned_lstat
                    ),
                    mock.patch.object(
                        os, "fstat", new=root_owned_fstat
                    ),
                ):
                    admitted = runner.reattest_presenter_apt_cache(
                        (entry,),
                        stage,
                        archives,
                        installation_started=False,
                        state="prepared",
                    )
                self.assertEqual(admitted["entry_count"], 1)

                if mutation == "cache-symlink":
                    cached.unlink()
                    cached.symlink_to(staged)
                elif mutation == "partial-fifo":
                    partial.rmdir()
                    os.mkfifo(partial, 0o700)
                else:
                    cached.unlink()
                    cached.write_bytes(b"replacement\n")
                    cached.chmod(0o444)
                with (
                    mock.patch.object(
                        Path, "lstat", new=root_owned_lstat
                    ),
                    mock.patch.object(
                        os, "fstat", new=root_owned_fstat
                    ),
                    self.assertRaises(runner.RunnerError),
                ):
                    runner.reattest_presenter_apt_cache(
                        (entry,),
                        stage,
                        archives,
                        installation_started=False,
                        state="prepared",
                    )

    def test_apt_bootstrap_preloads_private_state_before_ambient_config(self) -> None:
        policy = apt_policy_paths()
        raw = runner.apt_policy_bootstrap_bytes(policy).decode("ascii")
        self.assertIn(
            'Dir::Etc::parts "/run/empty/policy/apt.conf.d/";',
            raw,
        )
        self.assertIn(
            'Dir::Cache::archives "/run/empty/cache/archives/";',
            raw,
        )
        self.assertIn('Dir::Cache::pkgcache "";', raw)
        self.assertIn('Dir::Cache::srcpkgcache "";', raw)
        self.assertIn('Dir::State::lists "/run/empty/lists/";', raw)
        self.assertIn('APT::Keep-Downloaded-Packages "true";', raw)

    def test_apt_argv_rejects_incomplete_manifest_set(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.apt_argv(
                Path("/usr/bin/apt-get"),
                identities(158),
                Path("/debs"),
                apt_policy_paths(Path("/empty")),
                simulate=True,
            )
        self.assertEqual(raised.exception.code, "APT_INPUT_SET_INVALID")

    @unittest.skipUnless(
        sys.platform.startswith("linux")
        and os.geteuid() == 0
        and all(
            Path(profile["path"]).is_file()
            for profile in runner.PINNED_PRESENTER_CONTROLLERS.values()
        ),
        "requires root on the pinned Linux presenter profile",
    )
    def test_production_staged_presenter_controllers_execute(self) -> None:
        """Catch noexec or traversal failures in the real controller root."""

        try:
            account = runner.pwd.getpwnam(runner.BUILD_USER)
        except KeyError:
            self.skipTest(f"missing build user {runner.BUILD_USER}")
        transaction = os.urandom(8).hex()
        root = (
            runner.ROOT_CONTROL_PARENT
            / f"{runner.ROOT_CONTROL_PREFIX}{transaction}"
        )
        self.assertFalse(root.exists())
        expected_root = None
        root.mkdir(mode=0o711)
        try:
            expected_root = runner.root_control_identity(root)
            controllers = {
                name: {
                    key: profile[key]
                    for key in ("path", "sha256", "size")
                }
                for name, profile in runner.PINNED_PRESENTER_CONTROLLERS.items()
            }
            staged, _ = runner.stage_pinned_presenter_controllers(
                controllers,
                root / "controllers",
            )
            package_root = root / "fixture-package"
            control_root = package_root / "DEBIAN"
            control_root.mkdir(parents=True)
            control_root.joinpath("control").write_text(
                "Package: expose-controller-exec-fixture\n"
                "Version: 1.0\n"
                "Architecture: all\n"
                "Maintainer: Expose <nobody@example.invalid>\n"
                "Description: staged-controller execution fixture\n",
                encoding="ascii",
            )
            archive = root / "fixture.deb"
            subprocess.run(
                [
                    runner.PINNED_PRESENTER_CONTROLLERS["dpkg_deb"]["path"],
                    "--build",
                    str(package_root),
                    str(archive),
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            archive.chmod(0o444)

            def drop_to_build_user() -> None:
                os.setgroups([])
                os.setgid(account.pw_gid)
                os.setuid(account.pw_uid)

            environment = {
                "HOME": "/",
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": runner.PRESENTER_HELPER_PATH,
            }
            for name, path in sorted(staged.items()):
                with self.subTest(controller=name):
                    completed = subprocess.run(
                        [str(path), "--version"],
                        cwd=runner.ROOT_CONTROL_PARENT,
                        env=environment,
                        preexec_fn=drop_to_build_user,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        check=False,
                    )
                    self.assertEqual(
                        completed.returncode,
                        0,
                        completed.stderr.decode("utf-8", "replace"),
                    )
            control = subprocess.run(
                [
                    str(staged["dpkg_deb"]),
                    "--field",
                    str(archive),
                    "Package",
                    "Version",
                    "Architecture",
                ],
                cwd=runner.ROOT_CONTROL_PARENT,
                env=environment,
                preexec_fn=drop_to_build_user,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(
                control.returncode,
                0,
                control.stderr.decode("utf-8", "replace"),
            )
            identity = runner.parse_deb_control(
                control.stdout,
                archive.name,
            )
            self.assertEqual(
                identity,
                runner.PackageIdentity(
                    package="expose-controller-exec-fixture",
                    version="1.0",
                    architecture="all",
                    filename=archive.name,
                ),
            )
        finally:
            if expected_root is not None and root.exists():
                cleanup = runner.remove_root_control(root, expected_root)
                self.assertTrue(cleanup["removed"])

    @unittest.skipUnless(
        sys.platform.startswith("linux")
        and os.geteuid() == 0
        and shutil.which("apt-get") is not None
        and shutil.which("dpkg-deb") is not None,
        "requires root on Linux with apt-get and dpkg-deb",
    )
    def test_real_apt_no_download_requires_inode_joined_private_cache(
        self,
    ) -> None:
        """Exercise APT's real acquire/dpkg argv path without executing dpkg."""

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            package_root = root / "package"
            control_root = package_root / "DEBIAN"
            control_root.mkdir(parents=True)
            control_root.joinpath("control").write_text(
                "Package: expose-apt-path-fixture\n"
                "Version: 1:2\n"
                "Architecture: all\n"
                "Maintainer: Expose <nobody@example.invalid>\n"
                "Description: no-download path fixture\n",
                encoding="ascii",
            )
            deb = root / "expose-apt-path-fixture_1%3a2_all.deb"
            subprocess.run(
                [str(shutil.which("dpkg-deb")), "--build", str(package_root), str(deb)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            deb.chmod(0o444)
            policy = runtime_apt_policy_paths(root / "apt")
            materialize_closed_apt_policy_fixture(policy)
            prepared_policy = runner.validate_apt_policy(
                policy, state="prepared"
            )
            self.assertEqual(prepared_policy["logs"], [])

            ambient_archives = root / "ambient-shared-cache"
            ambient_archives.mkdir()
            poisoned = ambient_archives / deb.name
            poisoned.write_bytes(b"x" * deb.stat().st_size)
            poisoned.chmod(0o444)
            state = root / "state"
            state.mkdir()
            (state / "status").write_bytes(b"")
            (state / "extended_states").write_bytes(b"")
            environment = {
                "APT_CONFIG": str(policy.bootstrap),
                "HOME": str(root),
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
            }
            common = [
                str(shutil.which("apt-get")),
                "--assume-yes",
                "--no-download",
                "--no-install-recommends",
                "-o",
                f"Dir::Cache::archives={ambient_archives}/",
                *runner.apt_policy_options(policy),
                "-o",
                "Debug::pkgDPkgPM=1",
                "-o",
                "APT::Sandbox::User=root",
                "-o",
                "Dpkg::Use-Pty=0",
                "-o",
                f"Dir::State={state}/",
                "-o",
                f"Dir::State::status={state / 'status'}",
                "install",
                str(deb),
            ]
            simulated = subprocess.run(
                [common[0], "--simulate", *common[1:]],
                env=environment,
                cwd=root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(
                simulated.returncode,
                0,
                simulated.stderr.decode(),
            )
            self.assertEqual(
                sorted(item.name for item in policy.archives.iterdir()),
                ["partial"],
            )
            preinstall_policy = runner.validate_apt_policy(
                policy, state="post-simulation-preinstall"
            )
            self.assertLessEqual(
                {
                    item["name"]
                    for item in preinstall_policy["logs"]
                },
                {"eipp.log.xz", "history.log", "term.log"},
            )

            missing = subprocess.run(
                common,
                env=environment,
                cwd=root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn(
                b"Pathname to install is not absolute "
                b"'expose-apt-path-fixture_1%3a2_all.deb'",
                missing.stderr,
            )
            cached = policy.archives / deb.name
            os.link(deb, cached)
            self.assertNotEqual(
                poisoned.stat().st_ino,
                cached.stat().st_ino,
            )
            admitted = subprocess.run(
                common,
                env=environment,
                cwd=root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            self.assertEqual(admitted.returncode, 0, admitted.stderr.decode())
            self.assertIn(
                str(cached).encode("ascii"),
                admitted.stdout + admitted.stderr,
            )
            self.assertNotIn(
                str(poisoned).encode("ascii"),
                admitted.stdout + admitted.stderr,
            )
            self.assertEqual(deb.stat().st_dev, cached.stat().st_dev)
            self.assertEqual(deb.stat().st_ino, cached.stat().st_ino)
            self.assertEqual(
                sorted(item.name for item in policy.archives.iterdir()),
                [deb.name, "lock", "partial"],
            )
            self.assertEqual(
                (policy.archives / "lock").stat().st_mode & 0o777,
                0o640,
            )
            self.assertEqual(
                sorted(item.name for item in policy.lists.iterdir()),
                ["auxfiles", "partial"],
            )
            self.assertLessEqual(
                {item.name for item in policy.log.iterdir()},
                {"eipp.log.xz", "history.log", "term.log"},
            )
            try:
                postinstall_policy = runner.validate_apt_policy(
                    policy, state="post-install"
                )
            except runner.RunnerError as error:
                self.fail(
                    f"{error.code}: {error.observed!r}"
                )
            self.assertEqual(
                postinstall_policy["state"],
                "post-install",
            )

    def test_exact_apt_plan_is_positive(self) -> None:
        values = identities()
        parsed = runner.parse_apt_plan(apt_output(values), values)
        self.assertEqual(len(parsed.identities), 159)
        self.assertEqual(parsed.not_upgraded, 16)

    def test_apt_not_upgraded_prestate_can_be_bound(self) -> None:
        values = identities()
        parsed = runner.parse_apt_plan(
            apt_output(values), values, expected_not_upgraded=16
        )
        self.assertEqual(parsed.not_upgraded, 16)
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_apt_plan(
                apt_output(values), values, expected_not_upgraded=15
            )
        self.assertEqual(raised.exception.code, "APT_PLAN_PRESTATE_DRIFT")

    def test_package_plan_expansion_is_fatal(self) -> None:
        values = identities()
        extra = runner.PackageIdentity(
            package="unreviewed-extra",
            version="1.0",
            architecture="amd64",
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_apt_plan(apt_output(values, extra=extra), values)
        self.assertIn(
            raised.exception.code,
            {"APT_PLAN_CARDINALITY_MISMATCH", "APT_PLAN_EXPANDED_OR_INCOMPLETE"},
        )

    def test_package_plan_version_drift_is_fatal(self) -> None:
        values = identities()
        output = apt_output(values).replace(
            values[0].version.encode(), b"9:wrong-version", 1
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_apt_plan(output, values)
        self.assertEqual(raised.exception.code, "APT_PLAN_EXPANDED_OR_INCOMPLETE")

    def test_package_plan_upgrade_is_fatal(self) -> None:
        values = identities()
        output = apt_output(values).replace(
            b"0 upgraded, 159 newly", b"1 upgraded, 159 newly"
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_apt_plan(output, values)
        self.assertEqual(raised.exception.code, "APT_PLAN_CARDINALITY_MISMATCH")

    def test_v5_cargo_build_argv_is_exact(self) -> None:
        self.assertEqual(
            runner.cargo_build_argv(Path("/cargo"), Path("/work/Cargo.toml")),
            [
                "/cargo",
                "build",
                "--locked",
                "--offline",
                "--manifest-path",
                "/work/Cargo.toml",
                "--package",
                "expose-exact-native-host-integration",
                "--bin",
                "expose-exact-native-host-gate",
            ],
        )

    def test_v5_build_environment_uses_only_attested_absolute_tools(self) -> None:
        toolchain = runner.admit_build_toolchain(
            runner.REPOSITORY_ROOT, physical=False
        )
        environment = runner.clean_environment(
            Path("/run/cargo-home"),
            Path("/run/target"),
            Path("/home/ccheever"),
            toolchain,
        )
        self.assertEqual(environment["PATH"], "")
        self.assertEqual(
            environment["RUSTC"], str(toolchain.paths["rustc"])
        )
        self.assertEqual(
            environment["CC_x86_64_unknown_linux_gnu"],
            str(toolchain.paths["c_compiler"]),
        )
        self.assertIn(
            str(toolchain.paths["linker"]), environment["RUSTFLAGS"]
        )
        self.assertEqual(
            environment["PKG_CONFIG"], str(toolchain.paths["pkg_config"])
        )

    def test_fixed_integration_mode_argv_is_exact(self) -> None:
        binary = Path("/run/target/debug/expose-exact-native-host-gate")
        self.assertEqual(
            runner.fixed_integration_argv(binary, "self-checks"),
            [str(binary), "--self-checks"],
        )
        self.assertEqual(
            runner.fixed_integration_argv(binary, "automated"),
            [str(binary), "--automated"],
        )
        nonce = "a" * 64
        self.assertEqual(
            runner.fixed_integration_argv(binary, "window", run_nonce=nonce),
            [str(binary), "--window", "--run-nonce", nonce],
        )

    def test_fixed_integration_mode_rejects_bad_nonce_and_extra_mode(self) -> None:
        binary = Path("/run/gate")
        with self.assertRaises(runner.RunnerError):
            runner.fixed_integration_argv(binary, "window", run_nonce="bad")
        with self.assertRaises(runner.RunnerError):
            runner.fixed_integration_argv(binary, "shell")

    def test_self_check_report_accepts_exact_negative_corpus(self) -> None:
        # @ref LLP 0150#required-producer-parity-and-adversarial-fixtures —
        # positional equality prevents a stale 27-check predecessor report
        # from borrowing the six new Rust-order checks.
        self.assertEqual(
            runner.SELF_CHECKS,
            (
                "positive-ready-allowlist",
                "positive-interactive-allowlist",
                "positive-protocol-header",
                "over-declared-protocol-header",
                "under-declared-protocol-header",
                "wrong-operation-count",
                "missing-repeated-root-create",
                "unexpected-31st-operation",
                "wrong-repeated-root-create-id",
                "wrong-repeated-root-create-type",
                "repeated-root-create-relocated-before",
                "repeated-root-create-relocated-after",
                "dirty-parent-flush-order-mutation",
                "reconnect-snapshot-as-ready",
                "reference-viewport-root-style-as-ready",
                "reference-viewport-layout-as-ready",
                "replay-order-mutation",
                "unsupported-node",
                "unsupported-style",
                "unsupported-property",
                "unsupported-event",
                "unsupported-handler",
                "unsupported-layout",
                "positive-nonce",
                "short-nonce",
                "uppercase-nonce",
                "non-hex-nonce",
                "positive-real-rust-producer-ready-parity",
                "typescript-fixture-rejected-by-real-producer-parity",
                "typescript-property-order-as-ready",
                "property-order-label-testid-role-as-ready",
                "property-order-role-testid-label-as-ready",
                "property-order-role-label-testid-as-ready",
            ),
        )
        value = self_check_fixture()
        self.assertEqual(
            runner.validate_self_checks(runner.canonical_bytes(value)),
            value,
        )

    def test_self_check_report_rejects_missing_duplicate_or_unexpected_check(
        self,
    ) -> None:
        for checks in (
            list(runner.SELF_CHECKS[:-1]),
            [*runner.SELF_CHECKS, runner.SELF_CHECKS[-1]],
            [*runner.SELF_CHECKS, "unexpected-success"],
            list(reversed(runner.SELF_CHECKS)),
        ):
            with self.subTest(checks=checks[:2]):
                value = self_check_fixture()
                value["checks"] = checks
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_self_checks(runner.canonical_bytes(value))
                self.assertEqual(
                    raised.exception.code, "SELF_CHECK_REPORT_INVALID"
                )

    def test_self_check_report_rejects_failed_status(self) -> None:
        value = self_check_fixture()
        value["status"] = "failed"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_self_checks(runner.canonical_bytes(value))
        self.assertEqual(raised.exception.code, "SELF_CHECK_REPORT_INVALID")

    def test_self_check_report_rejects_stale_llp0149_corpus(self) -> None:
        value = self_check_fixture()
        value["checks"] = list(runner.SELF_CHECKS[:27])
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_self_checks(runner.canonical_bytes(value))
        self.assertEqual(raised.exception.code, "SELF_CHECK_REPORT_INVALID")

    def test_self_check_report_rejects_noncredit_or_extra_field(self) -> None:
        for mutation in (*runner.NONCREDIT_FIELDS, "extra"):
            with self.subTest(mutation=mutation):
                value = self_check_fixture()
                if mutation == "extra":
                    value["unexpected"] = False
                else:
                    value[mutation] = True
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_self_checks(runner.canonical_bytes(value))
                self.assertEqual(
                    raised.exception.code, "SELF_CHECK_REPORT_INVALID"
                )

    def test_rust_replay_fixture_proves_testid_role_label_permutation(
        self,
    ) -> None:
        # @ref LLP 0150#required-producer-parity-and-adversarial-fixtures —
        # owner acceptance specifically requires the inherited mutation to be
        # re-derived after the base fixture changed order.
        source = (ROOT / "src" / "main.rs").read_text(encoding="utf-8")
        segment = source[
            source.index("let mut wrong_order ="):source.index(
                'require_self_check_rejection(\n'
                '        "replay/order mutation"'
            )
        ]
        self.assertIn("wrong_order.swap(13, 14);", segment)
        self.assertIn("&wrong_order,\n        12,", segment)
        self.assertIn(
            '["testId", "accessibilityRole", "accessibilityLabel"]',
            segment,
        )

    def test_rust_reconnect_fixture_proves_indices_13_through_15(
        self,
    ) -> None:
        # @ref LLP 0150#required-producer-parity-and-adversarial-fixtures —
        # the reconnect negative must fail for its 29-op shape, not because it
        # retained the stale property model.
        source = (ROOT / "src" / "main.rs").read_text(encoding="utf-8")
        segment = source[
            source.index("let reconnect_snapshot ="):source.index(
                'require_self_check_rejection(\n'
                '        "reconnect snapshot as ready"'
            )
        ]
        self.assertIn("&reconnect_snapshot,\n        13,", segment)
        self.assertIn(
            '["testId", "accessibilityLabel", "accessibilityRole"]',
            segment,
        )

    def test_metadata_argv_is_locked_offline(self) -> None:
        argv = runner.cargo_metadata_argv(Path("/cargo"), Path("/work/Cargo.toml"))
        self.assertEqual(argv[1], "metadata")
        self.assertIn("--locked", argv)
        self.assertIn("--offline", argv)

    def test_cargo_metadata_accepts_exact_serde_json_features(self) -> None:
        # @ref LLP 0150#fixed-inputs — Cargo.lock alone does not establish
        # preserve_order; the locked/offline resolved node is the authority.
        self.assertEqual(
            runner.SERDE_JSON_FEATURES,
            (
                "default",
                "float_roundtrip",
                "indexmap",
                "preserve_order",
                "std",
            ),
        )
        value = cargo_metadata_fixture()
        self.assertEqual(
            runner.validate_cargo_metadata_features(
                json.dumps(value, separators=(",", ":")).encode()
            ),
            {
                "features": list(runner.SERDE_JSON_FEATURES),
                "package_id": runner.SERDE_JSON_PACKAGE_ID,
            },
        )

    def test_cargo_metadata_rejects_every_feature_mismatch(self) -> None:
        mutations = {
            **{
                f"missing-{feature}": [
                    item
                    for item in runner.SERDE_JSON_FEATURES
                    if item != feature
                ]
                for feature in runner.SERDE_JSON_FEATURES
            },
            "duplicate": [
                *runner.SERDE_JSON_FEATURES,
                runner.SERDE_JSON_FEATURES[-1],
            ],
            "extra": [*runner.SERDE_JSON_FEATURES, "raw_value"],
            "reordered": list(reversed(runner.SERDE_JSON_FEATURES)),
        }
        for name, features in mutations.items():
            with self.subTest(name=name):
                value = cargo_metadata_fixture()
                value["resolve"]["nodes"][0]["features"] = features
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_cargo_metadata_features(
                        json.dumps(value, separators=(",", ":")).encode()
                    )
                self.assertEqual(
                    raised.exception.code,
                    "CARGO_METADATA_FEATURE_AUTHORITY_INVALID",
                )

    def test_cargo_metadata_rejects_missing_duplicate_or_wrong_package(self) -> None:
        for mutation in ("missing", "duplicate", "wrong-id"):
            with self.subTest(mutation=mutation):
                value = cargo_metadata_fixture()
                nodes = value["resolve"]["nodes"]
                if mutation == "missing":
                    nodes.pop(0)
                elif mutation == "duplicate":
                    nodes.append(dict(nodes[0]))
                else:
                    nodes[0]["id"] = (
                        "registry+https://github.com/rust-lang/"
                        "crates.io-index#serde_json@1.0.150"
                    )
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_cargo_metadata_features(
                        json.dumps(value, separators=(",", ":")).encode()
                    )
                self.assertEqual(
                    raised.exception.code,
                    "CARGO_METADATA_FEATURE_AUTHORITY_INVALID",
                )

    def test_cargo_metadata_rejects_ambiguous_json(self) -> None:
        for raw in (
            b"[]",
            b'{"resolve":{"nodes":[]},"resolve":{"nodes":[]}}',
            b'{"resolve":{"nodes":[]},"n":NaN}',
            b"{",
            b"\xff",
        ):
            with self.subTest(raw=raw):
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_cargo_metadata_features(raw)
                self.assertEqual(
                    raised.exception.code, "CARGO_METADATA_JSON_INVALID"
                )

    def test_systemd_boundary_has_required_properties_and_user(self) -> None:
        argv = runner.systemd_unit_argv(
            Path("/usr/bin/systemd-run"),
            "expose-llp0151-r4-abcdefgh",
            ["/bin/true"],
            user="ccheever",
            stdout_path=Path("/run/proof/stdout"),
            stderr_path=Path("/run/proof/stderr"),
        )
        self.assertIn("--property=PrivateNetwork=yes", argv)
        self.assertIn("--property=PrivateTmp=no", argv)
        self.assertIn("--property=RestrictAddressFamilies=AF_UNIX", argv)
        self.assertIn("--property=NoNewPrivileges=yes", argv)
        self.assertIn("--property=KillMode=control-group", argv)
        self.assertIn("--property=User=ccheever", argv)
        self.assertIn("--property=StandardInput=null", argv)
        self.assertIn("--property=StandardOutput=file:/run/proof/stdout", argv)
        self.assertIn("--property=StandardError=file:/run/proof/stderr", argv)
        self.assertIn("--expand-environment=no", argv)
        self.assertNotIn(
            "--property=CapabilityBoundingSet="
            "~CAP_SYS_ADMIN CAP_LINUX_IMMUTABLE",
            argv,
        )
        self.assertNotIn("--property=AmbientCapabilities=", argv)
        self.assertNotIn("--pipe", argv)

    def test_systemd_boundary_removes_immutable_override_capabilities(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh-apt-install"
        argv = runner.systemd_unit_argv(
            Path("/usr/bin/systemd-run"),
            unit,
            ["/usr/bin/apt-get"],
            user="root",
            immutable_protection=True,
        )
        self.assertIn(
            "--property=CapabilityBoundingSet="
            "~CAP_SYS_ADMIN CAP_LINUX_IMMUTABLE",
            argv,
        )
        self.assertIn("--property=AmbientCapabilities=", argv)
        show = runner.systemctl_show_argv(
            Path("/usr/bin/systemctl"),
            unit,
            immutable_protection=True,
        )
        self.assertIn("--property=CapabilityBoundingSet", show)
        self.assertIn("--property=AmbientCapabilities", show)

    def test_systemd_boundary_rejects_unbounded_unit_name(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.systemd_unit_argv(
                Path("/usr/bin/systemd-run"),
                "../../../other.service",
                ["/bin/true"],
                user="ccheever",
            )
        self.assertEqual(raised.exception.code, "UNIT_NAME_INVALID")

    def test_boundary_environment_injects_exact_unit_and_rejects_override(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        value = runner.boundary_command_environment({"PATH": ""}, unit)
        self.assertEqual(value[runner.TRANSIENT_UNIT_ENV], unit)
        self.assertNotIn(runner.PREDECESSOR_TRANSIENT_UNIT_ENV, value)
        self.assertNotIn(runner.EARLIER_TRANSIENT_UNIT_ENV, value)
        self.assertNotIn(runner.INITIAL_TRANSIENT_UNIT_ENV, value)
        self.assertNotIn(runner.LEGACY_TRANSIENT_UNIT_ENV, value)
        for reserved in (
            runner.TRANSIENT_UNIT_ENV,
            runner.PREDECESSOR_TRANSIENT_UNIT_ENV,
            runner.EARLIER_TRANSIENT_UNIT_ENV,
            runner.INITIAL_TRANSIENT_UNIT_ENV,
            runner.LEGACY_TRANSIENT_UNIT_ENV,
        ):
            with (
                self.subTest(reserved=reserved),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.boundary_command_environment(
                    {reserved: "other"},
                    unit,
                )
            self.assertEqual(
                raised.exception.code, "BOUNDARY_ENVIRONMENT_RESERVED_KEY"
            )

    def test_unit_property_readback_positive(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        raw = (
            b"ActiveState=active\n"
            b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
            b"MainPID=123\nNoNewPrivileges=yes\n"
            b"PrivateNetwork=yes\nPrivateTmp=no\n"
            b"RestrictAddressFamilies=AF_UNIX\nUser=ccheever\n"
        )
        value = runner.parse_systemd_properties(raw, "ccheever", unit)
        self.assertEqual(value["MainPID"], "123")

    def test_unit_property_readback_rejects_network_widening(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        raw = (
            b"ActiveState=active\n"
            b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
            b"MainPID=123\nNoNewPrivileges=yes\n"
            b"PrivateNetwork=no\nPrivateTmp=no\n"
            b"RestrictAddressFamilies=AF_UNIX\nUser=ccheever\n"
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_systemd_properties(raw, "ccheever", unit)
        self.assertEqual(raised.exception.code, "OFFLINE_BOUNDARY_PROPERTY_MISMATCH")

    def test_unit_property_readback_rejects_wrong_active_cgroup(self) -> None:
        raw = (
            b"ActiveState=active\n"
            b"ControlGroup=/system.slice/unrelated.service\n"
            b"MainPID=123\nNoNewPrivileges=yes\n"
            b"PrivateNetwork=yes\nPrivateTmp=no\n"
            b"RestrictAddressFamilies=AF_UNIX\nUser=ccheever\n"
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.parse_systemd_properties(
                raw, "ccheever", "expose-llp0151-r4-abcdefgh"
            )
        self.assertEqual(
            raised.exception.code, "OFFLINE_BOUNDARY_PROPERTY_MISMATCH"
        )

    def test_immutable_property_readback_requires_positive_capability_set(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh-apt-install"
        raw = (
            b"ActiveState=active\n"
            b"AmbientCapabilities=\n"
            b"CapabilityBoundingSet=cap_chown cap_dac_override cap_setuid\n"
            b"ControlGroup=/system.slice/"
            b"expose-llp0151-r4-abcdefgh-apt-install.service\n"
            b"MainPID=123\nNoNewPrivileges=yes\n"
            b"PrivateNetwork=yes\nPrivateTmp=no\n"
            b"RestrictAddressFamilies=AF_UNIX\nUser=root\n"
        )
        value = runner.parse_systemd_properties(
            raw,
            "root",
            unit,
            immutable_protection=True,
        )
        self.assertEqual(value["AmbientCapabilities"], "")
        for label, mutation in {
            "missing-bounding": raw.replace(
                b"CapabilityBoundingSet=cap_chown cap_dac_override cap_setuid\n",
                b"",
            ),
            "ambient-retained": raw.replace(
                b"AmbientCapabilities=\n",
                b"AmbientCapabilities=cap_sys_admin\n",
            ),
            "sys-admin-retained": raw.replace(
                b"cap_chown cap_dac_override cap_setuid",
                b"cap_chown cap_sys_admin cap_setuid",
            ),
            "linux-immutable-retained": raw.replace(
                b"cap_chown cap_dac_override cap_setuid",
                b"cap_chown cap_linux_immutable cap_setuid",
            ),
            "inverted-readback": raw.replace(
                b"cap_chown cap_dac_override cap_setuid",
                b"~cap_sys_admin cap_linux_immutable",
            ),
        }.items():
            with (
                self.subTest(label=label),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.parse_systemd_properties(
                    mutation,
                    "root",
                    unit,
                    immutable_protection=True,
                )
            self.assertEqual(
                raised.exception.code,
                "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
            )

    def test_offline_boundary_evidence_uses_explicit_expected_unit_user(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh-apt-simulate"
        argv = ["/usr/bin/apt-get", "--simulate"]
        boundary = offline_boundary_fixture(
            unit, main_pid=7009, namespace="net:[4026533009]"
        )
        process = {
            "argv": argv,
            "boundary": boundary,
            "returncode": 0,
            "stderr": "",
            "stderr_sha256": runner.sha256_bytes(b""),
            "stdout": "",
            "stdout_sha256": runner.sha256_bytes(b""),
            "unit": unit,
            "unit_properties": offline_unit_properties_fixture(
                unit,
                boundary,
                offline_unit_teardown_fixture(unit),
                user="root",
            ),
        }
        self.assertEqual(
            runner.validate_offline_boundary_evidence(
                process,
                unit=unit,
                controller_python=controller_identities_fixture()["python"],
                expected_argv=argv,
                expected_unit_user="root",
            ),
            process,
        )
        for expected_user, observed_user in (
            ("root", runner.BUILD_USER),
            (runner.BUILD_USER, "root"),
        ):
            with self.subTest(
                expected_user=expected_user,
                observed_user=observed_user,
            ):
                mutated = json.loads(json.dumps(process))
                mutated["unit_properties"]["User"] = observed_user
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_offline_boundary_evidence(
                        mutated,
                        unit=unit,
                        controller_python=controller_identities_fixture()[
                            "python"
                        ],
                        expected_argv=argv,
                        expected_unit_user=expected_user,
                    )
                self.assertEqual(
                    raised.exception.code,
                    "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
                )

    def test_offline_boundary_evidence_reconstructs_immutable_protection(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh-apt-install"
        argv = ["/usr/bin/apt-get", "--no-download"]
        environment = {"APT_CONFIG": "/run/policy.conf", "PATH": ""}
        process = offline_process_fixture(
            argv,
            unit,
            environment=environment,
            immutable_protection=True,
            main_pid=7011,
            namespace="net:[4026533011]",
            user="root",
        )
        self.assertEqual(
            runner.validate_offline_boundary_evidence(
                process,
                unit=unit,
                controller_python=controller_identities_fixture()["python"],
                expected_argv=argv,
                expected_environment=environment,
                expected_unit_user="root",
                immutable_protection=True,
            ),
            process,
        )
        for label, mutate in (
            (
                "missing-property",
                lambda value: value["unit_properties"].pop(
                    "AmbientCapabilities"
                ),
            ),
            (
                "property-retains-capability",
                lambda value: value["unit_properties"].__setitem__(
                    "CapabilityBoundingSet",
                    "cap_chown cap_sys_admin",
                ),
            ),
            (
                "handshake-mode-drift",
                lambda value: value["boundary"][
                    "immutable_capabilities"
                ].__setitem__("required", False),
            ),
        ):
            mutated = json.loads(json.dumps(process))
            mutate(mutated)
            with (
                self.subTest(label=label),
                self.assertRaises(runner.RunnerError),
            ):
                runner.validate_offline_boundary_evidence(
                    mutated,
                    unit=unit,
                    controller_python=controller_identities_fixture()[
                        "python"
                    ],
                    expected_argv=argv,
                    expected_environment=environment,
                    expected_unit_user="root",
                    immutable_protection=True,
                )

    def test_boundary_handshake_requires_exact_stdio_and_af_union(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        python_identity = {
            "device": 1,
            "inode": 2,
            "path": "/usr/bin/python3.12",
            "sha256": "a" * 64,
        }
        handshake = {
            "address_families": {
                "AF_INET": {"denied": True, "errno": errno.EAFNOSUPPORT},
                "AF_INET6": {"denied": True, "errno": errno.EAFNOSUPPORT},
                "AF_NETLINK": {"denied": True, "errno": errno.EAFNOSUPPORT},
                "AF_UNIX": {"socket": "PASS", "socketpair": "PASS"},
            },
            "cgroup_path": f"/system.slice/{unit}.service",
            "executable": python_identity["path"],
            "executable_device": python_identity["device"],
            "executable_inode": python_identity["inode"],
            "executable_sha256": python_identity["sha256"],
            "environment_sha256": "b" * 64,
            "format": "expose-offline-boundary-handshake-v2",
            "immutable_capabilities":
                immutable_capabilities_fixture(),
            "network_namespace": "net:[123]",
            "nonstdio_descriptors": [],
            "pid": 123,
            "process_group": 123,
            "start_ticks": 456,
            "stdio": {
                "0": {"is_socket": False, "mode_type": 8192},
                "1": {"is_socket": False, "mode_type": 8192},
                "2": {"is_socket": False, "mode_type": 8192},
            },
            "unit": unit,
        }
        self.assertEqual(
            runner.validate_boundary_handshake(
                handshake, 123, unit, python_identity=python_identity
            ),
            handshake,
        )
        wrong_cgroup = json.loads(json.dumps(handshake))
        wrong_cgroup["cgroup_path"] = (
            f"/attacker/system.slice/{unit}.service"
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_boundary_handshake(
                wrong_cgroup, 123, unit, python_identity=python_identity
            )
        self.assertEqual(raised.exception.code, "OFFLINE_HANDSHAKE_MISMATCH")
        for field, member in (
            ("stdio", "2"),
            ("address_families", "AF_NETLINK"),
        ):
            mutated = json.loads(json.dumps(handshake))
            del mutated[field][member]
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_boundary_handshake(
                    mutated, 123, unit, python_identity=python_identity
                )
            self.assertEqual(raised.exception.code, "OFFLINE_HANDSHAKE_MISMATCH")

    def test_boundary_handshake_binds_immutable_capability_mode(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh-apt-install"
        python_identity = {
            "device": 41,
            "inode": 17_123,
            "path": "/usr/bin/python3.12",
            "sha256": "5" * 64,
        }
        handshake = offline_boundary_fixture(
            unit,
            main_pid=7123,
            namespace="net:[4026533123]",
            immutable_protection=True,
        )
        self.assertEqual(
            runner.validate_boundary_handshake(
                handshake,
                7123,
                unit,
                python_identity=python_identity,
                immutable_protection=True,
            ),
            handshake,
        )
        mutations = {}
        missing = json.loads(json.dumps(handshake))
        del missing["immutable_capabilities"]
        mutations["missing"] = missing
        required_drift = json.loads(json.dumps(handshake))
        required_drift["immutable_capabilities"]["required"] = False
        mutations["required-drift"] = required_drift
        forbidden = json.loads(json.dumps(handshake))
        forbidden["immutable_capabilities"] = immutable_capabilities_fixture(
            required=True,
            forbidden_absent=False,
        )
        mutations["forbidden-retained"] = forbidden
        forged_verdict = json.loads(json.dumps(handshake))
        forged_verdict["immutable_capabilities"]["forbidden_absent"] = False
        mutations["forged-verdict"] = forged_verdict
        ambient = json.loads(json.dumps(handshake))
        ambient["immutable_capabilities"]["sets"]["CapAmb"] = (
            f"{1 << runner.CAP_SYS_ADMIN:016x}"
        )
        mutations["ambient-retained"] = ambient
        no_new_privs = json.loads(json.dumps(handshake))
        no_new_privs["immutable_capabilities"]["no_new_privs"] = 0
        mutations["no-new-privileges-disabled"] = no_new_privs
        for label, mutation in mutations.items():
            with (
                self.subTest(label=label),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.validate_boundary_handshake(
                    mutation,
                    7123,
                    unit,
                    python_identity=python_identity,
                    immutable_protection=True,
                )
            self.assertEqual(
                raised.exception.code,
                "OFFLINE_HANDSHAKE_CAPABILITY_MISMATCH",
            )

    def test_unprotected_handshake_records_exact_false_mode(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh-build"
        handshake = offline_boundary_fixture(
            unit,
            main_pid=7124,
            namespace="net:[4026533124]",
        )
        capabilities = handshake["immutable_capabilities"]
        self.assertIs(capabilities["required"], False)
        runner.validate_immutable_capability_evidence(
            capabilities,
            required=False,
        )
        ambient_root = immutable_capabilities_fixture(
            required=False,
            forbidden_absent=False,
        )
        self.assertEqual(
            runner.validate_immutable_capability_evidence(
                ambient_root,
                required=False,
            ),
            ambient_root,
        )
        optional_kernel_fields_absent = json.loads(
            json.dumps(capabilities)
        )
        optional_kernel_fields_absent["sets"]["CapAmb"] = None
        optional_kernel_fields_absent["no_new_privs"] = None
        self.assertEqual(
            runner.validate_immutable_capability_evidence(
                optional_kernel_fields_absent,
                required=False,
            ),
            optional_kernel_fields_absent,
        )

    def test_offline_teardown_accepts_systemd_released_control_group(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"LoadState=not-found\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, inactive]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with mock.patch.object(runner.Path, "exists", return_value=False):
            value = executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(value["status"], "PASS")
        self.assertEqual(
            value["cgroup_path"],
            f"/sys/fs/cgroup/system.slice/{unit}.service",
        )
        self.assertFalse(value["cgroup_path_present"])
        self.assertEqual(value["properties"]["ControlGroup"], "")
        self.assertEqual(value["reset_disposition"], "already-unloaded")
        self.assertIsNone(value["reset_exit"])
        self.assertNotIn(
            "CGroupMembers", value["pre_reset_properties"]
        )
        runner.validate_offline_unit_teardown_record(value, unit=unit)

    def test_offline_teardown_accepts_nonzero_stop_only_after_release(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        absent = subprocess.CompletedProcess(
            (), 5, b"", b"Unit is not loaded.\n"
        )
        released = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"LoadState=not-found\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [absent, released]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with (
            mock.patch.object(
                runner,
                "snapshot_cgroup_members",
                return_value=(True, {".": []}),
            ),
        ):
            value = executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(value["stop_exit"], 5)
        self.assertEqual(
            value["stop_disposition"], "already-unloaded"
        )
        self.assertEqual(value["stop_stderr"], "Unit is not loaded.\n")
        self.assertEqual(command_executor.run.call_count, 2)
        runner.validate_offline_unit_teardown_record(value, unit=unit)

    def test_offline_teardown_nonterminal_nonzero_stop_uses_fallback(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        absent = subprocess.CompletedProcess(
            (), 5, b"", b"stop failed\n"
        )
        loaded = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=failed\n"
                b"ControlGroup=/system.slice/"
                + unit.encode("ascii")
                + b".service\n"
                b"LoadState=loaded\nMainPID=0\nSubState=failed\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        released = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"LoadState=not-found\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [
            absent,
            loaded,
            okay,
            okay,
            released,
        ]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with mock.patch.object(runner.Path, "exists", return_value=False):
            value = executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(value["status"], "FALLBACK_COMPLETE")
        self.assertEqual(value["stop_disposition"], "fallback")
        self.assertEqual(
            [item["action"] for item in value["fallback"]],
            ["SIGTERM", "SIGKILL"],
        )
        calls = [call.args[0] for call in command_executor.run.call_args_list]
        self.assertIn("--signal=SIGTERM", calls[2])
        self.assertIn("--signal=SIGKILL", calls[3])
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_offline_unit_teardown_record(value, unit=unit)
        self.assertEqual(
            raised.exception.code,
            "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
        )

    def test_offline_teardown_records_present_empty_expected_cgroup(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"LoadState=not-found\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, inactive]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with (
            mock.patch.object(
                runner,
                "snapshot_cgroup_members",
                return_value=(True, {".": []}),
            ),
        ):
            value = executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertTrue(value["cgroup_path_present"])
        self.assertEqual(value["properties"]["CGroupMembers"], {".": []})
        runner.validate_offline_unit_teardown_record(value, unit=unit)

    def test_offline_teardown_resets_loaded_unit_and_reads_release_back(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        loaded = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=failed\n"
                b"ControlGroup=/system.slice/"
                + unit.encode("ascii")
                + b".service\n"
                b"LoadState=loaded\nMainPID=0\nSubState=failed\n"
            ),
            stderr=b"",
        )
        released = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"LoadState=not-found\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [
            okay,
            loaded,
            okay,
            released,
        ]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with (
            mock.patch.object(
                runner,
                "snapshot_cgroup_members",
                return_value=(True, {".": []}),
            ),
        ):
            value = executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(value["reset_disposition"], "loaded-unit-reset")
        self.assertEqual(value["reset_exit"], 0)
        self.assertEqual(
            value["pre_reset_properties"]["LoadState"], "loaded"
        )
        self.assertEqual(value["properties"]["LoadState"], "not-found")
        self.assertTrue(value["cgroup_path_present"])
        self.assertEqual(value["properties"]["CGroupMembers"], {".": []})
        runner.validate_offline_unit_teardown_record(value, unit=unit)

    def test_offline_teardown_loaded_unit_reset_failure_is_fatal(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        loaded = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=failed\nControlGroup=\n"
                b"LoadState=loaded\nMainPID=0\nSubState=failed\n"
            ),
            stderr=b"",
        )
        reset_failed = subprocess.CompletedProcess(
            (), 1, b"", b"unit reset failed"
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, loaded, reset_failed]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with self.assertRaises(runner.RunnerError) as raised:
            executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(
            raised.exception.code, "OFFLINE_UNIT_RESET_FAILED"
        )

    def test_offline_teardown_loaded_unit_must_read_back_unloaded(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        loaded = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=failed\nControlGroup=\n"
                b"LoadState=loaded\nMainPID=0\nSubState=failed\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, loaded, okay, loaded]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with self.assertRaises(runner.RunnerError) as raised:
            executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(
            raised.exception.code, "OFFLINE_UNIT_NOT_UNLOADED"
        )

    def test_offline_teardown_rejects_wrong_nonempty_control_group(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        wrong = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\n"
                b"ControlGroup=/system.slice/unrelated.service\n"
                b"LoadState=loaded\nMainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, wrong]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with self.assertRaises(runner.RunnerError) as raised:
            executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(raised.exception.code, "OFFLINE_UNIT_NOT_EMPTY")

    def test_offline_teardown_rejects_missing_control_group_field(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        missing = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nLoadState=not-found\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        command_executor = mock.Mock()
        command_executor.run.side_effect = [okay, missing]
        process = mock.Mock()
        process.poll.return_value = 0
        executor = runner.OfflineUnitExecutor(
            systemd_run=Path("/usr/bin/systemd-run"),
            systemctl=Path("/usr/bin/systemctl"),
            python=Path(sys.executable),
            executor=command_executor,
        )
        with self.assertRaises(runner.RunnerError) as raised:
            executor._cleanup_started_unit(
                process, unit, Path("/fixture")
            )
        self.assertEqual(raised.exception.code, "OFFLINE_UNIT_NOT_EMPTY")

    def test_teardown_validators_bind_released_group_to_expected_path(self) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        offline = offline_unit_teardown_fixture(unit)
        self.assertEqual(
            runner.validate_offline_unit_teardown_record(
                offline, unit=unit
            ),
            offline,
        )
        loaded_reset = json.loads(json.dumps(offline))
        loaded_reset["pre_reset_properties"] = {
            "ActiveState": "failed",
            "ControlGroup": f"/system.slice/{unit}.service",
            "LoadState": "loaded",
            "MainPID": "0",
            "SubState": "failed",
        }
        loaded_reset["reset_disposition"] = "loaded-unit-reset"
        loaded_reset["reset_exit"] = 0
        self.assertEqual(
            runner.validate_offline_unit_teardown_record(
                loaded_reset, unit=unit
            ),
            loaded_reset,
        )
        wrong_disposition = json.loads(json.dumps(loaded_reset))
        wrong_disposition["reset_disposition"] = "already-unloaded"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_offline_unit_teardown_record(
                wrong_disposition, unit=unit
            )
        self.assertEqual(
            raised.exception.code,
            "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
        )
        for value, field in (
            (offline, "stop_exit"),
            (loaded_reset, "reset_exit"),
        ):
            boolean_exit = json.loads(json.dumps(value))
            boolean_exit[field] = False
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_offline_unit_teardown_record(
                    boolean_exit, unit=unit
                )
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
            )
        boolean_nonzero_stop = json.loads(json.dumps(offline))
        boolean_nonzero_stop["stop_exit"] = True
        boolean_nonzero_stop["stop_disposition"] = "already-unloaded"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_offline_unit_teardown_record(
                boolean_nonzero_stop, unit=unit
            )
        self.assertEqual(
            raised.exception.code,
            "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
        )
        for invalid_key in ("../escape", "/absolute", "child//leaf"):
            invalid_members = json.loads(json.dumps(offline))
            invalid_members["cgroup_path_present"] = True
            invalid_members["properties"]["CGroupMembers"] = {
                ".": [],
                invalid_key: [],
            }
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_offline_unit_teardown_record(
                    invalid_members, unit=unit
                )
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
            )

        presenter = presenter_unit_teardown_fixture(unit)
        self.assertEqual(
            runner.validate_presenter_unit_teardown_record(
                presenter, unit=unit
            ),
            presenter,
        )
        retained_group = json.loads(json.dumps(presenter))
        retained_group["fields"]["ControlGroup"] = (
            f"/system.slice/{unit}.service"
        )
        self.assertEqual(
            runner.validate_presenter_unit_teardown_record(
                retained_group, unit=unit
            ),
            retained_group,
        )
        for boolean_exit in (False, True):
            invalid_exit = json.loads(json.dumps(presenter))
            invalid_exit["targeted_term_exit"] = boolean_exit
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_presenter_unit_teardown_record(
                    invalid_exit, unit=unit
                )
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
            )
        for invalid_key in ("../escape", "/absolute", "child//leaf"):
            invalid_members = json.loads(json.dumps(presenter))
            invalid_members["cgroup_path_present"] = True
            invalid_members["cgroup_members"] = {
                ".": [],
                invalid_key: [],
            }
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_presenter_unit_teardown_record(
                    invalid_members, unit=unit
                )
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
            )

        for validator, value, fields_key, code in (
            (
                runner.validate_offline_unit_teardown_record,
                offline,
                "properties",
                "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
            ),
            (
                runner.validate_presenter_unit_teardown_record,
                presenter,
                "fields",
                "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
            ),
        ):
            with self.subTest(validator=validator.__name__):
                wrong_group = json.loads(json.dumps(value))
                wrong_group[fields_key]["ControlGroup"] = (
                    "/system.slice/unrelated.service"
                )
                with self.assertRaises(runner.RunnerError) as raised:
                    validator(wrong_group, unit=unit)
                self.assertEqual(raised.exception.code, code)
                wrong_path = json.loads(json.dumps(value))
                wrong_path["cgroup_path"] = (
                    "/sys/fs/cgroup/system.slice/unrelated.service"
                )
                with self.assertRaises(runner.RunnerError) as raised:
                    validator(wrong_path, unit=unit)
                self.assertEqual(raised.exception.code, code)
                inconsistent = json.loads(json.dumps(value))
                inconsistent["cgroup_path_present"] = True
                with self.assertRaises(runner.RunnerError) as raised:
                    validator(inconsistent, unit=unit)
                self.assertEqual(raised.exception.code, code)

    def test_started_unit_failure_always_runs_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            process = mock.Mock()
            account = mock.Mock(pw_uid=os.getuid(), pw_gid=os.getgid())
            executor = runner.OfflineUnitExecutor(
                systemd_run=Path("/usr/bin/systemd-run"),
                systemctl=Path("/usr/bin/systemctl"),
                python=Path(sys.executable),
            )
            with (
                mock.patch.object(runner.os, "geteuid", return_value=0),
                mock.patch.object(runner.pwd, "getpwnam", return_value=account),
                mock.patch.object(runner.os, "chown"),
                mock.patch.object(runner.subprocess, "Popen", return_value=process),
                mock.patch.object(
                    executor,
                    "_complete_started_unit",
                    side_effect=OSError("fixture post-start failure"),
                ),
                mock.patch.object(
                    executor,
                    "_cleanup_started_unit",
                    return_value={"status": "PASS"},
                ) as cleanup,
            ):
                with self.assertRaises(runner.RunnerError) as raised:
                    executor.execute(
                        unit="expose-llp0151-r4-abcdefgh",
                        command=["/bin/true"],
                        environment={"PATH": ""},
                        cwd=Path(directory),
                        user="ccheever",
                        control_root=Path(directory) / "control",
                    )
            self.assertEqual(
                raised.exception.code, "OFFLINE_UNIT_OPERATION_UNEXPECTED"
            )
            self.assertEqual(
                raised.exception.observed["unit_teardown"]["status"], "PASS"
            )
            cleanup.assert_called_once_with(
                process, "expose-llp0151-r4-abcdefgh", Path(directory)
            )

    def test_executor_propagates_immutable_protection_to_child_and_readback(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            unit = "expose-llp0151-r4-abcdefgh-apt-install"
            process = mock.Mock()
            account = mock.Mock(pw_uid=os.getuid(), pw_gid=os.getgid())
            completed = runner.BoundaryCommandResult(
                argv=("/bin/true",),
                boundary={},
                returncode=0,
                stderr=b"",
                stdout=b"",
                unit=unit,
                unit_properties={},
            )
            executor = runner.OfflineUnitExecutor(
                systemd_run=Path("/usr/bin/systemd-run"),
                systemctl=Path("/usr/bin/systemctl"),
                python=Path(sys.executable),
            )
            with (
                mock.patch.object(runner.os, "geteuid", return_value=0),
                mock.patch.object(
                    runner.pwd,
                    "getpwnam",
                    return_value=account,
                ),
                mock.patch.object(runner.os, "chown"),
                mock.patch.object(
                    runner.subprocess,
                    "Popen",
                    return_value=process,
                ) as popen,
                mock.patch.object(
                    executor,
                    "_complete_started_unit",
                    return_value=completed,
                ) as complete,
                mock.patch.object(
                    executor,
                    "_cleanup_started_unit",
                    return_value={"status": "PASS"},
                ),
            ):
                executor.execute(
                    unit=unit,
                    command=["/bin/true"],
                    environment={"PATH": ""},
                    cwd=root,
                    user="root",
                    control_root=root / "control",
                    immutable_protection=True,
                )
            launch = popen.call_args.args[0]
            self.assertIn(
                "--property=CapabilityBoundingSet="
                "~CAP_SYS_ADMIN CAP_LINUX_IMMUTABLE",
                launch,
            )
            self.assertIn("--property=AmbientCapabilities=", launch)
            self.assertIs(
                complete.call_args.kwargs["immutable_protection"],
                True,
            )
            payload = json.loads(
                (root / "control" / "payload.v2.json").read_text()
            )
            self.assertIs(payload["immutable_protection"], True)

    def test_started_unit_cleanup_failure_preserves_both_errors(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            process = mock.Mock()
            account = mock.Mock(pw_uid=os.getuid(), pw_gid=os.getgid())
            executor = runner.OfflineUnitExecutor(
                systemd_run=Path("/usr/bin/systemd-run"),
                systemctl=Path("/usr/bin/systemctl"),
                python=Path(sys.executable),
            )
            with (
                mock.patch.object(runner.os, "geteuid", return_value=0),
                mock.patch.object(runner.pwd, "getpwnam", return_value=account),
                mock.patch.object(runner.os, "chown"),
                mock.patch.object(runner.subprocess, "Popen", return_value=process),
                mock.patch.object(
                    executor,
                    "_complete_started_unit",
                    side_effect=OSError("operation failed"),
                ),
                mock.patch.object(
                    executor,
                    "_cleanup_started_unit",
                    side_effect=OSError("cleanup failed"),
                ),
            ):
                with self.assertRaises(runner.RunnerError) as raised:
                    executor.execute(
                        unit="expose-llp0151-r4-abcdefgh",
                        command=["/bin/true"],
                        environment={"PATH": ""},
                        cwd=Path(directory),
                        user="ccheever",
                        control_root=Path(directory) / "control",
                    )
            self.assertEqual(
                raised.exception.code, "OFFLINE_UNIT_TEARDOWN_FAILED"
            )
            self.assertIn("operation failed", raised.exception.observed["operation_error"])
            self.assertIn("cleanup failed", raised.exception.observed["teardown_error"])

    def test_address_family_probe_uses_stream_and_raw_netlink(self) -> None:
        calls: list[tuple[int, int, int]] = []

        class FakeSocket:
            def close(self) -> None:
                return None

        def create_socket(
            family: int, socket_type: int, protocol: int = 0
        ) -> FakeSocket:
            calls.append((family, socket_type, protocol))
            if family == socket.AF_UNIX:
                return FakeSocket()
            raise OSError(errno.EAFNOSUPPORT, "fixture denial")

        with (
            mock.patch.object(runner.socket, "socket", side_effect=create_socket),
            mock.patch.object(
                runner.socket,
                "socketpair",
                return_value=(FakeSocket(), FakeSocket()),
            ),
        ):
            value = runner.address_family_probe()
        self.assertTrue(value["AF_INET"]["denied"])
        self.assertIn((socket.AF_INET, socket.SOCK_STREAM, 0), calls)
        self.assertIn((socket.AF_INET6, socket.SOCK_STREAM, 0), calls)
        self.assertIn(
            (
                getattr(socket, "AF_NETLINK", 16),
                socket.SOCK_RAW,
                getattr(socket, "NETLINK_ROUTE", 0),
            ),
            calls,
        )

    def test_nonstdio_descriptor_is_fatal(self) -> None:
        descriptor = os.open("/dev/null", os.O_RDONLY)
        try:
            with self.assertRaises(runner.RunnerError) as raised:
                runner.inherited_nonstdio_probe()
        finally:
            os.close(descriptor)
        self.assertEqual(
            raised.exception.code, "INHERITED_NONSTDIO_DESCRIPTOR"
        )

    def test_cgroup_descendant_inventory_includes_nested_members(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "cgroup.procs").write_text("", encoding="ascii")
            child = root / "child"
            child.mkdir()
            (child / "cgroup.procs").write_text("321\n", encoding="ascii")
            self.assertEqual(
                runner.cgroup_descendant_members(root),
                {".": [], "child": [321]},
            )

    def test_cgroup_snapshot_disappearance_is_coherent_absence(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "unit.service"
            root.mkdir()

            def disappear(_root: Path) -> dict:
                root.rmdir()
                raise FileNotFoundError(str(root))

            with mock.patch.object(
                runner,
                "cgroup_descendant_members",
                side_effect=disappear,
            ):
                self.assertEqual(
                    runner.snapshot_cgroup_members(root),
                    (False, {}),
                )

    def test_cgroup_snapshot_unreadable_is_not_absence(self) -> None:
        root = Path("/sys/fs/cgroup/system.slice/fixture.service")
        with (
            mock.patch.object(
                runner.Path,
                "lstat",
                side_effect=PermissionError("fixture denial"),
            ),
            self.assertRaises(runner.RunnerError) as raised,
        ):
            runner.snapshot_cgroup_members(root)
        self.assertEqual(
            raised.exception.code, "CGROUP_SNAPSHOT_UNREADABLE"
        )

    def test_private_boundary_child_is_parser_reachable(self) -> None:
        options = runner.parser().parse_args(
            ["_boundary-child", "--control-root", "/run/fixture"]
        )
        self.assertIs(options.handler, runner.execute_boundary_child)

    def test_x11_preflight_accepts_filesystem_socket_and_private_authority(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            socket_root = root / "sockets"
            socket_root.mkdir()
            x_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            x_socket.bind(str(socket_root / "X17"))
            self.addCleanup(x_socket.close)
            authority = root / "authority"
            authority.write_bytes(b"fixture-cookie")
            authority.chmod(0o600)
            value = runner.validate_x11_preflight(
                ":17", authority, socket_root=socket_root
            )
            self.assertEqual(value["filesystem_socket"], str(socket_root / "X17"))

    def test_x11_preflight_rejects_public_authority(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            socket_root = root / "sockets"
            socket_root.mkdir()
            x_socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            x_socket.bind(str(socket_root / "X17"))
            self.addCleanup(x_socket.close)
            authority = root / "authority"
            authority.write_bytes(b"fixture-cookie")
            authority.chmod(0o666)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_x11_preflight(":17", authority, socket_root=socket_root)
            self.assertEqual(raised.exception.code, "X11_AUTHORITY_OR_SOCKET_UNSAFE")

    def test_input_inventory_scopes_fallback_claim(self) -> None:
        value = runner.input_inventory(
            xinput_available=False,
            xinput_list=None,
            proc_bus_input_devices="I: Bus=0003 Vendor=0000 Product=0000\n",
            dev_input_entries=["event0", "mouse0"],
            dev_input_inventory_complete=True,
            xi2_source_device=None,
        )
        self.assertIn("operator-attestation", value["claim_scope"])
        self.assertIn("no XI2", value["claim_scope"])

    def test_input_inventory_requires_complete_fallback(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.input_inventory(
                xinput_available=False,
                xinput_list=None,
                proc_bus_input_devices="",
                dev_input_entries=[],
                dev_input_inventory_complete=False,
                xi2_source_device=None,
            )
        self.assertEqual(raised.exception.code, "INPUT_INVENTORY_INCOMPLETE")

    def test_complete_xi2_allows_absent_dev_input_without_source_claim(self) -> None:
        value = runner.input_inventory(
            xinput_available=False,
            xinput_list=None,
            proc_bus_input_devices="kernel inventory",
            dev_input_entries=[],
            dev_input_inventory_complete=False,
            xi2_source_device=None,
            xi2_devices_complete=True,
        )
        self.assertFalse(value["xi2_source_observed"])
        self.assertIn("no XI2 source identity", value["claim_scope"])

    def test_session_a_strict_report_positive_and_negative_sequences(self) -> None:
        report, binary, unit = session_a_fixture()
        raw = runner.canonical_bytes(report)
        self.assertEqual(runner.validate_session_a(raw, binary, unit), report)
        report["session"]["action_receipt"]["host_sequence"] = -10
        report["session"]["action_receipt"]["acknowledged_host_sequence"] = -9
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_session_a(runner.canonical_bytes(report), binary, unit)
        self.assertEqual(raised.exception.code, "SESSION_A_REPORT_INVALID")

    def test_session_a_rejects_missing_teardown_and_process_binding(self) -> None:
        report, binary, unit = session_a_fixture()
        del report["session"]["teardown"]["eof_observed"]
        with self.assertRaises(runner.RunnerError):
            runner.validate_session_a(runner.canonical_bytes(report), binary, unit)
        report, binary, unit = session_a_fixture()
        report["session"]["worker_process"]["executable_inode"] += 1
        with self.assertRaises(runner.RunnerError):
            runner.validate_session_a(runner.canonical_bytes(report), binary, unit)

    def test_session_b_strict_report_positive_and_nonce_negative(self) -> None:
        report, binary, unit, nonce = session_b_fixture()
        self.assertEqual(
            runner.validate_session_b(
                runner.canonical_bytes(report), binary, unit, nonce
            ),
            report,
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_session_b(
                runner.canonical_bytes(report), binary, unit, "c" * 64
            )
        self.assertEqual(raised.exception.code, "SESSION_B_REPORT_INVALID")
        report, binary, unit, nonce = session_b_fixture()
        report["session"]["action_receipt"]["ownership"]["app_owner_id"] -= 1
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_session_b(
                runner.canonical_bytes(report), binary, unit, nonce
            )
        self.assertEqual(
            raised.exception.code, "SESSION_B_OWNERSHIP_INVALID"
        )

    def test_session_b_checkpoint_terminal_join_is_exact(self) -> None:
        report, _, _, nonce = session_b_fixture()
        session = report["session"]
        initial = {
            "frame_sha256": session["initial_frame_sha256"],
            "host_process": session["host_process"],
            "projection": session["initial_projection"],
            "run_nonce": nonce,
            "worker_process": session["worker_process"],
        }
        updated = {
            "action_receipt": session["action_receipt"],
            "frame_sha256": session["update_frame_sha256"],
            "host_process": session["host_process"],
            "projection": session["update_projection"],
            "run_nonce": nonce,
            "worker_process": session["worker_process"],
        }
        self.assertEqual(
            runner.validate_session_b_checkpoint_join(
                initial, updated, report
            ),
            {"status": "PASS"},
        )
        updated["frame_sha256"] = "f" * 64
        with self.assertRaises(runner.RunnerError):
            runner.validate_session_b_checkpoint_join(
                initial, updated, report
            )

    def test_checkpoint_authority_binding_rejects_old_wrong_and_hash_drift(
        self,
    ) -> None:
        report, _, unit, nonce = session_b_fixture()
        session = report["session"]
        initial = {
            "frame_sha256": session["initial_frame_sha256"],
            "run_nonce": nonce,
        }
        updated = {
            "frame_sha256": session["update_frame_sha256"],
            "run_nonce": nonce,
        }
        record = runner.checkpoint_authority_record(
            initial,
            updated,
            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
            run_nonce=nonce,
            unit=unit,
        )
        self.assertEqual(
            runner.validate_checkpoint_authority_record(
                record,
                initial,
                updated,
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                run_nonce=nonce,
                unit=unit,
                terminal_authority=runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
            ),
            record,
        )
        wrong_successor = runner.authority_identity(FIXTURE_EXPOSE_COMMIT)
        wrong_successor["governing_decision"]["git_blob"] = "0" * 40
        wrong_source = runner.authority_identity(FIXTURE_EXPOSE_COMMIT)
        wrong_source["source"]["Expose"]["commit"] = "0" * 40
        for mutation in (
            {**record, "authority": llp0147_authority_fixture()},
            {**record, "authority": llp0148_authority_fixture()},
            {**record, "authority": wrong_successor},
            {**record, "authority": wrong_source},
            {**record, "initial_checkpoint_sha256": "0" * 64},
            {**record, "updated_checkpoint_sha256": "0" * 64},
        ):
            with self.subTest(mutation=mutation):
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_checkpoint_authority_record(
                        mutation,
                        initial,
                        updated,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        run_nonce=nonce,
                        unit=unit,
                        terminal_authority=runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
                    )
                self.assertEqual(
                    raised.exception.code,
                    "CHECKPOINT_AUTHORITY_BINDING_INVALID",
                )

    def test_live_json_lines_ignores_only_trailing_partial_line(self) -> None:
        first = runner.canonical_bytes({"a": 1})
        self.assertEqual(
            runner.parse_live_json_lines(first + b'{"partial":', "fixture"),
            [{"a": 1}],
        )
        with self.assertRaises(runner.RunnerError):
            runner.parse_live_json_lines(
                b'{"a":1}\nnot-json\n', "fixture"
            )

    def test_xdotool_geometry_is_exact_and_positive(self) -> None:
        raw = b"WINDOW=42\nX=10\nY=20\nWIDTH=320\nHEIGHT=240\nSCREEN=0\n"
        self.assertEqual(
            runner.parse_xdotool_geometry(raw, 42)["WIDTH"], 320
        )
        with self.assertRaises(runner.RunnerError):
            runner.parse_xdotool_geometry(
                raw.replace(b"WIDTH=320", b"WIDTH=0"), 42
            )

    def test_window_capture_uses_exact_xid_and_attested_scrot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "window.png"
            executor = mock.Mock()

            def run(argv, **_kwargs):
                output.write_bytes(b"\x89PNG\r\n\x1a\nfixture")
                return mock.Mock(returncode=0, stdout=b"", stderr=b"")

            executor.run.side_effect = run
            value = runner.capture_window_by_id(
                executor,
                scrot=Path("/usr/bin/scrot"),
                scrot_identity={
                    "path": "/usr/bin/scrot",
                    "sha256": "a" * 64,
                },
                window_id=42,
                output=output,
                environment={},
                cwd=root,
            )
        self.assertEqual(
            value["capture_argv"],
            [
                "/usr/bin/scrot",
                "--overwrite",
                "--silent",
                "--window",
                "42",
                str(output),
            ],
        )
        self.assertEqual(value["capture_tool_sha256"], "a" * 64)

    def test_xauthority_proof_exact_schema(self) -> None:
        proof = {
            "correct_authority": {"exit": 0, "stdout_sha256": "a" * 64},
            "format": "expose-developer-xauthority-proof-v1",
            "wrong_authority": {"exit": 1, "stderr_sha256": "b" * 64},
        }
        self.assertEqual(runner.validate_xauthority_proof(proof), proof)
        proof["wrong_authority"]["exit"] = 0
        with self.assertRaises(runner.RunnerError):
            runner.validate_xauthority_proof(proof)

    def test_external_transport_start_close_join(self) -> None:
        start = transport_start_fixture()
        admitted = runner.validate_transport_start(
            start,
            nonce=start["nonce"],
            remote_port=start["remote_port"],
        )
        close = transport_close_fixture(start)
        self.assertEqual(
            runner.validate_transport_close(close, start=admitted), close
        )

    def test_external_transport_tamper_and_missing_close_fail(self) -> None:
        start = transport_start_fixture()
        tampered = json.loads(json.dumps(start))
        tampered["listener"]["process_pid"] += 1
        with self.assertRaises(runner.RunnerError):
            runner.validate_transport_start(
                tampered,
                nonce=start["nonce"],
                remote_port=start["remote_port"],
            )
        with self.assertRaises(runner.RunnerError):
            runner.validate_transport_close(None, start=start)

    def test_execute_run_admits_and_persists_transport_before_ready(self) -> None:
        source = (ROOT / "developer_runner.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        execute = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "execute_run"
        )
        segment = ast.get_source_segment(source, execute)
        assert segment is not None
        admitted = segment.index(
            'transport_start = validate_transport_start('
        )
        persisted = segment.index(
            '"external-transport-start.v1.json", transport_start'
        )
        ready = segment.index("viewer_ready = operator_confirmation(")
        self.assertLess(admitted, persisted)
        self.assertLess(persisted, ready)

    def test_tunnel_invalid_or_eof_close_still_emits_verified_close(
        self,
    ) -> None:
        class FakeProcess:
            pid = 70697

            def __init__(self) -> None:
                self.returncode = None

            def poll(self):
                return self.returncode

            def wait(self, timeout=None):
                self.returncode = 0
                return 0

        listener = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"p70697\nf4\ntIPv4\nPTCP\nTST=LISTEN\n"
                b"n127.0.0.1:25948\n"
            ),
            stderr=b"",
        )
        absent = subprocess.CompletedProcess(
            (), 1, stdout=b"", stderr=b""
        )
        known_hosts = ROOT / "known_hosts.expo-build-1000"
        for command in ("WRONG\n", ""):
            with self.subTest(command=repr(command)):
                with tempfile.TemporaryDirectory() as directory:
                    agent_path = Path(directory).resolve() / "agent.sock"
                    agent = socket.socket(socket.AF_UNIX)
                    agent.bind(str(agent_path))
                    output = io.StringIO()
                    executor = mock.Mock()
                    executor.run.side_effect = [absent, listener, absent]
                    options = mock.Mock(
                        nonce="d" * 64,
                        local_port=25948,
                        remote_port=59042,
                        ssh=Path("/usr/bin/ssh"),
                        lsof=Path("/usr/sbin/lsof"),
                        known_hosts=known_hosts,
                    )
                    identities = [
                        {
                            "path": "/usr/bin/ssh",
                            "sha256": "a" * 64,
                            "size": 1,
                        },
                        {
                            "path": "/usr/sbin/lsof",
                            "sha256": "b" * 64,
                            "size": 1,
                        },
                    ]
                    try:
                        with (
                            mock.patch.object(
                                runner,
                                "admit_controller_executable",
                                side_effect=identities,
                            ),
                            mock.patch.object(
                                runner,
                                "CommandExecutor",
                                return_value=executor,
                            ),
                            mock.patch.object(
                                runner.subprocess,
                                "Popen",
                                return_value=FakeProcess(),
                            ),
                            mock.patch.object(
                                runner.os, "getpgid", return_value=70697
                            ),
                            mock.patch.object(runner.os, "killpg"),
                            mock.patch.dict(
                                runner.os.environ,
                                {"SSH_AUTH_SOCK": str(agent_path)},
                                clear=False,
                            ),
                            mock.patch.object(
                                runner.sys, "stdin", io.StringIO(command)
                            ),
                            mock.patch.object(runner.sys, "stdout", output),
                        ):
                            with self.assertRaises(
                                runner.RunnerError
                            ) as raised:
                                runner.execute_tunnel(options)
                        self.assertEqual(
                            raised.exception.code,
                            "TUNNEL_CLOSE_COMMAND_INVALID",
                        )
                        records = [
                            json.loads(line)
                            for line in output.getvalue().splitlines()
                        ]
                        self.assertEqual(len(records), 2)
                        self.assertEqual(
                            records[1]["format"],
                            "exact-developer-external-transport-close-v1",
                        )
                        runner.validate_transport_close(
                            records[1], start=records[0]
                        )
                    finally:
                        agent.close()

    def test_lsof_error_cannot_masquerade_as_listener_absence(self) -> None:
        no_match = subprocess.CompletedProcess(
            args=("/usr/sbin/lsof",), returncode=1, stdout=b"", stderr=b""
        )
        runner.require_lsof_listener_absent(no_match, phase="fixture")
        invocation_error = subprocess.CompletedProcess(
            args=("/usr/sbin/lsof",),
            returncode=1,
            stdout=b"",
            stderr=b"lsof: bad option\n",
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.require_lsof_listener_absent(
                invocation_error, phase="fixture"
            )
        self.assertEqual(
            raised.exception.code, "TUNNEL_LISTENER_ABSENCE_INVALID"
        )

    def test_macos_lsof_listener_fields_bind_pid_fd_family_and_protocol(
        self,
    ) -> None:
        raw = (
            b"p70697\nf4\ntIPv4\nPTCP\nTST=LISTEN\n"
            b"n127.0.0.1:25948\n"
        )
        self.assertEqual(
            runner.parse_lsof_listener(raw, pid=70697, port=25948),
            {
                "address": "127.0.0.1",
                "family": "IPv4",
                "port": 25948,
                "process_descriptors": ["4"],
                "process_pid": 70697,
                "protocol": "TCP",
            },
        )

    def test_failure_after_transport_start_requires_joined_close(self) -> None:
        start = transport_start_fixture()
        with self.assertRaises(runner.RunnerError) as raised:
            runner.require_failure_transport_closed(start, None)
        self.assertEqual(
            raised.exception.code,
            "EXTERNAL_TRANSPORT_FAILURE_CLOSE_MISSING",
        )
        runner.require_failure_transport_closed(
            start, transport_close_fixture(start)
        )
        runner.require_failure_transport_closed(None, None)

    def test_execute_run_failure_after_start_is_emergency_unfinalized(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence_path = parent / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            status, record = runner.finalize_execute_run_failure(
                evidence=evidence,
                evidence_path=evidence_path,
                error=runner.RunnerError(
                    "FIXTURE_AFTER_START",
                    "external-transport",
                    {"joined_close": True},
                    {"joined_close": False},
                ),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                cleanup_failures=[
                    {"transport_close_required": True}
                ],
            )
            self.assertEqual(status, 4)
            self.assertFalse(record["transaction_finalized"])
            self.assertEqual(
                sorted(item.name for item in evidence_path.iterdir()),
                [
                    "evidence-schema-profile.v2.json",
                    "started.v1.json",
                ],
            )
            self.assertFalse((evidence_path / "receipt.v1.json").exists())
            self.assertFalse((evidence_path / "run-complete").exists())
            self.assertFalse((evidence_path / "SHA256SUMS").exists())

    def test_malformed_start_attempt_withholds_all_finalization(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.require_transport_attempt_resolved(
                pending=True, start=None, close=None
            )
        self.assertEqual(
            raised.exception.code,
            "EXTERNAL_TRANSPORT_ATTEMPT_UNJOINED",
        )
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence_path = parent / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            status, _ = runner.finalize_execute_run_failure(
                evidence=evidence,
                evidence_path=evidence_path,
                error=raised.exception,
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                cleanup_failures=[
                    {"transport_attempt_unjoined": True}
                ],
            )
            self.assertEqual(status, 4)
            self.assertEqual(
                sorted(item.name for item in evidence_path.iterdir()),
                [
                    "evidence-schema-profile.v2.json",
                    "started.v1.json",
                ],
            )
            self.assertFalse((evidence_path / "receipt.v1.json").exists())
            self.assertFalse((evidence_path / "run-complete").exists())
            self.assertFalse((evidence_path / "SHA256SUMS").exists())

    def test_credit_receipt_format_is_rejected(self) -> None:
        value = runner.base_receipt("Reproducible blocker", expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
        value["foreign_format"] = "exact-native-host-credit-receipt-v1"
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_receipt(value, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
        self.assertEqual(raised.exception.code, "CREDIT_LABEL_REJECTED")

    def test_complete_success_receipt_is_admitted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            self.assertEqual(
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), value
            )

    def test_success_receipt_requires_each_apt_transaction_phase_artifact(
        self,
    ) -> None:
        required = (
            "presenter-stage.v2.json",
            "presenter-stage-preinstall.v2.json",
            "presenter-stage-postinstall.v2.json",
            "presenter-apt-cache.v1.json",
            "presenter-apt-cache-preinstall.v1.json",
            "presenter-apt-cache-poststate.v1.json",
            "apt-policy.v2.json",
            "apt-policy-preinstall.v2.json",
            "apt-policy-poststate.v2.json",
        )
        for missing in required:
            with (
                self.subTest(missing=missing),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                (root / missing).unlink()
                with self.assertRaises(runner.RunnerError):
                    runner.validate_receipt(
                        receipt,
                        artifact_root=root,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )

    def test_success_receipt_rejects_stage_or_cache_identity_drift(
        self,
    ) -> None:
        artifacts = (
            "presenter-stage.v2.json",
            "presenter-stage-preinstall.v2.json",
            "presenter-stage-postinstall.v2.json",
            "presenter-apt-cache.v1.json",
            "presenter-apt-cache-preinstall.v1.json",
            "presenter-apt-cache-poststate.v1.json",
        )
        for name in artifacts:
            for field, value in (("inode", 99_999), ("mode", 0o640)):
                with (
                    self.subTest(name=name, field=field),
                    tempfile.TemporaryDirectory() as directory,
                ):
                    root = Path(directory)
                    receipt = success_receipt()
                    write_success_receipt_artifacts(root, receipt)
                    artifact = json.loads((root / name).read_text())
                    artifact["records"][0][field] = value
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                    with self.assertRaises(runner.RunnerError):
                        runner.validate_receipt(
                            receipt,
                            artifact_root=root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        )

    def test_success_receipt_rejects_apt_policy_environment_or_lock_drift(
        self,
    ) -> None:
        for mutation in (
            "bootstrap-hash",
            "policy-inode",
            "apt-config",
            "environment-hash",
            "final-lock-mode",
        ):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                if mutation == "bootstrap-hash":
                    name = "apt-policy.v2.json"
                    artifact = json.loads((root / name).read_text())
                    artifact["paths"]["bootstrap"]["sha256"] = "0" * 64
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                elif mutation == "policy-inode":
                    name = "apt-policy-preinstall.v2.json"
                    artifact = json.loads((root / name).read_text())
                    artifact["paths"]["config"]["inode"] += 1
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                elif mutation == "apt-config":
                    name = "presenter-environment.v2.json"
                    artifact = json.loads((root / name).read_text())
                    artifact["apt_environment"]["APT_CONFIG"] = (
                        "/run/ambient/apt.conf"
                    )
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                elif mutation == "environment-hash":
                    for name in (
                        "apt-install.raw.v2.json",
                        "apt-install.v2.json",
                    ):
                        artifact = json.loads((root / name).read_text())
                        artifact["boundary"][
                            "environment_sha256"
                        ] = "0" * 64
                        (root / name).write_bytes(
                            runner.canonical_bytes(artifact)
                        )
                else:
                    name = "presenter-apt-cache-poststate.v1.json"
                    artifact = json.loads((root / name).read_text())
                    lock = next(
                        item
                        for item in artifact["auxiliary_records"]
                        if item["name"] == "lock"
                    )
                    lock["mode"] = 0o600
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                with self.assertRaises(runner.RunnerError):
                    runner.validate_receipt(
                        receipt,
                        artifact_root=root,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )

    def test_success_receipt_joins_ubuntu_apt_terminal_log_identity(
        self,
    ) -> None:
        for gid, admitted in ((4, True), (0, False)):
            with (
                self.subTest(gid=gid),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                path = root / "apt-policy-poststate.v2.json"
                artifact = json.loads(path.read_text())
                log_root = artifact["paths"]["log"]["path"]
                artifact["paths"]["log"]["entries"] = ["term.log"]
                artifact["logs"] = [
                    {
                        "device": 51,
                        "gid": gid,
                        "inode": 40_000,
                        "mode": 0o640,
                        "name": "term.log",
                        "nlink": 1,
                        "path": f"{log_root}/term.log",
                        "sha256": runner.sha256_bytes(b""),
                        "size": 0,
                        "uid": 0,
                    }
                ]
                path.write_bytes(runner.canonical_bytes(artifact))
                if admitted:
                    self.assertEqual(
                        runner.validate_receipt(
                            receipt,
                            artifact_root=root,
                            expected_expose_commit=
                                FIXTURE_EXPOSE_COMMIT,
                        ),
                        receipt,
                    )
                else:
                    with self.assertRaises(runner.RunnerError):
                        runner.validate_receipt(
                            receipt,
                            artifact_root=root,
                            expected_expose_commit=
                                FIXTURE_EXPOSE_COMMIT,
                        )

    def test_success_receipt_rejects_incomplete_private_cache_apt_argv(
        self,
    ) -> None:
        for mutation in (
            "missing-no-download",
            "missing-private-cache",
            "missing-staged-argument",
        ):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                for name in (
                    "apt-install.raw.v2.json",
                    "apt-install.v2.json",
                ):
                    artifact = json.loads((root / name).read_text())
                    argv = artifact["argv"]
                    if mutation == "missing-no-download":
                        argv.remove("--no-download")
                    elif mutation == "missing-private-cache":
                        index = next(
                            index
                            for index, item in enumerate(argv)
                            if item.startswith(
                                "Dir::Cache::archives="
                            )
                        )
                        del argv[index - 1:index + 1]
                    else:
                        self.assertTrue(argv[-1].endswith(".deb"))
                        argv.pop()
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                with self.assertRaises(runner.RunnerError):
                    runner.validate_receipt(
                        receipt,
                        artifact_root=root,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )

    def test_success_receipt_rejects_duplicate_or_noncanonical_deb_identity(
        self,
    ) -> None:
        for mutation in ("duplicate-package", "noncanonical-filename"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                name = "presenter-control.v2.json"
                control = json.loads((root / name).read_text())
                identities_value = control["report"]["identities"]
                if mutation == "duplicate-package":
                    identities_value[1]["package"] = (
                        identities_value[0]["package"]
                    )
                else:
                    identity = next(
                        item
                        for item in identities_value
                        if "%3a" in item["filename"]
                    )
                    identity["filename"] = identity["filename"].replace(
                        "%3a", "%3A", 1
                    )
                (root / name).write_bytes(
                    runner.canonical_bytes(control)
                )
                with self.assertRaises(runner.RunnerError):
                    runner.validate_receipt(
                        receipt,
                        artifact_root=root,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )

    def test_llp0150_self_check_evidence_preserves_v1_shapes(self) -> None:
        # @ref LLP 0150#evidence-and-outcomes — the stricter joins consume the
        # existing report, process, and re-attestation formats. LLP 0151 adds
        # an explicit non-credit native-input disposition to the v1 receipt
        # without inventing a v2 evidence format.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt = success_receipt()
            write_success_receipt_artifacts(root, receipt)
            self.assertEqual(receipt["format"], runner.FORMAT_RECEIPT)
            self.assertEqual(
                set(receipt),
                {
                    "artifacts",
                    "authority",
                    "binary",
                    "complete_exec_set_observed",
                    "complete_read_set_observed",
                    "evidence_class",
                    "external_transport",
                    "format",
                    "input_inventory",
                    "llp_0143_credited_admission",
                    "native_input_disposition",
                    "observation_name",
                    "operator_attestation",
                    "offline_boundary",
                    "pinned_real_producer_host_credit",
                    "presenter",
                    "retroactive_credit_permitted",
                    "session_a",
                    "session_b",
                    "teardown",
                    "outcome",
                    "x11",
                },
            )
            report = json.loads(
                (root / "self-checks-report.v1.json").read_text()
            )
            self.assertEqual(report["format"], runner.SELF_CHECK_FORMAT)
            self.assertEqual(
                set(report),
                {
                    "checks",
                    "complete_exec_set_observed",
                    "complete_read_set_observed",
                    "evidence_class",
                    "format",
                    "human_readability_observed",
                    "llp_0143_credited_admission",
                    "pinned_real_producer_host_credit",
                    "retroactive_credit_permitted",
                    "status",
                },
            )
            process = json.loads(
                (root / "self-checks-process.v2.json").read_text()
            )
            self.assertEqual(
                set(process),
                {
                    "argv",
                    "boundary",
                    "returncode",
                    "stderr",
                    "stderr_sha256",
                    "stdout",
                    "stdout_sha256",
                    "unit",
                    "unit_properties",
                },
            )
            self.assertEqual(
                set(
                    json.loads(
                        (
                            root / "reattest-after-self-checks.v1.json"
                        ).read_text()
                    )
                ),
                set(runner.IMMUTABLE_UNION_KEYS) | {"reattested_at"},
            )

    def test_success_receipt_requires_every_self_check_join_artifact(
        self,
    ) -> None:
        for missing in (
            "self-checks-report.v1.json",
            "self-checks-process.v2.json",
            "reattest-after-self-checks.v1.json",
        ):
            with (
                self.subTest(missing=missing),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                (root / missing).unlink()
                with self.assertRaises(runner.RunnerError):
                    runner.validate_receipt(receipt, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)

    def test_success_receipt_rejects_self_check_report_mutation(self) -> None:
        for mutation in ("check-order", "status", "noncredit"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                path = root / "self-checks-report.v1.json"
                report = json.loads(path.read_text())
                if mutation == "check-order":
                    report["checks"][-2:] = reversed(report["checks"][-2:])
                elif mutation == "status":
                    report["status"] = "failed"
                else:
                    report["pinned_real_producer_host_credit"] = True
                path.write_bytes(runner.canonical_bytes(report))
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(receipt, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertIn(
                    raised.exception.code,
                    {
                        "SELF_CHECK_REPORT_INVALID",
                        "SUCCESS_SELF_CHECK_ARTIFACT_INVALID",
                    },
                )

    def test_success_receipt_rejects_self_check_process_join_mutation(
        self,
    ) -> None:
        for mutation in (
            "argv",
            "returncode",
            "stdout-hash",
            "stdout-bytes",
            "unit",
        ):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                path = root / "self-checks-process.v2.json"
                process = json.loads(path.read_text())
                if mutation == "argv":
                    process["argv"][-1] = "--automated"
                elif mutation == "returncode":
                    process["returncode"] = 1
                elif mutation == "stdout-hash":
                    process["stdout_sha256"] = "0" * 64
                elif mutation == "stdout-bytes":
                    raw = process["stdout"].encode() + b"\n"
                    process["stdout"] = raw.decode()
                    process["stdout_sha256"] = runner.sha256_bytes(raw)
                else:
                    process["unit"] = "expose-llp0151-r4-wrong-self-checks"
                path.write_bytes(runner.canonical_bytes(process))
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(receipt, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertIn(
                    raised.exception.code,
                    {
                        "JSON_NONCANONICAL",
                        "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
                        "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID",
                        "SUCCESS_SELF_CHECK_ARTIFACT_INVALID",
                    },
                )

    def test_success_receipt_rejects_self_check_unit_teardown_mutation(
        self,
    ) -> None:
        for mutation in ("status", "active", "member"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                path = root / "self-checks-process.v2.json"
                process = json.loads(path.read_text())
                teardown = process["unit_properties"]["teardown"]
                if mutation == "status":
                    teardown["status"] = "FAIL"
                elif mutation == "active":
                    teardown["properties"]["ActiveState"] = "active"
                else:
                    teardown["properties"]["CGroupMembers"] = {".": [7003]}
                path.write_bytes(runner.canonical_bytes(process))
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(receipt, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertIn(
                    raised.exception.code,
                    {
                        "OFFLINE_UNIT_TEARDOWN_EVIDENCE_INVALID",
                        "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
                        "SUCCESS_SELF_CHECK_ARTIFACT_INVALID",
                    },
                )

    def test_success_receipt_rejects_post_self_check_authority_drift(
        self,
    ) -> None:
        wrong_successor = runner.authority_identity(FIXTURE_EXPOSE_COMMIT)
        wrong_successor["governing_decision"]["git_blob"] = "0" * 40
        for authority in (
            llp0149_authority_fixture(),
            wrong_successor,
        ):
            with (
                self.subTest(authority=authority),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                receipt = success_receipt()
                write_success_receipt_artifacts(root, receipt)
                (
                    root / "reattest-after-self-checks.v1.json"
                ).write_bytes(
                    runner.canonical_bytes({"authority": authority})
                )
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(receipt, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code,
                    "SUCCESS_SELF_CHECK_ARTIFACT_INVALID",
                )

    def test_success_evidence_joins_preflight_and_post_self_check_reattest(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            receipt = success_receipt()
            evidence = create_evidence(
                root, success_started_record()
            )
            write_success_receipt_artifacts(root, receipt)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )

    def test_success_evidence_rejects_preflight_reattest_disagreement(
        self,
    ) -> None:
        for mutation in ("exact", "implementation", "lock", "pin"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                receipt = success_receipt()
                evidence = create_evidence(
                    root, success_started_record()
                )
                write_success_receipt_artifacts(root, receipt)
                evidence.finalize(receipt)
                started_path = root / "started.v1.json"
                started = json.loads(started_path.read_text())
                if mutation == "exact":
                    started["preflight"]["Exact"]["commit"] = "0" * 40
                elif mutation == "implementation":
                    started["preflight"]["implementation_sources"][
                        "developer_runner"
                    ]["git_blob"] = "0" * 40
                elif mutation == "lock":
                    started["preflight"]["integration_lock"][
                        "sha256"
                    ] = "0" * 64
                else:
                    target = next(
                        iter(
                            started["preflight"][
                                "ordering_proof_sources"
                            ]
                        )
                    )
                    started["preflight"]["ordering_proof_sources"][
                        target
                    ]["sha256"] = "0" * 64
                started_path.write_bytes(runner.canonical_bytes(started))
                rewrite_evidence_sums(root)
                with self.assertRaises(runner.RunnerError) as raised:
                    validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code,
                    (
                        "EVIDENCE_AUTHORITY_JOIN_INVALID"
                        if mutation == "implementation"
                        else "IMMUTABLE_UNION_SCHEMA_INVALID"
                    ),
                )

    def test_success_evidence_exact_joins_source_on_preflight_and_reattest(
        self,
    ) -> None:
        for mutation in ("preflight-source", "reattest-source"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                receipt = success_receipt()
                evidence = create_evidence(
                    root, success_started_record()
                )
                write_success_receipt_artifacts(root, receipt)
                evidence.finalize(receipt)
                if mutation == "preflight-source":
                    path = root / "started.v1.json"
                    value = json.loads(path.read_text())
                    value["preflight"]["Expose"]["commit"] = "0" * 40
                    path.write_bytes(runner.canonical_bytes(value))
                    expected_code = "EVIDENCE_AUTHORITY_JOIN_INVALID"
                else:
                    path = root / "reattest-after-build.v1.json"
                    value = json.loads(path.read_text())
                    value["Expose"]["commit"] = "0" * 40
                    path.write_bytes(runner.canonical_bytes(value))
                    expected_code = "IMMUTABLE_UNION_SCHEMA_INVALID"
                rewrite_evidence_sums(root)
                with self.assertRaises(runner.RunnerError) as raised:
                    validate_evidence(
                        root,
                        expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                    )
                self.assertEqual(raised.exception.code, expected_code)

    def test_success_evidence_rejects_coherent_implementation_forgery(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            receipt = success_receipt()
            evidence = create_evidence(root, success_started_record())
            write_success_receipt_artifacts(root, receipt)
            evidence.finalize(receipt)
            forged = {
                name: {
                    "git_blob": str(index) * 40,
                    "path": f"forged/{name}.py",
                    "sha256": str(index) * 64,
                    "size": index,
                }
                for index, name in enumerate(
                    sorted(FIXTURE_IMPLEMENTATION_SOURCES), start=1
                )
            }
            started_path = root / "started.v1.json"
            started = json.loads(started_path.read_text())
            started["preflight"]["implementation_sources"] = forged
            started_path.write_bytes(runner.canonical_bytes(started))
            for name in runner.SUCCESS_REATTESTATION_ARTIFACTS:
                path = root / name
                value = json.loads(path.read_text())
                value["implementation_sources"] = forged
                path.write_bytes(runner.canonical_bytes(value))
            rewrite_evidence_sums(root)
            with self.assertRaises(runner.RunnerError) as raised:
                validate_evidence(root)
            self.assertEqual(
                raised.exception.code, "EVIDENCE_AUTHORITY_JOIN_INVALID"
            )

    def test_blocker_evidence_rejects_forged_implementation_sources(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"admitted": True},
                    {"admitted": False},
                )
            )
            evidence = create_evidence(root)
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            started_path = root / "started.v1.json"
            started = json.loads(started_path.read_text())
            started["preflight"]["implementation_sources"] = {
                "forged_runner": {
                    "git_blob": "0" * 40,
                    "path": "forged/runner.py",
                    "sha256": "0" * 64,
                    "size": 1,
                }
            }
            started_path.write_bytes(runner.canonical_bytes(started))
            rewrite_evidence_sums(root)
            with self.assertRaises(runner.RunnerError) as raised:
                validate_evidence(root)
            self.assertEqual(
                raised.exception.code, "EVIDENCE_AUTHORITY_JOIN_INVALID"
            )

    def test_success_evidence_rejects_coherent_immutable_union_deletion(
        self,
    ) -> None:
        for key in runner.IMMUTABLE_UNION_KEYS:
            with (
                self.subTest(key=key),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                receipt = success_receipt()
                evidence = create_evidence(root, success_started_record())
                write_success_receipt_artifacts(root, receipt)
                evidence.finalize(receipt)
                started_path = root / "started.v1.json"
                started = json.loads(started_path.read_text())
                del started["preflight"][key]
                started_path.write_bytes(runner.canonical_bytes(started))
                for name in runner.SUCCESS_REATTESTATION_ARTIFACTS:
                    path = root / name
                    value = json.loads(path.read_text())
                    del value[key]
                    path.write_bytes(runner.canonical_bytes(value))
                rewrite_evidence_sums(root)
                with self.assertRaises(runner.RunnerError):
                    validate_evidence(root)

    def test_success_evidence_rejects_coherent_immutable_union_drift(
        self,
    ) -> None:
        def drift(key: str, original: object) -> object:
            value = json.loads(json.dumps(original))
            if key == "Exact":
                value["commit"] = "0" * 40
            elif key == "Expose":
                value["tree"] = "0" * 40
            elif key == "authority":
                value = runner.authority_identity("0" * 40)
            elif key == "build_input_locators":
                value["exact_root"] = "/forged/exact"
            elif key == "build_toolchain":
                name = sorted(value["identities"])[0]
                value["identities"][name]["resolved_path"] = (
                    "/forged/tool"
                )
                value["identities"][name]["size"] = 1
            elif key == "cargo_closure":
                value["path"] = (
                    "/forged/cargo/sha256/"
                    f"{runner.CARGO_CLOSURE_SHA256}"
                )
            elif key == "implementation_sources":
                value = {
                    "forged": {
                        "git_blob": "0" * 40,
                        "path": "forged/runner.py",
                        "sha256": "0" * 64,
                        "size": 1,
                    }
                }
            elif key == "integration_lock":
                value["sha256"] = "0" * 64
            elif key == "native":
                value["closure"]["sha256"] = "0" * 64
            elif key == "ordering_proof_sources":
                path = sorted(value)[0]
                value[path]["sha256"] = "0" * 64
            elif key == "presenter_entries":
                value = runner.PRESENTER_ENTRY_COUNT - 1
            elif key == "target_selection":
                value["identity_sha256"] = "0" * 64
            else:
                self.fail(f"unhandled immutable key: {key}")
            return value

        for key in runner.IMMUTABLE_UNION_KEYS:
            with (
                self.subTest(key=key),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                receipt = success_receipt()
                evidence = create_evidence(root, success_started_record())
                write_success_receipt_artifacts(root, receipt)
                evidence.finalize(receipt)
                started_path = root / "started.v1.json"
                started = json.loads(started_path.read_text())
                forged = drift(key, started["preflight"][key])
                started["preflight"][key] = forged
                started_path.write_bytes(runner.canonical_bytes(started))
                for name in runner.SUCCESS_REATTESTATION_ARTIFACTS:
                    path = root / name
                    value = json.loads(path.read_text())
                    value[key] = forged
                    path.write_bytes(runner.canonical_bytes(value))
                rewrite_evidence_sums(root)
                with self.assertRaises(runner.RunnerError):
                    validate_evidence(root)

    def test_success_receipt_missing_worker_teardown_is_fatal(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            value["teardown"]["surviving_processes"] = [
                item
                for item in value["teardown"]["surviving_processes"]
                if not (
                    item["session"] == "session-b"
                    and item["role"] == "worker"
                )
            ]
            write_success_receipt_artifacts(root, value)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_SESSION_PROCESS_TEARDOWN_INVALID",
            )

    def test_success_receipt_rejects_invalid_pid_reuse_start_ticks(
        self,
    ) -> None:
        for value_factory in (
            lambda recorded: recorded,
            lambda _recorded: "not-an-integer",
        ):
            with self.subTest(value_factory=value_factory):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    value = success_receipt()
                    record = value["teardown"][
                        "surviving_processes"
                    ][0]
                    record["pid_reused_with_start_ticks"] = (
                        value_factory(
                            record["recorded_start_ticks"]
                        )
                    )
                    write_success_receipt_artifacts(root, value)
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        runner.validate_receipt(
                            value,
                            artifact_root=root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        )
                    self.assertEqual(
                        raised.exception.code,
                        "SUCCESS_SESSION_PROCESS_TEARDOWN_INVALID",
                    )

    def test_success_receipt_active_presenter_main_pid_is_fatal(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            xvnc_unit = value["x11"]["xvnc"]["unit"]
            for collection in (
                value["teardown"]["units"],
                value["teardown"]["surviving_units"],
            ):
                proof = next(
                    item
                    for item in collection
                    if item["unit"] == xvnc_unit
                )
                proof["fields"]["ActiveState"] = "active"
                proof["fields"]["MainPID"] = "777"
            write_success_receipt_artifacts(root, value)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
            )

    def test_success_receipt_joins_active_and_released_cgroup_identity(
        self,
    ) -> None:
        mutations = (
            ("boundary", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("systemd", "OFFLINE_BOUNDARY_PROPERTY_MISMATCH"),
        )
        for mutation, expected_code in mutations:
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                value = success_receipt()
                write_success_receipt_artifacts(root, value)
                process_path = root / "session-b-process.v2.json"
                process = json.loads(process_path.read_text(encoding="utf-8"))
                if mutation == "boundary":
                    process["boundary"]["cgroup_path"] = (
                        "/system.slice/unrelated.service"
                    )
                    value["offline_boundary"]["session_b"] = (
                        runner.boundary_receipt_v1_projection(
                            process["boundary"]
                        )
                    )
                else:
                    process["unit_properties"]["ControlGroup"] = (
                        "/system.slice/unrelated.service"
                    )
                process_path.write_bytes(runner.canonical_bytes(process))
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code,
                    expected_code,
                )

    def test_success_receipt_requires_full_runtime_offline_boundary(
        self,
    ) -> None:
        cases = (
            ("missing-property", "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID"),
            ("missing-address-family", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("pid-mismatch", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("python-hash-mismatch", "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID"),
            ("namespace-not-private", "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID"),
            ("boolean-errno", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("missing-mode-type", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("string-mode-type", "OFFLINE_HANDSHAKE_MISMATCH"),
            ("extra-nested-field", "OFFLINE_HANDSHAKE_MISMATCH"),
        )
        for session_name, artifact_name in (
            ("session_a", "session-a-process.v2.json"),
            ("session_b", "session-b-process.v2.json"),
        ):
            for mutation, expected_code in cases:
                with (
                    self.subTest(
                        session=session_name, mutation=mutation
                    ),
                    tempfile.TemporaryDirectory() as directory,
                ):
                    root = Path(directory)
                    value = success_receipt()
                    write_success_receipt_artifacts(root, value)
                    artifact = root / artifact_name
                    process = json.loads(
                        artifact.read_text(encoding="utf-8")
                    )
                    boundary_changed = False
                    if mutation == "missing-property":
                        del process["unit_properties"]["PrivateNetwork"]
                    elif mutation == "missing-address-family":
                        del process["boundary"]["address_families"][
                            "AF_NETLINK"
                        ]
                        boundary_changed = True
                    elif mutation == "pid-mismatch":
                        process["boundary"]["pid"] += 1
                        boundary_changed = True
                    elif mutation == "python-hash-mismatch":
                        process["unit_properties"][
                            "boundary_python_identity"
                        ]["sha256"] = "0" * 64
                    elif mutation == "namespace-not-private":
                        process["unit_properties"][
                            "host_network_namespace"
                        ] = process["boundary"]["network_namespace"]
                    elif mutation == "boolean-errno":
                        process["boundary"]["address_families"][
                            "AF_INET"
                        ]["errno"] = True
                        boundary_changed = True
                    elif mutation == "missing-mode-type":
                        del process["boundary"]["stdio"]["0"][
                            "mode_type"
                        ]
                        del process["unit_properties"][
                            "parent_descriptor_readback"
                        ]["0"]["mode_type"]
                        boundary_changed = True
                    elif mutation == "string-mode-type":
                        process["boundary"]["stdio"]["0"][
                            "mode_type"
                        ] = "forged"
                        process["unit_properties"][
                            "parent_descriptor_readback"
                        ]["0"]["mode_type"] = "forged"
                        boundary_changed = True
                    else:
                        process["boundary"]["address_families"][
                            "AF_INET"
                        ]["extra"] = "forged"
                        boundary_changed = True
                    if boundary_changed:
                        value["offline_boundary"][session_name] = (
                            runner.boundary_receipt_v1_projection(
                                process["boundary"]
                            )
                        )
                    artifact.write_bytes(runner.canonical_bytes(process))
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        runner.validate_receipt(
                            value,
                            artifact_root=root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        )
                    self.assertEqual(
                        raised.exception.code, expected_code
                    )

    def test_success_receipt_shallow_session_b_unit_is_fatal(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            unit = value["session_b"]["report"]["session"][
                "host_process"
            ]["transient_unit"]
            wrapper = next(
                item
                for item in value["teardown"]["surviving_units"]
                if item["unit"] == unit
            )
            wrapper["teardown"] = {"status": "PASS"}
            write_success_receipt_artifacts(root, value)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_OFFLINE_UNIT_TEARDOWN_JOIN_INVALID",
            )

    def test_success_receipt_missing_cleanup_artifacts_are_fatal(
        self,
    ) -> None:
        for missing in (
            "mutable-root-cleanup.v1.json",
            "root-control-cleanup.v1.json",
        ):
            with self.subTest(missing=missing):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    value = success_receipt()
                    write_success_receipt_artifacts(root, value)
                    (root / missing).unlink()
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        runner.validate_receipt(
                            value,
                            artifact_root=root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        )
                    self.assertEqual(
                        raised.exception.code, "INPUT_READ_FAILED"
                    )

    def test_success_receipt_cleanup_identity_tamper_is_fatal(
        self,
    ) -> None:
        fixtures = (
            (
                "mutable-root-cleanup.v1.json",
                "SUCCESS_MUTABLE_ROOT_CLEANUP_JOIN_INVALID",
            ),
            (
                "root-control-cleanup.v1.json",
                "SUCCESS_ROOT_CONTROL_CLEANUP_JOIN_INVALID",
            ),
        )
        for name, expected_code in fixtures:
            with self.subTest(name=name):
                with tempfile.TemporaryDirectory() as directory:
                    root = Path(directory)
                    value = success_receipt()
                    write_success_receipt_artifacts(root, value)
                    artifact = json.loads((root / name).read_text())
                    if name.startswith("mutable"):
                        artifact["roots"][0]["identity"]["inode"] += 1
                    else:
                        artifact["identity"]["inode"] += 1
                    (root / name).write_bytes(
                        runner.canonical_bytes(artifact)
                    )
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        runner.validate_receipt(
                            value,
                            artifact_root=root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        )
                    self.assertEqual(
                        raised.exception.code, expected_code
                    )

    def test_success_receipt_missing_target_cleanup_is_fatal(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            workspace_path = root / "workspace.v1.json"
            workspace = json.loads(workspace_path.read_text())
            workspace["identities"] = [
                identity
                for identity in workspace["identities"]
                if identity["path"] != workspace["paths"]["target"]
            ]
            workspace_path.write_bytes(
                runner.canonical_bytes(workspace)
            )
            cleanup_path = root / "mutable-root-cleanup.v1.json"
            cleanup = json.loads(cleanup_path.read_text())
            cleanup["roots"] = [
                item
                for item in cleanup["roots"]
                if item["identity"]["path"]
                != workspace["paths"]["target"]
            ]
            cleanup_path.write_bytes(runner.canonical_bytes(cleanup))
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_MUTABLE_ROOT_CLEANUP_JOIN_INVALID",
            )

    def test_success_receipt_forged_root_control_identity_is_fatal(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            namespace_path = root / "root-control-namespace.v1.json"
            namespace = json.loads(namespace_path.read_text())
            namespace.update(
                {
                    "mode": 0o777,
                    "path": "/tmp/expose-llp0151-r4-0123456789abcdef",
                    "uid": 1000,
                }
            )
            namespace_path.write_bytes(
                runner.canonical_bytes(namespace)
            )
            cleanup_path = root / "root-control-cleanup.v1.json"
            cleanup = json.loads(cleanup_path.read_text())
            cleanup["identity"] = namespace
            cleanup["path"] = namespace["path"]
            cleanup_path.write_bytes(runner.canonical_bytes(cleanup))
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "TRANSACTION_ROOT_IDENTITY_INVALID",
            )

    def test_success_receipt_requires_exact_presenter_unit_set(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            xfce_unit = value["x11"]["xfce"]["unit"]
            value["teardown"]["units"] = [
                item
                for item in value["teardown"]["units"]
                if item["unit"] != xfce_unit
            ]
            value["teardown"]["surviving_units"] = [
                item
                for item in value["teardown"]["surviving_units"]
                if item["unit"] != xfce_unit
            ]
            write_success_receipt_artifacts(root, value)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_TEARDOWN_UNIT_SET_INVALID",
            )

    def test_success_receipt_transport_shape_tamper_is_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            value["external_transport"]["start"]["listener"][
                "process_pid"
            ] += 1
            with self.assertRaises(runner.RunnerError):
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)

    def test_success_receipt_missing_transport_artifact_is_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            (root / "external-transport-start.v1.json").write_bytes(
                runner.canonical_bytes(value["external_transport"]["start"])
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(raised.exception.code, "INPUT_READ_FAILED")

    def test_success_receipt_transport_artifact_tamper_is_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            start = json.loads(
                json.dumps(value["external_transport"]["start"])
            )
            start["local_port"] += 1
            (root / "external-transport-start.v1.json").write_bytes(
                runner.canonical_bytes(start)
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_TRANSPORT_ARTIFACT_INVALID",
            )

    def test_success_receipt_rejects_valid_transport_nonce_swap(self) -> None:
        value = success_receipt()
        value["external_transport"]["start"]["nonce"] = "e" * 64
        value["external_transport"]["close"]["nonce"] = "e" * 64
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_receipt(
                value,
                artifact_root=Path("/unused"),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
            )
        self.assertEqual(
            raised.exception.code,
            "SUCCESS_TRANSPORT_SESSION_JOIN_INVALID",
        )

    def test_success_receipt_rejects_valid_transport_port_swap(self) -> None:
        value = success_receipt()
        start = value["external_transport"]["start"]
        start["remote_port"] = 59043
        start["sanitized_argv"] = [
            (
                "127.0.0.1:15999:127.0.0.1:59043"
                if item == "127.0.0.1:15999:127.0.0.1:59042"
                else item
            )
            for item in start["sanitized_argv"]
        ]
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_receipt(
                value,
                artifact_root=Path("/unused"),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
            )
        self.assertEqual(
            raised.exception.code,
            "SUCCESS_TRANSPORT_SESSION_JOIN_INVALID",
        )

    def test_success_receipt_rejects_internally_consistent_shallow_session_a(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            fabricated = {"session": {}, "status": "passed"}
            value["session_a"]["report"] = fabricated
            value["session_a"]["report_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(fabricated)
            )
            (root / "session-a-report.v1.json").write_bytes(
                runner.canonical_bytes(fabricated)
            )
            process = json.loads(
                (root / "session-a-process.v2.json").read_text()
            )
            process["stdout"] = runner.canonical_bytes(fabricated).decode()
            process["stdout_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(fabricated)
            )
            (root / "session-a-process.v2.json").write_bytes(
                runner.canonical_bytes(process)
            )
            with self.assertRaises(runner.RunnerError):
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)

    def test_success_receipt_rejects_internally_consistent_shallow_session_b(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            fabricated = {
                "session": {"run_nonce": "d" * 64},
                "status": "passed",
            }
            value["session_b"]["report"] = fabricated
            value["session_b"]["report_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(fabricated)
            )
            (root / "session-b-terminal.v1.json").write_bytes(
                runner.canonical_bytes(fabricated)
            )
            with self.assertRaises(runner.RunnerError):
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)

    def test_success_receipt_rejects_fabricated_xvnc_identity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            forged_sha = "9" * 64
            value["x11"]["xvnc"]["process"][
                "executable_sha256"
            ] = forged_sha
            tools = json.loads(
                (root / "presenter-tool-identities.v1.json").read_text()
            )
            tools["xvnc"]["sha256"] = forged_sha
            (root / "presenter-tool-identities.v1.json").write_bytes(
                runner.canonical_bytes(tools)
            )
            reattest = {
                "identities": tools,
                "status": "PASS",
            }
            (root / "presenter-tool-reattest.v1.json").write_bytes(
                runner.canonical_bytes(reattest)
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_PRESENTER_ARTIFACT_JOIN_INVALID",
            )

    def test_success_receipt_rejects_fabricated_xfce_start(self) -> None:
        for mutation in ("status", "main-pid", "argv"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                value = success_receipt()
                write_success_receipt_artifacts(root, value)
                xfce = value["x11"]["xfce"]
                if mutation == "status":
                    xfce["status"] = "fabricated"
                elif mutation == "main-pid":
                    xfce["main_pid"] = False
                else:
                    xfce["argv"] = ["/tmp/not-startxfce4"]
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code,
                    "SUCCESS_PRESENTER_ARTIFACT_JOIN_INVALID",
                )

    def test_success_receipt_rejects_fabricated_xfce_process(self) -> None:
        for mutation in ("pid", "cgroup", "executable-hash"):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory)
                value = success_receipt()
                write_success_receipt_artifacts(root, value)
                process = value["x11"]["xfce"]["process"]
                if mutation == "pid":
                    process["pid"] += 1
                elif mutation == "cgroup":
                    process["cgroup_path"] = (
                        "/system.slice/unrelated.service"
                    )
                else:
                    process["executable_sha256"] = "0" * 64
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code,
                    "SUCCESS_PRESENTER_ARTIFACT_JOIN_INVALID",
                )

    def test_success_receipt_rejects_fabricated_checkpoint_terminal_pair(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            write_success_receipt_artifacts(root, value)
            forged_frame = "8" * 64
            report = value["session_b"]["report"]
            report["session"]["initial_frame_sha256"] = forged_frame
            value["session_b"]["report_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(report)
            )
            (root / "session-b-terminal.v1.json").write_bytes(
                runner.canonical_bytes(report)
            )
            initial = json.loads(
                (
                    root / "session-b-initial-checkpoint.v1.json"
                ).read_text()
            )
            initial["frame_sha256"] = forged_frame
            (
                root / "session-b-initial-checkpoint.v1.json"
            ).write_bytes(runner.canonical_bytes(initial))
            process = json.loads(
                (root / "session-b-process.v2.json").read_text()
            )
            updated = json.loads(
                (
                    root / "session-b-updated-checkpoint.v1.json"
                ).read_text()
            )
            fabricated_stdout = (
                runner.canonical_bytes(initial)
                + runner.canonical_bytes(updated)
                + runner.canonical_bytes(report)
            )
            process["stdout"] = fabricated_stdout.decode()
            process["stdout_sha256"] = runner.sha256_bytes(
                fabricated_stdout
            )
            (root / "session-b-process.v2.json").write_bytes(
                runner.canonical_bytes(process)
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "CHECKPOINT_AUTHORITY_BINDING_INVALID",
            )

    def test_success_receipt_rejects_nonempty_presenter_cgroup(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            value = success_receipt()
            xvnc_unit = value["x11"]["xvnc"]["unit"]
            xvnc_teardown = next(
                item
                for item in value["teardown"]["units"]
                if item["unit"] == xvnc_unit
            )
            xvnc_survivor = next(
                item
                for item in value["teardown"]["surviving_units"]
                if item["unit"] == xvnc_unit
            )
            xvnc_teardown["cgroup_members"] = {
                "/fixture/cgroup": [777]
            }
            xvnc_survivor["cgroup_members"] = {
                "/fixture/cgroup": [777]
            }
            write_success_receipt_artifacts(root, value)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_receipt(value, artifact_root=root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(
                raised.exception.code,
                "SUCCESS_PRESENTER_UNIT_TEARDOWN_INVALID",
            )

    def test_empty_success_receipt_is_fatal(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_receipt(
                runner.base_receipt(
                    "Developer pixel round trip",
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                ),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
            )
        self.assertEqual(
            raised.exception.code, "SUCCESS_RECEIPT_INCOMPLETE"
        )

    def test_true_credit_field_is_rejected(self) -> None:
        value = runner.base_receipt("Reproducible blocker", expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
        value["llp_0143_credited_admission"] = True
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_receipt(value, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
        self.assertEqual(raised.exception.code, "RECEIPT_NONCREDIT_BARRIER_INVALID")

    def test_failure_log_v1_exact_join_is_admitted(self) -> None:
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "FIXTURE_FAILURE",
                "fixture-phase",
                {"pass": True},
                {"pass": False},
            )
        )
        self.assertEqual(
            set(failure), {"code", "expected", "observed", "phase"}
        )
        self.assertNotIn("authority", failure)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(
                root, started_record()
            )
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )

    def test_failure_log_v1_rejects_every_terminal_join_mutation(
        self,
    ) -> None:
        for field in ("code", "expected", "observed", "phase"):
            with (
                self.subTest(field=field),
                tempfile.TemporaryDirectory() as directory,
            ):
                receipt, failure = failure_receipt(
                    runner.RunnerError(
                        "FIXTURE_FAILURE",
                        "fixture-phase",
                        {"pass": True},
                        {"pass": False},
                    )
                )
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(
                    root, started_record()
                )
                evidence.write_json("failure.v1.json", failure)
                evidence.finalize(receipt)
                mutated = dict(failure)
                mutated[field] = {"tampered": True}
                (root / "failure.v1.json").write_bytes(
                    runner.canonical_bytes(mutated)
                )
                rewrite_evidence_sums(root)
                with self.assertRaises(runner.RunnerError) as raised:
                    validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
                self.assertEqual(
                    raised.exception.code, "FAILURE_LOG_JOIN_INVALID"
                )

    def test_build_failure_roles_require_exact_process_argv_environment_and_transaction(
        self,
    ) -> None:
        cases = (
            (
                "BUILD_USER_ACCESS_FAILED",
                "build-user-access",
                "build-user-access.raw.v2.json",
                "access",
                False,
            ),
            (
                "CARGO_METADATA_FAILED",
                "integration-build",
                "cargo-metadata.v2.json",
                "metadata",
                False,
            ),
            (
                "CARGO_BUILD_FAILED",
                "integration-build",
                "cargo-build.v2.json",
                "build",
                False,
            ),
            (
                "SELF_CHECKS_FAILED",
                "integration-self-checks",
                "self-checks-process.v2.json",
                "self-checks",
                True,
            ),
            (
                "SESSION_A_FAILED",
                "automated-session",
                "session-a-process.v2.json",
                "session-a",
                True,
            ),
        )
        with tempfile.TemporaryDirectory() as source_directory:
            source = Path(source_directory)
            success = success_receipt()
            write_success_receipt_artifacts(source, success)
            source_artifacts = {
                name: json.loads((source / name).read_text())
                for name in (
                    "binary.v1.json",
                    "build-environment.v1.json",
                    "build-input-locators.v1.json",
                    "build-user-access.raw.v2.json",
                    "cargo-build.v2.json",
                    "cargo-metadata.v2.json",
                    "controller-identities.v1.json",
                    "root-control-namespace.v1.json",
                    "self-checks-process.v2.json",
                    "session-a-process.v2.json",
                    "workspace.v1.json",
                )
            }
            for code, phase, artifact_name, role, needs_binary in cases:
                for mutation in (
                    "positive",
                    "argv",
                    "environment",
                    "transaction",
                    "user",
                ):
                    with (
                        self.subTest(
                            code=code,
                            mutation=mutation,
                        ),
                        tempfile.TemporaryDirectory() as directory,
                    ):
                        stderr = f"{role} fixture failure\n".encode()
                        process = json.loads(
                            json.dumps(source_artifacts[artifact_name])
                        )
                        process.update(
                            {
                                "returncode": 42,
                                "stderr": stderr.decode(),
                                "stderr_sha256":
                                    runner.sha256_bytes(stderr),
                            }
                        )
                        if mutation == "argv":
                            process["argv"].append("--forged")
                        elif mutation == "environment":
                            process["boundary"][
                                "environment_sha256"
                            ] = "0" * 64
                        elif mutation == "transaction":
                            original_unit = process["unit"]
                            forged_unit = runner.transaction_unit(
                                "fedcba9876543210", role
                            )
                            process = json.loads(
                                json.dumps(process).replace(
                                    original_unit, forged_unit
                                )
                            )
                        elif mutation == "user":
                            process["unit_properties"]["User"] = "root"
                        receipt, failure = failure_receipt(
                            runner.RunnerError(
                                code,
                                phase,
                                {"exit": 0},
                                {
                                    "exit": 42,
                                    "stderr_sha256":
                                        runner.sha256_bytes(stderr),
                                },
                            )
                        )
                        root = Path(directory).resolve() / "evidence"
                        evidence = create_evidence(
                            root, started_record()
                        )
                        for context_name in (
                            "build-environment.v1.json",
                            "build-input-locators.v1.json",
                            "controller-identities.v1.json",
                            "root-control-namespace.v1.json",
                            "workspace.v1.json",
                        ):
                            evidence.write_json(
                                context_name,
                                source_artifacts[context_name],
                            )
                        if needs_binary:
                            evidence.write_json(
                                "binary.v1.json",
                                source_artifacts["binary.v1.json"],
                            )
                        evidence.write_json(artifact_name, process)
                        evidence.write_json("failure.v1.json", failure)
                        if mutation == "positive":
                            evidence.finalize(receipt)
                            self.assertEqual(
                                validate_evidence(root), receipt
                            )
                        else:
                            with self.assertRaises(runner.RunnerError):
                                evidence.finalize(receipt)

    def test_failure_process_cannot_cross_role_or_hide_in_unknown_artifact(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as source_directory:
            source = Path(source_directory)
            success = success_receipt()
            write_success_receipt_artifacts(source, success)
            metadata = json.loads(
                (source / "cargo-metadata.v2.json").read_text()
            )
            stderr = b"cross-role fixture failure\n"
            metadata.update(
                {
                    "returncode": 42,
                    "stderr": stderr.decode(),
                    "stderr_sha256": runner.sha256_bytes(stderr),
                }
            )
            for unknown in (False, True):
                with (
                    self.subTest(unknown=unknown),
                    tempfile.TemporaryDirectory() as directory,
                ):
                    code = (
                        "FIXTURE_FAILURE"
                        if unknown
                        else "CARGO_BUILD_FAILED"
                    )
                    phase = "fixture-phase" if unknown else "integration-build"
                    receipt, failure = failure_receipt(
                        runner.RunnerError(
                            code,
                            phase,
                            {"exit": 0},
                            (
                                {"pass": False}
                                if unknown
                                else {
                                    "exit": 42,
                                    "stderr_sha256":
                                        runner.sha256_bytes(stderr),
                                }
                            ),
                        )
                    )
                    root = Path(directory).resolve() / "evidence"
                    evidence = create_evidence(root, started_record())
                    for name in (
                        "build-environment.v1.json",
                        "controller-identities.v1.json",
                        "root-control-namespace.v1.json",
                        "workspace.v1.json",
                    ):
                        evidence.write_json(
                            name,
                            json.loads((source / name).read_text()),
                        )
                    evidence.write_json(
                        (
                            "unknown-process.v2.json"
                            if unknown
                            else "cargo-metadata.v2.json"
                        ),
                        metadata,
                    )
                    evidence.write_json("failure.v1.json", failure)
                    with self.assertRaises(runner.RunnerError):
                        evidence.finalize(receipt)

    def test_self_check_failure_process_join_is_admitted(self) -> None:
        stderr = b"fixture self-check failure\n"
        unit = runner.transaction_unit(
            FIXTURE_TRANSACTION, "self-checks"
        )
        environment = {
            "HOME": "/fixture/workspace",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
        }
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "SELF_CHECKS_FAILED",
                "integration-self-checks",
                {"exit": 0},
                {
                    "exit": 42,
                    "stderr_sha256": runner.sha256_bytes(stderr),
                },
            )
        )
        binary = {
            "device": 11,
            "inode": 22,
            "path": "/fixture/expose-exact-native-host-gate",
            "sha256": "a" * 64,
            "size": 123,
        }
        boundary = offline_boundary_fixture(
            unit,
            main_pid=7011,
            namespace="net:[4026533011]",
            environment=environment,
        )
        process = {
            "argv": runner.fixed_integration_argv(
                Path(binary["path"]), "self-checks"
            ),
            "boundary": boundary,
            "returncode": 42,
            "stderr": stderr.decode(),
            "stderr_sha256": runner.sha256_bytes(stderr),
            "stdout": "",
            "stdout_sha256": runner.sha256_bytes(b""),
            "unit": unit,
            "unit_properties": offline_unit_properties_fixture(
                unit,
                boundary,
                offline_unit_teardown_fixture(unit),
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(
                root, started_record()
            )
            evidence.write_json("binary.v1.json", binary)
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            write_failure_transaction_context(evidence, workspace=True)
            evidence.write_json("self-checks-process.v2.json", process)
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )

    def test_self_check_failure_process_rejects_exit_stderr_argv_or_teardown(
        self,
    ) -> None:
        for mutation in (
            "argv",
            "exit",
            "stderr-hash",
            "stderr-bytes",
            "teardown",
            "unit-user",
        ):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                stderr = b"fixture self-check failure\n"
                unit = runner.transaction_unit(
                    FIXTURE_TRANSACTION, "self-checks"
                )
                environment = {
                    "HOME": "/fixture/workspace",
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                }
                receipt, failure = failure_receipt(
                    runner.RunnerError(
                        "SELF_CHECKS_FAILED",
                        "integration-self-checks",
                        {"exit": 0},
                        {
                            "exit": 42,
                            "stderr_sha256":
                                runner.sha256_bytes(stderr),
                        },
                    )
                )
                binary = {
                    "device": 11,
                    "inode": 22,
                    "path": "/fixture/expose-exact-native-host-gate",
                    "sha256": "a" * 64,
                    "size": 123,
                }
                boundary = offline_boundary_fixture(
                    unit,
                    main_pid=7012,
                    namespace="net:[4026533012]",
                    environment=environment,
                )
                process = {
                    "argv": runner.fixed_integration_argv(
                        Path(binary["path"]), "self-checks"
                    ),
                    "boundary": boundary,
                    "returncode": 42,
                    "stderr": stderr.decode(),
                    "stderr_sha256": runner.sha256_bytes(stderr),
                    "stdout": "",
                    "stdout_sha256": runner.sha256_bytes(b""),
                    "unit": unit,
                    "unit_properties": offline_unit_properties_fixture(
                        unit,
                        boundary,
                        offline_unit_teardown_fixture(unit),
                    ),
                }
                if mutation == "argv":
                    process["argv"][-1] = "--automated"
                elif mutation == "exit":
                    process["returncode"] = 43
                elif mutation == "stderr-hash":
                    process["stderr_sha256"] = "0" * 64
                elif mutation == "stderr-bytes":
                    changed = b"different failure\n"
                    process["stderr"] = changed.decode()
                    process["stderr_sha256"] = runner.sha256_bytes(changed)
                elif mutation == "teardown":
                    process["unit_properties"]["teardown"]["status"] = "FAIL"
                else:
                    process["unit_properties"]["User"] = "root"
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(
                    root, started_record()
                )
                evidence.write_json("binary.v1.json", binary)
                evidence.write_json(
                    "controller-identities.v1.json",
                    controller_identities_fixture(),
                )
                write_failure_transaction_context(
                    evidence, workspace=True
                )
                evidence.write_json(
                    "self-checks-process.v2.json", process
                )
                evidence.write_json("failure.v1.json", failure)
                with self.assertRaises(runner.RunnerError) as raised:
                    evidence.finalize(receipt)
                self.assertIn(
                    raised.exception.code,
                    {
                        "FAILURE_PROCESS_JOIN_INVALID",
                        "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
                        "SUCCESS_OFFLINE_BOUNDARY_EVIDENCE_INVALID",
                        "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
                    },
                )

    def test_root_presenter_failure_process_join_is_admitted(self) -> None:
        stderr = b"fixture apt install failure\n"
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "PRESENTER_INSTALL_FAILED",
                "presenter-install",
                {"exit": 0, "maintainer_scripts": "completed"},
                {
                    "exit": 100,
                    "stderr_sha256": runner.sha256_bytes(stderr),
                },
            )
        )
        fixtures = presenter_success_artifact_fixtures(success_receipt())
        process = json.loads(
            json.dumps(fixtures["apt-install.raw.v2.json"])
        )
        process.update(
            {
                "returncode": 100,
                "stderr": stderr.decode(),
                "stderr_sha256": runner.sha256_bytes(stderr),
                "stdout": "",
                "stdout_sha256": runner.sha256_bytes(b""),
            }
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(
                root, started_record()
            )
            write_apt_mutation_failure_context(
                evidence,
                fixtures,
                failure=failure,
                installation=process,
            )
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            evidence.write_json(
                "apt-install.raw.v2.json", process
            )
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )

    def test_apt_mutation_pre_result_boundary_failure_is_admitted(
        self,
    ) -> None:
        # @ref LLP 0151#routine-successor-transaction-binding — an armed
        # attempt is the durable discriminator for a boundary failure that
        # produced no trustworthy APT result.
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "OFFLINE_COMMAND_RESULT_INCOMPLETE",
                "offline-boundary",
                {"completion_marker": True},
                {"completion_marker": False},
            )
        )
        fixtures = presenter_success_artifact_fixtures(
            success_receipt()
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            write_apt_mutation_failure_context(
                evidence,
                fixtures,
                failure=failure,
                installation=None,
                include_recovery=False,
            )
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            evidence.write_json("failure.v1.json", failure)
            for name in (
                "apt-install.raw.v2.json",
                "apt-install.v2.json",
                "presenter-install-recovery.v1.json",
            ):
                self.assertFalse((root / name).exists())
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(
                    root,
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                ),
                receipt,
            )

    def test_apt_mutation_pre_result_rejects_missing_or_corrupt_attempt(
        self,
    ) -> None:
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "OFFLINE_COMMAND_RESULT_INCOMPLETE",
                "offline-boundary",
                {"completion_marker": True},
                {"completion_marker": False},
            )
        )
        fixtures = presenter_success_artifact_fixtures(
            success_receipt()
        )
        corrupt_attempt = json.loads(
            json.dumps(fixtures["apt-install-attempt.v2.json"])
        )
        corrupt_attempt["state"] = "NOT_ARMED"
        for label, include_attempt, attempt_override, expected_code in (
            (
                "missing",
                False,
                None,
                "FAILURE_MUTATION_CLOSURE_INCOMPLETE",
            ),
            (
                "corrupt",
                True,
                corrupt_attempt,
                "FAILURE_APT_INSTALL_ATTEMPT_INVALID",
            ),
        ):
            with (
                self.subTest(label=label),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(root, started_record())
                write_apt_mutation_failure_context(
                    evidence,
                    fixtures,
                    failure=failure,
                    installation=None,
                    include_recovery=False,
                    include_attempt=include_attempt,
                    attempt_override=attempt_override,
                )
                evidence.write_json(
                    "controller-identities.v1.json",
                    controller_identities_fixture(),
                )
                evidence.write_json("failure.v1.json", failure)
                with self.assertRaises(runner.RunnerError) as raised:
                    evidence.finalize(receipt)
                self.assertEqual(
                    raised.exception.code, expected_code
                )

    def test_apt_mutation_zero_result_then_display_failure_is_admitted(
        self,
    ) -> None:
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "DISPLAY_SELECTION_INVALID",
                "display-preflight",
                {"display": ":N", "rfb_port": "10000..65535"},
                {"display": "fixture-invalid", "rfb_port": 5900},
            )
        )
        fixtures = presenter_success_artifact_fixtures(
            success_receipt()
        )
        installation = fixtures["apt-install.raw.v2.json"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            write_apt_mutation_failure_context(
                evidence,
                fixtures,
                failure=failure,
                installation=installation,
                include_recovery=False,
            )
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            evidence.write_json(
                "apt-install.raw.v2.json", installation
            )
            evidence.write_json(
                "apt-install.v2.json", installation
            )
            evidence.write_json("failure.v1.json", failure)
            self.assertFalse(
                (
                    root / "presenter-install-recovery.v1.json"
                ).exists()
            )
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(
                    root,
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                ),
                receipt,
            )

    def test_apt_mutation_later_failure_rejects_missing_apt_result(
        self,
    ) -> None:
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "DISPLAY_SELECTION_INVALID",
                "display-preflight",
                {"display": ":N", "rfb_port": "10000..65535"},
                {"display": "fixture-invalid", "rfb_port": 5900},
            )
        )
        fixtures = presenter_success_artifact_fixtures(
            success_receipt()
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            write_apt_mutation_failure_context(
                evidence,
                fixtures,
                failure=failure,
                installation=None,
                include_recovery=False,
            )
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            evidence.write_json("failure.v1.json", failure)
            with self.assertRaises(runner.RunnerError) as raised:
                evidence.finalize(receipt)
            self.assertEqual(
                raised.exception.code,
                "FAILURE_APT_INSTALL_TRI_STATE_INVALID",
            )

    def test_root_presenter_failure_process_rejects_wrong_user_or_role(
        self,
    ) -> None:
        stderr = b"fixture apt install failure\n"
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "PRESENTER_INSTALL_FAILED",
                "presenter-install",
                {"exit": 0, "maintainer_scripts": "completed"},
                {
                    "exit": 100,
                    "stderr_sha256": runner.sha256_bytes(stderr),
                },
            )
        )
        fixtures = presenter_success_artifact_fixtures(success_receipt())
        process = json.loads(
            json.dumps(fixtures["apt-install.raw.v2.json"])
        )
        process.update(
            {
                "returncode": 100,
                "stderr": stderr.decode(),
                "stderr_sha256": runner.sha256_bytes(stderr),
                "stdout": "",
                "stdout_sha256": runner.sha256_bytes(b""),
            }
        )
        unit = process["unit"]
        apt_environment = fixtures[
            "presenter-environment.v2.json"
        ]["apt_environment"]
        for artifact_name, user, observed_unit, expected_code in (
            (
                "apt-install.raw.v2.json",
                runner.BUILD_USER,
                unit,
                "OFFLINE_BOUNDARY_PROPERTY_MISMATCH",
            ),
            (
                "unknown-process.v1.json",
                "root",
                unit,
                "FAILURE_PROCESS_JOIN_INVALID",
            ),
            (
                "apt-install.raw.v2.json",
                "root",
                runner.transaction_unit(
                    FIXTURE_TRANSACTION, "apt-simulate"
                ),
                "FAILURE_PROCESS_JOIN_INVALID",
            ),
        ):
            with (
                self.subTest(
                    artifact_name=artifact_name,
                    user=user,
                    observed_unit=observed_unit,
                ),
                tempfile.TemporaryDirectory() as directory,
            ):
                mutated = json.loads(json.dumps(process))
                observed_boundary = offline_boundary_fixture(
                    observed_unit,
                    main_pid=7017,
                    namespace="net:[4026533017]",
                    environment=apt_environment,
                    immutable_protection=True,
                )
                mutated["unit"] = observed_unit
                mutated["boundary"] = observed_boundary
                mutated["unit_properties"] = (
                    offline_unit_properties_fixture(
                        observed_unit,
                        observed_boundary,
                        offline_unit_teardown_fixture(observed_unit),
                        user=user,
                        immutable_protection=True,
                    )
                )
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(
                    root, started_record()
                )
                write_apt_failure_context(evidence, fixtures)
                evidence.write_json(
                    "controller-identities.v1.json",
                    controller_identities_fixture(),
                )
                evidence.write_json(artifact_name, mutated)
                evidence.write_json("failure.v1.json", failure)
                with self.assertRaises(runner.RunnerError) as raised:
                    evidence.finalize(receipt)
                self.assertEqual(raised.exception.code, expected_code)

    def test_session_b_interaction_failure_requires_boundary_process(
        self,
    ) -> None:
        stderr = b"session B stopped after operator rejection\n"
        success, process = session_b_failure_process_fixture(
            returncode=17,
            stderr=stderr,
        )
        cause = runner.normalize_failure(
            runner.RunnerError(
                "OPERATOR_ATTESTATION_REJECTED",
                "operator-attestation",
                {"response": "INITIAL " + "d" * 64 + " YES"},
                {"response": "NO"},
            )
        )
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "SESSION_B_INTERACTION_FAILED",
                "attended-session",
                {"interaction": "completed"},
                {
                    "cause": cause,
                    "exit": 17,
                    "stderr_sha256": runner.sha256_bytes(stderr),
                },
            )
        )
        for include_process in (False, True):
            with (
                self.subTest(include_process=include_process),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(root, started_record())
                write_session_b_failure_context(
                    evidence,
                    success,
                    process if include_process else None,
                )
                evidence.write_json("failure.v1.json", failure)
                if include_process:
                    evidence.finalize(receipt)
                    self.assertEqual(
                        validate_evidence(
                            root,
                            expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                        ),
                        receipt,
                    )
                else:
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        evidence.finalize(receipt)
                    self.assertEqual(
                        raised.exception.code,
                        "FAILURE_PROCESS_JOIN_INVALID",
                    )

    def test_session_b_interaction_joins_top_level_not_nested_helper_pair(
        self,
    ) -> None:
        stderr = b"session B stopped after Xauthority rejection\n"
        success, process = session_b_failure_process_fixture(
            returncode=23,
            stderr=stderr,
        )
        session_stderr_sha256 = runner.sha256_bytes(stderr)
        helper_stderr_sha256 = "9" * 64
        self.assertNotEqual(
            helper_stderr_sha256, session_stderr_sha256
        )
        cause = runner.normalize_failure(
            runner.RunnerError(
                "XAUTHORITY_PROOF_INVALID",
                "x11-preflight",
                {
                    "wrong_rejected": True,
                    "correct_admitted": True,
                    "exact_schema": True,
                },
                {
                    "proof": {
                        "correct_authority": {
                            "exit": 0,
                            "stdout_sha256": "8" * 64,
                        },
                        "format":
                            "expose-developer-xauthority-proof-v1",
                        "wrong_authority": {
                            "exit": 1,
                            "stderr_sha256": helper_stderr_sha256,
                        },
                    }
                },
            )
        )
        for top_level_stderr, admitted in (
            (session_stderr_sha256, True),
            ("a" * 64, False),
        ):
            with (
                self.subTest(
                    top_level_stderr=top_level_stderr,
                    admitted=admitted,
                ),
                tempfile.TemporaryDirectory() as directory,
            ):
                receipt, failure = failure_receipt(
                    runner.RunnerError(
                        "SESSION_B_INTERACTION_FAILED",
                        "attended-session",
                        {"interaction": "completed"},
                        {
                            "cause": cause,
                            "exit": 23,
                            "stderr_sha256": top_level_stderr,
                        },
                    )
                )
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(root, started_record())
                write_session_b_failure_context(
                    evidence, success, process
                )
                evidence.write_json("failure.v1.json", failure)
                if admitted:
                    evidence.finalize(receipt)
                else:
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        evidence.finalize(receipt)
                    self.assertEqual(
                        raised.exception.code,
                        "FAILURE_PROCESS_JOIN_INVALID",
                    )

    def test_ready_operator_rejection_pre_result_needs_no_session_b_process(
        self,
    ) -> None:
        nonce = "d" * 64
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "OPERATOR_ATTESTATION_REJECTED",
                "operator-attestation",
                {"response": f"READY {nonce} YES"},
                {"response": ""},
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(
                    root,
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                ),
                receipt,
            )

    def test_post_result_session_b_failure_requires_exact_process_context(
        self,
    ) -> None:
        success, process = session_b_failure_process_fixture()
        nonce = success["session_b"]["report"]["session"]["run_nonce"]
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "SESSION_B_CLOSED_ATTESTATION_REJECTED",
                "operator-attestation",
                {"response": f"CLOSED {nonce} YES"},
                {"response": ""},
            )
        )
        for include_process in (False, True):
            with (
                self.subTest(include_process=include_process),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(root, started_record())
                write_session_b_failure_context(
                    evidence,
                    success,
                    process if include_process else None,
                )
                evidence.write_json("failure.v1.json", failure)
                if include_process:
                    evidence.finalize(receipt)
                else:
                    with self.assertRaises(
                        runner.RunnerError
                    ) as raised:
                        evidence.finalize(receipt)
                    self.assertEqual(
                        raised.exception.code,
                        "FAILURE_PROCESS_JOIN_INVALID",
                    )

    def test_session_b_boundary_start_failure_pre_result_needs_no_process(
        self,
    ) -> None:
        unit = runner.transaction_unit(
            FIXTURE_TRANSACTION, "session-b"
        )
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "OFFLINE_UNIT_START_FAILED",
                "offline-boundary",
                {"unit": unit, "started": True},
                {"error": "fixture launcher unavailable"},
            )
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(
                    root,
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                ),
                receipt,
            )

    def test_partial_session_b_checkpoint_failure_join_is_admitted(
        self,
    ) -> None:
        success = success_receipt()
        unit = runner.transaction_unit(
            FIXTURE_TRANSACTION, "session-b"
        )
        for role in ("host_process", "worker_process"):
            success["session_b"]["report"]["session"][role][
                "transient_unit"
            ] = unit
            success["session_b"]["report"]["session"][role][
                "cgroup_path"
            ] = f"/system.slice/{unit}.service"
        initial, _ = session_b_checkpoint_fixtures(success)
        nonce = initial["run_nonce"]
        stderr = b"operator aborted after initial checkpoint\n"
        receipt, failure = failure_receipt(
            runner.RunnerError(
                "SESSION_B_FAILED",
                "attended-session",
                {"exit": 0},
                {
                    "exit": 17,
                    "stderr_sha256": runner.sha256_bytes(stderr),
                },
            )
        )
        environment = {
            "DISPLAY": success["x11"]["display"],
            "HOME": "/fixture/workspace",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "TZ": "UTC",
            "XAUTHORITY": (
                f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/Xauthority"
            ),
        }
        boundary = offline_boundary_fixture(
            unit,
            main_pid=7013,
            namespace="net:[4026533013]",
            environment=environment,
        )
        stdout = runner.canonical_bytes(initial)
        process = {
            "argv": [
                controller_identities_fixture()["python"]["path"],
                "-I",
                str(ROOT / "developer_runner.py"),
                "_session-b-child",
                "--binary",
                success["binary"]["path"],
                "--display",
                success["x11"]["display"],
                "--home",
                "/fixture/workspace",
                "--run-nonce",
                nonce,
                "--xdpyinfo",
                "/usr/bin/xdpyinfo",
                "--xauthority",
                f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/Xauthority",
                "--wrong-xauthority",
                (
                    f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/"
                    "wrong-Xauthority"
                ),
            ],
            "boundary": boundary,
            "returncode": 17,
            "stderr": stderr.decode(),
            "stderr_sha256": runner.sha256_bytes(stderr),
            "stdout": stdout.decode(),
            "stdout_sha256": runner.sha256_bytes(stdout),
            "unit": unit,
            "unit_properties": offline_unit_properties_fixture(
                unit,
                boundary,
                offline_unit_teardown_fixture(unit),
            ),
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(
                root, started_record()
            )
            evidence.write_json(
                "session-b-initial-checkpoint.v1.json", initial
            )
            evidence.write_json("binary.v1.json", success["binary"])
            evidence.write_json(
                "controller-identities.v1.json",
                controller_identities_fixture(),
            )
            evidence.write_json(
                "presenter-tool-identities.v1.json",
                {
                    "xdpyinfo": {
                        "path": "/usr/bin/xdpyinfo",
                        "sha256": "4" * 64,
                        "size": 321,
                    }
                },
            )
            write_failure_transaction_context(evidence, workspace=True)
            evidence.write_json("session-b-process.v2.json", process)
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )

    def test_partial_session_b_checkpoint_rejects_noncredit_or_join_drift(
        self,
    ) -> None:
        for mutation in (
            "credit",
            "nonce",
            "argv-nonce",
            "stdout-hash",
            "teardown",
        ):
            with (
                self.subTest(mutation=mutation),
                tempfile.TemporaryDirectory() as directory,
            ):
                success = success_receipt()
                unit = runner.transaction_unit(
                    FIXTURE_TRANSACTION, "session-b"
                )
                for role in ("host_process", "worker_process"):
                    success["session_b"]["report"]["session"][role][
                        "transient_unit"
                    ] = unit
                    success["session_b"]["report"]["session"][role][
                        "cgroup_path"
                    ] = f"/system.slice/{unit}.service"
                initial, _ = session_b_checkpoint_fixtures(success)
                nonce = initial["run_nonce"]
                stderr = b"operator aborted after initial checkpoint\n"
                receipt, failure = failure_receipt(
                    runner.RunnerError(
                        "SESSION_B_FAILED",
                        "attended-session",
                        {"exit": 0},
                        {
                            "exit": 17,
                            "stderr_sha256":
                                runner.sha256_bytes(stderr),
                        },
                    )
                )
                environment = {
                    "DISPLAY": success["x11"]["display"],
                    "HOME": "/fixture/workspace",
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": "",
                    "TZ": "UTC",
                    "XAUTHORITY": (
                        f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/"
                        "Xauthority"
                    ),
                }
                boundary = offline_boundary_fixture(
                    unit,
                    main_pid=7014,
                    namespace="net:[4026533014]",
                    environment=environment,
                )
                stdout = runner.canonical_bytes(initial)
                process = {
                    "argv": [
                        controller_identities_fixture()["python"]["path"],
                        "-I",
                        str(ROOT / "developer_runner.py"),
                        "_session-b-child",
                        "--binary",
                        success["binary"]["path"],
                        "--display",
                        success["x11"]["display"],
                        "--home",
                        "/fixture/workspace",
                        "--run-nonce",
                        nonce,
                        "--xdpyinfo",
                        "/usr/bin/xdpyinfo",
                        "--xauthority",
                        (
                            f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/"
                            "Xauthority"
                        ),
                        "--wrong-xauthority",
                        (
                            f"/var/lib/expose-llp0151-r4-{FIXTURE_TRANSACTION}/"
                            "wrong-Xauthority"
                        ),
                    ],
                    "boundary": boundary,
                    "returncode": 17,
                    "stderr": stderr.decode(),
                    "stderr_sha256": runner.sha256_bytes(stderr),
                    "stdout": stdout.decode(),
                    "stdout_sha256": runner.sha256_bytes(stdout),
                    "unit": unit,
                    "unit_properties": offline_unit_properties_fixture(
                        unit,
                        boundary,
                        offline_unit_teardown_fixture(unit),
                    ),
                }
                if mutation == "credit":
                    initial["pinned_real_producer_host_credit"] = True
                elif mutation == "nonce":
                    initial["run_nonce"] = "e" * 64
                elif mutation == "argv-nonce":
                    nonce_index = process["argv"].index("--run-nonce")
                    process["argv"][nonce_index + 1] = "e" * 64
                elif mutation == "stdout-hash":
                    process["stdout_sha256"] = "0" * 64
                else:
                    process["unit_properties"]["teardown"][
                        "status"
                    ] = "FAIL"
                root = Path(directory).resolve() / "evidence"
                evidence = create_evidence(
                    root, started_record()
                )
                evidence.write_json(
                    "session-b-initial-checkpoint.v1.json", initial
                )
                evidence.write_json("binary.v1.json", success["binary"])
                evidence.write_json(
                    "controller-identities.v1.json",
                    controller_identities_fixture(),
                )
                evidence.write_json(
                    "presenter-tool-identities.v1.json",
                    {
                        "xdpyinfo": {
                            "path": "/usr/bin/xdpyinfo",
                            "sha256": "4" * 64,
                            "size": 321,
                        }
                    },
                )
                write_failure_transaction_context(
                    evidence, workspace=True
                )
                evidence.write_json(
                    "session-b-process.v2.json", process
                )
                evidence.write_json("failure.v1.json", failure)
                with self.assertRaises(runner.RunnerError) as raised:
                    evidence.finalize(receipt)
                self.assertIn(
                    raised.exception.code,
                    {
                        "FAILURE_PROCESS_JOIN_INVALID",
                        "PARTIAL_CHECKPOINT_JOIN_INVALID",
                        "SUCCESS_OFFLINE_UNIT_TEARDOWN_INVALID",
                        "WINDOW_CHECKPOINT_INVALID",
                    },
                )

    def test_evidence_finalization_and_hash_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence = create_evidence(
                parent / "evidence",
                started_record(),
            )
            evidence.write_json("phase.json", {"status": "PASS"})
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"pass": True},
                    {"pass": False},
                )
            )
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            self.assertEqual(
                validate_evidence(parent / "evidence", expected_expose_commit=FIXTURE_EXPOSE_COMMIT), receipt
            )
            sums = (parent / "evidence" / "SHA256SUMS").read_text()
            self.assertNotIn("SHA256SUMS", sums)
            self.assertIn("run-complete", sums)

    def test_evidence_start_rejects_consumed_predecessor_authority(
        self,
    ) -> None:
        for authority in (
            llp0147_authority_fixture(),
            llp0148_authority_fixture(),
            llp0150_consumed_authority_fixture(),
        ):
            with (
                self.subTest(authority=authority["accepted_plan"]["git_blob"]),
                tempfile.TemporaryDirectory() as directory,
            ):
                root = Path(directory).resolve() / "evidence"
                started = started_record()
                started["authority"] = authority
                with self.assertRaises(runner.RunnerError) as raised:
                    create_evidence(root, started)
                self.assertEqual(
                    raised.exception.code,
                    "LLP0151_AUTHORITY_IDENTITY_INVALID",
                )

    def test_evidence_rejects_started_preflight_authority_disagreement(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            started = started_record()
            started["preflight"]["authority"] = (
                runner.authority_identity("0" * 40)
            )
            with self.assertRaises(runner.RunnerError) as raised:
                create_evidence(root, started)
            self.assertEqual(
                raised.exception.code, "EVIDENCE_AUTHORITY_JOIN_INVALID"
            )

    def test_evidence_rejects_reattestation_authority_disagreement(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"pass": True},
                    {"pass": False},
                )
            )
            evidence.write_json("fixture.log", {"fixture": True})
            evidence.write_json(
                "reattest-after-build.v1.json",
                {"authority": llp0147_authority_fixture()},
            )
            evidence.write_json("failure.v1.json", failure)
            with self.assertRaises(runner.RunnerError) as raised:
                evidence.finalize(receipt)
            self.assertEqual(
                raised.exception.code,
                "IMMUTABLE_UNION_SCHEMA_INVALID",
            )

    def test_evidence_hash_tamper_is_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence = create_evidence(
                parent / "evidence", started_record()
            )
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"pass": True},
                    {"pass": False},
                )
            )
            evidence.write_json("fixture.log", {"fixture": True})
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            (parent / "evidence" / "started.v1.json").write_bytes(
                runner.canonical_bytes(
                    {**started_record(), "started_at": "2026-07-26T00:00:01Z"}
                )
            )
            with self.assertRaises(runner.RunnerError) as raised:
                validate_evidence(parent / "evidence", expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(raised.exception.code, "EVIDENCE_HASH_MISMATCH")

    def test_evidence_extra_directory_is_fatal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence = create_evidence(
                parent / "evidence", started_record()
            )
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"pass": True},
                    {"pass": False},
                )
            )
            evidence.write_json("fixture.log", {"fixture": True})
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            (parent / "evidence" / "unexpected").mkdir()
            with self.assertRaises(runner.RunnerError) as raised:
                validate_evidence(parent / "evidence", expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(raised.exception.code, "EVIDENCE_NONREGULAR_ENTRY")

    def test_evidence_missing_run_complete_is_fatal_even_with_rehashed_sums(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve() / "evidence"
            evidence = create_evidence(root, started_record())
            receipt, failure = failure_receipt(
                runner.RunnerError(
                    "FIXTURE_BLOCKER",
                    "fixture",
                    {"pass": True},
                    {"pass": False},
                )
            )
            evidence.write_json("fixture.log", {"fixture": True})
            evidence.write_json("failure.v1.json", failure)
            evidence.finalize(receipt)
            (root / "run-complete").unlink()
            names = sorted(
                item.name for item in root.iterdir() if item.name != "SHA256SUMS"
            )
            (root / "SHA256SUMS").write_text(
                "".join(f"{runner.sha256_file(root / name)}  {name}\n" for name in names),
                encoding="ascii",
            )
            with self.assertRaises(runner.RunnerError) as raised:
                validate_evidence(root, expected_expose_commit=FIXTURE_EXPOSE_COMMIT)
            self.assertEqual(raised.exception.code, "INPUT_READ_FAILED")

    def test_transaction_failure_uses_emergency_sink_when_primary_absent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            evidence_path = Path(directory).resolve() / "evidence"
            status, record = runner.finalize_transaction_failure(
                evidence=None,
                evidence_path=evidence_path,
                error=OSError("fixture mkdir failure"),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
            )
            self.assertEqual(status, 4)
            emergency = (
                evidence_path.parent
                / "evidence.emergency-failure.v1.json"
            )
            self.assertTrue(emergency.is_file())
            self.assertFalse(record["outcome_claimed"])
            self.assertEqual(
                record["authority"],
                runner.authority_identity(FIXTURE_EXPOSE_COMMIT),
            )
            recorded = json.loads(emergency.read_text())
            self.assertEqual(recorded["authority"], record["authority"])
            self.assertEqual(
                recorded["authority"]["source"]["Expose"]["commit"],
                FIXTURE_EXPOSE_COMMIT,
            )
            self.assertEqual(
                record["failure"]["code"], "UNEXPECTED_TRANSACTION_FAILURE"
            )

    def test_transaction_finalize_failure_falls_back_to_emergency_sink(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            evidence_path = root / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            with mock.patch.object(
                evidence, "finalize", side_effect=OSError("fixture fsync failure")
            ):
                status, record = runner.finalize_transaction_failure(
                    evidence=evidence,
                    evidence_path=evidence_path,
                    error=runner.RunnerError(
                        "FIXTURE_FAILURE",
                        "fixture",
                        {"pass": True},
                        {"pass": False},
                    ),
                    expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                )
            self.assertEqual(status, 4)
            self.assertIn("fsync failure", record["primary_sink_error"])
            self.assertTrue(
                (root / "evidence.emergency-failure.v1.json").is_file()
            )

    def test_evidence_write_failure_still_runs_teardown(self) -> None:
        events: list[str] = []

        def operation() -> None:
            events.append("operation")
            raise OSError("evidence sink failed")

        def teardown() -> None:
            events.append("teardown")

        with self.assertRaises(OSError):
            runner.run_with_teardown(operation, teardown)
        self.assertEqual(events, ["operation", "teardown"])

    def test_teardown_failure_after_operation_failure_is_explicit(self) -> None:
        with self.assertRaises(runner.RunnerError) as raised:
            runner.run_with_teardown(
                lambda: (_ for _ in ()).throw(OSError("operation failed")),
                lambda: (_ for _ in ()).throw(OSError("teardown failed")),
            )
        self.assertEqual(
            raised.exception.code, "TEARDOWN_FAILED_AFTER_OPERATION_FAILURE"
        )

    def test_maintainer_script_failure_is_not_success(self) -> None:
        result = runner.BoundaryCommandResult(
            argv=("/usr/bin/apt-get",),
            boundary={},
            returncode=42,
            stderr=b"postinst failed",
            stdout=b"",
            unit="expose-llp0151-r4-abcdefgh",
            unit_properties={},
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_presenter_install_result(result)
        self.assertEqual(raised.exception.code, "PRESENTER_INSTALL_FAILED")
        audit = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg", "--audit"),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"half-configured fixture\n",
            unit="expose-llp0151-r4-abcdefgh",
            unit_properties={},
        )
        retained = runner.presenter_install_recovery_record(
            result, audit, before_count=100, after_count=101
        )
        self.assertTrue(retained["dirty_host_possible"])
        self.assertEqual(retained["installation_exit"], 42)
        self.assertEqual(retained["poststate_installed_count"], 101)

    def test_install_failure_remains_primary_when_dpkg_audit_is_dirty(
        self,
    ) -> None:
        installation = runner.BoundaryCommandResult(
            argv=("/usr/bin/apt-get",),
            boundary={},
            returncode=42,
            stderr=b"postinst failed",
            stdout=b"",
            unit="expose-llp0151-r4-abcdefgh-apt-install",
            unit_properties={},
        )
        installation_evidence, primary = (
            runner.capture_presenter_install_validation(installation)
        )
        self.assertIsNone(installation_evidence)
        self.assertIsNotNone(primary)
        assert primary is not None
        self.assertEqual(primary.code, "PRESENTER_INSTALL_FAILED")
        poststate = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg-query",),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"fixture\t1.0\tamd64\tii \n",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-after"
            ),
            unit_properties={},
        )
        audit = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg", "--audit"),
            boundary={},
            returncode=1,
            stderr=b"",
            stdout=b"half-configured fixture\n",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-audit"
            ),
            unit_properties={},
        )
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence_path = parent / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            evidence.write_json(
                "apt-install.raw.v2.json",
                runner.boundary_result_evidence(installation),
            )
            evidence.write_json(
                "presenter-path-delta.v1.json", {"status": "PASS"}
            )
            evidence.write_json(
                "reattest-after-presenter-mutation.v1.json",
                {"status": "PASS"},
            )
            executor = mock.Mock()
            executor.execute.side_effect = [poststate, audit]
            collected = runner.collect_dpkg_postmutation_evidence(
                evidence=evidence,
                unit_executor=executor,
                transaction="0123456789abcdef",
                controller_paths={
                    "dpkg_query": Path("/usr/bin/dpkg-query"),
                    "dpkg": Path("/usr/bin/dpkg"),
                },
                package_environment={},
                workspace=Path("/fixture"),
            )
            self.assertTrue(collected.poststate_complete)
            self.assertFalse(collected.audit_complete)
            evidence.write_json(
                "presenter-install-recovery.v1.json",
                runner.presenter_install_recovery_record(
                    installation,
                    collected.audit_result,
                    before_count=100,
                    after_count=len(collected.after_state or ()),
                ),
            )
            _, _, failures = (
                runner.collect_presenter_mutation_failure_evidence(
                    evidence=evidence,
                    options=mock.Mock(),
                    original_error=primary,
                    declared_paths=("/fixture",),
                    path_prestate={},
                    path_delta_recorded=True,
                    immutable_reattest_recorded=True,
                    dpkg_poststate_complete=
                        collected.poststate_complete,
                    dpkg_audit_complete=collected.audit_complete,
                    mandated_collector_failures=collected.failures,
                )
            )
            dirty = json.loads(
                (
                    evidence_path
                    / "presenter-dirty-host-state.v1.json"
                ).read_text()
            )
            recovery = json.loads(
                (
                    evidence_path
                    / "presenter-install-recovery.v1.json"
                ).read_text()
            )
            self.assertEqual(
                dirty["original_failure"]["code"],
                "PRESENTER_INSTALL_FAILED",
            )
            self.assertEqual(recovery["installation_exit"], 42)
            self.assertEqual(recovery["dpkg_audit_exit"], 1)
            self.assertTrue(failures)
            status, _ = runner.finalize_execute_run_failure(
                evidence=evidence,
                evidence_path=evidence_path,
                error=primary,
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                cleanup_failures=failures,
            )
            self.assertEqual(status, 4)
            self.assertTrue(
                (
                    evidence_path
                    / "presenter-install-recovery.v1.json"
                ).is_file()
            )
            for name in (
                "receipt.v1.json",
                "run-complete",
                "SHA256SUMS",
            ):
                self.assertFalse((evidence_path / name).exists())

    def test_all_post_mutation_failure_classes_capture_delta_without_false_v5(
        self,
    ) -> None:
        before = {
            "path_count": 1,
            "records": [{"exists": False, "path": "/fixture"}],
            "snapshot_sha256": "a" * 64,
        }
        after = {
            "path_count": 1,
            "records": [
                {
                    "device": 1,
                    "exists": True,
                    "gid": 0,
                    "inode": 2,
                    "kind": "regular",
                    "mode": 0o644,
                    "nlink": 1,
                    "path": "/fixture",
                    "sha256": "c" * 64,
                    "size": 1,
                    "uid": 0,
                }
            ],
            "snapshot_sha256": "b" * 64,
        }

        class Sink:
            def __init__(self) -> None:
                self.values = {}

            def write_json(self, name, value) -> None:
                self.values[name] = value

        for code in (
            "PRESENTER_INSTALL_FAILED",
            "DPKG_POSTSTATE_FAILED",
            "PRESENTER_POSTSTATE_MISMATCH",
            "DPKG_AUDIT_FAILED",
        ):
            with self.subTest(code=code):
                sink = Sink()
                original = runner.RunnerError(
                    code, "presenter-package-state", {}, {}
                )
                with (
                    mock.patch.object(
                        runner,
                        "capture_presenter_path_snapshot",
                        return_value=after,
                    ),
                ):
                    delta, reattest, failures = (
                        runner.collect_presenter_mutation_failure_evidence(
                            evidence=sink,
                            options=mock.Mock(),
                            original_error=original,
                            declared_paths=("/fixture",),
                            path_prestate=before,
                            path_delta_recorded=False,
                            immutable_reattest_recorded=False,
                        )
                    )
                self.assertTrue(delta)
                self.assertFalse(reattest)
                self.assertEqual(failures, [])
                self.assertEqual(
                    set(sink.values),
                    {
                        "presenter-dirty-host-state.v1.json",
                        "presenter-path-delta.v1.json",
                    },
                )
                dirty = sink.values[
                    "presenter-dirty-host-state.v1.json"
                ]
                self.assertEqual(
                    dirty["original_failure"]["code"], code
                )
                self.assertFalse(
                    dirty["post_presenter_union_reattested"]
                )
                self.assertFalse(
                    dirty["v5_immutable_union_reattested"]
                )

    def test_execute_run_apt_raise_orders_mandatory_collectors_before_finalize(
        self,
    ) -> None:
        source = (ROOT / "developer_runner.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        execute = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "execute_run"
        )
        segment = ast.get_source_segment(source, execute)
        assert segment is not None
        mutation = segment.index("apt_mutation_started = True")
        install = segment.index(
            "installation = unit_executor.execute(", mutation
        )
        failure_branch = segment.index("if apt_mutation_started:", install)
        dpkg = segment.index(
            "collect_dpkg_postmutation_evidence(", failure_branch
        )
        delta = segment.index(
            "collect_presenter_mutation_failure_evidence(",
            failure_branch,
        )
        finalize = segment.index(
            "finalize_execute_run_failure(", failure_branch
        )
        self.assertLess(mutation, install)
        self.assertLess(install, failure_branch)
        self.assertLess(failure_branch, dpkg)
        self.assertLess(dpkg, delta)
        self.assertLess(delta, finalize)

    def test_execute_run_preserves_apt_primary_through_collectors(
        self,
    ) -> None:
        source = (ROOT / "developer_runner.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        execute = next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "execute_run"
        )
        segment = ast.get_source_segment(source, execute)
        assert segment is not None
        capture = segment.index(
            "capture_presenter_install_validation("
        )
        raw = segment.index(
            '"apt-install.raw.v2.json"', capture
        )
        delta = segment.index(
            "capture_presenter_path_snapshot(", raw
        )
        dpkg = segment.index(
            "collect_dpkg_postmutation_evidence(", delta
        )
        failure = segment.index(
            "if installation_failure is not None:", dpkg
        )
        recovery = segment.index(
            '"presenter-install-recovery.v1.json"', failure
        )
        dirty_state = segment.index(
            "collect_presenter_mutation_failure_evidence(",
            recovery,
        )
        primary_raise = segment.index(
            "raise installation_failure", dirty_state
        )
        collector_primary = segment.index(
            '"POST_MUTATION_DPKG_COLLECTOR_INCOMPLETE"',
            primary_raise,
        )
        reattest = segment.index(
            '"reattest-after-presenter-mutation.v1.json"',
            collector_primary,
        )
        self.assertLess(capture, raw)
        self.assertLess(raw, delta)
        self.assertLess(delta, dpkg)
        self.assertLess(dpkg, failure)
        self.assertLess(failure, recovery)
        self.assertLess(recovery, dirty_state)
        self.assertLess(dirty_state, primary_raise)
        self.assertLess(primary_raise, collector_primary)
        self.assertLess(collector_primary, reattest)

    def test_dpkg_poststate_failure_does_not_suppress_audit(self) -> None:
        poststate = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg-query",),
            boundary={},
            returncode=1,
            stderr=b"query failed",
            stdout=b"",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-after"
            ),
            unit_properties={},
        )
        audit = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg", "--audit"),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-audit"
            ),
            unit_properties={},
        )
        sink = mock.Mock()
        executor = mock.Mock()
        executor.execute.side_effect = [poststate, audit]
        value = runner.collect_dpkg_postmutation_evidence(
            evidence=sink,
            unit_executor=executor,
            transaction="0123456789abcdef",
            controller_paths={
                "dpkg_query": Path("/usr/bin/dpkg-query"),
                "dpkg": Path("/usr/bin/dpkg"),
            },
            package_environment={},
            workspace=Path("/fixture"),
        )
        self.assertEqual(executor.execute.call_count, 2)
        self.assertFalse(value.poststate_complete)
        self.assertTrue(value.audit_complete)
        names = [call.args[0] for call in sink.write_json.call_args_list]
        self.assertIn("dpkg-poststate.raw.v2.json", names)
        self.assertIn("dpkg-audit.raw.v2.json", names)

    def test_dpkg_poststate_parse_failure_does_not_suppress_audit(
        self,
    ) -> None:
        malformed = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg-query",),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"not-a-dpkg-record\n",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-after"
            ),
            unit_properties={},
        )
        audit = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg", "--audit"),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-audit"
            ),
            unit_properties={},
        )
        sink = mock.Mock()
        executor = mock.Mock()
        executor.execute.side_effect = [malformed, audit]
        value = runner.collect_dpkg_postmutation_evidence(
            evidence=sink,
            unit_executor=executor,
            transaction="0123456789abcdef",
            controller_paths={
                "dpkg_query": Path("/usr/bin/dpkg-query"),
                "dpkg": Path("/usr/bin/dpkg"),
            },
            package_environment={},
            workspace=Path("/fixture"),
        )
        self.assertEqual(executor.execute.call_count, 2)
        self.assertFalse(value.poststate_complete)
        self.assertTrue(value.audit_complete)

    def test_dpkg_audit_failure_retains_poststate_delta_and_v5(self) -> None:
        poststate = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg-query",),
            boundary={},
            returncode=0,
            stderr=b"",
            stdout=b"fixture\t1.0\tamd64\tii \n",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-after"
            ),
            unit_properties={},
        )
        audit = runner.BoundaryCommandResult(
            argv=("/usr/bin/dpkg", "--audit"),
            boundary={},
            returncode=1,
            stderr=b"",
            stdout=b"half-configured fixture\n",
            unit=(
                "expose-llp0151-r4-0123456789abcdef-dpkg-audit"
            ),
            unit_properties={},
        )

        class Sink:
            def __init__(self) -> None:
                self.values = {
                    "presenter-path-delta.v1.json": {"status": "PASS"},
                    "reattest-after-presenter-mutation.v1.json": {
                        "status": "PASS"
                    },
                }

            def write_json(self, name, value) -> None:
                self.values[name] = value

        sink = Sink()
        executor = mock.Mock()
        executor.execute.side_effect = [poststate, audit]
        collected = runner.collect_dpkg_postmutation_evidence(
            evidence=sink,
            unit_executor=executor,
            transaction="0123456789abcdef",
            controller_paths={
                "dpkg_query": Path("/usr/bin/dpkg-query"),
                "dpkg": Path("/usr/bin/dpkg"),
            },
            package_environment={},
            workspace=Path("/fixture"),
        )
        self.assertTrue(collected.poststate_complete)
        self.assertFalse(collected.audit_complete)
        _, _, failures = (
            runner.collect_presenter_mutation_failure_evidence(
                evidence=sink,
                options=mock.Mock(),
                original_error=runner.RunnerError(
                    "DPKG_AUDIT_FAILED", "fixture", {}, {}
                ),
                declared_paths=("/fixture",),
                path_prestate={},
                path_delta_recorded=True,
                immutable_reattest_recorded=True,
                dpkg_poststate_complete=collected.poststate_complete,
                dpkg_audit_complete=collected.audit_complete,
                mandated_collector_failures=collected.failures,
            )
        )
        self.assertTrue(failures)
        self.assertIn("dpkg-poststate.v1.json", sink.values)
        self.assertIn("presenter-path-delta.v1.json", sink.values)
        self.assertIn(
            "reattest-after-presenter-mutation.v1.json", sink.values
        )

    def test_dpkg_collector_failure_withholds_blocker_finalization(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            evidence_path = parent / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            status, _ = runner.finalize_execute_run_failure(
                evidence=evidence,
                evidence_path=evidence_path,
                error=runner.RunnerError(
                    "POST_MUTATION_DPKG_COLLECTOR_INCOMPLETE",
                    "presenter-package-state",
                    {},
                    {},
                ),
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                cleanup_failures=[
                    {"collector": "dpkg-audit-command"}
                ],
            )
            self.assertEqual(status, 4)
            self.assertEqual(
                sorted(item.name for item in evidence_path.iterdir()),
                [
                    "evidence-schema-profile.v2.json",
                    "started.v1.json",
                ],
            )

    def test_presenter_path_delta_classifies_added_updated_removed(
        self,
    ) -> None:
        before_records = [
            {"exists": False, "path": "/added"},
            {
                "exists": True,
                "path": "/removed",
                "kind": "regular",
                "nlink": 1,
            },
            {
                "exists": True,
                "path": "/updated",
                "kind": "regular",
                "nlink": 1,
                "sha256": "a" * 64,
            },
        ]
        after_records = [
            {
                "exists": True,
                "path": "/added",
                "kind": "regular",
                "nlink": 1,
            },
            {"exists": False, "path": "/removed"},
            {
                "exists": True,
                "path": "/updated",
                "kind": "regular",
                "nlink": 1,
                "sha256": "b" * 64,
            },
        ]
        value = runner.presenter_path_delta(
            {
                "path_count": 3,
                "records": before_records,
                "snapshot_sha256": "c" * 64,
            },
            {
                "path_count": 3,
                "records": after_records,
                "snapshot_sha256": "d" * 64,
            },
        )
        self.assertEqual(
            [item["change"] for item in value["changes"]],
            ["added", "removed", "updated"],
        )

    def test_r4_payload_archive_paths_reconstruct_exact_listing_union(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        payload = fixture["payload_authority"]
        with patch_native_payload_authority_binding(payload):
            self.assertEqual(
                REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY(
                    payload, fixture["presenter_entries"]
                ),
                payload,
            )
        self.assertEqual(
            payload["archive_paths"],
            list(fixture["archive_declared_paths"]),
        )
        self.assertEqual(
            payload["packages"][0]["member_count"],
            payload["packages"][0]["archive_path_count"] + 1,
        )
        self.assertEqual(
            validate_synthetic_native_superset(
                fixture["companion"], fixture
            ),
            fixture["companion"],
        )

    def test_r4_payload_archive_paths_reject_missing_extra_and_listing_drift(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        base = fixture["payload_authority"]
        original = base["archive_paths"][0]
        cases = []
        for paths in ([], [original, "/usr/share/fixture-extra"]):
            value = copy.deepcopy(base)
            value["archive_paths"] = paths
            value["archive_path_count"] = len(paths)
            value["archive_paths_sha256"] = runner.sha256_bytes(
                runner.canonical_bytes(paths)
            )
            cases.append(("union", value))
        package_drift = copy.deepcopy(base)
        package = package_drift["packages"][0]
        package_paths = ["/usr/share/fixture-wrong-listing"]
        package["archive_paths"] = package_paths
        package["archive_path_count"] = len(package_paths)
        package["archive_paths_sha256"] = runner.sha256_bytes(
            runner.canonical_bytes(package_paths)
        )
        package["member_count"] = len(package_paths) + 1
        cases.append(("package-listing", package_drift))
        with patch_native_payload_authority_binding(base):
            for label, value in cases:
                with (
                    self.subTest(label=label),
                    self.assertRaises(runner.RunnerError) as raised,
                ):
                    REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY(
                        value, fixture["presenter_entries"]
                    )
                self.assertEqual(
                    raised.exception.code,
                    "PRESENTER_NATIVE_PAYLOAD_AUTHORITY_INVALID",
                )

        wrong_listing = copy.deepcopy(fixture)
        wrong_listing["archive_declared_paths"] = (
            "/usr/share/fixture-not-in-tar",
        )
        with self.assertRaises(runner.RunnerError) as raised:
            validate_synthetic_native_superset(
                wrong_listing["companion"], wrong_listing
            )
        self.assertEqual(
            raised.exception.code,
            "NATIVE_SUPERSET_AUDIT_UNIVERSE_INVALID",
        )

    def test_r4_native_superset_reconstructs_prestate_delta_and_strong_join(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        validate_synthetic_native_superset(
            fixture["companion"], fixture
        )

        missing_prestate = copy.deepcopy(fixture)
        prestate = missing_prestate["prestate"]
        prestate["records"] = prestate["records"][:-1]
        prestate["path_count"] = len(prestate["records"])
        prestate["snapshot_sha256"] = runner.sha256_bytes(
            runner.canonical_bytes(prestate["records"])
        )
        with self.assertRaises(runner.RunnerError):
            validate_synthetic_native_superset(
                missing_prestate["companion"], missing_prestate
            )

        missing_delta = copy.deepcopy(fixture)
        delta = missing_delta["delta"]
        delta["changes"] = delta["changes"][:-1]
        delta["changed_count"] = len(delta["changes"])
        with self.assertRaises(runner.RunnerError):
            validate_synthetic_native_superset(
                missing_delta["companion"], missing_delta
            )

        baseline_drift = copy.deepcopy(fixture)
        baseline_record = baseline_drift["baseline_record"]
        baseline_record["entries"][0]["inode"] += 100_000
        baseline_record["entries_sha256"] = runner.sha256_bytes(
            runner.canonical_bytes(baseline_record["entries"])
        )
        with self.assertRaises(runner.RunnerError) as raised:
            validate_synthetic_native_superset(
                baseline_drift["companion"], baseline_drift
            )
        self.assertEqual(
            raised.exception.code,
            "NATIVE_PRESENTER_BASELINE_METADATA_CHANGED",
        )

    def test_r4_native_superset_rejects_added_metadata_contradictions(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        baseline_inode = next(
            entry["inode"]
            for entry in fixture["baseline_entries"]
            if entry["type"] == "directory"
        )

        def mutate(
            value: dict, field: str, replacement: object
        ) -> None:
            strong = value["strong_scan"]
            record = next(
                entry
                for entry in strong["observed_entries"]
                if entry["path"] == "fixture-presenter.cache"
            )
            record[field] = replacement
            digest = runner.sha256_bytes(
                runner.canonical_bytes(strong["observed_entries"])
            )
            strong["first_entries_sha256"] = digest
            strong["observed_entries_sha256"] = digest
            strong["second_entries_sha256"] = digest

        for field, replacement in (
            ("uid", 1),
            ("gid", 1),
            ("nlink", 2),
            (
                "xattrs",
                [{"name": "user.bad", "sha256": "f" * 64, "size": 1}],
            ),
            ("inode", baseline_inode),
        ):
            with self.subTest(field=field):
                value = copy.deepcopy(fixture["companion"])
                mutate(value, field, replacement)
                with self.assertRaises(runner.RunnerError):
                    validate_synthetic_native_superset(value, fixture)

    def test_r4_native_mount_topology_rejects_malformed_and_stacked(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        roots = runner.expected_build_toolchain_static()["roots"]
        self.assertEqual(
            runner.validate_native_mount_topology(
                fixture["mount_topology"], roots=roots
            ),
            fixture["mount_topology"],
        )
        malformed = copy.deepcopy(fixture["mount_topology"])
        malformed["records"][0]["major_minor"] = "not-a-device"
        malformed["records_sha256"] = runner.sha256_bytes(
            runner.canonical_bytes(malformed["records"])
        )
        with self.assertRaises(runner.RunnerError) as raised:
            runner.validate_native_mount_topology(
                malformed, roots=roots
            )
        self.assertEqual(
            raised.exception.code,
            "NATIVE_MOUNT_TOPOLOGY_EVIDENCE_INVALID",
        )

        metadata = mock.Mock(
            st_ctime_ns=1,
            st_dev=1,
            st_gid=0,
            st_ino=2,
            st_mode=stat.S_IFREG | 0o444,
            st_mtime_ns=1,
            st_nlink=1,
            st_size=0,
            st_uid=0,
        )

        def parse_mountinfo(raw: bytes) -> dict:
            with (
                mock.patch.object(runner.os, "open", return_value=9),
                mock.patch.object(
                    runner.os, "read", side_effect=[raw, b""]
                ),
                mock.patch.object(
                    runner.os, "fstat", return_value=metadata
                ),
                mock.patch.object(runner.os, "close"),
            ):
                return runner.native_mount_topology(
                    {"fixture": "/usr"}
                )

        with self.assertRaises(runner.RunnerError) as raised:
            parse_mountinfo(b"malformed mountinfo\n")
        self.assertEqual(
            raised.exception.code, "NATIVE_MOUNTINFO_INVALID"
        )
        stacked = (
            b"1 1 8:1 / / rw - ext4 /dev/a rw\n"
            b"2 1 8:2 / / rw - ext4 /dev/b rw\n"
        )
        with self.assertRaises(runner.RunnerError) as raised:
            parse_mountinfo(stacked)
        self.assertEqual(
            raised.exception.code, "NATIVE_STACKED_MOUNT_FORBIDDEN"
        )

    def test_r4_native_superset_rejects_first_second_scan_drift(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        second = copy.deepcopy(fixture["observed_entries"])
        second[-1]["uid"] = 1
        with (
            mock.patch.object(
                runner,
                "GENERATED_NATIVE_OUTPUT_RULES",
                fixture["rules"],
            ),
            mock.patch.object(
                runner,
                "expected_native_binding",
                return_value=fixture["expected_binding"],
            ),
            self.assertRaises(runner.RunnerError) as raised,
        ):
            runner.native_presenter_superset_attestation(
                expected_host=fixture["expected_host"],
                expected_closure=fixture["expected_closure"],
                observed_host=fixture["observed_host"],
                observed_closure=fixture["observed_closure"],
                archive_declared_paths=fixture[
                    "archive_declared_paths"
                ],
                audit_paths=fixture["audit_paths"],
                path_prestate=fixture["prestate"],
                path_delta=fixture["delta"],
                presenter_entries=fixture["presenter_entries"],
                presenter_identities=fixture[
                    "presenter_identities"
                ],
                payload_authority=fixture["payload_authority"],
                generated_attestation=fixture[
                    "generated_attestation"
                ],
                baseline_strong_entries=fixture[
                    "baseline_entries"
                ],
                baseline_mount_topology=fixture[
                    "mount_topology"
                ],
                observed_strong_entries=fixture[
                    "observed_entries"
                ],
                observed_second_strong_entries=second,
                observed_mount_topology=fixture[
                    "mount_topology"
                ],
                reattested_at=fixture["immutable_union"][
                    "reattested_at"
                ],
            )
        self.assertEqual(
            raised.exception.code,
            "NATIVE_PRESENTER_DOUBLE_SCAN_MISMATCH",
        )

    def test_r4_generated_output_device_inode_joins_strong_evidence(
        self,
    ) -> None:
        fixture = synthetic_native_superset_fixture()
        with (
            mock.patch.object(
                runner,
                "GENERATED_NATIVE_OUTPUT_RULES",
                fixture["rules"],
            ),
            mock.patch.object(
                runner,
                "expected_native_binding",
                return_value=fixture["expected_binding"],
            ),
            mock.patch.object(
                runner,
                "validate_presenter_native_payload_authority",
                REAL_VALIDATE_PRESENTER_NATIVE_PAYLOAD_AUTHORITY,
            ),
            patch_native_payload_authority_binding(
                fixture["payload_authority"]
            ),
        ):
            self.assertEqual(
                runner.validate_generated_native_output_attestation(
                    fixture["generated_attestation"],
                    fixture["payload_authority"],
                    fixture["presenter_entries"],
                    fixture["presenter_identities"],
                ),
                fixture["generated_attestation"],
            )

        for field in ("device", "inode"):
            with self.subTest(field=field):
                changed = copy.deepcopy(fixture)
                output = changed["generated_attestation"]["records"][0][
                    "output"
                ]
                output[field] += 100_000
                changed["generated_attestation"][
                    "records_sha256"
                ] = runner.sha256_bytes(
                    runner.canonical_bytes(
                        changed["generated_attestation"]["records"]
                    )
                )
                changed["companion"]["presenter"][
                    "generated_attestation_sha256"
                ] = runner.sha256_bytes(
                    runner.canonical_bytes(
                        changed["generated_attestation"]
                    )
                )
                with self.assertRaises(runner.RunnerError):
                    validate_synthetic_native_superset(
                        changed["companion"], changed
                    )

    def test_r4_delta_device_inode_joins_strong_evidence(self) -> None:
        fixture = synthetic_native_superset_fixture()
        for field in ("device", "inode"):
            with self.subTest(field=field):
                changed = copy.deepcopy(fixture)
                change = next(
                    item
                    for item in changed["delta"]["changes"]
                    if item["path"].endswith(
                        "fixture-presenter.cache"
                    )
                )
                change["after"][field] += 100_000
                after_by_path = {
                    item["path"]: copy.deepcopy(item)
                    for item in changed["prestate"]["records"]
                }
                for item in changed["delta"]["changes"]:
                    after_by_path[item["path"]] = copy.deepcopy(
                        item["after"]
                    )
                after_records = [
                    after_by_path[path]
                    for path in changed["audit_paths"]
                ]
                changed["delta"][
                    "after_snapshot_sha256"
                ] = runner.sha256_bytes(
                    runner.canonical_bytes(after_records)
                )
                changed["companion"]["presenter"][
                    "after_snapshot_sha256"
                ] = changed["delta"]["after_snapshot_sha256"]
                changed["companion"]["presenter"][
                    "delta_sha256"
                ] = runner.sha256_bytes(
                    runner.canonical_bytes(changed["delta"])
                )
                with self.assertRaises(runner.RunnerError):
                    validate_synthetic_native_superset(
                        changed["companion"], changed
                    )

    def test_maintainer_environment_path_is_fixed_not_empty(self) -> None:
        self.assertEqual(
            runner.MAINTAINER_SCRIPT_PATH,
            "/usr/sbin:/usr/bin:/sbin:/bin",
        )
        self.assertNotEqual(runner.MAINTAINER_SCRIPT_PATH, "")

    def test_targeted_teardown_uses_recorded_group_only(self) -> None:
        identity = runner.ProcessIdentity(
            pid=123,
            start_ticks=456,
            cgroup_path="/system.slice/expose-llp0151-r4-abcdefgh.service",
            executable="/fixture/bin",
            executable_device=1,
            executable_inode=2,
            executable_sha256="a" * 64,
            process_group=789,
            unit="expose-llp0151-r4-abcdefgh",
        )
        signals: list[tuple[int, int]] = []
        with mock.patch.object(
            runner, "process_identity_matches", side_effect=[True, False]
        ):
            value = runner.targeted_teardown(
                identity,
                kill_fn=lambda group, sig: signals.append((group, sig)),
            )
        self.assertEqual(signals, [(789, runner.signal.SIGTERM)])
        self.assertFalse(value["surviving"])

    def test_presenter_unit_stop_failure_is_not_proven_teardown(self) -> None:
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        failed = subprocess.CompletedProcess(
            (), 1, b"", b"command failed"
        )
        executor = mock.Mock()
        executor.run.side_effect = [
            active,
            okay,
            active,
            active,
            active,
            okay,
            active,
            active,
            active,
            failed,
            failed,
            active,
            active,
            active,
        ]
        with self.assertRaises(runner.RunnerError) as raised:
            runner.stop_presenter_unit(
                executor,
                systemctl=Path("/usr/bin/systemctl"),
                unit="expose-llp0151-r4-abcdefgh",
                cwd=Path("/fixture"),
            )
        self.assertEqual(
            raised.exception.code, "PRESENTER_UNIT_TEARDOWN_FAILED"
        )
        argv = [call.args[0] for call in executor.run.call_args_list]
        self.assertIn(
            [
                "/usr/bin/systemctl",
                "kill",
                "--kill-whom=all",
                "--signal=TERM",
                "expose-llp0151-r4-abcdefgh",
            ],
            argv,
        )
        term_index = argv.index(
            [
                "/usr/bin/systemctl",
                "kill",
                "--kill-whom=all",
                "--signal=TERM",
                "expose-llp0151-r4-abcdefgh",
            ]
        )
        kill_index = argv.index(
            [
                "/usr/bin/systemctl",
                "kill",
                "--kill-whom=all",
                "--signal=KILL",
                "expose-llp0151-r4-abcdefgh",
            ]
        )
        graceful_index = argv.index(
            [
                "/usr/bin/systemctl",
                "stop",
                "expose-llp0151-r4-abcdefgh",
            ]
        )
        self.assertLess(graceful_index, term_index)
        self.assertLess(term_index, kill_index)

    def test_presenter_teardown_accepts_systemd_released_control_group(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        executor = mock.Mock()
        executor.run.side_effect = [active, okay, inactive]
        with mock.patch.object(runner.Path, "exists", return_value=False):
            value = runner.stop_presenter_unit(
                executor,
                systemctl=Path("/usr/bin/systemctl"),
                unit=unit,
                cwd=Path("/fixture"),
            )
        self.assertEqual(value["status"], "PASS")
        self.assertFalse(value["kill_fallback"])
        self.assertFalse(value["cgroup_path_present"])
        self.assertEqual(value["fields"]["ControlGroup"], "")
        self.assertEqual(
            value["cgroup_path"],
            f"/sys/fs/cgroup/system.slice/{unit}.service",
        )

    def test_presenter_teardown_records_present_empty_expected_cgroup(
        self,
    ) -> None:
        unit = "expose-llp0151-r4-abcdefgh"
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\nControlGroup=\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        executor = mock.Mock()
        executor.run.side_effect = [active, okay, inactive]
        with (
            mock.patch.object(
                runner,
                "snapshot_cgroup_members",
                return_value=(True, {".": []}),
            ),
        ):
            value = runner.stop_presenter_unit(
                executor,
                systemctl=Path("/usr/bin/systemctl"),
                unit=unit,
                cwd=Path("/fixture"),
            )
        self.assertTrue(value["cgroup_path_present"])
        self.assertEqual(value["cgroup_members"], {".": []})
        runner.validate_presenter_unit_teardown_record(value, unit=unit)

    def test_presenter_teardown_rejects_wrong_initial_control_group(
        self,
    ) -> None:
        wrong = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/unrelated.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        executor = mock.Mock()
        executor.run.return_value = wrong
        with self.assertRaises(runner.RunnerError) as raised:
            runner.stop_presenter_unit(
                executor,
                systemctl=Path("/usr/bin/systemctl"),
                unit="expose-llp0151-r4-abcdefgh",
                cwd=Path("/fixture"),
            )
        self.assertEqual(
            raised.exception.code, "PRESENTER_UNIT_IDENTITY_UNAVAILABLE"
        )

    def test_presenter_unit_nonempty_final_cgroup_is_fatal(self) -> None:
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        executor = mock.Mock()
        executor.run.side_effect = [
            active,
            okay,
            active,
            active,
            active,
            okay,
            active,
            active,
            active,
            okay,
            okay,
            inactive,
            inactive,
            inactive,
        ]
        with (
            mock.patch.object(
                runner,
                "snapshot_cgroup_members",
                return_value=(True, {".": [123]}),
            ),
        ):
            with self.assertRaises(runner.RunnerError) as raised:
                runner.stop_presenter_unit(
                    executor,
                    systemctl=Path("/usr/bin/systemctl"),
                    unit="expose-llp0151-r4-abcdefgh",
                    cwd=Path("/fixture"),
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_UNIT_TEARDOWN_FAILED"
        )
        argv = [call.args[0] for call in executor.run.call_args_list]
        self.assertIn(
            [
                "/usr/bin/systemctl",
                "kill",
                "--kill-whom=all",
                "--signal=KILL",
                "expose-llp0151-r4-abcdefgh",
            ],
            argv,
        )

    def test_presenter_unit_failed_stop_can_recover_via_term_kill(self) -> None:
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        failed = subprocess.CompletedProcess(
            (), 1, b"", b"stop failed"
        )
        executor = mock.Mock()
        executor.run.side_effect = [
            active,
            failed,
            active,
            active,
            active,
            okay,
            active,
            active,
            active,
            okay,
            okay,
            inactive,
        ]
        value = runner.stop_presenter_unit(
            executor,
            systemctl=Path("/usr/bin/systemctl"),
            unit="expose-llp0151-r4-abcdefgh",
            cwd=Path("/fixture"),
        )
        self.assertEqual(value["status"], "PASS")
        self.assertTrue(value["kill_fallback"])

    def test_presenter_unit_stop_timeout_still_runs_term_kill(self) -> None:
        active = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=active\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=123\nSubState=running\n"
            ),
            stderr=b"",
        )
        inactive = subprocess.CompletedProcess(
            (),
            0,
            stdout=(
                b"ActiveState=inactive\n"
                b"ControlGroup=/system.slice/expose-llp0151-r4-abcdefgh.service\n"
                b"MainPID=0\nSubState=dead\n"
            ),
            stderr=b"",
        )
        okay = subprocess.CompletedProcess((), 0, b"", b"")
        executor = mock.Mock()
        executor.run.side_effect = [
            active,
            subprocess.TimeoutExpired(["systemctl", "stop"], 30),
            active,
            active,
            active,
            okay,
            active,
            active,
            active,
            okay,
            okay,
            inactive,
        ]
        value = runner.stop_presenter_unit(
            executor,
            systemctl=Path("/usr/bin/systemctl"),
            unit="expose-llp0151-r4-abcdefgh",
            cwd=Path("/fixture"),
        )
        self.assertEqual(value["status"], "PASS")
        self.assertTrue(value["kill_fallback"])
        self.assertEqual(
            value["control_errors"][0]["operation"], "graceful-stop"
        )

    def test_mutable_root_cleanup_is_inode_guarded_and_complete(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            roots = tuple(parent / name for name in ("work", "cargo", "target"))
            for path in roots:
                path.mkdir(mode=0o700)
                (path / "fixture").write_text("mutable", encoding="utf-8")
            identities = runner.mutable_root_identities(
                roots, owner_uid=os.getuid(), owner_gid=os.getgid()
            )
            result = runner.cleanup_mutable_roots(identities)
            self.assertEqual(result["status"], "PASS")
            self.assertTrue(all(not path.exists() for path in roots))

    def test_mutable_root_cleanup_rejects_swapped_inode(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            root = parent / "work"
            root.mkdir(mode=0o700)
            identities = runner.mutable_root_identities(
                (root,), owner_uid=os.getuid(), owner_gid=os.getgid()
            )
            original = parent / "original"
            root.rename(original)
            root.mkdir(mode=0o700)
            with self.assertRaises(runner.RunnerError) as raised:
                runner.cleanup_mutable_roots(identities)
            self.assertEqual(
                raised.exception.code,
                "MUTABLE_ROOT_CLEANUP_TARGET_INVALID",
            )
            self.assertTrue(root.is_dir())

    def test_materialization_failures_cleanup_every_recorded_stage(
        self,
    ) -> None:
        for failure_kind, failure_index in (
            ("mkdir", 1),
            ("mkdir", 2),
            ("mkdir", 3),
            ("write", 1),
            ("write", 2),
            ("write", 3),
            ("render", 1),
            ("identity", 1),
        ):
            with self.subTest(
                failure_kind=failure_kind,
                failure_index=failure_index,
            ), tempfile.TemporaryDirectory() as directory:
                parent = Path(directory).resolve()
                roots = (
                    parent / "workspace",
                    parent / "cargo-home",
                    parent / "target",
                )
                original_mkdir = runner.Path.mkdir
                mkdir_calls = 0

                def maybe_mkdir(path, *args, **kwargs):
                    nonlocal mkdir_calls
                    if path in roots:
                        mkdir_calls += 1
                        if (
                            failure_kind == "mkdir"
                            and mkdir_calls == failure_index
                        ):
                            raise OSError("injected mkdir failure")
                    return original_mkdir(path, *args, **kwargs)

                original_write = runner.acquire.write_file_durable
                write_calls = 0

                def maybe_write(path, raw, *args, **kwargs):
                    nonlocal write_calls
                    write_calls += 1
                    if (
                        failure_kind == "write"
                        and write_calls == failure_index
                    ):
                        raise OSError("injected population failure")
                    return original_write(path, raw, *args, **kwargs)

                render = (
                    mock.Mock(side_effect=OSError("injected render failure"))
                    if failure_kind == "render"
                    else mock.Mock(
                        wraps=runner.acquire.render_template
                    )
                )
                identity_capture = (
                    mock.Mock(
                        side_effect=OSError(
                            "injected identity capture failure"
                        )
                    )
                    if failure_kind == "identity"
                    else mock.Mock(
                        wraps=runner.mutable_root_identities
                    )
                )
                with (
                    mock.patch.object(
                        runner.Path, "mkdir", new=maybe_mkdir
                    ),
                    mock.patch.object(
                        runner.acquire,
                        "write_file_durable",
                        new=maybe_write,
                    ),
                    mock.patch.object(
                        runner.acquire, "render_template", render
                    ),
                    mock.patch.object(
                        runner,
                        "mutable_root_identities",
                        identity_capture,
                    ),
                ):
                    with self.assertRaises(BaseException):
                        runner.materialize_workspace(
                            runner.REPOSITORY_ROOT,
                            parent / "exact",
                            parent / "cargo-cas",
                            roots[0],
                            roots[1],
                            roots[2],
                            os.getuid(),
                            os.getgid(),
                        )
                self.assertTrue(all(not path.exists() for path in roots))

    def test_post_mkdir_pre_identity_failure_is_unproven_and_unfinalized(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            parent = Path(directory).resolve()
            roots = (
                parent / "workspace",
                parent / "cargo-home",
                parent / "target",
            )
            original_open = runner.os.open

            def fail_first_root(path, flags, *args, **kwargs):
                if Path(path) == roots[0]:
                    raise OSError("injected post-mkdir identity failure")
                return original_open(path, flags, *args, **kwargs)

            with mock.patch.object(
                runner.os, "open", side_effect=fail_first_root
            ):
                with self.assertRaises(runner.RunnerError) as raised:
                    runner.materialize_workspace(
                        runner.REPOSITORY_ROOT,
                        parent / "exact",
                        parent / "cargo-cas",
                        roots[0],
                        roots[1],
                        roots[2],
                        os.getuid(),
                        os.getgid(),
                    )
            self.assertEqual(
                raised.exception.code,
                "MUTABLE_ROOT_MATERIALIZATION_CLEANUP_UNPROVEN",
            )
            self.assertTrue(roots[0].is_dir())
            evidence_path = parent / "evidence"
            evidence = create_evidence(
                evidence_path, started_record()
            )
            status, _ = runner.finalize_execute_run_failure(
                evidence=evidence,
                evidence_path=evidence_path,
                error=raised.exception,
                expected_expose_commit=FIXTURE_EXPOSE_COMMIT,
                cleanup_failures=[
                    {"mutable_root_cleanup_unproven": True}
                ],
            )
            self.assertEqual(status, 4)
            self.assertFalse((evidence_path / "run-complete").exists())
            self.assertFalse((evidence_path / "SHA256SUMS").exists())

    def test_root_overlap_rejects_prefix_ancestor(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            child = root / "child"
            child.mkdir()
            with self.assertRaises(runner.RunnerError) as raised:
                runner.admit_nonoverlap({"source": root, "evidence": child})
            self.assertEqual(raised.exception.code, "ROOT_OVERLAP")

    def test_presenter_payload_rejects_extra_directory_before_hashing(self) -> None:
        entry = mock.Mock()
        entry.name = "unexpected-directory"
        entry.is_file.return_value = False
        with mock.patch.object(runner.os, "scandir", return_value=[entry]):
            with self.assertRaises(runner.RunnerError) as raised:
                runner.verify_presenter_payload(
                    (),
                    Path("/fixture/debs"),
                    Path("/usr/bin/dpkg-deb"),
                    mock.Mock(),
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_PAYLOAD_NONREGULAR_ENTRY"
        )

    def test_presenter_payload_rejects_removed_manifest_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entries = presenter_payload_fixture(root)
            (root / entries[17].filename).unlink()
            executor = mock.Mock()
            with self.assertRaises(runner.RunnerError) as raised:
                runner.verify_presenter_payload(
                    entries, root, Path("/usr/bin/dpkg-deb"), executor
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_PAYLOAD_SET_MISMATCH"
        )
        executor.run.assert_not_called()

    def test_presenter_payload_rejects_tampered_deb_byte(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entries = presenter_payload_fixture(root)
            target = root / entries[0].filename
            raw = bytearray(target.read_bytes())
            raw[0] ^= 1
            target.write_bytes(raw)
            executor = mock.Mock()
            with self.assertRaises(runner.RunnerError) as raised:
                runner.verify_presenter_payload(
                    entries, root, Path("/usr/bin/dpkg-deb"), executor
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_PACKAGE_IDENTITY_MISMATCH"
        )
        executor.run.assert_not_called()

    def test_dpkg_deb_call_sites_use_only_fixed_presenter_helper_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry = single_presenter_entry(root)
            field_executor = mock.Mock()
            field_executor.run.return_value = mock.Mock(
                returncode=0,
                stdout=(
                    b"Package: fixture\n"
                    b"Version: 1.0\n"
                    b"Architecture: amd64\n"
                ),
                stderr=b"",
            )
            runner.verify_presenter_payload(
                (entry,),
                root,
                Path("/usr/bin/dpkg-deb"),
                field_executor,
            )
            self.assertEqual(
                field_executor.run.call_args.kwargs["environment"],
                runner.presenter_helper_environment(),
            )

            contents_executor = mock.Mock()
            contents_executor.run.return_value = mock.Mock(
                returncode=0,
                stdout=(
                    b"-rw-r--r-- root/root 0 2026-01-01 00:00 "
                    b"./usr/share/fixture\n"
                ),
                stderr=b"",
            )
            self.assertEqual(
                runner.presenter_declared_path_union(
                    (entry,),
                    root,
                    Path("/usr/bin/dpkg-deb"),
                    contents_executor,
                ),
                ("/usr/share/fixture",),
            )
            self.assertEqual(
                contents_executor.run.call_args.kwargs["environment"],
                runner.presenter_helper_environment(),
            )
            self.assertEqual(
                runner.presenter_helper_environment(),
                {
                    "LANG": "C",
                    "LC_ALL": "C",
                    "PATH": runner.PRESENTER_HELPER_PATH,
                },
            )

    def test_real_dpkg_helper_fixture_accepts_tar_and_rm(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deb_root = root / "debs"
            deb_root.mkdir()
            entry = single_presenter_entry(deb_root)
            helper_root = root / "helpers"
            helper_root.mkdir()
            write_fake_presenter_helper(helper_root / "tar")
            write_fake_presenter_helper(helper_root / "rm")
            dpkg_deb = root / "dpkg-deb"
            write_fake_dpkg_deb(dpkg_deb)
            with mock.patch.object(
                runner, "PRESENTER_HELPER_PATH", str(helper_root)
            ):
                identities_value = runner.verify_presenter_payload(
                    (entry,),
                    deb_root,
                    dpkg_deb,
                    runner.CommandExecutor(),
                )
                contents = runner.presenter_declared_path_union(
                    (entry,),
                    deb_root,
                    dpkg_deb,
                    runner.CommandExecutor(),
                )
            self.assertEqual(
                identities_value,
                (
                    runner.PackageIdentity(
                        package="fixture",
                        version="1.0",
                        architecture="amd64",
                        filename=entry.filename,
                    ),
                ),
            )
            self.assertEqual(contents, ("/usr/share/fixture",))

    def test_real_dpkg_field_fixture_rejects_missing_tar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deb_root = root / "debs"
            deb_root.mkdir()
            entry = single_presenter_entry(deb_root)
            helper_root = root / "helpers"
            helper_root.mkdir()
            write_fake_presenter_helper(helper_root / "rm")
            dpkg_deb = root / "dpkg-deb"
            write_fake_dpkg_deb(dpkg_deb)
            with (
                mock.patch.object(
                    runner, "PRESENTER_HELPER_PATH", str(helper_root)
                ),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.verify_presenter_payload(
                    (entry,),
                    deb_root,
                    dpkg_deb,
                    runner.CommandExecutor(),
                )
        self.assertEqual(raised.exception.code, "DEB_CONTROL_READ_FAILED")

    def test_real_dpkg_field_fixture_rejects_missing_rm(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deb_root = root / "debs"
            deb_root.mkdir()
            entry = single_presenter_entry(deb_root)
            helper_root = root / "helpers"
            helper_root.mkdir()
            write_fake_presenter_helper(helper_root / "tar")
            dpkg_deb = root / "dpkg-deb"
            write_fake_dpkg_deb(dpkg_deb)
            with (
                mock.patch.object(
                    runner, "PRESENTER_HELPER_PATH", str(helper_root)
                ),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.verify_presenter_payload(
                    (entry,),
                    deb_root,
                    dpkg_deb,
                    runner.CommandExecutor(),
                )
        self.assertEqual(raised.exception.code, "DEB_CONTROL_READ_FAILED")

    def test_real_dpkg_contents_fixture_rejects_missing_tar(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deb_root = root / "debs"
            deb_root.mkdir()
            entry = single_presenter_entry(deb_root)
            helper_root = root / "helpers"
            helper_root.mkdir()
            write_fake_presenter_helper(helper_root / "rm")
            dpkg_deb = root / "dpkg-deb"
            write_fake_dpkg_deb(dpkg_deb)
            with (
                mock.patch.object(
                    runner, "PRESENTER_HELPER_PATH", str(helper_root)
                ),
                self.assertRaises(runner.RunnerError) as raised,
            ):
                runner.presenter_declared_path_union(
                    (entry,),
                    deb_root,
                    dpkg_deb,
                    runner.CommandExecutor(),
                )
        self.assertEqual(
            raised.exception.code, "PRESENTER_CONTENTS_READ_FAILED"
        )

    def test_presenter_helper_evidence_precedes_control_and_apt(self) -> None:
        source = (ROOT / "developer_runner.py").read_text(encoding="utf-8")
        helper_evidence = source.index(
            '"presenter-helper-environment.v1.json"'
        )
        control_probe = source.index(
            "presenter_control = unit_executor.execute"
        )
        control_gate = source.index(
            "presenter_control.returncode == 0"
        )
        declared_path_gate = source.index(
            "presenter_declared_paths = ("
        )
        apt_simulation = source.index(
            'unit=transaction_unit(transaction, "apt-simulate")'
        )
        self.assertLess(helper_evidence, control_probe)
        self.assertLess(control_probe, control_gate)
        self.assertLess(control_gate, declared_path_gate)
        self.assertLess(declared_path_gate, apt_simulation)
        self.assertFalse(runner.NONCREDIT_FIELDS["complete_exec_set_observed"])
        self.assertFalse(runner.NONCREDIT_FIELDS["complete_read_set_observed"])
        self.assertFalse(
            runner.NONCREDIT_FIELDS["llp_0143_credited_admission"]
        )

    def test_presenter_control_rejects_duplicate_package_identity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entries = presenter_payload_fixture(root)
            executor = mock.Mock()
            executor.run.return_value = mock.Mock(
                returncode=0,
                stdout=b"Package: duplicate\nVersion: 1\nArchitecture: amd64\n",
                stderr=b"",
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.verify_presenter_payload(
                    entries, root, Path("/usr/bin/dpkg-deb"), executor
                )
        self.assertEqual(
            raised.exception.code, "DEB_CONTROL_IDENTITY_DUPLICATE"
        )
        self.assertEqual(
            executor.run.call_count, runner.PRESENTER_ENTRY_COUNT
        )

    def test_apt_policy_rejects_enabled_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            policy = apt_policy_paths(root)
            materialize_apt_policy_fixture(policy)
            policy.sources.write_text(
                "deb http://example.invalid stable main\n"
            )
            with self.assertRaises(runner.RunnerError) as raised:
                runner.validate_apt_policy(policy)
        self.assertEqual(
            raised.exception.code, "APT_POLICY_FILE_CHANGED"
        )


if __name__ == "__main__":
    unittest.main()
