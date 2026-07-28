#!/usr/bin/env python3
"""Commit-bound local executor for Ubuntu Exact R4 selection recovery v1.

``preflight`` performs one observation-only SSH call.  ``execute`` creates a
fresh append-only local ledger before its first SSH call, repeats that
observation, creates one fresh remote transaction, transfers exact committed
bytes over SSH stdin, and invokes the one-shot remote launcher exactly once.
There is no resume, retry, cleanup, finalization, package, presenter, or device
operation.
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import signal
import socket
import stat
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, Sequence


PROFILE = "ubuntu-exact-r4-selection-recovery-v1"
PROFILE_ROOT = Path(__file__).resolve().parent
REPOSITORY_ROOT = PROFILE_ROOT.parents[2]
PROFILE_RELATIVE = Path("tools/llp0151") / PROFILE
KNOWN_HOSTS_RELATIVE = Path(
    "tools/exact-native-host/known_hosts.expo-build-1000"
)
KNOWN_HOSTS = REPOSITORY_ROOT / KNOWN_HOSTS_RELATIVE
REMOTE_ENDPOINT = "root@100.65.137.99"
REMOTE_PYTHON = "/usr/bin/python3.12"
REMOTE_INCOMING = Path(
    "/var/lib/expose-llp0151-r4-selection-recovery-v1/incoming"
)
REMOTE_RESTORE_PARENT = Path("/var/lib/expose-llp0151-r4-restore")
# The v1 copied-state probe is consumed/failed historical evidence.  These
# placeholders must be replaced together by a separately reviewed successor
# tuple before any observation or transaction is admitted.
SUCCESSOR_PROBE_ADMITTED = False
SUCCESSOR_PROBE_PROFILE: str | None = None
SUCCESSOR_COPIED_ADMINDIR: str | None = None
SUCCESSOR_PROBE_TERMINAL_SIZE: int | None = None
SUCCESSOR_PROBE_TERMINAL_SHA256: str | None = None

BOOTSTRAP_NAME = "remote_bootstrap.py"
CONTROLLER_NAME = "llp0151-r4-selection-recovery.py"
FIXTURE_NAME = "llp0151-r4-selection-recovery-fixture.py"
LAUNCHER_NAME = "remote_launcher.py"
VALIDATOR_NAME = "terminal_validator.py"
TEST_NAME = "test_profile.py"
README_NAME = "README.md"
EXECUTOR_NAME = "executor.py"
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
PROFILE_NAMES = (
    README_NAME,
    EXECUTOR_NAME,
    BOOTSTRAP_NAME,
    CONTROLLER_NAME,
    FIXTURE_NAME,
    LAUNCHER_NAME,
    VALIDATOR_NAME,
    TEST_NAME,
)

CONTROLLER_SIZE = 223_478
CONTROLLER_SHA256 = (
    "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d"
)
FIXTURE_SIZE = 181_121
FIXTURE_SHA256 = (
    "8adf37a67e3e68f606aabb2ebcae277ccb232ac63e3f25329dd0e67e7310e072"
)
REMOTE_EXECUTABLES = {
    "/usr/bin/apt-mark": (
        55_776,
        "6a31af1ed4932f7cb34e64bc6c9ab67b566db96dd478be0eaf96402666687635",
    ),
    "/usr/bin/dpkg": (
        318_176,
        "567180a568ad6af680314fdcb4d963246985e682b28a9e8fafed8b09abbd50af",
    ),
    "/usr/bin/dpkg-query": (
        137_792,
        "cc2a19017c37132e4ad46c1fbddea6472262d0a62a0b8585c383706c20005ea1",
    ),
    "/usr/bin/python3.12": (
        8_020_928,
        "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118",
    ),
    "/usr/bin/systemctl": (
        1_501_304,
        "7ba82b5ba146759c710e1b80fadaa3fdbc0f9b85c8fb2c8c3196b7b1a0037ef8",
    ),
    "/usr/bin/systemd-run": (
        68_392,
        "49f0bf95eb8a781b93853bf9fc981b4929dd0009f55a3e6db95534c0a2d11716",
    ),
}
REMOTE_QUARANTINE_SERVICE_STATES = {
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
DIRTY_STATUS_SIZE = 1_013_108
DIRTY_STATUS_SHA256 = (
    "2bb399f0c01cfcfe41449b7a5c54a260d5bb0a06d873b5fa2e5680f64c4bd708"
)
ORIGINAL_STATUS_OLD_SIZE = 1_012_790
ORIGINAL_STATUS_OLD_SHA256 = (
    "066f6e8c30fa69753de106c029e329fd025a60f0c3da2fad3d7089ccdd2eea72"
)
EXTENDED_STATES_SIZE = 38_776
EXTENDED_STATES_SHA256 = (
    "4ff822e7c7f280d27cfbbe577a849cab7338701295196396822ca694575d333c"
)
POLICY_SIZE = 19
POLICY_SHA256 = (
    "c2bcd9decf63ff2c0d9f473f38bc3607900530aad80f99139855d56678456230"
)
POLICY_DEVICE = 66_308
POLICY_INODE = 52_172_893
POLICY_SOURCE_DEVICE = 66_308
POLICY_SOURCE_INODE = 83_174_190
PATH_SNAPSHOT_SHA256 = (
    "bce7f2ea013a164eaa979bd52f4103acd5bfeabd45b107bf200699a43bcaf69f"
)
LOCK_PATHS = (
    "/var/lib/dpkg/lock-frontend",
    "/var/lib/dpkg/lock",
    "/var/lib/apt/lists/lock",
    "/var/cache/apt/archives/lock",
)
KNOWN_HOSTS_SIZE = 289
KNOWN_HOSTS_SHA256 = (
    "68f79bb13c75b7321224d02c757c453f472b7305731fdfc870da5ea30eccdcdd"
)
LOCAL_EXECUTABLES = {
    Path("/usr/bin/git"): {
        "gid": 0,
        "mode": 0o755,
        "nlink": 78,
        "sha256": (
            "179301dcb41ea78accc3fa0048a7e6f6710d891945a751a34addd622020c1818"
        ),
        "size": 118_928,
        "uid": 0,
    },
    Path("/usr/bin/ssh"): {
        "gid": 0,
        "mode": 0o755,
        "nlink": 1,
        "sha256": (
            "470f812f6e71ee4ca1b49c79f9c2982c054493e22502d4648bd010feb4b2a9b2"
        ),
        "size": 1_555_472,
        "uid": 0,
    },
}
GIT = Path("/usr/bin/git")
SSH = Path("/usr/bin/ssh")

TRANSACTION_RE = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_PROFILE_FILE = 2 * 1024 * 1024
MAX_COMMAND_OUTPUT = 8 * 1024 * 1024
LOCAL_COMMAND_TIMEOUT = 120
BOOTSTRAP_TIMEOUT = 5 * 60
LAUNCHER_TIMEOUT = 8 * 60 * 60

BASE_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_NO_REPLACE_OBJECTS": "1",
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_PAGER": "cat",
    "GIT_TERMINAL_PROMPT": "0",
    "HOME": "/",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
    "TZ": "UTC",
}

BOOTSTRAP_WRAPPER = (
    "import base64,sys;"
    "__bootstrap_raw__=base64.b64decode(sys.argv.pop(1),validate=True);"
    "exec(compile(__bootstrap_raw__,"
    "'<llp0151-r4-selection-recovery-bootstrap>',"
    "'exec'),globals(),globals())"
)


class ExecutionError(RuntimeError):
    """A local authority, transport, state, or remote result differs."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ExecutionError(message)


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
    """Compare parsed JSON values without Python's bool/int/float coercion."""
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


