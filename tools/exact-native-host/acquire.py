#!/usr/bin/env python3
"""Produce the owner-reviewable LLP 0143 integration inputs.

This is the sole network-capable *acquisition* producer.  It resolves and
vendors dependencies but cannot compile, link, run, check, or test the
integration target.  The real transaction is intentionally separate from the
credited build and ends at ``INTEGRATION_INPUTS_AWAITING_OWNER``.

@ref LLP 0143#hermetic-integration-build — dependency bytes and their graph
are canonical, content addressed, and isolated from the ordinary workspace.
@ref LLP 0143#initial-integration-input-approval — acquisition stops before
compilation and publishes exact bytes for a separate owner decision.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable, Mapping, MutableMapping, Sequence


EXACT_COMMIT = "24c65ab5b6775602ecf82e17f579dc6d31ba0be5"
EXACT_TREE = "60da1de494778bcf510c41031884afe017237f16"
EXACT_LOCK_SHA256 = "028d06abfa481e63baad9ac0d473bf3f9bda488332363c7c24d6696090362ed3"
TAFFY_TREE = "27e0fb66d1710e895e9fe730d0bda9b8868a1a45"

FORMAT_GRAPH = "exact-native-resolved-graph-v1"
FORMAT_CLOSURE = "exact-native-cargo-closure-v1"
FORMAT_INPUT = "exact-native-host-input-lock-v1"
FORMAT_NATIVE_HOST = "exact-native-toolchain-host-v1"
FORMAT_NATIVE_CLOSURE = "exact-native-toolchain-closure-v1"
STATUS_AWAITING_OWNER = "INTEGRATION_INPUTS_AWAITING_OWNER"
FORMAT_TARGET_SELECTION = "exact-native-cargo-target-selection-v1"
INTEGRATION_PACKAGE_NAME = "expose-exact-native-host-integration"
INTEGRATION_BIN_NAME = "expose-exact-native-host-gate"
DEPENDENCY_LIBRARY_KINDS = {
    "lib",
    "rlib",
    "dylib",
    "cdylib",
    "staticlib",
    "proc-macro",
}
DEPENDENCY_NON_BUILD_KINDS = {"bin", "example", "test", "bench"}

READ_CHUNK = 1024 * 1024
MAX_TEMPLATE_BYTES = 4 * 1024 * 1024
MAX_LOCK_BYTES = 32 * 1024 * 1024
MAX_LOCK_LINE_BYTES = 64 * 1024
MAX_LOCK_PACKAGES = 100_000
MAX_METADATA_BYTES = 256 * 1024 * 1024
MAX_HOST_MANIFEST_BYTES = 32 * 1024 * 1024
MAX_NATIVE_CLOSURE_BYTES = 512 * 1024 * 1024

HEX_40 = re.compile(r"^[0-9a-f]{40}$")
HEX_64 = re.compile(r"^[0-9a-f]{64}$")
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")
SAFE_VERSION = re.compile(r"^[0-9A-Za-z.+_-]+$")
LOCK_IDENTITY_ASSIGNMENT = re.compile(
    r'^(name|version|source|checksum) = "([^"\\\x00-\x1f\x7f]*)"$'
)
LOCK_IDENTITY_PREFIX = re.compile(r"^\s*(name|version|source|checksum)\s*=")
LOCK_SOURCE = re.compile(r"^[\x21-\x7e]+$")
REQUIRED_NATIVE_TOOL_ROLES = {
    "archiver",
    "c_compiler",
    "cargo",
    "cxx_compiler",
    "linker",
    "ranlib",
    "rustc",
}
OPTIONAL_NATIVE_TOOL_ROLES = {"pkg_config"}
PINNED_RUST_RELEASE = "1.93.1"
SOURCE_SCAN_SUFFIXES = {
    ".c",
    ".cc",
    ".cpp",
    ".h",
    ".hpp",
    ".m",
    ".mm",
    ".py",
    ".rs",
    ".s",
    ".sh",
    ".toml",
}
MAX_SOURCE_SCAN_BYTES = 16 * 1024 * 1024
MAX_EOL_TRANSFORM_BYTES = 16 * 1024 * 1024
LITERAL_REACHABILITY_PATTERNS = (
    re.compile(
        r"""(?:include|include_str|include_bytes)!\s*\(\s*"(?P<path>[^"\r\n]+)"\s*\)"""
    ),
    re.compile(r"""#\s*\[\s*path\s*=\s*"(?P<path>[^"\r\n]+)"\s*\]"""),
)


