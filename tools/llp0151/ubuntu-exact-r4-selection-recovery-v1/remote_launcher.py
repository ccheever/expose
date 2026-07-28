#!/usr/bin/python3.12 -BIS
"""Remote one-shot launcher for Ubuntu Exact R4 selection recovery v1.

The launcher consumes one completed bootstrap transfer, creates independent
rehearsal and live source inodes, runs one copied-admindir rehearsal, one dirty
preflight, at most one repair, and one repaired preflight.  Every attempt is
durably journaled before launch.  There is intentionally no retry, cleanup,
service action, policy action, finalization, presenter, package transaction, or
device command.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import types
from typing import Any, Mapping, Sequence


PROFILE = "ubuntu-exact-r4-selection-recovery-v1"
REMOTE_ROOT = Path("/var/lib/expose-llp0151-r4-selection-recovery-v1")
INCOMING_ROOT = REMOTE_ROOT / "incoming"
JOURNAL_PATH = REMOTE_ROOT / "journal.v1.json"
SOURCE_ROOT = Path(
    "/var/lib/expose-llp0151-r4-selection-recovery-source-v1"
)
REHEARSAL_ROOT = SOURCE_ROOT / "rehearsal"
TOOLS_ROOT = SOURCE_ROOT / "tools"
LOG_ROOT = REMOTE_ROOT / "logs"
RESTORE_PARENT = Path("/var/lib/expose-llp0151-r4-restore")
FAILURE_ROOT = (
    RESTORE_PARENT / "20260728T042418Z-c1eaa35d16d0688e-execute"
)
DEINSTALL_PATH = FAILURE_ROOT / "dpkg-call-03.stdin.bin"
# The failed v1 copied-state root is intentionally not named or admitted here.
# A reviewed successor tuple must replace these placeholders together.
SUCCESSOR_PROBE_ADMITTED = False
SUCCESSOR_PROBE_PROFILE: str | None = None
COPIED_ADMIN: Path | None = None
SUCCESSOR_PROBE_TERMINAL_SIZE: int | None = None
SUCCESSOR_PROBE_TERMINAL_SHA256: str | None = None

CONTROLLER_NAME = "llp0151-r4-selection-recovery.py"
FIXTURE_NAME = "llp0151-r4-selection-recovery-fixture.py"
BOOTSTRAP_NAME = "remote_bootstrap.py"
LAUNCHER_NAME = "remote_launcher.py"
VALIDATOR_NAME = "terminal_validator.py"
ARTIFACT_NAMES = (
    BOOTSTRAP_NAME,
    CONTROLLER_NAME,
    FIXTURE_NAME,
    LAUNCHER_NAME,
    VALIDATOR_NAME,
)
RECEIVED_NAMES = (
    CONTROLLER_NAME,
    FIXTURE_NAME,
    LAUNCHER_NAME,
    VALIDATOR_NAME,
)

CONTROLLER_SIZE = 223_478
CONTROLLER_SHA256 = (
    "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d"
)
FIXTURE_SIZE = 181_121
FIXTURE_SHA256 = (
    "8adf37a67e3e68f606aabb2ebcae277ccb232ac63e3f25329dd0e67e7310e072"
)
LIVE_CONTROLLER = RESTORE_PARENT / (
    f"llp0151-r4-selection-recovery-{CONTROLLER_SHA256}.py"
)
REHEARSAL_CONTROLLER = REHEARSAL_ROOT / CONTROLLER_NAME
REHEARSAL_FIXTURE = REHEARSAL_ROOT / FIXTURE_NAME
STAGED_LAUNCHER = TOOLS_ROOT / LAUNCHER_NAME
STAGED_VALIDATOR = TOOLS_ROOT / VALIDATOR_NAME
SOURCE_AUTHORITY_PATH = SOURCE_ROOT / "source-authority.v1.json"
REPAIR_INTENT_PATH = REMOTE_ROOT / "repair-intent.v1.json"
TERMINAL_PATH = REMOTE_ROOT / "terminal.v1.json"
FAILURE_PATH = REMOTE_ROOT / "failure.v1.json"

MAX_REHEARSAL_STDOUT = 4096
INVERSE_SELECTION_SHA256 = (
    "7c874c3469813c5e03b05edd1b430e6558c7d4da9b09aed52faa94513681860c"
)
REPAIRED_STATUS_SHA256 = (
    "ef9124ceffe54fd99ee078a7d0a7f134495468f1bb211a569eaf528a6589fe82"
)
DIRTY_STATUS_SIZE = 1_013_108
DIRTY_STATUS_SHA256 = (
    "2bb399f0c01cfcfe41449b7a5c54a260d5bb0a06d873b5fa2e5680f64c4bd708"
)
ORIGINAL_STATUS_OLD_SIZE = 1_012_790
ORIGINAL_STATUS_OLD_SHA256 = (
    "066f6e8c30fa69753de106c029e329fd025a60f0c3da2fad3d7089ccdd2eea72"
)
PYTHON = Path("/usr/bin/python3.12")
SYSTEMCTL = Path("/usr/bin/systemctl")
SYSTEMD_RUN = Path("/usr/bin/systemd-run")
PINNED_EXECUTABLES = {
    PYTHON: (
        8_020_928,
        "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118",
    ),
    SYSTEMCTL: (
        1_501_304,
        "7ba82b5ba146759c710e1b80fadaa3fdbc0f9b85c8fb2c8c3196b7b1a0037ef8",
    ),
    SYSTEMD_RUN: (
        68_392,
        "49f0bf95eb8a781b93853bf9fc981b4929dd0009f55a3e6db95534c0a2d11716",
    ),
}
BASE_ENVIRONMENT = {
    "HOME": "/root",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "TZ": "UTC",
}
UNSET_ENVIRONMENT = (
    "BASH_ENV",
    "ENV",
    "GCONV_PATH",
    "LD_AUDIT",
    "LD_LIBRARY_PATH",
    "LD_PRELOAD",
    "LOCPATH",
    "NLSPATH",
    "PYTHONHOME",
    "PYTHONPATH",
    "PYTHONSTARTUP",
)
BOUNDING_CAPABILITIES = (
    "CAP_CHOWN",
    "CAP_DAC_OVERRIDE",
    "CAP_DAC_READ_SEARCH",
    "CAP_FOWNER",
    "CAP_FSETID",
    "CAP_KILL",
    "CAP_SETGID",
    "CAP_SETUID",
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The frozen
    # controller's complete process census dereferences /proc/<pid>/exe across
    # desktop UIDs; the transient unit needs ptrace-read authority, but exposes
    # no ptrace operation or executable other than the frozen controller/DPKG.
    "CAP_SYS_PTRACE",
)
MAX_ARTIFACT_SIZE = 2 * 1024 * 1024
MAX_LOG_BYTES = 32 * 1024 * 1024
MAX_JOURNAL_BYTES = 4 * 1024 * 1024
COMMAND_TIMEOUT_SECONDS = 4 * 60 * 60
TRANSACTION_RE = re.compile(
    r"^([0-9]{8}T[0-9]{6}Z)-([0-9a-f]{16})$"
)
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class LaunchError(RuntimeError):
    """A one-shot launch authority, state, or terminal proof differs."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise LaunchError(message)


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