def list_xattrs_fd(descriptor: int) -> tuple[str, ...]:
    native = getattr(os, "listxattr", None)
    if native is not None:
        return tuple(sorted(native(descriptor)))
    require(sys.platform == "darwin", "xattr census API is unavailable")
    libc = ctypes.CDLL(None, use_errno=True)
    function = libc.flistxattr
    function.argtypes = (
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_int,
    )
    function.restype = ctypes.c_ssize_t
    size = function(descriptor, None, 0, 0)
    if size < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    if size == 0:
        return ()
    buffer = ctypes.create_string_buffer(size)
    observed = function(descriptor, buffer, size, 0)
    if observed < 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    require(observed == size, "xattr census size changed")
    return tuple(
        sorted(
            value.decode("utf-8")
            for value in buffer.raw[:observed].split(b"\0")
            if value
        )
    )


def list_xattrs_path(path: Path) -> tuple[str, ...]:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        return list_xattrs_fd(descriptor)
    finally:
        os.close(descriptor)


def read_regular(
    path: Path,
    *,
    maximum: int,
    expected: Mapping[str, Any] | None = None,
) -> tuple[bytes, os.stat_result]:
    descriptor = os.open(
        path,
        os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
    )
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode)
            and 0 <= before.st_size <= maximum,
            f"{path}: bounded regular-file identity differs",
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
            and list_xattrs_fd(descriptor) == (),
            f"{path}: unstable or attributed file",
        )
    finally:
        os.close(descriptor)
    locator = os.stat(path, follow_symlinks=False)
    require(
        stable_identity(locator) == stable_identity(after),
        f"{path}: locator changed during read",
    )
    if expected is not None:
        require(
            len(raw) == expected["size"]
            and sha256_bytes(raw) == expected["sha256"]
            and after.st_uid == expected["uid"]
            and after.st_gid == expected["gid"]
            and after.st_nlink == expected["nlink"]
            and stat.S_IMODE(after.st_mode) == expected["mode"],
            f"{path}: pinned identity differs",
        )
    return raw, after


def executable_identity(path: Path) -> dict[str, Any]:
    expected = LOCAL_EXECUTABLES[path]
    raw, metadata = read_regular(
        path,
        maximum=expected["size"],
        expected=expected,
    )
    return {
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "nlink": metadata.st_nlink,
        "path": str(path),
        "sha256": sha256_bytes(raw),
        "size": len(raw),
    }


def bounded_command(
    argv: Sequence[str],
    *,
    stdin: bytes = b"",
    timeout: int,
    environment: Mapping[str, str] = BASE_ENVIRONMENT,
) -> dict[str, Any]:
    require(
        argv
        and all(isinstance(item, str) and "\0" not in item for item in argv),
        "command argv differs",
    )
    process = subprocess.Popen(
        tuple(argv),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(environment),
        close_fds=True,
        start_new_session=True,
    )
    assert process.stdin is not None
    assert process.stdout is not None
    assert process.stderr is not None
    selector = selectors.DefaultSelector()
    input_view = memoryview(stdin)
    input_offset = 0
    stdout_buffer = bytearray()
    stderr_buffer = bytearray()
    for stream in (process.stdin, process.stdout, process.stderr):
        os.set_blocking(stream.fileno(), False)
    if input_view:
        selector.register(process.stdin, selectors.EVENT_WRITE, "stdin")
    else:
        process.stdin.close()
    selector.register(process.stdout, selectors.EVENT_READ, "stdout")
    selector.register(process.stderr, selectors.EVENT_READ, "stderr")
    deadline = time.monotonic() + timeout
    try:
        while selector.get_map():
            remaining = deadline - time.monotonic()
            require(remaining > 0, f"command timed out ambiguously: {argv[0]}")
            events = selector.select(min(remaining, 1.0))
            if not events:
                continue
            for key, _ in events:
                stream = key.fileobj
                if key.data == "stdin":
                    try:
                        written = os.write(
                            stream.fileno(),
                            input_view[input_offset : input_offset + 65536],
                        )
                    except BlockingIOError:
                        continue
                    require(written > 0, "command stdin write stopped")
                    input_offset += written
                    if input_offset == len(input_view):
                        selector.unregister(stream)
                        stream.close()
                    continue
                try:
                    block = os.read(stream.fileno(), 65536)
                except BlockingIOError:
                    continue
                if not block:
                    selector.unregister(stream)
                    stream.close()
                    continue
                target = (
                    stdout_buffer if key.data == "stdout" else stderr_buffer
                )
                target.extend(block)
                require(
                    len(target) <= MAX_COMMAND_OUTPUT,
                    "command output exceeds bound",
                )
        remaining = deadline - time.monotonic()
        require(remaining > 0, f"command timed out ambiguously: {argv[0]}")
        returncode = process.wait(timeout=remaining)
    except BaseException:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        raise
    finally:
        selector.close()
        for stream in (process.stdin, process.stdout, process.stderr):
            if not stream.closed:
                stream.close()
    return {
        "argv": tuple(argv),
        "returncode": returncode,
        "stderr": bytes(stderr_buffer),
        "stdout": bytes(stdout_buffer),
    }


def git_command(arguments: Sequence[str]) -> bytes:
    result = bounded_command(
        (
            str(GIT),
            "--no-pager",
            "--no-replace-objects",
            "-C",
            str(REPOSITORY_ROOT),
            *arguments,
        ),
        timeout=LOCAL_COMMAND_TIMEOUT,
    )
    require(
        result["returncode"] == 0 and result["stderr"] == b"",
        f"git read failed: {arguments[0]}",
    )
    return result["stdout"]


def committed_blob(source_commit: str, relative: Path) -> bytes:
    value = relative.as_posix()
    require(
        not relative.is_absolute()
        and ".." not in relative.parts
        and "\n" not in value
        and "\r" not in value,
        "committed path framing differs",
    )
    raw = git_command(("cat-file", "blob", f"{source_commit}:{value}"))
    require(
        0 < len(raw) <= MAX_PROFILE_FILE,
        f"{relative}: committed blob size differs",
    )
    return raw