class AcquisitionError(Exception):
    """A deterministic acquisition or admission failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AcquisitionError(message)


def capture_toolchain_module() -> Any:
    path = Path(__file__).resolve().with_name("capture_toolchain.py")
    spec = importlib.util.spec_from_file_location("llp0143_capture_toolchain", path)
    require(spec is not None and spec.loader is not None, "cannot load capture verifier")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        + "\n"
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def fixed_target_selection() -> dict[str, Any]:
    """Return the one build projection admitted by the owner-reviewed graph."""

    # @ref LLP 0143#hermetic-integration-build — graph credit is for this
    # stable default/dev build only, not Cargo's complete declaration surface.
    return {
        "artifact_dependencies": False,
        "cargo_arguments": [
            "build",
            "--locked",
            "--offline",
            "--manifest-path",
            "<INTEGRATION>/Cargo.toml",
            "--package",
            INTEGRATION_PACKAGE_NAME,
            "--bin",
            INTEGRATION_BIN_NAME,
        ],
        "default_features": True,
        "feature_flags": [],
        "format": FORMAT_TARGET_SELECTION,
        "package": INTEGRATION_PACKAGE_NAME,
        "profile": "dev",
        "root_target": {"kind": ["bin"], "name": INTEGRATION_BIN_NAME},
        "selectors": {
            "all_features": False,
            "all_targets": False,
            "benches": False,
            "examples": False,
            "tests": False,
        },
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as source:
            while True:
                block = source.read(READ_CHUNK)
                if not block:
                    break
                digest.update(block)
    except OSError as exc:
        raise AcquisitionError(f"could not hash {path}: {exc}") from exc
    return digest.hexdigest()


def git_blob_sha1(value: bytes) -> str:
    digest = hashlib.sha1()
    digest.update(f"blob {len(value)}\0".encode("ascii"))
    digest.update(value)
    return digest.hexdigest()


def git_blob_sha1_file(path: Path, expected_metadata: os.stat_result, label: str) -> str:
    """Hash the opened inode as a Git blob and reject path-swap races."""

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot open {path}: {exc}") from exc
    digest = hashlib.sha1()
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode), f"{label}: opened source is not regular: {path}")
        require(
            before.st_dev == expected_metadata.st_dev
            and before.st_ino == expected_metadata.st_ino
            and before.st_size == expected_metadata.st_size
            and before.st_mtime_ns == expected_metadata.st_mtime_ns
            and before.st_ctime_ns == expected_metadata.st_ctime_ns
            and stat.S_IMODE(before.st_mode) == stat.S_IMODE(expected_metadata.st_mode),
            f"{label}: source changed before hashing: {path}",
        )
        digest.update(f"blob {before.st_size}\0".encode("ascii"))
        total = 0
        while True:
            block = os.read(descriptor, READ_CHUNK)
            if not block:
                break
            total += len(block)
            digest.update(block)
        after = os.fstat(descriptor)
        require(
            total == before.st_size
            and after.st_dev == before.st_dev
            and after.st_ino == before.st_ino
            and after.st_size == before.st_size
            and after.st_mtime_ns == before.st_mtime_ns
            and after.st_ctime_ns == before.st_ctime_ns
            and stat.S_IMODE(after.st_mode) == stat.S_IMODE(before.st_mode),
            f"{label}: source changed while hashing: {path}",
        )
    finally:
        os.close(descriptor)
    return digest.hexdigest()


def read_race_checked_regular(
    path: Path, expected_metadata: os.stat_result, maximum: int, label: str
) -> bytes:
    """Read one opened inode and reject path swaps or concurrent mutation."""

    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot open {path}: {exc}") from exc
    try:
        before = os.fstat(descriptor)
        require(
            stat.S_ISREG(before.st_mode)
            and before.st_dev == expected_metadata.st_dev
            and before.st_ino == expected_metadata.st_ino
            and before.st_size == expected_metadata.st_size
            and before.st_mtime_ns == expected_metadata.st_mtime_ns
            and before.st_ctime_ns == expected_metadata.st_ctime_ns
            and stat.S_IMODE(before.st_mode) == stat.S_IMODE(expected_metadata.st_mode),
            f"{label}: source changed before transformed read: {path}",
        )
        require(before.st_size <= maximum, f"{label}: transformed file is too large: {path}")
        value = bytearray()
        while True:
            block = os.read(descriptor, min(READ_CHUNK, maximum + 1 - len(value)))
            if not block:
                break
            value.extend(block)
            require(len(value) <= maximum, f"{label}: transformed file is too large: {path}")
        after = os.fstat(descriptor)
        require(
            len(value) == before.st_size
            and after.st_dev == before.st_dev
            and after.st_ino == before.st_ino
            and after.st_size == before.st_size
            and after.st_mtime_ns == before.st_mtime_ns
            and after.st_ctime_ns == before.st_ctime_ns
            and stat.S_IMODE(after.st_mode) == stat.S_IMODE(before.st_mode),
            f"{label}: source changed during transformed read: {path}",
        )
        return bytes(value)
    finally:
        os.close(descriptor)


def git_blob_sha1_symlink(path: Path, expected_metadata: os.stat_result, label: str) -> str:
    try:
        target = os.readlink(path)
        after = path.lstat()
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot read symlink {path}: {exc}") from exc
    require(
        stat.S_ISLNK(after.st_mode)
        and after.st_dev == expected_metadata.st_dev
        and after.st_ino == expected_metadata.st_ino
        and after.st_mtime_ns == expected_metadata.st_mtime_ns
        and after.st_ctime_ns == expected_metadata.st_ctime_ns
        and after.st_size == expected_metadata.st_size
        and stat.S_IMODE(after.st_mode) == stat.S_IMODE(expected_metadata.st_mode),
        f"{label}: symlink changed while hashing: {path}",
    )
    return git_blob_sha1(os.fsencode(target))


def read_bounded_regular(path: Path, maximum: int, label: str) -> bytes:
    try:
        metadata = path.lstat()
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot stat {path}: {exc}") from exc
    require(stat.S_ISREG(metadata.st_mode), f"{label}: not a regular file: {path}")
    require(not path.is_symlink(), f"{label}: symlink is forbidden: {path}")
    try:
        with path.open("rb") as source:
            value = source.read(maximum + 1)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot read {path}: {exc}") from exc
    require(len(value) <= maximum, f"{label}: exceeds {maximum} bytes: {path}")
    return value


def read_canonical_json(path: Path, maximum: int, label: str) -> tuple[Any, bytes]:
    raw = read_bounded_regular(path, maximum, label)
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AcquisitionError(f"{label}: invalid UTF-8 JSON: {exc}") from exc
    require(canonical_bytes(value) == raw, f"{label}: JSON is not canonical")
    return value, raw


def path_is_within(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def paths_overlap(first: Path, second: Path) -> bool:
    return path_is_within(first, second) or path_is_within(second, first)


def canonical_existing_dir(path: Path, label: str) -> Path:
    require(path.is_absolute(), f"{label}: expected an absolute path")
    require(not path.is_symlink(), f"{label}: final path is a symlink: {path}")
    try:
        canonical = path.resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot resolve {path}: {exc}") from exc
    require(canonical == path, f"{label}: path is not canonical: {path} -> {canonical}")
    require(canonical.is_dir(), f"{label}: expected a directory: {canonical}")
    return canonical


def canonical_existing_file(path: Path, label: str, executable: bool = False) -> Path:
    require(path.is_absolute(), f"{label}: expected an absolute path")
    require(not path.is_symlink(), f"{label}: final path is a symlink: {path}")
    try:
        canonical = path.resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot resolve {path}: {exc}") from exc
    require(canonical == path, f"{label}: path is not canonical: {path} -> {canonical}")
    metadata = canonical.stat()
    require(stat.S_ISREG(metadata.st_mode), f"{label}: expected a regular file: {canonical}")
    if executable:
        require(metadata.st_mode & 0o111 != 0, f"{label}: file is not executable: {canonical}")
    return canonical


def ensure_safe_subdirectory(root: Path, relative: str) -> Path:
    if relative in ("", "."):
        return root
    validate_logical_relative(relative, "generated directory")
    current = root
    for component in relative.split("/"):
        candidate = current / component
        if candidate.exists() or candidate.is_symlink():
            try:
                metadata = candidate.lstat()
            except OSError as exc:
                raise AcquisitionError(f"cannot stat generated directory {candidate}: {exc}") from exc
            require(
                stat.S_ISDIR(metadata.st_mode) and not stat.S_ISLNK(metadata.st_mode),
                f"generated directory component is not a real directory: {candidate}",
            )
        else:
            try:
                candidate.mkdir()
            except OSError as exc:
                raise AcquisitionError(f"cannot create generated directory {candidate}: {exc}") from exc
        current = candidate
    return current


def validate_logical_relative(value: str, label: str) -> None:
    require(value not in ("", "."), f"{label}: empty path")
    require("\\" not in value, f"{label}: backslash is forbidden")
    require(not value.startswith("/"), f"{label}: absolute path is forbidden")
    components = value.split("/")
    require(
        all(component not in ("", ".", "..") for component in components),
        f"{label}: noncanonical component",
    )
    require(
        all(ord(character) >= 0x20 and character != "\x7f" for character in value),
        f"{label}: control character is forbidden",
    )


def validate_name(value: Any, label: str) -> str:
    require(isinstance(value, str) and SAFE_NAME.fullmatch(value) is not None, f"{label}: invalid")
    require(value.isascii(), f"{label}: expected ASCII")
    return value


def toml_string_fragment(value: str) -> str:
    # JSON and TOML basic strings share the escapes needed for canonical Unix
    # paths.  The surrounding quotes already exist in the checked-in template.
    return json.dumps(value, ensure_ascii=True)[1:-1]


def map_canonical_path(path: Path, roots: Sequence[tuple[str, Path]], label: str) -> str:
    require(path.is_absolute(), f"{label}: expected absolute path")
    require(not path.is_symlink(), f"{label}: final path is a symlink")
    try:
        canonical = path.resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot resolve {path}: {exc}") from exc
    require(canonical == path, f"{label}: path is not canonical: {path} -> {canonical}")
    matches = [(token, root) for token, root in roots if path_is_within(canonical, root)]
    require(len(matches) == 1, f"{label}: path is outside or ambiguously inside admitted roots: {path}")
    token, root = matches[0]
    relative = canonical.relative_to(root).as_posix()
    return f"{token}/" if relative == "." else f"{token}/{relative}"


def require_canonical_regular_within(path: Path, root: Path, label: str) -> None:
    """Reject lexical escapes and physical aliases before graph path mapping."""

    # @ref LLP 0143#initial-integration-input-approval — a registry package
    # may name only source bytes inside its checksum-verified vendor directory.
    require(path.is_absolute(), f"{label}: expected absolute path")
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise AcquisitionError(f"{label}: path is lexically outside vendor package") from exc
    require(
        relative.parts
        and all(part not in ("", ".", "..") for part in relative.parts),
        f"{label}: path has a noncanonical or escaping component",
    )
    require(not path.is_symlink(), f"{label}: final path is a symlink")
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot resolve {path}: {exc}") from exc
    require(resolved == path, f"{label}: path is not canonical: {path} -> {resolved}")
    require(
        path_is_within(resolved, root),
        f"{label}: resolved path is outside vendor package",
    )
    try:
        metadata = path.stat()
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot stat {path}: {exc}") from exc
    require(stat.S_ISREG(metadata.st_mode), f"{label}: expected a regular file")


def map_declared_non_build_path(
    path: Path,
    *,
    package_root: Path,
    roots: Sequence[tuple[str, Path]],
    label: str,
) -> tuple[str, bool]:
    """Map an inactive Cargo declaration without requiring its source to exist."""

    # @ref LLP 0143#initial-integration-input-approval — excluded declarations
    # remain visible in the graph. Missing files receive no build credit, and
    # every extant ancestor is checked without following a symlink.
    raw = os.fspath(path)
    require(path.is_absolute(), f"{label}: expected absolute path")
    require("\\" not in raw, f"{label}: backslash is forbidden")
    require(
        all(ord(character) >= 0x20 and character != "\x7f" for character in raw),
        f"{label}: control character is forbidden",
    )
    require(
        all(component not in ("", ".", "..") for component in raw.split("/")[1:]),
        f"{label}: noncanonical or escaping component",
    )
    try:
        relative = path.relative_to(package_root)
    except ValueError as exc:
        raise AcquisitionError(f"{label}: path is lexically outside package") from exc
    require(
        relative.parts
        and all(part not in ("", ".", "..") for part in relative.parts),
        f"{label}: noncanonical or escaping component",
    )
    matches = [(token, root) for token, root in roots if path_is_within(path, root)]
    require(
        len(matches) == 1,
        f"{label}: path is outside or ambiguously inside admitted roots: {path}",
    )

    present = True
    current = package_root
    for index, component in enumerate(relative.parts):
        current = current / component
        try:
            metadata = current.lstat()
        except FileNotFoundError:
            present = False
            break
        except OSError as exc:
            raise AcquisitionError(f"{label}: cannot stat {current}: {exc}") from exc
        require(
            not stat.S_ISLNK(metadata.st_mode),
            f"{label}: symlink component is forbidden: {current}",
        )
        if index + 1 == len(relative.parts):
            require(
                stat.S_ISREG(metadata.st_mode),
                f"{label}: existing source is not a regular file: {current}",
            )
        else:
            require(
                stat.S_ISDIR(metadata.st_mode),
                f"{label}: existing ancestor is not a directory: {current}",
            )

    token, admitted_root = matches[0]
    logical_relative = path.relative_to(admitted_root).as_posix()
    return f"{token}/{logical_relative}", present


def reject_injection_environment(environment: Mapping[str, str]) -> None:
    exact = {
        "RUSTC",
        "RUSTDOC",
        "RUSTC_WRAPPER",
        "RUSTC_WORKSPACE_WRAPPER",
        "RUSTFLAGS",
        "RUSTDOCFLAGS",
        "CARGO_ENCODED_RUSTFLAGS",
        "CARGO",
        "CARGO_CACHE_RUSTC_INFO",
        "CARGO_HOME",
        "CARGO_TARGET_DIR",
        "RUSTUP_HOME",
        "RUSTUP_TOOLCHAIN",
        "SDKROOT",
        "DEVELOPER_DIR",
        "MACOSX_DEPLOYMENT_TARGET",
        "IPHONEOS_DEPLOYMENT_TARGET",
        "CPATH",
        "LIBRARY_PATH",
        "BINDGEN_EXTRA_CLANG_ARGS",
        "MAKEFLAGS",
    }
    prefixes = (
        "CARGO_BUILD_",
        "CARGO_TARGET_",
        "CARGO_REGISTRIES_",
        "CARGO_REGISTRY_",
        "CARGO_SOURCE_",
        "CARGO_NET_",
        "CARGO_HTTP_",
        "CARGO_PROFILE_",
        "CARGO_TERM_",
        "DYLD_",
        "PKG_CONFIG",
        "CMAKE_",
    )
    compiler_patterns = re.compile(
        r"^(CC|CXX|AR|RANLIB|LD|CFLAGS|CXXFLAGS|CPPFLAGS|LDFLAGS)(_|$)"
    )
    rejected = sorted(
        name
        for name in environment
        if name in exact
        or name.startswith(prefixes)
        or compiler_patterns.match(name) is not None
    )
    require(not rejected, "ambient build-injection environment is set: " + ", ".join(rejected))


def closed_git_environment(safe_directory: Path) -> dict[str, str]:
    """Return closed Git configuration for one explicitly admitted root."""

    safe = os.fspath(safe_directory)
    require(
        safe_directory.is_absolute() and "\0" not in safe and "*" not in safe,
        "Git safe.directory must be one exact absolute path",
    )
    try:
        canonical = safe_directory.resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(
            f"Git safe.directory cannot be resolved: {safe_directory}: {exc}"
        ) from exc
    require(
        canonical == safe_directory and canonical.is_dir(),
        "Git safe.directory must be one canonical directory",
    )
    return {
        # @ref LLP 0147#developer-execution-boundary — the root controller must be
        # able to verify the unprivileged owner's transferred checkout without
        # trusting a wildcard or persistent host configuration.
        # @ref LLP 0143#fixed-exact-input — this ownership exception never
        # substitutes for the commit/tree/full-worktree identity checks below.
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "safe.directory",
        "GIT_CONFIG_VALUE_0": safe,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "HOME": "/nonexistent",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
    }


def run_checked(
    arguments: Sequence[str],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    label: str,
    maximum_stdout: int = MAX_METADATA_BYTES,
    timeout: int = 1800,
) -> bytes:
    try:
        completed = subprocess.run(
            list(arguments),
            cwd=str(cwd),
            env=dict(environment),
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AcquisitionError(f"{label}: command could not complete: {exc}") from exc
    require(
        len(completed.stdout) <= maximum_stdout,
        f"{label}: stdout exceeds {maximum_stdout} bytes",
    )
    require(
        completed.returncode == 0,
        f"{label}: command failed ({completed.returncode}): "
        + completed.stderr[:8192].decode("utf-8", "replace"),
    )
    return completed.stdout


class GitRepository:
    """Read-only, ambient-config-free access to one admitted Git root."""

    def __init__(self, git: Path, root: Path, label: str) -> None:
        self.git = git
        self.root = root
        self.label = label
        self.commit = ""
        self.tree = ""
        self.gitlinks: list[dict[str, str]] = []
        self.tracked: dict[str, tuple[str, str]] = {}

    def command(self, *arguments: str, maximum: int = 32 * 1024 * 1024) -> bytes:
        return run_checked(
            [str(self.git), "-C", str(self.root), *arguments],
            cwd=self.root,
            environment=closed_git_environment(self.root),
            label=f"{self.label} git {' '.join(arguments[:2])}",
            maximum_stdout=maximum,
            timeout=120,
        )

    def text(self, *arguments: str) -> str:
        raw = self.command(*arguments)
        try:
            return raw.decode("utf-8").removesuffix("\n")
        except UnicodeDecodeError as exc:
            raise AcquisitionError(f"{self.label}: Git output is not UTF-8") from exc

    def blob_id(self, relative: str) -> str:
        validate_logical_relative(relative, f"{self.label} manifest path")
        value = self.text("rev-parse", f"HEAD:{relative}")
        require(HEX_40.fullmatch(value) is not None, f"{self.label}: invalid blob for {relative}")
        return value

    def is_exact_declared_crlf_checkout(
        self,
        relative: str,
        candidate: Path,
        metadata: os.stat_result,
        object_id: str,
    ) -> bool:
        """Admit only the deterministic CRLF smudge declared by HEAD.

        @ref LLP 0143#fixed-exact-input — the admitted worktree must be an
        exact deterministic projection of HEAD, including declared EOL bytes.

        Git's clean status intentionally treats a ``text eol=crlf`` checkout
        as identical to its LF blob.  Compilation reads the checkout bytes, so
        raw-blob admission must name and verify that one built-in transform
        instead of either rejecting a pristine tree or trusting ambient
        filters/configuration.
        """

        attribute_names = (
            "filter",
            "working-tree-encoding",
            "ident",
            "crlf",
            "text",
            "eol",
        )
        raw = self.command(
            "check-attr",
            "-z",
            "--source=HEAD",
            *attribute_names,
            "--",
            relative,
            maximum=64 * 1024,
        )
        fields = raw.split(b"\0")
        require(fields and fields[-1] == b"", f"{self.label}: malformed attribute output")
        fields.pop()
        require(
            len(fields) == len(attribute_names) * 3,
            f"{self.label}: malformed attribute output",
        )
        attributes: dict[str, str] = {}
        for index in range(0, len(fields), 3):
            try:
                path_value = fields[index].decode("utf-8")
                name = fields[index + 1].decode("ascii")
                value = fields[index + 2].decode("utf-8")
            except UnicodeDecodeError as exc:
                raise AcquisitionError(
                    f"{self.label}: non-UTF-8 attribute output"
                ) from exc
            require(
                path_value == relative
                and name == attribute_names[index // 3]
                and name not in attributes,
                f"{self.label}: malformed attribute output",
            )
            attributes[name] = value
        if attributes != {
            "filter": "unspecified",
            "working-tree-encoding": "unspecified",
            "ident": "unspecified",
            "crlf": "unspecified",
            "text": "set",
            "eol": "crlf",
        }:
            return False

        blob = self.command(
            "cat-file",
            "blob",
            object_id,
            maximum=MAX_EOL_TRANSFORM_BYTES,
        )
        require(
            git_blob_sha1(blob) == object_id,
            f"{self.label}: transformed source object differs: {relative}",
        )
        # A closed v1 transform avoids ambiguous mixed/lone-CR input.
        require(
            b"\r" not in blob,
            f"{self.label}: CRLF-authorized blob contains carriage returns: {relative}",
        )
        working = read_race_checked_regular(
            candidate,
            metadata,
            MAX_EOL_TRANSFORM_BYTES,
            self.label,
        )
        return working == blob.replace(b"\n", b"\r\n")

    def admit(
        self,
        *,
        expected_commit: str | None = None,
        expected_tree: str | None = None,
        allowed_gitlinks: Iterable[str] = (),
    ) -> None:
        self.gitlinks = []
        top = Path(self.text("rev-parse", "--show-toplevel"))
        require(top == self.root, f"{self.label}: root is not the Git top level")
        self.commit = self.text("rev-parse", "HEAD")
        self.tree = self.text("rev-parse", "HEAD^{tree}")
        require(HEX_40.fullmatch(self.commit) is not None, f"{self.label}: invalid HEAD")
        require(HEX_40.fullmatch(self.tree) is not None, f"{self.label}: invalid tree")
        if expected_commit is not None:
            require(self.commit == expected_commit, f"{self.label}: wrong commit {self.commit}")
        if expected_tree is not None:
            require(self.tree == expected_tree, f"{self.label}: wrong tree {self.tree}")

        status = self.command(
            "status",
            "--porcelain=v2",
            "-z",
            "--untracked-files=all",
            "--ignored=matching",
            "--ignore-submodules=all",
        )
        require(status == b"", f"{self.label}: staged/unstaged/untracked/ignored source exists")

        flags = self.command("ls-files", "-v", "-z")
        for record in flags.split(b"\0"):
            if not record:
                continue
            require(len(record) >= 3 and record[1:2] == b" ", f"{self.label}: bad ls-files flags")
            marker = chr(record[0])
            require(
                marker != "S" and not marker.islower(),
                f"{self.label}: assume-unchanged/skip-worktree entry: "
                + record[2:].decode("utf-8", "replace"),
            )

        allowed = set(allowed_gitlinks)
        tracked: dict[str, tuple[str, str]] = {}
        for record in self.command("ls-files", "-s", "-z").split(b"\0"):
            if not record:
                continue
            try:
                header, raw_path = record.split(b"\t", 1)
                mode, object_id, stage = header.decode("ascii").split(" ")
                relative = raw_path.decode("utf-8")
            except (ValueError, UnicodeDecodeError) as exc:
                raise AcquisitionError(f"{self.label}: malformed Git index record") from exc
            validate_logical_relative(relative, f"{self.label} tracked path")
            require(stage == "0", f"{self.label}: unmerged index entry {relative}")
            require(HEX_40.fullmatch(object_id) is not None, f"{self.label}: bad object {relative}")
            tracked[relative] = (mode, object_id)

        head: dict[str, tuple[str, str]] = {}
        for record in self.command(
            "ls-tree", "-r", "-z", "--full-tree", "HEAD", maximum=MAX_METADATA_BYTES
        ).split(b"\0"):
            if not record:
                continue
            try:
                header, raw_path = record.split(b"\t", 1)
                mode, object_type, object_id = header.decode("ascii").split(" ")
                relative = raw_path.decode("utf-8")
            except (ValueError, UnicodeDecodeError) as exc:
                raise AcquisitionError(f"{self.label}: malformed HEAD tree record") from exc
            validate_logical_relative(relative, f"{self.label} HEAD path")
            require(object_type in {"blob", "commit"}, f"{self.label}: bad HEAD object type")
            require(HEX_40.fullmatch(object_id) is not None, f"{self.label}: bad HEAD object")
            require(relative not in head, f"{self.label}: duplicate HEAD path {relative}")
            head[relative] = (mode, object_id)
        require(
            tracked == head,
            f"{self.label}: index entries differ from the complete HEAD tree",
        )

        # @ref LLP 0143#fixed-exact-input — Git status may trust its stat
        # cache, so hash every opened worktree inode against the complete HEAD
        # tree before any source receives credit.
        tracked_paths = set(tracked)
        gitlink_paths = {
            relative for relative, (mode, _) in tracked.items() if mode == "160000"
        }
        require(
            allowed == gitlink_paths,
            f"{self.label}: allowed gitlink set differs from HEAD",
        )
        for relative, (mode, object_id) in sorted(tracked.items()):
            candidate = self.root / relative
            if mode == "160000":
                require(relative in allowed, f"{self.label}: unapproved gitlink {relative}")
                if candidate.exists() or candidate.is_symlink():
                    try:
                        metadata = candidate.lstat()
                    except OSError as exc:
                        raise AcquisitionError(
                            f"{self.label}: cannot stat gitlink {candidate}: {exc}"
                        ) from exc
                    require(
                        stat.S_ISDIR(metadata.st_mode),
                        f"{self.label}: gitlink path is not an uninitialized directory",
                    )
                    try:
                        children = list(os.scandir(candidate))
                    except OSError as exc:
                        raise AcquisitionError(
                            f"{self.label}: cannot enumerate gitlink {candidate}: {exc}"
                        ) from exc
                    require(
                        not children,
                        f"{self.label}: unreachable gitlink must be absent or empty: {relative}",
                    )
                self.gitlinks.append({"object": object_id, "path": relative})
                continue
            require(relative not in allowed, f"{self.label}: allowed gitlink is not a gitlink: {relative}")
            try:
                metadata = candidate.lstat()
            except OSError as exc:
                raise AcquisitionError(f"{self.label}: tracked path missing: {candidate}: {exc}") from exc
            if mode == "120000":
                require(stat.S_ISLNK(metadata.st_mode), f"{self.label}: expected symlink {relative}")
                require(
                    git_blob_sha1_symlink(candidate, metadata, self.label) == object_id,
                    f"{self.label}: symlink bytes differ from HEAD: {relative}",
                )
                resolved = resolve_repository_symlink(candidate, self.root)
                resolved_relative = resolved.relative_to(self.root).as_posix()
                target_is_tracked = resolved_relative in tracked_paths or any(
                    item.startswith(resolved_relative.rstrip("/") + "/") for item in tracked_paths
                )
                require(target_is_tracked, f"{self.label}: symlink target is not tracked: {relative}")
                require(
                    not any(
                        resolved_relative == gitlink
                        or resolved_relative.startswith(gitlink.rstrip("/") + "/")
                        or gitlink.startswith(resolved_relative.rstrip("/") + "/")
                        for gitlink in gitlink_paths
                    ),
                    f"{self.label}: tracked symlink reaches or aliases a gitlink ancestor: "
                    f"{relative}",
                )
            elif mode in ("100644", "100755"):
                require(stat.S_ISREG(metadata.st_mode), f"{self.label}: non-regular source {relative}")
                expected_executable = mode == "100755"
                require(
                    bool(metadata.st_mode & 0o111) == expected_executable,
                    f"{self.label}: executable-mode mismatch {relative}",
                )
                raw_object_id = git_blob_sha1_file(candidate, metadata, self.label)
                require(
                    raw_object_id == object_id
                    or self.is_exact_declared_crlf_checkout(
                        relative, candidate, metadata, object_id
                    ),
                    f"{self.label}: regular-file bytes differ from HEAD: {relative}",
                )
            else:
                raise AcquisitionError(f"{self.label}: unsupported Git mode {mode} for {relative}")
        self.tracked = tracked


def resolve_repository_symlink(source: Path, root: Path) -> Path:
    """Resolve a repository symlink without allowing any hop outside ``root``."""

    require(path_is_within(source, root), f"source symlink is outside repository: {source}")
    pending = list(source.relative_to(root).parts)
    current = root
    links = 0
    while pending:
        component = pending.pop(0)
        if component in ("", "."):
            continue
        if component == "..":
            require(current != root, f"repository symlink escapes root: {source}")
            current = current.parent
            continue
        candidate = current / component
        require(path_is_within(candidate, root), f"repository symlink escapes root: {source}")
        try:
            metadata = candidate.lstat()
        except OSError as exc:
            raise AcquisitionError(f"repository symlink is broken: {source}: {exc}") from exc
        if stat.S_ISLNK(metadata.st_mode):
            links += 1
            require(links <= 64, f"repository symlink loop: {source}")
            target = os.readlink(candidate)
            require(target and "\x00" not in target, f"repository symlink has invalid target: {source}")
            require(not os.path.isabs(target), f"repository symlink target is absolute: {source}")
            pending = list(Path(target).parts) + pending
            current = candidate.parent
        else:
            current = candidate
    require(path_is_within(current, root), f"repository symlink escapes root: {source}")
    return current


def render_template(template: bytes, expose_root: Path, exact_root: Path) -> bytes:
    try:
        text = template.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AcquisitionError(f"integration template is not UTF-8: {exc}") from exc
    placeholders = {
        "{{EXPOSE_ROOT}}": toml_string_fragment(str(expose_root)),
        "{{EXACT_ROOT}}": toml_string_fragment(str(exact_root)),
    }
    for placeholder, replacement in placeholders.items():
        require(text.count(placeholder) > 0, f"integration template: missing {placeholder}")
        text = text.replace(placeholder, replacement)
    require("{{" not in text and "}}" not in text, "integration template: unresolved placeholder")
    return text.encode("utf-8")


def render_fixed_interpreter_script(source: bytes, interpreter: Path) -> bytes:
    """Replace an env-based Python shebang with one admitted absolute binary."""

    # @ref LLP 0143#initial-integration-input-approval — the query-only
    # wrapper must remain runnable after acquisition empties PATH; use one
    # exact interpreter path rather than ambient env lookup.
    newline = source.find(b"\n")
    require(newline > 2, "query wrapper has malformed shebang")
    prefix = source[: newline + 1]
    require(
        prefix in {b"#!/usr/bin/python3\n", b"#!/usr/bin/env python3\n"},
        "query wrapper has unexpected shebang",
    )
    encoded = os.fsencode(interpreter)
    require(
        interpreter.is_absolute()
        and b"\n" not in encoded
        and b"\r" not in encoded
        and b"\x00" not in encoded
        and b" " not in encoded,
        "Python interpreter cannot be represented by a fixed shebang",
    )
    return b"#!" + encoded + b" -I\n" + source[len(prefix) :]


def assert_empty_directory(path: Path, label: str) -> None:
    try:
        with os.scandir(path) as scanner:
            entries = list(scanner)
    except OSError as exc:
        raise AcquisitionError(f"{label}: cannot enumerate {path}: {exc}") from exc
    require(not entries, f"{label}: directory is not empty: {path}")


def validate_cargo_argv(arguments: Sequence[str]) -> str:
    require(arguments, "Cargo command is empty")
    verb = arguments[0]
    shapes = {
        "generate-lockfile": ["generate-lockfile", "--manifest-path", None],
        "vendor": ["vendor", "--locked", "--versioned-dirs", "--manifest-path", None, None],
        "metadata": [
            "metadata",
            "--locked",
            "--offline",
            "--format-version",
            "1",
            "--manifest-path",
            None,
        ],
    }
    require(verb in shapes, f"forbidden Cargo verb: {verb}")
    expected = shapes[verb]
    require(len(arguments) == len(expected), f"forbidden Cargo argument shape for {verb}")
    for actual, fixed in zip(arguments, expected):
        if fixed is not None:
            require(actual == fixed, f"forbidden Cargo argument for {verb}: {actual}")
        else:
            require(actual != "" and "\x00" not in actual, f"invalid Cargo path for {verb}")
    return verb


class CargoRunner:
    def __init__(
        self,
        cargo: Path,
        workspace: Path,
        manifest: Path,
        vendor: Path,
        base_environment: Mapping[str, str],
        target: Path,
    ) -> None:
        self.cargo = cargo
        self.workspace = workspace
        self.manifest = manifest
        self.vendor = vendor
        self.base_environment = dict(base_environment)
        self.target = target

    def invoke(self, arguments: Sequence[str]) -> bytes:
        verb = validate_cargo_argv(arguments)
        require(
            str(self.manifest) in arguments,
            f"Cargo {verb}: command does not bind the generated manifest",
        )
        if verb == "vendor":
            require(arguments[-1] == str(self.vendor), "Cargo vendor: wrong destination")
        environment = dict(self.base_environment)
        # @ref LLP 0143#initial-integration-input-approval — target-dependent
        # resolution may ask the admitted wrapper for rustc version/print
        # output. Disable Cargo's `.rustc_info.json` cache so those queries
        # cannot weaken the strict pre-compilation empty-target invariant.
        environment["CARGO_CACHE_RUSTC_INFO"] = "0"
        if verb == "metadata":
            environment["CARGO_NET_OFFLINE"] = "true"
        else:
            environment.pop("CARGO_NET_OFFLINE", None)
        output = run_checked(
            [str(self.cargo), *arguments],
            cwd=self.workspace,
            environment=environment,
            label=f"Cargo {verb}",
            maximum_stdout=MAX_METADATA_BYTES,
        )
        assert_empty_directory(self.target, "Cargo target")
        return output

    def generate_lockfile(self) -> None:
        self.invoke(["generate-lockfile", "--manifest-path", str(self.manifest)])

    def vendor_dependencies(self) -> None:
        self.invoke(
            [
                "vendor",
                "--locked",
                "--versioned-dirs",
                "--manifest-path",
                str(self.manifest),
                str(self.vendor),
            ]
        )

    def metadata(self) -> bytes:
        return self.invoke(
            [
                "metadata",
                "--locked",
                "--offline",
                "--format-version",
                "1",
                "--manifest-path",
                str(self.manifest),
            ]
        )


def scan_registry_closure(
    vendor_root: Path,
    exact_lock_sha256: str,
    integration_lock_sha256: str,
) -> dict[str, Any]:
    require(vendor_root.is_dir() and not vendor_root.is_symlink(), "vendor closure root is invalid")
    entries: list[dict[str, Any]] = []

    def visit(directory: Path, relative: str) -> None:
        try:
            children = sorted(os.scandir(directory), key=lambda item: os.fsencode(item.name))
        except OSError as exc:
            raise AcquisitionError(f"cannot enumerate vendor closure {directory}: {exc}") from exc
        for child in children:
            child_relative = child.name if not relative else f"{relative}/{child.name}"
            validate_logical_relative(child_relative, "vendor closure path")
            try:
                metadata = child.stat(follow_symlinks=False)
            except OSError as exc:
                raise AcquisitionError(f"cannot stat vendor closure entry {child.path}: {exc}") from exc
            path = Path(child.path)
            if stat.S_ISDIR(metadata.st_mode):
                visit(path, child_relative)
            elif stat.S_ISREG(metadata.st_mode):
                entries.append(
                    {
                        "executable": bool(metadata.st_mode & 0o111),
                        "path": child_relative,
                        "sha256": sha256_file(path),
                        "size": metadata.st_size,
                    }
                )
            else:
                raise AcquisitionError(f"vendor closure contains non-regular entry: {path}")

    visit(vendor_root, "")
    entries.sort(key=lambda entry: entry["path"])
    return {
        "entries": entries,
        "exact_lock_sha256": exact_lock_sha256,
        "format": FORMAT_CLOSURE,
        "integration_lock_sha256": integration_lock_sha256,
    }


def verify_registry_closure(vendor_root: Path, expected: Mapping[str, Any]) -> None:
    require(expected.get("format") == FORMAT_CLOSURE, "registry closure: bad format")
    rebuilt = scan_registry_closure(
        vendor_root,
        str(expected.get("exact_lock_sha256", "")),
        str(expected.get("integration_lock_sha256", "")),
    )
    require(canonical_bytes(rebuilt) == canonical_bytes(expected), "registry closure differs")


RegistryPackageKey = tuple[str, str, str]


def parse_registry_lock_checksums(raw: bytes) -> dict[RegistryPackageKey, str]:
    """Parse the registry package identities Cargo actually locked.

    This deliberately accepts only Cargo's generated v4 lockfile spelling for
    identity-bearing fields.  A general TOML parser would admit aliases and
    representations that Cargo did not emit and would add another unpinned
    dependency to the direct-Xcode-Python transaction.
    """

    # @ref LLP 0143#initial-integration-input-approval — registry identities
    # come from the bounded dedicated lock, not optional Cargo metadata fields.
    require(isinstance(raw, bytes), "Cargo.lock: expected bytes")
    require(0 < len(raw) <= MAX_LOCK_BYTES, "Cargo.lock: invalid byte size")
    require(raw.endswith(b"\n"), "Cargo.lock: unterminated final line")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AcquisitionError(f"Cargo.lock: invalid UTF-8: {exc}") from exc
    require("\r" not in text and "\x00" not in text, "Cargo.lock: forbidden control byte")

    result: dict[RegistryPackageKey, str] = {}
    path_identities: set[tuple[str, str]] = set()
    current: dict[str, str] | None = None
    package_count = 0
    saw_version = False

    def finish_package() -> None:
        nonlocal current
        if current is None:
            return
        name = current.get("name")
        version = current.get("version")
        source = current.get("source")
        checksum = current.get("checksum")
        require(
            isinstance(name, str) and SAFE_NAME.fullmatch(name) is not None,
            "Cargo.lock package: missing or malformed name",
        )
        require(
            isinstance(version, str) and SAFE_VERSION.fullmatch(version) is not None,
            f"Cargo.lock package {name}: missing or malformed version",
        )
        if source is None:
            require(
                checksum is None,
                f"Cargo.lock package {name} {version}: path package has checksum",
            )
            path_identity = (name, version)
            require(
                path_identity not in path_identities,
                f"Cargo.lock: duplicate path package {name} {version}",
            )
            path_identities.add(path_identity)
        else:
            require(
                LOCK_SOURCE.fullmatch(source) is not None,
                f"Cargo.lock package {name} {version}: malformed source",
            )
            require(
                source.startswith("registry+"),
                f"Cargo.lock package {name} {version}: Git or unknown source is forbidden",
            )
            require(
                isinstance(checksum, str) and HEX_64.fullmatch(checksum) is not None,
                f"Cargo.lock registry package {name} {version}: missing or malformed checksum",
            )
            key = (name, version, source)
            require(key not in result, f"Cargo.lock: duplicate registry package {name} {version}")
            result[key] = checksum
        current = None

    for line_number, line in enumerate(text.splitlines(), 1):
        require(
            len(line.encode("utf-8")) <= MAX_LOCK_LINE_BYTES,
            f"Cargo.lock:{line_number}: line exceeds bound",
        )
        if line == "[[package]]":
            finish_package()
            package_count += 1
            require(package_count <= MAX_LOCK_PACKAGES, "Cargo.lock: too many packages")
            current = {}
            continue
        if current is None:
            if not line or line.startswith("#"):
                continue
            if line == "version = 4":
                require(not saw_version, "Cargo.lock: duplicate format version")
                saw_version = True
                continue
            raise AcquisitionError(f"Cargo.lock:{line_number}: unexpected top-level record")
        if not line or line.startswith("#"):
            continue
        candidate = LOCK_IDENTITY_ASSIGNMENT.fullmatch(line)
        if candidate is not None:
            field, value = candidate.groups()
            require(field not in current, f"Cargo.lock:{line_number}: duplicate {field}")
            require(value, f"Cargo.lock:{line_number}: empty {field}")
            current[field] = value
            continue
        if LOCK_IDENTITY_PREFIX.match(line):
            raise AcquisitionError(
                f"Cargo.lock:{line_number}: malformed package identity assignment"
            )
        require(
            not line.startswith("["),
            f"Cargo.lock:{line_number}: unexpected table inside package list",
        )

    finish_package()
    require(saw_version, "Cargo.lock: missing format version 4")
    require(package_count > 0, "Cargo.lock: no packages")
    return result


def reconcile_registry_package_checksums(
    metadata: Mapping[str, Any],
    locked: Mapping[RegistryPackageKey, str],
) -> dict[RegistryPackageKey, str]:
    """Bind metadata package identities to Cargo.lock checksum authority."""

    packages = metadata.get("packages")
    require(isinstance(packages, list), "Cargo metadata: packages must be an array")
    resolved: dict[RegistryPackageKey, str] = {}
    for package in packages:
        require(isinstance(package, dict), "Cargo metadata: package must be an object")
        source = package.get("source")
        if source is None:
            require(
                package.get("checksum") is None,
                "Cargo metadata: path package unexpectedly has a checksum",
            )
            continue
        require(isinstance(source, str) and source, "Cargo metadata: invalid package source")
        require(
            LOCK_SOURCE.fullmatch(source) is not None and source.startswith("registry+"),
            f"Cargo metadata: Git or unknown dependency source is forbidden: {source}",
        )
        name = validate_name(package.get("name"), "registry package name")
        version = package.get("version")
        require(
            isinstance(version, str) and SAFE_VERSION.fullmatch(version) is not None,
            f"registry package {name}: bad version",
        )
        key = (name, version, source)
        require(key not in resolved, f"Cargo metadata: duplicate registry package {name} {version}")
        require(key in locked, f"{name} {version}: registry package is absent from Cargo.lock")
        expected = locked[key]
        require(
            isinstance(expected, str) and HEX_64.fullmatch(expected) is not None,
            f"{name} {version}: Cargo.lock checksum authority is malformed",
        )
        metadata_checksum = package.get("checksum")
        require(
            metadata_checksum is None
            or (
                isinstance(metadata_checksum, str)
                and HEX_64.fullmatch(metadata_checksum) is not None
            ),
            f"{name} {version}: malformed Cargo metadata checksum",
        )
        require(
            metadata_checksum is None or metadata_checksum == expected,
            f"{name} {version}: Cargo metadata checksum differs from Cargo.lock",
        )
        resolved[key] = expected
    return resolved


def verify_vendor_packages(
    metadata: Mapping[str, Any],
    vendor_root: Path,
    locked: Mapping[RegistryPackageKey, str],
) -> None:
    reconcile_registry_package_checksums(metadata, locked)
    require(
        vendor_root.is_dir() and not vendor_root.is_symlink(),
        "vendor closure root is invalid",
    )
    records: list[tuple[str, str, str]] = []
    expected_directories: set[str] = set()
    expected_directory_casefolds: set[str] = set()
    for key, checksum in locked.items():
        require(
            isinstance(key, tuple)
            and len(key) == 3
            and all(isinstance(item, str) for item in key),
            "Cargo.lock checksum authority has malformed package identity",
        )
        name, version, source = key
        validate_name(name, "Cargo.lock registry package name")
        require(
            SAFE_VERSION.fullmatch(version) is not None,
            f"Cargo.lock registry package {name}: bad version",
        )
        require(
            LOCK_SOURCE.fullmatch(source) is not None and source.startswith("registry+"),
            f"Cargo.lock registry package {name}: bad source",
        )
        require(
            isinstance(checksum, str) and HEX_64.fullmatch(checksum) is not None,
            f"Cargo.lock registry package {name} {version}: bad checksum",
        )
        directory_name = f"{name}-{version}"
        require(
            directory_name not in expected_directories,
            f"{name} {version}: duplicate vendor directory identity",
        )
        # @ref LLP 0143#initial-integration-input-approval — vendor package
        # identities must remain unique on both case-sensitive and folded hosts.
        directory_casefold = directory_name.casefold()
        require(
            directory_casefold not in expected_directory_casefolds,
            f"{name} {version}: case-folded vendor directory collision",
        )
        expected_directories.add(directory_name)
        expected_directory_casefolds.add(directory_casefold)
        records.append((directory_name, name, checksum))

    actual_directories: set[str] = set()
    actual_directory_casefolds: set[str] = set()
    try:
        top_level = list(os.scandir(vendor_root))
    except OSError as exc:
        raise AcquisitionError(f"cannot enumerate vendor closure root: {exc}") from exc
    for entry in top_level:
        try:
            entry_metadata = entry.stat(follow_symlinks=False)
        except OSError as exc:
            raise AcquisitionError(f"cannot stat vendor closure entry {entry.path}: {exc}") from exc
        require(
            stat.S_ISDIR(entry_metadata.st_mode),
            f"vendor closure top-level entry is not a directory: {entry.path}",
        )
        require(entry.name not in actual_directories, "duplicate vendor top-level entry")
        entry_casefold = entry.name.casefold()
        require(
            entry_casefold not in actual_directory_casefolds,
            "case-folded vendor top-level entry collision",
        )
        actual_directories.add(entry.name)
        actual_directory_casefolds.add(entry_casefold)
    require(
        actual_directories == expected_directories,
        "vendor closure top-level package set differs from Cargo.lock",
    )

    for directory_name, name, checksum in records:
        directory = vendor_root / directory_name
        require(directory.is_dir() and not directory.is_symlink(), f"{name}: missing vendor directory")
        checksum_path = directory / ".cargo-checksum.json"
        raw = read_bounded_regular(checksum_path, 16 * 1024 * 1024, f"{name} checksum")

        # @ref LLP 0143#initial-integration-input-approval — duplicate JSON
        # names may not let the parser and checksum verifier see different bytes.
        def reject_duplicate_key(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            parsed: dict[str, Any] = {}
            for key, value in pairs:
                if key in parsed:
                    raise AcquisitionError(
                        f"{name}: duplicate .cargo-checksum.json key: {key}"
                    )
                parsed[key] = value
            return parsed

        try:
            record = json.loads(raw, object_pairs_hook=reject_duplicate_key)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AcquisitionError(f"{name}: invalid .cargo-checksum.json: {exc}") from exc
        require(isinstance(record, dict), f"{name}: checksum record must be an object")
        require(
            set(record) == {"files", "package"},
            f"{name}: checksum record keys differ from files/package",
        )
        require(record.get("package") == checksum, f"{name}: package checksum mismatch")
        files = record.get("files")
        require(isinstance(files, dict), f"{name}: checksum files must be an object")
        actual: set[str] = set()
        for root, directories, filenames in os.walk(directory, followlinks=False):
            root_path = Path(root)
            for child in directories:
                path = root_path / child
                require(not path.is_symlink(), f"{name}: symlink directory is forbidden: {path}")
            for child in filenames:
                path = root_path / child
                require(not path.is_symlink() and path.is_file(), f"{name}: non-regular file {path}")
                relative = path.relative_to(directory).as_posix()
                if relative == ".cargo-checksum.json":
                    continue
                actual.add(relative)
        require(actual == set(files), f"{name}: vendored file set differs from checksum record")
        for relative, expected_hash in files.items():
            require(
                isinstance(relative, str)
                and isinstance(expected_hash, str)
                and HEX_64.fullmatch(expected_hash),
                f"{name}: malformed file checksum",
            )
            validate_logical_relative(relative, f"{name} vendored path")
            require(
                sha256_file(directory / relative) == expected_hash,
                f"{name}: vendored file checksum mismatch: {relative}",
            )


def logical_package_source(source: Any, manifest_logical: str) -> str:
    if source is None:
        return f"path:{manifest_logical.rsplit('/', 1)[0]}"
    require(isinstance(source, str) and source, "Cargo metadata: invalid package source")
    require(
        source.startswith("registry+"),
        f"Cargo metadata: Git or unknown dependency source is forbidden: {source}",
    )
    return source


def package_logical_id(name: str, version: str, logical_source: str) -> str:
    return f"{name}@{version}::{logical_source}"


def checked_repository_manifest_identity(
    repository: GitRepository, manifest: Path, relative: str
) -> dict[str, str]:
    raw = read_bounded_regular(
        manifest, MAX_TEMPLATE_BYTES, f"{repository.label} dependency manifest"
    )
    blob = repository.blob_id(relative)
    require(
        git_blob_sha1(raw) == blob,
        f"{repository.label}: dependency manifest bytes differ from HEAD: {relative}",
    )
    return {"git_blob_sha1": blob, "sha256": sha256_bytes(raw)}


def prove_taffy(
    packages: Sequence[Mapping[str, Any]], expected_manifest: str = "<EXACT>/vendor/taffy/Cargo.toml"
) -> dict[str, str]:
    taffy = [package for package in packages if package.get("name") == "taffy"]
    require(len(taffy) == 1, "resolved graph must contain exactly one Taffy package")
    package = taffy[0]
    require(package.get("source") is None, "Taffy registry substitution is forbidden")
    require(package.get("manifest_path") == expected_manifest, "Taffy is not the pinned Exact path")
    require(package.get("version") == "0.9.2", "Taffy version differs from pinned vendor tree")
    return {
        "manifest_path": expected_manifest,
        "tree": TAFFY_TREE,
        "version": "0.9.2",
    }


def logical_path_reaches_gitlink(logical: str, token: str, relative: str) -> bool:
    prefix = f"{token}/{relative.rstrip('/')}"
    return logical == prefix or logical.startswith(prefix + "/")


def lexical_path_reaches_gitlink(
    path: Path, repository: GitRepository, gitlink_relative: str
) -> bool:
    normalized = Path(os.path.normpath(os.fspath(path)))
    gitlink = repository.root / gitlink_relative
    return normalized == gitlink or path_is_within(normalized, gitlink)


def source_reachability_files(
    *,
    path_package_roots: Sequence[Path],
    target_paths: Sequence[Path],
    repositories: Sequence[GitRepository],
) -> set[Path]:
    """Conservatively enumerate tracked build text for resolved path packages."""

    candidates: set[Path] = set(target_paths)
    for repository in repositories:
        for relative, (mode, _) in repository.tracked.items():
            if mode not in {"100644", "100755"}:
                continue
            candidate = repository.root / relative
            if candidate.suffix.lower() not in SOURCE_SCAN_SUFFIXES:
                continue
            if any(path_is_within(candidate, package_root) for package_root in path_package_roots):
                candidates.add(candidate)
    return candidates


def prove_gitlinks_unreachable(
    *,
    packages: Sequence[Mapping[str, Any]],
    path_package_roots: Sequence[Path],
    target_paths: Sequence[Path],
    target_selection: Mapping[str, Any],
    expose_repository: GitRepository,
    exact_repository: GitRepository,
) -> list[dict[str, Any]]:
    """Prove each admitted gitlink is absent from the resolved build source.

    @ref LLP 0143#fixed-exact-input — an uninitialized gitlink receives no
    credit merely because Cargo found no manifest below it.  The proof also
    binds every resolved package manifest and Cargo target, scans all tracked
    build-language files beneath resolved path-package roots, and resolves
    literal Rust include/path attributes. Dynamic paths remain fail-closed
    because any direct gitlink token in scanned build text is rejected.
    """

    selected_target_count = sum(len(package["targets"]) for package in packages)
    excluded_target_count = sum(
        len(package["declared_non_build_targets"]) for package in packages
    )
    require(
        target_selection.get("selected_target_count") == selected_target_count
        and target_selection.get("declared_non_build_target_count")
        == excluded_target_count,
        "target-selection counts differ from canonical packages",
    )
    selection_identity = target_selection.get("identity_sha256")
    require(
        isinstance(selection_identity, str)
        and HEX_64.fullmatch(selection_identity) is not None,
        "target-selection identity is invalid",
    )

    repositories = (expose_repository, exact_repository)
    source_files = source_reachability_files(
        path_package_roots=path_package_roots,
        target_paths=target_paths,
        repositories=repositories,
    )
    decoded: dict[Path, str] = {}
    pending = sorted(source_files)
    while pending:
        source = pending.pop()
        if source in decoded:
            continue
        if source.suffix.lower() not in SOURCE_SCAN_SUFFIXES:
            continue
        raw = read_bounded_regular(source, MAX_SOURCE_SCAN_BYTES, "build-reachability source")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise AcquisitionError(
                f"build-reachability source is not UTF-8: {source}"
            ) from exc
        decoded[source] = text
        for pattern in LITERAL_REACHABILITY_PATTERNS:
            for match in pattern.finditer(text):
                literal = match.group("path")
                require(
                    "\x00" not in literal and "\\" not in literal,
                    f"ambiguous literal source path is forbidden: {source}",
                )
                endpoint = (
                    Path(literal)
                    if Path(literal).is_absolute()
                    else Path(os.path.normpath(os.fspath(source.parent / literal)))
                )
                if endpoint.exists() and endpoint.is_file() and not endpoint.is_symlink():
                    if endpoint.suffix.lower() in SOURCE_SCAN_SUFFIXES and endpoint not in decoded:
                        pending.append(endpoint)

    proof: list[dict[str, Any]] = []
    token_by_repository = {
        expose_repository: "<EXPOSE>",
        exact_repository: "<EXACT>",
    }
    for repository in repositories:
        token = token_by_repository[repository]
        for gitlink in repository.gitlinks:
            relative = gitlink["path"]
            require(
                not any(
                    logical_path_reaches_gitlink(package["manifest_path"], token, relative)
                    or any(
                        logical_path_reaches_gitlink(target["src_path"], token, relative)
                        for target in package["targets"]
                    )
                    or any(
                        logical_path_reaches_gitlink(target["src_path"], token, relative)
                        for target in package["declared_non_build_targets"]
                    )
                    for package in packages
                ),
                f"resolved package manifest or declared target reaches gitlink {relative}",
            )
            direct_tokens = {
                relative,
                str(repository.root / relative),
            }
            literal_paths_checked = 0
            for source, text in decoded.items():
                require(
                    not any(token_text in text for token_text in direct_tokens),
                    f"build source text names unreachable gitlink {relative}: {source}",
                )
                for pattern in LITERAL_REACHABILITY_PATTERNS:
                    for match in pattern.finditer(text):
                        literal_paths_checked += 1
                        literal = match.group("path")
                        endpoint = (
                            Path(literal)
                            if Path(literal).is_absolute()
                            else Path(os.path.normpath(os.fspath(source.parent / literal)))
                        )
                        require(
                            not lexical_path_reaches_gitlink(endpoint, repository, relative),
                            f"literal source path reaches gitlink {relative}: {source}",
                        )
            proof.append(
                {
                    "checked_literal_paths": literal_paths_checked,
                    "checked_path_packages": len(path_package_roots),
                    "checked_source_files": len(decoded),
                    "checked_declared_non_build_targets": excluded_target_count,
                    "checked_selected_targets": selected_target_count,
                    "object": gitlink["object"],
                    "path": f"{token}/{relative}",
                    "proof": (
                        "uninitialized-empty-gitlink-and-no-resolved-manifest-"
                        "selected-or-declared-non-build-target-tracked-build-source-"
                        "token-or-literal-include-path-reaches-it"
                    ),
                    "target_selection_identity_sha256": selection_identity,
                }
            )
    proof.sort(key=lambda item: item["path"])
    return proof


def canonical_resolved_graph(
    metadata: Mapping[str, Any],
    *,
    registry_checksums: Mapping[RegistryPackageKey, str],
    roots: Sequence[tuple[str, Path]],
    expose_repository: GitRepository,
    exact_repository: GitRepository,
    integration_manifest: Path,
    template_blob: str,
    template_sha256: str,
) -> dict[str, Any]:
    packages_raw = metadata.get("packages")
    resolve = metadata.get("resolve")
    require(isinstance(packages_raw, list), "Cargo metadata: packages must be an array")
    require(isinstance(resolve, dict), "Cargo metadata: resolve must be an object")
    nodes_raw = resolve.get("nodes")
    require(isinstance(nodes_raw, list), "Cargo metadata: resolve.nodes must be an array")
    require(
        all(isinstance(raw, dict) for raw in packages_raw),
        "Cargo metadata: package must be an object",
    )
    root_id = resolve.get("root")
    require(isinstance(root_id, str) and root_id, "metadata root is missing")
    require(
        sum(raw.get("id") == root_id for raw in packages_raw) == 1,
        "metadata root must identify exactly one package",
    )
    resolved_registry_checksums = reconcile_registry_package_checksums(
        metadata, registry_checksums
    )
    vendor_roots = [root for token, root in roots if token == "<CLOSURE>"]
    require(len(vendor_roots) == 1, "canonical graph requires exactly one vendor root")
    vendor_root = canonical_existing_dir(vendor_roots[0], "canonical graph vendor root")

    packages: list[dict[str, Any]] = []
    cargo_to_logical: dict[str, str] = {}
    path_package_roots: list[Path] = []
    path_target_paths: list[Path] = []
    selected_target_count = 0
    excluded_target_count = 0
    for raw in packages_raw:
        cargo_id = raw.get("id")
        name = validate_name(raw.get("name"), "Cargo metadata package name")
        version = raw.get("version")
        manifest_path = raw.get("manifest_path")
        require(isinstance(cargo_id, str) and cargo_id, f"{name}: missing package ID")
        require(isinstance(version, str) and version, f"{name}: missing version")
        require(isinstance(manifest_path, str), f"{name}: missing manifest_path")
        manifest_physical = Path(manifest_path)
        source = raw.get("source")
        is_root = cargo_id == root_id
        registry_directory: Path | None = None
        if source is not None:
            require(
                SAFE_VERSION.fullmatch(version) is not None,
                f"{name}: registry version is malformed",
            )
            registry_directory = vendor_root / f"{name}-{version}"
            canonical_existing_dir(registry_directory, f"{name} vendor directory")
            expected_manifest = registry_directory / "Cargo.toml"
            require(
                manifest_physical == expected_manifest,
                f"{name}: registry manifest path differs from vendor identity",
            )
            require_canonical_regular_within(
                manifest_physical, registry_directory, f"{name} registry manifest"
            )
        manifest_logical = map_canonical_path(manifest_physical, roots, f"{name} manifest")
        if is_root:
            require(
                name == INTEGRATION_PACKAGE_NAME
                and source is None
                and manifest_physical == integration_manifest,
                "metadata root differs from the fixed integration package",
            )
        logical_source = logical_package_source(source, manifest_logical)
        logical_id = package_logical_id(name, version, logical_source)
        require(cargo_id not in cargo_to_logical, f"duplicate Cargo package ID: {cargo_id}")
        require(logical_id not in cargo_to_logical.values(), f"logical package collision: {logical_id}")
        cargo_to_logical[cargo_id] = logical_id

        declared_dependencies = raw.get("dependencies", [])
        require(
            isinstance(declared_dependencies, list),
            f"{name}: package dependencies must be an array",
        )
        for dependency_index, dependency in enumerate(declared_dependencies):
            require(
                isinstance(dependency, dict),
                f"{name}: dependency[{dependency_index}] is invalid",
            )
            require(
                dependency.get("artifact") in (None, [])
                and dependency.get("bindep_target") is None,
                f"{name}: artifact dependency is outside the fixed build selection",
            )

        targets_raw = raw.get("targets")
        require(isinstance(targets_raw, list) and targets_raw, f"{name}: targets missing")
        if is_root:
            # @ref LLP 0143#hermetic-integration-build — a root library or
            # custom-build can participate despite --bin, so admit only the
            # generated template's exact one-bin target surface.
            require(
                len(targets_raw) == 1,
                "integration root target surface differs from the fixed template",
            )
        targets: list[dict[str, Any]] = []
        declared_non_build_targets: list[dict[str, Any]] = []
        target_identities: set[tuple[str, tuple[str, ...]]] = set()
        root_bin_count = 0
        dependency_library_count = 0
        dependency_custom_build_count = 0
        package_root = (
            registry_directory if registry_directory is not None else manifest_physical.parent
        )
        for target_index, target in enumerate(targets_raw):
            require(isinstance(target, dict), f"{name}: target[{target_index}] is invalid")
            target_name = validate_name(
                target.get("name"), f"{name}: target[{target_index}] name"
            )
            src_path = target.get("src_path")
            kinds = target.get("kind")
            crate_types = target.get("crate_types")
            require(
                isinstance(src_path, str) and src_path.startswith("/"),
                f"{name}: target[{target_index}] src_path missing",
            )
            require(
                "\\" not in src_path
                and all(
                    component not in ("", ".", "..")
                    for component in src_path.split("/")[1:]
                )
                and all(
                    ord(character) >= 0x20 and character != "\x7f"
                    for character in src_path
                ),
                f"{name}: target[{target_index}] src_path is noncanonical",
            )
            require(
                isinstance(kinds, list)
                and kinds
                and all(isinstance(item, str) and item for item in kinds),
                f"{name}: target[{target_index}] kind missing",
            )
            require(
                isinstance(crate_types, list)
                and crate_types
                and all(isinstance(item, str) and item for item in crate_types),
                f"{name}: target[{target_index}] crate_types missing",
            )
            require(
                len(set(kinds)) == len(kinds)
                and len(set(crate_types)) == len(crate_types),
                f"{name}: target[{target_index}] repeats kind or crate type",
            )
            for kind in kinds:
                validate_name(kind, f"{name}: target[{target_index}] kind")
            for crate_type in crate_types:
                validate_name(crate_type, f"{name}: target[{target_index}] crate type")
            required_features_raw = target.get("required-features", [])
            require(
                isinstance(required_features_raw, list)
                and all(
                    isinstance(feature, str)
                    and feature
                    and "\\" not in feature
                    and all(
                        ord(character) >= 0x20 and character != "\x7f"
                        for character in feature
                    )
                    for feature in required_features_raw
                )
                and len(set(required_features_raw)) == len(required_features_raw),
                f"{name}: target[{target_index}] required-features is invalid",
            )

            kind_set = set(kinds)
            unknown_kinds = kind_set - (
                DEPENDENCY_LIBRARY_KINDS
                | DEPENDENCY_NON_BUILD_KINDS
                | {"custom-build"}
            )
            require(
                not unknown_kinds,
                f"{name}: target[{target_index}] has unknown kind",
            )
            active_kinds = kind_set & (DEPENDENCY_LIBRARY_KINDS | {"custom-build"})
            inactive_kinds = kind_set & DEPENDENCY_NON_BUILD_KINDS
            require(
                not (active_kinds and inactive_kinds),
                f"{name}: target[{target_index}] mixes active and inactive kinds",
            )
            if kind_set <= DEPENDENCY_LIBRARY_KINDS:
                role = "dependency-library"
            elif kind_set == {"custom-build"}:
                role = "dependency-custom-build"
            elif len(kind_set) == 1 and kind_set <= DEPENDENCY_NON_BUILD_KINDS:
                role = "declared-non-build"
            else:
                raise AcquisitionError(
                    f"{name}: target[{target_index}] has an invalid mixed kind"
                )

            selected = False
            exclusion_reason: str | None = None
            if is_root:
                if target_name == INTEGRATION_BIN_NAME and kind_set == {"bin"}:
                    selected = True
                    role = "root-bin"
                    root_bin_count += 1
                else:
                    exclusion_reason = "root-target-not-selected-by-fixed-bin"
            elif role == "dependency-library":
                selected = True
                dependency_library_count += 1
            elif role == "dependency-custom-build":
                selected = True
                dependency_custom_build_count += 1
            else:
                excluded_kind = next(iter(kind_set))
                exclusion_reason = (
                    f"dependency-{excluded_kind}-not-selected-by-fixed-build"
                )
            if not is_root:
                require(
                    (target_name == "build-script-build")
                    == (role == "dependency-custom-build"),
                    f"{name}: build-script target is reclassified",
                )

            target_physical = Path(src_path)
            sorted_kinds = sorted(kind_set)
            sorted_crate_types = sorted(set(crate_types))
            target_identity = (target_name, tuple(sorted_kinds))
            require(
                target_identity not in target_identities,
                f"{name}: duplicate Cargo target",
            )
            target_identities.add(target_identity)
            if selected:
                require(
                    not required_features_raw,
                    f"{name}: selected target requires feature flags",
                )
                if registry_directory is not None:
                    require_canonical_regular_within(
                        target_physical,
                        registry_directory,
                        f"{name} selected target[{target_index}]",
                    )
                else:
                    canonical_existing_file(
                        target_physical, f"{name} selected target[{target_index}]"
                    )
                target_logical = map_canonical_path(
                    target_physical, roots, f"{name} selected target[{target_index}]"
                )
                targets.append(
                    {
                        "build_role": role,
                        "crate_types": sorted_crate_types,
                        "kind": sorted_kinds,
                        "name": target_name,
                        "src_path": target_logical,
                    }
                )
                selected_target_count += 1
                if source is None:
                    path_target_paths.append(target_physical)
            else:
                require(
                    exclusion_reason is not None,
                    f"{name}: target[{target_index}] lacks an exclusion reason",
                )
                target_logical, source_present = map_declared_non_build_path(
                    target_physical,
                    package_root=package_root,
                    roots=roots,
                    label=f"{name} declared non-build target[{target_index}]",
                )
                declared_non_build_targets.append(
                    {
                        "crate_types": sorted_crate_types,
                        "kind": sorted_kinds,
                        "name": target_name,
                        "reason": exclusion_reason,
                        "required_features": sorted(required_features_raw),
                        "source_present": source_present,
                        "src_path": target_logical,
                    }
                )
                excluded_target_count += 1

        if is_root:
            require(
                root_bin_count == 1,
                "fixed integration root bin is missing or reclassified",
            )
        else:
            require(
                dependency_library_count == 1,
                f"{name}: dependency must expose exactly one selected library target",
            )
            require(
                dependency_custom_build_count <= 1,
                f"{name}: dependency has multiple custom-build targets",
            )
        targets.sort(
            key=lambda item: (
                item["name"],
                item["src_path"],
                canonical_bytes(item["kind"]),
                canonical_bytes(item["crate_types"]),
            )
        )
        declared_non_build_targets.sort(
            key=lambda item: (
                item["name"],
                item["src_path"],
                canonical_bytes(item["kind"]),
                canonical_bytes(item["crate_types"]),
                canonical_bytes(item["required_features"]),
                item["reason"],
            )
        )
        if source is None:
            path_package_roots.append(manifest_physical.parent)

        if manifest_logical.startswith("<EXACT>/"):
            relative = manifest_physical.relative_to(exact_repository.root).as_posix()
            manifest_identity: dict[str, Any] = checked_repository_manifest_identity(
                exact_repository, manifest_physical, relative
            )
            repository = {
                "commit": EXACT_COMMIT,
                "name": "Exact",
                "tree": EXACT_TREE,
            }
        elif manifest_logical.startswith("<EXPOSE>/"):
            relative = manifest_physical.relative_to(expose_repository.root).as_posix()
            manifest_identity = checked_repository_manifest_identity(
                expose_repository, manifest_physical, relative
            )
            repository = {
                "commit": expose_repository.commit,
                "name": "Expose",
                "tree": expose_repository.tree,
            }
        elif manifest_physical == integration_manifest:
            manifest_identity = {
                "git_blob_sha1": template_blob,
                "sha256": template_sha256,
                "identity_basis": "canonical-template",
            }
            repository = None
        else:
            require(
                manifest_logical.startswith("<CLOSURE>/"),
                f"{name}: path package is outside source roots",
            )
            manifest_identity = {"sha256": sha256_file(manifest_physical)}
            repository = None

        if source is not None:
            checksum = resolved_registry_checksums[(name, version, source)]
        else:
            checksum = raw.get("checksum")
            require(checksum is None, f"{name}: path package unexpectedly has a checksum")
        record: dict[str, Any] = {
            "checksum": checksum,
            "declared_non_build_targets": declared_non_build_targets,
            "id": logical_id,
            "manifest": manifest_identity,
            "manifest_path": manifest_logical,
            "name": name,
            "source": source,
            "targets": targets,
            "version": version,
        }
        if repository is not None:
            record["repository"] = repository
        packages.append(record)

    package_ids = set(cargo_to_logical)
    node_ids: set[str] = set()
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    for raw in nodes_raw:
        require(isinstance(raw, dict), "Cargo metadata: resolve node must be an object")
        cargo_id = raw.get("id")
        require(isinstance(cargo_id, str) and cargo_id in cargo_to_logical, "unknown resolve node")
        require(cargo_id not in node_ids, f"duplicate resolve node: {cargo_id}")
        node_ids.add(cargo_id)
        features = raw.get("features")
        require(
            isinstance(features, list) and all(isinstance(item, str) for item in features),
            f"{cargo_id}: invalid feature list",
        )
        nodes.append({"features": sorted(set(features)), "id": cargo_to_logical[cargo_id]})
        dependencies = raw.get("deps")
        require(isinstance(dependencies, list), f"{cargo_id}: metadata deps are required")
        for dependency in dependencies:
            require(isinstance(dependency, dict), f"{cargo_id}: dependency must be an object")
            target = dependency.get("pkg")
            name = dependency.get("name")
            kinds_raw = dependency.get("dep_kinds")
            require(
                isinstance(target, str) and target in cargo_to_logical,
                f"{cargo_id}: dependency references unknown package",
            )
            validate_name(name, f"{cargo_id} dependency name")
            require(isinstance(kinds_raw, list) and kinds_raw, f"{cargo_id}: missing dep_kinds")
            kinds: list[dict[str, Any]] = []
            for kind in kinds_raw:
                require(isinstance(kind, dict), f"{cargo_id}: invalid dependency kind")
                kind_name = kind.get("kind")
                target_expression = kind.get("target")
                require(
                    kind_name is None or isinstance(kind_name, str),
                    f"{cargo_id}: invalid dependency kind name",
                )
                require(
                    target_expression is None or isinstance(target_expression, str),
                    f"{cargo_id}: invalid target expression",
                )
                kinds.append({"kind": kind_name, "target": target_expression})
            kinds.sort(key=lambda item: (item["kind"] or "", item["target"] or ""))
            edges.append(
                {
                    "from": cargo_to_logical[cargo_id],
                    "kinds": kinds,
                    "name": name,
                    "to": cargo_to_logical[target],
                }
            )
    require(node_ids == package_ids, "Cargo metadata package/node sets differ")

    packages.sort(key=lambda item: item["id"])
    nodes.sort(key=lambda item: item["id"])
    edges.sort(
        key=lambda item: (
            item["from"],
            item["name"],
            item["to"],
            canonical_bytes(item["kinds"]),
        )
    )
    taffy = prove_taffy(packages)

    target_selection_base = fixed_target_selection()
    target_selection: dict[str, Any] = {
        **target_selection_base,
        "declared_non_build_target_count": excluded_target_count,
        "identity_sha256": sha256_bytes(canonical_bytes(target_selection_base)),
        "selected_target_count": selected_target_count,
    }
    unreachable_gitlinks = prove_gitlinks_unreachable(
        packages=packages,
        path_package_roots=sorted(set(path_package_roots)),
        target_paths=sorted(set(path_target_paths)),
        target_selection=target_selection,
        expose_repository=expose_repository,
        exact_repository=exact_repository,
    )

    require(root_id in cargo_to_logical, "metadata root package was not admitted")
    return {
        "edges": edges,
        "exact": {"commit": EXACT_COMMIT, "tree": EXACT_TREE},
        "format": FORMAT_GRAPH,
        "nodes": nodes,
        "packages": packages,
        "root": cargo_to_logical[root_id],
        "taffy": taffy,
        "target_selection": target_selection,
        "unreachable_gitlinks": unreachable_gitlinks,
    }


def native_pointer_path(cas_root: Path, pointer: str) -> Path:
    prefix = "cas://native-toolchain/sha256/"
    require(pointer.startswith(prefix), "native host manifest: invalid storage pointer")
    digest = pointer[len(prefix) :]
    require(HEX_64.fullmatch(digest) is not None, "native host manifest: invalid digest")
    return cas_root / "native-toolchain" / "sha256" / digest / "manifest.v1.json"


def _validate_host_manifest_schema_only(
    path: Path, native_cas_root: Path
) -> tuple[dict[str, Any], bytes]:
    """Legacy unit-level schema parser; never an acquisition authority.

    The transaction path must use ``consume_bound_host_manifest``, which also
    binds the exact capture spec and reconstructs every logical symlink chain
    through the capture producer's shared verifier.
    """

    value, raw = read_canonical_json(path, MAX_HOST_MANIFEST_BYTES, "native host manifest")
    require(isinstance(value, dict), "native host manifest: expected object")
    require(
        set(value)
        == {
            "capture_program_sha256",
            "capture_spec_sha256",
            "closure",
            "deployment_target",
            "format",
            "host_id",
            "native_link_inputs",
            "roots",
            "target_triple",
            "tools",
        },
        "native host manifest: missing or unknown field",
    )
    require(value.get("format") == FORMAT_NATIVE_HOST, "native host manifest: bad format")
    require(
        isinstance(value.get("capture_program_sha256"), str)
        and HEX_64.fullmatch(value["capture_program_sha256"]),
        "native host manifest: bad capture program SHA-256",
    )
    require(
        isinstance(value.get("capture_spec_sha256"), str)
        and HEX_64.fullmatch(value["capture_spec_sha256"]),
        "native host manifest: bad capture spec SHA-256",
    )
    host_id = validate_name(value.get("host_id"), "native host manifest host_id")
    target = validate_name(value.get("target_triple"), "native host manifest target_triple")
    require(
        isinstance(value.get("deployment_target"), str) and value["deployment_target"],
        "native host manifest: bad deployment",
    )
    roots = value.get("roots")
    require(isinstance(roots, dict) and roots, "native host manifest: roots missing")
    for name, raw_root in roots.items():
        validate_name(name, "native host manifest root name")
        require(
            isinstance(raw_root, str)
            and Path(raw_root).is_absolute()
            and os.path.normpath(raw_root) == raw_root,
            f"native host manifest root {name}: noncanonical absolute path",
        )
    tools = value.get("tools")
    require(isinstance(tools, list) and tools, "native host manifest: tools missing")
    tool_names: list[str] = []
    for index, tool in enumerate(tools):
        require(isinstance(tool, dict), f"native host manifest tools[{index}]: expected object")
        require(
            set(tool)
            == {
                "declared_entry",
                "declared_path",
                "name",
                "resolved_entry",
                "sha256",
                "version_args",
                "version_exit",
                "version_output",
            },
            f"native host manifest tools[{index}]: missing or unknown field",
        )
        name = validate_name(tool["name"], f"native host manifest tools[{index}].name")
        require(
            isinstance(tool["sha256"], str) and HEX_64.fullmatch(tool["sha256"]),
            f"native host manifest tool {name}: bad SHA-256",
        )
        require(
            isinstance(tool["declared_path"], str) and Path(tool["declared_path"]).is_absolute(),
            f"native host manifest tool {name}: bad declared path",
        )
        require(
            isinstance(tool["declared_entry"], str)
            and isinstance(tool["resolved_entry"], str),
            f"native host manifest tool {name}: bad manifest entry",
        )
        require(
            isinstance(tool["version_args"], list)
            and all(isinstance(item, str) for item in tool["version_args"])
            and isinstance(tool["version_exit"], int)
            and not isinstance(tool["version_exit"], bool)
            and 0 <= tool["version_exit"] <= 255
            and isinstance(tool["version_output"], str),
            f"native host manifest tool {name}: bad version evidence",
        )
        tool_names.append(name)
    require(
        tool_names == sorted(set(tool_names))
        and REQUIRED_NATIVE_TOOL_ROLES <= set(tool_names)
        and set(tool_names) <= REQUIRED_NATIVE_TOOL_ROLES | OPTIONAL_NATIVE_TOOL_ROLES,
        "native host manifest: invalid required/optional tool roles or ordering",
    )
    closure = value.get("closure")
    require(isinstance(closure, dict), "native host manifest: closure missing")
    require(
        set(closure) == {"byte_size", "format", "sha256", "storage_pointer"},
        "native host manifest: invalid closure fields",
    )
    require(closure.get("format") == FORMAT_NATIVE_CLOSURE, "native host manifest: bad closure format")
    digest = closure.get("sha256")
    size = closure.get("byte_size")
    pointer = closure.get("storage_pointer")
    require(isinstance(digest, str) and HEX_64.fullmatch(digest), "native closure: bad SHA-256")
    require(isinstance(size, int) and size > 0, "native closure: bad byte size")
    require(isinstance(pointer, str), "native closure: storage pointer missing")
    require(
        pointer == f"cas://native-toolchain/sha256/{digest}",
        "native closure: pointer digest differs from closure SHA-256",
    )
    closure_path = canonical_existing_file(
        native_pointer_path(native_cas_root, pointer), f"native closure {host_id}"
    )
    closure_value, closure_raw = read_canonical_json(
        closure_path, MAX_NATIVE_CLOSURE_BYTES, f"native closure {host_id}"
    )
    require(len(closure_raw) == size, f"native closure {host_id}: byte size differs")
    require(sha256_bytes(closure_raw) == digest, f"native closure {host_id}: SHA-256 differs")
    require(
        isinstance(closure_value, dict)
        and closure_value.get("format") == FORMAT_NATIVE_CLOSURE
        and closure_value.get("host_id") == host_id
        and closure_value.get("target_triple") == target,
        f"native closure {host_id}: identity differs",
    )
    require(
        set(closure_value)
        == {
            "allowed_cross_root_symlinks",
            "deployment_target",
            "entries",
            "format",
            "host_id",
            "roots",
            "target_triple",
        },
        f"native closure {host_id}: missing or unknown field",
    )
    require(
        closure_value["deployment_target"] == value["deployment_target"]
        and closure_value["roots"] == roots,
        f"native closure {host_id}: roots/deployment differ from host manifest",
    )
    entries = closure_value.get("entries")
    require(isinstance(entries, list) and entries, f"native closure {host_id}: entries missing")
    by_reference: dict[str, Mapping[str, Any]] = {}
    order: list[tuple[str, str]] = []
    for index, entry in enumerate(entries):
        require(isinstance(entry, dict), f"native closure {host_id} entries[{index}]: bad entry")
        entry_type = entry.get("type")
        expected_fields = {"mode", "path", "root", "type"}
        if entry_type == "regular":
            expected_fields |= {"sha256", "size"}
        elif entry_type == "symlink":
            expected_fields |= {"target"}
        else:
            require(entry_type == "directory", f"native closure {host_id}: bad entry type")
        require(
            set(entry) == expected_fields,
            f"native closure {host_id} entries[{index}]: invalid fields",
        )
        root_name = validate_name(entry.get("root"), f"native closure {host_id} entry root")
        require(root_name in roots, f"native closure {host_id}: unknown entry root")
        entry_path = entry.get("path")
        require(isinstance(entry_path, str), f"native closure {host_id}: bad entry path")
        if entry_path != ".":
            validate_logical_relative(entry_path, f"native closure {host_id} entry path")
        require(
            isinstance(entry.get("mode"), int) and not isinstance(entry["mode"], bool),
            f"native closure {host_id}: bad entry mode",
        )
        if entry_type == "regular":
            require(
                isinstance(entry["sha256"], str)
                and HEX_64.fullmatch(entry["sha256"])
                and isinstance(entry["size"], int)
                and not isinstance(entry["size"], bool)
                and entry["size"] >= 0,
                f"native closure {host_id}: bad regular identity",
            )
        elif entry_type == "symlink":
            require(
                isinstance(entry["target"], str)
                and entry["target"]
                and not Path(entry["target"]).is_absolute(),
                f"native closure {host_id}: bad symlink target",
            )
        reference = f"{root_name}:{entry_path}"
        require(reference not in by_reference, f"native closure {host_id}: duplicate entry")
        by_reference[reference] = entry
        order.append((root_name, entry_path))
    require(order == sorted(order), f"native closure {host_id}: entries are not sorted")
    for tool in tools:
        declared = tool["declared_entry"]
        resolved = tool["resolved_entry"]
        require(
            declared in by_reference
            and resolved in by_reference
            and by_reference[resolved].get("type") == "regular"
            and by_reference[resolved].get("sha256") == tool["sha256"],
            f"native host manifest tool {tool['name']}: closure identity differs",
        )

    link_inputs = value.get("native_link_inputs")
    require(
        isinstance(link_inputs, list) and link_inputs,
        "native host manifest: native_link_inputs missing",
    )
    declared_order: list[str] = []
    for index, record in enumerate(link_inputs):
        require(
            isinstance(record, dict)
            and set(record) == {"declared_entry", "identities", "resolved_entry"},
            f"native host manifest native_link_inputs[{index}]: invalid fields",
        )
        declared = record["declared_entry"]
        resolved = record["resolved_entry"]
        identities = record["identities"]
        require(
            isinstance(declared, str)
            and isinstance(resolved, str)
            and declared in by_reference
            and resolved in by_reference
            and by_reference[resolved].get("type") == "regular",
            f"native host manifest native_link_inputs[{index}]: invalid endpoints",
        )
        require(
            isinstance(identities, list) and identities,
            f"native host manifest native_link_inputs[{index}]: identities missing",
        )
        identity_refs: list[str] = []
        for identity in identities:
            require(isinstance(identity, dict), "native link identity must be an object")
            reference = identity.get("entry")
            require(
                isinstance(reference, str) and reference in by_reference,
                "native link identity references unknown closure entry",
            )
            closure_entry = by_reference[reference]
            expected_identity: dict[str, Any] = {
                "entry": reference,
                "mode": closure_entry["mode"],
                "type": closure_entry["type"],
            }
            if closure_entry["type"] == "regular":
                expected_identity.update(
                    {"sha256": closure_entry["sha256"], "size": closure_entry["size"]}
                )
            elif closure_entry["type"] == "symlink":
                expected_identity["target"] = closure_entry["target"]
            require(identity == expected_identity, "native link identity differs from closure")
            identity_refs.append(reference)
        require(
            identity_refs[0] == declared and identity_refs[-1] == resolved,
            "native link identity endpoints differ",
        )
        declared_order.append(declared)
    require(
        declared_order == sorted(set(declared_order)),
        "native host manifest native_link_inputs are not sorted and unique",
    )
    return value, raw


def consume_bound_host_manifest(
    path: Path,
    native_cas_root: Path,
    capture_spec: Path,
    capture_program_sha256: str,
) -> tuple[dict[str, Any], bytes]:
    """Use the capture producer's full logical verifier on transferred bytes."""

    # @ref LLP 0143#hermetic-integration-build — acquisition binds the exact
    # capture spec and reconstructs every manifested symlink chain.
    module = capture_toolchain_module()
    try:
        host, raw, _, _ = module.validate_capture_artifacts(
            capture_spec,
            path,
            native_cas_root,
            expected_capture_program_sha256=capture_program_sha256,
            require_physical_roots=False,
        )
    except (module.CaptureError, OSError) as exc:
        raise AcquisitionError(f"native capture verification failed: {exc}") from exc
    require(isinstance(host, dict), "native capture verifier returned invalid host")
    return host, raw


