#!/usr/bin/python3.12 -IS
"""Fail-closed recovery for the admitted LLP 0151 R4 selection-only failure.

This file is an authored candidate, not a live-run authorization.  Its
``preflight`` is observation-only on both success and failure; it proves but
never changes the already-retained quarantine.  ``repair`` leaves the five
ambient package-manager units stopped and the exact policy-rc.d deny inode
installed.  ``finalize`` is a separate transaction which accepts only
terminal evidence from an exact successful repair.

The one admitted repair mutation is:

    /usr/bin/dpkg --no-triggers --set-selections

with the exact inverse selection bytes supplied on a write-sealed memfd while
an independently held dpkg frontend lock remains live.  No APT transaction,
package remove/configure operation, maintainer script, or trigger execution is
part of this recovery.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import select
import selectors
import shlex
import signal
import stat
import sys
import time
import traceback
from typing import Any, Iterable, Mapping, Sequence


RESTORE_PARENT = Path("/var/lib/expose-llp0151-r4-restore")
FAILURE_ROOT = (
    RESTORE_PARENT
    / "20260728T042418Z-c1eaa35d16d0688e-execute"
)
FAILURE_LAUNCHER_STEM = (
    "launcher-20260728t042418z-c1eaa35d16d0688e-execute"
)
FAILURE_RESULT = (
    RESTORE_PARENT / f"{FAILURE_LAUNCHER_STEM}-result.v1.json"
)
FAILURE_INTENT = (
    RESTORE_PARENT / f"{FAILURE_LAUNCHER_STEM}-intent.v1.json"
)
FAILURE_RESULT_SHA256 = (
    "ec9265288c6e6db24537fe2442111c938f69e4811e39bdde392dabe3d4a0b063"
)
FAILURE_RESULT_SIZE = 8_926
FAILURE_INTENT_SHA256 = (
    "c607d4ba8ede6c87fd83ecc419b89a98cd03b3ce4df4364cdc132f6433366e82"
)
FAILURE_INTENT_SIZE = 6_193
FAILURE_CONTROLLER_SHA256 = (
    "52eedd7558e86d2328214e20c09d3ee7852912947d3ec3de4768480a1bef6f00"
)
FAILURE_LAUNCHER_SHA256 = (
    "ae14f1d676a0a1bae75861d9012ed9b86890c4bb61a41b938ba479d583ce5ef3"
)
FAILURE_UNIT = (
    "expose-llp0151-r4-restore-c1eaa35d16d0688e-execute.service"
)
FAILURE_CONTROLLER_RECORD_SHA256 = (
    "14dcfb82c8ddef8b670b1e422c6090c3ea460303d203d4ad7e9d9e95d3e7dc68"
)
FAILURE_CONTROLLER_RECORD_SIZE = 1_774
FAILURE_REMOVE_ARMED_SHA256 = (
    "66ef6f0b0cbec0af848e5617f29958b74b756fd343c73fca932f381f8dd04ec0"
)
FAILURE_REMOVE_ARMED_SIZE = 3_506
FAILURE_PRIMARY_SHA256 = (
    "3c9f15d4fe6dac89d12b91aae8d3a14dd0d3ede422abad883f2aff018b06d25d"
)
FAILURE_PRIMARY_SIZE = 649

CURRENT_QUERY_SHA256 = (
    "28a00a026dfaab78ba2468becc45708571e80851a9588d72660fe84f481a5cd3"
)
TARGET_QUERY_SHA256 = (
    "7861f596b503c8e2570aa8573f4b7efdf93332ae84de4d0b4097229a64356e21"
)
DEINSTALL_SELECTION_SIZE = 4_576
DEINSTALL_SELECTION_SHA256 = (
    "25dfc33c9981d32c43c398f732ec17848e803ddc6d9b4ef066ccf7cce147333a"
)
INVERSE_SELECTION_SIZE = 4_258
INVERSE_SELECTION_SHA256 = (
    "7c874c3469813c5e03b05edd1b430e6558c7d4da9b09aed52faa94513681860c"
)
PACKAGE_NAMES_SIZE = 2_078
PACKAGE_NAMES_SHA256 = (
    "4c84d702e512532b1fc4f87a3069512d2ab56345a273940a386c1656cb1d9c0c"
)

CURRENT_STATUS_SIZE = 1_013_108
CURRENT_STATUS_SHA256 = (
    "2bb399f0c01cfcfe41449b7a5c54a260d5bb0a06d873b5fa2e5680f64c4bd708"
)
ORIGINAL_STATUS_OLD_SIZE = 1_012_790
ORIGINAL_STATUS_OLD_SHA256 = (
    "066f6e8c30fa69753de106c029e329fd025a60f0c3da2fad3d7089ccdd2eea72"
)
REPAIRED_STATUS_SIZE = 1_012_790
REPAIRED_STATUS_SHA256 = (
    "ef9124ceffe54fd99ee078a7d0a7f134495468f1bb211a569eaf528a6589fe82"
)

EXTENDED_STATES_SIZE = 38_776
EXTENDED_STATES_SHA256 = (
    "4ff822e7c7f280d27cfbbe577a849cab7338701295196396822ca694575d333c"
)
EXPECTED_MANUAL_COUNT = 357
EXPECTED_AUTOMATIC_COUNT = 617
FAILURE_APT_AUTO_SIZE = 9_160
FAILURE_APT_AUTO_SHA256 = (
    "c438ffe73a91c9f4b898473b9e623a8d4dda412700fddd75d9c62dcb244afeac"
)
FAILURE_APT_MANUAL_SIZE = 4_184
FAILURE_APT_MANUAL_SHA256 = (
    "53b5ae521b4b1348a103a20d6b0ca04a5fa805ef6dfef07dda84dd29d9d47694"
)

R3_PATH_PRESTATE = Path(
    "/home/ccheever/expose-build/llp0151-r3/20260727T095012Z/"
    "evidence/presenter-path-prestate.v1.json"
)
R3_PATH_PRESTATE_FILE_SHA256 = (
    "a9d34c42333d7a2801be876d4a7b0e3a5afd0f57bfc54b1e19f43eaf5941896b"
)
R3_PATH_PRESTATE_RECORD_SHA256 = (
    "fdb80a6d11ea4185dd08fc3d93e6fea25568fc35975df215162d04757652498b"
)
CURRENT_PATH_SNAPSHOT_SHA256 = (
    "bce7f2ea013a164eaa979bd52f4103acd5bfeabd45b107bf200699a43bcaf69f"
)
CURRENT_PATH_COUNT = 17_354

POLICY_SOURCE = RESTORE_PARENT / "policy-rc.d"
POLICY_TARGET = Path("/usr/sbin/policy-rc.d")
POLICY_HOLD = Path("/usr/sbin/.expose-llp0151-r4-policy-rc.d-held")
POLICY_RAW = b"#!/bin/sh\nexit 101\n"
POLICY_SHA256 = (
    "c2bcd9decf63ff2c0d9f473f38bc3607900530aad80f99139855d56678456230"
)
POLICY_SOURCE_DEVICE = 66_308
POLICY_SOURCE_INODE = 83_174_190
POLICY_TARGET_DEVICE = 66_308
POLICY_TARGET_INODE = 52_172_893

UNINCORP_PATH = Path("/var/lib/dpkg/triggers/Unincorp")
UNINCORP_DEVICE = 66_308
UNINCORP_INODE = 82_578_130
UNINCORP_MTIME_NS = 1_784_349_643_175_488_314

DPKG_STATUS = Path("/var/lib/dpkg/status")
DPKG_STATUS_OLD = Path("/var/lib/dpkg/status-old")
DPKG_ADMIN = Path("/var/lib/dpkg")
DPKG_UPDATES = Path("/var/lib/dpkg/updates")
EXTENDED_STATES = Path("/var/lib/apt/extended_states")
LOCK_PATHS = (
    Path("/var/lib/dpkg/lock-frontend"),
    Path("/var/lib/dpkg/lock"),
    Path("/var/lib/apt/lists/lock"),
    Path("/var/cache/apt/archives/lock"),
)
FRONTEND_LOCK_PATH = LOCK_PATHS[0]

PACKAGE_UNITS = (
    "apt-daily.service",
    "apt-daily.timer",
    "apt-daily-upgrade.service",
    "apt-daily-upgrade.timer",
    "unattended-upgrades.service",
)
QUARANTINE_SERVICE_STATES = {
    "apt-daily.service": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "static",
    },
    "apt-daily.timer": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "enabled",
    },
    "apt-daily-upgrade.service": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "static",
    },
    "apt-daily-upgrade.timer": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "enabled",
    },
    "unattended-upgrades.service": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "enabled",
    },
}
FINAL_SERVICE_STATES = {
    "apt-daily.service": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "static",
    },
    "apt-daily.timer": {
        "ActiveState": "active",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "waiting",
        "UnitFileState": "enabled",
    },
    "apt-daily-upgrade.service": {
        "ActiveState": "inactive",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "dead",
        "UnitFileState": "static",
    },
    "apt-daily-upgrade.timer": {
        "ActiveState": "active",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "waiting",
        "UnitFileState": "enabled",
    },
    "unattended-upgrades.service": {
        "ActiveState": "active",
        "Job": "",
        "LoadState": "loaded",
        "SubState": "running",
        "UnitFileState": "enabled",
    },
}
FINAL_START_ORDER = (
    "unattended-upgrades.service",
    "apt-daily.timer",
    "apt-daily-upgrade.timer",
)
FINAL_UNLINK_BLOCKED_SIGNALS = frozenset(
    value
    for value in signal.valid_signals()
    if value not in {signal.SIGKILL, signal.SIGSTOP}
)
MEMFD_REQUIRED_SEALS = (
    getattr(fcntl, "F_SEAL_SEAL", 0x0001)
    | getattr(fcntl, "F_SEAL_SHRINK", 0x0002)
    | getattr(fcntl, "F_SEAL_GROW", 0x0004)
    | getattr(fcntl, "F_SEAL_WRITE", 0x0008)
)

PYTHON_PATH = Path("/usr/bin/python3.12")
PINNED_EXECUTABLES = {
    "/usr/bin/python3.12": {
        "size": 8_020_928,
        "sha256": (
            "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118"
        ),
    },
    "/usr/bin/dpkg": {
        "size": 318_176,
        "sha256": (
            "567180a568ad6af680314fdcb4d963246985e682b28a9e8fafed8b09abbd50af"
        ),
    },
    "/usr/bin/dpkg-query": {
        "size": 137_792,
        "sha256": (
            "cc2a19017c37132e4ad46c1fbddea6472262d0a62a0b8585c383706c20005ea1"
        ),
    },
    "/usr/bin/apt-mark": {
        "size": 55_776,
        "sha256": (
            "6a31af1ed4932f7cb34e64bc6c9ab67b566db96dd478be0eaf96402666687635"
        ),
    },
    "/usr/bin/systemctl": {
        "size": 1_501_304,
        "sha256": (
            "7ba82b5ba146759c710e1b80fadaa3fdbc0f9b85c8fb2c8c3196b7b1a0037ef8"
        ),
    },
}

QUERY_ARGV = (
    "/usr/bin/dpkg-query",
    "--show",
    (
        "--showformat=${binary:Package}\\t${Version}\\t"
        "${Architecture}\\t${db:Status-Abbrev}\\n"
    ),
)
TRIGGER_QUERY_ARGV = (
    "/usr/bin/dpkg-query",
    "--show",
    (
        "--showformat=${binary:Package}\\t${db:Status-Abbrev}\\t"
        "${Triggers-Pending}\\t${Triggers-Awaited}\\n"
    ),
)
MUTATION_ARGV = (
    "/usr/bin/dpkg",
    "--no-triggers",
    "--set-selections",
)
AUDIT_ARGV = ("/usr/bin/dpkg", "--audit")
BASE_ENVIRONMENT = {
    "APT_CONFIG": "/dev/null",
    "DEBIAN_FRONTEND": "noninteractive",
    "HOME": "/root",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "TZ": "UTC",
}
DPKG_LOCKED_ENVIRONMENT = {
    **BASE_ENVIRONMENT,
    "DPKG_FRONTEND_LOCKED": "true",
}

PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]*$")
ARCH_RE = re.compile(r"^(?:all|amd64)$")
STATUS_RE = re.compile(r"^[a-z? ][a-z? ][a-z? ]$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
EVIDENCE_BASENAME_RE = re.compile(
    r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}-"
    r"(?:preflight|repair|finalize)$"
)
MAX_FILE_BYTES = 512 * 1024 * 1024
MAX_OUTPUT_BYTES = 64 * 1024 * 1024
MAX_JSON_BYTES = 64 * 1024 * 1024
MAX_PROC_LOCKS_BYTES = 16 * 1024 * 1024
MAX_XATTR_VALUE_BYTES = 1024 * 1024
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


class RecoveryError(RuntimeError):
    """A contract failure which must not be weakened into a warning."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RecoveryError(message)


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


def stable_stat_tuple(metadata: os.stat_result) -> tuple[int, ...]:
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


def read_stable_regular(
    path: Path,
    *,
    maximum: int = MAX_FILE_BYTES,
) -> tuple[bytes, os.stat_result, tuple[str, ...]]:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode) and before.st_size <= maximum,
            f"{path}: regular-file identity differs",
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
            and stable_stat_tuple(before) == stable_stat_tuple(after),
            f"{path}: short or unstable same-fd read",
        )
        xattrs = tuple(sorted(os.listxattr(descriptor)))
    finally:
        os.close(descriptor)
    locator = path.lstat()
    require(
        stable_stat_tuple(locator) == stable_stat_tuple(after),
        f"{path}: locator changed across same-fd read",
    )
    return raw, after, xattrs


def file_identity(
    path: Path,
    *,
    maximum: int = MAX_FILE_BYTES,
) -> dict[str, Any]:
    raw, metadata, xattrs = read_stable_regular(path, maximum=maximum)
    return {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "mtime_ns": metadata.st_mtime_ns,
        "nlink": metadata.st_nlink,
        "path": str(path),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
        "uid": metadata.st_uid,
        "xattrs": list(xattrs),
    }


def read_canonical_json(path: Path) -> tuple[Any, bytes]:
    raw, _, _ = read_stable_regular(path, maximum=MAX_JSON_BYTES)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecoveryError(f"{path}: invalid JSON: {exc}") from exc
    require(canonical_bytes(value) == raw, f"{path}: JSON is not canonical")
    return value, raw


def read_protected_canonical_json(path: Path) -> tuple[Any, bytes]:
    raw, metadata, xattrs = read_stable_regular(
        path,
        maximum=MAX_JSON_BYTES,
    )
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecoveryError(f"{path}: invalid protected JSON: {exc}") from exc
    require(
        canonical_bytes(value) == raw
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o600
        and metadata.st_nlink == 1
        and xattrs == (),
        f"{path}: protected JSON identity differs",
    )
    return value, raw


def read_exact_canonical_json(
    path: Path,
    *,
    size: int,
    sha256: str,
) -> tuple[Any, bytes]:
    raw, metadata, xattrs = read_stable_regular(path, maximum=size)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecoveryError(f"{path}: invalid exact JSON: {exc}") from exc
    require(
        canonical_bytes(value) == raw
        and len(raw) == size
        and sha256_bytes(raw) == sha256
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o600
        and metadata.st_nlink == 1
        and xattrs == (),
        f"{path}: exact JSON identity differs",
    )
    return value, raw


def validate_protected_directory(path: Path, *, mode: int = 0o700) -> None:
    require(path.is_absolute(), f"{path}: expected absolute path")
    current = Path("/")
    for part in path.parts[1:]:
        current = current / part
        metadata = current.lstat()
        require(
            stat.S_ISDIR(metadata.st_mode)
            and not current.is_symlink()
            and metadata.st_uid == 0
            and metadata.st_gid == 0
            and (
                current != path
                or stat.S_IMODE(metadata.st_mode) == mode
            )
            and (
                current == Path("/")
                or stat.S_IMODE(metadata.st_mode) & 0o022 == 0
            ),
            f"{current}: protected directory chain differs",
        )


def parse_query(raw: bytes) -> tuple[list[dict[str, str]], dict[str, int]]:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "dpkg query framing differs",
    )
    try:
        lines = raw.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise RecoveryError("dpkg query is not UTF-8") from exc
    rows: list[dict[str, str]] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}
    for line in lines:
        fields = line.split("\t")
        require(len(fields) == 4, "dpkg query row field count differs")
        binary_package, version, architecture, status_value = fields
        if ":" in binary_package:
            package_fields = binary_package.split(":")
            require(
                len(package_fields) == 2
                and package_fields[1] == architecture,
                "dpkg binary package architecture differs",
            )
            package = package_fields[0]
        else:
            package = binary_package
        identity = f"{package}:{architecture}"
        require(
            PACKAGE_RE.fullmatch(package) is not None
            and ARCH_RE.fullmatch(architecture) is not None
            and version
            and all("!" <= char <= "~" for char in version)
            and STATUS_RE.fullmatch(status_value) is not None
            and identity not in seen,
            "dpkg query record differs",
        )
        seen.add(identity)
        counts[status_value] = counts.get(status_value, 0) + 1
        rows.append(
            {
                "architecture": architecture,
                "binary_package": binary_package,
                "identity": identity,
                "package": package,
                "status": status_value,
                "version": version,
            }
        )
    require(rows, "dpkg query is empty")
    return rows, counts


def query_bytes(rows: Sequence[Mapping[str, str]]) -> bytes:
    return b"".join(
        (
            f"{row['binary_package']}\t{row['version']}\t"
            f"{row['architecture']}\t{row['status']}\n"
        ).encode("utf-8")
        for row in rows
    )


@dataclasses.dataclass(frozen=True)
class SelectionContract:
    identities: tuple[str, ...]
    inverse: bytes
    names: tuple[str, ...]
    target_query: bytes


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Recovery is the
# exact inverse of the one admitted selection write, not a package repair.
def derive_selection_contract(
    deinstall_raw: bytes,
    query_raw: bytes,
    *,
    state: str,
) -> SelectionContract:
    require(
        len(deinstall_raw) == DEINSTALL_SELECTION_SIZE
        and sha256_bytes(deinstall_raw) == DEINSTALL_SELECTION_SHA256
        and deinstall_raw.endswith(b"\n")
        and b"\0" not in deinstall_raw
        and b"\r" not in deinstall_raw,
        "admitted deinstall selection evidence differs",
    )
    try:
        lines = deinstall_raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise RecoveryError("selection evidence is not ASCII") from exc
    identities: list[str] = []
    for line in lines:
        fields = line.split(" ")
        require(
            len(fields) == 2
            and fields[1] == "deinstall"
            and ":" in fields[0],
            "deinstall selection row differs",
        )
        package, architecture = fields[0].rsplit(":", 1)
        require(
            PACKAGE_RE.fullmatch(package) is not None
            and ARCH_RE.fullmatch(architecture) is not None,
            "deinstall selection identity differs",
        )
        identities.append(fields[0])
    require(
        len(identities) == len(set(identities)) == 159,
        "selection evidence is not the exact 159 identity set",
    )
    inverse = b"".join(
        identity.encode("ascii") + b" install\n"
        for identity in identities
    )
    require(
        len(inverse) == INVERSE_SELECTION_SIZE
        and sha256_bytes(inverse) == INVERSE_SELECTION_SHA256,
        "derived inverse selection bytes differ",
    )
    names = tuple(sorted(identity.rsplit(":", 1)[0] for identity in identities))
    names_raw = ("\n".join(names) + "\n").encode("ascii")
    require(
        len(names) == len(set(names)) == 159
        and len(names_raw) == PACKAGE_NAMES_SIZE
        and sha256_bytes(names_raw) == PACKAGE_NAMES_SHA256,
        "selection package-name authority differs",
    )
    rows, counts = parse_query(query_raw)
    by_identity = {row["identity"]: row for row in rows}
    require(
        set(identities) <= set(by_identity),
        "selection identities are absent from current dpkg query",
    )
    expected_selection_status = "ri " if state == "dirty" else "ii "
    require(
        state in {"dirty", "repaired"}
        and all(
            by_identity[identity]["status"] == expected_selection_status
            for identity in identities
        ),
        "selection identity status partition differs",
    )
    target_rows: list[dict[str, str]] = []
    selected = set(identities)
    for row in rows:
        copied = dict(row)
        if row["identity"] in selected:
            copied["status"] = "ii "
        target_rows.append(copied)
    target = query_bytes(target_rows)
    require(
        sha256_bytes(target) == TARGET_QUERY_SHA256,
        "derived target dpkg query differs",
    )
    if state == "dirty":
        require(
            sha256_bytes(query_raw) == CURRENT_QUERY_SHA256
            and counts == {"ii ": 815, "rc ": 16, "ri ": 159},
            "dirty dpkg query identity or partition differs",
        )
    else:
        require(
            query_raw == target
            and sha256_bytes(query_raw) == TARGET_QUERY_SHA256
            and counts == {"ii ": 974, "rc ": 16},
            "repaired dpkg query identity or partition differs",
        )
    return SelectionContract(
        identities=tuple(identities),
        inverse=inverse,
        names=names,
        target_query=target,
    )


def repaired_status_from_original(original: bytes) -> bytes:
    require(
        len(original) == ORIGINAL_STATUS_OLD_SIZE
        and sha256_bytes(original) == ORIGINAL_STATUS_OLD_SHA256,
        "original status-old bytes differ",
    )
    stanzas = original.split(b"\n\n")
    matches = [
        index
        for index, stanza in enumerate(stanzas)
        if stanza.startswith(b"Package: libpam0g\n")
    ]
    require(len(matches) == 1, "libpam0g stanza differs")
    index = matches[0]
    require(
        stanzas[index].count(b"\nPriority: optional\n") == 1,
        "libpam0g original Priority field differs",
    )
    stanzas[index] = stanzas[index].replace(
        b"\nPriority: optional\n",
        b"\nPriority: required\n",
        1,
    )
    repaired = b"\n\n".join(stanzas)
    require(
        len(repaired) == REPAIRED_STATUS_SIZE
        and sha256_bytes(repaired) == REPAIRED_STATUS_SHA256,
        "derived repaired status bytes differ",
    )
    return repaired


def classify_dpkg_state(
    query_raw: bytes,
    status_raw: bytes,
    status_old_raw: bytes,
) -> str:
    query_sha = sha256_bytes(query_raw)
    status_sha = sha256_bytes(status_raw)
    old_sha = sha256_bytes(status_old_raw)
    if (
        query_sha == CURRENT_QUERY_SHA256
        and len(status_raw) == CURRENT_STATUS_SIZE
        and status_sha == CURRENT_STATUS_SHA256
        and len(status_old_raw) == ORIGINAL_STATUS_OLD_SIZE
        and old_sha == ORIGINAL_STATUS_OLD_SHA256
    ):
        return "dirty"
    if (
        query_sha == TARGET_QUERY_SHA256
        and len(status_raw) == REPAIRED_STATUS_SIZE
        and status_sha == REPAIRED_STATUS_SHA256
        and len(status_old_raw) == CURRENT_STATUS_SIZE
        and old_sha == CURRENT_STATUS_SHA256
    ):
        return "repaired"
    raise RecoveryError("dpkg state is neither the admitted failure nor repair")


def parse_mark_output(raw: bytes, *, expected_count: int) -> tuple[str, ...]:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "apt-mark output framing differs",
    )
    try:
        values = tuple(raw.decode("ascii").splitlines())
    except UnicodeDecodeError as exc:
        raise RecoveryError("apt-mark output is not ASCII") from exc
    require(
        len(values) == len(set(values)) == expected_count
        and list(values) == sorted(values)
        and all(PACKAGE_RE.fullmatch(value) is not None for value in values),
        "apt-mark exact set differs",
    )
    return values