def fsync_directory(path: Path) -> None:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
    )
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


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
            f"{path}: unstable or attributed file",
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


def validate_directory(path: Path, *, mode: int) -> os.stat_result:
    metadata = path.stat(follow_symlinks=False)
    require(
        stat.S_ISDIR(metadata.st_mode)
        and metadata.st_uid == 0
        and metadata.st_gid == 0
        and stat.S_IMODE(metadata.st_mode) == mode
        and metadata.st_nlink >= 2
        and os.listxattr(path) == [],
        f"{path}: protected directory differs",
    )
    return metadata


def exact_identity(path: Path, expected: tuple[int, str]) -> dict[str, Any]:
    size, digest = expected
    raw, metadata = read_regular(
        path,
        maximum=size,
        uid=0,
        gid=0,
        mode=0o755,
        nlink=None,
    )
    require(
        len(raw) == size and sha256_bytes(raw) == digest,
        f"{path}: executable bytes differ",
    )
    return {
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path": str(path),
        "sha256": digest,
        "size": size,
    }


def exclusive_write(path: Path, raw: bytes, mode: int = 0o600) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | os.O_CLOEXEC
        | os.O_NOFOLLOW,
        mode,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            require(written > 0, f"{path}: write stopped")
            offset += written
        os.fchmod(descriptor, mode)
        os.fchown(descriptor, 0, 0)
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    fsync_directory(path.parent)


def copy_new(source: Path, target: Path, *, mode: int) -> dict[str, Any]:
    raw, source_metadata = read_regular(
        source,
        maximum=MAX_ARTIFACT_SIZE,
        uid=0,
        gid=0,
        mode=0o700,
    )
    exclusive_write(target, raw, mode)
    copied, target_metadata = read_regular(
        target,
        maximum=len(raw),
        uid=0,
        gid=0,
        mode=mode,
    )
    require(
        copied == raw
        and sha256_bytes(copied) == sha256_bytes(raw)
        and (target_metadata.st_dev, target_metadata.st_ino)
        != (source_metadata.st_dev, source_metadata.st_ino),
        f"{target}: independent source copy differs",
    )
    return {
        "device": target_metadata.st_dev,
        "inode": target_metadata.st_ino,
        "mode": mode,
        "path": str(target),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
    }