def require_pinned_rust_release(host: Mapping[str, Any]) -> None:
    # @ref LLP 0143#hermetic-integration-build — executable hashes alone do
    # not establish the Plan's required Rust 1.93.1 release.
    tools = {
        item.get("name"): item
        for item in host.get("tools", [])
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    for name in ("cargo", "rustc"):
        tool = tools.get(name)
        require(isinstance(tool, dict), f"native host manifest: {name} missing")
        output = tool.get("version_output")
        require(isinstance(output, str), f"native host manifest: {name} version missing")
        lines = output.splitlines()
        require(
            bool(lines)
            and lines[0].startswith(f"{name} {PINNED_RUST_RELEASE} ")
            and f"release: {PINNED_RUST_RELEASE}" in lines,
            f"native host manifest: {name} is not pinned release {PINNED_RUST_RELEASE}",
        )


def source_replacement_config(vendor: Path) -> bytes:
    return (
        "[source.crates-io]\n"
        'replace-with = "llp0143-vendor"\n\n'
        "[source.llp0143-vendor]\n"
        f'directory = "{toml_string_fragment(str(vendor))}"\n\n'
        "[net]\n"
        "offline = true\n"
    ).encode("utf-8")


def reject_ambient_cargo_configs(workspace: Path) -> None:
    """Cargo searches every ancestor; none may supply acquisition policy."""

    current = workspace.parent
    while True:
        for name in (".cargo/config", ".cargo/config.toml"):
            candidate = current / name
            require(
                not candidate.exists() and not candidate.is_symlink(),
                f"ambient Cargo configuration is forbidden: {candidate}",
            )
        if current.parent == current:
            break
        current = current.parent


def write_file_durable(path: Path, value: bytes, mode: int = 0o644) -> None:
    require(path.is_absolute(), f"durable output path is not absolute: {path}")
    require(path.parent.is_dir() and not path.parent.is_symlink(), f"unsafe output parent: {path.parent}")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb") as destination:
            destination.write(value)
            destination.flush()
            os.fsync(destination.fileno())
    except BaseException:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        raise


def publish_files(output: Path, artifacts: Mapping[str, bytes]) -> list[Path]:
    destinations: list[tuple[str, Path]] = []
    for relative in artifacts:
        validate_logical_relative(relative, "output artifact path")
        destination = output / relative
        require(not destination.exists() and not destination.is_symlink(), f"output exists: {destination}")
        destinations.append((relative, destination))
    published: list[Path] = []
    try:
        # input.lock carries the terminal status and is always the commit marker.
        ordered = sorted(destinations, key=lambda item: (item[0] == "input.lock", item[0]))
        for relative, destination in ordered:
            parent_relative = destination.parent.relative_to(output).as_posix()
            ensure_safe_subdirectory(output, parent_relative)
            descriptor, temporary_name = tempfile.mkstemp(
                prefix=f".{destination.name}.", dir=str(destination.parent)
            )
            temporary = Path(temporary_name)
            try:
                with os.fdopen(descriptor, "wb") as stream:
                    stream.write(artifacts[relative])
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary, destination)
                published.append(destination)
            except BaseException:
                try:
                    temporary.unlink()
                except FileNotFoundError:
                    pass
                raise
        return published
    except BaseException:
        for destination in reversed(published):
            try:
                destination.unlink()
            except FileNotFoundError:
                pass
        raise