def validate_trigger_query(
    raw: bytes,
    *,
    query_raw: bytes | None = None,
) -> int:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "trigger query framing differs",
    )
    observed: list[tuple[str, str]] = []
    for line in raw.decode("utf-8").splitlines():
        fields = line.split("\t")
        require(
            len(fields) == 4
            and fields[0]
            and STATUS_RE.fullmatch(fields[1]) is not None
            and fields[2] == ""
            and fields[3] == "",
            "pending or awaited dpkg trigger exists",
        )
        observed.append((fields[0], fields[1]))
    require(
        len(observed) == len(set(observed)) == 990,
        "trigger query package count or identity differs",
    )
    if query_raw is not None:
        query_rows, _ = parse_query(query_raw)
        expected = [
            (row["binary_package"], row["status"])
            for row in query_rows
        ]
        require(
            observed == expected,
            "trigger query does not join the exact package query",
        )
    return len(observed)


@dataclasses.dataclass(frozen=True)
class CommandResult:
    argv: tuple[str, ...]
    returncode: int
    stderr: bytes
    stdout: bytes


@dataclasses.dataclass
class PinnedExecutable:
    path: Path
    descriptor: int
    identity: dict[str, Any]

    @classmethod
    def open(cls, raw_path: str) -> "PinnedExecutable":
        expected = PINNED_EXECUTABLES.get(raw_path)
        require(expected is not None, f"unreviewed executable: {raw_path}")
        path = Path(raw_path)
        descriptor = os.open(
            path,
            os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
        )
        try:
            before = os.fstat(descriptor)
            require(
                stat.S_ISREG(before.st_mode)
                and before.st_uid == 0
                and before.st_gid == 0
                and stat.S_IMODE(before.st_mode) == 0o755
                and before.st_nlink == 1
                and before.st_size == expected["size"],
                f"{path}: executable filesystem identity differs",
            )
            digest = hashlib.sha256()
            remaining = before.st_size
            while remaining:
                block = os.read(descriptor, min(1024 * 1024, remaining))
                require(bool(block), f"{path}: short executable read")
                digest.update(block)
                remaining -= len(block)
            after = os.fstat(descriptor)
            locator = path.lstat()
            require(
                digest.hexdigest() == expected["sha256"]
                and stable_stat_tuple(before) == stable_stat_tuple(after)
                and stable_stat_tuple(after) == stable_stat_tuple(locator)
                and sorted(os.listxattr(descriptor)) == [],
                f"{path}: executable same-fd authority differs",
            )
            os.lseek(descriptor, 0, os.SEEK_SET)
            identity = {
                "device": after.st_dev,
                "gid": after.st_gid,
                "inode": after.st_ino,
                "mode": stat.S_IMODE(after.st_mode),
                "nlink": after.st_nlink,
                "path": str(path),
                "sha256": digest.hexdigest(),
                "size": after.st_size,
                "uid": after.st_uid,
                "xattrs": [],
            }
            return cls(path=path, descriptor=descriptor, identity=identity)
        except BaseException:
            os.close(descriptor)
            raise

    def reattest(self) -> None:
        expected = PINNED_EXECUTABLES[str(self.path)]
        before = os.fstat(self.descriptor)
        os.lseek(self.descriptor, 0, os.SEEK_SET)
        digest = hashlib.sha256()
        remaining = before.st_size
        while remaining:
            block = os.read(
                self.descriptor,
                min(1024 * 1024, remaining),
            )
            require(bool(block), f"{self.path}: short executable re-read")
            digest.update(block)
            remaining -= len(block)
        after = os.fstat(self.descriptor)
        locator = self.path.lstat()
        os.lseek(self.descriptor, 0, os.SEEK_SET)
        require(
            stable_stat_tuple(before) == stable_stat_tuple(after)
            and stable_stat_tuple(after) == stable_stat_tuple(locator)
            and after.st_size == expected["size"]
            and digest.hexdigest() == expected["sha256"]
            and sorted(os.listxattr(self.descriptor)) == [],
            f"{self.path}: pinned executable changed",
        )

    def close(self) -> None:
        if self.descriptor >= 0:
            os.close(self.descriptor)
            self.descriptor = -1


def _close_child_descriptors(keep: set[int]) -> None:
    for raw in os.listdir("/proc/self/fd"):
        if not raw.isdigit():
            continue
        descriptor = int(raw)
        if descriptor > 2 and descriptor not in keep:
            try:
                os.close(descriptor)
            except OSError:
                pass


def _waitpid_until(
    pid: int,
    deadline: float,
) -> tuple[int, int] | None:
    """Poll waitpid without ever crossing the caller's monotonic deadline."""

    while True:
        observed, wait_status = os.waitpid(pid, os.WNOHANG)
        if observed == pid:
            return observed, wait_status
        require(observed == 0, "waitpid returned an unexpected child")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return None
        time.sleep(min(0.01, remaining))


def _bounded_reap_child(
    pid: int,
    *,
    graceful_seconds: float,
    kill_seconds: float,
    label: str,
    allow_already_reaped: bool = False,
) -> tuple[int | None, bool]:
    """Reap through WNOHANG deadlines and never enter an unbounded wait."""

    require(
        pid > 1
        and 0 <= graceful_seconds <= 30
        and 0 < kill_seconds <= 30
        and bool(label),
        "bounded child-reap authority differs",
    )
    try:
        result = _waitpid_until(
            pid,
            time.monotonic() + graceful_seconds,
        )
    except ChildProcessError:
        require(
            allow_already_reaped,
            f"{label}: child was reaped without an admitted status",
        )
        return None, False
    if result is not None:
        return result[1], False
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        result = _waitpid_until(
            pid,
            time.monotonic() + kill_seconds,
        )
    except ChildProcessError:
        require(
            allow_already_reaped,
            f"{label}: killed child status is unavailable",
        )
        return None, True
    require(
        result is not None,
        f"{label}: child remained unreaped after SIGKILL deadline",
    )
    return result[1], True


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The same open
# executable descriptor is hashed, executed, and re-attested.
def run_pinned(
    executable: PinnedExecutable,
    argv: Sequence[str],
    *,
    environment: Mapping[str, str],
    stdin_fd: int | None = None,
    timeout_seconds: int = 300,
) -> CommandResult:
    require(
        argv
        and argv[0] == str(executable.path)
        and 0 < timeout_seconds <= 1800
        and os.execve in os.supports_fd,
        "pinned command invocation differs",
    )
    executable.reattest()
    stdout_read, stdout_write = os.pipe2(os.O_CLOEXEC)
    stderr_read, stderr_write = os.pipe2(os.O_CLOEXEC)
    devnull = -1
    if stdin_fd is None:
        devnull = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        child_stdin = devnull
    else:
        child_stdin = stdin_fd
    pid = os.fork()
    if pid == 0:
        try:
            os.dup2(child_stdin, 0)
            os.dup2(stdout_write, 1)
            os.dup2(stderr_write, 2)
            _close_child_descriptors({executable.descriptor})
            os.execve(
                executable.descriptor,
                list(argv),
                dict(environment),
            )
        except BaseException as exc:
            try:
                os.write(
                    2,
                    (
                        "same-fd exec failed: "
                        + type(exc).__name__
                        + "\n"
                    ).encode("ascii"),
                )
            except BaseException:
                pass
            os._exit(127)
    os.close(stdout_write)
    os.close(stderr_write)
    if devnull >= 0:
        os.close(devnull)
    selector = selectors.DefaultSelector()
    outputs: dict[int, bytearray] = {
        stdout_read: bytearray(),
        stderr_read: bytearray(),
    }
    for descriptor in outputs:
        os.set_blocking(descriptor, False)
        selector.register(descriptor, selectors.EVENT_READ)
    deadline = time.monotonic() + timeout_seconds
    killed = False
    waited = False
    wait_status: int | None = None
    try:
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                os.kill(pid, signal.SIGKILL)
                killed = True
                break
            events = selector.select(min(0.25, remaining))
            for key, _ in events:
                block = os.read(key.fd, 1024 * 1024)
                if not block:
                    selector.unregister(key.fd)
                    os.close(key.fd)
                    continue
                outputs[key.fd].extend(block)
                require(
                    sum(len(value) for value in outputs.values())
                    <= MAX_OUTPUT_BYTES,
                    "command output exceeds bound",
                )
        if killed:
            for descriptor in list(selector.get_map()):
                selector.unregister(descriptor)
                os.close(descriptor)
        waited_result = _waitpid_until(pid, deadline)
        if waited_result is None:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            killed = True
            waited_result = _waitpid_until(
                pid,
                time.monotonic() + 5,
            )
        require(
            waited_result is not None,
            f"{argv[0]} child could not be reaped within bound",
        )
        _, wait_status = waited_result
        waited = True
    except BaseException:
        if not waited:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            try:
                waited = (
                    _waitpid_until(
                        pid,
                        time.monotonic() + 5,
                    )
                    is not None
                )
            except ChildProcessError:
                waited = True
        raise
    finally:
        selector.close()
        for descriptor in (stdout_read, stderr_read):
            try:
                os.close(descriptor)
            except OSError:
                pass
    require(
        not killed and wait_status is not None,
        f"{argv[0]} command timed out",
    )
    executable.reattest()
    return CommandResult(
        argv=tuple(argv),
        returncode=os.waitstatus_to_exitcode(wait_status),
        stderr=bytes(outputs[stderr_read]),
        stdout=bytes(outputs[stdout_read]),
    )


def require_clean_command(
    result: CommandResult,
    *,
    label: str,
    empty_stdout: bool = True,
) -> CommandResult:
    require(
        result.returncode == 0
        and result.stderr == b""
        and (not empty_stdout or result.stdout == b""),
        f"{label}: command result differs",
    )
    return result


class Evidence:
    def __init__(self, root: Path, *, mode: str):
        require(
            root.is_absolute()
            and root.parent == RESTORE_PARENT
            and EVIDENCE_BASENAME_RE.fullmatch(root.name) is not None
            and not root.exists()
            and not root.is_symlink(),
            "fresh evidence-root binding differs",
        )
        validate_protected_directory(RESTORE_PARENT)
        os.mkdir(root, 0o700)
        os.chown(root, 0, 0)
        os.chmod(root, 0o700)
        _fsync_directory(RESTORE_PARENT)
        self.root = root
        self.mode = mode
        self.descriptor = os.open(
            root,
            os.O_RDONLY
            | os.O_DIRECTORY
            | os.O_CLOEXEC
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )
        self.command_records: list[dict[str, Any]] = []
        self.closed = False
        self.write_json(
            "started.v1.json",
            {
                "failure_root": str(FAILURE_ROOT),
                "mode": mode,
                "status": "STARTED",
            },
        )

    def write(self, name: str, raw: bytes, *, mode: int = 0o600) -> None:
        require(
            re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,127}", name) is not None
            and "/" not in name
            and "\0" not in name,
            "evidence filename differs",
        )
        descriptor = os.open(
            name,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | os.O_CLOEXEC
            | os.O_NOFOLLOW,
            mode,
            dir_fd=self.descriptor,
        )
        try:
            view = memoryview(raw)
            offset = 0
            while offset < len(view):
                written = os.write(descriptor, view[offset:])
                require(written > 0, "evidence write stopped")
                offset += written
            os.fchmod(descriptor, mode)
            os.fchown(descriptor, 0, 0)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.fsync(self.descriptor)

    def write_json(self, name: str, value: Any) -> None:
        self.write(name, canonical_bytes(value))

    def record_command(self, label: str, result: CommandResult) -> None:
        require(
            re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", label) is not None,
            "command evidence label differs",
        )
        self.write(f"{label}.stdout.bin", result.stdout)
        self.write(f"{label}.stderr.bin", result.stderr)
        record = {
            "argv": list(result.argv),
            "label": label,
            "returncode": result.returncode,
            "stderr_sha256": sha256_bytes(result.stderr),
            "stdout_sha256": sha256_bytes(result.stdout),
        }
        self.write_json(f"{label}.result.v1.json", record)
        self.command_records.append(record)

    def seal(self) -> dict[str, Any]:
        require(not self.closed, "evidence already sealed")
        self.write_json(
            "command-graph.v1.json",
            {
                "commands": self.command_records,
                "count": len(self.command_records),
            },
        )
        names = sorted(os.listdir(self.descriptor))
        records: list[dict[str, Any]] = []
        for name in names:
            raw, metadata, xattrs = _read_regular_at(
                self.descriptor,
                name,
                maximum=MAX_JSON_BYTES
                if name.endswith(".json")
                else MAX_FILE_BYTES,
            )
            require(
                metadata.st_uid == 0
                and metadata.st_gid == 0
                and stat.S_IMODE(metadata.st_mode) == 0o600
                and metadata.st_nlink == 1
                and xattrs == (),
                f"{name}: evidence identity differs",
            )
            records.append(
                {
                    "name": name,
                    "sha256": sha256_bytes(raw),
                    "size": len(raw),
                }
            )
        self.write_json(
            "evidence-manifest.v1.json",
            {
                "files": records,
                "root": str(self.root),
                "status": "SEALED",
            },
        )
        os.fsync(self.descriptor)
        _fsync_directory(RESTORE_PARENT)
        return {"file_count": len(records) + 1}

    def close(self) -> None:
        if not self.closed:
            os.close(self.descriptor)
            self.closed = True


def _read_regular_at(
    directory_fd: int,
    name: str,
    *,
    maximum: int,
) -> tuple[bytes, os.stat_result, tuple[str, ...]]:
    descriptor = os.open(
        name,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
        dir_fd=directory_fd,
    )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode) and before.st_size <= maximum,
            f"{name}: evidence regular identity differs",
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
            and stable_stat_tuple(before) == stable_stat_tuple(after),
            f"{name}: unstable evidence read",
        )
        xattrs = tuple(sorted(os.listxattr(descriptor)))
    finally:
        os.close(descriptor)
    locator = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
    require(
        stable_stat_tuple(locator) == stable_stat_tuple(after),
        f"{name}: evidence locator changed",
    )
    return raw, after, xattrs


def read_hash_stable(path: Path) -> tuple[str, int, os.stat_result]:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode) and before.st_size <= MAX_FILE_BYTES,
            f"{path}: snapshot regular identity differs",
        )
        digest = hashlib.sha256()
        remaining = before.st_size
        while remaining:
            block = os.read(descriptor, min(1024 * 1024, remaining))
            require(bool(block), f"{path}: snapshot regular read is short")
            digest.update(block)
            remaining -= len(block)
        after = os.fstat(descriptor)
        require(
            stable_stat_tuple(before) == stable_stat_tuple(after),
            f"{path}: snapshot regular changed",
        )
    finally:
        os.close(descriptor)
    locator = path.lstat()
    require(
        stable_stat_tuple(locator) == stable_stat_tuple(after),
        f"{path}: snapshot locator changed",
    )
    return digest.hexdigest(), after.st_size, after


def _xattr_records_fd(descriptor: int) -> list[dict[str, Any]]:
    require(
        hasattr(os, "listxattr") and hasattr(os, "getxattr"),
        "Linux xattr APIs are unavailable",
    )
    names = sorted(os.listxattr(descriptor), key=os.fsencode)
    records: list[dict[str, Any]] = []
    for name in names:
        value = os.getxattr(descriptor, name)
        require(
            len(value) <= MAX_XATTR_VALUE_BYTES,
            "xattr value exceeds bound",
        )
        records.append(
            {
                "name": name,
                "value_hex": value.hex(),
            }
        )
    return records


def _xattr_records_path(
    path: Path,
    *,
    follow_symlinks: bool,
) -> list[dict[str, Any]]:
    require(
        hasattr(os, "listxattr") and hasattr(os, "getxattr"),
        "Linux xattr APIs are unavailable",
    )
    names = sorted(
        os.listxattr(path, follow_symlinks=follow_symlinks),
        key=os.fsencode,
    )
    records: list[dict[str, Any]] = []
    for name in names:
        value = os.getxattr(
            path,
            name,
            follow_symlinks=follow_symlinks,
        )
        require(
            len(value) <= MAX_XATTR_VALUE_BYTES,
            f"{path}: xattr value exceeds bound",
        )
        records.append(
            {
                "name": name,
                "value_hex": value.hex(),
            }
        )
    return records


def _decode_mountinfo_field(value: str) -> str:
    replacements = {
        r"\011": "\t",
        r"\012": "\n",
        r"\040": " ",
        r"\134": "\\",
    }
    for encoded, decoded in replacements.items():
        value = value.replace(encoded, decoded)
    return value


def _read_bounded_proc(path: Path, maximum: int) -> bytes:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        chunks: list[bytes] = []
        remaining = maximum + 1
        while remaining:
            block = os.read(descriptor, min(1024 * 1024, remaining))
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        raw = b"".join(chunks)
        require(len(raw) <= maximum, f"{path}: proc record exceeds bound")
        return raw
    finally:
        os.close(descriptor)


def _parse_mountinfo(raw: bytes) -> list[dict[str, Any]]:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "mountinfo framing differs",
    )
    try:
        lines = raw.decode("ascii").splitlines()
    except UnicodeDecodeError as exc:
        raise RecoveryError("mountinfo is not ASCII") from exc
    records: list[dict[str, Any]] = []
    seen: set[int] = set()
    for line in lines:
        left, separator, right = line.partition(" - ")
        require(separator == " - ", "mountinfo separator differs")
        left_fields = left.split(" ")
        right_fields = right.split(" ")
        require(
            len(left_fields) >= 6 and len(right_fields) == 3,
            "mountinfo field count differs",
        )
        mount_id = int(left_fields[0], 10)
        parent_id = int(left_fields[1], 10)
        device_fields = left_fields[2].split(":")
        require(
            len(device_fields) == 2 and mount_id not in seen,
            "mountinfo identity differs",
        )
        seen.add(mount_id)
        major = int(device_fields[0], 10)
        minor = int(device_fields[1], 10)
        records.append(
            {
                "device": os.makedev(major, minor),
                "filesystem_type": right_fields[0],
                "major": major,
                "minor": minor,
                "mount_id": mount_id,
                "mount_options": left_fields[5],
                "mount_point": _decode_mountinfo_field(left_fields[4]),
                "mount_source": _decode_mountinfo_field(right_fields[1]),
                "optional_fields": left_fields[6:],
                "parent_id": parent_id,
                "root": _decode_mountinfo_field(left_fields[3]),
                "super_options": right_fields[2],
            }
        )
    require(records, "mountinfo is empty")
    return records


def _path_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def admin_mount_authority(root: Path) -> dict[str, Any]:
    root = Path(os.path.normpath(str(root)))
    require(root.is_absolute(), "admin mount root must be absolute")
    records = _parse_mountinfo(
        _read_bounded_proc(
            Path("/proc/self/mountinfo"),
            MAX_PROC_LOCKS_BYTES,
        )
    )
    covering = [
        item
        for item in records
        if _path_within(root, Path(item["mount_point"]))
    ]
    require(covering, "dpkg admin root has no covering mount")
    covering.sort(
        key=lambda item: (
            len(Path(item["mount_point"]).parts),
            item["mount_id"],
        )
    )
    selected = covering[-1]
    nested = sorted(
        (
            item
            for item in records
            if item["mount_id"] != selected["mount_id"]
            and _path_within(Path(item["mount_point"]), root)
        ),
        key=lambda item: (item["mount_point"], item["mount_id"]),
    )
    root_metadata = root.lstat()
    require(
        root_metadata.st_dev == selected["device"],
        "dpkg admin root device differs from mountinfo",
    )
    return {
        "covering": selected,
        "nested": nested,
    }


def _admin_object_record(path: Path, relative: str) -> dict[str, Any]:
    metadata = path.lstat()
    base = {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": relative,
        "rdev": metadata.st_rdev,
        "uid": metadata.st_uid,
    }
    if stat.S_ISDIR(metadata.st_mode):
        descriptor = os.open(
            path,
            os.O_RDONLY
            | os.O_DIRECTORY
            | os.O_CLOEXEC
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )
        try:
            before = os.fstat(descriptor)
            xattrs = _xattr_records_fd(descriptor)
            after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        locator = path.lstat()
        require(
            stable_stat_tuple(metadata)
            == stable_stat_tuple(before)
            == stable_stat_tuple(after)
            == stable_stat_tuple(locator),
            f"{path}: admin directory changed during capture",
        )
        return {**base, "kind": "directory", "xattrs": xattrs}
    if stat.S_ISREG(metadata.st_mode):
        descriptor = os.open(
            path,
            os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
        )
        try:
            before = os.fstat(descriptor)
            require(
                before.st_size <= MAX_FILE_BYTES,
                f"{path}: admin file exceeds bound",
            )
            digest = hashlib.sha256()
            remaining = before.st_size
            while remaining:
                block = os.read(
                    descriptor,
                    min(1024 * 1024, remaining),
                )
                require(bool(block), f"{path}: short admin file read")
                digest.update(block)
                remaining -= len(block)
            xattrs = _xattr_records_fd(descriptor)
            after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        locator = path.lstat()
        require(
            stable_stat_tuple(metadata)
            == stable_stat_tuple(before)
            == stable_stat_tuple(after)
            == stable_stat_tuple(locator),
            f"{path}: admin file changed during capture",
        )
        return {
            **base,
            "kind": "regular",
            "sha256": digest.hexdigest(),
            "size": after.st_size,
            "xattrs": xattrs,
        }
    if stat.S_ISLNK(metadata.st_mode):
        target = os.readlink(path)
        xattrs = _xattr_records_path(path, follow_symlinks=False)
        after = path.lstat()
        require(
            stable_stat_tuple(metadata) == stable_stat_tuple(after),
            f"{path}: admin symlink changed during capture",
        )
        return {
            **base,
            "kind": "symlink",
            "target": target,
            "xattrs": xattrs,
        }
    raise RecoveryError(f"{path}: unsupported dpkg admin object")


def _admin_directory_closure(
    path: Path,
    relative: str,
) -> tuple[dict[str, Any], tuple[str, ...]]:
    """Capture one directory identity and its exact immediate child set."""

    descriptor = os.open(
        path,
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_CLOEXEC
        | os.O_NOFOLLOW
        | os.O_NONBLOCK,
    )
    try:
        before = os.fstat(descriptor)
        children = os.listdir(descriptor)
        xattrs = _xattr_records_fd(descriptor)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    locator = path.lstat()
    require(
        stable_stat_tuple(before)
        == stable_stat_tuple(after)
        == stable_stat_tuple(locator)
        and all(
            isinstance(name, str)
            and name not in {"", ".", ".."}
            and "/" not in name
            and "\0" not in name
            for name in children
        )
        and len(children) == len(set(children)),
        f"{path}: admin directory closure changed during capture",
    )
    record = {
        "device": after.st_dev,
        "gid": after.st_gid,
        "inode": after.st_ino,
        "kind": "directory",
        "mode": stat.S_IMODE(after.st_mode),
        "nlink": after.st_nlink,
        "path": relative,
        "rdev": after.st_rdev,
        "uid": after.st_uid,
        "xattrs": xattrs,
    }
    return record, tuple(sorted(children, key=os.fsencode))


def filesystem_path_state(path: Path) -> dict[str, Any]:
    try:
        metadata = path.lstat()
    except FileNotFoundError:
        return {"exists": False, "path": str(path)}
    kind = (
        "regular"
        if stat.S_ISREG(metadata.st_mode)
        else "directory"
        if stat.S_ISDIR(metadata.st_mode)
        else "symlink"
        if stat.S_ISLNK(metadata.st_mode)
        else "other"
    )
    record: dict[str, Any] = {
        "device": metadata.st_dev,
        "exists": True,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "kind": kind,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path": str(path),
        "uid": metadata.st_uid,
    }
    if kind != "directory":
        record["nlink"] = metadata.st_nlink
    if kind == "regular":
        digest, size, stable = read_hash_stable(path)
        require(
            stable_stat_tuple(metadata) == stable_stat_tuple(stable),
            f"{path}: regular snapshot locator changed",
        )
        record.update({"sha256": digest, "size": size})
    elif kind == "symlink":
        target = os.readlink(path)
        after = path.lstat()
        require(
            stable_stat_tuple(metadata) == stable_stat_tuple(after),
            f"{path}: symlink snapshot changed",
        )
        record["target"] = target
    return record