def parse_manifest(
    encoded: str,
    *,
    source_commit: str,
) -> tuple[dict[str, Any], bytes]:
    require(
        encoded.isascii() and len(encoded) <= 96 * 1024,
        "artifact manifest transport differs",
    )
    try:
        raw = base64.b64decode(encoded, validate=True)
        value = json.loads(raw)
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError("artifact manifest differs") from exc
    require(
        isinstance(value, dict)
        and canonical_bytes(value) == raw
        and set(value)
        == {"artifacts", "format", "profile", "source_commit"}
        and value["format"]
        == "llp0151-r4-selection-recovery-artifacts-v1"
        and value["profile"] == PROFILE
        and value["source_commit"] == source_commit
        and isinstance(value["artifacts"], list)
        and [item.get("name") for item in value["artifacts"]]
        == list(ARTIFACT_NAMES),
        "artifact manifest framing differs",
    )
    for record in value["artifacts"]:
        require(
            isinstance(record, dict)
            and set(record) == {"name", "sha256", "size"}
            and type(record["size"]) is int
            and 0 < record["size"] <= MAX_ARTIFACT_SIZE
            and isinstance(record["sha256"], str)
            and SHA256_RE.fullmatch(record["sha256"]) is not None,
            "artifact manifest record differs",
        )
    by_name = {item["name"]: item for item in value["artifacts"]}
    require(
        by_name[CONTROLLER_NAME]
        == {
            "name": CONTROLLER_NAME,
            "sha256": CONTROLLER_SHA256,
            "size": CONTROLLER_SIZE,
        }
        and by_name[FIXTURE_NAME]
        == {
            "name": FIXTURE_NAME,
            "sha256": FIXTURE_SHA256,
            "size": FIXTURE_SIZE,
        },
        "frozen artifact identities differ",
    )
    return value, raw


def read_journal() -> dict[str, Any]:
    raw, _ = read_regular(
        JOURNAL_PATH,
        maximum=MAX_JOURNAL_BYTES,
        uid=0,
        gid=0,
        mode=0o600,
    )
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError("remote journal JSON differs") from exc
    require(canonical_bytes(value) == raw, "remote journal is not canonical")
    return value


def replace_journal(value: Mapping[str, Any]) -> None:
    temporary = REMOTE_ROOT / ".journal.launcher.next"
    exclusive_write(temporary, canonical_bytes(value))
    os.replace(temporary, JOURNAL_PATH)
    fsync_directory(REMOTE_ROOT)


def advance_journal(
    *,
    expected_sequence: int,
    expected_state: str,
    state: str,
    record: Mapping[str, Any],
) -> dict[str, Any]:
    current = read_journal()
    require(
        type(expected_sequence) is int
        and type(current.get("sequence")) is int
        and current.get("sequence") == expected_sequence
        and current.get("state") == expected_state
        and isinstance(current.get("phases", []), list),
        "remote journal transition authority differs",
    )
    value = {
        **current,
        "phases": [*current.get("phases", []), dict(record)],
        "sequence": expected_sequence + 1,
        "state": state,
    }
    replace_journal(value)
    return value


def validate_transfer(
    *,
    transaction_id: str,
    source_commit: str,
    manifest: Mapping[str, Any],
    manifest_raw: bytes,
    expected_launcher_sha256: str,
) -> dict[str, Any]:
    validate_directory(REMOTE_ROOT, mode=0o700)
    validate_directory(INCOMING_ROOT, mode=0o700)
    journal = read_journal()
    require(
        set(journal)
        == {
            "artifact_manifest_sha256",
            "format",
            "observation",
            "profile",
            "received",
            "sequence",
            "source_commit",
            "state",
            "transaction_id",
        }
        and journal.get("format")
        == "llp0151-r4-selection-recovery-remote-journal-v1"
        and journal.get("profile") == PROFILE
        and journal.get("source_commit") == source_commit
        and journal.get("transaction_id") == transaction_id
        and journal.get("artifact_manifest_sha256")
        == sha256_bytes(manifest_raw)
        and type(journal.get("sequence")) is int
        and journal.get("sequence") == len(RECEIVED_NAMES)
        and journal.get("state") == "TRANSFERRED"
        and isinstance(journal.get("received"), list)
        and len(journal["received"]) == len(RECEIVED_NAMES),
        "completed transfer journal differs",
    )
    records = {record["name"]: record for record in manifest["artifacts"]}
    identities: dict[str, dict[str, Any]] = {}
    for index, name in enumerate(RECEIVED_NAMES):
        record = records[name]
        raw, metadata = read_regular(
            INCOMING_ROOT / name,
            maximum=record["size"],
            uid=0,
            gid=0,
            mode=0o700,
        )
        require(
            len(raw) == record["size"]
            and sha256_bytes(raw) == record["sha256"],
            f"{name}: transferred bytes differ",
        )
        admitted = journal["received"][index]
        require(
            isinstance(admitted, dict)
            and set(admitted)
            == {"device", "inode", "mode", "path", "sha256", "size"}
            and type(admitted["device"]) is int
            and type(admitted["inode"]) is int
            and type(admitted["mode"]) is int
            and type(admitted["size"]) is int
            and admitted
            == {
                "device": metadata.st_dev,
                "inode": metadata.st_ino,
                "mode": 0o700,
                "path": str(INCOMING_ROOT / name),
                "sha256": record["sha256"],
                "size": record["size"],
            },
            f"{name}: transfer journal identity differs",
        )
        identities[name] = {
            "device": metadata.st_dev,
            "inode": metadata.st_ino,
            "sha256": record["sha256"],
            "size": record["size"],
        }
    require(
        Path(__file__).resolve(strict=True) == INCOMING_ROOT / LAUNCHER_NAME
        and records[LAUNCHER_NAME]["sha256"]
        == expected_launcher_sha256
        and identities[LAUNCHER_NAME]["sha256"]
        == expected_launcher_sha256,
        "executing launcher identity differs",
    )
    return identities