def publish_cargo_cas(
    cas_root: Path,
    vendor: Path,
    closure: Mapping[str, Any],
) -> tuple[str, bool]:
    manifest_bytes = canonical_bytes(closure)
    digest = sha256_bytes(manifest_bytes)
    pointer = f"cas://cargo/sha256/{digest}"
    parent = ensure_safe_subdirectory(cas_root, "cargo/sha256")
    destination = parent / digest
    require(not destination.is_symlink(), "Cargo CAS digest path is a symlink")
    if destination.exists():
        require(destination.is_dir() and not destination.is_symlink(), "Cargo CAS entry is invalid")
        existing = read_bounded_regular(
            destination / "manifest.v1.json", MAX_METADATA_BYTES, "existing Cargo CAS manifest"
        )
        require(existing == manifest_bytes, "Cargo CAS collision or corrupt manifest")
        verify_registry_closure(destination / "vendor", closure)
        return pointer, False

    staging = Path(tempfile.mkdtemp(prefix=f".{digest}.", dir=str(parent)))
    try:
        shutil.copytree(vendor, staging / "vendor", copy_function=shutil.copy2)
        verify_registry_closure(staging / "vendor", closure)
        write_file_durable(staging / "manifest.v1.json", manifest_bytes)
        try:
            os.rename(staging, destination)
        except FileExistsError:
            shutil.rmtree(staging)
            existing = read_bounded_regular(
                destination / "manifest.v1.json", MAX_METADATA_BYTES, "raced Cargo CAS manifest"
            )
            require(existing == manifest_bytes, "Cargo CAS race produced different bytes")
            verify_registry_closure(destination / "vendor", closure)
            return pointer, False
        return pointer, True
    except BaseException:
        if staging.exists():
            shutil.rmtree(staging)
        raise