def load_presenter_paths() -> tuple[str, ...]:
    value, raw = read_canonical_json(R3_PATH_PRESTATE)
    require(
        sha256_bytes(raw) == R3_PATH_PRESTATE_FILE_SHA256
        and isinstance(value, dict)
        and set(value)
        == {"claim_scope", "path_count", "records", "snapshot_sha256"}
        and value.get("path_count") == CURRENT_PATH_COUNT
        and value.get("snapshot_sha256")
        == R3_PATH_PRESTATE_RECORD_SHA256
        and isinstance(value.get("records"), list)
        and len(value["records"]) == CURRENT_PATH_COUNT
        and sha256_bytes(canonical_bytes(value["records"]))
        == R3_PATH_PRESTATE_RECORD_SHA256,
        "R3 presenter path authority differs",
    )
    paths = tuple(
        item.get("path")
        for item in value["records"]
        if isinstance(item, dict)
    )
    require(
        len(paths) == len(set(paths)) == CURRENT_PATH_COUNT
        and list(paths) == sorted(paths)
        and all(
            isinstance(path, str)
            and path.startswith("/")
            and "\0" not in path
            for path in paths
        ),
        "R3 presenter path set differs",
    )
    return paths


def capture_presenter_snapshot(
    paths: Sequence[str],
) -> dict[str, Any]:
    require(
        len(paths) == len(set(paths)) == CURRENT_PATH_COUNT
        and list(paths) == sorted(paths),
        "presenter snapshot input set differs",
    )
    records = [filesystem_path_state(Path(path)) for path in paths]
    snapshot = {
        "claim_scope": (
            "complete package-declared plus reviewed-generated-output "
            "path union"
        ),
        "path_count": len(records),
        "records": records,
        "snapshot_sha256": sha256_bytes(canonical_bytes(records)),
    }
    require(
        snapshot["snapshot_sha256"] == CURRENT_PATH_SNAPSHOT_SHA256,
        "current 17,354-path snapshot differs",
    )
    return snapshot


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Selection-only
# recovery must prove the complete admin object/mount identity, not just bytes.
def _raise_admin_walk_error(error: OSError) -> None:
    raise RecoveryError(
        "dpkg admin traversal failed: "
        f"errno={error.errno!r} filename={error.filename!r}"
    ) from error


def capture_admin_tree(root: Path = DPKG_ADMIN) -> dict[str, Any]:
    require(
        root.is_absolute()
        and root.is_dir()
        and not root.is_symlink(),
        "dpkg admin root differs",
    )
    mount_before = admin_mount_authority(root)
    root_before = _admin_object_record(root, ".")
    records: list[dict[str, Any]] = [
        root_before
    ]
    directory_records = {".": root_before}
    directory_children: dict[str, tuple[str, ...]] = {}
    expected_directories = {"."}
    visited_directories: set[str] = set()
    for directory, names, filenames in os.walk(
        root,
        topdown=True,
        onerror=_raise_admin_walk_error,
        followlinks=False,
    ):
        names.sort(key=os.fsencode)
        filenames.sort(key=os.fsencode)
        current = Path(directory)
        current_relative = (
            "."
            if current == root
            else str(current.relative_to(root))
        )
        require(
            current_relative in expected_directories
            and current_relative not in visited_directories
            and _admin_object_record(current, current_relative)
            == directory_records[current_relative],
            f"{current}: dpkg admin directory traversal differs",
        )
        walked_children = tuple(
            sorted((*names, *filenames), key=os.fsencode)
        )
        current_record, current_children = _admin_directory_closure(
            current,
            current_relative,
        )
        require(
            current_record == directory_records[current_relative]
            and current_children == walked_children,
            f"{current}: dpkg admin child-set traversal differs",
        )
        directory_children[current_relative] = current_children
        visited_directories.add(current_relative)
        for name in names:
            candidate = current / name
            relative = str(candidate.relative_to(root))
            record = _admin_object_record(candidate, relative)
            require(
                record["kind"] == "directory",
                f"{candidate}: unexpected dpkg admin directory type",
            )
            records.append(record)
            require(
                relative not in expected_directories,
                f"{candidate}: duplicate dpkg admin directory",
            )
            expected_directories.add(relative)
            directory_records[relative] = record
        for name in filenames:
            candidate = current / name
            relative = str(candidate.relative_to(root))
            records.append(_admin_object_record(candidate, relative))
    records.sort(key=lambda item: os.fsencode(item["path"]))
    require(
        len(records) == len({item["path"] for item in records}),
        "dpkg admin manifest contains duplicate paths",
    )
    require(
        visited_directories == expected_directories,
        "dpkg admin traversal omitted a nested directory",
    )
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — A directory
    # enumerated early may change while a later subtree is scanned.  Reopen
    # every directory and re-attest its exact identity and immediate child
    # set, then re-attest every child object at the final closure boundary.
    for relative in sorted(directory_records, key=os.fsencode):
        absolute = root if relative == "." else root / relative
        final_record, final_children = _admin_directory_closure(
            absolute,
            relative,
        )
        require(
            final_record == directory_records[relative]
            and final_children == directory_children[relative],
            f"{absolute}: dpkg admin final directory closure differs",
        )
    for record in records:
        if record["kind"] == "directory":
            continue
        absolute = root / record["path"]
        require(
            _admin_object_record(absolute, record["path"]) == record,
            f"{absolute}: dpkg admin final object identity differs",
        )
    root_after = _admin_object_record(root, ".")
    mount_after = admin_mount_authority(root)
    require(
        root_after == root_before and mount_after == mount_before,
        "dpkg admin root or mount authority changed during capture",
    )
    authority = {
        "mount_authority": mount_before,
        "records": records,
        "root": str(root),
    }
    return {
        **authority,
        "sha256": sha256_bytes(canonical_bytes(authority)),
    }


def _validate_admin_tree_manifest(value: Mapping[str, Any]) -> None:
    require(
        set(value) == {
            "mount_authority",
            "records",
            "root",
            "sha256",
        }
        and isinstance(value.get("mount_authority"), dict)
        and isinstance(value.get("records"), list)
        and isinstance(value.get("root"), str)
        and SHA256_RE.fullmatch(str(value.get("sha256"))) is not None,
        "dpkg admin manifest shape differs",
    )
    mount_keys = {
        "device",
        "filesystem_type",
        "major",
        "minor",
        "mount_id",
        "mount_options",
        "mount_point",
        "mount_source",
        "optional_fields",
        "parent_id",
        "root",
        "super_options",
    }
    mount_authority = value["mount_authority"]
    require(
        set(mount_authority) == {"covering", "nested"}
        and isinstance(mount_authority.get("covering"), dict)
        and isinstance(mount_authority.get("nested"), list),
        "dpkg admin mount authority shape differs",
    )
    for mount in (
        mount_authority["covering"],
        *mount_authority["nested"],
    ):
        require(
            isinstance(mount, dict)
            and set(mount) == mount_keys
            and all(
                type(mount.get(key)) is int
                for key in (
                    "device",
                    "major",
                    "minor",
                    "mount_id",
                    "parent_id",
                )
            )
            and mount.get("device", -1) >= 0
            and mount.get("major", -1) >= 0
            and mount.get("minor", -1) >= 0
            and mount.get("mount_id", 0) > 0
            and mount.get("parent_id", -1) >= 0
            and all(
                isinstance(mount.get(key), str)
                for key in (
                    "filesystem_type",
                    "mount_options",
                    "mount_point",
                    "mount_source",
                    "root",
                    "super_options",
                )
            )
            and isinstance(mount.get("optional_fields"), list)
            and all(
                isinstance(item, str)
                for item in mount["optional_fields"]
            ),
            "dpkg admin mount authority record differs",
        )
    base_record_keys = {
        "device",
        "gid",
        "inode",
        "kind",
        "mode",
        "nlink",
        "path",
        "rdev",
        "uid",
        "xattrs",
    }
    for record in value["records"]:
        require(
            isinstance(record, dict)
            and record.get("kind")
            in {"directory", "regular", "symlink"}
            and set(record)
            == (
                base_record_keys | {"sha256", "size"}
                if record.get("kind") == "regular"
                else base_record_keys | {"target"}
                if record.get("kind") == "symlink"
                else base_record_keys
            )
            and all(
                type(record.get(key)) is int
                for key in (
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "nlink",
                    "rdev",
                    "uid",
                )
            )
            and record.get("device", 0) > 0
            and record.get("inode", 0) > 0
            and isinstance(record.get("path"), str)
            and isinstance(record.get("xattrs"), list)
            and all(
                isinstance(xattr, dict)
                and set(xattr) == {"name", "value_hex"}
                and isinstance(xattr.get("name"), str)
                and isinstance(xattr.get("value_hex"), str)
                for xattr in record["xattrs"]
            )
            and (
                record["kind"] != "regular"
                or (
                    type(record.get("size")) is int
                    and record.get("size", -1) >= 0
                    and isinstance(record.get("sha256"), str)
                    and SHA256_RE.fullmatch(record["sha256"]) is not None
                )
            )
            and (
                record["kind"] != "symlink"
                or isinstance(record.get("target"), str)
            ),
            "dpkg admin object record differs",
        )
    authority = {
        "mount_authority": value["mount_authority"],
        "records": value["records"],
        "root": value["root"],
    }
    require(
        value["sha256"] == sha256_bytes(canonical_bytes(authority)),
        "dpkg admin manifest digest differs",
    )


def compare_admin_trees(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
) -> None:
    _validate_admin_tree_manifest(before)
    _validate_admin_tree_manifest(after)
    before_by_path = {
        item["path"]: item for item in before.get("records", [])
    }
    after_by_path = {
        item["path"]: item for item in after.get("records", [])
    }
    require(
        before.get("root") == after.get("root")
        and exact_json_equal(
            before.get("mount_authority"),
            after.get("mount_authority"),
        )
        and set(before_by_path) == set(after_by_path)
        and {".", "status", "status-old"} <= set(before_by_path),
        "dpkg admin pathname set changed",
    )
    for path in sorted(set(before_by_path) - {"status", "status-old"}):
        require(
            exact_json_equal(before_by_path[path], after_by_path[path]),
            f"unadmitted dpkg admin change: {path}",
        )
    before_status = before_by_path["status"]
    before_status_old = before_by_path["status-old"]
    repaired = after_by_path["status"]
    status_old = after_by_path["status-old"]
    root_record = after_by_path["."]
    before_root_record = before_by_path["."]
    non_status_inodes = {
        (item["device"], item["inode"])
        for path, item in after_by_path.items()
        if path not in {"status", "status-old"}
    }
    before_non_status_inodes = {
        (item["device"], item["inode"])
        for path, item in before_by_path.items()
        if path not in {"status", "status-old"}
    }
    require(
        before_status.get("kind") == "regular"
        and before_status.get("size") == CURRENT_STATUS_SIZE
        and before_status.get("sha256") == CURRENT_STATUS_SHA256
        and before_status.get("uid") == 0
        and before_status.get("gid") == 0
        and before_status.get("mode") == 0o644
        and before_status.get("nlink") == 1
        and before_status.get("rdev") == 0
        and before_status.get("xattrs") == []
        and before_status_old.get("kind") == "regular"
        and before_status_old.get("size") == ORIGINAL_STATUS_OLD_SIZE
        and before_status_old.get("sha256") == ORIGINAL_STATUS_OLD_SHA256
        and before_status_old.get("uid") == 0
        and before_status_old.get("gid") == 0
        and before_status_old.get("mode") == 0o644
        and before_status_old.get("nlink") == 1
        and before_status_old.get("rdev") == 0
        and before_status_old.get("xattrs") == []
        and repaired.get("kind") == "regular"
        and repaired.get("size") == REPAIRED_STATUS_SIZE
        and repaired.get("sha256") == REPAIRED_STATUS_SHA256
        and repaired.get("uid") == 0
        and repaired.get("gid") == 0
        and repaired.get("mode") == 0o644
        and repaired.get("nlink") == 1
        and repaired.get("rdev") == 0
        and repaired.get("xattrs") == []
        and status_old.get("kind") == "regular"
        and status_old.get("size") == CURRENT_STATUS_SIZE
        and status_old.get("sha256") == CURRENT_STATUS_SHA256
        and status_old.get("uid") == 0
        and status_old.get("gid") == 0
        and status_old.get("mode") == 0o644
        and status_old.get("nlink") == 1
        and status_old.get("rdev") == 0
        and status_old.get("xattrs") == [],
        "dpkg status/status-old postcondition differs",
    )
    require(
        root_record.get("kind") == "directory"
        and before_root_record.get("kind") == "directory"
        and before_status["device"] == before_root_record["device"]
        and before_status_old["device"] == before_root_record["device"]
        and (
            before_status["device"],
            before_status["inode"],
        )
        != (
            before_status_old["device"],
            before_status_old["inode"],
        )
        and (
            before_status["device"],
            before_status["inode"],
        )
        not in before_non_status_inodes
        and (
            before_status_old["device"],
            before_status_old["inode"],
        )
        not in before_non_status_inodes
        and repaired["device"] == root_record["device"]
        and status_old["device"] == root_record["device"]
        and (repaired["device"], repaired["inode"])
        != (status_old["device"], status_old["inode"])
        and (status_old["device"], status_old["inode"])
        == (before_status["device"], before_status["inode"])
        and (repaired["device"], repaired["inode"])
        not in non_status_inodes
        and (status_old["device"], status_old["inode"])
        not in non_status_inodes,
        "dpkg status/status-old inode authority differs",
    )


def verify_unincorp() -> dict[str, Any]:
    raw, metadata, xattrs = read_stable_regular(
        UNINCORP_PATH,
        maximum=1,
    )
    identity = {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "mtime_ns": metadata.st_mtime_ns,
        "nlink": metadata.st_nlink,
        "sha256": sha256_bytes(raw),
        "size": len(raw),
        "uid": metadata.st_uid,
        "xattrs": list(xattrs),
    }
    require(
        identity
        == {
            "device": UNINCORP_DEVICE,
            "gid": 0,
            "inode": UNINCORP_INODE,
            "mode": 0o644,
            "mtime_ns": UNINCORP_MTIME_NS,
            "nlink": 1,
            "sha256": EMPTY_SHA256,
            "size": 0,
            "uid": 0,
            "xattrs": [],
        },
        "Unincorp trigger identity differs",
    )
    require(os.listdir(DPKG_UPDATES) == [], "dpkg updates directory is not empty")
    return identity


def policy_identity(
    path: Path,
    *,
    admitted_nlinks: tuple[int, ...] = (1,),
) -> dict[str, Any]:
    identity = file_identity(path, maximum=len(POLICY_RAW))
    require(
        identity["uid"] == 0
        and identity["gid"] == 0
        and identity["mode"] == 0o755
        and identity["nlink"] in admitted_nlinks
        and identity["size"] == len(POLICY_RAW)
        and identity["sha256"] == POLICY_SHA256
        and identity["xattrs"] == [],
        f"{path}: policy deny identity differs",
    )
    return identity


def _path_lexists(path: Path) -> bool:
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def exact_policy_inode(
    path: Path,
    *,
    admitted_nlinks: tuple[int, ...],
    source: bool = False,
) -> dict[str, Any]:
    identity = policy_identity(path, admitted_nlinks=admitted_nlinks)
    expected = (
        (POLICY_SOURCE_DEVICE, POLICY_SOURCE_INODE)
        if source
        else (POLICY_TARGET_DEVICE, POLICY_TARGET_INODE)
    )
    require(
        (identity["device"], identity["inode"]) == expected,
        f"{path}: exact policy inode differs",
    )
    return identity


def verify_exact_policy() -> dict[str, Any]:
    source = exact_policy_inode(
        POLICY_SOURCE,
        admitted_nlinks=(1,),
        source=True,
    )
    target = exact_policy_inode(
        POLICY_TARGET,
        admitted_nlinks=(1,),
    )
    require(
        not _path_lexists(POLICY_HOLD),
        "exact quarantine policy provenance differs",
    )
    return {"source": source, "target": target}


def parse_systemd_show(raw: bytes) -> dict[str, str]:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "systemd show framing differs",
    )
    result: dict[str, str] = {}
    for line in raw.decode("utf-8").splitlines():
        key, separator, value = line.partition("=")
        require(
            separator == "=" and key and key not in result,
            "systemd show property differs",
        )
        result[key] = value
    expected_keys = {
        "ActiveState",
        "Job",
        "LoadState",
        "SubState",
        "UnitFileState",
    }
    require(set(result) == expected_keys, "systemd property set differs")
    return result


def service_states(
    systemctl: PinnedExecutable,
    evidence: Evidence | None = None,
    *,
    phase: str,
) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    properties = "ActiveState,Job,LoadState,SubState,UnitFileState"
    for index, unit in enumerate(PACKAGE_UNITS):
        completed = run_pinned(
            systemctl,
            (
                "/usr/bin/systemctl",
                "show",
                unit,
                f"--property={properties}",
                "--no-pager",
            ),
            environment=BASE_ENVIRONMENT,
            timeout_seconds=60,
        )
        if evidence is not None:
            evidence.record_command(
                f"service-{phase}-{index:02d}",
                completed,
            )
        require_clean_command(
            completed,
            label=f"systemd state {unit}",
            empty_stdout=False,
        )
        result[unit] = parse_systemd_show(completed.stdout)
    return result


def verify_quarantine_services(
    systemctl: PinnedExecutable,
    evidence: Evidence | None = None,
    *,
    phase: str,
) -> dict[str, dict[str, str]]:
    observed = service_states(
        systemctl,
        evidence,
        phase=phase,
    )
    require(
        observed == QUARANTINE_SERVICE_STATES,
        "package-manager service quarantine differs",
    )
    return observed


def parse_failure_unit_show(raw: bytes) -> dict[str, str]:
    require(
        raw.endswith(b"\n") and b"\0" not in raw and b"\r" not in raw,
        "failed transient unit framing differs",
    )
    observed: dict[str, str] = {}
    for line in raw.decode("utf-8").splitlines():
        key, separator, value = line.partition("=")
        require(
            separator == "=" and key and key not in observed,
            "failed transient unit property differs",
        )
        observed[key] = value
    require(
        observed
        == {
            "ActiveState": "inactive",
            "ControlGroup": "",
            "Job": "",
            "LoadState": "not-found",
            "MainPID": "0",
            "SubState": "dead",
        },
        "failed transient unit is not exactly quiescent",
    )
    return observed


def verify_failure_unit_quiescent(
    systemctl: PinnedExecutable,
    evidence: Evidence,
    *,
    phase: str,
) -> dict[str, str]:
    properties = (
        "ActiveState,ControlGroup,Job,LoadState,MainPID,SubState"
    )
    completed = run_pinned(
        systemctl,
        (
            "/usr/bin/systemctl",
            "show",
            FAILURE_UNIT,
            f"--property={properties}",
            "--no-pager",
        ),
        environment=BASE_ENVIRONMENT,
        timeout_seconds=60,
    )
    evidence.record_command(
        f"failure-unit-{phase}",
        completed,
    )
    require_clean_command(
        completed,
        label=f"failed transient unit {phase}",
        empty_stdout=False,
    )
    return parse_failure_unit_show(completed.stdout)


def _systemctl_action(
    systemctl: PinnedExecutable,
    action: str,
    units: Sequence[str],
    evidence: Evidence | None,
    label: str,
) -> CommandResult:
    require(
        action in {"start", "stop"}
        and units
        and all(unit in PACKAGE_UNITS for unit in units),
        "systemctl action authority differs",
    )
    result = run_pinned(
        systemctl,
        ("/usr/bin/systemctl", action, *units),
        environment=BASE_ENVIRONMENT,
        timeout_seconds=90,
    )
    if evidence is not None:
        evidence.record_command(label, result)
    return require_clean_command(result, label=label)


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Quiescence includes
# native, interpreter-driven, and shell-wrapped package helpers; malformed,
# racing, or unreadable /proc observations fail closed rather than disappearing.
PROCESS_CMDLINE_MAX = 64 * 1024
PROCESS_COMM_MAX = 4096
PROCESS_EXE_MAX = 4096
PROCESS_STAT_MAX = 8192
PROCESS_ENTRY_MAX = 262_144
PROCESS_MATCH_MAX = 4096
PACKAGE_PROCESS_NAMES = frozenset(
    {
        b"apt",
        b"apt-cache",
        b"apt-get",
        b"apt-mark",
        b"apt.systemd.daily",
        b"dpkg",
        b"dpkg-deb",
        b"dpkg-query",
        b"needrestart",
        b"packagekitd",
        b"unattended-upgrade",
        b"unattended-upgrade-shutdown",
        b"unattended-upgrades",
    }
)
PACKAGE_PROCESS_PATHS = frozenset(
    {
        b"/usr/bin/apt",
        b"/usr/bin/apt-cache",
        b"/usr/bin/apt-get",
        b"/usr/bin/apt-mark",
        b"/usr/bin/dpkg",
        b"/usr/bin/dpkg-deb",
        b"/usr/bin/dpkg-query",
        b"/usr/bin/unattended-upgrade",
        b"/usr/lib/apt/apt.systemd.daily",
        b"/usr/sbin/needrestart",
        b"/usr/share/unattended-upgrades/unattended-upgrade-shutdown",
    }
)
SHELL_PROCESS_NAMES = frozenset({b"bash", b"dash", b"sh"})
BASH_LONG_OPTIONS = frozenset(
    {
        b"--debugger",
        b"--dump-po-strings",
        b"--dump-strings",
        b"--help",
        b"--login",
        b"--noediting",
        b"--noprofile",
        b"--norc",
        b"--posix",
        b"--restricted",
        b"--verbose",
        b"--version",
    }
)
BASH_LONG_ARGUMENT_OPTIONS = frozenset({b"--init-file", b"--rcfile"})
BASH_SHORT_OPTIONS = frozenset(b"abefhiklmnprstuvxBCDEHPT")
DASH_SHORT_OPTIONS = frozenset(b"abCefIilmnpqstuvx")


def _normalize_process_token(value: bytes) -> bytes:
    require(
        isinstance(value, bytes)
        and b"\0" not in value
        and len(value) <= PROCESS_CMDLINE_MAX,
        "process token framing differs",
    )
    if value.endswith(b" (deleted)"):
        return value.removesuffix(b" (deleted)")
    return value


def _package_process_token(value: bytes) -> bool:
    token = _normalize_process_token(value)
    return (
        token in PACKAGE_PROCESS_PATHS
        or os.path.basename(token).lower() in PACKAGE_PROCESS_NAMES
    )


def _shell_command_tokens(
    argv: Sequence[bytes],
    shell_family: bytes,
) -> tuple[bytes, ...]:
    require(
        len(argv) <= 4096
        and all(isinstance(value, bytes) for value in argv),
        "shell argv differs",
    )
    require(
        shell_family in SHELL_PROCESS_NAMES,
        "shell process family differs",
    )
    command: bytes | None = None
    index = 1
    while index < len(argv):
        option = argv[index]
        if option == b"--":
            break
        if option in {b"-", b"+"} or option[:1] not in {b"-", b"+"}:
            break
        if option.startswith(b"--"):
            require(
                shell_family == b"bash",
                "unproved long shell option",
            )
            name, separator, attached = option.partition(b"=")
            if separator:
                require(
                    name in BASH_LONG_ARGUMENT_OPTIONS and attached,
                    "unproved long shell option argument",
                )
                index += 1
                continue
            if name in BASH_LONG_OPTIONS:
                index += 1
                continue
            require(
                name in BASH_LONG_ARGUMENT_OPTIONS
                and index + 1 < len(argv)
                and argv[index + 1] != b"",
                "long shell option argument is absent",
            )
            index += 2
            continue
        prefix = option[:1]
        letters = option[1:]
        argument_options = (
            frozenset({ord("o"), ord("O")})
            if shell_family == b"bash"
            else frozenset({ord("o")})
        )
        if any(letter in argument_options for letter in letters):
            require(
                len(letters) == 1
                and index + 1 < len(argv)
                and argv[index + 1] != b"",
                "unproved short shell option argument",
            )
            index += 2
            continue
        if b"c" in letters:
            require(
                prefix == b"-"
                and letters.count(b"c") == 1
                and letters.endswith(b"c")
                and all(
                    letter
                    in (
                        BASH_SHORT_OPTIONS
                        if shell_family == b"bash"
                        else DASH_SHORT_OPTIONS
                    )
                    for letter in letters[:-1]
                )
                and command is None
                and index + 1 < len(argv),
                "shell process command is absent or repeated",
            )
            command = argv[index + 1]
            break
        require(
            all(
                letter
                in (
                    BASH_SHORT_OPTIONS
                    if shell_family == b"bash"
                    else DASH_SHORT_OPTIONS
                )
                for letter in letters
            ),
            "unproved short shell option",
        )
        index += 1
    if command is None:
        return ()
    require(
        b"\0" not in command and len(command) <= PROCESS_CMDLINE_MAX,
        "shell process command framing differs",
    )
    try:
        lexer = shlex.shlex(
            os.fsdecode(command),
            posix=True,
            punctuation_chars=";&|()",
        )
        lexer.commenters = ""
        lexer.whitespace_split = True
        values = tuple(os.fsencode(value) for value in lexer)
    except (UnicodeError, ValueError) as exc:
        raise RecoveryError("shell process command cannot be parsed") from exc
    require(
        len(values) <= 4096
        and all(len(value) <= PROCESS_CMDLINE_MAX for value in values),
        "shell process token bound differs",
    )
    return values


