#!/usr/bin/env python3
"""Fail-closed assembler and structural comparator for noncredit boot images.

The qualification builder is intentionally not called by this tool.  The only
implemented build driver wraps the lower-level Nothing source-kernel packer
with a separate, positive noncredit contract.

@ref LLP 0137#stock-kmi-kernel-module-contract — diagnostic assembly does not
claim that the qualification transaction or its evidence sinks passed.
@ref LLP 0157#1-tappable-counter-with-haptic-feedback — rung diagnostics need
a reusable source-kernel image path, not an ad-hoc repack.
"""

from __future__ import annotations

import argparse
import bz2
import dataclasses
import hashlib
import json
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import stat
import struct
import subprocess
import sys
from typing import Any, Callable, Iterable, Mapping, Sequence, Union
import zlib

TOOLS_DIR = Path(__file__).resolve().parent.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from expose_module_load_list import MODULE_FILE_RE, parse_module_load_list_bytes


SCHEMA_VERSION = 1
MARKER_PATH = "/expose-noncredit-image.json"
IMAGE_CLASS = "noncredit-diagnostic"
# @ref docs/nothing-rung1-boot-failure-investigation.md#next — this separate
# artifact class removes noncredit_init from PID 1 for exactly one experiment.
GATELESS_ARTIFACT_SUFFIX = (
    "-gateless-noncredit-init-diagnostic-only-noncredit-diagnostic"
)
GATELESS_OUTPUT_SUFFIX = ".GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY.boot.img"
# @ref docs/nothing-rung1-boot-failure-investigation.md#the-banner-is-the-second-pass — this artifact skips only the bootloader initrd overlay.
BUILTIN_ONLY_ARTIFACT_SUFFIX = (
    "-builtin-only-no-installed-initboot-overlay-diagnostic-only-noncredit-diagnostic"
)
BUILTIN_ONLY_OUTPUT_SUFFIX = (
    ".BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY.boot.img"
)
DRIVER = "nothing-source-kernel-v1"
MAX_JSON_BYTES = 1024 * 1024
MAX_INPUT_BYTES = 1024 * 1024 * 1024
MAX_KERNEL_BYTES = 256 * 1024 * 1024
MAX_INITRAMFS_BYTES = 512 * 1024 * 1024
BOOT_MAGIC = b"ANDROID!"
BOOT_PAGE_SIZE = 4096
BOOT_V4_HEADER_SIZE = 1584
# Linux gen_init_cpio emits SVR4 "newc".  The CRC variant is deliberately not
# accepted until its checksum is verified rather than merely parsed.
CPIO_MAGICS = (b"070701",)
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
NAME_RE = re.compile(r"[a-z0-9](?:[a-z0-9.-]{0,126}[a-z0-9])?\Z")
BUILD_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
PROBE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
# @ref docs/nothing-rung1-n-silver-build-manifest.md#required-initramfs-contents — only named metadata bypasses ordered module membership.
MODULE_ROOT_METADATA_ALLOWLIST = frozenset(
    {
        "modules.alias",
        "modules.blocklist",
        "modules.dep",
        "modules.load",
        "modules.softdep",
    }
)
REQUIRED_MOUNT_DIRECTORIES = ("/dev", "/proc", "/sys")


class ContractError(RuntimeError):
    """A fail-closed contract violation."""


def reject(message: str) -> None:
    raise ContractError(message)


def strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            reject(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def load_json(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = read_small_plain_file(path, MAX_JSON_BYTES, "JSON document")
    try:
        value = json.loads(raw, object_pairs_hook=strict_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        reject(f"invalid JSON in {path}: {exc}")
    if not isinstance(value, dict):
        reject(f"top-level JSON value must be an object: {path}")
    return value, raw


def canonical_json(value: Any) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def exact_keys(value: Mapping[str, Any], expected: set[str], label: str) -> None:
    actual = set(value)
    missing = sorted(expected - actual)
    unknown = sorted(actual - expected)
    if missing or unknown:
        reject(f"{label} keys differ: missing={missing}, unknown={unknown}")


def require_dict(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        reject(f"{label} must be an object")
    return value


def require_list(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        reject(f"{label} must be an array")
    return value


def require_string(value: Any, label: str, *, maximum: int = 4096) -> str:
    if not isinstance(value, str) or not value or len(value) > maximum:
        reject(f"{label} must be a nonempty string of at most {maximum} characters")
    if "\x00" in value or "\n" in value or "\r" in value:
        reject(f"{label} contains a forbidden control character")
    return value


def require_bool(value: Any, label: str) -> bool:
    if type(value) is not bool:
        reject(f"{label} must be a boolean")
    return value


def require_int(value: Any, label: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        reject(f"{label} must be an integer in {minimum}..{maximum}")
    return value


def require_sha256(value: Any, label: str) -> str:
    text = require_string(value, label, maximum=64)
    if SHA256_RE.fullmatch(text) is None:
        reject(f"{label} must be a lowercase SHA-256")
    return text


def require_absolute_path(value: Any, label: str) -> Path:
    text = require_string(value, label)
    path = Path(text)
    if not path.is_absolute():
        reject(f"{label} must be absolute: {path}")
    if path != Path(os.path.normpath(text)):
        reject(f"{label} must be lexically canonical: {path}")
    return path


def read_small_plain_file(path: Path, maximum: int, label: str) -> bytes:
    if not path.is_absolute():
        reject(f"{label} path must be absolute: {path}")
    try:
        lst = path.lstat()
    except OSError as exc:
        reject(f"cannot stat {label} {path}: {exc}")
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISREG(lst.st_mode):
        reject(f"{label} must be a plain regular file: {path}")
    if lst.st_size > maximum:
        reject(f"{label} exceeds {maximum} bytes: {path}")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        reject(f"cannot open {label} {path}: {exc}")
    try:
        before = os.fstat(fd)
        chunks: list[bytes] = []
        size = 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, maximum + 1 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > maximum:
                reject(f"{label} grew beyond {maximum} bytes while reading: {path}")
        after = os.fstat(fd)
    finally:
        os.close(fd)
    identity = lambda st: (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
    if identity(before) != identity(after) or size != before.st_size:
        reject(f"{label} changed while reading: {path}")
    return b"".join(chunks)


@dataclasses.dataclass(frozen=True)
class PinnedFile:
    path: Path
    sha256: str
    size: int

    @classmethod
    def parse(cls, value: Any, label: str) -> "PinnedFile":
        obj = require_dict(value, label)
        exact_keys(obj, {"path", "sha256", "size"}, label)
        path = require_absolute_path(obj["path"], f"{label}.path")
        sha256 = require_sha256(obj["sha256"], f"{label}.sha256")
        size = require_int(obj["size"], f"{label}.size", 0, MAX_INPUT_BYTES)
        pinned = cls(path=path, sha256=sha256, size=size)
        pinned.read()
        return pinned

    def read(self) -> bytes:
        data = read_small_plain_file(self.path, MAX_INPUT_BYTES, "declared input")
        if len(data) != self.size:
            reject(
                f"declared input size mismatch for {self.path}: "
                f"expected {self.size}, got {len(data)}"
            )
        actual = hashlib.sha256(data).hexdigest()
        if actual != self.sha256:
            reject(
                f"declared input SHA-256 mismatch for {self.path}: "
                f"expected {self.sha256}, got {actual}"
            )
        return data

    def evidence(self) -> dict[str, Any]:
        return {"path": str(self.path), "sha256": self.sha256, "size": self.size}


@dataclasses.dataclass(frozen=True)
class InitramfsInput:
    source: PinnedFile
    destination: str
    mode: int


@dataclasses.dataclass(frozen=True)
class InitramfsDirectory:
    destination: str
    mode: int
    uid: int
    gid: int


InitramfsEntry = Union[InitramfsInput, InitramfsDirectory]


@dataclasses.dataclass(frozen=True)
class ModuleLoadRow:
    filename: str
    module_name: str
    arguments: str


@dataclasses.dataclass(frozen=True)
class ValidatedManifest:
    raw: dict[str, Any]
    raw_bytes: bytes
    raw_sha256: str
    canonical_sha256: str
    artifact_name: str
    probe_tag: str
    module_archive_build: str
    installed_build: str
    build_relation: str
    kernel_source_dir: Path
    kernel_commit: str
    kernel_archive_sha256: str
    kernel_config: PinnedFile
    abi_symbollist: PinnedFile
    clang_dir: Path
    clang: PinnedFile
    system_trusted_keys: PinnedFile
    build_user: str
    build_host: str
    build_timestamp: str
    module_sig_protect: bool
    stock_boot: PinnedFile
    builder_script: PinnedFile
    expose_build_root: Path
    make_jobs: int
    initramfs: tuple[InitramfsEntry, ...]
    module_list_path: str
    module_root: str
    module_list: PinnedFile
    module_rows: tuple[ModuleLoadRow, ...]
    base_cmdline: tuple[str, ...]
    gateless_noncredit_init_diagnostic: bool
    builtin_only_no_installed_initboot_overlay_diagnostic: bool

    @property
    def output_filename(self) -> str:
        if self.gateless_noncredit_init_diagnostic:
            return f"{self.artifact_name}{GATELESS_OUTPUT_SUFFIX}"
        if self.builtin_only_no_installed_initboot_overlay_diagnostic:
            return f"{self.artifact_name}{BUILTIN_ONLY_OUTPUT_SUFFIX}"
        return f"{self.artifact_name}.noncredit-diagnostic.boot.img"

    @property
    def evidence_filename(self) -> str:
        if self.gateless_noncredit_init_diagnostic:
            return "GATELESS-NONCREDIT-INIT-DIAGNOSTIC-ONLY-evidence.json"
        if self.builtin_only_no_installed_initboot_overlay_diagnostic:
            return "BUILTIN-ONLY-NO-INSTALLED-INITBOOT-OVERLAY-DIAGNOSTIC-ONLY-evidence.json"
        return "noncredit-diagnostic-evidence.json"

    def marker(self) -> dict[str, Any]:
        return {
            "archive_installed_build_relation": self.build_relation,
            "artifact_name": self.artifact_name,
            "image_class": IMAGE_CLASS,
            "installed_build": self.installed_build,
            "llp_0137_item_12_qualified": False,
            "llp_0147_developer_pixel_proof": False,
            "llp_0151_credit": False,
            "manifest_sha256": self.raw_sha256,
            "module_archive_build": self.module_archive_build,
            "module_load_force": False,
            "module_load_manifest_sha256": self.module_list.sha256,
            "module_load_ordered_count": len(self.module_rows),
            "module_sig_protect": self.module_sig_protect,
            "schema_version": SCHEMA_VERSION,
        }

    def cmdline(self) -> tuple[str, ...]:
        marker_tokens = (
            f"expose.image_class={IMAGE_CLASS}",
            "expose.llp_0137_item_12_qualified=false",
            f"expose.module_archive_build={self.module_archive_build}",
            f"expose.installed_build={self.installed_build}",
            f"expose.archive_installed_build_relation={self.build_relation}",
            f"expose.noncredit_manifest_sha256={self.raw_sha256}",
            f"expose.module_load_manifest_sha256={self.module_list.sha256}",
            f"expose.module_load_ordered_count={len(self.module_rows)}",
        )
        return self.base_cmdline + marker_tokens


def validate_directory(path: Path, label: str) -> Path:
    try:
        lst = path.lstat()
    except OSError as exc:
        reject(f"cannot stat {label} {path}: {exc}")
    if stat.S_ISLNK(lst.st_mode) or not stat.S_ISDIR(lst.st_mode):
        reject(f"{label} must be a non-symlink directory: {path}")
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        reject(f"cannot resolve {label} {path}: {exc}")
    if resolved != path:
        reject(f"{label} must be a canonical path: {path} resolves to {resolved}")
    return path


def git_archive_sha256(source_dir: Path, commit: str) -> str:
    validate_directory(source_dir, "kernel source directory")
    command = ["git", "-C", str(source_dir), "archive", "--format=tar", commit]
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except OSError as exc:
        reject(f"cannot start git archive: {exc}")
    assert process.stdout is not None
    digest = hashlib.sha256()
    while True:
        chunk = process.stdout.read(1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
    _, stderr = process.communicate()
    if process.returncode != 0:
        reject(f"git archive failed: {stderr.decode('utf-8', 'replace').strip()}")
    return digest.hexdigest()


def parse_destination(value: Any, label: str) -> str:
    text = require_string(value, label, maximum=512)
    posix = PurePosixPath(text)
    if not posix.is_absolute() or text == "/" or ".." in posix.parts or "." in posix.parts:
        reject(f"{label} must be a canonical absolute initramfs file path: {text}")
    normalized = "/" + "/".join(part for part in posix.parts if part != "/")
    if normalized != text or text.endswith("/"):
        reject(f"{label} must be canonical: {text}")
    if text == MARKER_PATH:
        reject(f"{MARKER_PATH} is generated by the assembler and may not be declared")
    return text


def parse_mode(value: Any, label: str) -> int:
    text = require_string(value, label, maximum=4)
    if re.fullmatch(r"0[0-7]{3}", text) is None:
        reject(f"{label} must be a four-digit octal mode such as 0755")
    mode = int(text, 8)
    if mode not in {0o400, 0o444, 0o555, 0o600, 0o644, 0o700, 0o755}:
        reject(f"{label} is outside the understood initramfs mode allowlist: {text}")
    return mode


def parse_module_load_list(data: bytes, label: str) -> tuple[ModuleLoadRow, ...]:
    try:
        entries = parse_module_load_list_bytes(data, label)
    except ValueError as error:
        reject(str(error))
    return tuple(
        ModuleLoadRow(entry.filename, entry.module_name, entry.arguments)
        for entry in entries
    )


def validate_cmdline(tokens: Any, probe_tag: str) -> tuple[str, ...]:
    values = require_list(tokens, "boot.cmdline")
    if not 1 <= len(values) <= 64:
        reject("boot.cmdline must have 1..64 tokens")
    parsed: list[str] = []
    keys: set[str] = set()
    reserved = {
        "expose.image_class",
        "expose.llp_0137_item_12_qualified",
        "expose.module_archive_build",
        "expose.installed_build",
        "expose.archive_installed_build_relation",
        "expose.noncredit_manifest_sha256",
        "expose.module_load_manifest_sha256",
        "expose.module_load_ordered_count",
    }
    for index, value in enumerate(values):
        token = require_string(value, f"boot.cmdline[{index}]", maximum=512)
        if any(ch.isspace() for ch in token):
            reject(f"boot.cmdline[{index}] must be exactly one token")
        key = token.split("=", 1)[0]
        if key in keys:
            reject(f"ambiguous duplicate boot command-line key: {key}")
        if key in reserved:
            reject(f"boot command line may not predeclare generated marker key: {key}")
        keys.add(key)
        parsed.append(token)
    required = {
        "rdinit": "/expose-init",
        "init": "/expose-init",
        "expose.probe": probe_tag,
        "panic": "30",
    }
    values_by_key = {token.split("=", 1)[0]: token.split("=", 1)[1] for token in parsed if "=" in token}
    for key, expected in required.items():
        if values_by_key.get(key) != expected:
            reject(f"boot.cmdline must contain exactly {key}={expected}")
    return tuple(parsed)


def validate_manifest(
    path: Path,
    *,
    gateless_noncredit_init_diagnostic: bool = False,
    builtin_only_no_installed_initboot_overlay_diagnostic: bool = False,
) -> ValidatedManifest:
    if (
        gateless_noncredit_init_diagnostic
        and builtin_only_no_installed_initboot_overlay_diagnostic
    ):
        reject("gate-less and built-in-only diagnostic modes are mutually exclusive")
    obj, raw_bytes = load_json(path)
    exact_keys(
        obj,
        {
            "schema_version",
            "artifact",
            "claims",
            "build_identities",
            "kernel",
            "stock_boot",
            "builder",
            "initramfs",
            "boot",
            "module_loading",
        },
        "manifest",
    )
    if obj["schema_version"] != SCHEMA_VERSION:
        reject(f"unsupported manifest schema_version: {obj['schema_version']!r}")

    artifact = require_dict(obj["artifact"], "artifact")
    exact_keys(artifact, {"name", "probe_tag"}, "artifact")
    artifact_name = require_string(artifact["name"], "artifact.name", maximum=128)
    if (
        not builtin_only_no_installed_initboot_overlay_diagnostic
        and artifact_name.endswith(BUILTIN_ONLY_ARTIFACT_SUFFIX)
    ):
        reject("built-in-only artifact requires its dedicated diagnostic command")
    if gateless_noncredit_init_diagnostic:
        artifact_suffix = GATELESS_ARTIFACT_SUFFIX
    elif builtin_only_no_installed_initboot_overlay_diagnostic:
        artifact_suffix = BUILTIN_ONLY_ARTIFACT_SUFFIX
    else:
        artifact_suffix = "-noncredit-diagnostic"
    if NAME_RE.fullmatch(artifact_name) is None or not artifact_name.endswith(
        artifact_suffix
    ):
        reject(f"artifact.name must be safe and end with {artifact_suffix}")
    probe_tag = require_string(artifact["probe_tag"], "artifact.probe_tag", maximum=128)
    if PROBE_RE.fullmatch(probe_tag) is None or "noncredit" not in probe_tag:
        reject("artifact.probe_tag must be safe and positively contain noncredit")
    if gateless_noncredit_init_diagnostic and "gateless" not in probe_tag:
        reject("gate-less diagnostic artifact.probe_tag must positively contain gateless")
    if (
        builtin_only_no_installed_initboot_overlay_diagnostic
        and "builtin-only" not in probe_tag
    ):
        reject(
            "built-in-only diagnostic artifact.probe_tag must positively contain "
            "builtin-only"
        )

    claims = require_dict(obj["claims"], "claims")
    exact_keys(
        claims,
        {
            "image_class",
            "llp_0137_item_12_qualified",
            "llp_0147_developer_pixel_proof",
            "llp_0151_credit",
        },
        "claims",
    )
    if claims["image_class"] != IMAGE_CLASS:
        reject(f"claims.image_class must be {IMAGE_CLASS}")
    for key in (
        "llp_0137_item_12_qualified",
        "llp_0147_developer_pixel_proof",
        "llp_0151_credit",
    ):
        if require_bool(claims[key], f"claims.{key}") is not False:
            reject(f"claims.{key} must be false for this image class")

    identities = require_dict(obj["build_identities"], "build_identities")
    exact_keys(
        identities,
        {"module_archive_build", "installed_build", "relation"},
        "build_identities",
    )
    archive_build = require_string(
        identities["module_archive_build"], "build_identities.module_archive_build", maximum=128
    )
    installed_build = require_string(
        identities["installed_build"], "build_identities.installed_build", maximum=128
    )
    if BUILD_ID_RE.fullmatch(archive_build) is None or BUILD_ID_RE.fullmatch(installed_build) is None:
        reject("build identities contain unsupported characters")
    relation = identities["relation"]
    if relation not in {"match-declared", "mismatch-acknowledged"}:
        reject("build_identities.relation must explicitly declare match or acknowledged mismatch")
    if (archive_build == installed_build) != (relation == "match-declared"):
        reject("build identity values contradict build_identities.relation")

    kernel = require_dict(obj["kernel"], "kernel")
    exact_keys(
        kernel,
        {
            "source_dir",
            "commit",
            "archive_sha256",
            "config",
            "abi_symbollist",
            "clang_dir",
            "clang",
            "system_trusted_keys",
            "build_user",
            "build_host",
            "build_timestamp",
            "module_sig_protect",
        },
        "kernel",
    )
    source_dir = validate_directory(
        require_absolute_path(kernel["source_dir"], "kernel.source_dir"),
        "kernel source directory",
    )
    commit = require_string(kernel["commit"], "kernel.commit", maximum=40)
    if COMMIT_RE.fullmatch(commit) is None:
        reject("kernel.commit must be an exact lowercase 40-hex commit")
    archive_sha = require_sha256(kernel["archive_sha256"], "kernel.archive_sha256")
    actual_archive_sha = git_archive_sha256(source_dir, commit)
    if actual_archive_sha != archive_sha:
        reject(
            f"kernel git-archive SHA-256 mismatch: expected {archive_sha}, "
            f"got {actual_archive_sha}"
        )
    config = PinnedFile.parse(kernel["config"], "kernel.config")
    abi = PinnedFile.parse(kernel["abi_symbollist"], "kernel.abi_symbollist")
    clang_dir = validate_directory(
        require_absolute_path(kernel["clang_dir"], "kernel.clang_dir"), "clang directory"
    )
    clang = PinnedFile.parse(kernel["clang"], "kernel.clang")
    if clang.path != clang_dir / "bin" / "clang":
        reject("kernel.clang must be exactly <kernel.clang_dir>/bin/clang")
    trusted = PinnedFile.parse(kernel["system_trusted_keys"], "kernel.system_trusted_keys")
    build_user = require_string(kernel["build_user"], "kernel.build_user", maximum=64)
    build_host = require_string(kernel["build_host"], "kernel.build_host", maximum=64)
    if "noncredit" not in build_host:
        reject("kernel.build_host must positively contain noncredit")
    build_timestamp = require_string(
        kernel["build_timestamp"], "kernel.build_timestamp", maximum=128
    )
    module_sig_protect = require_bool(
        kernel["module_sig_protect"], "kernel.module_sig_protect"
    )

    stock_boot = PinnedFile.parse(obj["stock_boot"], "stock_boot")
    stock_structure = parse_boot_v4(stock_boot.read())
    if stock_structure["header_version"] != 4:
        reject("stock_boot must be Android boot header version 4")
    if stock_structure["ramdisk_size"] != 0:
        reject("stock_boot must have ramdisk_size=0; this class rebuilds a compiled-in initramfs")

    builder = require_dict(obj["builder"], "builder")
    exact_keys(
        builder,
        {"driver", "script", "expose_build_root", "make_jobs"},
        "builder",
    )
    if builder["driver"] != DRIVER:
        reject(f"unsupported builder.driver: {builder['driver']!r}")
    builder_script = PinnedFile.parse(builder["script"], "builder.script")
    repo_root = Path(__file__).resolve().parents[2]
    canonical_builder = repo_root / "scripts" / "build-nothing-phone-source-kernel-boot-probe.sh"
    if builder_script.path != canonical_builder:
        reject(f"{DRIVER} requires the canonical repository source-kernel builder")
    expose_build_root = validate_directory(
        require_absolute_path(builder["expose_build_root"], "builder.expose_build_root"),
        "Expose build root",
    )
    make_jobs = require_int(builder["make_jobs"], "builder.make_jobs", 1, 512)

    initramfs = require_dict(obj["initramfs"], "initramfs")
    exact_keys(initramfs, {"entries"}, "initramfs")
    entries_value = require_list(initramfs["entries"], "initramfs.entries")
    if not 1 <= len(entries_value) <= 4096:
        reject("initramfs.entries must have 1..4096 rows")
    destinations: set[str] = set()
    entries: list[InitramfsEntry] = []
    inputs: list[InitramfsInput] = []
    for index, row_value in enumerate(entries_value):
        label = f"initramfs.entries[{index}]"
        row = require_dict(row_value, label)
        if row.get("kind") == "directory":
            exact_keys(row, {"kind", "destination", "mode", "uid", "gid"}, label)
            destination = parse_destination(row["destination"], f"{label}.destination")
            if destination in destinations:
                reject(f"ambiguous duplicate initramfs destination: {destination}")
            uid = require_int(row["uid"], f"{label}.uid", 0, 2**32 - 1)
            gid = require_int(row["gid"], f"{label}.gid", 0, 2**32 - 1)
            if uid != 0 or gid != 0:
                reject(f"declared initramfs directory must be root-owned: {destination}")
            destinations.add(destination)
            entries.append(
                InitramfsDirectory(
                    destination=destination,
                    mode=parse_mode(row["mode"], f"{label}.mode"),
                    uid=uid,
                    gid=gid,
                )
            )
            continue
        exact_keys(row, {"source", "destination", "mode"}, label)
        source = PinnedFile.parse(row["source"], f"{label}.source")
        destination = parse_destination(row["destination"], f"{label}.destination")
        if destination.endswith(".ko") or destination.startswith("/lib/firmware/"):
            try:
                source.path.relative_to(repo_root)
            except ValueError:
                pass
            else:
                reject(
                    f"vendor/module input must remain outside tracked paths: {source.path}"
                )
        if destination in destinations:
            reject(f"ambiguous duplicate initramfs destination: {destination}")
        destinations.add(destination)
        entry = InitramfsInput(
            source=source,
            destination=destination,
            mode=parse_mode(row["mode"], f"{label}.mode"),
        )
        inputs.append(entry)
        entries.append(entry)
    directories = {
        entry.destination: entry
        for entry in entries
        if isinstance(entry, InitramfsDirectory)
    }
    for required_directory in REQUIRED_MOUNT_DIRECTORIES:
        directory = directories.get(required_directory)
        if directory is None:
            reject(
                "noncredit diagnostic initramfs omits required mount directory "
                + required_directory
            )
        if (directory.mode, directory.uid, directory.gid) != (0o755, 0, 0):
            reject(
                f"required mount directory {required_directory} must be mode 0755, uid 0, gid 0"
            )
    input_destinations = {entry.destination for entry in inputs}
    required_paths = ["/expose-init", "/expose-tool", "/expose-rc"]
    if not gateless_noncredit_init_diagnostic:
        required_paths.append("/expose-init-runtime")
    for required_path in required_paths:
        if required_path not in input_destinations:
            reject(f"noncredit diagnostic initramfs omits required runtime path {required_path}")
    if gateless_noncredit_init_diagnostic:
        if "/expose-init-runtime" in input_destinations:
            reject(
                "gate-less diagnostic must install the ordinary runtime only at "
                "/expose-init; /expose-init-runtime would make the boot path ambiguous"
            )
        diagnostic_init = next(
            entry for entry in inputs if entry.destination == "/expose-init"
        )
        if diagnostic_init.source.path.name != "expose-init-runtime":
            reject(
                "gate-less diagnostic /expose-init source must be the leaf artifact "
                "named expose-init-runtime"
            )
    recipe = next(entry for entry in inputs if entry.destination == "/expose-rc")
    recipe_announcement = (
        "read-file-chunks noncredit_image_marker "
        "/expose-noncredit-image.json 4096 512 "
        "/tmp/expose-control/noncredit-image-marker.json"
    )
    recipe_bytes = recipe.source.read()
    try:
        recipe_commands = [
            line.strip()
            for line in recipe_bytes.decode("utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
    except UnicodeDecodeError:
        reject("/expose-rc must be UTF-8")
    if not recipe_commands or recipe_commands[0] != recipe_announcement:
        reject(
            "/expose-rc must emit the generated noncredit marker as its first command"
        )

    boot = require_dict(obj["boot"], "boot")
    exact_keys(boot, {"header_version", "ramdisk_size", "cmdline"}, "boot")
    if boot["header_version"] != 4 or boot["ramdisk_size"] != 0:
        reject("boot contract must declare header_version=4 and ramdisk_size=0")
    base_cmdline = validate_cmdline(boot["cmdline"], probe_tag)

    module_loading = require_dict(obj["module_loading"], "module_loading")
    exact_keys(
        module_loading,
        {"force_load", "list_path", "module_root", "ordered_count"},
        "module_loading",
    )
    if require_bool(module_loading["force_load"], "module_loading.force_load") is not False:
        reject("module_loading.force_load must be false; force-loading is never supported")
    module_list_path = parse_destination(
        module_loading["list_path"], "module_loading.list_path"
    )
    module_root = parse_destination(
        module_loading["module_root"], "module_loading.module_root"
    )
    if module_list_path != "/expose-modules.load" or module_root != "/lib/modules":
        reject(
            "nothing-source-kernel-v1 requires list_path=/expose-modules.load "
            "and module_root=/lib/modules"
        )
    if module_list_path == module_root or module_list_path.startswith(module_root + "/"):
        reject("module load list must not be inside its module root")
    inputs_by_destination = {entry.destination: entry for entry in inputs}
    try:
        module_list_entry = inputs_by_destination[module_list_path]
    except KeyError:
        reject("module_loading.list_path is not a declared initramfs input")
    module_rows = parse_module_load_list(
        module_list_entry.source.read(), module_loading["list_path"]
    )
    ordered_count = require_int(
        module_loading["ordered_count"], "module_loading.ordered_count", 1, 4096
    )
    if ordered_count != len(module_rows):
        reject("module_loading.ordered_count differs from the ordered list")
    expected_module_paths = {
        f"{module_root}/{row.filename}" for row in module_rows
    }
    allowed_metadata_paths = {
        f"{module_root}/{filename}" for filename in MODULE_ROOT_METADATA_ALLOWLIST
    }
    declared_module_paths = {
        entry.destination
        for entry in inputs
        if entry.destination.startswith(module_root + "/")
    }
    missing_module_paths = expected_module_paths - declared_module_paths
    unknown_module_paths = (
        declared_module_paths - expected_module_paths - allowed_metadata_paths
    )
    if missing_module_paths or unknown_module_paths:
        reject(
            "declared module-root inputs differ from the ordered module list: "
            f"missing={sorted(missing_module_paths)}, "
            f"unknown={sorted(unknown_module_paths)}"
        )
    expected_loader_command = (
        f"load-noncredit-module-list d3_display_closure "
        f"{module_list_path} {module_root}"
    )
    if len(recipe_commands) < 2 or recipe_commands[1] != expected_loader_command:
        reject(
            "/expose-rc must load the exact declared noncredit module list as "
            "its second command"
        )

    return ValidatedManifest(
        raw=obj,
        raw_bytes=raw_bytes,
        raw_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        canonical_sha256=hashlib.sha256(canonical_json(obj)).hexdigest(),
        artifact_name=artifact_name,
        probe_tag=probe_tag,
        module_archive_build=archive_build,
        installed_build=installed_build,
        build_relation=relation,
        kernel_source_dir=source_dir,
        kernel_commit=commit,
        kernel_archive_sha256=archive_sha,
        kernel_config=config,
        abi_symbollist=abi,
        clang_dir=clang_dir,
        clang=clang,
        system_trusted_keys=trusted,
        build_user=build_user,
        build_host=build_host,
        build_timestamp=build_timestamp,
        module_sig_protect=module_sig_protect,
        stock_boot=stock_boot,
        builder_script=builder_script,
        expose_build_root=expose_build_root,
        make_jobs=make_jobs,
        initramfs=tuple(entries),
        module_list_path=module_list_path,
        module_root=module_root,
        module_list=module_list_entry.source,
        module_rows=module_rows,
        base_cmdline=base_cmdline,
        gateless_noncredit_init_diagnostic=gateless_noncredit_init_diagnostic,
        builtin_only_no_installed_initboot_overlay_diagnostic=(
            builtin_only_no_installed_initboot_overlay_diagnostic
        ),
    )


def write_new_file(path: Path, data: bytes, mode: int) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(path, flags, mode)
    except OSError as exc:
        reject(f"cannot exclusively create {path}: {exc}")
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            if written <= 0:
                reject(f"short write to {path}")
            view = view[written:]
        os.fsync(fd)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def stage_initramfs(manifest: ValidatedManifest, root: Path) -> dict[str, Any]:
    root.mkdir(mode=0o755)
    rows: list[dict[str, Any]] = []
    for entry in sorted(manifest.initramfs, key=lambda item: item.destination):
        destination = root / entry.destination.lstrip("/")
        if isinstance(entry, InitramfsDirectory):
            if destination.exists() or destination.is_symlink():
                reject(f"staging collision: {entry.destination}")
            destination.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            destination.mkdir(mode=entry.mode)
            destination.chmod(entry.mode)
            rows.append(
                {
                    "destination": entry.destination,
                    "gid": entry.gid,
                    "kind": "directory",
                    "mode": f"{entry.mode:04o}",
                    "uid": entry.uid,
                }
            )
        else:
            data = entry.source.read()
            destination.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
            if destination.exists() or destination.is_symlink():
                reject(f"staging collision: {entry.destination}")
            write_new_file(destination, data, entry.mode)
            rows.append(
                {
                    "destination": entry.destination,
                    "kind": "file",
                    "mode": f"{entry.mode:04o}",
                    "sha256": entry.source.sha256,
                    "size": entry.source.size,
                    "source": str(entry.source.path),
                }
            )
    marker_bytes = canonical_json(manifest.marker())
    marker_destination = root / MARKER_PATH.lstrip("/")
    write_new_file(marker_destination, marker_bytes, 0o444)
    rows.append(
        {
            "destination": MARKER_PATH,
            "kind": "file",
            "mode": "0444",
            "sha256": hashlib.sha256(marker_bytes).hexdigest(),
            "size": len(marker_bytes),
            "source": "<generated>",
        }
    )
    return {"entries": sorted(rows, key=lambda row: row["destination"]), "schema_version": 1}


def input_snapshot(manifest: ValidatedManifest) -> dict[str, str]:
    files = [
        manifest.kernel_config,
        manifest.abi_symbollist,
        manifest.clang,
        manifest.system_trusted_keys,
        manifest.stock_boot,
        manifest.builder_script,
        *(
            entry.source
            for entry in manifest.initramfs
            if isinstance(entry, InitramfsInput)
        ),
    ]
    return {str(item.path): hashlib.sha256(item.read()).hexdigest() for item in files}


def run_builder(manifest: ValidatedManifest, output_dir: Path, initramfs_root: Path) -> Path:
    builder_dir = output_dir / ".kernel-build"
    kernel_worktree = output_dir / ".kernel-worktree"
    kernel_out = output_dir / ".kernel-out"
    env: dict[str, str] = {
        "HOME": os.environ.get("HOME", "/nonexistent"),
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "LANG": "C",
        "LC_ALL": "C",
        "EXPOSE_BUILD_ROOT": str(manifest.expose_build_root),
        "LABEL": manifest.artifact_name,
        "KERNEL_BASE_DIR": str(manifest.kernel_source_dir),
        "KERNEL_COMMIT": manifest.kernel_commit,
        "KERNEL_CONFIG": str(manifest.kernel_config.path),
        "ABI_SYMLIST": str(manifest.abi_symbollist.path),
        "CLANG_DIR": str(manifest.clang_dir),
        "SYSTEM_TRUSTED_KEYS": str(manifest.system_trusted_keys.path),
        "DISABLE_MODULE_SIG_PROTECT": "0" if manifest.module_sig_protect else "1",
        # This is not the LLP 0137 qualification path.  Its separate contract
        # is the positive marker and evidence produced by this tool.
        "REQUIRE_STOCK_KMI_HARDENING": "0",
        "BUILTIN_ONLY_NO_INSTALLED_INITBOOT_OVERLAY_DIAGNOSTIC_ONLY": (
            "1"
            if manifest.builtin_only_no_installed_initboot_overlay_diagnostic
            else "0"
        ),
        "KBUILD_BUILD_USER": manifest.build_user,
        "KBUILD_BUILD_HOST": manifest.build_host,
        "KBUILD_BUILD_TIMESTAMP": manifest.build_timestamp,
        "BUILTIN_INITRAMFS_DIR": str(initramfs_root),
        "BOOT_CMDLINE_OVERRIDE": " ".join(manifest.cmdline()),
        "KERNEL_WORKTREE": str(kernel_worktree),
        "KERNEL_OUT": str(kernel_out),
        "MAKE_JOBS": str(manifest.make_jobs),
    }
    if "TMPDIR" in os.environ:
        env["TMPDIR"] = os.environ["TMPDIR"]
    command = [
        str(manifest.builder_script.path),
        str(manifest.stock_boot.path),
        str(builder_dir),
    ]
    try:
        completed = subprocess.run(command, env=env, check=False)
    except OSError as exc:
        reject(f"could not execute source-kernel builder: {exc}")
    if completed.returncode != 0:
        reject(f"source-kernel builder failed with status {completed.returncode}")
    image = builder_dir / "boot.img"
    if not image.is_file() or image.is_symlink():
        reject("source-kernel builder did not produce a plain .kernel-build/boot.img")
    return image


def assemble(
    manifest_path: Path,
    output_dir: Path,
    *,
    gateless_noncredit_init_diagnostic: bool = False,
    builtin_only_no_installed_initboot_overlay_diagnostic: bool = False,
) -> Path:
    if not output_dir.is_absolute():
        reject("--output-dir must be absolute")
    if output_dir.exists() or output_dir.is_symlink():
        reject(f"output directory already exists: {output_dir}")
    manifest = validate_manifest(
        manifest_path,
        gateless_noncredit_init_diagnostic=gateless_noncredit_init_diagnostic,
        builtin_only_no_installed_initboot_overlay_diagnostic=(
            builtin_only_no_installed_initboot_overlay_diagnostic
        ),
    )
    output_dir.mkdir(mode=0o755, parents=False)
    try:
        initramfs_root = output_dir / ".initramfs-root"
        initramfs_manifest = stage_initramfs(manifest, initramfs_root)
        write_new_file(
            output_dir / "declared-inputs.manifest.json",
            manifest.raw_bytes,
            0o444,
        )
        write_new_file(
            output_dir / "initramfs.manifest.json",
            canonical_json(initramfs_manifest),
            0o444,
        )
        write_new_file(
            output_dir / "noncredit-image-marker.json",
            canonical_json(manifest.marker()),
            0o444,
        )
        before = input_snapshot(manifest)
        built_image = run_builder(manifest, output_dir, initramfs_root)
        after = input_snapshot(manifest)
        if before != after:
            reject("a declared input changed during the build")
        if git_archive_sha256(manifest.kernel_source_dir, manifest.kernel_commit) != manifest.kernel_archive_sha256:
            reject("kernel source identity changed during the build")

        image_bytes = read_small_plain_file(built_image, MAX_KERNEL_BYTES, "built boot image")
        inspection = inspect_boot_image_bytes(
            image_bytes, allow_regular_file_hardlinks=True
        )
        try:
            verify_assembled_structure(manifest, inspection)
        except ContractError:
            rejected_image = built_image.with_name(
                built_image.name + ".FAILED-NONCREDIT-PARTIAL"
            )
            os.replace(built_image, rejected_image)
            inspection["path"] = str(rejected_image)
            write_new_file(
                output_dir / "rejected-structural-inspection.json",
                canonical_json(inspection),
                0o444,
            )
            raise

        final_image = output_dir / manifest.output_filename
        os.replace(built_image, final_image)
        inspection["path"] = str(final_image)
        inspection_bytes = canonical_json(inspection)
        write_new_file(output_dir / "structural-inspection.json", inspection_bytes, 0o444)

        evidence = {
            "artifact": {
                "filename": manifest.output_filename,
                "path": str(final_image),
                "sha256": hashlib.sha256(image_bytes).hexdigest(),
                "size": len(image_bytes),
            },
            "build_identities": {
                "installed_build": manifest.installed_build,
                "module_archive_build": manifest.module_archive_build,
                "relation": manifest.build_relation,
            },
            "claims": manifest.marker(),
            "contract": {
                "builder_driver": DRIVER,
                "qualification_builder_invoked": False,
                "qualification_claim": False,
                "force_load": False,
                "builtin_initramfs_force": (
                    manifest.builtin_only_no_installed_initboot_overlay_diagnostic
                ),
                "bootloader_initrd_overlay": (
                    not manifest.builtin_only_no_installed_initboot_overlay_diagnostic
                ),
                "noncredit_init_interposed": not manifest.gateless_noncredit_init_diagnostic,
                "runtime_init_path": (
                    "/expose-init"
                    if manifest.gateless_noncredit_init_diagnostic
                    else "/expose-init-runtime"
                ),
                "module_load_manifest_sha256": manifest.module_list.sha256,
                "module_load_ordered_count": len(manifest.module_rows),
                "module_list_path": manifest.module_list_path,
                "module_root": manifest.module_root,
            },
            "inputs": {
                "assembler": file_identity(Path(__file__).resolve(strict=True)),
                "kernel_archive_sha256": manifest.kernel_archive_sha256,
                "manifest_canonical_sha256": manifest.canonical_sha256,
                "manifest_filename": "declared-inputs.manifest.json",
                "manifest_raw_sha256": manifest.raw_sha256,
                "pinned_files": [
                    item.evidence()
                    for item in (
                        manifest.kernel_config,
                        manifest.abi_symbollist,
                        manifest.clang,
                        manifest.system_trusted_keys,
                        manifest.stock_boot,
                        manifest.builder_script,
                        *(
                            entry.source
                            for entry in manifest.initramfs
                            if isinstance(entry, InitramfsInput)
                        ),
                    )
                ],
            },
            "marker": {
                "initramfs_path": MARKER_PATH,
                "sha256": hashlib.sha256(canonical_json(manifest.marker())).hexdigest(),
            },
            "schema_version": SCHEMA_VERSION,
            "structural_inspection_sha256": hashlib.sha256(inspection_bytes).hexdigest(),
        }
        write_new_file(
            output_dir / manifest.evidence_filename, canonical_json(evidence), 0o444
        )
        return final_image
    except BaseException:
        # A failed fresh output is evidence of no artifact, not a reusable
        # partial result.  Keep the directory for diagnosis but ensure no
        # qualification-looking or final image name survives.
        for partial in (
            output_dir / manifest.output_filename,
            output_dir / ".kernel-build" / "boot.img",
        ):
            try:
                if partial.is_file() and not partial.is_symlink():
                    partial.rename(partial.with_name(partial.name + ".FAILED-NONCREDIT-PARTIAL"))
            except OSError:
                pass
        raise


def align(value: int, alignment: int = BOOT_PAGE_SIZE) -> int:
    return (value + alignment - 1) // alignment * alignment


def decode_c_string(data: bytes, label: str) -> str:
    before, separator, after = data.partition(b"\x00")
    if separator and any(after):
        reject(f"{label} has nonzero bytes after its first NUL")
    try:
        return before.decode("ascii")
    except UnicodeDecodeError as exc:
        reject(f"{label} is not ASCII: {exc}")


def parse_boot_v4(image: bytes) -> dict[str, Any]:
    if len(image) < BOOT_PAGE_SIZE or image[:8] != BOOT_MAGIC:
        reject("not an Android boot image")
    kernel_size, ramdisk_size, os_version, header_size = struct.unpack_from("<4I", image, 8)
    header_version = struct.unpack_from("<I", image, 40)[0]
    if header_version != 4 or header_size != BOOT_V4_HEADER_SIZE:
        reject(
            f"only Android boot header v4/size {BOOT_V4_HEADER_SIZE} is understood; "
            f"got version={header_version} size={header_size}"
        )
    signature_size = struct.unpack_from("<I", image, 1580)[0]
    cmdline = decode_c_string(image[44:1580], "boot command line")
    kernel_offset = BOOT_PAGE_SIZE
    ramdisk_offset = kernel_offset + align(kernel_size)
    signature_offset = ramdisk_offset + align(ramdisk_size)
    if kernel_size <= 0 or kernel_size > MAX_KERNEL_BYTES:
        reject(f"kernel size is outside the understood bound: {kernel_size}")
    if signature_offset + signature_size > len(image):
        reject("boot image sections exceed the supplied bytes")
    return {
        "cmdline": cmdline,
        "header_size": header_size,
        "header_version": header_version,
        "kernel_offset": kernel_offset,
        "kernel_size": kernel_size,
        "os_version_raw": os_version,
        "ramdisk_offset": ramdisk_offset,
        "ramdisk_size": ramdisk_size,
        "signature_offset": signature_offset,
        "signature_size": signature_size,
    }


def cpio_mode_kind(mode: int) -> str:
    kind = stat.S_IFMT(mode)
    return {
        stat.S_IFREG: "file",
        stat.S_IFDIR: "directory",
        stat.S_IFLNK: "symlink",
        stat.S_IFCHR: "character-device",
        stat.S_IFBLK: "block-device",
        stat.S_IFIFO: "fifo",
        stat.S_IFSOCK: "socket",
    }.get(kind, f"unknown-0x{kind:x}")


def parse_cpio_at(
    data: bytes,
    start: int,
    *,
    include_payloads: bool = False,
    allow_regular_file_hardlinks: bool = False,
) -> tuple[list[dict[str, Any]], int]:
    offset = start
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()
    for _ in range(100_000):
        if offset + 110 > len(data) or data[offset : offset + 6] not in CPIO_MAGICS:
            reject("invalid newc record")
        try:
            fields = [int(data[offset + 6 + i * 8 : offset + 14 + i * 8], 16) for i in range(13)]
        except ValueError:
            reject("invalid newc hexadecimal field")
        (
            inode,
            mode,
            uid,
            gid,
            nlink,
            mtime,
            filesize,
            devmajor,
            devminor,
            rdevmajor,
            rdevminor,
            namesize,
            check,
        ) = fields
        del inode, mtime, devmajor, devminor
        if check != 0:
            reject("newc record has a nonzero checksum field")
        if namesize < 2 or namesize > 4096 or filesize > MAX_INITRAMFS_BYTES:
            reject("newc name or file size exceeds bounds")
        name_start = offset + 110
        name_end = name_start + namesize
        if name_end > len(data) or data[name_end - 1] != 0:
            reject("newc pathname is missing its terminal NUL")
        try:
            name = data[name_start : name_end - 1].decode("utf-8")
        except UnicodeDecodeError:
            reject("newc pathname is not UTF-8")
        data_start = start + align(name_end - start, 4)
        data_end = data_start + filesize
        if data_end > len(data):
            reject("newc file exceeds archive")
        payload = data[data_start:data_end]
        offset = start + align(data_end - start, 4)
        if name == "TRAILER!!!":
            return entries, offset
        pure = PurePosixPath(name)
        if pure.is_absolute() or ".." in pure.parts or name in {"", "."}:
            reject(f"unsafe newc path: {name!r}")
        normalized = "/" + "/".join(part for part in pure.parts if part != ".")
        if normalized in seen:
            reject(f"ambiguous duplicate newc path: {normalized}")
        seen.add(normalized)
        kind = cpio_mode_kind(mode)
        if kind.startswith("unknown-"):
            reject(f"unsupported newc entry type for {normalized}")
        if kind == "file" and nlink != 1 and not allow_regular_file_hardlinks:
            reject("newc regular-file hard links are outside the understood contract")
        row: dict[str, Any] = {
            "kind": kind,
            "gid": gid,
            "mode": f"{stat.S_IMODE(mode):04o}",
            "nlink": nlink,
            "path": normalized,
            "size": filesize,
            "uid": uid,
        }
        if kind == "file":
            row["sha256"] = hashlib.sha256(payload).hexdigest()
            if include_payloads:
                row["_payload"] = payload
        elif kind == "symlink":
            try:
                row["target"] = payload.decode("utf-8")
            except UnicodeDecodeError:
                reject(f"symlink target is not UTF-8: {normalized}")
        elif kind in {"character-device", "block-device"}:
            row["device_major"] = rdevmajor
            row["device_minor"] = rdevminor
        elif filesize != 0:
            reject(f"unsupported nonzero payload for {kind} {normalized}")
        entries.append(row)
    reject("newc archive exceeds 100000 entries")


def decompress_gzip_prefix(data: bytes) -> bytes:
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    output = decoder.decompress(data, MAX_INITRAMFS_BYTES + 1)
    if not decoder.eof or len(output) > MAX_INITRAMFS_BYTES:
        raise ValueError("incomplete or oversized gzip stream")
    return output


def decompress_bzip2_prefix(data: bytes) -> bytes:
    decoder = bz2.BZ2Decompressor()
    output = decoder.decompress(data, max_length=MAX_INITRAMFS_BYTES + 1)
    if not decoder.eof or len(output) > MAX_INITRAMFS_BYTES:
        raise ValueError("incomplete or oversized bzip2 stream")
    return output


def decompress_xz_prefix(data: bytes) -> bytes:
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
    output = decoder.decompress(data, max_length=MAX_INITRAMFS_BYTES + 1)
    if not decoder.eof or len(output) > MAX_INITRAMFS_BYTES:
        raise ValueError("incomplete or oversized xz stream")
    return output


def candidate_decompressed_streams(kernel: bytes) -> Iterable[tuple[str, int, bytes]]:
    yield "raw", 0, kernel
    formats: tuple[tuple[bytes, str, Callable[[bytes], bytes]], ...] = (
        (b"\x1f\x8b\x08", "gzip", decompress_gzip_prefix),
        (b"BZh", "bzip2", decompress_bzip2_prefix),
        (b"\xfd7zXZ\x00", "xz", decompress_xz_prefix),
    )
    attempted = 0
    for magic, name, decoder in formats:
        offset = 0
        while attempted < 4096:
            found = kernel.find(magic, offset)
            if found < 0:
                break
            attempted += 1
            offset = found + 1
            try:
                decompressed = decoder(kernel[found:])
            except (OSError, EOFError, ValueError, lzma.LZMAError, zlib.error):
                continue
            if len(decompressed) > MAX_INITRAMFS_BYTES:
                continue
            yield name, found, decompressed


def public_cpio_row(row: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in row.items() if not key.startswith("_")}


def extract_builtin_initramfs(
    kernel: bytes,
    *,
    include_payloads: bool = False,
    allow_regular_file_hardlinks: bool = False,
) -> dict[str, Any]:
    matches: dict[tuple[bytes, ...], dict[str, Any]] = {}
    for compression, compressed_offset, stream in candidate_decompressed_streams(kernel):
        offset = 0
        candidates = 0
        while candidates < 4096:
            positions = [position for magic in CPIO_MAGICS if (position := stream.find(magic, offset)) >= 0]
            if not positions:
                break
            start = min(positions)
            candidates += 1
            offset = start + 1
            try:
                entries, end = parse_cpio_at(
                    stream,
                    start,
                    include_payloads=include_payloads,
                    allow_regular_file_hardlinks=allow_regular_file_hardlinks,
                )
            except ContractError:
                continue
            paths = {row["path"] for row in entries}
            if "/expose-init" not in paths:
                continue
            public_entries = [public_cpio_row(row) for row in entries]
            key = tuple(
                canonical_json(row)
                for row in sorted(public_entries, key=lambda item: item["path"])
            )
            value = {
                "archive_end": end,
                "archive_offset": start,
                "compression": compression,
                "compressed_offset": compressed_offset,
                "entries": sorted(public_entries, key=lambda row: row["path"]),
            }
            if include_payloads:
                value["_archive_entries"] = entries
                previous = matches.get(key)
                if previous is not None and [
                    row["path"] for row in previous["_archive_entries"]
                ] != [row["path"] for row in entries]:
                    reject(
                        "multiple built-in initramfs archives have identical entries "
                        "in different archive orders"
                    )
            matches[key] = value
    if not matches:
        reject(
            "could not find a raw/gzip/bzip2/xz built-in newc initramfs containing /expose-init"
        )
    if len(matches) == 1:
        return next(iter(matches.values()))
    # Every newc record begins with the same magic, so parsing at a later
    # record can produce a valid suffix of the real archive. Select a unique
    # maximal archive only when every other candidate is exactly a structural
    # subset. Distinct non-nested archives remain ambiguous and fail closed.
    keyed = list(matches.items())
    maximal = [
        value
        for key, value in keyed
        if not any(set(key) < set(other_key) for other_key, _ in keyed)
    ]
    if len(maximal) != 1:
        reject("multiple structurally different built-in initramfs archives contain /expose-init")
    return maximal[0]


def kernel_banner(kernel: bytes) -> str:
    occurrences = [
        match.group(0).decode("ascii", "strict")
        for match in re.finditer(rb"Linux version [ -~]{1,512}?(?=\x00|\n)", kernel)
        if re.search(rb"#\d+", match.group(0))
    ]
    distinct = sorted(set(occurrences))
    if not distinct:
        reject("no materialized kernel banner found")
    if len(distinct) != 1:
        reject(
            "conflicting kernel banners found: "
            + json.dumps(distinct, ensure_ascii=True, separators=(",", ":"))
        )
    return distinct[0]


def split_cmdline(cmdline: str) -> list[str]:
    tokens = cmdline.split()
    if " ".join(tokens) != cmdline.strip():
        reject("boot command line has ambiguous whitespace")
    keys: set[str] = set()
    for token in tokens:
        key = token.split("=", 1)[0]
        if key in keys:
            reject(f"boot command line has duplicate key: {key}")
        keys.add(key)
    return tokens


def inspect_boot_image_bytes(
    image: bytes, *, allow_regular_file_hardlinks: bool = False
) -> dict[str, Any]:
    header = parse_boot_v4(image)
    kernel = image[
        header["kernel_offset"] : header["kernel_offset"] + header["kernel_size"]
    ]
    ramdisk = image[
        header["ramdisk_offset"] : header["ramdisk_offset"] + header["ramdisk_size"]
    ]
    signature = image[
        header["signature_offset"] : header["signature_offset"]
        + header["signature_size"]
    ]
    cmdline_tokens = split_cmdline(header["cmdline"])
    return {
        "boot_header": {
            "cmdline": header["cmdline"],
            "cmdline_tokens": cmdline_tokens,
            "header_size": header["header_size"],
            "header_version": header["header_version"],
            "kernel_size": header["kernel_size"],
            "os_version_raw": header["os_version_raw"],
            "ramdisk_sha256": hashlib.sha256(ramdisk).hexdigest(),
            "ramdisk_size": header["ramdisk_size"],
            "signature_sha256": hashlib.sha256(signature).hexdigest(),
            "signature_size": header["signature_size"],
        },
        "image": {"sha256": hashlib.sha256(image).hexdigest(), "size": len(image)},
        "initramfs": extract_builtin_initramfs(
            kernel,
            allow_regular_file_hardlinks=allow_regular_file_hardlinks,
        ),
        "kernel": {
            "banner": kernel_banner(kernel),
            "sha256": hashlib.sha256(kernel).hexdigest(),
            "size": len(kernel),
        },
        "schema_version": SCHEMA_VERSION,
    }


def inspect_boot_image(path: Path) -> dict[str, Any]:
    image = read_small_plain_file(path, MAX_KERNEL_BYTES, "boot image")
    result = inspect_boot_image_bytes(image)
    result["path"] = str(path)
    return result


def entry_map(inspection: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["path"]: row for row in inspection["initramfs"]["entries"]}


def mapping_mismatch_details(
    expected: Mapping[str, Any], actual: Mapping[str, Any] | None
) -> dict[str, Any]:
    actual_mapping: Mapping[str, Any] = {} if actual is None else actual
    absent = "<absent>"
    differing_keys = [
        key
        for key in sorted(set(expected) | set(actual_mapping))
        if key not in expected
        or key not in actual_mapping
        or expected[key] != actual_mapping[key]
    ]
    return {
        "actual_entry": absent if actual is None else actual,
        "differing_keys": differing_keys,
        "field_differences": {
            key: {
                "actual": actual_mapping.get(key, absent),
                "expected": expected.get(key, absent),
            }
            for key in differing_keys
        },
        "expected_entry": expected,
    }


def reject_mapping_mismatch(
    label: str, expected: Mapping[str, Any], actual: Mapping[str, Any] | None
) -> None:
    details = canonical_json(mapping_mismatch_details(expected, actual))
    reject(f"{label}: {details.decode('ascii').strip()}")


def verify_assembled_structure(
    manifest: ValidatedManifest, inspection: Mapping[str, Any]
) -> None:
    header = inspection["boot_header"]
    if header["header_version"] != 4 or header["ramdisk_size"] != 0:
        reject("assembled image violated header-v4/ramdisk-size-zero contract")
    if tuple(header["cmdline_tokens"]) != manifest.cmdline():
        reject("assembled image command line differs from the declared plus generated tokens")
    entries = entry_map(inspection)
    non_root_entries = [
        {"gid": row["gid"], "path": row["path"], "uid": row["uid"]}
        for row in inspection["initramfs"]["entries"]
        if row["uid"] != 0 or row["gid"] != 0
    ]
    if non_root_entries:
        reject(
            "assembled built-in initramfs contains non-root-owned entries: "
            + canonical_json({"offending_entries": non_root_entries})
            .decode("ascii")
            .strip()
        )
    marker = entries.get(MARKER_PATH)
    marker_bytes = canonical_json(manifest.marker())
    expected_marker = {
        "gid": 0,
        "kind": "file",
        "mode": "0444",
        "nlink": 1,
        "path": MARKER_PATH,
        "sha256": hashlib.sha256(marker_bytes).hexdigest(),
        "size": len(marker_bytes),
        "uid": 0,
    }
    if marker != expected_marker:
        reject_mapping_mismatch(
            "assembled image lacks the exact positive noncredit marker",
            expected_marker,
            marker,
        )
    expected_paths = {
        entry.destination
        for entry in manifest.initramfs
        if isinstance(entry, InitramfsInput)
    } | {MARKER_PATH}
    actual_files = {path for path, row in entries.items() if row["kind"] == "file"}
    if actual_files != expected_paths:
        missing_paths = sorted(expected_paths - actual_files)
        unknown_paths = sorted(actual_files - expected_paths)
        reject(
            "assembled built-in initramfs file set differs from declared inputs plus marker: "
            + canonical_json(
                {
                    "actual_file_paths": sorted(actual_files),
                    "differing_keys": [
                        key
                        for key, paths in (
                            ("missing_paths", missing_paths),
                            ("unknown_paths", unknown_paths),
                        )
                        if paths
                    ],
                    "expected_file_paths": sorted(expected_paths),
                    "missing_paths": missing_paths,
                    "unknown_paths": unknown_paths,
                }
            ).decode("ascii").strip()
        )
    for declared in manifest.initramfs:
        actual = entries.get(declared.destination)
        if isinstance(declared, InitramfsDirectory):
            expected = {
                "gid": declared.gid,
                "kind": "directory",
                "mode": f"{declared.mode:04o}",
                "nlink": 2,
                "path": declared.destination,
                "size": 0,
                "uid": declared.uid,
            }
        else:
            expected = {
                "gid": 0,
                "kind": "file",
                "mode": f"{declared.mode:04o}",
                "nlink": 1,
                "path": declared.destination,
                "sha256": declared.source.sha256,
                "size": declared.source.size,
                "uid": 0,
            }
        if actual != expected:
            reject_mapping_mismatch(
                f"assembled initramfs entry mismatch: {declared.destination}",
                expected,
                actual,
            )


def cmdline_map(inspection: Mapping[str, Any]) -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for token in inspection["boot_header"]["cmdline_tokens"]:
        if "=" in token:
            key, value = token.split("=", 1)
            result[key] = value
        else:
            result[token] = None
    return result


def structural_differences(
    golden: Mapping[str, Any], candidate: Mapping[str, Any]
) -> list[dict[str, Any]]:
    differences: list[dict[str, Any]] = []

    def add(identifier: str, before: Any, after: Any) -> None:
        if before != after:
            differences.append({"after": after, "before": before, "id": identifier})

    add("image.sha256", golden["image"]["sha256"], candidate["image"]["sha256"])
    add("image.size", golden["image"]["size"], candidate["image"]["size"])
    for field in (
        "header_version",
        "header_size",
        "ramdisk_size",
        "ramdisk_sha256",
        "signature_size",
        "signature_sha256",
        "os_version_raw",
    ):
        add(
            f"boot_header.{field}",
            golden["boot_header"][field],
            candidate["boot_header"][field],
        )
    golden_cmdline = cmdline_map(golden)
    candidate_cmdline = cmdline_map(candidate)
    for key in sorted(set(golden_cmdline) | set(candidate_cmdline)):
        add(
            f"boot_cmdline.{key}",
            golden_cmdline.get(key, "<absent>"),
            candidate_cmdline.get(key, "<absent>"),
        )
    for field in ("sha256", "size", "banner"):
        add(f"kernel.{field}", golden["kernel"][field], candidate["kernel"][field])
    add(
        "initramfs.compression",
        golden["initramfs"]["compression"],
        candidate["initramfs"]["compression"],
    )
    golden_entries = entry_map(golden)
    candidate_entries = entry_map(candidate)
    for path in sorted(set(golden_entries) | set(candidate_entries)):
        before = golden_entries.get(path)
        after = candidate_entries.get(path)
        if before is None:
            differences.append({"after": after, "before": "<absent>", "id": f"initramfs.added:{path}"})
            continue
        if after is None:
            differences.append({"after": "<absent>", "before": before, "id": f"initramfs.removed:{path}"})
            continue
        for field in sorted(set(before) | set(after)):
            if field == "path":
                continue
            add(f"initramfs.changed:{path}:{field}", before.get(field), after.get(field))
    return sorted(differences, key=lambda row: row["id"])


def parse_scoped_explanations(policy: Mapping[str, Any]) -> list[dict[str, Any]]:
    values = require_list(policy.get("scoped_explanations", []), "scoped_explanations")
    parsed: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, str, str, str]] = set()
    for index, value in enumerate(values):
        label = f"scoped_explanations[{index}]"
        row = require_dict(value, label)
        exact_keys(row, {"match", "reason"}, label)
        match = require_dict(row["match"], f"{label}.match")
        exact_keys(
            match,
            {
                "kind",
                "entry_kind",
                "path_prefix",
                "path_suffix",
                "before",
                "after",
            },
            f"{label}.match",
        )
        kind = require_string(match["kind"], f"{label}.match.kind", maximum=64)
        if kind != "initramfs-mode-transition":
            reject(f"unsupported scoped explanation kind: {kind}")
        entry_kind = require_string(
            match["entry_kind"], f"{label}.match.entry_kind", maximum=32
        )
        if entry_kind != "file":
            reject(f"{label}.match.entry_kind must be file")
        path_prefix = require_string(
            match["path_prefix"], f"{label}.match.path_prefix", maximum=512
        )
        if not path_prefix.endswith("/"):
            reject(f"{label}.match.path_prefix must end with /")
        parse_destination(path_prefix[:-1], f"{label}.match.path_prefix")
        path_suffix = require_string(
            match["path_suffix"], f"{label}.match.path_suffix", maximum=64
        )
        if "/" in path_suffix:
            reject(f"{label}.match.path_suffix must not contain /")
        before = f"{parse_mode(match['before'], f'{label}.match.before'):04o}"
        after = f"{parse_mode(match['after'], f'{label}.match.after'):04o}"
        reason = require_string(row["reason"], f"{label}.reason", maximum=2048)
        if len(reason) < 20:
            reject(f"scoped explanation is too vague for {path_prefix}")
        identity = (kind, entry_kind, path_prefix, path_suffix, before, after)
        if identity in seen:
            reject(f"duplicate scoped comparison explanation: {identity}")
        seen.add(identity)
        parsed.append(
            {
                "match": {
                    "after": after,
                    "before": before,
                    "entry_kind": entry_kind,
                    "kind": kind,
                    "path_prefix": path_prefix,
                    "path_suffix": path_suffix,
                },
                "reason": reason,
            }
        )
    return parsed


def scoped_explanation_matches(
    explanation: Mapping[str, Any],
    difference: Mapping[str, Any],
    golden_entries: Mapping[str, Mapping[str, Any]],
    candidate_entries: Mapping[str, Mapping[str, Any]],
) -> bool:
    match = explanation["match"]
    if match["kind"] != "initramfs-mode-transition":
        return False
    identifier = difference["id"]
    prefix = "initramfs.changed:"
    suffix = ":mode"
    if not identifier.startswith(prefix) or not identifier.endswith(suffix):
        return False
    path = identifier[len(prefix) : -len(suffix)]
    return (
        path.startswith(match["path_prefix"])
        and path.endswith(match["path_suffix"])
        and golden_entries.get(path, {}).get("kind") == match["entry_kind"]
        and candidate_entries.get(path, {}).get("kind") == match["entry_kind"]
        and difference["before"] == match["before"]
        and difference["after"] == match["after"]
    )


def compare_images(
    golden_path: Path, candidate_path: Path, policy_path: Path
) -> tuple[dict[str, Any], bool]:
    policy, policy_bytes = load_json(policy_path)
    required_policy_keys = {"schema_version", "golden", "explanations"}
    missing_policy_keys = sorted(required_policy_keys - set(policy))
    unknown_policy_keys = sorted(
        set(policy) - required_policy_keys - {"scoped_explanations"}
    )
    if missing_policy_keys or unknown_policy_keys:
        reject(
            "comparison policy keys differ: "
            f"missing={missing_policy_keys}, unknown={unknown_policy_keys}"
        )
    if policy["schema_version"] != SCHEMA_VERSION:
        reject("unsupported comparison policy schema_version")
    golden_policy = require_dict(policy["golden"], "golden")
    exact_keys(golden_policy, {"name", "sha256"}, "golden")
    golden_name = require_string(golden_policy["name"], "golden.name", maximum=128)
    golden_sha = require_sha256(golden_policy["sha256"], "golden.sha256")
    actual_golden_bytes = read_small_plain_file(golden_path, MAX_KERNEL_BYTES, "golden image")
    actual_golden_sha = hashlib.sha256(actual_golden_bytes).hexdigest()
    if actual_golden_sha != golden_sha:
        reject(
            f"golden image SHA-256 mismatch: expected {golden_sha}, got {actual_golden_sha}"
        )
    explanations_value = require_list(policy["explanations"], "explanations")
    explanations: dict[str, str] = {}
    for index, value in enumerate(explanations_value):
        row = require_dict(value, f"explanations[{index}]")
        exact_keys(row, {"difference_id", "reason"}, f"explanations[{index}]")
        identifier = require_string(
            row["difference_id"], f"explanations[{index}].difference_id", maximum=1024
        )
        reason = require_string(row["reason"], f"explanations[{index}].reason", maximum=2048)
        if len(reason) < 20:
            reject(f"explanation is too vague for {identifier}")
        if identifier in explanations:
            reject(f"duplicate comparison explanation: {identifier}")
        explanations[identifier] = reason
    scoped_explanations = parse_scoped_explanations(policy)

    golden = inspect_boot_image_bytes(actual_golden_bytes)
    candidate = inspect_boot_image(candidate_path)
    differences = structural_differences(golden, candidate)
    golden_entries = entry_map(golden)
    candidate_entries = entry_map(candidate)
    actual_ids = {row["id"] for row in differences}
    scoped_match_counts = [0] * len(scoped_explanations)
    explained: list[dict[str, Any]] = []
    unexplained: list[dict[str, Any]] = []
    for difference in differences:
        reason = explanations.get(difference["id"])
        scoped_matches = [
            index
            for index, explanation in enumerate(scoped_explanations)
            if scoped_explanation_matches(
                explanation, difference, golden_entries, candidate_entries
            )
        ]
        if (reason is not None and scoped_matches) or len(scoped_matches) > 1:
            reject(f"ambiguous comparison explanations for {difference['id']}")
        if reason is not None:
            explained.append({**difference, "reason": reason})
        elif scoped_matches:
            index = scoped_matches[0]
            scoped_match_counts[index] += 1
            explanation = scoped_explanations[index]
            explained.append(
                {
                    **difference,
                    "reason": explanation["reason"],
                    "scope": explanation["match"],
                }
            )
        else:
            unexplained.append(difference)
    unused = [
        {"difference_id": identifier, "reason": explanations[identifier]}
        for identifier in sorted(set(explanations) - actual_ids)
    ]
    unused.extend(
        {"reason": explanation["reason"], "scope": explanation["match"]}
        for index, explanation in enumerate(scoped_explanations)
        if scoped_match_counts[index] == 0
    )
    equivalent = not unexplained and not unused
    report = {
        "candidate": {
            "path": str(candidate_path),
            "sha256": candidate["image"]["sha256"],
        },
        "definition": {
            "compared": [
                "Android boot v4 fields and zero-ramdisk structure",
                "boot command-line tokens by unique key",
                "kernel size, digest, and banner with identical-occurrence enforcement",
                "built-in initramfs compression and path-keyed type/ownership/link-count/mode/size/content identity",
            ],
            "deliberately_ignored": [
                "cpio inode numbers, archive-source device numbers, mtimes, record order, and alignment padding",
                "absolute CONFIG_INITRAMFS_SOURCE build path when it does not alter extracted entries",
                "kernel-internal layout outside the separately reported kernel digest/size/banner",
                "AVB/footer internal field layout outside whole-image digest/size and boot signature",
            ],
        },
        "equivalent": equivalent,
        "explained_differences": explained,
        "golden": {"name": golden_name, "path": str(golden_path), "sha256": golden_sha},
        "policy": {
            "path": str(policy_path),
            "sha256": hashlib.sha256(policy_bytes).hexdigest(),
        },
        "schema_version": SCHEMA_VERSION,
        "unexplained_differences": unexplained,
        "unused_explanations": unused,
    }
    return report, equivalent


def file_identity(path: Path) -> dict[str, Any]:
    data = read_small_plain_file(path, MAX_INPUT_BYTES, "input")
    return {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}


def proposal_tsv(rows: Iterable[Sequence[Any]]) -> bytes:
    return "".join("\t".join(str(field) for field in row) + "\n" for row in rows).encode(
        "utf-8"
    )


# @ref LLP 0137#stock-kmi-kernel-module-contract — Artifact inventory is not necessity audit.
# @ref LLP 0142#three-artifact-proof — Generated closure evidence stays distinct from review.
def propose_d3_inputs(image_path: Path, output_dir: Path) -> Path:
    """Extract an explicitly unreviewed D3 input proposal from a working artifact."""
    if not output_dir.is_absolute():
        reject("--output-dir must be absolute")
    if output_dir.exists() or output_dir.is_symlink():
        reject(f"output directory already exists: {output_dir}")

    image = read_small_plain_file(image_path, MAX_KERNEL_BYTES, "boot image")
    header = parse_boot_v4(image)
    kernel = image[
        header["kernel_offset"] : header["kernel_offset"] + header["kernel_size"]
    ]
    initramfs = extract_builtin_initramfs(kernel, include_payloads=True)
    archive_entries = initramfs.pop("_archive_entries")

    modules: list[dict[str, Any]] = []
    auxiliary_files: list[dict[str, Any]] = []
    non_module_entries: list[dict[str, Any]] = []
    module_filenames: set[str] = set()
    for archive_index, internal_row in enumerate(archive_entries):
        row = public_cpio_row(internal_row)
        row["archive_index"] = archive_index
        path = row["path"]
        filename = PurePosixPath(path).name
        if path.endswith(".ko"):
            if row["kind"] != "file":
                reject(f"module-shaped initramfs path is not a regular file: {path}")
            if MODULE_FILE_RE.fullmatch(filename) is None:
                reject(f"module filename is outside the understood contract: {filename}")
            if filename in module_filenames:
                reject(f"duplicate module basename prevents a flat closure proposal: {filename}")
            module_filenames.add(filename)
            modules.append({**row, "filename": filename, "_payload": internal_row["_payload"]})
            continue
        non_module_entries.append(row)
        if row["kind"] == "file":
            auxiliary_files.append({**row, "_payload": internal_row["_payload"]})

    if not modules:
        reject("built-in initramfs contains no regular-file .ko modules")

    output_dir.mkdir(mode=0o755, parents=False)
    module_dir = output_dir / "d3-module-closure.proposed-from-artifact"
    auxiliary_dir = output_dir / "d3-auxiliary-files.proposed-from-artifact"
    module_dir.mkdir(mode=0o755)
    auxiliary_dir.mkdir(mode=0o755)

    module_inventory_rows: list[tuple[Any, ...]] = []
    for row in modules:
        destination = module_dir / row["filename"]
        write_new_file(destination, row["_payload"], 0o444)
        module_inventory_rows.append(
            (
                row["archive_index"],
                row["filename"],
                row["path"],
                row["size"],
                row["sha256"],
            )
        )

    auxiliary_inventory_rows: list[tuple[Any, ...]] = []
    for row in auxiliary_files:
        extracted = auxiliary_dir / row["path"].lstrip("/")
        extracted.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
        # Extracted sources are inert review material. The TSV retains the
        # observed runtime mode; local proposal bytes are never executable.
        write_new_file(extracted, row["_payload"], 0o444)
        auxiliary_inventory_rows.append(
            (
                row["archive_index"],
                extracted,
                row["path"],
                row["mode"],
                row["size"],
                row["sha256"],
            )
        )

    module_list_path = output_dir / "d3-module-list.proposed-from-artifact"
    module_inventory_path = (
        output_dir / "d3-module-closure.proposed-from-artifact.tsv"
    )
    auxiliary_path = output_dir / "d3-auxiliary-inputs.proposed-from-artifact.tsv"
    proposal_path = output_dir / "d3-proposal.proposed-from-artifact.json"
    notice_path = output_dir / "PROPOSAL-DERIVED-FROM-ARTIFACT.txt"
    write_new_file(
        module_list_path,
        "".join(row["filename"] + "\n" for row in modules).encode("ascii"),
        0o444,
    )
    write_new_file(module_inventory_path, proposal_tsv(module_inventory_rows), 0o444)
    write_new_file(auxiliary_path, proposal_tsv(auxiliary_inventory_rows), 0o444)

    proposal = {
        "artifact": {
            "kernel_banner": kernel_banner(kernel),
            "path": str(image_path),
            "sha256": hashlib.sha256(image).hexdigest(),
            "size": len(image),
        },
        "classification": "proposal-derived-from-artifact-not-reviewed-contract",
        "counts": {
            "module_files": len(modules),
            "non_module_entries": len(non_module_entries),
            "non_module_regular_files": len(auxiliary_files),
        },
        "initramfs": {
            key: value for key, value in initramfs.items() if key != "entries"
        },
        "module_files_in_archive_order": [
            public_cpio_row(row) | {"archive_index": row["archive_index"], "filename": row["filename"]}
            for row in modules
        ],
        "non_module_entries_in_archive_order": non_module_entries,
        "outputs": {
            "auxiliary_files_directory": auxiliary_dir.name,
            "auxiliary_input_inventory_tsv": auxiliary_path.name,
            "module_closure_directory": module_dir.name,
            "module_closure_inventory_tsv": module_inventory_path.name,
            "module_filename_list": module_list_path.name,
        },
        "review_required": [
            "select the D3-specific module closure rather than assuming every artifact module is necessary",
            "establish the reviewed loader order, module names, and exact argument strings",
            "select which non-module runtime files are D3 auxiliary necessities and exclude replaced runtime binaries",
            "copy approved rows into separately named reviewed files before manifest validation",
        ],
        "schema_version": SCHEMA_VERSION,
    }
    write_new_file(proposal_path, canonical_json(proposal), 0o444)
    notice = (
        "PROPOSAL DERIVED FROM AN ARTIFACT - NOT A REVIEWED D3 CONTRACT\n\n"
        "Nothing in this directory is consumed automatically by validate or assemble.\n"
        "The module filename list follows initramfs archive order; it does not infer\n"
        "module names, arguments, necessity, dependency closure, or reviewed load order.\n"
        "The auxiliary TSV is an inventory with six fields, not the reviewed three-field\n"
        "auxiliary input format. Review and copy approved inputs to separately named files.\n"
    ).encode("ascii")
    write_new_file(notice_path, notice, 0o444)
    return proposal_path


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="validate every declared input")
    validate_parser.add_argument("--manifest", type=Path, required=True)

    assemble_parser = subparsers.add_parser("assemble", help="build a noncredit diagnostic image")
    assemble_parser.add_argument("--manifest", type=Path, required=True)
    assemble_parser.add_argument("--output-dir", type=Path, required=True)

    gateless_validate_parser = subparsers.add_parser(
        "validate-gateless-noncredit-init-diagnostic-only",
        help="validate the explicit diagnostic contract that omits noncredit_init",
    )
    gateless_validate_parser.add_argument("--manifest", type=Path, required=True)

    gateless_assemble_parser = subparsers.add_parser(
        "assemble-gateless-noncredit-init-diagnostic-only",
        help="build the explicit diagnostic artifact with ordinary stage0 as PID 1",
    )
    gateless_assemble_parser.add_argument("--manifest", type=Path, required=True)
    gateless_assemble_parser.add_argument("--output-dir", type=Path, required=True)

    builtin_only_validate_parser = subparsers.add_parser(
        "validate-builtin-only-no-installed-initboot-overlay-diagnostic-only",
        help=(
            "validate the explicit diagnostic contract that enables "
            "CONFIG_INITRAMFS_FORCE"
        ),
    )
    builtin_only_validate_parser.add_argument("--manifest", type=Path, required=True)

    builtin_only_assemble_parser = subparsers.add_parser(
        "assemble-builtin-only-no-installed-initboot-overlay-diagnostic-only",
        help=(
            "build the explicit diagnostic artifact that skips the bootloader "
            "initrd overlay"
        ),
    )
    builtin_only_assemble_parser.add_argument("--manifest", type=Path, required=True)
    builtin_only_assemble_parser.add_argument("--output-dir", type=Path, required=True)

    inspect_parser = subparsers.add_parser("inspect", help="inspect a v4 built-in-initramfs image")
    inspect_parser.add_argument("--image", type=Path, required=True)
    inspect_parser.add_argument("--output", type=Path)

    proposal_parser = subparsers.add_parser(
        "propose-d3-inputs",
        help="extract an unreviewed D3 input proposal from an image",
    )
    proposal_parser.add_argument("--image", type=Path, required=True)
    proposal_parser.add_argument("--output-dir", type=Path, required=True)

    compare_parser = subparsers.add_parser("compare", help="compare candidate structure with a golden image")
    compare_parser.add_argument("--golden", type=Path, required=True)
    compare_parser.add_argument("--candidate", type=Path, required=True)
    compare_parser.add_argument("--policy", type=Path, required=True)
    compare_parser.add_argument("--output", type=Path, required=True)

    hash_parser = subparsers.add_parser("hash-file", help="emit a pinned-file JSON object")
    hash_parser.add_argument("path", type=Path)

    archive_parser = subparsers.add_parser("hash-git-archive", help="hash a commit's deterministic git archive")
    archive_parser.add_argument("source_dir", type=Path)
    archive_parser.add_argument("commit")
    return parser.parse_args(argv)


def write_cli_output(path: Path | None, data: bytes) -> None:
    if path is None:
        sys.stdout.buffer.write(data)
        return
    if not path.is_absolute():
        reject("--output must be absolute")
    if path.exists() or path.is_symlink():
        reject(f"output already exists: {path}")
    path.parent.mkdir(mode=0o755, parents=True, exist_ok=True)
    write_new_file(path, data, 0o444)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        if args.command == "validate":
            manifest = validate_manifest(args.manifest.resolve(strict=True))
            print(
                json.dumps(
                    {
                        "artifact_name": manifest.artifact_name,
                        "manifest_sha256": manifest.raw_sha256,
                        "result": "valid",
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "assemble":
            image = assemble(args.manifest.resolve(strict=True), args.output_dir)
            print(image)
            return 0
        if args.command == "validate-gateless-noncredit-init-diagnostic-only":
            manifest = validate_manifest(
                args.manifest.resolve(strict=True),
                gateless_noncredit_init_diagnostic=True,
            )
            print(
                json.dumps(
                    {
                        "artifact_name": manifest.artifact_name,
                        "image_class": IMAGE_CLASS,
                        "llp_0137_item_12_qualified": False,
                        "llp_0151_credit": False,
                        "manifest_sha256": manifest.raw_sha256,
                        "noncredit_init_interposed": False,
                        "result": "valid-gateless-noncredit-init-diagnostic-only",
                    },
                    sort_keys=True,
                )
            )
            return 0
        if args.command == "assemble-gateless-noncredit-init-diagnostic-only":
            image = assemble(
                args.manifest.resolve(strict=True),
                args.output_dir,
                gateless_noncredit_init_diagnostic=True,
            )
            print(image)
            return 0
        if (
            args.command
            == "validate-builtin-only-no-installed-initboot-overlay-diagnostic-only"
        ):
            manifest = validate_manifest(
                args.manifest.resolve(strict=True),
                builtin_only_no_installed_initboot_overlay_diagnostic=True,
            )
            print(
                json.dumps(
                    {
                        "artifact_name": manifest.artifact_name,
                        "bootloader_initrd_overlay": False,
                        "builtin_initramfs_force": True,
                        "image_class": IMAGE_CLASS,
                        "llp_0137_item_12_qualified": False,
                        "llp_0151_credit": False,
                        "manifest_sha256": manifest.raw_sha256,
                        "result": (
                            "valid-builtin-only-no-installed-initboot-overlay-"
                            "diagnostic-only"
                        ),
                    },
                    sort_keys=True,
                )
            )
            return 0
        if (
            args.command
            == "assemble-builtin-only-no-installed-initboot-overlay-diagnostic-only"
        ):
            image = assemble(
                args.manifest.resolve(strict=True),
                args.output_dir,
                builtin_only_no_installed_initboot_overlay_diagnostic=True,
            )
            print(image)
            return 0
        if args.command == "inspect":
            result = inspect_boot_image(args.image.resolve(strict=True))
            write_cli_output(args.output, canonical_json(result))
            return 0
        if args.command == "propose-d3-inputs":
            proposal = propose_d3_inputs(
                args.image.resolve(strict=True), args.output_dir
            )
            print(proposal)
            return 0
        if args.command == "compare":
            report, equivalent = compare_images(
                args.golden.resolve(strict=True),
                args.candidate.resolve(strict=True),
                args.policy.resolve(strict=True),
            )
            write_cli_output(args.output, canonical_json(report))
            if not equivalent:
                print(
                    "structural comparison failed: "
                    f"unexplained={len(report['unexplained_differences'])} "
                    f"unused_explanations={len(report['unused_explanations'])}",
                    file=sys.stderr,
                )
                return 1
            print("structural comparison passed")
            return 0
        if args.command == "hash-file":
            path = args.path.resolve(strict=True)
            print(json.dumps(file_identity(path), sort_keys=True))
            return 0
        if args.command == "hash-git-archive":
            source_dir = args.source_dir.resolve(strict=True)
            commit = require_string(args.commit, "commit", maximum=40)
            if COMMIT_RE.fullmatch(commit) is None:
                reject("commit must be exact lowercase 40-hex")
            print(git_archive_sha256(source_dir, commit))
            return 0
        reject(f"unhandled command: {args.command}")
    except ContractError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