def source_authority(source_commit: str) -> dict[str, Any]:
    require(
        COMMIT_RE.fullmatch(source_commit) is not None,
        "source commit framing differs",
    )
    git_identity = executable_identity(GIT)
    require(
        git_command(("symbolic-ref", "--quiet", "HEAD"))
        == b"refs/heads/main\n",
        "worktree is not on main",
    )
    head = git_command(("rev-parse", "--verify", "HEAD^{commit}")).strip()
    origin = git_command(
        ("rev-parse", "--verify", "refs/remotes/origin/main^{commit}")
    ).strip()
    require(
        head == origin == source_commit.encode("ascii"),
        "source commit is not both HEAD and local origin/main",
    )
    tree = git_command(
        ("rev-parse", "--verify", f"{source_commit}^{{tree}}")
    ).strip()
    require(COMMIT_RE.fullmatch(tree.decode("ascii")) is not None, "tree differs")

    profile: dict[str, bytes] = {}
    profile_records: list[dict[str, Any]] = []
    for name in PROFILE_NAMES:
        relative = PROFILE_RELATIVE / name
        committed = committed_blob(source_commit, relative)
        working, _ = read_regular(
            REPOSITORY_ROOT / relative,
            maximum=MAX_PROFILE_FILE,
        )
        require(working == committed, f"{relative}: working bytes differ")
        profile[name] = committed
        profile_records.append(
            {
                "name": name,
                "sha256": sha256_bytes(committed),
                "size": len(committed),
            }
        )

    known_committed = committed_blob(source_commit, KNOWN_HOSTS_RELATIVE)
    known_working, _ = read_regular(
        KNOWN_HOSTS,
        maximum=KNOWN_HOSTS_SIZE,
    )
    require(
        known_committed == known_working
        and len(known_committed) == KNOWN_HOSTS_SIZE
        and sha256_bytes(known_committed) == KNOWN_HOSTS_SHA256,
        "committed strict-host-key authority differs",
    )
    require(
        len(profile[CONTROLLER_NAME]) == CONTROLLER_SIZE
        and sha256_bytes(profile[CONTROLLER_NAME]) == CONTROLLER_SHA256
        and len(profile[FIXTURE_NAME]) == FIXTURE_SIZE
        and sha256_bytes(profile[FIXTURE_NAME]) == FIXTURE_SHA256,
        "frozen selection-recovery inputs differ",
    )
    artifact_records = [
        {
            "name": name,
            "sha256": sha256_bytes(profile[name]),
            "size": len(profile[name]),
        }
        for name in ARTIFACT_NAMES
    ]
    manifest = {
        "artifacts": artifact_records,
        "format": "llp0151-r4-selection-recovery-artifacts-v1",
        "profile": PROFILE,
        "source_commit": source_commit,
    }
    manifest_raw = canonical_bytes(manifest)
    return {
        "artifact_manifest": manifest,
        "artifact_manifest_raw": manifest_raw,
        "git": git_identity,
        "known_hosts": {
            "path": str(KNOWN_HOSTS_RELATIVE),
            "sha256": KNOWN_HOSTS_SHA256,
            "size": KNOWN_HOSTS_SIZE,
        },
        "profile": profile,
        "profile_records": profile_records,
        "source_commit": source_commit,
        "source_tree": tree.decode("ascii"),
    }


def validate_agent_socket(path_text: str) -> dict[str, Any]:
    path = Path(path_text)
    require(
        path.is_absolute()
        and "\0" not in path_text
        and "\n" not in path_text
        and "\r" not in path_text
        and "%" not in path_text
        and "$" not in path_text
        and len(os.fsencode(path_text)) <= 512,
        "identity-agent socket path differs",
    )
    resolved = path.resolve(strict=True)
    metadata = os.stat(resolved, follow_symlinks=False)
    locator = os.stat(path, follow_symlinks=False)
    parent = resolved.parent
    parent_metadata = os.stat(parent, follow_symlinks=False)
    require(
        stable_identity(metadata) == stable_identity(locator)
        and stat.S_ISDIR(parent_metadata.st_mode)
        and parent_metadata.st_uid == os.getuid()
        and stat.S_IMODE(parent_metadata.st_mode) == 0o700
        and list_xattrs_path(parent) == (),
        "identity-agent protected parent differs",
    )
    private_socket = stat.S_IMODE(metadata.st_mode) & 0o077 == 0
    launchd_socket = (
        sys.platform == "darwin"
        and re.fullmatch(r"com\.apple\.launchd\.[A-Za-z0-9]+", parent.name)
        is not None
        and resolved.name == "Listeners"
        and stat.S_IMODE(metadata.st_mode) == 0o666
        and metadata.st_gid == 0
    )
    require(
        stat.S_ISSOCK(metadata.st_mode)
        and metadata.st_uid == os.getuid()
        and (private_socket or launchd_socket),
        "identity-agent socket identity differs",
    )
    return {
        "device": metadata.st_dev,
        "gid": metadata.st_gid,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path_sha256": sha256_bytes(os.fsencode(path_text)),
        "resolved_path_sha256": sha256_bytes(os.fsencode(str(resolved))),
        "uid": metadata.st_uid,
    }


def transport_authority(agent_socket: str) -> dict[str, Any]:
    require(
        sys.platform == "darwin"
        and os.getuid() == os.geteuid()
        and socket.gethostname(),
        "local transport runtime differs",
    )
    ssh_identity = executable_identity(SSH)
    known_raw, known_metadata = read_regular(
        KNOWN_HOSTS,
        maximum=KNOWN_HOSTS_SIZE,
    )
    require(
        len(known_raw) == KNOWN_HOSTS_SIZE
        and sha256_bytes(known_raw) == KNOWN_HOSTS_SHA256
        and known_metadata.st_uid == os.getuid()
        and stat.S_IMODE(known_metadata.st_mode) & 0o022 == 0,
        "strict-host-key file identity differs",
    )
    return {
        "agent_socket": validate_agent_socket(agent_socket),
        "endpoint": REMOTE_ENDPOINT,
        "known_hosts": {
            "device": known_metadata.st_dev,
            "inode": known_metadata.st_ino,
            "sha256": KNOWN_HOSTS_SHA256,
            "size": KNOWN_HOSTS_SIZE,
        },
        "ssh": ssh_identity,
    }


def ssh_argv(
    agent_socket: str,
    remote_argv: Sequence[str],
) -> tuple[str, ...]:
    require(
        remote_argv
        and all(
            isinstance(item, str)
            and item
            and "\0" not in item
            and "\n" not in item
            for item in remote_argv
        ),
        "remote argv framing differs",
    )
    remote_command = shlex.join(tuple(remote_argv))
    return (
        str(SSH),
        "-F",
        "/dev/null",
        "-T",
        "-x",
        "-o",
        "BatchMode=yes",
        "-o",
        "CheckHostIP=yes",
        "-o",
        "ClearAllForwardings=yes",
        "-o",
        "Compression=no",
        "-o",
        "ConnectionAttempts=1",
        "-o",
        "ConnectTimeout=20",
        "-o",
        "ControlMaster=no",
        "-o",
        "ControlPath=none",
        "-o",
        "ForwardAgent=no",
        "-o",
        "GlobalKnownHostsFile=/dev/null",
        "-o",
        f"IdentityAgent={agent_socket}",
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "KbdInteractiveAuthentication=no",
        "-o",
        "LogLevel=ERROR",
        "-o",
        "NumberOfPasswordPrompts=0",
        "-o",
        "PasswordAuthentication=no",
        "-o",
        "PermitLocalCommand=no",
        "-o",
        "PreferredAuthentications=publickey",
        "-o",
        "ProxyCommand=none",
        "-o",
        "ProxyJump=none",
        "-o",
        "RequestTTY=no",
        "-o",
        "ServerAliveCountMax=2",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "TCPKeepAlive=no",
        "-o",
        "UpdateHostKeys=no",
        "-o",
        f"UserKnownHostsFile={KNOWN_HOSTS}",
        "-o",
        "VerifyHostKeyDNS=no",
        "--",
        REMOTE_ENDPOINT,
        remote_command,
    )