def process_observation_is_forbidden(
    executable: str,
    argv: Sequence[bytes],
    comm: str,
) -> bool:
    require(
        isinstance(executable, str)
        and isinstance(comm, str)
        and "\0" not in executable
        and "\0" not in comm
        and len(os.fsencode(executable)) <= PROCESS_EXE_MAX
        and len(os.fsencode(comm)) <= PROCESS_COMM_MAX
        and len(argv) <= 4096,
        "process observation framing differs",
    )
    executable_raw = _normalize_process_token(os.fsencode(executable))
    comm_raw = _normalize_process_token(os.fsencode(comm))
    normalized_argv = tuple(_normalize_process_token(value) for value in argv)
    if (
        _package_process_token(executable_raw)
        or _package_process_token(comm_raw)
        or any(_package_process_token(value) for value in normalized_argv)
    ):
        return True
    observed_names = {
        os.path.basename(executable_raw).lower(),
        os.path.basename(comm_raw).lower(),
    }
    if normalized_argv:
        observed_names.add(os.path.basename(normalized_argv[0]).lower())
    shell_families = observed_names & SHELL_PROCESS_NAMES
    if shell_families:
        shell_family = (
            b"bash"
            if b"bash" in shell_families
            else b"dash"
            if b"dash" in shell_families
            else b"sh"
        )
        return any(
            _package_process_token(value)
            for value in _shell_command_tokens(
                normalized_argv,
                shell_family,
            )
        )
    return False


def bounded_process_census(
    pids: Sequence[int],
    *,
    read_executable: Any,
    read_cmdline: Any,
    read_comm: Any,
    read_identity: Any,
) -> list[dict[str, Any]]:
    require(
        len(pids) <= PROCESS_ENTRY_MAX
        and all(type(pid) is int and 0 < pid < 2**31 for pid in pids),
        "process identifier census differs",
    )
    records: list[dict[str, Any]] = []
    for pid in pids:
        try:
            before = read_identity(pid)
            executable = read_executable(pid)
            cmdline = read_cmdline(pid)
            comm_raw = read_comm(pid)
            after = read_identity(pid)
        except (FileNotFoundError, ProcessLookupError):
            continue
        except PermissionError as exc:
            raise RecoveryError("process census permission failure") from exc
        require(
            before == after,
            "process identity changed during census",
        )
        require(
            isinstance(executable, str)
            and isinstance(cmdline, bytes)
            and isinstance(comm_raw, bytes)
            and len(cmdline) <= PROCESS_CMDLINE_MAX
            and len(comm_raw) <= PROCESS_COMM_MAX
            and (not cmdline or cmdline.endswith(b"\0"))
            and comm_raw.endswith(b"\n")
            and comm_raw.count(b"\n") == 1
            and b"\0" not in comm_raw,
            "process census observation differs",
        )
        try:
            comm = comm_raw[:-1].decode("utf-8", "strict")
        except UnicodeError as exc:
            raise RecoveryError("process comm decoding failed") from exc
        # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — An empty
        # option argument is semantically meaningful to a live shell.  Decode
        # the exact NUL-delimited vector and fail closed instead of erasing an
        # interior empty element before the package-process decision.
        argv = tuple(cmdline[:-1].split(b"\0")) if cmdline else ()
        require(
            len(argv) <= 4096
            and all(value != b"" for value in argv),
            "process argv framing differs",
        )
        if process_observation_is_forbidden(executable, argv, comm):
            records.append(
                {
                    "cmdline_sha256": sha256_bytes(cmdline),
                    "comm": comm,
                    "exe": executable,
                    "pid": pid,
                }
            )
            require(
                len(records) <= PROCESS_MATCH_MAX,
                "package process result exceeds bound",
            )
    return records


def _parse_process_starttime(raw: bytes, pid: int) -> int:
    require(
        isinstance(raw, bytes)
        and type(pid) is int
        and 0 < pid < 2**31
        and 0 < len(raw) <= PROCESS_STAT_MAX
        and raw.endswith(b"\n")
        and b"\0" not in raw,
        "process stat framing differs",
    )
    prefix, separator, suffix = raw[:-1].rpartition(b") ")
    require(
        separator == b") "
        and prefix.startswith(str(pid).encode("ascii") + b" ("),
        "process stat identity differs",
    )
    fields = suffix.split()
    require(
        len(fields) >= 20
        and len(fields[0]) == 1
        and fields[0].isalpha()
        and fields[19].isdigit(),
        "process stat field set differs",
    )
    return int(fields[19])


def _read_proc_bounded(path: Path, maximum: int) -> bytes:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        chunks: list[bytes] = []
        remaining = maximum + 1
        while remaining:
            block = os.read(descriptor, min(4096, remaining))
            if not block:
                break
            chunks.append(block)
            remaining -= len(block)
        raw = b"".join(chunks)
        require(len(raw) <= maximum, f"{path}: process field exceeds bound")
        return raw
    finally:
        os.close(descriptor)


def _process_identity(pid: int) -> tuple[int, ...]:
    root = Path("/proc") / str(pid)
    before = root.stat(follow_symlinks=False)
    starttime = _parse_process_starttime(
        _read_proc_bounded(root / "stat", PROCESS_STAT_MAX),
        pid,
    )
    after = root.stat(follow_symlinks=False)
    before_identity = (
        before.st_dev,
        before.st_ino,
        before.st_uid,
        before.st_gid,
    )
    after_identity = (
        after.st_dev,
        after.st_ino,
        after.st_uid,
        after.st_gid,
    )
    require(
        before_identity == after_identity,
        "process directory identity changed",
    )
    return (*after_identity, starttime)


def _one_process_snapshot() -> list[dict[str, Any]]:
    try:
        names = os.listdir("/proc")
    except PermissionError as exc:
        raise RecoveryError("cannot enumerate process census") from exc
    require(len(names) <= PROCESS_ENTRY_MAX, "process census exceeds bound")
    pids = sorted(
        int(name)
        for name in names
        if name.isascii() and name.isdigit() and int(name) > 0
    )

    def process_path(pid: int) -> Path:
        return Path("/proc") / str(pid)

    return bounded_process_census(
        pids,
        read_identity=_process_identity,
        read_executable=lambda pid: os.readlink(process_path(pid) / "exe"),
        read_cmdline=lambda pid: _read_proc_bounded(
            process_path(pid) / "cmdline",
            PROCESS_CMDLINE_MAX,
        ),
        read_comm=lambda pid: _read_proc_bounded(
            process_path(pid) / "comm",
            PROCESS_COMM_MAX,
        ),
    )


def process_snapshot(
    *,
    require_empty: bool = True,
) -> list[dict[str, Any]]:
    first = _one_process_snapshot()
    time.sleep(0.01)
    second = _one_process_snapshot()
    if require_empty:
        require(
            first == [] and second == [],
            "package-manager process is live",
        )
    return second


def _lock_identity(path: Path, descriptor: int) -> dict[str, Any]:
    metadata = os.fstat(descriptor)
    locator = path.lstat()
    require(
        stat.S_ISREG(metadata.st_mode)
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o640
        and metadata.st_nlink == 1
        and metadata.st_size == 0
        and stable_stat_tuple(metadata) == stable_stat_tuple(locator)
        and _xattr_records_fd(descriptor) == [],
        f"{path}: package lock identity differs",
    )
    return {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": str(path),
        "rdev": metadata.st_rdev,
        "size": metadata.st_size,
        "uid": metadata.st_uid,
        "xattrs": [],
    }


def parse_proc_locks(raw: bytes) -> list[dict[str, Any]]:
    require(
        raw == b"" or raw.endswith(b"\n"),
        "/proc/locks framing differs",
    )
    records: list[dict[str, Any]] = []
    for raw_line in raw.splitlines():
        try:
            line = raw_line.decode("ascii")
        except UnicodeDecodeError:
            continue
        fields = line.split()
        if len(fields) < 8:
            continue
        blocked = len(fields) > 1 and fields[1] == "->"
        offset = 1 if blocked else 0
        if len(fields) < 8 + offset:
            continue
        lock_id = fields[0].rstrip(":")
        device_fields = fields[5 + offset].split(":")
        if (
            not lock_id.isdigit()
            or len(device_fields) != 3
        ):
            continue
        try:
            major = int(device_fields[0], 16)
            minor = int(device_fields[1], 16)
            inode = int(device_fields[2], 10)
            pid = int(fields[4 + offset], 10)
        except ValueError:
            continue
        records.append(
            {
                "access": fields[3 + offset],
                "blocked": blocked,
                "device": os.makedev(major, minor),
                "end": fields[7 + offset],
                "inode": inode,
                "lock_id": int(lock_id, 10),
                "pid": pid,
                "scope": fields[2 + offset],
                "start": fields[6 + offset],
                "type": fields[1 + offset],
            }
        )
    return records


def proc_lock_records() -> list[dict[str, Any]]:
    return parse_proc_locks(
        _read_bounded_proc(
            Path("/proc/locks"),
            MAX_PROC_LOCKS_BYTES,
        )
    )