def stage_source(
    *,
    manifest: Mapping[str, Any],
    source_commit: str,
    transaction_id: str,
) -> dict[str, Any]:
    require(
        not os.path.lexists(SOURCE_ROOT),
        "fixed source root already exists",
    )
    os.mkdir(SOURCE_ROOT, 0o700)
    os.chown(SOURCE_ROOT, 0, 0)
    os.mkdir(REHEARSAL_ROOT, 0o700)
    os.chown(REHEARSAL_ROOT, 0, 0)
    os.mkdir(TOOLS_ROOT, 0o700)
    os.chown(TOOLS_ROOT, 0, 0)
    fsync_directory(SOURCE_ROOT.parent)
    records = {
        "rehearsal_controller": copy_new(
            INCOMING_ROOT / CONTROLLER_NAME,
            REHEARSAL_CONTROLLER,
            mode=0o755,
        ),
        "rehearsal_fixture": copy_new(
            INCOMING_ROOT / FIXTURE_NAME,
            REHEARSAL_FIXTURE,
            mode=0o755,
        ),
        # @ref LLP 0151#routine-successor-transaction-binding — The frozen
        # evidence validator admits this content-addressed controller only
        # directly beneath the historical restore parent.
        "live_controller": copy_new(
            INCOMING_ROOT / CONTROLLER_NAME,
            LIVE_CONTROLLER,
            mode=0o755,
        ),
        "launcher": copy_new(
            INCOMING_ROOT / LAUNCHER_NAME,
            STAGED_LAUNCHER,
            mode=0o755,
        ),
        "validator": copy_new(
            INCOMING_ROOT / VALIDATOR_NAME,
            STAGED_VALIDATOR,
            mode=0o755,
        ),
    }
    require(
        records["rehearsal_controller"]["sha256"] == CONTROLLER_SHA256
        and records["live_controller"]["sha256"] == CONTROLLER_SHA256
        and records["rehearsal_fixture"]["sha256"] == FIXTURE_SHA256
        and records["rehearsal_controller"]["inode"]
        != records["live_controller"]["inode"],
        "frozen independent source identities differ",
    )
    authority = {
        "artifact_manifest": manifest,
        "format": "llp0151-r4-selection-recovery-source-authority-v1",
        "profile": PROFILE,
        "records": records,
        "source_commit": source_commit,
        "status": "STAGED",
        "transaction_id": transaction_id,
    }
    exclusive_write(SOURCE_AUTHORITY_PATH, canonical_bytes(authority))
    for path in (REHEARSAL_ROOT, TOOLS_ROOT, SOURCE_ROOT):
        os.chmod(path, 0o555)
        fsync_directory(path)
    return authority


def load_validator(path: Path, expected_sha256: str) -> types.ModuleType:
    raw, metadata = read_regular(
        path,
        maximum=MAX_ARTIFACT_SIZE,
        uid=0,
        gid=0,
        mode=0o755,
    )
    require(
        sha256_bytes(raw) == expected_sha256
        and metadata.st_nlink == 1,
        "terminal validator identity differs",
    )
    specification = importlib.util.spec_from_file_location(
        "llp0151_r4_selection_terminal_validator",
        path,
    )
    require(
        specification is not None and specification.loader is not None,
        "terminal validator import differs",
    )
    module = importlib.util.module_from_spec(specification)
    sys.modules[specification.name] = module
    specification.loader.exec_module(module)
    return module


def phase_nonce(transaction_id: str, phase: str) -> str:
    return hashlib.sha256(f"{transaction_id}:{phase}".encode()).hexdigest()[:16]


def evidence_root(transaction_id: str, phase: str, mode: str) -> Path:
    matching = TRANSACTION_RE.fullmatch(transaction_id)
    require(matching is not None, "transaction identifier differs")
    return RESTORE_PARENT / (
        f"{matching.group(1)}-{phase_nonce(transaction_id, phase)}-{mode}"
    )


def unit_name(transaction_id: str, phase: str) -> str:
    return (
        "expose-llp0151-r4-selection-recovery-v1-"
        f"{phase_nonce(transaction_id, phase)}-{phase}"
    )


def parse_unit_state(raw: bytes, expected_unit: str) -> dict[str, str]:
    require(raw.endswith(b"\n") and b"\0" not in raw, "unit state framing differs")
    result: dict[str, str] = {}
    for line in raw.decode("utf-8").splitlines():
        key, separator, value = line.partition("=")
        require(separator == "=" and key not in result, "unit state row differs")
        result[key] = value
    require(
        result
        == {
            "ActiveState": "inactive",
            "Id": f"{expected_unit}.service",
            "Job": "",
            "LoadState": "not-found",
            "MainPID": "0",
            "SubState": "dead",
        },
        "transient unit is not exactly quiescent",
    )
    return result


