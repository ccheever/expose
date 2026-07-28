#!/usr/bin/python3.12 -BIS
"""Inline remote bootstrap for the LLP 0151 R4 selection-recovery profile.

The local executor evaluates these exact committed bytes with isolated
``/usr/bin/python3.12 -c``.  Observation is read-only.  Preparation creates
one fixed fresh root and a durable journal.  Receipt writes one bounded,
hash-attested artifact through O_EXCL and advances the journal exactly once.
There is no cleanup or retry operation.
"""

from __future__ import annotations

import argparse
import base64
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import socket
import stat
import sys
import time
from typing import Any, Mapping, Sequence


PROFILE = "ubuntu-exact-r4-selection-recovery-v1"
REMOTE_HOSTNAME = "expose-builder-pixel"
REMOTE_ROOT = Path("/var/lib/expose-llp0151-r4-selection-recovery-v1")
SOURCE_ROOT = Path(
    "/var/lib/expose-llp0151-r4-selection-recovery-source-v1"
)
INCOMING_ROOT = REMOTE_ROOT / "incoming"
JOURNAL_PATH = REMOTE_ROOT / "journal.v1.json"
RESTORE_PARENT = Path("/var/lib/expose-llp0151-r4-restore")
FAILURE_ROOT = (
    RESTORE_PARENT / "20260728T042418Z-c1eaa35d16d0688e-execute"
)
DEINSTALL_PATH = FAILURE_ROOT / "dpkg-call-03.stdin.bin"
POLICY_TARGET = Path("/usr/sbin/policy-rc.d")
LIVE_CONTROLLER = RESTORE_PARENT / (
    "llp0151-r4-selection-recovery-"
    "6963ec6d52fea023035aeb5233a110bd09cbff3ebaf62cd3a04211a208d79f1d.py"
)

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
DEINSTALL_SIZE = 4_576
DEINSTALL_SHA256 = (
    "25dfc33c9981d32c43c398f732ec17848e803ddc6d9b4ef066ccf7cce147333a"
)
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
# The failed v1 copied-state probe is not an admitted predecessor.  A reviewed
# successor tuple must replace these placeholders before this file may run.
SUCCESSOR_PROBE_ADMITTED = False
SUCCESSOR_PROBE_PROFILE: str | None = None
SUCCESSOR_COPIED_ADMINDIR: Path | None = None
SUCCESSOR_PROBE_TERMINAL_SIZE: int | None = None
SUCCESSOR_PROBE_TERMINAL_SHA256: str | None = None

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