def remove_created_cas(cas_root: Path, pointer: str) -> None:
    prefix = "cas://cargo/sha256/"
    if not pointer.startswith(prefix):
        return
    digest = pointer[len(prefix) :]
    if HEX_64.fullmatch(digest):
        destination = cas_root / "cargo" / "sha256" / digest
        if destination.is_dir() and not destination.is_symlink():
            shutil.rmtree(destination)


def acquire(options: argparse.Namespace) -> dict[str, Any]:
    reject_injection_environment(os.environ)
    expose_root = canonical_existing_dir(options.expose_root, "Expose root")
    exact_root = canonical_existing_dir(options.exact_root, "Exact root")
    output = canonical_existing_dir(options.output_dir, "output directory")
    workspace_parent = canonical_existing_dir(options.workspace_parent, "workspace parent")
    cas_root = canonical_existing_dir(options.cas_root, "Cargo CAS root")
    native_cas_root = canonical_existing_dir(options.native_cas_root, "native CAS root")
    git = canonical_existing_file(options.git, "Git executable", executable=True)
    cargo = canonical_existing_file(options.cargo, "Cargo executable", executable=True)
    rustc = canonical_existing_file(options.rustc, "rustc executable", executable=True)
    wrapper = canonical_existing_file(options.rustc_wrapper, "rustc query wrapper", executable=True)
    try:
        python_path = Path(sys.executable).resolve(strict=True)
    except OSError as exc:
        raise AcquisitionError(f"cannot resolve acquisition Python interpreter: {exc}") from exc
    python_interpreter = canonical_existing_file(
        python_path, "acquisition Python interpreter", executable=True
    )
    template_path = canonical_existing_file(options.template, "integration template")
    expected_wrapper = expose_root / "tools" / "exact-native-host" / "rustc_query_wrapper.py"
    require(wrapper == expected_wrapper, "RUSTC_WRAPPER is not the checked-in query-only wrapper")
    require(path_is_within(template_path, expose_root), "integration template is outside Expose")
    require(path_is_within(output, expose_root), "output directory is outside Expose")
    require(not paths_overlap(expose_root, exact_root), "Expose and Exact roots overlap")
    for external_label, external in (
        ("workspace parent", workspace_parent),
        ("Cargo CAS", cas_root),
        ("native CAS", native_cas_root),
    ):
        require(
            not paths_overlap(external, expose_root) and not paths_overlap(external, exact_root),
            f"{external_label} overlaps a source root",
        )

    expose_repository = GitRepository(git, expose_root, "Expose")
    exact_repository = GitRepository(git, exact_root, "Exact")
    expose_repository.admit()
    exact_repository.admit(
        expected_commit=EXACT_COMMIT,
        expected_tree=EXACT_TREE,
        allowed_gitlinks={"vendor/ibex"},
    )
    exact_lock = exact_repository.command("show", "HEAD:Cargo.lock", maximum=MAX_LOCK_BYTES)
    require(sha256_bytes(exact_lock) == EXACT_LOCK_SHA256, "Exact Cargo.lock SHA-256 differs")
    taffy_tree = exact_repository.text("rev-parse", "HEAD:vendor/taffy")
    require(taffy_tree == TAFFY_TREE, "Exact vendored Taffy tree differs")

    template = read_bounded_regular(template_path, MAX_TEMPLATE_BYTES, "integration template")
    template_relative = template_path.relative_to(expose_root).as_posix()
    template_blob = expose_repository.blob_id(template_relative)
    require(
        git_blob_sha1(template) == template_blob,
        "integration template bytes differ from admitted Expose blob",
    )
    template_sha256 = sha256_bytes(template)
    wrapper_source = read_bounded_regular(
        wrapper, MAX_TEMPLATE_BYTES, "rustc query wrapper source"
    )
    wrapper_relative = wrapper.relative_to(expose_root).as_posix()
    require(
        git_blob_sha1(wrapper_source) == expose_repository.blob_id(wrapper_relative),
        "rustc query wrapper bytes differ from admitted Expose blob",
    )

    require(len(options.host_manifest) == 2, "exactly two native host manifests are required")
    capture_program = expose_root / "tools" / "exact-native-host" / "capture_toolchain.py"
    capture_program_sha256 = sha256_file(capture_program)
    spec_directory = expose_root / "tools" / "exact-native-host" / "native-toolchain-specs"
    require(
        spec_directory.is_dir() and not spec_directory.is_symlink(),
        "checked-in native-toolchain spec directory is missing",
    )
    specs_by_hash: dict[str, Path] = {}
    for spec_path in sorted(spec_directory.iterdir()):
        if not spec_path.is_file() or spec_path.is_symlink() or spec_path.suffix != ".json":
            continue
        digest = sha256_file(spec_path)
        require(digest not in specs_by_hash, "duplicate native-toolchain capture spec bytes")
        specs_by_hash[digest] = spec_path
    require(specs_by_hash, "no checked-in native-toolchain capture specs")

    host_inputs: list[tuple[dict[str, Any], bytes]] = []
    host_ids: set[str] = set()
    targets: set[str] = set()
    for path in options.host_manifest:
        canonical = canonical_existing_file(path, "native host manifest")
        preliminary, _ = read_canonical_json(
            canonical, MAX_HOST_MANIFEST_BYTES, "native host manifest"
        )
        require(isinstance(preliminary, dict), "native host manifest: expected object")
        spec_hash = preliminary.get("capture_spec_sha256")
        require(
            isinstance(spec_hash, str) and spec_hash in specs_by_hash,
            "native host manifest capture spec is not checked in",
        )
        host, raw = consume_bound_host_manifest(
            canonical,
            native_cas_root,
            specs_by_hash[spec_hash],
            capture_program_sha256,
        )
        require_pinned_rust_release(host)
        require(host["host_id"] not in host_ids, "duplicate native host ID")
        require(host["target_triple"] not in targets, "duplicate native target triple")
        host_ids.add(host["host_id"])
        targets.add(host["target_triple"])
        host_inputs.append((host, raw))
    require(
        sum(target.endswith("-apple-darwin") for target in targets) == 1,
        "one Apple Darwin native host manifest is required",
    )
    require(
        sum("-unknown-linux-" in target for target in targets) == 1,
        "one Linux native host manifest is required",
    )
    cargo_sha256 = sha256_file(cargo)
    rustc_sha256 = sha256_file(rustc)
    toolchain_matches = []
    for host, _ in host_inputs:
        tools = {
            item.get("name"): item
            for item in host["tools"]
            if isinstance(item, dict) and isinstance(item.get("name"), str)
        }
        if (
            isinstance(tools.get("cargo"), dict)
            and tools["cargo"].get("sha256") == cargo_sha256
            and isinstance(tools.get("rustc"), dict)
            and tools["rustc"].get("sha256") == rustc_sha256
        ):
            toolchain_matches.append(host["host_id"])
    require(
        len(toolchain_matches) == 1,
        "Cargo and rustc must match exactly one captured native host manifest",
    )
    planned_outputs = ["Cargo.lock", "input.lock", "resolved-graph.v1.json"] + [
        f"native-toolchains/{host['host_id']}.v1.json" for host, _ in host_inputs
    ]
    for relative in planned_outputs:
        destination = output / relative
        require(
            not destination.exists() and not destination.is_symlink(),
            f"one-shot output already exists: {destination}",
        )

    artifacts: dict[str, bytes] = {}
    pointer = ""
    cas_created = False
    with tempfile.TemporaryDirectory(prefix="llp0143-acquire-", dir=str(workspace_parent)) as temp:
        integration = Path(temp).resolve(strict=True)
        workspace = integration / "workspace"
        cargo_home = integration / "cargo-home"
        target = integration / "target"
        temporary = integration / "tmp"
        vendor = integration / "closure" / "vendor"
        home = integration / "home"
        for directory in (workspace, cargo_home, target, temporary, home):
            directory.mkdir(parents=True)
        reject_ambient_cargo_configs(workspace)
        manifest = workspace / "Cargo.toml"
        write_file_durable(manifest, render_template(template, expose_root, exact_root))
        generated_wrapper = integration / "rustc-query-wrapper"
        write_file_durable(
            generated_wrapper,
            render_fixed_interpreter_script(wrapper_source, python_interpreter),
            mode=0o755,
        )

        base_environment = {
            "CARGO_CACHE_RUSTC_INFO": "0",
            "CARGO_HOME": str(cargo_home),
            "CARGO_TARGET_DIR": str(target),
            "CARGO_TERM_COLOR": "never",
            "HOME": str(home),
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_NOSYSTEM": "1",
            "LANG": "C",
            "LC_ALL": "C",
            "PATH": "",
            "PYTHONDONTWRITEBYTECODE": "1",
            "RUSTC": str(rustc),
            "RUSTC_WRAPPER": str(generated_wrapper),
            "TEMP": str(temporary),
            "TMP": str(temporary),
            "TMPDIR": str(temporary),
            "TZ": "UTC",
        }
        runner = CargoRunner(cargo, workspace, manifest, vendor, base_environment, target)
        runner.generate_lockfile()
        lock = read_bounded_regular(workspace / "Cargo.lock", MAX_LOCK_BYTES, "integration lock")
        integration_lock_sha256 = sha256_bytes(lock)
        registry_checksums = parse_registry_lock_checksums(lock)
        runner.vendor_dependencies()
        require(vendor.is_dir() and not vendor.is_symlink(), "Cargo vendor did not create closure")
        config_dir = workspace / ".cargo"
        config_dir.mkdir()
        write_file_durable(config_dir / "config.toml", source_replacement_config(vendor))
        metadata_raw = runner.metadata()
        require(
            read_bounded_regular(workspace / "Cargo.lock", MAX_LOCK_BYTES, "integration lock")
            == lock,
            "Cargo mutated the dedicated lock after generation",
        )
        try:
            metadata = json.loads(metadata_raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AcquisitionError(f"Cargo metadata is invalid JSON: {exc}") from exc
        require(isinstance(metadata, dict), "Cargo metadata must be an object")
        # Cargo had read access to both path trees.  Re-attest before any
        # acquired byte is accepted or published.
        expose_repository.admit()
        exact_repository.admit(
            expected_commit=EXACT_COMMIT,
            expected_tree=EXACT_TREE,
            allowed_gitlinks={"vendor/ibex"},
        )
        require(
            sha256_bytes(exact_repository.command("show", "HEAD:Cargo.lock", maximum=MAX_LOCK_BYTES))
            == EXACT_LOCK_SHA256,
            "Exact Cargo.lock changed during acquisition",
        )
        require(
            exact_repository.text("rev-parse", "HEAD:vendor/taffy") == TAFFY_TREE,
            "Exact Taffy tree changed during acquisition",
        )
        verify_vendor_packages(metadata, vendor, registry_checksums)
        roots = [
            ("<EXPOSE>", expose_root),
            ("<EXACT>", exact_root),
            ("<INTEGRATION>", workspace),
            ("<CLOSURE>", vendor),
        ]
        for index, (_, first) in enumerate(roots):
            for _, second in roots[index + 1 :]:
                require(not paths_overlap(first, second), "canonical graph roots overlap")
        graph = canonical_resolved_graph(
            metadata,
            registry_checksums=registry_checksums,
            roots=roots,
            expose_repository=expose_repository,
            exact_repository=exact_repository,
            integration_manifest=manifest,
            template_blob=template_blob,
            template_sha256=template_sha256,
        )
        graph_bytes = canonical_bytes(graph)
        closure = scan_registry_closure(vendor, EXACT_LOCK_SHA256, integration_lock_sha256)
        verify_registry_closure(vendor, closure)
        closure_bytes = canonical_bytes(closure)
        pointer = f"cas://cargo/sha256/{sha256_bytes(closure_bytes)}"

        native_records: list[dict[str, Any]] = []
        for host, raw in sorted(host_inputs, key=lambda item: item[0]["host_id"]):
            relative = f"native-toolchains/{host['host_id']}.v1.json"
            artifacts[relative] = raw
            native_records.append(
                {
                    "closure": host["closure"],
                    "host_id": host["host_id"],
                    "host_manifest_sha256": sha256_bytes(raw),
                    "host_manifest_size": len(raw),
                    "target_triple": host["target_triple"],
                }
            )
        input_lock = {
            "dependency_manifests": [
                {
                    "id": package["id"],
                    "manifest": package["manifest"],
                    "manifest_path": package["manifest_path"],
                }
                for package in graph["packages"]
                if not package["manifest_path"].startswith("<CLOSURE>/")
            ],
            "exact": {
                "cargo_lock_sha256": EXACT_LOCK_SHA256,
                "cargo_lock_size": len(exact_lock),
                "commit": EXACT_COMMIT,
                "taffy_tree": TAFFY_TREE,
                "tree": EXACT_TREE,
            },
            "expose": {
                "commit": expose_repository.commit,
                "tree": expose_repository.tree,
            },
            "format": FORMAT_INPUT,
            "integration_lock": {
                "sha256": integration_lock_sha256,
                "size": len(lock),
            },
            "manifest_template": {
                "git_blob_sha1": template_blob,
                "sha256": template_sha256,
                "size": len(template),
            },
            "native_toolchains": native_records,
            "registry_closure": {
                "byte_size": len(closure_bytes),
                "format": FORMAT_CLOSURE,
                "sha256": sha256_bytes(closure_bytes),
                "storage_pointer": pointer,
            },
            "resolved_graph": {
                "byte_size": len(graph_bytes),
                "format": FORMAT_GRAPH,
                "sha256": sha256_bytes(graph_bytes),
            },
            "status": STATUS_AWAITING_OWNER,
        }
        artifacts.update(
            {
                "Cargo.lock": lock,
                "input.lock": canonical_bytes(input_lock),
                "resolved-graph.v1.json": graph_bytes,
            }
        )
        try:
            published_pointer, cas_created = publish_cargo_cas(cas_root, vendor, closure)
            require(published_pointer == pointer, "Cargo CAS pointer changed during publication")
            publish_files(output, artifacts)
        except BaseException:
            if cas_created:
                remove_created_cas(cas_root, pointer)
            raise

    return {
        "cargo_closure": pointer,
        "integration_lock_sha256": input_lock["integration_lock"]["sha256"],
        "resolved_graph_sha256": input_lock["resolved_graph"]["sha256"],
        "status": STATUS_AWAITING_OWNER,
    }


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    root.add_argument("--expose-root", type=Path, required=True)
    root.add_argument("--exact-root", type=Path, required=True)
    root.add_argument("--template", type=Path, required=True)
    root.add_argument("--output-dir", type=Path, required=True)
    root.add_argument("--workspace-parent", type=Path, required=True)
    root.add_argument("--cas-root", type=Path, required=True)
    root.add_argument("--native-cas-root", type=Path, required=True)
    root.add_argument("--host-manifest", type=Path, action="append", default=[], required=True)
    root.add_argument("--git", type=Path, required=True)
    root.add_argument("--cargo", type=Path, required=True)
    root.add_argument("--rustc", type=Path, required=True)
    root.add_argument("--rustc-wrapper", type=Path, required=True)
    return root


def main(arguments: Sequence[str] | None = None) -> int:
    options = parser().parse_args(arguments)
    try:
        result = acquire(options)
        print(f"status={result['status']}")
        print(f"integration_lock_sha256={result['integration_lock_sha256']}")
        print(f"resolved_graph_sha256={result['resolved_graph_sha256']}")
        print(f"cargo_closure={result['cargo_closure']}")
        return 0
    except AcquisitionError as exc:
        print("status=ACQUISITION_FAILED")
        # @ref LLP 0143#initial-integration-input-approval — the orchestrator
        # must be able to preserve the failing admission reason even when the
        # producer cannot return its normal four-key stdout record.
        print(f"error={exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