def run_pinned_capture(
    executable: Path,
    argv: Sequence[str],
    *,
    timeout_seconds: float,
    leave_unit_on_timeout: bool = False,
) -> subprocess.CompletedProcess[bytes]:
    require(
        argv
        and argv[0] == str(executable)
        and 0 < timeout_seconds <= COMMAND_TIMEOUT_SECONDS,
        "pinned command invocation differs",
    )
    before = exact_identity(executable, PINNED_EXECUTABLES[executable])
    descriptor = os.open(
        executable,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
    )
    process = subprocess.Popen(
        list(argv),
        executable=f"/proc/self/fd/{descriptor}",
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(BASE_ENVIRONMENT),
        pass_fds=(descriptor,),
        start_new_session=True,
    )
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as exc:
        if leave_unit_on_timeout:
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=5)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait(timeout=5)
        raise LaunchError(
            f"{executable}: client timeout; remote unit was not stopped"
        ) from exc
    finally:
        os.close(descriptor)
    require(
        len(stdout) + len(stderr) <= MAX_LOG_BYTES,
        f"{executable}: client output exceeds bound",
    )
    after = exact_identity(executable, PINNED_EXECUTABLES[executable])
    require(before == after, f"{executable}: executable changed across call")
    return subprocess.CompletedProcess(argv, process.returncode, stdout, stderr)


def unit_state(unit: str) -> dict[str, str]:
    properties = "ActiveState,Id,Job,LoadState,MainPID,SubState"
    completed = run_pinned_capture(
        SYSTEMCTL,
        (
            str(SYSTEMCTL),
            "show",
            f"{unit}.service",
            f"--property={properties}",
            "--no-pager",
        ),
        timeout_seconds=60,
    )
    require(
        completed.returncode == 0 and completed.stderr == b"",
        "systemctl unit observation differs",
    )
    return parse_unit_state(completed.stdout, unit)


def create_log(path: Path) -> None:
    exclusive_write(path, b"", 0o600)


def read_log(path: Path) -> bytes:
    raw, _ = read_regular(
        path,
        maximum=MAX_LOG_BYTES,
        uid=0,
        gid=0,
        mode=0o600,
    )
    return raw


def common_properties(stdout_path: Path, stderr_path: Path) -> list[str]:
    return [
        "User=",
        "PrivateNetwork=yes",
        "PrivateTmp=yes",
        "PrivateDevices=yes",
        "PrivateMounts=yes",
        "NoNewPrivileges=yes",
        "ProtectHome=read-only",
        "ProtectSystem=no",
        "ProtectClock=yes",
        "ProtectControlGroups=yes",
        "ProtectKernelLogs=yes",
        "ProtectKernelModules=yes",
        "ProtectKernelTunables=yes",
        "RestrictAddressFamilies=AF_UNIX",
        "RestrictRealtime=yes",
        "RestrictSUIDSGID=yes",
        "LockPersonality=yes",
        "KillMode=control-group",
        "TimeoutStopSec=15s",
        "StandardInput=null",
        f"StandardOutput=append:{stdout_path}",
        f"StandardError=append:{stderr_path}",
        "UMask=0077",
        "AmbientCapabilities=",
        "CapabilityBoundingSet=" + " ".join(BOUNDING_CAPABILITIES),
        "UnsetEnvironment=" + " ".join(UNSET_ENVIRONMENT),
    ]


def rehearsal_properties(stdout_path: Path, stderr_path: Path) -> list[str]:
    values = common_properties(stdout_path, stderr_path)
    values[values.index("ProtectSystem=no")] = "ProtectSystem=strict"
    values[values.index("CapabilityBoundingSet=" + " ".join(BOUNDING_CAPABILITIES))] = (
        "CapabilityBoundingSet="
    )
    values.extend(
        (
            "InaccessiblePaths=/var/lib/dpkg",
            "InaccessiblePaths=/var/lib/apt",
            "InaccessiblePaths=/var/cache/apt",
            "InaccessiblePaths=/var/log/dpkg.log",
            "InaccessiblePaths=/var/log/apt",
        )
    )
    return values


def run_unit(
    *,
    transaction_id: str,
    phase: str,
    command: Sequence[str],
    rehearsal: bool,
) -> tuple[bytes, bytes, dict[str, str]]:
    unit = unit_name(transaction_id, phase)
    unit_state(unit)
    stdout_path = LOG_ROOT / f"{phase}.stdout.log"
    stderr_path = LOG_ROOT / f"{phase}.stderr.log"
    create_log(stdout_path)
    create_log(stderr_path)
    properties = (
        rehearsal_properties(stdout_path, stderr_path)
        if rehearsal
        else common_properties(stdout_path, stderr_path)
    )
    argv = [
        str(SYSTEMD_RUN),
        "--quiet",
        "--wait",
        "--collect",
        f"--unit={unit}",
    ]
    for name, value in sorted(BASE_ENVIRONMENT.items()):
        argv.append(f"--setenv={name}={value}")
    for value in properties:
        argv.extend(("--property", value))
    argv.extend(command)
    completed = run_pinned_capture(
        SYSTEMD_RUN,
        tuple(argv),
        timeout_seconds=COMMAND_TIMEOUT_SECONDS,
        leave_unit_on_timeout=True,
    )
    stdout = read_log(stdout_path)
    stderr = read_log(stderr_path)
    terminal_state = unit_state(unit)
    require(
        completed.returncode == 0
        and completed.stdout == b""
        and completed.stderr == b"",
        f"{phase}: transient-unit client result differs",
    )
    return stdout, stderr, terminal_state