def bootstrap_command(
    *,
    bootstrap_raw: bytes,
    mode: str,
    transaction_id: str,
    source_commit: str,
    manifest_b64: str,
    name: str | None = None,
) -> tuple[str, ...]:
    require(mode in {"observe", "prepare", "receive"}, "bootstrap mode differs")
    command = [
        REMOTE_PYTHON,
        "-B",
        "-I",
        "-S",
        "-X",
        "dev",
        "-W",
        "error",
        "-c",
        BOOTSTRAP_WRAPPER,
        base64.b64encode(bootstrap_raw).decode("ascii"),
        mode,
        "--transaction-id",
        transaction_id,
        "--source-commit",
        source_commit,
        "--manifest-b64",
        manifest_b64,
    ]
    if name is not None:
        require(mode == "receive" and name in RECEIVED_NAMES, "receipt differs")
        command.extend(("--name", name))
    else:
        require(mode != "receive", "receipt name is absent")
    return tuple(command)


def launcher_command(
    *,
    transaction_id: str,
    source_commit: str,
    manifest_b64: str,
    launcher_sha256: str,
) -> tuple[str, ...]:
    require(
        SHA256_RE.fullmatch(launcher_sha256) is not None,
        "launcher identity framing differs",
    )
    return (
        REMOTE_PYTHON,
        "-B",
        "-I",
        "-S",
        "-X",
        "dev",
        "-W",
        "error",
        str(REMOTE_INCOMING / LAUNCHER_NAME),
        "--transaction-id",
        transaction_id,
        "--source-commit",
        source_commit,
        "--manifest-b64",
        manifest_b64,
        "--expected-launcher-sha256",
        launcher_sha256,
    )


def parse_canonical_json(raw: bytes, label: str) -> dict[str, Any]:
    require(0 < len(raw) <= MAX_COMMAND_OUTPUT, f"{label}: output size differs")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExecutionError(f"{label}: output JSON differs") from exc
    require(
        isinstance(value, dict) and canonical_bytes(value) == raw,
        f"{label}: output is not canonical",
    )
    return value


class LocalLedger:
    """Fresh, append-only, fsync-backed records for one no-retry attempt."""

    def __init__(self, root: Path, initial: Mapping[str, Any]):
        require(root.is_absolute(), "local journal root is not absolute")
        parent = root.parent
        parent_metadata = os.stat(parent, follow_symlinks=False)
        require(
            stat.S_ISDIR(parent_metadata.st_mode)
            and parent_metadata.st_uid == os.getuid()
            and stat.S_IMODE(parent_metadata.st_mode) & 0o022 == 0
            and not os.path.lexists(root),
            "fresh local journal parent/root differs",
        )
        os.mkdir(root, 0o700)
        os.chmod(root, 0o700)
        self.root = root
        self.sequence = -1
        self.state = "ABSENT"
        self.transaction_id = str(initial["transaction_id"])
        self.append("CREATED", initial)
        self._fsync(parent)

    @staticmethod
    def _fsync(path: Path) -> None:
        descriptor = os.open(
            path,
            os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
        )
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def append(self, state: str, record: Mapping[str, Any]) -> Path:
        require(
            re.fullmatch(r"[A-Z0-9_]+", state) is not None,
            "local journal state framing differs",
        )
        sequence = self.sequence + 1
        value = {
            "format": "llp0151-r4-selection-recovery-local-record-v1",
            "previous_state": self.state,
            "profile": PROFILE,
            "record": record,
            "sequence": sequence,
            "state": state,
            "transaction_id": self.transaction_id,
        }
        raw = canonical_bytes(value)
        path = self.root / f"{sequence:04d}-{state}.json"
        descriptor = os.open(
            path,
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | os.O_CLOEXEC
            | os.O_NOFOLLOW,
            0o600,
        )
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                require(written > 0, "local journal write stopped")
                offset += written
            os.fchmod(descriptor, 0o600)
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        self._fsync(self.root)
        self.sequence = sequence
        self.state = state
        return path

    def fail(self, phase: str, exc: BaseException) -> None:
        if self.state != "FAILED_NO_RETRY":
            self.append(
                "FAILED_NO_RETRY",
                {
                    "error_class": type(exc).__name__,
                    "error_sha256": sha256_bytes(
                        str(exc).encode("utf-8", errors="replace")
                    ),
                    "phase": phase,
                    "status": "FAIL_NO_RETRY",
                },
            )


Runner = Callable[..., dict[str, Any]]


def invoke_remote(
    *,
    runner: Runner,
    agent_socket: str,
    remote_argv: Sequence[str],
    stdin: bytes,
    timeout: int,
    expected_agent_identity: Mapping[str, Any],
) -> dict[str, Any]:
    before = validate_agent_socket(agent_socket)
    require(
        before == expected_agent_identity,
        "identity-agent socket changed before SSH",
    )
    try:
        return runner(
            ssh_argv(agent_socket, remote_argv),
            stdin=stdin,
            timeout=timeout,
        )
    finally:
        after = validate_agent_socket(agent_socket)
        require(
            after == before == expected_agent_identity,
            "identity-agent socket changed across SSH",
        )