def _pidfd_alive(pidfd: int) -> bool:
    require(pidfd >= 0, "pidfd is unavailable")
    poller = select.poll()
    poller.register(
        pidfd,
        select.POLLIN | select.POLLERR | select.POLLHUP,
    )
    return poller.poll(0) == []


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — A blocked contender
# is insufficient: the forked pidfd identity must own the exact POSIX lock.
def validate_lock_holder(
    expected: Mapping[str, Any],
    *,
    pid: int,
    pidfd_alive: bool,
    records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    require(pid > 1 and pidfd_alive, "frontend lock-holder is not alive")
    exact_owner_keys = {
        "access",
        "blocked",
        "device",
        "end",
        "inode",
        "lock_id",
        "pid",
        "scope",
        "start",
        "type",
    }
    same_inode = [
        dict(item)
        for item in records
        if set(item) == exact_owner_keys
        and all(
            type(item.get(key)) is int
            for key in ("device", "inode", "lock_id", "pid")
        )
        and type(item.get("blocked")) is bool
        and item.get("device") == expected.get("device")
        and item.get("inode") == expected.get("inode")
        and item.get("type") == "POSIX"
        and item.get("scope") == "ADVISORY"
        and item.get("access") == "WRITE"
        and item.get("start") == "0"
        and item.get("end") == "EOF"
        and item.get("blocked") is False
    ]
    require(
        len(same_inode) == 1 and same_inode[0].get("pid") == pid,
        "frontend lock owner differs",
    )
    return same_inode[0]


def _authority_by_path(
    values: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    expected_keys = {
        "device",
        "gid",
        "inode",
        "mode",
        "nlink",
        "path",
        "rdev",
        "size",
        "uid",
        "xattrs",
    }
    require(
        all(
            isinstance(item, Mapping)
            and set(item) == expected_keys
            and all(
                type(item.get(key)) is int
                for key in (
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "nlink",
                    "rdev",
                    "size",
                    "uid",
                )
            )
            and item.get("device", 0) > 0
            and item.get("inode", 0) > 0
            and item.get("uid") == 0
            and item.get("gid") == 0
            and item.get("mode") == 0o640
            and item.get("nlink") == 1
            and item.get("rdev") == 0
            and item.get("size") == 0
            and item.get("xattrs") == []
            for item in values
        ),
        "package lock authority record differs",
    )
    result = {
        str(item.get("path")): dict(item)
        for item in values
        if isinstance(item, Mapping)
    }
    require(
        len(result) == len(values)
        and set(result) == set(map(str, LOCK_PATHS)),
        "package lock authority set differs",
    )
    return result


def probe_locks(
    *,
    exclude_frontend: bool = False,
    expected: Sequence[Mapping[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    expected_by_path = (
        _authority_by_path(expected)
        if expected is not None
        else None
    )
    opened: list[tuple[int, Path]] = []
    records: list[dict[str, Any]] = []
    try:
        for path in LOCK_PATHS:
            if exclude_frontend and path == FRONTEND_LOCK_PATH:
                continue
            descriptor = os.open(
                path,
                os.O_RDWR
                | os.O_CLOEXEC
                | os.O_NOFOLLOW
                | os.O_NONBLOCK,
            )
            try:
                identity = _lock_identity(path, descriptor)
                if expected_by_path is not None:
                    require(
                        identity == expected_by_path[str(path)],
                        f"{path}: pinned package lock identity differs",
                    )
                try:
                    fcntl.lockf(
                        descriptor,
                        fcntl.LOCK_EX | fcntl.LOCK_NB,
                    )
                except OSError as exc:
                    if exc.errno in {errno.EACCES, errno.EAGAIN}:
                        raise RecoveryError(
                            f"package-manager lock held: {path}"
                        ) from exc
                    raise
                opened.append((descriptor, path))
                records.append(identity)
            except BaseException:
                os.close(descriptor)
                raise
        expected_paths = {
            str(path)
            for path in LOCK_PATHS
            if not (exclude_frontend and path == FRONTEND_LOCK_PATH)
        }
        require(
            {item["path"] for item in records} == expected_paths,
            "observed package lock set differs",
        )
        return records
    finally:
        for descriptor, _ in reversed(opened):
            try:
                fcntl.lockf(descriptor, fcntl.LOCK_UN)
            finally:
                os.close(descriptor)


def _write_pipe_all(descriptor: int, raw: bytes) -> None:
    offset = 0
    while offset < len(raw):
        written = os.write(descriptor, raw[offset:])
        require(written > 0, "pipe write stopped")
        offset += written


def _read_line(descriptor: int, timeout_seconds: int = 10) -> bytes:
    selector = selectors.DefaultSelector()
    chunks: list[bytes] = []
    size = 0
    deadline = time.monotonic() + timeout_seconds
    try:
        os.set_blocking(descriptor, False)
        selector.register(descriptor, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            require(remaining > 0, "lock-holder response timed out")
            events = selector.select(min(0.25, remaining))
            if not events:
                continue
            block = os.read(descriptor, 129 - size)
            if not block:
                break
            chunks.append(block)
            size += len(block)
            require(size <= 128, "lock-holder response exceeds bound")
            if b"\n" in block:
                break
        raw = b"".join(chunks)
        require(
            raw.endswith(b"\n")
            and raw.count(b"\n") == 1
            and b"\0" not in raw,
            "lock-holder response framing differs",
        )
        return raw
    finally:
        selector.close()


def _retain_lock_holder_until_sigkill() -> None:
    """Retain the POSIX lock after parent/control-channel loss."""

    while True:
        try:
            signal.pause()
        except BaseException:
            # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Once
            # control authority is lost, no catchable exception may unwind
            # through the descriptor cleanup and release the independent
            # lock.  Only SIGKILL is an admitted terminal boundary.
            continue


def _lock_holder_child(
    control_fd: int,
    status_fd: int,
    expected: Mapping[str, Any],
) -> None:
    try:
        # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The holder is
        # the independent fail-closed authority.  KillMode=control-group must
        # not let SIGTERM release its lock while a safe-halted controller
        # remains stopped; only authenticated R or SIGKILL may end authority.
        signal.pthread_sigmask(
            signal.SIG_BLOCK,
            FINAL_UNLINK_BLOCKED_SIGNALS,
        )
        _close_child_descriptors({control_fd, status_fd})
        descriptor = os.open(
            FRONTEND_LOCK_PATH,
            os.O_RDWR
            | os.O_CLOEXEC
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )
        try:
            require(
                _lock_identity(FRONTEND_LOCK_PATH, descriptor)
                == dict(expected),
                "frontend lock inode changed",
            )
            fcntl.lockf(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            _write_pipe_all(status_fd, b"READY\n")
            try:
                command = os.read(control_fd, 2)
            except BaseException:
                _retain_lock_holder_until_sigkill()
                raise AssertionError("lock-holder retention returned")
            if command != b"R":
                # EOF or a substituted command is not release authority.
                # Retain the descriptor/lock until whole-unit SIGKILL rather
                # than falling through the outer exception cleanup.
                _retain_lock_holder_until_sigkill()
                raise AssertionError("lock-holder retention returned")
            fcntl.lockf(descriptor, fcntl.LOCK_UN)
            _write_pipe_all(status_fd, b"RELEASED\n")
        finally:
            os.close(descriptor)
        os._exit(0)
    except BaseException as exc:
        try:
            _write_pipe_all(
                status_fd,
                b"ERROR:" + type(exc).__name__.encode("ascii") + b"\n",
            )
        except BaseException:
            pass
        os._exit(125)


@dataclasses.dataclass
class FrontendLock:
    expected: dict[str, Any]
    all_authority: tuple[dict[str, Any], ...]
    pid: int
    pidfd: int
    control_fd: int
    status_fd: int
    released: bool = False

    @classmethod
    def acquire(
        cls,
        all_authority: Sequence[Mapping[str, Any]],
    ) -> "FrontendLock":
        expected_by_path = _authority_by_path(all_authority)
        expected = expected_by_path[str(FRONTEND_LOCK_PATH)]
        descriptor = os.open(
            FRONTEND_LOCK_PATH,
            os.O_RDWR
            | os.O_CLOEXEC
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )
        try:
            require(
                _lock_identity(FRONTEND_LOCK_PATH, descriptor) == expected,
                "frontend lock pre-fork identity differs",
            )
        finally:
            os.close(descriptor)
        require(
            hasattr(os, "pidfd_open"),
            "Linux pidfd_open is required",
        )
        control_read, control_write = os.pipe2(os.O_CLOEXEC)
        status_read, status_write = os.pipe2(os.O_CLOEXEC)
        pid = os.fork()
        if pid == 0:
            os.close(control_write)
            os.close(status_read)
            _lock_holder_child(control_read, status_write, expected)
            raise AssertionError("lock-holder returned")
        os.close(control_read)
        os.close(status_write)
        try:
            pidfd = os.pidfd_open(pid, 0)
        except BaseException as pidfd_error:
            cleanup_error: BaseException | None = None
            try:
                os.close(control_write)
                os.close(status_read)
            finally:
                try:
                    _bounded_reap_child(
                        pid,
                        graceful_seconds=0,
                        kill_seconds=5,
                        label="frontend lock acquire cleanup",
                        allow_already_reaped=True,
                    )
                except BaseException as cleanup_failure:
                    cleanup_error = cleanup_failure
            if cleanup_error is not None:
                raise RecoveryError(
                    "frontend lock acquire cleanup failed: "
                    f"{cleanup_error!r}"
                ) from pidfd_error
            raise
        token = cls(
            expected=dict(expected),
            all_authority=tuple(
                dict(item)
                for item in all_authority
            ),
            pid=pid,
            pidfd=pidfd,
            control_fd=control_write,
            status_fd=status_read,
        )
        try:
            require(
                _read_line(status_read) == b"READY\n",
                "frontend lock-holder did not become ready",
            )
            token.reattest()
            return token
        except BaseException:
            token.abort()
            raise

    def reattest(self) -> dict[str, Any]:
        require(not self.released, "frontend lock is released")
        descriptor = os.open(
            FRONTEND_LOCK_PATH,
            os.O_RDWR
            | os.O_CLOEXEC
            | os.O_NOFOLLOW
            | os.O_NONBLOCK,
        )
        acquired = False
        try:
            identity = _lock_identity(FRONTEND_LOCK_PATH, descriptor)
            require(identity == self.expected, "frontend lock identity changed")
            owner = validate_lock_holder(
                self.expected,
                pid=self.pid,
                pidfd_alive=_pidfd_alive(self.pidfd),
                records=proc_lock_records(),
            )
            try:
                fcntl.lockf(
                    descriptor,
                    fcntl.LOCK_EX | fcntl.LOCK_NB,
                )
                acquired = True
            except OSError as exc:
                require(
                    exc.errno in {errno.EACCES, errno.EAGAIN},
                    "frontend lock probe failed unexpectedly",
                )
        finally:
            if acquired:
                fcntl.lockf(descriptor, fcntl.LOCK_UN)
            os.close(descriptor)
        require(not acquired, "frontend lock does not exclude a contender")
        return {
            "holder_pid": self.pid,
            "identity": self.expected,
            "owner": owner,
            "posix_contender": "BLOCKED",
        }

    def abort(self) -> None:
        if self.released:
            return
        try:
            _write_pipe_all(self.control_fd, b"R")
        except BaseException:
            pass
        for descriptor in (self.control_fd, self.status_fd):
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            _bounded_reap_child(
                self.pid,
                graceful_seconds=5,
                kill_seconds=5,
                label="frontend lock abort",
                allow_already_reaped=True,
            )
        finally:
            if self.pidfd >= 0:
                os.close(self.pidfd)
                self.pidfd = -1
            self.released = True

    def release(self) -> dict[str, Any]:
        require(not self.released, "frontend lock already released")
        self.reattest()
        _write_pipe_all(self.control_fd, b"R")
        os.close(self.control_fd)
        self.control_fd = -1
        require(
            _read_line(self.status_fd) == b"RELEASED\n",
            "frontend lock release response differs",
        )
        os.close(self.status_fd)
        self.status_fd = -1
        try:
            wait_status, forced = _bounded_reap_child(
                self.pid,
                graceful_seconds=5,
                kill_seconds=5,
                label="frontend lock release",
            )
        finally:
            os.close(self.pidfd)
            self.pidfd = -1
            self.released = True
        require(
            not forced
            and wait_status is not None
            and os.waitstatus_to_exitcode(wait_status) == 0,
            "frontend lock-holder exit differs",
        )
        records = probe_locks(expected=self.all_authority)
        return {
            "holder_exit_code": 0,
            "holder_pid": self.pid,
            "identity": self.expected,
            "postrelease_locks": records,
            "status": "PASS",
        }


def make_sealed_memfd(raw: bytes) -> tuple[int, dict[str, Any]]:
    require(
        len(raw) == INVERSE_SELECTION_SIZE
        and sha256_bytes(raw) == INVERSE_SELECTION_SHA256
        and hasattr(os, "memfd_create"),
        "selection memfd input differs",
    )
    allow_sealing = getattr(os, "MFD_ALLOW_SEALING", 0x0002)
    cloexec = getattr(os, "MFD_CLOEXEC", 0x0001)
    descriptor = os.memfd_create(
        "llp0151-r4-inverse-selections",
        allow_sealing | cloexec,
    )
    try:
        _write_pipe_all(descriptor, raw)
        seals = MEMFD_REQUIRED_SEALS
        fcntl.fcntl(descriptor, fcntl.F_ADD_SEALS, seals)
        observed = fcntl.fcntl(descriptor, fcntl.F_GET_SEALS)
        metadata = os.fstat(descriptor)
        os.lseek(descriptor, 0, os.SEEK_SET)
        loaded = os.read(descriptor, len(raw) + 1)
        os.lseek(descriptor, 0, os.SEEK_SET)
        require(
            observed == seals
            and stat.S_ISREG(metadata.st_mode)
            and metadata.st_size == len(raw)
            and loaded == raw,
            "write-sealed selection memfd differs",
        )
        return descriptor, {
            "seals": observed,
            "sha256": sha256_bytes(loaded),
            "size": len(loaded),
        }
    except BaseException:
        os.close(descriptor)
        raise


def verify_failure_provenance() -> dict[str, Any]:
    validate_protected_directory(FAILURE_ROOT)
    result, result_raw = read_exact_canonical_json(
        FAILURE_RESULT,
        size=FAILURE_RESULT_SIZE,
        sha256=FAILURE_RESULT_SHA256,
    )
    require(
        isinstance(result, dict)
        and result.get("status") == "FAIL"
        and result.get("recovery_path") == "QUARANTINE"
        and result.get("package_services_quarantined") is True
        and isinstance(result.get("quarantine"), dict)
        and result["quarantine"].get("status") == "QUARANTINED"
        and result["quarantine"].get("errors") == []
        and isinstance(result.get("termination_boundary"), dict)
        and result["termination_boundary"].get("status") == "PASS",
        "launcher failure/quarantine provenance differs",
    )
    intent, intent_raw = read_exact_canonical_json(
        FAILURE_INTENT,
        size=FAILURE_INTENT_SIZE,
        sha256=FAILURE_INTENT_SHA256,
    )
    require(
        isinstance(intent, dict)
        and intent.get("evidence_root") == str(FAILURE_ROOT)
        and intent.get("execution_profile")
        == "ubuntu-exact-pixel-v5-presenter-superset-v4"
        and intent.get("mode") == "execute"
        and isinstance(intent.get("launcher"), dict)
        and intent["launcher"].get("sha256") == FAILURE_LAUNCHER_SHA256
        and isinstance(intent.get("controller"), dict)
        and intent["controller"].get("sha256")
        == FAILURE_CONTROLLER_SHA256
        and intent.get("service_prestate") == FINAL_SERVICE_STATES
        and isinstance(intent.get("policy_target_prestate"), dict)
        and intent["policy_target_prestate"].get("status")
        == "ABSENT_DURABLE"
        and intent.get("state_machine")
        == "llp0151-r4-restore-or-quarantine-v1"
        and intent.get("status") == "INTENT_DURABLE_BEFORE_QUARANTINE"
        and intent.get("unit") == FAILURE_UNIT,
        "launcher intent provenance differs",
    )
    controller, controller_raw = read_exact_canonical_json(
        FAILURE_ROOT / "controller.v1.json",
        size=FAILURE_CONTROLLER_RECORD_SIZE,
        sha256=FAILURE_CONTROLLER_RECORD_SHA256,
    )
    require(
        isinstance(controller, dict)
        and controller.get("controller_sha256")
        == FAILURE_CONTROLLER_SHA256
        and controller.get("mode") == "execute"
        and controller.get("transient_unit") == FAILURE_UNIT,
        "failed controller provenance differs",
    )
    armed, armed_raw = read_exact_canonical_json(
        FAILURE_ROOT / "remove-armed.v1.json",
        size=FAILURE_REMOVE_ARMED_SIZE,
        sha256=FAILURE_REMOVE_ARMED_SHA256,
    )
    require(
        isinstance(armed, dict)
        and armed.get("package_names_sha256") == PACKAGE_NAMES_SHA256
        and armed.get("poststate_sha256") == TARGET_QUERY_SHA256,
        "failed mutation arm record differs",
    )
    primary, primary_raw = read_exact_canonical_json(
        FAILURE_ROOT / "primary-postmutation-failure.v1.json",
        size=FAILURE_PRIMARY_SIZE,
        sha256=FAILURE_PRIMARY_SHA256,
    )
    require(
        isinstance(primary, dict)
        and primary.get("mutation_started") is True
        and primary.get("status") == "PRIMARY_POSTMUTATION_FAILURE",
        "primary failure record differs",
    )
    deinstall, deinstall_metadata, deinstall_xattrs = read_stable_regular(
        FAILURE_ROOT / "dpkg-call-03.stdin.bin",
        maximum=DEINSTALL_SELECTION_SIZE,
    )
    require(
        len(deinstall) == DEINSTALL_SELECTION_SIZE
        and sha256_bytes(deinstall) == DEINSTALL_SELECTION_SHA256
        and deinstall_metadata.st_uid == 0
        and deinstall_metadata.st_gid == 0
        and stat.S_IMODE(deinstall_metadata.st_mode) == 0o600
        and deinstall_metadata.st_nlink == 1
        and deinstall_xattrs == (),
        "admitted selection evidence identity differs",
    )
    return {
        "armed_sha256": sha256_bytes(armed_raw),
        "controller_sha256": sha256_bytes(controller_raw),
        "deinstall": deinstall,
        "intent_sha256": sha256_bytes(intent_raw),
        "primary_failure_sha256": sha256_bytes(primary_raw),
        "result_sha256": sha256_bytes(result_raw),
    }


@dataclasses.dataclass
class Runtime:
    apt_mark: PinnedExecutable
    dpkg: PinnedExecutable
    dpkg_query: PinnedExecutable
    systemctl: PinnedExecutable
    dpkg_invocations: list[tuple[str, ...]]
    lock_authority: tuple[dict[str, Any], ...]

    @classmethod
    def open(cls) -> "Runtime":
        return cls(
            apt_mark=PinnedExecutable.open("/usr/bin/apt-mark"),
            dpkg=PinnedExecutable.open("/usr/bin/dpkg"),
            dpkg_query=PinnedExecutable.open("/usr/bin/dpkg-query"),
            systemctl=PinnedExecutable.open("/usr/bin/systemctl"),
            dpkg_invocations=[],
            lock_authority=(),
        )

    def close(self) -> None:
        for executable in (
            self.apt_mark,
            self.dpkg,
            self.dpkg_query,
            self.systemctl,
        ):
            executable.close()

    def run(
        self,
        executable: PinnedExecutable,
        argv: Sequence[str],
        evidence: Evidence,
        label: str,
        *,
        environment: Mapping[str, str] = BASE_ENVIRONMENT,
        stdin_fd: int | None = None,
        timeout_seconds: int = 300,
    ) -> CommandResult:
        if executable is self.dpkg:
            self.dpkg_invocations.append(tuple(argv))
        result = run_pinned(
            executable,
            argv,
            environment=environment,
            stdin_fd=stdin_fd,
            timeout_seconds=timeout_seconds,
        )
        evidence.record_command(label, result)
        return result


@dataclasses.dataclass(frozen=True)
class GateState:
    apt_auto: bytes
    apt_manual: bytes
    contract: SelectionContract
    extended_states: bytes
    lock_authority: tuple[dict[str, Any], ...]
    package_processes: tuple[dict[str, Any], ...]
    path_snapshot: dict[str, Any]
    query: bytes
    state: str
    status: bytes
    status_old: bytes
    trigger_query: bytes


def read_status_pair() -> tuple[bytes, bytes]:
    status_raw, status_metadata, status_xattrs = read_stable_regular(
        DPKG_STATUS,
        maximum=CURRENT_STATUS_SIZE,
    )
    old_raw, old_metadata, old_xattrs = read_stable_regular(
        DPKG_STATUS_OLD,
        maximum=CURRENT_STATUS_SIZE,
    )
    for label, metadata, xattrs in (
        ("status", status_metadata, status_xattrs),
        ("status-old", old_metadata, old_xattrs),
    ):
        require(
            metadata.st_uid == 0
            and metadata.st_gid == 0
            and stat.S_IMODE(metadata.st_mode) == 0o644
            and metadata.st_nlink == 1
            and xattrs == (),
            f"dpkg {label} filesystem identity differs",
        )
    return status_raw, old_raw


def _query(
    runtime: Runtime,
    evidence: Evidence,
    label: str,
) -> bytes:
    result = runtime.run(
        runtime.dpkg_query,
        QUERY_ARGV,
        evidence,
        label,
    )
    require_clean_command(result, label=label, empty_stdout=False)
    return result.stdout


def _trigger_query(
    runtime: Runtime,
    evidence: Evidence,
    label: str,
    *,
    query_raw: bytes,
) -> bytes:
    result = runtime.run(
        runtime.dpkg_query,
        TRIGGER_QUERY_ARGV,
        evidence,
        label,
    )
    require_clean_command(result, label=label, empty_stdout=False)
    validate_trigger_query(result.stdout, query_raw=query_raw)
    return result.stdout


def _apt_marks(
    runtime: Runtime,
    evidence: Evidence,
    phase: str,
) -> tuple[bytes, bytes]:
    automatic = runtime.run(
        runtime.apt_mark,
        ("/usr/bin/apt-mark", "showauto"),
        evidence,
        f"apt-mark-auto-{phase}",
    )
    manual = runtime.run(
        runtime.apt_mark,
        ("/usr/bin/apt-mark", "showmanual"),
        evidence,
        f"apt-mark-manual-{phase}",
    )
    require_clean_command(
        automatic,
        label=f"apt automatic marks {phase}",
        empty_stdout=False,
    )
    require_clean_command(
        manual,
        label=f"apt manual marks {phase}",
        empty_stdout=False,
    )
    parse_mark_output(
        automatic.stdout,
        expected_count=EXPECTED_AUTOMATIC_COUNT,
    )
    parse_mark_output(
        manual.stdout,
        expected_count=EXPECTED_MANUAL_COUNT,
    )
    baseline_auto, auto_metadata, auto_xattrs = read_stable_regular(
        FAILURE_ROOT / "apt-mark-auto-preflight.stdout.bin",
        maximum=FAILURE_APT_AUTO_SIZE,
    )
    baseline_manual, manual_metadata, manual_xattrs = read_stable_regular(
        FAILURE_ROOT / "apt-mark-manual-preflight.stdout.bin",
        maximum=FAILURE_APT_MANUAL_SIZE,
    )
    require(
        len(baseline_auto) == FAILURE_APT_AUTO_SIZE
        and sha256_bytes(baseline_auto) == FAILURE_APT_AUTO_SHA256
        and auto_metadata.st_uid == 0
        and auto_metadata.st_gid == 0
        and stat.S_IMODE(auto_metadata.st_mode) == 0o600
        and auto_metadata.st_nlink == 1
        and auto_xattrs == ()
        and len(baseline_manual) == FAILURE_APT_MANUAL_SIZE
        and sha256_bytes(baseline_manual) == FAILURE_APT_MANUAL_SHA256
        and manual_metadata.st_uid == 0
        and manual_metadata.st_gid == 0
        and stat.S_IMODE(manual_metadata.st_mode) == 0o600
        and manual_metadata.st_nlink == 1
        and manual_xattrs == ()
        and automatic.stdout == baseline_auto
        and manual.stdout == baseline_manual,
        "exact APT mark evidence or live sets differ from admitted prestate",
    )
    return automatic.stdout, manual.stdout


def _extended_states() -> bytes:
    raw, metadata, xattrs = read_stable_regular(
        EXTENDED_STATES,
        maximum=EXTENDED_STATES_SIZE,
    )
    require(
        len(raw) == EXTENDED_STATES_SIZE
        and sha256_bytes(raw) == EXTENDED_STATES_SHA256
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == 0o644
        and metadata.st_nlink == 1
        and xattrs == (),
        "APT extended_states identity differs",
    )
    return raw


def _dpkg_readonly_checks(
    runtime: Runtime,
    evidence: Evidence,
    names: Sequence[str],
    phase: str,
    *,
    frontend_held: bool = False,
) -> None:
    environment = (
        DPKG_LOCKED_ENVIRONMENT if frontend_held else BASE_ENVIRONMENT
    )
    audit = runtime.run(
        runtime.dpkg,
        ("/usr/bin/dpkg", "--audit"),
        evidence,
        f"dpkg-audit-{phase}",
        environment=environment,
    )
    require_clean_command(audit, label=f"dpkg audit {phase}")
    verify = runtime.run(
        runtime.dpkg,
        ("/usr/bin/dpkg", "--verify", *names),
        evidence,
        f"dpkg-verify-{phase}",
        environment=environment,
        timeout_seconds=600,
    )
    require_clean_command(verify, label=f"dpkg verify {phase}")


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Credit requires
# exact ordered A/V/M profiles; equal sets or counts cannot substitute.
def verify_dpkg_invocation_graph(
    invocations: Sequence[Sequence[str]],
    *,
    names: Sequence[str],
    profile: str,
) -> None:
    exact_names = tuple(names)
    names_raw = ("\n".join(exact_names) + "\n").encode("ascii")
    require(
        len(exact_names) == len(set(exact_names)) == 159
        and list(exact_names) == sorted(exact_names)
        and sha256_bytes(names_raw) == PACKAGE_NAMES_SHA256,
        "dpkg verify package-name authority differs",
    )
    verify_argv = ("/usr/bin/dpkg", "--verify", *exact_names)
    profiles = {
        "preflight": (AUDIT_ARGV, verify_argv),
        "idempotent-repair": (AUDIT_ARGV, verify_argv),
        "dirty-repair": (
            AUDIT_ARGV,
            verify_argv,
            AUDIT_ARGV,
            verify_argv,
            MUTATION_ARGV,
            AUDIT_ARGV,
            verify_argv,
        ),
        "idempotent-finalize": (AUDIT_ARGV, verify_argv),
        "quarantined-finalize": (
            AUDIT_ARGV,
            verify_argv,
            AUDIT_ARGV,
            verify_argv,
        ),
    }
    require(profile in profiles, "dpkg invocation profile differs")
    observed = tuple(tuple(value) for value in invocations)
    require(
        observed == profiles[profile],
        f"dpkg invocation sequence differs for {profile}",
    )


def _parse_canonical_json_bytes(raw: bytes, label: str) -> Any:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RecoveryError(f"{label}: invalid JSON: {exc}") from exc
    require(
        canonical_bytes(value) == raw,
        f"{label}: JSON is not canonical",
    )
    return value


def _repair_gate_command_sequence(
    phase: str,
    names: Sequence[str],
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    service_properties = (
        "ActiveState,Job,LoadState,SubState,UnitFileState"
    )
    failure_properties = (
        "ActiveState,ControlGroup,Job,LoadState,MainPID,SubState"
    )
    verify_argv = ("/usr/bin/dpkg", "--verify", *tuple(names))
    commands: list[tuple[str, tuple[str, ...]]] = []
    for index, unit in enumerate(PACKAGE_UNITS):
        commands.append(
            (
                f"service-{phase}-{index:02d}",
                (
                    "/usr/bin/systemctl",
                    "show",
                    unit,
                    f"--property={service_properties}",
                    "--no-pager",
                ),
            )
        )
    commands.extend(
        (
            (
                f"failure-unit-{phase}",
                (
                    "/usr/bin/systemctl",
                    "show",
                    FAILURE_UNIT,
                    f"--property={failure_properties}",
                    "--no-pager",
                ),
            ),
            (f"dpkg-query-{phase}", QUERY_ARGV),
            (f"dpkg-trigger-query-{phase}", TRIGGER_QUERY_ARGV),
            (
                f"apt-mark-auto-{phase}",
                ("/usr/bin/apt-mark", "showauto"),
            ),
            (
                f"apt-mark-manual-{phase}",
                ("/usr/bin/apt-mark", "showmanual"),
            ),
            (f"dpkg-audit-{phase}", AUDIT_ARGV),
            (f"dpkg-verify-{phase}", verify_argv),
        )
    )
    return tuple(commands)


def _expected_dirty_repair_commands(
    names: Sequence[str],
) -> tuple[tuple[str, tuple[str, ...]], ...]:
    terminal_properties = (
        "ActiveState,Job,LoadState,SubState,UnitFileState"
    )
    terminal = tuple(
        (
            f"service-terminal-{index:02d}",
            (
                "/usr/bin/systemctl",
                "show",
                unit,
                f"--property={terminal_properties}",
                "--no-pager",
            ),
        )
        for index, unit in enumerate(PACKAGE_UNITS)
    )
    return (
        *_repair_gate_command_sequence("initial", names),
        *_repair_gate_command_sequence("armed", names),
        ("dpkg-set-selections", MUTATION_ARGV),
        *_repair_gate_command_sequence("postrepair", names),
        *terminal,
    )


def _validate_repair_command_graph(
    graph: Mapping[str, Any],
    manifested_raw: Mapping[str, bytes],
    *,
    names: Sequence[str],
) -> None:
    expected = _expected_dirty_repair_commands(names)
    require(
        set(graph) == {"commands", "count"}
        and type(graph.get("count")) is int
        and graph.get("count") == len(expected)
        and isinstance(graph.get("commands"), list)
        and len(graph["commands"]) == len(expected),
        "repair command graph shape differs",
    )
    expected_labels = [label for label, _ in expected]
    require(
        len(expected_labels) == len(set(expected_labels)),
        "repair command label authority differs",
    )
    result_names = {
        name
        for name in manifested_raw
        if name.endswith(".result.v1.json")
    }
    require(
        result_names
        == {f"{label}.result.v1.json" for label in expected_labels},
        "repair command-result file set differs",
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
            and observed.get("label") == label
            and observed.get("argv") == list(argv)
            and type(observed.get("returncode")) is int
            and observed.get("returncode") == 0
            and observed.get("stderr_sha256") == EMPTY_SHA256,
            f"repair command graph entry differs: {label}",
        )
        result_name = f"{label}.result.v1.json"
        stdout_name = f"{label}.stdout.bin"
        stderr_name = f"{label}.stderr.bin"
        require(
            result_name in manifested_raw
            and stdout_name in manifested_raw
            and stderr_name in manifested_raw
            and exact_json_equal(
                _parse_canonical_json_bytes(
                    manifested_raw[result_name],
                    result_name,
                ),
                observed,
            )
            and sha256_bytes(manifested_raw[stdout_name])
            == observed["stdout_sha256"]
            and sha256_bytes(manifested_raw[stderr_name])
            == observed["stderr_sha256"],
            f"repair command artifact join differs: {label}",
        )
        require(
            manifested_raw[stderr_name] == b"",
            f"repair command stderr is nonempty: {label}",
        )
    _validate_repair_command_semantics(
        manifested_raw,
        names=names,
    )


def _manifested_json_value(
    manifested_raw: Mapping[str, bytes],
    name: str,
) -> Any:
    require(name in manifested_raw, f"repair semantic artifact absent: {name}")
    return _parse_canonical_json_bytes(manifested_raw[name], name)


def _manifested_command_stdout(
    manifested_raw: Mapping[str, bytes],
    label: str,
) -> bytes:
    name = f"{label}.stdout.bin"
    require(name in manifested_raw, f"repair command stdout absent: {label}")
    return manifested_raw[name]


def _validate_repair_gate_semantics(
    manifested_raw: Mapping[str, bytes],
) -> dict[str, Mapping[str, Any]]:
    phases = ("initial", "armed", "postrepair")
    expected_state = {
        "initial": "dirty",
        "armed": "dirty",
        "postrepair": "repaired",
    }
    expected_query_sha256 = {
        "initial": CURRENT_QUERY_SHA256,
        "armed": CURRENT_QUERY_SHA256,
        "postrepair": TARGET_QUERY_SHA256,
    }
    expected_status = {
        "initial": (
            CURRENT_STATUS_SIZE,
            CURRENT_STATUS_SHA256,
            ORIGINAL_STATUS_OLD_SIZE,
            ORIGINAL_STATUS_OLD_SHA256,
        ),
        "armed": (
            CURRENT_STATUS_SIZE,
            CURRENT_STATUS_SHA256,
            ORIGINAL_STATUS_OLD_SIZE,
            ORIGINAL_STATUS_OLD_SHA256,
        ),
        "postrepair": (
            REPAIRED_STATUS_SIZE,
            REPAIRED_STATUS_SHA256,
            CURRENT_STATUS_SIZE,
            CURRENT_STATUS_SHA256,
        ),
    }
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
    presenter_keys = {
        "claim_scope",
        "path_count",
        "records",
        "snapshot_sha256",
    }
    gates: dict[str, Mapping[str, Any]] = {}
    presenters: dict[str, Mapping[str, Any]] = {}
    semantic_raw: dict[str, dict[str, bytes]] = {}
    for phase in phases:
        gate = _manifested_json_value(
            manifested_raw,
            f"gate-{phase}.v1.json",
        )
        presenter = _manifested_json_value(
            manifested_raw,
            f"presenter-path-{phase}.v1.json",
        )
        query = _manifested_command_stdout(
            manifested_raw,
            f"dpkg-query-{phase}",
        )
        trigger = _manifested_command_stdout(
            manifested_raw,
            f"dpkg-trigger-query-{phase}",
        )
        apt_auto = _manifested_command_stdout(
            manifested_raw,
            f"apt-mark-auto-{phase}",
        )
        apt_manual = _manifested_command_stdout(
            manifested_raw,
            f"apt-mark-manual-{phase}",
        )
        status_name = f"status-{phase}.bin"
        status_old_name = f"status-old-{phase}.bin"
        inverse_name = f"inverse-selections-{phase}.bin"
        extended_name = f"extended-states-{phase}.bin"
        require(
            all(
                name in manifested_raw
                for name in (
                    status_name,
                    status_old_name,
                    inverse_name,
                    extended_name,
                )
            ),
            f"repair gate raw artifact set differs: {phase}",
        )
        status = manifested_raw[status_name]
        status_old = manifested_raw[status_old_name]
        inverse = manifested_raw[inverse_name]
        extended = manifested_raw[extended_name]
        status_size, status_sha, old_size, old_sha = expected_status[
            phase
        ]
        require(
            isinstance(gate, dict)
            and set(gate) == gate_keys
            and gate.get("state") == expected_state[phase]
            and type(gate.get("package_count")) is int
            and gate.get("package_count") == 159
            and gate.get("package_names_sha256") == PACKAGE_NAMES_SHA256
            and gate.get("package_processes") == []
            and isinstance(gate.get("lock_authority"), list)
            and type(gate.get("path_count")) is int
            and gate.get("path_count") == CURRENT_PATH_COUNT
            and gate.get("query_sha256") == sha256_bytes(query)
            and gate.get("query_sha256")
            == expected_query_sha256[phase]
            and gate.get("trigger_query_sha256")
            == sha256_bytes(trigger)
            and gate.get("apt_auto_sha256") == sha256_bytes(apt_auto)
            and gate.get("apt_auto_sha256") == FAILURE_APT_AUTO_SHA256
            and gate.get("apt_manual_sha256")
            == sha256_bytes(apt_manual)
            and gate.get("apt_manual_sha256")
            == FAILURE_APT_MANUAL_SHA256
            and gate.get("extended_states_sha256")
            == sha256_bytes(extended)
            and gate.get("extended_states_sha256")
            == EXTENDED_STATES_SHA256
            and gate.get("inverse_selection_sha256")
            == sha256_bytes(inverse)
            and gate.get("inverse_selection_sha256")
            == INVERSE_SELECTION_SHA256
            and gate.get("status_sha256") == sha256_bytes(status)
            and gate.get("status_sha256") == status_sha
            and gate.get("status_old_sha256")
            == sha256_bytes(status_old)
            and gate.get("status_old_sha256") == old_sha
            and len(status) == status_size
            and len(status_old) == old_size
            and len(inverse) == INVERSE_SELECTION_SIZE
            and len(extended) == EXTENDED_STATES_SIZE
            and len(apt_auto) == FAILURE_APT_AUTO_SIZE
            and len(apt_manual) == FAILURE_APT_MANUAL_SIZE,
            f"repair gate digest/raw join differs: {phase}",
        )
        _authority_by_path(gate["lock_authority"])
        parse_query(query)
        validate_trigger_query(trigger, query_raw=query)
        parse_mark_output(
            apt_auto,
            expected_count=EXPECTED_AUTOMATIC_COUNT,
        )
        parse_mark_output(
            apt_manual,
            expected_count=EXPECTED_MANUAL_COUNT,
        )
        require(
            isinstance(presenter, dict)
            and set(presenter) == presenter_keys
            and presenter.get("claim_scope")
            == (
                "complete package-declared plus reviewed-generated-output "
                "path union"
            )
            and type(presenter.get("path_count")) is int
            and presenter.get("path_count") == CURRENT_PATH_COUNT
            and isinstance(presenter.get("records"), list)
            and len(presenter["records"]) == CURRENT_PATH_COUNT
            and presenter.get("snapshot_sha256")
            == sha256_bytes(canonical_bytes(presenter["records"]))
            and presenter.get("snapshot_sha256")
            == CURRENT_PATH_SNAPSHOT_SHA256
            and gate.get("path_snapshot_sha256")
            == presenter.get("snapshot_sha256"),
            f"repair presenter/gate join differs: {phase}",
        )
        gates[phase] = gate
        presenters[phase] = presenter
        semantic_raw[phase] = {
            "apt_auto": apt_auto,
            "apt_manual": apt_manual,
            "extended": extended,
            "inverse": inverse,
            "query": query,
            "status": status,
            "status_old": status_old,
            "trigger": trigger,
        }
    require(
        exact_json_equal(
            gates["initial"]["lock_authority"],
            gates["armed"]["lock_authority"],
        )
        and exact_json_equal(
            gates["armed"]["lock_authority"],
            gates["postrepair"]["lock_authority"],
        )
        and exact_json_equal(
            presenters["initial"],
            presenters["armed"],
        )
        and exact_json_equal(
            presenters["armed"],
            presenters["postrepair"],
        )
        and semantic_raw["initial"] == semantic_raw["armed"]
        and semantic_raw["postrepair"]["apt_auto"]
        == semantic_raw["armed"]["apt_auto"]
        and semantic_raw["postrepair"]["apt_manual"]
        == semantic_raw["armed"]["apt_manual"]
        and semantic_raw["postrepair"]["extended"]
        == semantic_raw["armed"]["extended"]
        and semantic_raw["postrepair"]["inverse"]
        == semantic_raw["armed"]["inverse"],
        "repair cross-phase gate semantics differ",
    )
    return gates


def _validate_repair_command_semantics(
    manifested_raw: Mapping[str, bytes],
    *,
    names: Sequence[str],
) -> None:
    del names
    _validate_repair_gate_semantics(manifested_raw)
    for phase in ("initial", "armed", "postrepair"):
        for index, unit in enumerate(PACKAGE_UNITS):
            observed = parse_systemd_show(
                _manifested_command_stdout(
                    manifested_raw,
                    f"service-{phase}-{index:02d}",
                )
            )
            require(
                observed == QUARANTINE_SERVICE_STATES[unit],
                f"repair service stdout semantics differ: {phase}/{unit}",
            )
        parse_failure_unit_show(
            _manifested_command_stdout(
                manifested_raw,
                f"failure-unit-{phase}",
            )
        )
        for family in ("dpkg-audit", "dpkg-verify"):
            require(
                _manifested_command_stdout(
                    manifested_raw,
                    f"{family}-{phase}",
                )
                == b"",
                f"repair {family} stdout is nonempty: {phase}",
            )
    for index, unit in enumerate(PACKAGE_UNITS):
        observed = parse_systemd_show(
            _manifested_command_stdout(
                manifested_raw,
                f"service-terminal-{index:02d}",
            )
        )
        require(
            observed == QUARANTINE_SERVICE_STATES[unit],
            f"repair terminal service stdout differs: {unit}",
        )
    require(
        _manifested_command_stdout(
            manifested_raw,
            "dpkg-set-selections",
        )
        == b"",
        "repair mutation stdout is nonempty",
    )


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Finalization replays
# the sealed repair command graph and cross-joins its controller, exact lock
# owner, sealed mutation input/result, and postrelease lock identities.
def _validate_repair_transaction_records(
    *,
    command_graph: Mapping[str, Any],
    controller_record: Mapping[str, Any],
    expected_controller_sha256: str,
    invocation_claim: Mapping[str, Any],
    lock_acquired: Mapping[str, Any],
    lock_authority: Sequence[Mapping[str, Any]],
    lock_released: Mapping[str, Any],
    manifested_raw: Mapping[str, bytes],
    memfd_record: Mapping[str, Any],
    mutation_armed: Mapping[str, Any],
    mutation_result: Mapping[str, Any],
    names: Sequence[str],
    root: Path,
) -> None:
    controller = controller_record.get("controller")
    require(
        set(controller_record)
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
        and isinstance(controller, dict)
        and set(controller)
        == {
            "device",
            "gid",
            "inode",
            "mode",
            "mtime_ns",
            "nlink",
            "path",
            "sha256",
            "size",
            "uid",
            "xattrs",
        }
        and all(
            type(controller.get(key)) is int
            for key in (
                "device",
                "gid",
                "inode",
                "mode",
                "mtime_ns",
                "nlink",
                "size",
                "uid",
            )
        )
        and controller.get("device", 0) > 0
        and controller.get("inode", 0) > 0
        and controller.get("mtime_ns", 0) > 0
        and 0 < controller.get("size", 0) <= 2 * 1024 * 1024
        and controller.get("sha256") == expected_controller_sha256
        and controller.get("uid") == 0
        and controller.get("gid") == 0
        and controller.get("mode") == 0o755
        and controller.get("nlink") == 1
        and controller.get("xattrs") == []
        and isinstance(controller.get("path"), str)
        and Path(controller["path"]).is_absolute()
        and Path(controller["path"]).parent == RESTORE_PARENT
        and Path(controller["path"]).name
        == (
            "llp0151-r4-selection-recovery-"
            f"{expected_controller_sha256}.py"
        )
        and controller_record.get("argv")
        == [
            controller["path"],
            "--mode",
            "repair",
            "--evidence-root",
            str(root),
            "--expected-controller-sha256",
            expected_controller_sha256,
        ]
        and controller_record.get("evidence_root") == str(root)
        and controller_record.get("failure_controller_sha256")
        == FAILURE_CONTROLLER_SHA256
        and controller_record.get("failure_launcher_sha256")
        == FAILURE_LAUNCHER_SHA256
        and controller_record.get("failure_root") == str(FAILURE_ROOT)
        and controller_record.get("mode") == "repair",
        "repair controller/evidence-root join differs",
    )
    _validate_python_runtime_record(controller_record["interpreter"])

    lock_by_path = _authority_by_path(lock_authority)
    frontend_identity = lock_by_path[str(FRONTEND_LOCK_PATH)]
    require(
        set(lock_acquired)
        == {
            "holder_pid",
            "identity",
            "owner",
            "posix_contender",
            "status",
        }
        and lock_acquired.get("status") == "PASS"
        and exact_json_equal(
            lock_acquired.get("identity"),
            frontend_identity,
        )
        and lock_acquired.get("posix_contender") == "BLOCKED"
        and type(lock_acquired.get("holder_pid")) is int
        and isinstance(lock_acquired.get("owner"), dict),
        "repair frontend-lock acquisition differs",
    )
    owner = validate_lock_holder(
        frontend_identity,
        pid=lock_acquired["holder_pid"],
        pidfd_alive=True,
        records=[lock_acquired["owner"]],
    )
    require(
        exact_json_equal(owner, lock_acquired["owner"]),
        "repair frontend-lock owner join differs",
    )

    required_seals = MEMFD_REQUIRED_SEALS
    exact_memfd = {
        "seals": required_seals,
        "selection": "same_sealed_fd",
        "sha256": INVERSE_SELECTION_SHA256,
        "size": INVERSE_SELECTION_SIZE,
        "status": "PASS",
    }
    memfd_input = {
        key: exact_memfd[key]
        for key in ("seals", "sha256", "size")
    }
    acquired_proof = {
        key: lock_acquired[key]
        for key in (
            "holder_pid",
            "identity",
            "owner",
            "posix_contender",
        )
    }
    require(
        exact_json_equal(memfd_record, exact_memfd)
        and exact_json_equal(
            mutation_armed,
            {
                "argv": list(MUTATION_ARGV),
                "failure_root": str(FAILURE_ROOT),
                "frontend_lock": acquired_proof,
                "input": memfd_input,
                "status": "DURABLE_BEFORE_MUTATION",
            },
        )
        and exact_json_equal(
            mutation_result,
            {
                "argv": list(MUTATION_ARGV),
                "label": "dpkg-set-selections",
                "returncode": 0,
                "stderr_sha256": EMPTY_SHA256,
                "stdout_sha256": EMPTY_SHA256,
            },
        ),
        "repair mutation/input/result join differs",
    )
    terminal = _manifested_json_value(
        manifested_raw,
        "terminal-quarantine-under-lock.v1.json",
    )
    terminal_policy = (
        terminal.get("policy")
        if isinstance(terminal, dict)
        else None
    )
    require(
        isinstance(terminal, dict)
        and set(terminal)
        == {
            "lock_owner",
            "policy",
            "service_states",
            "status",
        }
        and exact_json_equal(terminal.get("lock_owner"), acquired_proof)
        and terminal.get("service_states") == QUARANTINE_SERVICE_STATES
        and terminal.get("status") == "PASS_UNDER_FRONTEND_LOCK"
        and isinstance(terminal_policy, dict)
        and set(terminal_policy) == {"source", "target"}
        and isinstance(terminal_policy["source"], dict)
        and isinstance(terminal_policy["target"], dict)
        and terminal_policy["source"].get("path") == str(POLICY_SOURCE)
        and type(terminal_policy["source"].get("device")) is int
        and type(terminal_policy["source"].get("inode")) is int
        and (
            terminal_policy["source"].get("device"),
            terminal_policy["source"].get("inode"),
        )
        == (POLICY_SOURCE_DEVICE, POLICY_SOURCE_INODE)
        and terminal_policy["target"].get("path") == str(POLICY_TARGET)
        and type(terminal_policy["target"].get("device")) is int
        and type(terminal_policy["target"].get("inode")) is int
        and (
            terminal_policy["target"].get("device"),
            terminal_policy["target"].get("inode"),
        )
        == (POLICY_TARGET_DEVICE, POLICY_TARGET_INODE),
        "repair terminal quarantine/lock join differs",
    )
    require(
        exact_json_equal(
            lock_released,
            {
                "holder_exit_code": 0,
                "holder_pid": lock_acquired["holder_pid"],
                "identity": frontend_identity,
                "postrelease_locks": [
                    lock_by_path[str(path)] for path in LOCK_PATHS
                ],
                "status": "PASS",
            },
        ),
        "repair frontend-lock release join differs",
    )
    require(
        set(invocation_claim)
        == {
            "argv",
            "maintainer_scripts",
            "package_configure",
            "package_remove",
            "profile",
            "triggers",
        }
        and invocation_claim.get("maintainer_scripts") == "NOT_INVOKED"
        and invocation_claim.get("package_configure") == "NOT_INVOKED"
        and invocation_claim.get("package_remove") == "NOT_INVOKED"
        and invocation_claim.get("profile") == "dirty-repair"
        and invocation_claim.get("triggers") == "NOT_INVOKED"
        and isinstance(invocation_claim.get("argv"), list),
        "repair invocation claim shape differs",
    )
    verify_dpkg_invocation_graph(
        invocation_claim["argv"],
        names=names,
        profile="dirty-repair",
    )
    _validate_repair_command_graph(
        command_graph,
        manifested_raw,
        names=names,
    )


def collect_gate_state(
    runtime: Runtime,
    evidence: Evidence,
    provenance: Mapping[str, Any],
    paths: Sequence[str],
    *,
    phase: str,
    require_quarantine: bool = True,
    frontend_held: bool = False,
    require_process_quiescent: bool = True,
) -> GateState:
    if require_quarantine:
        verify_exact_policy()
        verify_quarantine_services(
            runtime.systemctl,
            evidence,
            phase=phase,
        )
        verify_failure_unit_quiescent(
            runtime.systemctl,
            evidence,
            phase=phase,
        )
    processes = process_snapshot(require_empty=require_process_quiescent)
    if runtime.lock_authority:
        probe_locks(
            exclude_frontend=frontend_held,
            expected=runtime.lock_authority,
        )
    else:
        require(
            not frontend_held,
            "cannot establish lock authority after frontend acquisition",
        )
        runtime.lock_authority = tuple(probe_locks())
    verify_unincorp()
    query_raw = _query(runtime, evidence, f"dpkg-query-{phase}")
    status_raw, status_old_raw = read_status_pair()
    state = classify_dpkg_state(query_raw, status_raw, status_old_raw)
    contract = derive_selection_contract(
        provenance["deinstall"],
        query_raw,
        state=state,
    )
    if state == "dirty":
        repaired_status_from_original(status_old_raw)
    trigger_raw = _trigger_query(
        runtime,
        evidence,
        f"dpkg-trigger-query-{phase}",
        query_raw=query_raw,
    )
    apt_auto, apt_manual = _apt_marks(runtime, evidence, phase)
    extended = _extended_states()
    _dpkg_readonly_checks(
        runtime,
        evidence,
        contract.names,
        phase,
        frontend_held=frontend_held,
    )
    snapshot = capture_presenter_snapshot(paths)
    return GateState(
        apt_auto=apt_auto,
        apt_manual=apt_manual,
        contract=contract,
        extended_states=extended,
        lock_authority=runtime.lock_authority,
        package_processes=tuple(processes),
        path_snapshot=snapshot,
        query=query_raw,
        state=state,
        status=status_raw,
        status_old=status_old_raw,
        trigger_query=trigger_raw,
    )


def gate_evidence_record(gate: GateState) -> dict[str, Any]:
    return {
        "apt_auto_sha256": sha256_bytes(gate.apt_auto),
        "apt_manual_sha256": sha256_bytes(gate.apt_manual),
        "extended_states_sha256": sha256_bytes(gate.extended_states),
        "inverse_selection_sha256": sha256_bytes(gate.contract.inverse),
        "lock_authority": list(gate.lock_authority),
        "package_count": len(gate.contract.names),
        "package_names_sha256": PACKAGE_NAMES_SHA256,
        "package_processes": list(gate.package_processes),
        "path_count": gate.path_snapshot["path_count"],
        "path_snapshot_sha256": gate.path_snapshot["snapshot_sha256"],
        "query_sha256": sha256_bytes(gate.query),
        "state": gate.state,
        "status_old_sha256": sha256_bytes(gate.status_old),
        "status_sha256": sha256_bytes(gate.status),
        "trigger_query_sha256": sha256_bytes(gate.trigger_query),
    }


def _write_gate_evidence(
    evidence: Evidence,
    gate: GateState,
    *,
    phase: str,
    include_raw_status: bool,
) -> None:
    evidence.write_json(
        f"gate-{phase}.v1.json",
        gate_evidence_record(gate),
    )
    evidence.write_json(
        f"presenter-path-{phase}.v1.json",
        gate.path_snapshot,
    )
    evidence.write(
        f"extended-states-{phase}.bin",
        gate.extended_states,
    )
    if include_raw_status:
        evidence.write(f"status-{phase}.bin", gate.status)
        evidence.write(f"status-old-{phase}.bin", gate.status_old)
        evidence.write(
            f"inverse-selections-{phase}.bin",
            gate.contract.inverse,
        )


def _validate_gate_equality(before: GateState, after: GateState) -> None:
    require(
        after.state == "repaired"
        and after.query == before.contract.target_query
        and after.status == repaired_status_from_original(before.status_old)
        and after.status_old == before.status
        and after.apt_auto == before.apt_auto
        and after.apt_manual == before.apt_manual
        and after.extended_states == before.extended_states
        and after.lock_authority == before.lock_authority
        and after.package_processes == before.package_processes
        and after.path_snapshot == before.path_snapshot
        and after.contract.identities == before.contract.identities
        and after.contract.inverse == before.contract.inverse,
        "selection repair changed state outside the exact postcondition",
    )


def _validate_repaired_gate_equality(
    before: GateState,
    after: GateState,
) -> None:
    require(
        before.state == after.state == "repaired"
        and after.query == before.query
        and after.status == before.status
        and after.status_old == before.status_old
        and after.apt_auto == before.apt_auto
        and after.apt_manual == before.apt_manual
        and after.extended_states == before.extended_states
        and after.lock_authority == before.lock_authority
        and after.trigger_query == before.trigger_query
        and after.path_snapshot == before.path_snapshot
        and after.contract.identities == before.contract.identities
        and after.contract.inverse == before.contract.inverse,
        "finalize release changed the exact repaired gate",
    )


def ensure_quarantine(
    runtime: Runtime,
    evidence: Evidence | None,
    *,
    classified_policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    try:
        _systemctl_action(
            runtime.systemctl,
            "stop",
            PACKAGE_UNITS,
            evidence,
            "failure-quarantine-stop",
        )
    except BaseException as exc:
        errors.append(f"service stop: {exc!r}")
    policy: dict[str, Any] | None = None
    policy_exact = False
    try:
        target_present = _path_lexists(POLICY_TARGET)
        hold_present = _path_lexists(POLICY_HOLD)
        classified_kind = (
            classified_policy.get("kind")
            if isinstance(classified_policy, Mapping)
            else None
        )
        if classified_kind == "TARGET_AND_HOLD":
            require(
                set(classified_policy) == {"held", "kind", "target"}
                and target_present
                and hold_present,
                "classified target/hold rollback state changed",
            )
            target = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(2,),
            )
            held = exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(2,),
            )
            require(
                (target["device"], target["inode"])
                == (held["device"], held["inode"]),
                "policy hard-link rollback authority differs",
            )
            require(
                target == classified_policy["target"]
                and held == classified_policy["held"],
                "classified target/hold rollback identity changed",
            )
            os.unlink(POLICY_HOLD)
            _fsync_directory(POLICY_TARGET.parent)
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            policy_exact = True
        elif classified_kind == "HOLD_ONLY":
            require(
                set(classified_policy) == {"held", "kind"}
                and not target_present
                and hold_present,
                "classified hold-only rollback state changed",
            )
            held = exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(1,),
            )
            require(
                held == classified_policy["held"],
                "classified hold-only rollback identity changed",
            )
            os.rename(POLICY_HOLD, POLICY_TARGET)
            _fsync_directory(POLICY_TARGET.parent)
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            require(
                (policy["device"], policy["inode"])
                == (held["device"], held["inode"]),
                "held policy inode changed during rollback",
            )
            policy_exact = True
        elif classified_kind == "TARGET_ONLY":
            require(
                set(classified_policy) == {"kind", "target"}
                and target_present
                and not hold_present,
                "classified target-only rollback state changed",
            )
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            require(
                policy == classified_policy["target"],
                "classified target-only rollback identity changed",
            )
            policy_exact = True
        elif classified_policy is not None:
            raise RecoveryError("classified policy rollback shape differs")
        elif target_present and hold_present:
            target = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(2,),
            )
            held = exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(2,),
            )
            require(
                (target["device"], target["inode"])
                == (held["device"], held["inode"]),
                "policy hard-link rollback authority differs",
            )
            os.unlink(POLICY_HOLD)
            _fsync_directory(POLICY_TARGET.parent)
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            policy_exact = True
        elif target_present:
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            policy_exact = True
        elif hold_present:
            held = exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(1,),
            )
            os.rename(POLICY_HOLD, POLICY_TARGET)
            _fsync_directory(POLICY_TARGET.parent)
            policy = exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            require(
                (policy["device"], policy["inode"])
                == (held["device"], held["inode"]),
                "held policy inode changed during rollback",
            )
            policy_exact = True
        else:
            source = exact_policy_inode(
                POLICY_SOURCE,
                admitted_nlinks=(1,),
                source=True,
            )
            source_raw, _, _ = read_stable_regular(
                POLICY_SOURCE, maximum=len(POLICY_RAW)
            )
            require(source_raw == POLICY_RAW, "policy source bytes differ")
            descriptor = os.open(
                POLICY_TARGET,
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | os.O_CLOEXEC
                | os.O_NOFOLLOW,
                0o755,
            )
            try:
                _write_pipe_all(descriptor, source_raw)
                os.fchmod(descriptor, 0o755)
                os.fchown(descriptor, 0, 0)
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
            _fsync_directory(POLICY_TARGET.parent)
            policy = policy_identity(POLICY_TARGET)
            require(
                policy["sha256"] == source["sha256"],
                "fallback policy bytes differ",
            )
            errors.append(
                "policy retention: exact admitted policy inode was absent; "
                "a non-creditable safety deny was created"
            )
    except BaseException as exc:
        errors.append(f"policy retention: {exc!r}")
    states: dict[str, dict[str, str]] | None = None
    try:
        states = verify_quarantine_services(
            runtime.systemctl,
            evidence,
            phase="failure-final",
        )
    except BaseException as exc:
        errors.append(f"service proof: {exc!r}")
    return {
        "errors": errors,
        "policy": policy,
        "policy_exact": policy_exact,
        "service_states": states,
        "status": (
            "QUARANTINED"
            if (
                not errors
                and policy is not None
                and policy_exact
                and states is not None
            )
            else "QUARANTINE_INCOMPLETE"
        ),
    }


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The repair leaves
# both independent quarantine controls active even after success.
def run_repair(
    options: argparse.Namespace,
    evidence: Evidence,
    runtime: Runtime,
) -> dict[str, Any]:
    provenance = verify_failure_provenance()
    paths = load_presenter_paths()
    initial = collect_gate_state(
        runtime,
        evidence,
        provenance,
        paths,
        phase="initial",
    )
    if options.mode == "repair" and initial.state == "dirty":
        # Cleanup is default-deny.  This transaction may restore quarantine
        # only after the exact dirty state and both existing quarantine
        # controls have been positively classified by collect_gate_state().
        options._rollback_authorized = True
    _write_gate_evidence(
        evidence,
        initial,
        phase="initial",
        include_raw_status=True,
    )
    initial_admin = capture_admin_tree()
    evidence.write_json("dpkg-admin-initial.v1.json", initial_admin)
    evidence.write_json(
        "failure-provenance.v1.json",
        {
            key: value
            for key, value in provenance.items()
            if key != "deinstall"
        },
    )
    if options.mode == "preflight":
        verify_dpkg_invocation_graph(
            runtime.dpkg_invocations,
            names=initial.contract.names,
            profile="preflight",
        )
        completion = {
            "failure_root": str(FAILURE_ROOT),
            "mode": "preflight",
            "mutation_performed": False,
            "state": initial.state,
            "status": "PASS",
        }
        evidence.write_json("preflight-complete.v1.json", completion)
        evidence.seal()
        return completion

    require(options.mode == "repair", "repair mode differs")
    if initial.state == "repaired":
        verify_dpkg_invocation_graph(
            runtime.dpkg_invocations,
            names=initial.contract.names,
            profile="idempotent-repair",
        )
        completion = {
            "failure_root": str(FAILURE_ROOT),
            "finalize_eligible": False,
            "idempotent": True,
            "mode": "repair",
            "mutation_performed": False,
            "query_sha256": TARGET_QUERY_SHA256,
            "status": "PASS",
            "status_old_sha256": CURRENT_STATUS_SHA256,
            "status_sha256": REPAIRED_STATUS_SHA256,
        }
        evidence.write_json("repair-complete.v1.json", completion)
        evidence.seal()
        return completion

    frontend = FrontendLock.acquire(runtime.lock_authority)
    try:
        evidence.write_json(
            "frontend-lock-acquired.v1.json",
            {
                **frontend.reattest(),
                "status": "PASS",
            },
        )
        armed = collect_gate_state(
            runtime,
            evidence,
            provenance,
            paths,
            phase="armed",
            frontend_held=True,
        )
        require(
            armed.state == "dirty"
            and armed.query == initial.query
            and armed.status == initial.status
            and armed.status_old == initial.status_old
            and armed.apt_auto == initial.apt_auto
            and armed.apt_manual == initial.apt_manual
            and armed.extended_states == initial.extended_states
            and armed.trigger_query == initial.trigger_query
            and armed.path_snapshot == initial.path_snapshot,
            "state changed between initial and armed gates",
        )
        admin_before = capture_admin_tree()
        require(
            admin_before == initial_admin,
            "dpkg admin tree changed between initial and armed gates",
        )
        evidence.write_json("dpkg-admin-before.v1.json", admin_before)
        _write_gate_evidence(
            evidence,
            armed,
            phase="armed",
            include_raw_status=True,
        )
        memfd, memfd_identity = make_sealed_memfd(
            armed.contract.inverse
        )
        try:
            evidence.write_json(
                "selection-memfd.v1.json",
                {
                    **memfd_identity,
                    "selection": "same_sealed_fd",
                    "status": "PASS",
                },
            )
            evidence.write_json(
                "mutation-armed.v1.json",
                {
                    "argv": list(MUTATION_ARGV),
                    "failure_root": str(FAILURE_ROOT),
                    "frontend_lock": frontend.reattest(),
                    "input": memfd_identity,
                    "status": "DURABLE_BEFORE_MUTATION",
                },
            )
            os.sync()
            mutation = runtime.run(
                runtime.dpkg,
                MUTATION_ARGV,
                evidence,
                "dpkg-set-selections",
                environment=DPKG_LOCKED_ENVIRONMENT,
                stdin_fd=memfd,
            )
        finally:
            os.close(memfd)
        require_clean_command(
            mutation,
            label="exact inverse dpkg selection mutation",
        )
        frontend.reattest()
        after = collect_gate_state(
            runtime,
            evidence,
            provenance,
            paths,
            phase="postrepair",
            frontend_held=True,
        )
        _validate_gate_equality(armed, after)
        admin_after = capture_admin_tree()
        evidence.write_json("dpkg-admin-after.v1.json", admin_after)
        compare_admin_trees(admin_before, admin_after)
        _write_gate_evidence(
            evidence,
            after,
            phase="postrepair",
            include_raw_status=True,
        )
        verify_dpkg_invocation_graph(
            runtime.dpkg_invocations,
            names=armed.contract.names,
            profile="dirty-repair",
        )
        evidence.write_json(
            "dpkg-invocation-claim.v1.json",
            {
                "argv": [list(value) for value in runtime.dpkg_invocations],
                "maintainer_scripts": "NOT_INVOKED",
                "package_configure": "NOT_INVOKED",
                "package_remove": "NOT_INVOKED",
                "profile": "dirty-repair",
                "triggers": "NOT_INVOKED",
            },
        )
        terminal_policy = verify_exact_policy()
        terminal_states = verify_quarantine_services(
            runtime.systemctl,
            evidence,
            phase="terminal",
        )
        terminal_owner = frontend.reattest()
        evidence.write_json(
            "terminal-quarantine-under-lock.v1.json",
            {
                "lock_owner": terminal_owner,
                "policy": terminal_policy,
                "service_states": terminal_states,
                "status": "PASS_UNDER_FRONTEND_LOCK",
            },
        )
        release = frontend.release()
        evidence.write_json("frontend-lock-released.v1.json", release)
        completion = {
            "failure_root": str(FAILURE_ROOT),
            "finalize_eligible": True,
            "idempotent": False,
            "inverse_selection_sha256": INVERSE_SELECTION_SHA256,
            "mode": "repair",
            "mutation_performed": True,
            "package_names_sha256": PACKAGE_NAMES_SHA256,
            "path_snapshot_sha256": CURRENT_PATH_SNAPSHOT_SHA256,
            "query_sha256": TARGET_QUERY_SHA256,
            "quarantine_retained": True,
            "status": "PASS",
            "status_old_sha256": CURRENT_STATUS_SHA256,
            "status_sha256": REPAIRED_STATUS_SHA256,
        }
        evidence.write_json("repair-complete.v1.json", completion)
        os.sync()
        evidence.seal()
        return completion
    except BaseException:
        if not frontend.released:
            frontend.abort()
        raise


def validate_repair_evidence(
    root: Path,
    *,
    expected_controller_sha256: str,
) -> dict[str, Any]:
    require(
        root.is_absolute()
        and root.parent == RESTORE_PARENT
        and EVIDENCE_BASENAME_RE.fullmatch(root.name) is not None
        and root.name.endswith("-repair"),
        "repair evidence root binding differs",
    )
    validate_protected_directory(root)
    manifest, manifest_raw = read_protected_canonical_json(
        root / "evidence-manifest.v1.json"
    )
    require(
        isinstance(manifest, dict)
        and set(manifest) == {"files", "root", "status"}
        and manifest.get("root") == str(root)
        and manifest.get("status") == "SEALED"
        and isinstance(manifest.get("files"), list),
        "repair evidence manifest shape differs",
    )
    names = [item.get("name") for item in manifest["files"]]
    require(
        len(names) == len(set(names))
        and names == sorted(names)
        and set(os.listdir(root))
        == set(names) | {"evidence-manifest.v1.json"},
        "repair evidence filename set differs",
    )
    manifested_raw: dict[str, bytes] = {}
    for record in manifest["files"]:
        require(
            isinstance(record, dict)
            and set(record) == {"name", "sha256", "size"}
            and isinstance(record["name"], str)
            and SHA256_RE.fullmatch(str(record["sha256"])) is not None
            and type(record["size"]) is int
            and record["size"] >= 0,
            "repair evidence manifest record differs",
        )
        raw, metadata, xattrs = read_stable_regular(
            root / record["name"],
            maximum=MAX_FILE_BYTES,
        )
        require(
            len(raw) == record["size"]
            and sha256_bytes(raw) == record["sha256"]
            and metadata.st_uid == 0
            and metadata.st_gid == 0
            and stat.S_IMODE(metadata.st_mode) == 0o600
            and metadata.st_nlink == 1
            and xattrs == (),
            f"repair evidence file differs: {record['name']}",
        )
        manifested_raw[record["name"]] = raw

    def evidence_raw(name: str, *, maximum: int) -> bytes:
        require(
            name in manifested_raw
            and len(manifested_raw[name]) <= maximum,
            f"repair manifested evidence is absent or overlong: {name}",
        )
        return manifested_raw[name]

    def evidence_json(name: str) -> tuple[Any, bytes]:
        raw = evidence_raw(name, maximum=MAX_JSON_BYTES)
        return _parse_canonical_json_bytes(raw, name), raw

    completion, completion_raw = evidence_json(
        "repair-complete.v1.json"
    )
    require(
        isinstance(completion, dict)
        and completion.get("status") == "PASS"
        and completion.get("mode") == "repair"
        and completion.get("mutation_performed") is True
        and completion.get("idempotent") is False
        and completion.get("finalize_eligible") is True
        and completion.get("failure_root") == str(FAILURE_ROOT)
        and completion.get("inverse_selection_sha256")
        == INVERSE_SELECTION_SHA256
        and completion.get("package_names_sha256")
        == PACKAGE_NAMES_SHA256
        and completion.get("path_snapshot_sha256")
        == CURRENT_PATH_SNAPSHOT_SHA256
        and completion.get("query_sha256") == TARGET_QUERY_SHA256
        and completion.get("status_sha256") == REPAIRED_STATUS_SHA256
        and completion.get("status_old_sha256")
        == CURRENT_STATUS_SHA256
        and completion.get("quarantine_retained") is True,
        "repair completion evidence differs",
    )
    controller_record, _ = evidence_json("controller.v1.json")
    require(
        isinstance(controller_record, dict)
        and isinstance(controller_record.get("controller"), dict)
        and controller_record["controller"].get("sha256")
        == expected_controller_sha256
        and controller_record.get("failure_controller_sha256")
        == FAILURE_CONTROLLER_SHA256
        and controller_record.get("failure_launcher_sha256")
        == FAILURE_LAUNCHER_SHA256
        and controller_record.get("failure_root") == str(FAILURE_ROOT)
        and controller_record.get("mode") == "repair",
        "repair controller provenance differs",
    )
    mutation_record, _ = evidence_json(
        "dpkg-set-selections.result.v1.json"
    )
    require(
        exact_json_equal(
            mutation_record,
            {
                "argv": list(MUTATION_ARGV),
                "label": "dpkg-set-selections",
                "returncode": 0,
                "stderr_sha256": EMPTY_SHA256,
                "stdout_sha256": EMPTY_SHA256,
            },
        ),
        "repair mutation command evidence differs",
    )
    memfd_record, _ = evidence_json("selection-memfd.v1.json")
    required_seals = MEMFD_REQUIRED_SEALS
    require(
        exact_json_equal(
            memfd_record,
            {
                "seals": required_seals,
                "selection": "same_sealed_fd",
                "sha256": INVERSE_SELECTION_SHA256,
                "size": INVERSE_SELECTION_SIZE,
                "status": "PASS",
            },
        ),
        "repair sealed-input evidence differs",
    )
    invocation_claim, _ = evidence_json(
        "dpkg-invocation-claim.v1.json"
    )
    require(
        isinstance(invocation_claim, dict)
        and invocation_claim.get("maintainer_scripts") == "NOT_INVOKED"
        and invocation_claim.get("package_configure") == "NOT_INVOKED"
        and invocation_claim.get("package_remove") == "NOT_INVOKED"
        and invocation_claim.get("triggers") == "NOT_INVOKED"
        and isinstance(invocation_claim.get("argv"), list),
        "repair invocation claim shape differs",
    )
    path_armed, _ = evidence_json(
        "presenter-path-armed.v1.json"
    )
    path_after, _ = evidence_json(
        "presenter-path-postrepair.v1.json"
    )
    require(
        exact_json_equal(path_after, path_armed)
        and type(path_after.get("path_count")) is int
        and path_after.get("path_count") == CURRENT_PATH_COUNT
        and path_after.get("snapshot_sha256")
        == CURRENT_PATH_SNAPSHOT_SHA256,
        "repair path snapshot evidence differs",
    )
    admin_initial, _ = evidence_json("dpkg-admin-initial.v1.json")
    admin_before, _ = evidence_json("dpkg-admin-before.v1.json")
    admin_after, _ = evidence_json("dpkg-admin-after.v1.json")
    require(
        exact_json_equal(admin_initial, admin_before),
        "repair initial/armed dpkg admin authority differs",
    )
    compare_admin_trees(admin_before, admin_after)
    require(
        admin_before.get("root") == str(DPKG_ADMIN)
        and admin_after.get("root") == str(DPKG_ADMIN),
        "repair dpkg admin root differs",
    )
    gate_armed, _ = evidence_json("gate-armed.v1.json")
    gate_after, _ = evidence_json("gate-postrepair.v1.json")
    require(
        isinstance(gate_armed, dict)
        and isinstance(gate_after, dict)
        and gate_armed.get("state") == "dirty"
        and gate_after.get("state") == "repaired"
        and gate_armed.get("package_processes") == []
        and gate_after.get("package_processes") == []
        and exact_json_equal(
            gate_armed.get("lock_authority"),
            gate_after.get("lock_authority"),
        )
        and isinstance(gate_after.get("lock_authority"), list),
        "repair gate lock/process authority differs",
    )
    lock_by_path = _authority_by_path(gate_after["lock_authority"])
    lock_authority = tuple(
        lock_by_path[str(path)] for path in LOCK_PATHS
    )
    admin_after_by_path = {
        item["path"]: item for item in admin_after["records"]
    }
    for relative, absolute in (
        ("lock-frontend", Path("/var/lib/dpkg/lock-frontend")),
        ("lock", Path("/var/lib/dpkg/lock")),
    ):
        admin_record = admin_after_by_path.get(relative)
        lock_record = lock_by_path[str(absolute)]
        require(
            isinstance(admin_record, dict)
            and admin_record.get("kind") == "regular"
            and all(
                exact_json_equal(
                    admin_record.get(key),
                    lock_record.get(key),
                )
                for key in (
                    "device",
                    "gid",
                    "inode",
                    "mode",
                    "nlink",
                    "rdev",
                    "size",
                    "uid",
                    "xattrs",
                )
            ),
            f"{absolute}: repair lock/admin authority differs",
        )
    status_initial = evidence_raw(
        "status-armed.bin",
        maximum=CURRENT_STATUS_SIZE,
    )
    status_old_initial = evidence_raw(
        "status-old-armed.bin",
        maximum=CURRENT_STATUS_SIZE,
    )
    inverse = evidence_raw(
        "inverse-selections-armed.bin",
        maximum=INVERSE_SELECTION_SIZE,
    )
    repaired = evidence_raw(
        "status-postrepair.bin",
        maximum=REPAIRED_STATUS_SIZE,
    )
    repaired_old = evidence_raw(
        "status-old-postrepair.bin",
        maximum=CURRENT_STATUS_SIZE,
    )
    deinstall_raw, _, _ = read_stable_regular(
        FAILURE_ROOT / "dpkg-call-03.stdin.bin",
        maximum=DEINSTALL_SELECTION_SIZE,
    )
    armed_query = evidence_raw(
        "dpkg-query-armed.stdout.bin",
        maximum=4 * 1024 * 1024,
    )
    contract = derive_selection_contract(
        deinstall_raw,
        armed_query,
        state="dirty",
    )
    require(
        len(status_initial) == CURRENT_STATUS_SIZE
        and sha256_bytes(status_initial) == CURRENT_STATUS_SHA256
        and len(status_old_initial) == ORIGINAL_STATUS_OLD_SIZE
        and sha256_bytes(status_old_initial) == ORIGINAL_STATUS_OLD_SHA256
        and inverse == contract.inverse
        and repaired == repaired_status_from_original(status_old_initial)
        and repaired_old == status_initial,
        "repair protected before/after bytes differ",
    )
    command_graph, _ = evidence_json("command-graph.v1.json")
    lock_acquired, _ = evidence_json(
        "frontend-lock-acquired.v1.json"
    )
    mutation_armed, _ = evidence_json("mutation-armed.v1.json")
    lock_released, _ = evidence_json(
        "frontend-lock-released.v1.json"
    )
    _validate_repair_transaction_records(
        command_graph=command_graph,
        controller_record=controller_record,
        expected_controller_sha256=expected_controller_sha256,
        invocation_claim=invocation_claim,
        lock_acquired=lock_acquired,
        lock_authority=lock_authority,
        lock_released=lock_released,
        manifested_raw=manifested_raw,
        memfd_record=memfd_record,
        mutation_armed=mutation_armed,
        mutation_result=mutation_record,
        names=contract.names,
        root=root,
    )
    return {
        "admin_after_sha256": admin_after["sha256"],
        "completion_sha256": sha256_bytes(completion_raw),
        "lock_authority": list(lock_authority),
        "manifest_sha256": sha256_bytes(manifest_raw),
        "root": str(root),
    }


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(
        path,
        os.O_RDONLY
        | os.O_DIRECTORY
        | os.O_CLOEXEC
        | os.O_NOFOLLOW,
    )
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


@dataclasses.dataclass(frozen=True)
class FinalizeEntry:
    kind: str
    policy_absent: bool
    service_states: dict[str, dict[str, str]]


def _classify_finalize_entry(
    options: argparse.Namespace,
    runtime: Runtime,
    evidence: Evidence,
) -> FinalizeEntry:
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Until both
    # pathname observations and an exact admitted identity agree, entry
    # topology is ambiguous.  Publish this sentinel before the first fallible
    # read so a read fault or foreign inode retains the frontend lock without
    # attempting policy/service mutation.
    options._entry_topology_ambiguous = True
    options._policy_absent_at_entry = False
    target_present = _path_lexists(POLICY_TARGET)
    hold_present = _path_lexists(POLICY_HOLD)
    policy_absent = not target_present and not hold_present
    # This flag is set before any subsequent fallible finalization read.  An
    # already-released entry must remain observation-only even when its
    # evidence or service proof is damaged.
    options._policy_absent_at_entry = policy_absent
    if policy_absent:
        options._rollback_authorized = False
        options._entry_topology_ambiguous = False
        states = service_states(
            runtime.systemctl,
            evidence,
            phase="entry-final",
        )
        require(
            states == FINAL_SERVICE_STATES,
            "policy-absent finalize entry service state differs",
        )
        options._preexisting_final_boundary = True
        return FinalizeEntry(
            kind="final",
            policy_absent=True,
            service_states=states,
        )
    if target_present and not hold_present:
        policy = verify_exact_policy()
        # Exact TARGET_ONLY identity itself is rollback authority.  Publish it
        # before the service-state read or any later fallible pre-arm work.
        options._rollback_policy_authority = {
            "kind": "TARGET_ONLY",
            "target": policy["target"],
        }
        options._rollback_authorized = True
        options._entry_topology_ambiguous = False
        states = verify_quarantine_services(
            runtime.systemctl,
            evidence,
            phase="entry-quarantine",
        )
        return FinalizeEntry(
            kind="quarantined",
            policy_absent=False,
            service_states=states,
        )
    partial: dict[str, Any] | None = None
    if target_present and hold_present:
        target = exact_policy_inode(
            POLICY_TARGET,
            admitted_nlinks=(2,),
        )
        held = exact_policy_inode(
            POLICY_HOLD,
            admitted_nlinks=(2,),
        )
        require(
            (target["device"], target["inode"])
            == (held["device"], held["inode"]),
            "partial policy hard-link authority differs",
        )
        partial = {
            "held": held,
            "kind": "TARGET_AND_HOLD",
            "target": target,
        }
    elif hold_present:
        partial = {
            "held": exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(1,),
            ),
            "kind": "HOLD_ONLY",
        }
    if partial is not None:
        # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Once an
        # exact partial inode state is classified, rollback authority must be
        # live before the first evidence write or durability operation.
        options._rollback_policy_authority = partial
        options._rollback_authorized = True
        options._entry_topology_ambiguous = False
        evidence.write_json(
            "finalize-partial-entry.v1.json",
            {
                **partial,
                "status": "EXACT_PARTIAL_ROLLBACK_AUTHORITY",
            },
        )
        os.sync()
    raise RecoveryError(
        "partial policy-link entry requires exact quarantine recovery"
    )


def _set_runtime_lock_authority(
    runtime: Runtime,
    values: Sequence[Mapping[str, Any]],
) -> None:
    by_path = _authority_by_path(values)
    runtime.lock_authority = tuple(
        by_path[str(path)] for path in LOCK_PATHS
    )


def _require_admin_repair_identity(
    tree: Mapping[str, Any],
    repair: Mapping[str, Any],
) -> None:
    _validate_admin_tree_manifest(tree)
    require(
        tree.get("root") == str(DPKG_ADMIN)
        and tree.get("sha256") == repair.get("admin_after_sha256"),
        "live dpkg admin tree differs from repair terminal evidence",
    )


def _record_finalize_invocation_graph(
    runtime: Runtime,
    evidence: Evidence,
    *,
    label: str,
    names: Sequence[str],
    profile: str,
) -> dict[str, Any]:
    verify_dpkg_invocation_graph(
        runtime.dpkg_invocations,
        names=names,
        profile=profile,
    )
    record = {
        "argv": [list(value) for value in runtime.dpkg_invocations],
        "maintainer_scripts": "NOT_INVOKED",
        "mode": "finalize",
        "package_configure": "NOT_INVOKED",
        "package_remove": "NOT_INVOKED",
        "profile": profile,
        "triggers": "NOT_INVOKED",
    }
    evidence.write_json(label, record)
    return record


def _reattest_transition_rollback_authority(
    candidates: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Select one exact admitted topology after an interrupted mutation."""

    by_kind = {
        str(candidate.get("kind")): dict(candidate)
        for candidate in candidates
    }
    require(
        len(by_kind) == len(candidates)
        and set(by_kind)
        <= {"TARGET_ONLY", "TARGET_AND_HOLD", "HOLD_ONLY"},
        "policy transition candidate authority differs",
    )
    target_present = _path_lexists(POLICY_TARGET)
    hold_present = _path_lexists(POLICY_HOLD)
    kind = (
        "TARGET_AND_HOLD"
        if target_present and hold_present
        else "TARGET_ONLY"
        if target_present
        else "HOLD_ONLY"
        if hold_present
        else "ABSENT"
    )
    require(
        kind in by_kind,
        "policy transition left the admitted topology set",
    )
    expected = by_kind[kind]
    if kind == "TARGET_AND_HOLD":
        require(
            set(expected) == {"held", "kind", "target"},
            "target/hold transition authority shape differs",
        )
        target = exact_policy_inode(
            POLICY_TARGET,
            admitted_nlinks=(2,),
        )
        held = exact_policy_inode(
            POLICY_HOLD,
            admitted_nlinks=(2,),
        )
        require(
            target == expected["target"]
            and held == expected["held"]
            and (target["device"], target["inode"])
            == (held["device"], held["inode"]),
            "target/hold transition identity differs",
        )
    elif kind == "TARGET_ONLY":
        require(
            set(expected) == {"kind", "target"}
            and exact_policy_inode(
                POLICY_TARGET,
                admitted_nlinks=(1,),
            )
            == expected["target"],
            "target-only transition identity differs",
        )
    else:
        require(
            set(expected) == {"held", "kind"}
            and exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(1,),
            )
            == expected["held"],
            "hold-only transition identity differs",
        )
    return expected


def _verify_policy_release_hold() -> dict[str, Any]:
    require(
        not _path_lexists(POLICY_TARGET) and _path_lexists(POLICY_HOLD),
        "policy release path state differs",
    )
    return exact_policy_inode(
        POLICY_HOLD,
        admitted_nlinks=(1,),
    )


def _verify_final_policy_absence() -> None:
    require(
        not _path_lexists(POLICY_TARGET)
        and not _path_lexists(POLICY_HOLD),
        "policy inode remains after finalization",
    )


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — After the last-link
# syscall begins, only an exact surviving HOLD permits rollback; absence or
# ambiguity must never trigger policy fabrication or service shutdown.
def _classify_final_unlink_state() -> dict[str, Any]:
    """Classify without mutating after an attempted last-link unlink."""

    try:
        target_present = _path_lexists(POLICY_TARGET)
        hold_present = _path_lexists(POLICY_HOLD)
        if not target_present and not hold_present:
            return {"status": "COMMITTED_ABSENT"}
        if not target_present and hold_present:
            held = exact_policy_inode(
                POLICY_HOLD,
                admitted_nlinks=(1,),
            )
            return {
                "held_policy": held,
                "status": "ROLLBACK_EXACT_HOLD",
            }
        return {
            "hold_present": hold_present,
            "status": "AMBIGUOUS_NO_MUTATION",
            "target_present": target_present,
        }
    except BaseException as exc:
        return {
            "error": repr(exc),
            "status": "AMBIGUOUS_NO_MUTATION",
        }


def _rollback_finalize_under_frontend_lock(
    options: argparse.Namespace,
    evidence: Evidence,
    runtime: Runtime,
    frontend: FrontendLock,
) -> dict[str, Any]:
    require(
        not frontend.released
        and bool(getattr(options, "_rollback_authorized", False)),
        "finalize rollback lost the frontend lock",
    )
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Keep the
    # independently owned frontend lock across rollback.  Releasing it while
    # the restored units are live and policy exists only at HOLD would admit
    # an ambient package mutation before exact quarantine is durable again.
    options._quarantine_attempted = True
    try:
        quarantine = ensure_quarantine(
            runtime,
            evidence,
            classified_policy=getattr(
                options,
                "_rollback_policy_authority",
                None,
            ),
        )
    except BaseException as rollback_error:
        quarantine = {
            "errors": [
                "rollback transaction raised: "
                f"{rollback_error!r}"
            ],
            "policy": None,
            "policy_exact": False,
            "service_states": None,
            "status": "QUARANTINE_INCOMPLETE",
        }
    options._quarantine_result = quarantine
    try:
        evidence.write_json(
            "finalize-rollback.v1.json",
            quarantine,
        )
        os.sync()
    except BaseException:
        pass
    quarantine_complete = (
        quarantine.get("status") == "QUARANTINED"
        and quarantine.get("errors") == []
        and quarantine.get("policy_exact") is True
        and isinstance(quarantine.get("policy"), dict)
        and quarantine.get("service_states")
        == QUARANTINE_SERVICE_STATES
    )
    if quarantine_complete:
        frontend.abort()
        return quarantine
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — An incomplete
    # rollback must not reopen ambient dpkg authority.  Retain the independent
    # frontend-lock holder and stop this controller until the transient unit is
    # explicitly terminated as a whole.
    options._frontend_lock_retained = True
    _safe_halt_retaining_frontend_lock(frontend)
    raise AssertionError("retained-lock safe halt returned")


def _safe_halt_retaining_frontend_lock(frontend: FrontendLock) -> None:
    """Stop forever while the independent child retains the dpkg lock."""

    require(
        not frontend.released,
        "cannot retain an already released frontend lock",
    )
    signal.pthread_sigmask(
        signal.SIG_BLOCK,
        FINAL_UNLINK_BLOCKED_SIGNALS,
    )
    while True:
        os.kill(os.getpid(), signal.SIGSTOP)


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Ambient package
# managers are released only by a separate transaction over terminal repair
# evidence; any partial release is driven back to quarantine.
def run_finalize(
    options: argparse.Namespace,
    evidence: Evidence,
    runtime: Runtime,
) -> dict[str, Any]:
    repair = validate_repair_evidence(
        options.repair_evidence_root,
        expected_controller_sha256=options.expected_controller_sha256,
    )
    _set_runtime_lock_authority(runtime, repair["lock_authority"])
    frontend: FrontendLock | None = None
    committed = False
    try:
        # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Repair
        # evidence is the authority for the independent dpkg lock.  Acquire
        # that holder before exact partial-entry classification so every
        # admitted partial rollback and every ambiguous partial double fault
        # remains contained under the lock.
        frontend = FrontendLock.acquire(runtime.lock_authority)
        entry = _classify_finalize_entry(options, runtime, evidence)
        entry_lock_owner = frontend.reattest()
        provenance = verify_failure_provenance()
        paths = load_presenter_paths()
        if entry.kind == "final":
            gate = collect_gate_state(
                runtime,
                evidence,
                provenance,
                paths,
                phase="idempotent-final",
                require_quarantine=False,
                frontend_held=True,
                require_process_quiescent=False,
            )
            require(
                gate.state == "repaired",
                "idempotent finalization requires repaired state",
            )
            _write_gate_evidence(
                evidence,
                gate,
                phase="idempotent-final",
                include_raw_status=False,
            )
            admin = capture_admin_tree()
            _require_admin_repair_identity(admin, repair)
            evidence.write_json(
                "dpkg-admin-idempotent-final.v1.json",
                admin,
            )
            observed_states = service_states(
                runtime.systemctl,
                evidence,
                phase="idempotent-final-credit",
            )
            require(
                observed_states == FINAL_SERVICE_STATES,
                "idempotent final service state differs",
            )
            verify_failure_unit_quiescent(
                runtime.systemctl,
                evidence,
                phase="idempotent-final",
            )
            _verify_final_policy_absence()
            invocation = _record_finalize_invocation_graph(
                runtime,
                evidence,
                label="finalize-idempotent-invocation-claim.v1.json",
                names=gate.contract.names,
                profile="idempotent-finalize",
            )
            evidence.write_json(
                "finalize-idempotent-credit-boundary.v1.json",
                {
                    "admin_sha256": admin["sha256"],
                    "gate_sha256": sha256_bytes(
                        canonical_bytes(gate_evidence_record(gate))
                    ),
                    "invocation_graph_sha256": sha256_bytes(
                        canonical_bytes(invocation)
                    ),
                    "lock_owner": frontend.reattest(),
                    "policy": "ABSENT",
                    "status": "PASS_UNDER_FRONTEND_LOCK",
                },
            )
            os.sync()
            release = frontend.release()
            evidence.write_json(
                "frontend-lock-released.v1.json",
                release,
            )
            completion = {
                "credit_boundary": (
                    "full live gate after policy release under exact "
                    "frontend lock"
                ),
                "idempotent": True,
                "mode": "finalize",
                "mutation_performed": False,
                "repair_evidence": repair,
                "service_states": observed_states,
                "status": "PASS",
            }
            evidence.write_json("finalize-complete.v1.json", completion)
            evidence.seal()
            return completion

        require(
            entry.kind == "quarantined",
            "finalize entry classification differs",
        )
        before = collect_gate_state(
            runtime,
            evidence,
            provenance,
            paths,
            phase="prefinalize",
            frontend_held=True,
        )
        require(
            before.state == "repaired",
            "finalize requires repaired dpkg state",
        )
        _write_gate_evidence(
            evidence,
            before,
            phase="prefinalize",
            include_raw_status=False,
        )
        admin_before = capture_admin_tree()
        _require_admin_repair_identity(admin_before, repair)
        evidence.write_json(
            "dpkg-admin-prefinalize.v1.json",
            admin_before,
        )
        target_before = exact_policy_inode(
            POLICY_TARGET,
            admitted_nlinks=(1,),
        )
        require(not _path_lexists(POLICY_HOLD), "policy hold already exists")
        evidence.write_json(
            "finalize-armed.v1.json",
            {
                "admin_sha256": admin_before["sha256"],
                "entry_lock_owner": entry_lock_owner,
                "gate_sha256": sha256_bytes(
                    canonical_bytes(gate_evidence_record(before))
                ),
                "policy_inode": {
                    "device": POLICY_TARGET_DEVICE,
                    "inode": POLICY_TARGET_INODE,
                },
                "repair_evidence": repair,
                "start_order": list(FINAL_START_ORDER),
                "status": "DURABLE_BEFORE_POLICY_RELEASE",
            },
        )
        os.sync()
        target_only_authority = {
            "kind": "TARGET_ONLY",
            "target": target_before,
        }
        target_and_hold_authority = {
            "held": {
                **target_before,
                "nlink": 2,
                "path": str(POLICY_HOLD),
            },
            "kind": "TARGET_AND_HOLD",
            "target": {
                **target_before,
                "nlink": 2,
                "path": str(POLICY_TARGET),
            },
        }
        transition_signal_mask = signal.pthread_sigmask(
            signal.SIG_BLOCK,
            FINAL_UNLINK_BLOCKED_SIGNALS,
        )
        try:
            try:
                os.link(
                    POLICY_TARGET,
                    POLICY_HOLD,
                    follow_symlinks=False,
                )
            except BaseException:
                options._rollback_policy_authority = (
                    _reattest_transition_rollback_authority(
                        (
                            target_only_authority,
                            target_and_hold_authority,
                        )
                    )
                )
                raise
            # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The
            # topology mutation has succeeded.  With asynchronous signals
            # still blocked, publish exact TARGET_AND_HOLD rollback authority
            # before fsync, evidence, service start, or any other fallible
            # operation.
            options._rollback_policy_authority = target_and_hold_authority
        finally:
            signal.pthread_sigmask(
                signal.SIG_SETMASK,
                transition_signal_mask,
            )
        _fsync_directory(POLICY_TARGET.parent)
        target_linked = exact_policy_inode(
            POLICY_TARGET,
            admitted_nlinks=(2,),
        )
        held = exact_policy_inode(
            POLICY_HOLD,
            admitted_nlinks=(2,),
        )
        require(
            target_linked
            == options._rollback_policy_authority["target"]
            and held == options._rollback_policy_authority["held"]
            and (held["device"], held["inode"])
            == (target_before["device"], target_before["inode"]),
            "policy safety link did not preserve the exact inode",
        )
        for index, unit in enumerate(FINAL_START_ORDER):
            _systemctl_action(
                runtime.systemctl,
                "start",
                (unit,),
                evidence,
                f"finalize-start-{index:02d}",
            )
        final_states = service_states(
            runtime.systemctl,
            evidence,
            phase="finalize-credit",
        )
        require(
            final_states == FINAL_SERVICE_STATES,
            "final package-manager service state differs",
        )
        target_before_unlink = exact_policy_inode(
            POLICY_TARGET,
            admitted_nlinks=(2,),
        )
        held_before_unlink = exact_policy_inode(
            POLICY_HOLD,
            admitted_nlinks=(2,),
        )
        require(
            (held_before_unlink["device"], held_before_unlink["inode"])
            == (POLICY_TARGET_DEVICE, POLICY_TARGET_INODE),
            "held policy inode changed before unlink",
        )
        require(
            (target_before_unlink["device"], target_before_unlink["inode"])
            == (POLICY_TARGET_DEVICE, POLICY_TARGET_INODE),
            "target policy inode changed before unlink",
        )
        hold_only_authority = {
            "held": {
                **held_before_unlink,
                "nlink": 1,
                "path": str(POLICY_HOLD),
            },
            "kind": "HOLD_ONLY",
        }
        transition_signal_mask = signal.pthread_sigmask(
            signal.SIG_BLOCK,
            FINAL_UNLINK_BLOCKED_SIGNALS,
        )
        try:
            try:
                os.unlink(POLICY_TARGET)
            except BaseException:
                options._rollback_policy_authority = (
                    _reattest_transition_rollback_authority(
                        (
                            target_and_hold_authority,
                            hold_only_authority,
                        )
                    )
                )
                raise
            # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Once
            # target unlink succeeds, HOLD_ONLY is the sole exact rollback
            # authority.  Publish it with asynchronous signals still blocked,
            # before directory durability or any live-state gate.
            options._rollback_policy_authority = hold_only_authority
        finally:
            signal.pthread_sigmask(
                signal.SIG_SETMASK,
                transition_signal_mask,
            )
        _fsync_directory(POLICY_TARGET.parent)
        held_single = _verify_policy_release_hold()
        require(
            held_single == options._rollback_policy_authority["held"]
            and (held_single["device"], held_single["inode"])
            == (POLICY_TARGET_DEVICE, POLICY_TARGET_INODE),
            "policy target unlink did not preserve the safety link",
        )
        after = collect_gate_state(
            runtime,
            evidence,
            provenance,
            paths,
            phase="post-policy-release",
            require_quarantine=False,
            frontend_held=True,
            require_process_quiescent=False,
        )
        _validate_repaired_gate_equality(before, after)
        _write_gate_evidence(
            evidence,
            after,
            phase="post-policy-release",
            include_raw_status=False,
        )
        admin_after = capture_admin_tree()
        _require_admin_repair_identity(admin_after, repair)
        require(
            admin_after == admin_before,
            "dpkg admin tree changed across policy release",
        )
        evidence.write_json(
            "dpkg-admin-post-policy-release.v1.json",
            admin_after,
        )
        post_states = service_states(
            runtime.systemctl,
            evidence,
            phase="post-policy-release-credit",
        )
        require(
            post_states == FINAL_SERVICE_STATES,
            "post-policy-release service state differs",
        )
        verify_failure_unit_quiescent(
            runtime.systemctl,
            evidence,
            phase="post-policy-release",
        )
        held_credit = _verify_policy_release_hold()
        invocation = _record_finalize_invocation_graph(
            runtime,
            evidence,
            label="finalize-invocation-claim.v1.json",
            names=before.contract.names,
            profile="quarantined-finalize",
        )
        boundary_owner = frontend.reattest()
        # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The last
        # policy link is removed only after this rollback-capable boundary is
        # durable and binds both full gates plus the exact lock owner.
        boundary = {
            "admin_post_sha256": admin_after["sha256"],
            "admin_pre_sha256": admin_before["sha256"],
            "gate_post_sha256": sha256_bytes(
                canonical_bytes(gate_evidence_record(after))
            ),
            "gate_pre_sha256": sha256_bytes(
                canonical_bytes(gate_evidence_record(before))
            ),
            "held_policy": held_credit,
            "invocation_graph_sha256": sha256_bytes(
                canonical_bytes(invocation)
            ),
            "lock_owner": boundary_owner,
            "next_and_only_mutation": {
                "operation": "unlink",
                "path": str(POLICY_HOLD),
            },
            "service_states": post_states,
            "status": "DURABLE_IRREVERSIBLE_BOUNDARY",
        }
        evidence.write_json(
            "finalize-irreversible-boundary.v1.json",
            boundary,
        )
        os.sync()
        require(
            frontend.reattest()["owner"] == boundary_owner["owner"]
            and _verify_policy_release_hold() == held_credit,
            "irreversible-boundary authority changed",
        )
        previous_signal_mask = signal.pthread_sigmask(
            signal.SIG_BLOCK,
            FINAL_UNLINK_BLOCKED_SIGNALS,
        )
        options._irreversible_unlink_attempted = True
        try:
            os.unlink(POLICY_HOLD)
            # The authorized irreversible commit is the successful last-link
            # unlink.  These flags are set while catchable asynchronous
            # signals remain blocked, closing the syscall/handler gap.
            options._finalization_committed = True
            options._rollback_authorized = False
            committed = True
        finally:
            signal.pthread_sigmask(
                signal.SIG_SETMASK,
                previous_signal_mask,
            )
        _fsync_directory(POLICY_TARGET.parent)
        _verify_final_policy_absence()
        release = frontend.release()
        evidence.write_json(
            "frontend-lock-released.v1.json",
            release,
        )
        completion = {
            "credit_boundary": (
                "full live gate after policy release under exact "
                "frontend lock"
            ),
            "idempotent": False,
            "mode": "finalize",
            "mutation_performed": True,
            "removed_policy_inode": {
                "device": POLICY_TARGET_DEVICE,
                "inode": POLICY_TARGET_INODE,
            },
            "repair_evidence": repair,
            "service_states": post_states,
            "status": "PASS",
        }
        evidence.write_json("finalize-complete.v1.json", completion)
        os.sync()
        evidence.seal()
        return completion
    except BaseException as finalize_error:
        if (
            bool(
                getattr(
                    options,
                    "_irreversible_unlink_attempted",
                    False,
                )
            )
            and not committed
        ):
            resolution = _classify_final_unlink_state()
            options._irreversible_unlink_resolution = resolution
            if resolution["status"] == "COMMITTED_ABSENT":
                # The last link is gone.  Whether unlink returned normally or
                # an injected/catchable failure arrived immediately after it,
                # no path may fabricate policy or stop the restored units.
                options._finalization_committed = True
                options._rollback_authorized = False
                committed = True
                try:
                    _fsync_directory(POLICY_TARGET.parent)
                except BaseException:
                    pass
            elif resolution["status"] == "ROLLBACK_EXACT_HOLD":
                options._rollback_policy_authority = {
                    "held": resolution["held_policy"],
                    "kind": "HOLD_ONLY",
                }
            elif resolution["status"] != "ROLLBACK_EXACT_HOLD":
                options._rollback_authorized = False
                options._irreversible_state_ambiguous = True
                require(
                    frontend is not None and not frontend.released,
                    "ambiguous final unlink lost frontend authority",
                )
                # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — An
                # unreadable or unadmitted last-unlink result proves neither
                # commit nor rollback.  Do not touch policy/services and do
                # not release ambient dpkg; retain the lock until whole-unit
                # termination.
                options._frontend_lock_retained = True
                try:
                    evidence.write_json(
                        "finalize-ambiguous-last-unlink.v1.json",
                        {
                            "lock_owner": frontend.reattest(),
                            "resolution": resolution,
                            "status": (
                                "AMBIGUOUS_SAFE_HALT_UNDER_FRONTEND_LOCK"
                            ),
                        },
                    )
                    os.sync()
                except BaseException:
                    pass
                _safe_halt_retaining_frontend_lock(frontend)
                raise AssertionError(
                    "ambiguous retained-lock safe halt returned"
                )
        rollback_required = (
            not committed and failure_requires_quarantine(options)
        )
        if rollback_required:
            require(
                frontend is not None,
                "finalize rollback lacks frontend lock",
            )
            _rollback_finalize_under_frontend_lock(
                options,
                evidence,
                runtime,
                frontend,
            )
        elif (
            bool(
                getattr(
                    options,
                    "_entry_topology_ambiguous",
                    False,
                )
            )
            and not committed
            and frontend is not None
            and not frontend.released
        ):
            # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — An
            # unreadable or foreign entry topology is neither rollback
            # authority nor a final boundary.  Do not mutate policy/services
            # and do not release ambient dpkg authority.
            options._rollback_authorized = False
            options._ambiguous_entry_topology = True
            options._frontend_lock_retained = True
            try:
                evidence.write_json(
                    "finalize-ambiguous-entry-topology.v1.json",
                    {
                        "error": repr(finalize_error),
                        "lock_owner": frontend.reattest(),
                        "status": (
                            "AMBIGUOUS_SAFE_HALT_UNDER_FRONTEND_LOCK"
                        ),
                    },
                )
                os.sync()
            except BaseException:
                pass
            _safe_halt_retaining_frontend_lock(frontend)
            raise AssertionError(
                "ambiguous entry retained-lock safe halt returned"
            )
        elif frontend is not None and not frontend.released:
            frontend.abort()
        raise


def verify_controller_self(
    path: Path,
    expected_sha256: str,
) -> dict[str, Any]:
    require(
        path.is_absolute()
        and path.resolve(strict=True) == path
        and SHA256_RE.fullmatch(expected_sha256) is not None,
        "controller locator or expected digest differs",
    )
    require(
        path.name
        == f"llp0151-r4-selection-recovery-{expected_sha256}.py",
        "controller filename is not content-addressed",
    )
    identity = file_identity(path, maximum=2 * 1024 * 1024)
    require(
        identity["sha256"] == expected_sha256
        and identity["uid"] == 0
        and identity["gid"] == 0
        and identity["mode"] == 0o755
        and identity["nlink"] == 1
        and identity["xattrs"] == [],
        "controller same-fd identity differs",
    )
    return identity


def _validate_python_runtime_record(
    record: Mapping[str, Any],
) -> dict[str, Any]:
    expected = PINNED_EXECUTABLES[str(PYTHON_PATH)]
    flags = record.get("flags")
    require(
        set(record) == {
            "flags",
            "identity",
            "proc_self_exe",
            "status",
            "sys_executable",
        }
        and record.get("status") == "PASS"
        and record.get("sys_executable") == str(PYTHON_PATH)
        and record.get("proc_self_exe") == str(PYTHON_PATH)
        and isinstance(flags, dict)
        and set(flags)
        == {
            "ignore_environment",
            "isolated",
            "no_site",
            "no_user_site",
            "safe_path",
        }
        and {
            key: flags[key]
            for key in flags
        }
        == {
            "ignore_environment": 1,
            "isolated": 1,
            "no_site": 1,
            "no_user_site": 1,
            "safe_path": True,
        }
        and all(
            type(flags[key]) is int and flags[key] == 1
            for key in (
                "ignore_environment",
                "isolated",
                "no_site",
                "no_user_site",
            )
        )
        and type(flags["safe_path"]) is bool
        and flags["safe_path"] is True
        and isinstance(record.get("identity"), dict),
        "Python runtime record differs",
    )
    identity = dict(record["identity"])
    require(
        set(identity)
        == {
            "device",
            "gid",
            "inode",
            "mode",
            "nlink",
            "path",
            "sha256",
            "size",
            "uid",
            "xattrs",
        }
        and all(
            type(identity[key]) is int
            for key in (
                "device",
                "gid",
                "inode",
                "mode",
                "nlink",
                "size",
                "uid",
            )
        )
        and identity["device"] > 0
        and identity["inode"] > 0
        and identity.get("path") == str(PYTHON_PATH)
        and identity.get("size") == expected["size"]
        and identity.get("sha256") == expected["sha256"]
        and identity.get("uid") == 0
        and identity.get("gid") == 0
        and identity.get("mode") == 0o755
        and identity.get("nlink") == 1
        and identity.get("xattrs") == [],
        "Python runtime identity differs",
    )
    return dict(record)


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — These reviewed bytes
# are authoritative only under the pinned isolated interpreter inode.
def verify_python_runtime() -> dict[str, Any]:
    require(
        sys.executable == str(PYTHON_PATH),
        "sys.executable is not the pinned Python",
    )
    executable = PinnedExecutable.open(str(PYTHON_PATH))
    try:
        proc_metadata = os.stat("/proc/self/exe")
        path_metadata = os.fstat(executable.descriptor)
        proc_target = os.readlink("/proc/self/exe")
        require(
            stable_stat_tuple(proc_metadata)
            == stable_stat_tuple(path_metadata),
            "/proc/self/exe is not the pinned Python inode",
        )
        record = {
            "flags": {
                "ignore_environment": sys.flags.ignore_environment,
                "isolated": sys.flags.isolated,
                "no_site": sys.flags.no_site,
                "no_user_site": sys.flags.no_user_site,
                "safe_path": sys.flags.safe_path,
            },
            "identity": executable.identity,
            "proc_self_exe": proc_target,
            "status": "PASS",
            "sys_executable": sys.executable,
        }
        return _validate_python_runtime_record(record)
    finally:
        executable.close()


def validate_options(options: argparse.Namespace) -> None:
    require(
        options.mode in {"preflight", "repair", "finalize"}
        and options.evidence_root.parent == RESTORE_PARENT
        and EVIDENCE_BASENAME_RE.fullmatch(
            options.evidence_root.name
        )
        is not None
        and options.evidence_root.name.endswith("-" + options.mode),
        "mode/evidence-root binding differs",
    )
    if options.mode == "finalize":
        require(
            options.repair_evidence_root is not None,
            "finalize requires repair evidence",
        )
    else:
        require(
            options.repair_evidence_root is None,
            "repair evidence is only valid for finalize",
        )


def failure_requires_quarantine(options: argparse.Namespace) -> bool:
    """Return whether a failed mode may mutate live quarantine controls."""

    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Preflight is an
    # observation-only transaction.  Even its failure path may not stop units
    # or create, replace, rename, or unlink policy-rc.d.
    return (
        bool(getattr(options, "_rollback_authorized", False))
        and getattr(options, "mode", None) in {"repair", "finalize"}
        and not bool(
            getattr(options, "_policy_absent_at_entry", False)
        )
        and not bool(
            getattr(options, "_preexisting_final_boundary", False)
        )
        and not bool(getattr(options, "_finalization_committed", False))
    )


def execute(options: argparse.Namespace) -> int:
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Failure cleanup
    # is default-deny.  No prelude failure may infer authority from the mode
    # name and mutate an already-final host.
    options._rollback_authorized = False
    options._irreversible_unlink_attempted = False
    evidence: Evidence | None = None
    runtime: Runtime | None = None
    failure: dict[str, Any] | None = None
    try:
        require(sys.platform.startswith("linux"), "Linux runtime required")
        require(os.geteuid() == 0, "effective UID 0 required")
        interpreter = verify_python_runtime()
        validate_options(options)
        declared = Path(__file__)
        require(declared.is_absolute(), "controller path must be absolute")
        controller = verify_controller_self(
            declared,
            options.expected_controller_sha256,
        )
        evidence = Evidence(options.evidence_root, mode=options.mode)
        evidence.write_json(
            "controller.v1.json",
            {
                "argv": sys.argv,
                "controller": controller,
                "evidence_root": str(options.evidence_root),
                "failure_controller_sha256": (
                    FAILURE_CONTROLLER_SHA256
                ),
                "failure_launcher_sha256": FAILURE_LAUNCHER_SHA256,
                "failure_root": str(FAILURE_ROOT),
                "interpreter": interpreter,
                "mode": options.mode,
            },
        )
        runtime = Runtime.open()
        evidence.write_json(
            "runtime.v1.json",
            {
                "executables": {
                    str(executable.path): executable.identity
                    for executable in (
                        runtime.apt_mark,
                        runtime.dpkg,
                        runtime.dpkg_query,
                        runtime.systemctl,
                    )
                },
                "status": "PASS",
            },
        )
        if options.mode in {"preflight", "repair"}:
            completion = run_repair(options, evidence, runtime)
        else:
            completion = run_finalize(options, evidence, runtime)
        print(
            canonical_bytes(
                {
                    "evidence_root": str(options.evidence_root),
                    "mode": options.mode,
                    "status": completion["status"],
                }
            ).decode(),
            end="",
        )
        return 0
    except BaseException as exc:
        failure = {
            "error": repr(exc),
            "mode": getattr(options, "mode", None),
            "status": "FAIL",
            "traceback": traceback.format_exc(limit=24),
        }
        if getattr(options, "_quarantine_attempted", False):
            failure["quarantine"] = getattr(
                options,
                "_quarantine_result",
                None,
            )
        elif runtime is not None and failure_requires_quarantine(options):
            try:
                failure["quarantine"] = ensure_quarantine(
                    runtime,
                    evidence,
                    classified_policy=getattr(
                        options,
                        "_rollback_policy_authority",
                        None,
                    ),
                )
            except BaseException as quarantine_error:
                failure["quarantine_error"] = repr(quarantine_error)
        if evidence is not None:
            try:
                evidence.write_json("failure.v1.json", failure)
                os.sync()
            except BaseException as evidence_error:
                failure["evidence_error"] = repr(evidence_error)
        print(canonical_bytes(failure).decode(), end="", file=sys.stderr)
        return 2
    finally:
        if runtime is not None:
            runtime.close()
        if evidence is not None:
            evidence.close()


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument(
        "--mode",
        required=True,
        choices=("preflight", "repair", "finalize"),
    )
    result.add_argument("--evidence-root", type=Path, required=True)
    result.add_argument("--expected-controller-sha256", required=True)
    result.add_argument("--repair-evidence-root", type=Path)
    return result


if __name__ == "__main__":
    raise SystemExit(execute(parser().parse_args()))