def verify_copied_status() -> dict[str, str]:
    values: dict[str, str] = {}
    for name, size, digest in (
        ("status", DIRTY_STATUS_SIZE, DIRTY_STATUS_SHA256),
        (
            "status-old",
            ORIGINAL_STATUS_OLD_SIZE,
            ORIGINAL_STATUS_OLD_SHA256,
        ),
    ):
        raw, metadata = read_regular(
            COPIED_ADMIN / name,
            maximum=size,
            uid=0,
            gid=0,
            mode=0o644,
        )
        require(
            len(raw) == size and sha256_bytes(raw) == digest,
            f"copied {name} differs",
        )
        values[name] = digest
        values[name + "_inode"] = (
            f"{metadata.st_dev}:{metadata.st_ino}"
        )
    return values


def validate_rehearsal_output(stdout: bytes, stderr: bytes) -> dict[str, Any]:
    require(
        isinstance(COPIED_ADMIN, Path)
        and 0 < len(stdout) <= MAX_REHEARSAL_STDOUT,
        "copied-admindir rehearsal authority differs",
    )
    try:
        receipt = json.loads(stdout)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError("copied-admindir rehearsal receipt differs") from exc
    # @ref LLP 0151#routine-successor-transaction-binding — The successor
    # copied root is not the failed-v1 path, so bind the exact canonical
    # semantic receipt to the reviewed successor path instead of stale bytes.
    require(
        canonical_bytes(receipt) == stdout
        and receipt
        == {
            "admindir_source": str(COPIED_ADMIN),
            "inverse_selection_sha256": INVERSE_SELECTION_SHA256,
            "post_status_old_sha256": DIRTY_STATUS_SHA256,
            "post_status_sha256": REPAIRED_STATUS_SHA256,
            "status": "PASS",
        },
        "copied-admindir rehearsal receipt differs",
    )
    text = stderr.decode("utf-8", errors="strict")
    require(
        re.search(r"Ran 142 tests in [0-9.]+s\n", text) is not None
        and text.endswith("\nOK\n")
        and "skipped=" not in text
        and "FAILED" not in text
        and "Traceback" not in text,
        "copied-admindir fixture test log differs",
    )
    return {
        "stderr_sha256": sha256_bytes(stderr),
        "stderr_size": len(stderr),
        "stdout_sha256": sha256_bytes(stdout),
        "stdout_size": len(stdout),
        "test_count": 142,
    }


def controller_command(
    *,
    mode: str,
    root: Path,
) -> tuple[str, ...]:
    require(mode in {"preflight", "repair"}, "controller mode differs")
    return (
        str(PYTHON),
        "-B",
        "-I",
        "-S",
        "-X",
        "dev",
        "-W",
        "error",
        str(LIVE_CONTROLLER),
        "--mode",
        mode,
        "--evidence-root",
        str(root),
        "--expected-controller-sha256",
        CONTROLLER_SHA256,
    )


def validate_controller_stdout(
    raw: bytes,
    *,
    mode: str,
    root: Path,
) -> dict[str, Any]:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError(f"{mode}: controller stdout differs") from exc
    require(
        canonical_bytes(value) == raw
        and value
        == {
            "evidence_root": str(root),
            "mode": mode,
            "status": "PASS",
        },
        f"{mode}: controller receipt differs",
    )
    return value


def write_failure(value: Mapping[str, Any]) -> None:
    try:
        exclusive_write(FAILURE_PATH, canonical_bytes(value))
    except BaseException:
        pass


def arm_one_repair(
    *,
    transaction_id: str,
    source_commit: str,
    repair_root: Path,
    repair_argv: Sequence[str],
) -> dict[str, Any]:
    intent = {
        "argv": list(repair_argv),
        "controller_sha256": CONTROLLER_SHA256,
        "evidence_root": str(repair_root),
        "format": "llp0151-r4-selection-recovery-repair-intent-v1",
        "only_live_mutation": [
            "/usr/bin/dpkg",
            "--no-triggers",
            "--set-selections",
        ],
        "profile": PROFILE,
        "source_commit": source_commit,
        "status": "DURABLE_BEFORE_ONE_REPAIR",
        "transaction_id": transaction_id,
    }
    # @ref LLP 0151#routine-successor-transaction-binding — Failure to write
    # either durable intent record aborts before the sole repair unit exists.
    exclusive_write(REPAIR_INTENT_PATH, canonical_bytes(intent))
    advance_journal(
        expected_sequence=9,
        expected_state="INITIAL_PREFLIGHT_PASS",
        state="REPAIR_ARMED",
        record=intent,
    )
    return intent