PINNED_EXECUTABLES = {
    "/usr/bin/python3.12": (
        8_020_928,
        "1643dacd9feaedc58f3cc581e4d22577dfe25c09b10282936186ccf0f2e61118",
    ),
    "/usr/bin/dpkg": (
        318_176,
        "567180a568ad6af680314fdcb4d963246985e682b28a9e8fafed8b09abbd50af",
    ),
    "/usr/bin/dpkg-query": (
        137_792,
        "cc2a19017c37132e4ad46c1fbddea6472262d0a62a0b8585c383706c20005ea1",
    ),
    "/usr/bin/apt-mark": (
        55_776,
        "6a31af1ed4932f7cb34e64bc6c9ab67b566db96dd478be0eaf96402666687635",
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
BASE_ENVIRONMENT = {
    "HOME": "/root",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "TZ": "UTC",
}
MAX_ARTIFACT_SIZE = 2 * 1024 * 1024
MAX_OUTPUT_SIZE = 2 * 1024 * 1024
TRANSACTION_RE = re.compile(
    r"^[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}$"
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


class BootstrapError(RuntimeError):
    """A bootstrap authority, state, or bound differs."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise BootstrapError(message)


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
            stat.S_ISREG(before.st_mode)
            and 0 <= before.st_size <= maximum,
            f"{path}: regular-file identity differs",
        )
        blocks: list[bytes] = []
        remaining = maximum + 1
        while remaining:
            block = os.read(descriptor, min(1024 * 1024, remaining))
            if not block:
                break
            blocks.append(block)
            remaining -= len(block)
        raw = b"".join(blocks)
        after = os.fstat(descriptor)
        require(
            len(raw) == before.st_size
            and (
                before.st_dev,
                before.st_ino,
                before.st_mode,
                before.st_uid,
                before.st_gid,
                before.st_nlink,
                before.st_size,
                before.st_mtime_ns,
                before.st_ctime_ns,
            )
            == (
                after.st_dev,
                after.st_ino,
                after.st_mode,
                after.st_uid,
                after.st_gid,
                after.st_nlink,
                after.st_size,
                after.st_mtime_ns,
                after.st_ctime_ns,
            )
            and os.listxattr(descriptor) == [],
            f"{path}: unstable or attributed file",
        )
    finally:
        os.close(descriptor)
    locator = os.stat(path, follow_symlinks=False)
    require(
        (locator.st_dev, locator.st_ino)
        == (after.st_dev, after.st_ino),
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


def validate_directory(path: Path, *, mode: int = 0o700) -> os.stat_result:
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


def executable_identity(path: str) -> dict[str, Any]:
    expected_size, expected_sha = PINNED_EXECUTABLES[path]
    raw, metadata = read_regular(
        Path(path),
        maximum=expected_size,
        uid=0,
        gid=0,
        mode=0o755,
        nlink=None,
    )
    require(
        len(raw) == expected_size and sha256_bytes(raw) == expected_sha,
        f"{path}: executable bytes differ",
    )
    return {
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
        "path": path,
        "sha256": expected_sha,
        "size": expected_size,
    }


def run_pinned(
    path: str,
    argv: Sequence[str],
    *,
    timeout: float = 60.0,
) -> bytes:
    require(
        argv and argv[0] == path and 0 < timeout <= 120,
        "pinned command framing differs",
    )
    expected = executable_identity(path)
    executable_fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    stdout_read, stdout_write = os.pipe2(os.O_CLOEXEC)
    stderr_read, stderr_write = os.pipe2(os.O_CLOEXEC)
    pid = os.fork()
    if pid == 0:
        try:
            devnull = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
            os.dup2(devnull, 0)
            os.dup2(stdout_write, 1)
            os.dup2(stderr_write, 2)
            maximum = int(os.sysconf("SC_OPEN_MAX"))
            os.closerange(3, executable_fd)
            os.closerange(executable_fd + 1, maximum)
            os.execve(executable_fd, list(argv), dict(BASE_ENVIRONMENT))
        except BaseException:
            os._exit(127)
    os.close(stdout_write)
    os.close(stderr_write)
    for descriptor in (stdout_read, stderr_read):
        os.set_blocking(descriptor, False)
    selector = selectors.DefaultSelector()
    outputs = {stdout_read: bytearray(), stderr_read: bytearray()}
    for descriptor in outputs:
        selector.register(descriptor, selectors.EVENT_READ)
    deadline = time.monotonic() + timeout
    status_value: int | None = None
    try:
        while selector.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                os.kill(pid, 9)
                raise BootstrapError(f"{path}: command timeout")
            for key, _ in selector.select(min(0.25, remaining)):
                block = os.read(key.fd, 64 * 1024)
                if not block:
                    selector.unregister(key.fd)
                    os.close(key.fd)
                else:
                    outputs[key.fd].extend(block)
                    require(
                        sum(len(item) for item in outputs.values())
                        <= MAX_OUTPUT_SIZE,
                        f"{path}: output exceeds bound",
                    )
        while status_value is None:
            waited, candidate = os.waitpid(pid, os.WNOHANG)
            if waited == pid:
                status_value = candidate
                break
            require(
                time.monotonic() < deadline,
                f"{path}: child did not exit",
            )
            time.sleep(0.01)
    except BaseException:
        try:
            os.kill(pid, 9)
        except ProcessLookupError:
            pass
        try:
            os.waitpid(pid, 0)
        except ChildProcessError:
            pass
        raise
    finally:
        selector.close()
        os.close(executable_fd)
        for descriptor in (stdout_read, stderr_read):
            try:
                os.close(descriptor)
            except OSError:
                pass
    current = executable_identity(path)
    require(current == expected, f"{path}: executable changed across exec")
    require(
        status_value is not None
        and os.waitstatus_to_exitcode(status_value) == 0
        and outputs[stderr_read] == b"",
        f"{path}: command result differs",
    )
    return bytes(outputs[stdout_read])


def parse_systemctl_show(raw: bytes) -> dict[str, str]:
    require(raw.endswith(b"\n") and b"\0" not in raw, "systemctl framing differs")
    result: dict[str, str] = {}
    for line in raw.decode("utf-8").splitlines():
        key, separator, value = line.partition("=")
        require(separator == "=" and key not in result, "systemctl row differs")
        result[key] = value
    require(
        set(result)
        == {"ActiveState", "Job", "LoadState", "SubState", "UnitFileState"},
        "systemctl property set differs",
    )
    return result


def service_states() -> dict[str, dict[str, str]]:
    properties = "ActiveState,Job,LoadState,SubState,UnitFileState"
    return {
        unit: parse_systemctl_show(
            run_pinned(
                "/usr/bin/systemctl",
                (
                    "/usr/bin/systemctl",
                    "show",
                    unit,
                    f"--property={properties}",
                    "--no-pager",
                ),
            )
        )
        for unit in PACKAGE_UNITS
    }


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


def normalize_process_token(value: bytes) -> bytes:
    require(
        isinstance(value, bytes)
        and b"\0" not in value
        and len(value) <= PROCESS_CMDLINE_MAX,
        "process token framing differs",
    )
    if value.endswith(b" (deleted)"):
        return value.removesuffix(b" (deleted)")
    return value


def package_process_token(value: bytes) -> bool:
    token = normalize_process_token(value)
    return (
        token in PACKAGE_PROCESS_PATHS
        or os.path.basename(token).lower() in PACKAGE_PROCESS_NAMES
    )


def shell_command_tokens(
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
        raise BootstrapError("shell process command cannot be parsed") from exc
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
    executable_raw = normalize_process_token(os.fsencode(executable))
    comm_raw = normalize_process_token(os.fsencode(comm))
    normalized_argv = tuple(normalize_process_token(value) for value in argv)
    if (
        package_process_token(executable_raw)
        or package_process_token(comm_raw)
        or any(package_process_token(value) for value in normalized_argv)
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
            package_process_token(value)
            for value in shell_command_tokens(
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
            raise BootstrapError("process census permission failure") from exc
        require(before == after, "process identity changed during census")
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
            raise BootstrapError("process comm decoding failed") from exc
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


def parse_process_starttime(raw: bytes, pid: int) -> int:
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


def read_proc_bounded(path: Path, maximum: int) -> bytes:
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


def process_identity(pid: int) -> tuple[int, ...]:
    root = Path("/proc") / str(pid)
    before = root.stat(follow_symlinks=False)
    starttime = parse_process_starttime(
        read_proc_bounded(root / "stat", PROCESS_STAT_MAX),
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


# @ref LLP 0151#ubuntu-r4-presenter-superset-successor — The bootstrap uses
# the same conservative native/interpreter/shell family census as the frozen
# controller; unreadable, malformed, or PID-reused observations fail closed.
def process_census() -> list[dict[str, Any]]:
    try:
        names = os.listdir("/proc")
    except PermissionError as exc:
        raise BootstrapError("cannot enumerate process census") from exc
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
        read_identity=process_identity,
        read_executable=lambda pid: os.readlink(process_path(pid) / "exe"),
        read_cmdline=lambda pid: read_proc_bounded(
            process_path(pid) / "cmdline",
            PROCESS_CMDLINE_MAX,
        ),
        read_comm=lambda pid: read_proc_bounded(
            process_path(pid) / "comm",
            PROCESS_COMM_MAX,
        ),
    )


def validate_manifest(
    raw: bytes,
    *,
    source_commit: str,
) -> dict[str, Any]:
    require(len(raw) <= 64 * 1024, "artifact manifest exceeds bound")
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BootstrapError("artifact manifest JSON differs") from exc
    require(
        isinstance(value, dict)
        and canonical_bytes(value) == raw
        and set(value) == {
            "artifacts",
            "format",
            "profile",
            "source_commit",
        }
        and value["format"] == "llp0151-r4-selection-recovery-artifacts-v1"
        and value["profile"] == PROFILE
        and value["source_commit"] == source_commit
        and COMMIT_RE.fullmatch(source_commit) is not None
        and isinstance(value["artifacts"], list),
        "artifact manifest framing differs",
    )
    records = value["artifacts"]
    require(
        [record.get("name") for record in records] == list(ARTIFACT_NAMES),
        "artifact manifest name order differs",
    )
    for record in records:
        require(
            isinstance(record, dict)
            and set(record) == {"name", "sha256", "size"}
            and type(record["size"]) is int
            and 0 < record["size"] <= MAX_ARTIFACT_SIZE
            and isinstance(record["sha256"], str)
            and SHA256_RE.fullmatch(record["sha256"]) is not None,
            "artifact manifest record differs",
        )
    by_name = {record["name"]: record for record in records}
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
        "frozen controller/fixture manifest differs",
    )
    bootstrap_raw = globals().get("__bootstrap_raw__")
    require(
        isinstance(bootstrap_raw, bytes)
        and len(bootstrap_raw) == by_name[BOOTSTRAP_NAME]["size"]
        and sha256_bytes(bootstrap_raw)
        == by_name[BOOTSTRAP_NAME]["sha256"],
        "executing bootstrap bytes differ from manifest",
    )
    return value


def decode_manifest(value: str, *, source_commit: str) -> tuple[dict[str, Any], bytes]:
    require(
        value.isascii() and len(value) <= 96 * 1024,
        "manifest transport differs",
    )
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise BootstrapError("manifest base64 differs") from exc
    return validate_manifest(raw, source_commit=source_commit), raw


def verify_exact_file(
    path: Path,
    *,
    size: int,
    sha256: str,
    mode: int,
) -> dict[str, Any]:
    raw, metadata = read_regular(
        path,
        maximum=size,
        uid=0,
        gid=0,
        mode=mode,
    )
    require(
        len(raw) == size and sha256_bytes(raw) == sha256,
        f"{path}: exact bytes differ",
    )
    return {
        "device": metadata.st_dev,
        "inode": metadata.st_ino,
        "mode": stat.S_IMODE(metadata.st_mode),
        "path": str(path),
        "sha256": sha256,
        "size": size,
    }


def verify_root_mount() -> dict[str, Any]:
    raw = Path("/proc/self/mountinfo").read_bytes()
    matches: list[list[str]] = []
    for line in raw.decode("utf-8").splitlines():
        fields = line.split(" ")
        if len(fields) >= 10 and fields[4] == "/":
            matches.append(fields)
    require(len(matches) == 1, "root mount record differs")
    fields = matches[0]
    separator = fields.index("-")
    require(
        fields[2] == "259:4"
        and "rw" in fields[5].split(",")
        and fields[separator + 1] == "ext4"
        and fields[separator + 2] == "/dev/nvme0n1p4"
        and "rw" in fields[separator + 3].split(","),
        "root mount identity differs",
    )
    return {
        "device": fields[2],
        "filesystem": fields[separator + 1],
        "source": fields[separator + 2],
    }


def observe(transaction_id: str) -> dict[str, Any]:
    require(
        TRANSACTION_RE.fullmatch(transaction_id) is not None,
        "transaction identifier differs",
    )
    # @ref LLP 0151#routine-successor-transaction-binding — The consumed,
    # failed v1 probe is historical only; an exact reviewed successor must be
    # pinned before even an observation may describe copied state as admitted.
    require(
        SUCCESSOR_PROBE_ADMITTED
        and isinstance(SUCCESSOR_PROBE_PROFILE, str)
        and isinstance(SUCCESSOR_COPIED_ADMINDIR, Path)
        and type(SUCCESSOR_PROBE_TERMINAL_SIZE) is int
        and isinstance(SUCCESSOR_PROBE_TERMINAL_SHA256, str),
        "reviewed successor copied-admindir probe is not pinned",
    )
    require(
        sys.platform.startswith("linux")
        and os.getuid() == os.geteuid() == 0
        and sys.executable == "/usr/bin/python3.12"
        and sys.flags.isolated == 1
        and sys.flags.no_site == 1
        and sys.flags.ignore_environment == 1,
        "bootstrap runtime differs",
    )
    require(socket.gethostname() == REMOTE_HOSTNAME, "remote hostname differs")
    validate_directory(RESTORE_PARENT)
    require(
        not os.path.lexists(REMOTE_ROOT)
        and not os.path.lexists(SOURCE_ROOT)
        and not os.path.lexists(LIVE_CONTROLLER),
        "fresh profile root is not absent",
    )
    executables = {
        path: executable_identity(path) for path in sorted(PINNED_EXECUTABLES)
    }
    dirty_status = verify_exact_file(
        Path("/var/lib/dpkg/status"),
        size=DIRTY_STATUS_SIZE,
        sha256=DIRTY_STATUS_SHA256,
        mode=0o644,
    )
    dirty_old = verify_exact_file(
        Path("/var/lib/dpkg/status-old"),
        size=ORIGINAL_STATUS_OLD_SIZE,
        sha256=ORIGINAL_STATUS_OLD_SHA256,
        mode=0o644,
    )
    extended = verify_exact_file(
        Path("/var/lib/apt/extended_states"),
        size=EXTENDED_STATES_SIZE,
        sha256=EXTENDED_STATES_SHA256,
        mode=0o644,
    )
    policy = verify_exact_file(
        POLICY_TARGET,
        size=POLICY_SIZE,
        sha256=POLICY_SHA256,
        mode=0o755,
    )
    require(
        (policy["device"], policy["inode"])
        == (POLICY_DEVICE, POLICY_INODE),
        "quarantine policy inode differs",
    )
    verify_exact_file(
        DEINSTALL_PATH,
        size=DEINSTALL_SIZE,
        sha256=DEINSTALL_SHA256,
        mode=0o600,
    )
    # The successor-specific directory and terminal-evidence validation is
    # intentionally absent until the reviewed tuple is available.  The hard
    # gate above prevents this scaffold from observing or using v1 state.
    services = service_states()
    require(
        services == QUARANTINE_SERVICE_STATES,
        "package-manager quarantine differs",
    )
    first_processes = process_census()
    time.sleep(0.01)
    second_processes = process_census()
    require(
        first_processes == [] and second_processes == [],
        "package-manager process is live",
    )
    disk = os.statvfs(RESTORE_PARENT)
    available_disk = disk.f_bavail * disk.f_frsize
    memory_available = 0
    for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
        if line.startswith("MemAvailable:"):
            fields = line.split()
            require(len(fields) == 3 and fields[2] == "kB", "meminfo differs")
            memory_available = int(fields[1]) * 1024
    load_one = os.getloadavg()[0]
    require(
        available_disk >= 4 * 1024**3
        and memory_available >= 1024**3
        and load_one < 64,
        "remote resource floor differs",
    )
    return {
        "copied_admindir": str(SUCCESSOR_COPIED_ADMINDIR),
        "dirty_status": dirty_status,
        "dirty_status_old": dirty_old,
        "executables": executables,
        "extended_states": extended,
        "format": "llp0151-r4-selection-recovery-observation-v1",
        "hostname": REMOTE_HOSTNAME,
        "mount": verify_root_mount(),
        "policy": policy,
        "profile": PROFILE,
        "successor_probe_profile": SUCCESSOR_PROBE_PROFILE,
        "successor_probe_terminal_sha256": (
            SUCCESSOR_PROBE_TERMINAL_SHA256
        ),
        "successor_probe_terminal_size": (
            SUCCESSOR_PROBE_TERMINAL_SIZE
        ),
        "resources": {
            "available_disk": available_disk,
            "available_memory": memory_available,
            "load_one": load_one,
        },
        "service_states": services,
        "status": "PASS",
        "transaction_id": transaction_id,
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


def read_journal() -> dict[str, Any]:
    raw, _ = read_regular(
        JOURNAL_PATH,
        maximum=1024 * 1024,
        uid=0,
        gid=0,
        mode=0o600,
    )
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BootstrapError("remote journal JSON differs") from exc
    require(canonical_bytes(value) == raw, "remote journal is not canonical")
    return value


def replace_journal(value: Mapping[str, Any]) -> None:
    temporary = REMOTE_ROOT / ".journal.next"
    exclusive_write(temporary, canonical_bytes(value))
    os.replace(temporary, JOURNAL_PATH)
    fsync_directory(REMOTE_ROOT)


def prepare(
    *,
    transaction_id: str,
    source_commit: str,
    manifest: Mapping[str, Any],
    manifest_raw: bytes,
) -> dict[str, Any]:
    observation = observe(transaction_id)
    os.mkdir(REMOTE_ROOT, 0o700)
    os.chown(REMOTE_ROOT, 0, 0)
    os.chmod(REMOTE_ROOT, 0o700)
    fsync_directory(REMOTE_ROOT.parent)
    os.mkdir(INCOMING_ROOT, 0o700)
    os.chown(INCOMING_ROOT, 0, 0)
    os.chmod(INCOMING_ROOT, 0o700)
    fsync_directory(REMOTE_ROOT)
    journal = {
        "artifact_manifest_sha256": sha256_bytes(manifest_raw),
        "format": "llp0151-r4-selection-recovery-remote-journal-v1",
        "observation": observation,
        "profile": PROFILE,
        "received": [],
        "sequence": 0,
        "source_commit": source_commit,
        "state": "PREPARED",
        "transaction_id": transaction_id,
    }
    require(manifest["source_commit"] == source_commit, "source commit differs")
    exclusive_write(JOURNAL_PATH, canonical_bytes(journal))
    return journal


def receive(
    *,
    transaction_id: str,
    source_commit: str,
    manifest: Mapping[str, Any],
    manifest_raw: bytes,
    name: str,
) -> dict[str, Any]:
    validate_directory(REMOTE_ROOT)
    validate_directory(INCOMING_ROOT)
    journal = read_journal()
    require(
        isinstance(journal, dict)
        and set(journal)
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
        and isinstance(journal["received"], list),
        "remote receipt journal framing differs",
    )
    expected_index = len(journal["received"])
    require(
        journal.get("format")
        == "llp0151-r4-selection-recovery-remote-journal-v1"
        and journal.get("profile") == PROFILE
        and journal.get("source_commit") == source_commit
        and journal.get("transaction_id") == transaction_id
        and journal.get("artifact_manifest_sha256")
        == sha256_bytes(manifest_raw)
        and type(journal.get("sequence")) is int
        and journal.get("sequence") == expected_index
        and journal.get("state")
        == ("PREPARED" if expected_index == 0 else "RECEIVING")
        and expected_index < len(RECEIVED_NAMES)
        and name == RECEIVED_NAMES[expected_index],
        "remote receipt journal differs",
    )
    records = {item["name"]: item for item in manifest["artifacts"]}
    # @ref LLP 0151#routine-successor-transaction-binding — Every receive
    # reattests the ordered cumulative identities; a remanifested, omitted,
    # reordered, or replaced predecessor cannot become transfer authority.
    for index, admitted in enumerate(journal["received"]):
        admitted_name = RECEIVED_NAMES[index]
        admitted_manifest = records[admitted_name]
        current = verify_exact_file(
            INCOMING_ROOT / admitted_name,
            size=admitted_manifest["size"],
            sha256=admitted_manifest["sha256"],
            mode=0o700,
        )
        require(
            isinstance(admitted, dict)
            and set(admitted)
            == {"device", "inode", "mode", "path", "sha256", "size"}
            and type(admitted["device"]) is int
            and type(admitted["inode"]) is int
            and type(admitted["mode"]) is int
            and type(admitted["size"]) is int
            and admitted == current,
            f"{admitted_name}: cumulative receipt identity differs",
        )
    record = records[name]
    raw = sys.stdin.buffer.read(record["size"] + 1)
    require(
        len(raw) == record["size"]
        and sha256_bytes(raw) == record["sha256"],
        "received artifact bytes differ",
    )
    target = INCOMING_ROOT / name
    exclusive_write(target, raw, 0o700)
    identity = verify_exact_file(
        target,
        size=record["size"],
        sha256=record["sha256"],
        mode=0o700,
    )
    received = [*journal["received"], identity]
    next_value = {
        **journal,
        "received": received,
        "sequence": expected_index + 1,
        "state": (
            "TRANSFERRED"
            if expected_index + 1 == len(RECEIVED_NAMES)
            else "RECEIVING"
        ),
    }
    replace_journal(next_value)
    return next_value


def parser() -> argparse.ArgumentParser:
    output = argparse.ArgumentParser(description=__doc__)
    output.add_argument(
        "mode",
        choices=("observe", "prepare", "receive"),
    )
    output.add_argument("--transaction-id", required=True)
    output.add_argument("--source-commit", required=True)
    output.add_argument("--manifest-b64", required=True)
    output.add_argument("--name", choices=RECEIVED_NAMES)
    return output


def main(argv: Sequence[str] | None = None) -> int:
    options = parser().parse_args(argv)
    require(
        COMMIT_RE.fullmatch(options.source_commit) is not None,
        "source commit framing differs",
    )
    manifest, manifest_raw = decode_manifest(
        options.manifest_b64,
        source_commit=options.source_commit,
    )
    if options.mode == "observe":
        require(options.name is None, "observe artifact name differs")
        result = observe(options.transaction_id)
    elif options.mode == "prepare":
        require(options.name is None, "prepare artifact name differs")
        result = prepare(
            transaction_id=options.transaction_id,
            source_commit=options.source_commit,
            manifest=manifest,
            manifest_raw=manifest_raw,
        )
    else:
        require(options.name is not None, "receipt artifact name is absent")
        result = receive(
            transaction_id=options.transaction_id,
            source_commit=options.source_commit,
            manifest=manifest,
            manifest_raw=manifest_raw,
            name=options.name,
        )
    print(canonical_bytes(result).decode("utf-8"), end="")
    return 0


# @ref LLP 0151#routine-successor-transaction-binding — The inline bootstrap
# binds the source commit and fresh remote ledger before transferred code runs.
if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BootstrapError as exc:
        raise SystemExit(f"selection-recovery bootstrap rejected: {exc}")