def command_evidence(
    remote_argv: Sequence[str],
    stdin: bytes,
    result: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    value: dict[str, Any] = {
        "remote_argv_sha256": sha256_bytes(
            canonical_bytes(list(remote_argv))
        ),
        "stdin_sha256": sha256_bytes(stdin),
        "stdin_size": len(stdin),
    }
    if result is not None:
        value.update(
            {
                "returncode": result["returncode"],
                "stderr_sha256": sha256_bytes(result["stderr"]),
                "stderr_size": len(result["stderr"]),
                "stdout_sha256": sha256_bytes(result["stdout"]),
                "stdout_size": len(result["stdout"]),
            }
        )
    return value


def checked_remote(
    *,
    runner: Runner,
    agent_socket: str,
    remote_argv: Sequence[str],
    stdin: bytes,
    timeout: int,
    phase: str,
    ledger: LocalLedger | None,
    expected_agent_identity: Mapping[str, Any],
) -> dict[str, Any]:
    if ledger is not None:
        ledger.append(
            f"{phase}_ARMED",
            {
                **command_evidence(remote_argv, stdin),
                "status": "DURABLE_BEFORE_ATTEMPT",
            },
        )
    try:
        result = invoke_remote(
            runner=runner,
            agent_socket=agent_socket,
            remote_argv=remote_argv,
            stdin=stdin,
            timeout=timeout,
            expected_agent_identity=expected_agent_identity,
        )
        require(
            result["returncode"] == 0 and result["stderr"] == b"",
            f"{phase}: SSH or remote command failed",
        )
        value = parse_canonical_json(result["stdout"], phase)
    except BaseException as exc:
        if ledger is not None:
            ledger.fail(phase, exc)
        raise
    if ledger is not None:
        ledger.append(
            f"{phase}_PASS",
            {
                **command_evidence(remote_argv, stdin, result),
                "result_sha256": sha256_bytes(result["stdout"]),
                "status": "PASS",
            },
        )
    return value


# @ref LLP 0151#routine-successor-transaction-binding — Completion authority
# is an exact, ordered semantic join from observation through the cumulative
# transfer and hashed terminal record, never a status-only remote assertion.
def validate_observation(
    value: Mapping[str, Any],
    *,
    transaction_id: str,
    copied_admindir: str,
    successor_profile: str,
    successor_terminal_size: int,
    successor_terminal_sha256: str,
) -> None:
    expected_keys = {
        "copied_admindir",
        "dirty_status",
        "dirty_status_old",
        "executables",
        "extended_states",
        "format",
        "hostname",
        "mount",
        "policy",
        "profile",
        "resources",
        "service_states",
        "status",
        "successor_probe_profile",
        "successor_probe_terminal_sha256",
        "successor_probe_terminal_size",
        "transaction_id",
    }
    require(
        isinstance(value, dict)
        and set(value) == expected_keys
        and value.get("format")
        == "llp0151-r4-selection-recovery-observation-v1"
        and value.get("profile") == PROFILE
        and value.get("status") == "PASS"
        and value.get("transaction_id") == transaction_id
        and value.get("hostname") == "expose-builder-pixel"
        and value.get("copied_admindir") == copied_admindir
        and value.get("successor_probe_profile") == successor_profile
        and type(value.get("successor_probe_terminal_size")) is int
        and value.get("successor_probe_terminal_size")
        == successor_terminal_size
        and value.get("successor_probe_terminal_sha256")
        == successor_terminal_sha256,
        "observation framing or successor join differs",
    )

    def exact_file(
        record: Any,
        *,
        path: str,
        size: int,
        sha256: str,
        mode: int,
    ) -> bool:
        return (
            isinstance(record, dict)
            and set(record)
            == {"device", "inode", "mode", "path", "sha256", "size"}
            and type(record["device"]) is int
            and record["device"] > 0
            and type(record["inode"]) is int
            and record["inode"] > 0
            and type(record["mode"]) is int
            and record["mode"] == mode
            and record["path"] == path
            and type(record["size"]) is int
            and record["size"] == size
            and record["sha256"] == sha256
        )

    require(
        exact_file(
            value["dirty_status"],
            path="/var/lib/dpkg/status",
            size=DIRTY_STATUS_SIZE,
            sha256=DIRTY_STATUS_SHA256,
            mode=0o644,
        )
        and exact_file(
            value["dirty_status_old"],
            path="/var/lib/dpkg/status-old",
            size=ORIGINAL_STATUS_OLD_SIZE,
            sha256=ORIGINAL_STATUS_OLD_SHA256,
            mode=0o644,
        )
        and exact_file(
            value["extended_states"],
            path="/var/lib/apt/extended_states",
            size=EXTENDED_STATES_SIZE,
            sha256=EXTENDED_STATES_SHA256,
            mode=0o644,
        )
        and exact_file(
            value["policy"],
            path="/usr/sbin/policy-rc.d",
            size=POLICY_SIZE,
            sha256=POLICY_SHA256,
            mode=0o755,
        )
        and value["policy"]["device"] == POLICY_DEVICE
        and value["policy"]["inode"] == POLICY_INODE,
        "observation file identity differs",
    )
    executables = value["executables"]
    require(
        isinstance(executables, dict)
        and set(executables) == set(REMOTE_EXECUTABLES),
        "observation executable set differs",
    )
    for path, (size, sha256) in REMOTE_EXECUTABLES.items():
        record = executables[path]
        require(
            isinstance(record, dict)
            and set(record) == {"device", "inode", "path", "sha256", "size"}
            and type(record["device"]) is int
            and record["device"] > 0
            and type(record["inode"]) is int
            and record["inode"] > 0
            and record["path"] == path
            and type(record["size"]) is int
            and record["size"] == size
            and record["sha256"] == sha256,
            f"observation executable identity differs: {path}",
        )
    require(
        value["mount"]
        == {
            "device": "259:4",
            "filesystem": "ext4",
            "source": "/dev/nvme0n1p4",
        }
        and value["service_states"] == REMOTE_QUARANTINE_SERVICE_STATES,
        "observation mount or service authority differs",
    )
    resources = value["resources"]
    require(
        isinstance(resources, dict)
        and set(resources)
        == {"available_disk", "available_memory", "load_one"}
        and type(resources["available_disk"]) is int
        and resources["available_disk"] >= 4 * 1024**3
        and type(resources["available_memory"]) is int
        and resources["available_memory"] >= 1024**3
        and type(resources["load_one"]) is float
        and 0 <= resources["load_one"] < 64,
        "observation resource evidence differs",
    )


def validate_prepared_receipt(
    value: Mapping[str, Any],
    *,
    transaction_id: str,
    source_commit: str,
    manifest_sha256: str,
    successor: Mapping[str, Any],
) -> None:
    require(
        isinstance(value, dict)
        and set(value)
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
        and value["artifact_manifest_sha256"] == manifest_sha256
        and value["format"]
        == "llp0151-r4-selection-recovery-remote-journal-v1"
        and value["profile"] == PROFILE
        and value["received"] == []
        and type(value["sequence"]) is int
        and value["sequence"] == 0
        and value["source_commit"] == source_commit
        and value["state"] == "PREPARED"
        and value["transaction_id"] == transaction_id
        and isinstance(value["observation"], dict),
        "remote preparation receipt differs",
    )
    validate_observation(
        value["observation"],
        transaction_id=transaction_id,
        copied_admindir=successor["copied_admindir"],
        successor_profile=successor["profile"],
        successor_terminal_size=successor["terminal_size"],
        successor_terminal_sha256=successor["terminal_sha256"],
    )


def validate_received_receipt(
    value: Mapping[str, Any],
    *,
    index: int,
    name: str,
    source_commit: str,
    transaction_id: str,
    manifest_sha256: str,
    artifacts: Mapping[str, Mapping[str, Any]],
    prepared_observation: Mapping[str, Any],
    previous: Sequence[Mapping[str, Any]],
    successor: Mapping[str, Any],
) -> list[dict[str, Any]]:
    require(
        isinstance(value, dict)
        and set(value)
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
        and value["artifact_manifest_sha256"] == manifest_sha256
        and value["format"]
        == "llp0151-r4-selection-recovery-remote-journal-v1"
        and isinstance(value["observation"], dict)
        and value["profile"] == PROFILE
        and type(value["sequence"]) is int
        and value["sequence"] == index
        and value["source_commit"] == source_commit
        and value["state"]
        == ("TRANSFERRED" if index == len(RECEIVED_NAMES) else "RECEIVING")
        and value["transaction_id"] == transaction_id
        and isinstance(value["received"], list)
        and len(value["received"]) == index
        and 1 <= index <= len(RECEIVED_NAMES)
        and name == RECEIVED_NAMES[index - 1],
        f"{name}: cumulative receipt framing differs",
    )
    # @ref LLP 0151#ubuntu-r4-presenter-superset-successor — Every carried
    # observation and predecessor is hostile input again.  Canonical equality
    # prevents Python's 493 == 493.0 and 1 == True coercions from laundering a
    # reserialized receipt through a later cumulative boundary.
    validate_observation(
        value["observation"],
        transaction_id=transaction_id,
        copied_admindir=successor["copied_admindir"],
        successor_profile=successor["profile"],
        successor_terminal_size=successor["terminal_size"],
        successor_terminal_sha256=successor["terminal_sha256"],
    )
    require(
        exact_json_equal(value["observation"], prepared_observation)
        and exact_json_equal(value["received"][:-1], list(previous)),
        f"{name}: carried receipt authority differs",
    )
    for position, record in enumerate(value["received"]):
        admitted_name = RECEIVED_NAMES[position]
        artifact = artifacts[admitted_name]
        require(
            isinstance(record, dict)
            and set(record)
            == {"device", "inode", "mode", "path", "sha256", "size"}
            and type(record["device"]) is int
            and record["device"] > 0
            and type(record["inode"]) is int
            and record["inode"] > 0
            and type(record["mode"]) is int
            and record["mode"] == 0o700
            and record["path"]
            == str(REMOTE_INCOMING / admitted_name)
            and record["sha256"] == artifact["sha256"]
            and type(record["size"]) is int
            and record["size"] == artifact["size"],
            f"{admitted_name}: received artifact identity differs",
        )
    return [
        json.loads(json.dumps(record))
        for record in value["received"]
    ]


def expected_repair_root(transaction_id: str) -> str:
    stamp = transaction_id.split("-", 1)[0]
    nonce = hashlib.sha256(
        f"{transaction_id}:repair".encode("ascii")
    ).hexdigest()[:16]
    return f"/var/lib/expose-llp0151-r4-restore/{stamp}-{nonce}-repair"


def expected_phase_root(
    transaction_id: str,
    phase: str,
    mode: str,
) -> str:
    stamp = transaction_id.split("-", 1)[0]
    nonce = hashlib.sha256(
        f"{transaction_id}:{phase}".encode("ascii")
    ).hexdigest()[:16]
    return str(REMOTE_RESTORE_PARENT / f"{stamp}-{nonce}-{mode}")


def is_sha256(value: Any) -> bool:
    return (
        isinstance(value, str)
        and SHA256_RE.fullmatch(value) is not None
    )


def validate_terminal_evidence(
    terminal: Mapping[str, Any],
    *,
    transaction_id: str,
    repair_root: str,
) -> None:
    require(
        isinstance(terminal, dict)
        and set(terminal)
        == {
            "controller_sha256",
            "live",
            "postflight",
            "profile",
            "repair",
            "repair_manifest",
            "status",
        }
        and terminal["controller_sha256"] == CONTROLLER_SHA256
        and terminal["profile"] == PROFILE
        and terminal["status"] == "PASS",
        "terminal evidence framing differs",
    )
    repair = terminal["repair"]
    repair_manifest = terminal["repair_manifest"]
    postflight = terminal["postflight"]
    live = terminal["live"]
    require(
        isinstance(repair, dict)
        and set(repair)
        == {
            "admin_after_sha256",
            "completion_sha256",
            "lock_authority",
            "manifest_sha256",
            "root",
        }
        and repair["root"] == repair_root
        and is_sha256(repair["admin_after_sha256"])
        and is_sha256(repair["completion_sha256"])
        and is_sha256(repair["manifest_sha256"])
        and isinstance(repair["lock_authority"], list)
        and len(repair["lock_authority"]) == len(LOCK_PATHS),
        "terminal repair evidence differs",
    )
    for expected_path, record in zip(
        LOCK_PATHS,
        repair["lock_authority"],
    ):
        require(
            isinstance(record, dict)
            and set(record)
            == {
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
            and type(record["device"]) is int
            and record["device"] > 0
            and type(record["inode"]) is int
            and record["inode"] > 0
            and type(record["gid"]) is int
            and record["gid"] == 0
            and type(record["mode"]) is int
            and record["mode"] == 0o640
            and type(record["nlink"]) is int
            and record["nlink"] == 1
            and record["path"] == expected_path
            and type(record["rdev"]) is int
            and type(record["size"]) is int
            and record["size"] == 0
            and type(record["uid"]) is int
            and record["uid"] == 0
            and record["xattrs"] == [],
            f"terminal lock authority differs: {expected_path}",
        )
    require(
        isinstance(repair_manifest, dict)
        and set(repair_manifest) == {"file_count", "manifest_sha256", "root"}
        and type(repair_manifest["file_count"]) is int
        and repair_manifest["file_count"] > 1
        and repair_manifest["manifest_sha256"] == repair["manifest_sha256"]
        and repair_manifest["root"] == repair_root,
        "terminal repair manifest differs",
    )
    require(
        isinstance(postflight, dict)
        and set(postflight)
        == {
            "completion_sha256",
            "file_count",
            "gate_sha256",
            "manifest_sha256",
            "root",
            "state",
            "status",
        }
        and type(postflight["file_count"]) is int
        and postflight["file_count"] > 1
        and is_sha256(postflight["completion_sha256"])
        and is_sha256(postflight["gate_sha256"])
        and is_sha256(postflight["manifest_sha256"])
        and postflight["root"]
        == expected_phase_root(
            transaction_id,
            "postrepair-preflight",
            "preflight",
        )
        and postflight["state"] == "repaired"
        and postflight["status"] == "PASS",
        "terminal postrepair evidence differs",
    )
    require(
        isinstance(live, dict)
        and set(live)
        == {
            "admin_sha256",
            "failure_provenance",
            "path_snapshot_sha256",
            "policy",
            "service_states",
            "state",
            "status",
        }
        and live["admin_sha256"] == repair["admin_after_sha256"]
        and live["path_snapshot_sha256"] == PATH_SNAPSHOT_SHA256
        and live["service_states"] == REMOTE_QUARANTINE_SERVICE_STATES
        and live["state"] == "repaired"
        and live["status"] == "PASS",
        "terminal live evidence differs",
    )
    provenance = live["failure_provenance"]
    require(
        isinstance(provenance, dict)
        and set(provenance)
        == {
            "armed_sha256",
            "controller_sha256",
            "intent_sha256",
            "primary_failure_sha256",
            "result_sha256",
        }
        and all(
            isinstance(value, str)
            and SHA256_RE.fullmatch(value) is not None
            for value in provenance.values()
        ),
        "terminal failure provenance differs",
    )
    policy = live["policy"]
    require(
        isinstance(policy, dict)
        and set(policy) == {"source", "target"},
        "terminal policy framing differs",
    )
    policy_expectations = (
        (
            "source",
            str(REMOTE_RESTORE_PARENT / "policy-rc.d"),
            POLICY_SOURCE_DEVICE,
            POLICY_SOURCE_INODE,
        ),
        (
            "target",
            "/usr/sbin/policy-rc.d",
            POLICY_DEVICE,
            POLICY_INODE,
        ),
    )
    for label, path, device, inode in policy_expectations:
        record = policy[label]
        require(
            isinstance(record, dict)
            and set(record)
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
            and type(record["device"]) is int
            and record["device"] == device
            and type(record["gid"]) is int
            and record["gid"] == 0
            and type(record["inode"]) is int
            and record["inode"] == inode
            and type(record["mode"]) is int
            and record["mode"] == 0o755
            and type(record["mtime_ns"]) is int
            and record["mtime_ns"] > 0
            and type(record["nlink"]) is int
            and record["nlink"] == 1
            and record["path"] == path
            and record["sha256"] == POLICY_SHA256
            and type(record["size"]) is int
            and record["size"] == POLICY_SIZE
            and type(record["uid"]) is int
            and record["uid"] == 0
            and record["xattrs"] == [],
            f"terminal {label} policy identity differs",
        )


def validate_terminal_receipt(
    value: Mapping[str, Any],
    *,
    transaction_id: str,
    source_commit: str,
    received: Sequence[Mapping[str, Any]],
    artifacts: Mapping[str, Mapping[str, Any]],
) -> None:
    require(
        isinstance(value, dict)
        and set(value)
        == {
            "journal_sequence",
            "profile",
            "repair_evidence_root",
            "source_commit",
            "status",
            "terminal",
            "terminal_sha256",
            "transaction_id",
            "transfer",
        }
        and type(value["journal_sequence"]) is int
        and value["journal_sequence"] == 14
        and value["profile"] == PROFILE
        and value["repair_evidence_root"]
        == expected_repair_root(transaction_id)
        and value["source_commit"] == source_commit
        and value["status"] == "PASS"
        and isinstance(value["terminal"], dict)
        and isinstance(value["terminal_sha256"], str)
        and SHA256_RE.fullmatch(value["terminal_sha256"]) is not None
        and value["terminal_sha256"]
        == sha256_bytes(canonical_bytes(value["terminal"]))
        and value["transaction_id"] == transaction_id
        and isinstance(value["transfer"], dict)
        and set(value["transfer"]) == set(RECEIVED_NAMES)
        and len(received) == len(RECEIVED_NAMES),
        "terminal launcher receipt differs",
    )
    validate_terminal_evidence(
        value["terminal"],
        transaction_id=transaction_id,
        repair_root=value["repair_evidence_root"],
    )
    by_name = {
        Path(record["path"]).name: record
        for record in received
    }
    require(
        set(by_name) == set(RECEIVED_NAMES),
        "terminal cumulative transfer names differ",
    )
    for name in RECEIVED_NAMES:
        record = value["transfer"][name]
        admitted = by_name[name]
        artifact = artifacts[name]
        require(
            isinstance(admitted, dict)
            and set(admitted)
            == {"device", "inode", "mode", "path", "sha256", "size"}
            and type(admitted["device"]) is int
            and admitted["device"] > 0
            and type(admitted["inode"]) is int
            and admitted["inode"] > 0
            and type(admitted["mode"]) is int
            and admitted["mode"] == 0o700
            and admitted["path"] == str(REMOTE_INCOMING / name)
            and admitted["sha256"] == artifact["sha256"]
            and type(admitted["size"]) is int
            and admitted["size"] == artifact["size"]
            and isinstance(record, dict)
            and set(record) == {"device", "inode", "sha256", "size"}
            and type(record["device"]) is int
            and type(record["inode"]) is int
            and type(record["size"]) is int
            and exact_json_equal(
                record,
                {
                    "device": admitted["device"],
                    "inode": admitted["inode"],
                    "sha256": admitted["sha256"],
                    "size": admitted["size"],
                },
            ),
            f"terminal transfer join differs: {name}",
        )


def make_context(
    *,
    source_commit: str,
    transaction_id: str,
    agent_socket: str,
) -> dict[str, Any]:
    require(
        TRANSACTION_RE.fullmatch(transaction_id) is not None,
        "transaction identifier framing differs",
    )
    # @ref LLP 0151#routine-successor-transaction-binding — A consumed failed
    # probe supplies no successor slot or copied-state authority.
    require(
        SUCCESSOR_PROBE_ADMITTED
        and isinstance(SUCCESSOR_PROBE_PROFILE, str)
        and isinstance(SUCCESSOR_COPIED_ADMINDIR, str)
        and type(SUCCESSOR_PROBE_TERMINAL_SIZE) is int
        and SUCCESSOR_PROBE_TERMINAL_SIZE > 0
        and isinstance(SUCCESSOR_PROBE_TERMINAL_SHA256, str)
        and SHA256_RE.fullmatch(SUCCESSOR_PROBE_TERMINAL_SHA256) is not None,
        "reviewed successor copied-admindir probe is not pinned",
    )
    source = source_authority(source_commit)
    transport = transport_authority(agent_socket)
    manifest_raw = source["artifact_manifest_raw"]
    return {
        "agent_socket": agent_socket,
        "manifest_b64": base64.b64encode(manifest_raw).decode("ascii"),
        "source": source,
        "successor": {
            "copied_admindir": SUCCESSOR_COPIED_ADMINDIR,
            "profile": SUCCESSOR_PROBE_PROFILE,
            "terminal_sha256": SUCCESSOR_PROBE_TERMINAL_SHA256,
            "terminal_size": SUCCESSOR_PROBE_TERMINAL_SIZE,
        },
        "transaction_id": transaction_id,
        "transport": transport,
    }


def preflight(
    *,
    source_commit: str,
    transaction_id: str,
    agent_socket: str,
    runner: Runner = bounded_command,
) -> dict[str, Any]:
    context = make_context(
        source_commit=source_commit,
        transaction_id=transaction_id,
        agent_socket=agent_socket,
    )
    source = context["source"]
    command = bootstrap_command(
        bootstrap_raw=source["profile"][BOOTSTRAP_NAME],
        mode="observe",
        transaction_id=transaction_id,
        source_commit=source_commit,
        manifest_b64=context["manifest_b64"],
    )
    result = checked_remote(
        runner=runner,
        agent_socket=agent_socket,
        remote_argv=command,
        stdin=b"",
        timeout=BOOTSTRAP_TIMEOUT,
        phase="OBSERVE",
        ledger=None,
        expected_agent_identity=context["transport"]["agent_socket"],
    )
    validate_observation(
        result,
        transaction_id=transaction_id,
        copied_admindir=context["successor"]["copied_admindir"],
        successor_profile=context["successor"]["profile"],
        successor_terminal_size=context["successor"]["terminal_size"],
        successor_terminal_sha256=context["successor"]["terminal_sha256"],
    )
    return {
        "artifact_manifest_sha256": sha256_bytes(
            source["artifact_manifest_raw"]
        ),
        "claim": "observation-only; no transaction created",
        "profile": PROFILE,
        "source_commit": source_commit,
        "status": "PASS",
        "transaction_id": transaction_id,
        "transport": context["transport"],
    }


def execute(
    *,
    source_commit: str,
    transaction_id: str,
    agent_socket: str,
    journal_root: Path,
    runner: Runner = bounded_command,
) -> dict[str, Any]:
    context = make_context(
        source_commit=source_commit,
        transaction_id=transaction_id,
        agent_socket=agent_socket,
    )
    source = context["source"]
    manifest_raw = source["artifact_manifest_raw"]
    manifest_b64 = context["manifest_b64"]
    ledger = LocalLedger(
        journal_root,
        {
            "artifact_manifest_sha256": sha256_bytes(manifest_raw),
            "claim": (
                "one selection repair only; quarantine retained; "
                "no V5, presenter, pixel, or device credit"
            ),
            "profile": PROFILE,
            "source_commit": source_commit,
            "source_tree": source["source_tree"],
            "status": "NO_RETRY_TRANSACTION_CREATED",
            "transaction_id": transaction_id,
            "transport": context["transport"],
        },
    )
    try:
        observe_command = bootstrap_command(
            bootstrap_raw=source["profile"][BOOTSTRAP_NAME],
            mode="observe",
            transaction_id=transaction_id,
            source_commit=source_commit,
            manifest_b64=manifest_b64,
        )
        observation = checked_remote(
            runner=runner,
            agent_socket=agent_socket,
            remote_argv=observe_command,
            stdin=b"",
            timeout=BOOTSTRAP_TIMEOUT,
            phase="OBSERVE",
            ledger=ledger,
            expected_agent_identity=context["transport"]["agent_socket"],
        )
        validate_observation(
            observation,
            transaction_id=transaction_id,
            copied_admindir=context["successor"]["copied_admindir"],
            successor_profile=context["successor"]["profile"],
            successor_terminal_size=context["successor"]["terminal_size"],
            successor_terminal_sha256=context["successor"]["terminal_sha256"],
        )

        prepare_command = bootstrap_command(
            bootstrap_raw=source["profile"][BOOTSTRAP_NAME],
            mode="prepare",
            transaction_id=transaction_id,
            source_commit=source_commit,
            manifest_b64=manifest_b64,
        )
        prepared = checked_remote(
            runner=runner,
            agent_socket=agent_socket,
            remote_argv=prepare_command,
            stdin=b"",
            timeout=BOOTSTRAP_TIMEOUT,
            phase="PREPARE",
            ledger=ledger,
            expected_agent_identity=context["transport"]["agent_socket"],
        )
        manifest_sha256 = sha256_bytes(manifest_raw)
        validate_prepared_receipt(
            prepared,
            transaction_id=transaction_id,
            source_commit=source_commit,
            manifest_sha256=manifest_sha256,
            successor=context["successor"],
        )

        cumulative_received: list[dict[str, Any]] = []
        artifact_records = {
            record["name"]: record
            for record in source["artifact_manifest"]["artifacts"]
        }
        for index, name in enumerate(RECEIVED_NAMES, start=1):
            command = bootstrap_command(
                bootstrap_raw=source["profile"][BOOTSTRAP_NAME],
                mode="receive",
                transaction_id=transaction_id,
                source_commit=source_commit,
                manifest_b64=manifest_b64,
                name=name,
            )
            received = checked_remote(
                runner=runner,
                agent_socket=agent_socket,
                remote_argv=command,
                stdin=source["profile"][name],
                timeout=BOOTSTRAP_TIMEOUT,
                phase=f"RECEIVE_{index}",
                ledger=ledger,
                expected_agent_identity=context["transport"]["agent_socket"],
            )
            cumulative_received = validate_received_receipt(
                received,
                index=index,
                name=name,
                source_commit=source_commit,
                transaction_id=transaction_id,
                manifest_sha256=manifest_sha256,
                artifacts=artifact_records,
                prepared_observation=prepared["observation"],
                previous=cumulative_received,
                successor=context["successor"],
            )

        launcher_sha256 = sha256_bytes(source["profile"][LAUNCHER_NAME])
        launch_command = launcher_command(
            transaction_id=transaction_id,
            source_commit=source_commit,
            manifest_b64=manifest_b64,
            launcher_sha256=launcher_sha256,
        )
        terminal = checked_remote(
            runner=runner,
            agent_socket=agent_socket,
            remote_argv=launch_command,
            stdin=b"",
            timeout=LAUNCHER_TIMEOUT,
            phase="LAUNCH",
            ledger=ledger,
            expected_agent_identity=context["transport"]["agent_socket"],
        )
        validate_terminal_receipt(
            terminal,
            transaction_id=transaction_id,
            source_commit=source_commit,
            received=cumulative_received,
            artifacts=artifact_records,
        )
        ledger.append(
            "COMPLETE",
            {
                "claim": (
                    "selection state repaired; quarantine retained; "
                    "no finalization, presenter, V5, pixel, or device credit"
                ),
                "remote_terminal_sha256": sha256_bytes(
                    canonical_bytes(terminal)
                ),
                "status": "PASS",
            },
        )
    except BaseException as exc:
        ledger.fail("EXECUTE", exc)
        raise
    return {
        "artifact_manifest_sha256": sha256_bytes(manifest_raw),
        "journal_root": str(journal_root),
        "profile": PROFILE,
        "source_commit": source_commit,
        "status": "PASS",
        "transaction_id": transaction_id,
    }


def describe() -> dict[str, Any]:
    return {
        "claim": (
            "one inverse dpkg selection write with quarantine retained; "
            "not finalization, V5 restoration, presenter, pixels, or device"
        ),
        "exclusions": [
            "apt-or-package-transaction",
            "device",
            "finalize",
            "phone",
            "policy-unlink",
            "presenter",
            "service-restoration",
        ],
        "format": "llp0151-r4-selection-recovery-profile-v1",
        "frozen_inputs": [
            {
                "name": CONTROLLER_NAME,
                "sha256": CONTROLLER_SHA256,
                "size": CONTROLLER_SIZE,
            },
            {
                "name": FIXTURE_NAME,
                "sha256": FIXTURE_SHA256,
                "size": FIXTURE_SIZE,
            },
        ],
        "known_hosts": {
            "sha256": KNOWN_HOSTS_SHA256,
            "size": KNOWN_HOSTS_SIZE,
        },
        "profile": PROFILE,
        "remote_endpoint": REMOTE_ENDPOINT,
        "status": "BLOCKED_ON_SUCCESSOR_COPIED_ADMINDIR_PROBE_REVIEW",
    }


def parser() -> argparse.ArgumentParser:
    output = argparse.ArgumentParser(description=__doc__)
    subparsers = output.add_subparsers(dest="mode", required=True)
    subparsers.add_parser("describe")
    for mode in ("preflight", "execute"):
        child = subparsers.add_parser(mode)
        child.add_argument("--source-commit", required=True)
        child.add_argument("--transaction-id", required=True)
        child.add_argument("--identity-agent-socket", required=True)
        if mode == "execute":
            child.add_argument("--journal-root", required=True, type=Path)
    return output


def main(argv: Sequence[str] | None = None) -> int:
    options = parser().parse_args(argv)
    if options.mode == "describe":
        result = describe()
    elif options.mode == "preflight":
        result = preflight(
            source_commit=options.source_commit,
            transaction_id=options.transaction_id,
            agent_socket=options.identity_agent_socket,
        )
    else:
        result = execute(
            source_commit=options.source_commit,
            transaction_id=options.transaction_id,
            agent_socket=options.identity_agent_socket,
            journal_root=options.journal_root,
        )
    print(canonical_bytes(result).decode("utf-8"), end="")
    return 0


# @ref LLP 0151#routine-successor-transaction-binding — Only committed main
# bytes cross the strict-host-key channel into fresh, no-retry ledgers.
# @ref LLP 0151#semantic-approval-not-hash-approval — Digests are enforced as
# machine provenance and never presented as an owner approval challenge.
# @ref LLP 0151#human-stop-boundary — This profile has no finalization,
# presenter, public deployment, or physical-device operation.
if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ExecutionError, OSError) as exc:
        raise SystemExit(f"selection-recovery executor rejected: {exc}")