def execute(
    *,
    transaction_id: str,
    source_commit: str,
    manifest: Mapping[str, Any],
    manifest_raw: bytes,
    expected_launcher_sha256: str,
) -> dict[str, Any]:
    # @ref LLP 0151#routine-successor-transaction-binding — Never turn the
    # failed v1 probe's copied tree into rehearsal authority.
    require(
        SUCCESSOR_PROBE_ADMITTED
        and isinstance(SUCCESSOR_PROBE_PROFILE, str)
        and isinstance(COPIED_ADMIN, Path)
        and type(SUCCESSOR_PROBE_TERMINAL_SIZE) is int
        and SUCCESSOR_PROBE_TERMINAL_SIZE > 0
        and isinstance(SUCCESSOR_PROBE_TERMINAL_SHA256, str)
        and SHA256_RE.fullmatch(SUCCESSOR_PROBE_TERMINAL_SHA256)
        is not None,
        "reviewed successor copied-admindir probe is not pinned",
    )
    records = {record["name"]: record for record in manifest["artifacts"]}
    transfer = validate_transfer(
        transaction_id=transaction_id,
        source_commit=source_commit,
        manifest=manifest,
        manifest_raw=manifest_raw,
        expected_launcher_sha256=expected_launcher_sha256,
    )
    require(not os.path.lexists(LOG_ROOT), "fixed log root already exists")
    os.mkdir(LOG_ROOT, 0o700)
    os.chown(LOG_ROOT, 0, 0)
    fsync_directory(REMOTE_ROOT)
    source = stage_source(
        manifest=manifest,
        source_commit=source_commit,
        transaction_id=transaction_id,
    )
    advance_journal(
        expected_sequence=4,
        expected_state="TRANSFERRED",
        state="SOURCE_STAGED",
        record={"source": source, "status": "PASS"},
    )
    validator = load_validator(
        STAGED_VALIDATOR,
        records[VALIDATOR_NAME]["sha256"],
    )

    copied_before = verify_copied_status()
    advance_journal(
        expected_sequence=5,
        expected_state="SOURCE_STAGED",
        state="REHEARSAL_ARMED",
        record={
            "copied_state": copied_before,
            "status": "DURABLE_BEFORE_REHEARSAL",
        },
    )
    rehearsal_stdout, rehearsal_stderr, rehearsal_unit = run_unit(
        transaction_id=transaction_id,
        phase="rehearsal",
        rehearsal=True,
        command=(
            str(PYTHON),
            "-B",
            "-I",
            "-S",
            "-X",
            "dev",
            "-W",
            "error",
            str(REHEARSAL_FIXTURE),
            "--copied-admindir",
            str(COPIED_ADMIN),
            "--deinstall-selection",
            str(DEINSTALL_PATH),
            "--dpkg",
            "/usr/bin/dpkg",
        ),
    )
    rehearsal_result = validate_rehearsal_output(
        rehearsal_stdout,
        rehearsal_stderr,
    )
    require(
        verify_copied_status() == copied_before,
        "copied admindir changed during rehearsal",
    )
    advance_journal(
        expected_sequence=6,
        expected_state="REHEARSAL_ARMED",
        state="REHEARSAL_PASS",
        record={
            "result": rehearsal_result,
            "status": "PASS",
            "unit": rehearsal_unit,
        },
    )

    initial_root = evidence_root(
        transaction_id,
        "initial-preflight",
        "preflight",
    )
    require(not os.path.lexists(initial_root), "initial evidence root exists")
    advance_journal(
        expected_sequence=7,
        expected_state="REHEARSAL_PASS",
        state="INITIAL_PREFLIGHT_ARMED",
        record={
            "evidence_root": str(initial_root),
            "status": "DURABLE_BEFORE_INITIAL_PREFLIGHT",
        },
    )
    initial_stdout, initial_stderr, initial_unit = run_unit(
        transaction_id=transaction_id,
        phase="initial-preflight",
        rehearsal=False,
        command=controller_command(mode="preflight", root=initial_root),
    )
    require(initial_stderr == b"", "initial preflight stderr differs")
    validate_controller_stdout(
        initial_stdout,
        mode="preflight",
        root=initial_root,
    )
    initial_validation = validator.validate_preflight(
        initial_root,
        expected_state="dirty",
    )
    advance_journal(
        expected_sequence=8,
        expected_state="INITIAL_PREFLIGHT_ARMED",
        state="INITIAL_PREFLIGHT_PASS",
        record={
            "result": initial_validation,
            "status": "PASS",
            "unit": initial_unit,
        },
    )

    repair_root = evidence_root(transaction_id, "repair", "repair")
    require(not os.path.lexists(repair_root), "repair evidence root exists")
    repair_argv = controller_command(mode="repair", root=repair_root)
    arm_one_repair(
        transaction_id=transaction_id,
        source_commit=source_commit,
        repair_root=repair_root,
        repair_argv=repair_argv,
    )
    repair_stdout, repair_stderr, repair_unit = run_unit(
        transaction_id=transaction_id,
        phase="repair",
        rehearsal=False,
        command=repair_argv,
    )
    require(repair_stderr == b"", "repair stderr differs")
    validate_controller_stdout(
        repair_stdout,
        mode="repair",
        root=repair_root,
    )
    controller = validator.load_controller(LIVE_CONTROLLER)
    repair_validation = controller.validate_repair_evidence(
        repair_root,
        expected_controller_sha256=CONTROLLER_SHA256,
    )
    advance_journal(
        expected_sequence=10,
        expected_state="REPAIR_ARMED",
        state="REPAIR_PASS",
        record={
            "result": repair_validation,
            "status": "PASS",
            "unit": repair_unit,
        },
    )

    post_root = evidence_root(
        transaction_id,
        "postrepair-preflight",
        "preflight",
    )
    require(not os.path.lexists(post_root), "postrepair evidence root exists")
    advance_journal(
        expected_sequence=11,
        expected_state="REPAIR_PASS",
        state="POSTREPAIR_PREFLIGHT_ARMED",
        record={
            "evidence_root": str(post_root),
            "status": "DURABLE_BEFORE_POSTREPAIR_PREFLIGHT",
        },
    )
    post_stdout, post_stderr, post_unit = run_unit(
        transaction_id=transaction_id,
        phase="postrepair-preflight",
        rehearsal=False,
        command=controller_command(mode="preflight", root=post_root),
    )
    require(post_stderr == b"", "postrepair preflight stderr differs")
    validate_controller_stdout(
        post_stdout,
        mode="preflight",
        root=post_root,
    )
    terminal = validator.validate_postrepair(
        LIVE_CONTROLLER,
        repair_root,
        post_root,
    )
    exclusive_write(TERMINAL_PATH, canonical_bytes(terminal))
    advance_journal(
        expected_sequence=12,
        expected_state="POSTREPAIR_PREFLIGHT_ARMED",
        state="POSTREPAIR_PREFLIGHT_PASS",
        record={
            "result_sha256": sha256_bytes(canonical_bytes(terminal)),
            "status": "PASS",
            "unit": post_unit,
        },
    )
    completed = advance_journal(
        expected_sequence=13,
        expected_state="POSTREPAIR_PREFLIGHT_PASS",
        state="COMPLETE",
        record={
            "claim": (
                "selection state repaired; exact quarantine retained; "
                "V5/presenter/pixel credit not claimed"
            ),
            "status": "PASS",
        },
    )
    return {
        "journal_sequence": completed["sequence"],
        "profile": PROFILE,
        "repair_evidence_root": str(repair_root),
        "source_commit": source_commit,
        "status": "PASS",
        "terminal": terminal,
        "terminal_sha256": sha256_bytes(canonical_bytes(terminal)),
        "transaction_id": transaction_id,
        "transfer": transfer,
    }


def parser() -> argparse.ArgumentParser:
    output = argparse.ArgumentParser(description=__doc__)
    output.add_argument("--transaction-id", required=True)
    output.add_argument("--source-commit", required=True)
    output.add_argument("--manifest-b64", required=True)
    output.add_argument("--expected-launcher-sha256", required=True)
    return output


def main(argv: Sequence[str] | None = None) -> int:
    options = parser().parse_args(argv)
    require(
        TRANSACTION_RE.fullmatch(options.transaction_id) is not None
        and COMMIT_RE.fullmatch(options.source_commit) is not None
        and SHA256_RE.fullmatch(options.expected_launcher_sha256) is not None,
        "launcher invocation framing differs",
    )
    require(
        sys.platform.startswith("linux")
        and os.getuid() == os.geteuid() == 0
        and sys.executable == str(PYTHON)
        and sys.flags.isolated == 1
        and sys.flags.no_site == 1
        and sys.flags.ignore_environment == 1,
        "launcher runtime differs",
    )
    exact_identity(PYTHON, PINNED_EXECUTABLES[PYTHON])
    exact_identity(SYSTEMCTL, PINNED_EXECUTABLES[SYSTEMCTL])
    exact_identity(SYSTEMD_RUN, PINNED_EXECUTABLES[SYSTEMD_RUN])
    manifest, manifest_raw = parse_manifest(
        options.manifest_b64,
        source_commit=options.source_commit,
    )
    try:
        result = execute(
            transaction_id=options.transaction_id,
            source_commit=options.source_commit,
            manifest=manifest,
            manifest_raw=manifest_raw,
            expected_launcher_sha256=options.expected_launcher_sha256,
        )
    except BaseException as exc:
        failure = {
            "error": repr(exc),
            "profile": PROFILE,
            "status": "FAIL_NO_RETRY",
            "transaction_id": options.transaction_id,
        }
        write_failure(failure)
        try:
            current = read_journal()
            if current.get("state") != "COMPLETE":
                sequence = current.get("sequence")
                require(
                    type(sequence) is int and sequence >= 0,
                    "failed journal sequence differs",
                )
                replace_journal(
                    {
                        **current,
                        "failure": failure,
                        "sequence": sequence + 1,
                        "state": "FAILED_NO_RETRY",
                    }
                )
        except BaseException:
            pass
        print(canonical_bytes(failure).decode(), end="", file=sys.stderr)
        return 2
    print(canonical_bytes(result).decode(), end="")
    return 0


# @ref LLP 0151#routine-successor-transaction-binding — One commit-bound
# profile, fresh roots, one repair intent, monotonic evidence, no retry.
# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Undo only the
# admitted selection write and preserve the quarantine needed for later work.
# @ref LLP 0151#human-stop-boundary — No finalization or physical-device path.
if __name__ == "__main__":
    raise SystemExit(main())
