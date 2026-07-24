#!/usr/bin/env python3
"""Compile a reviewed stock-KMI audit into the Stage0 transaction manifest.

The input is deliberately more verbose than the runtime format.  It records
the complete boot-chain search, distinguishes dependency closure from
empirical necessity, and pins every byte copied into the initramfs.  No output
is written until the entire audit has validated.

@ref LLP 0137#stock-kmi-kernel-module-contract — Tier 3 admission is exact,
multi-root, necessity-audited, and fail closed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


SCHEMA = "stock-kmi-audit-v1"
RUNTIME_HEADER = "stock-kmi-manifest-v1"
REPORT_SCHEMA = "stock-kmi-audit-report-v1"

MAX_SPEC_BYTES = 4 * 1024 * 1024
MAX_METADATA_BYTES = 2 * 1024 * 1024
MAX_EVIDENCE_BYTES = 2 * 1024 * 1024
MAX_RUNTIME_ARTIFACT_BYTES = 128 * 1024 * 1024
MAX_RUNTIME_BYTES = 256 * 1024
MAX_RUNTIME_LINE_BYTES = 1024
MAX_MODULES = 256
MAX_PARAMETERS = 512
MAX_FIRMWARE = 256
MAX_IDENTITIES = 128
MAX_EVIDENCE = 2048
MAX_TEXT_BYTES = 256
MAX_ARGUMENT_BYTES = 256
MAX_RUNTIME_PATH_BYTES = 255
MAX_HOST_PATH_BYTES = 4096

IDENTIFIER_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
MODULE_SUFFIX_RE = re.compile(r"\.ko(?:\.(?:gz|xz|zst))?$")

# @ref LLP 0137#stock-kmi-kernel-module-contract — bootloader/vbmeta fields
# make stock-build and slot admission runtime-observable instead of trusting
# only the manifest's compiled label.
REQUIRED_IDENTITY_KEYS = {
    "stock_build",
    "kernel_release",
    "kernel_source_sha256",
    "kernel_config_sha256",
    "compiler",
    "compiler_sha256",
    "kmi_sha256",
    "abi_sha256",
    "slot",
    "boot_chain_sha256",
    "bootconfig_sha256",
    "bootloader_version",
    "cmdline_sha256",
    "device_tree_sha256",
    "module_signing_cert_sha256",
    "vbmeta_device_state",
    "vbmeta_sha256",
    "verified_boot_state",
}
SHA256_IDENTITY_KEYS = {
    key for key in REQUIRED_IDENTITY_KEYS if key.endswith("_sha256")
}
REQUIRED_DLKM_PARTITIONS = {
    "vendor_dlkm",
    "system_dlkm",
    "odm_dlkm",
    "system_ext_dlkm",
    "product_dlkm",
}
REQUIRED_SINGLE_ROOTS = {
    ("boot", "boot"),
    ("vendor_kernel_boot", "vendor_kernel_boot"),
    ("vendor_boot", "vendor_boot"),
    ("init_boot", "init_boot"),
}
ROOT_KINDS = {
    "boot",
    "vendor_kernel_boot",
    "vendor_boot",
    "dlkm",
    "vendor_ramdisk_fragment",
    "init_boot",
}
ROOT_STATES = {"module-bearing", "non-module-bearing", "absent"}
METADATA_KEYS = ("modules_dep", "modules_softdep", "modules_load", "ueventd")
EMPIRICAL_METHODS = {
    "request_module",
    "leave_one_out",
    "controlled_failure",
    "bench_observation",
}
SOURCE_CLASSES = {"stock_binary", "source_built", "third_party_binary"}
REDISTRIBUTION_CLASSES = {"permitted", "restricted", "prohibited"}
PLATFORM_FIRMWARE_STAGES = {
    "boot_rom",
    "bootloader",
    "secure_world",
    "modem_dsp_pre_expose",
}
ALLOWED_SINK_KINDS = {"pmsg", "reserved_memory"}
FORBIDDEN_SINK_PREFIXES = (
    "/data",
    "/metadata",
    "/system",
    "/vendor",
    "/dev/block",
    "/mnt",
    "/tmp",
    "/run",
    "/lib",
)
PLACEHOLDERS = {
    "",
    "*",
    "any",
    "auto",
    "current",
    "latest",
    "none",
    "pending",
    "tbd",
    "unknown",
}


class AuditError(Exception):
    """A deterministic, operator-actionable audit rejection."""


class DuplicateKeyError(AuditError):
    pass


def reject(message: str) -> None:
    raise AuditError(message)


def require(condition: bool, message: str) -> None:
    if not condition:
        reject(message)


def object_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def strict_object(
    value: Any,
    where: str,
    required: Iterable[str],
    optional: Iterable[str] = (),
) -> dict[str, Any]:
    require(isinstance(value, dict), f"{where}: expected object")
    required_set = set(required)
    allowed = required_set | set(optional)
    missing = sorted(required_set - set(value))
    extra = sorted(set(value) - allowed)
    require(not missing, f"{where}: missing key(s): {', '.join(missing)}")
    require(not extra, f"{where}: unknown key(s): {', '.join(extra)}")
    return value


def strict_list(value: Any, where: str) -> list[Any]:
    require(isinstance(value, list), f"{where}: expected array")
    return value


def clean_text(
    value: Any,
    where: str,
    *,
    allow_empty: bool = False,
    max_bytes: int = MAX_TEXT_BYTES,
) -> str:
    require(isinstance(value, str), f"{where}: expected string")
    encoded = value.encode("utf-8")
    require(len(encoded) <= max_bytes, f"{where}: exceeds {max_bytes} UTF-8 bytes")
    if not allow_empty:
        require(bool(value), f"{where}: must not be empty")
    require(value == value.strip(), f"{where}: leading/trailing whitespace is ambiguous")
    require(
        all(0x20 <= ord(ch) <= 0x7E for ch in value),
        f"{where}: only printable ASCII is permitted",
    )
    return value


def identifier(value: Any, where: str, *, max_bytes: int = 63) -> str:
    text = clean_text(value, where, max_bytes=max_bytes)
    require(bool(IDENTIFIER_RE.fullmatch(text)), f"{where}: invalid identifier {text!r}")
    return text


def sha256_pin(value: Any, where: str) -> str:
    text = clean_text(value, where, max_bytes=64)
    require(bool(SHA256_RE.fullmatch(text)), f"{where}: expected lowercase SHA-256")
    return text


def non_placeholder(value: Any, where: str) -> str:
    text = clean_text(value, where)
    require(text.lower() not in PLACEHOLDERS, f"{where}: ambiguous placeholder {text!r}")
    return text


def canonical_relative(value: Any, where: str) -> str:
    text = clean_text(value, where, max_bytes=MAX_HOST_PATH_BYTES)
    require("\\" not in text, f"{where}: backslashes are forbidden")
    path = PurePosixPath(text)
    require(not path.is_absolute(), f"{where}: expected relative POSIX path")
    require(
        all(part not in {"", ".", ".."} for part in path.parts),
        f"{where}: non-canonical or traversing path",
    )
    require(str(path) == text, f"{where}: path is not canonical")
    return text


def canonical_absolute(value: Any, where: str, prefix: str | None = None) -> str:
    text = clean_text(value, where, max_bytes=MAX_RUNTIME_PATH_BYTES)
    require("\\" not in text, f"{where}: backslashes are forbidden")
    path = PurePosixPath(text)
    require(path.is_absolute(), f"{where}: expected absolute POSIX path")
    require(
        all(part not in {"", ".", ".."} for part in path.parts[1:]),
        f"{where}: non-canonical or traversing path",
    )
    require(str(path) == text, f"{where}: path is not canonical")
    if prefix is not None:
        require(
            text.startswith(prefix.rstrip("/") + "/"),
            f"{where}: must be below {prefix.rstrip('/')}/",
        )
    return text


def resolve_host_path(spec_dir: Path, value: Any, where: str) -> tuple[Path, str]:
    text = clean_text(value, where, max_bytes=MAX_HOST_PATH_BYTES)
    require("\x00" not in text, f"{where}: NUL is forbidden")
    raw = Path(text)
    if raw.is_absolute():
        require(".." not in raw.parts and "." not in raw.parts, f"{where}: non-canonical path")
        resolved = raw
        display = str(raw)
    else:
        relative = canonical_relative(text, where)
        resolved = spec_dir / Path(relative)
        display = relative
    return resolved, display


def require_plain_file(path: Path, where: str) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        reject(f"{where}: missing file {path}")
    require(not stat.S_ISLNK(info.st_mode), f"{where}: symlinks are not attested inputs")
    require(stat.S_ISREG(info.st_mode), f"{where}: not a regular file: {path}")


def require_plain_directory(path: Path, where: str) -> None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        reject(f"{where}: missing directory {path}")
    require(not stat.S_ISLNK(info.st_mode), f"{where}: symlink directory is ambiguous")
    require(stat.S_ISDIR(info.st_mode), f"{where}: not a directory: {path}")


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_file_pin(path: Path, expected: str, where: str) -> None:
    require_plain_file(path, where)
    actual = hash_file(path)
    require(
        actual == expected,
        f"{where}: SHA-256 mismatch: expected {expected}, observed {actual}",
    )


def verify_runtime_artifact_pin(path: Path, expected: str, where: str) -> None:
    require_plain_file(path, where)
    size = path.stat().st_size
    require(size > 0, f"{where}: runtime artifact is empty")
    require(
        size <= MAX_RUNTIME_ARTIFACT_BYTES,
        f"{where}: runtime artifact exceeds {MAX_RUNTIME_ARTIFACT_BYTES} bytes",
    )
    actual = hash_file(path)
    require(
        actual == expected,
        f"{where}: SHA-256 mismatch: expected {expected}, observed {actual}",
    )


def verify_metadata_pin(path: Path, expected: str, where: str) -> None:
    require_plain_file(path, where)
    size = path.stat().st_size
    require(size > 0, f"{where}: metadata file is empty")
    require(
        size <= MAX_METADATA_BYTES,
        f"{where}: metadata exceeds {MAX_METADATA_BYTES} bytes",
    )
    actual = hash_file(path)
    require(
        actual == expected,
        f"{where}: SHA-256 mismatch: expected {expected}, observed {actual}",
    )


def module_name_from_path(path: str) -> str:
    name = PurePosixPath(path).name
    require(bool(MODULE_SUFFIX_RE.search(name)), f"module path has unsupported suffix: {path}")
    name = MODULE_SUFFIX_RE.sub("", name)
    return name.replace("-", "_")


def is_module_file(path: Path) -> bool:
    return bool(MODULE_SUFFIX_RE.search(path.name))


def read_metadata_text(path: Path, where: str) -> list[str]:
    require_plain_file(path, where)
    data = path.read_bytes()
    require(len(data) <= MAX_METADATA_BYTES, f"{where}: exceeds metadata size bound")
    require(data.endswith(b"\n"), f"{where}: missing trailing newline")
    require(b"\x00" not in data, f"{where}: contains NUL")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        reject(f"{where}: invalid UTF-8 at byte {exc.start}")
    lines = text.splitlines()
    for line_number, line in enumerate(lines, 1):
        require(
            len(line.encode("utf-8")) <= MAX_RUNTIME_LINE_BYTES,
            f"{where}:{line_number}: overlong metadata line",
        )
        require(
            all(ch == "\t" or ord(ch) >= 0x20 for ch in line),
            f"{where}:{line_number}: control character",
        )
    return lines


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    source: Path
    source_display: str
    sha256: str


@dataclass(frozen=True)
class Root:
    root_id: str
    kind: str
    partition: str
    slot: str
    state: str
    artifact_id: str
    artifact_sha256: str
    container_source: Path | None
    container_display: str | None
    directory: Path | None
    directory_display: str | None
    evidence_id: str
    metadata: dict[str, Any]


@dataclass(frozen=True)
class Artifact:
    kernel_name: str
    root_id: str
    path: str
    source: Path
    source_display: str
    sha256: str
    artifact_id: str
    source_class: str
    license_expression: str
    provenance: str
    redistribution: str
    provenance_evidence_id: str


@dataclass(frozen=True)
class Admission:
    kernel_name: str
    staged_path: str
    args: str
    parameters: dict[str, str]
    empirical_status: str
    empirical_method: str
    empirical_evidence_id: str | None
    expected_sig_ok: bool
    signature_evidence_id: str


@dataclass(frozen=True)
class Firmware:
    request_path: str
    source: Path
    source_display: str
    staged_path: str
    sha256: str
    requester_module: str
    request_timing: str
    evidence_id: str
    source_class: str
    license_expression: str
    provenance: str
    redistribution: str
    provenance_evidence_id: str


@dataclass(frozen=True)
class Sink:
    index: int
    kind: str
    path: str
    independence_id: str
    proof_id: str
    proof_sha256: str
    device_major: int | None
    device_minor: int | None
    sysfs_identity_sha256: str | None
    provisioning_evidence_id: str | None
    provisioning_sha256: str | None


@dataclass
class CompileResult:
    runtime_manifest: bytes
    copy_plan: bytes
    build_env: bytes
    report: bytes
    mode: str
    module_count: int
    firmware_count: int


def parse_evidence_catalog(
    raw: Any, spec_dir: Path
) -> dict[str, Evidence]:
    rows = strict_list(raw, "evidence_catalog")
    require(
        len(rows) <= MAX_EVIDENCE,
        f"evidence_catalog: exceeds {MAX_EVIDENCE} records",
    )
    catalog: dict[str, Evidence] = {}
    source_paths: dict[Path, str] = {}
    for index, row_raw in enumerate(rows):
        where = f"evidence_catalog[{index}]"
        row = strict_object(row_raw, where, {"id", "path", "sha256"})
        evidence_id = identifier(row["id"], f"{where}.id")
        require(
            evidence_id != "pending",
            f"{where}.id: 'pending' is reserved for non-creditable qualification",
        )
        require(evidence_id not in catalog, f"{where}.id: duplicate {evidence_id}")
        source, source_display = resolve_host_path(
            spec_dir, row["path"], f"{where}.path"
        )
        digest = sha256_pin(row["sha256"], f"{where}.sha256")
        require_plain_file(source, where)
        proof_size = source.stat().st_size
        require(proof_size > 0, f"{where}.path: proof artifact is empty")
        require(
            proof_size <= MAX_EVIDENCE_BYTES,
            f"{where}.path: proof artifact exceeds {MAX_EVIDENCE_BYTES} bytes",
        )
        actual_digest = hash_file(source)
        require(
            actual_digest == digest,
            f"{where}: SHA-256 mismatch: expected {digest}, observed {actual_digest}",
        )
        canonical_source = source.resolve()
        require(
            canonical_source not in source_paths,
            f"{where}.path: proof artifact already cataloged as "
            f"{source_paths.get(canonical_source)}",
        )
        source_paths[canonical_source] = evidence_id
        catalog[evidence_id] = Evidence(
            evidence_id=evidence_id,
            source=canonical_source,
            source_display=source_display,
            sha256=digest,
        )
    return catalog


def evidence_reference(
    value: Any,
    where: str,
    *,
    mode: str,
    catalog: dict[str, Evidence],
    uses: dict[str, set[str]],
    allow_pending: bool = True,
) -> str:
    text = clean_text(value, where, max_bytes=63)
    if text == "pending":
        require(
            allow_pending and mode == "qualification",
            f"{where}: pending evidence is non-creditable",
        )
        return text
    evidence_id = identifier(text, where)
    require(
        evidence_id in catalog,
        f"{where}: evidence {evidence_id!r} is absent from evidence_catalog",
    )
    uses.setdefault(evidence_id, set()).add(where)
    return evidence_id


def parse_identity(
    raw: Any,
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> tuple[dict[str, str], dict[str, str]]:
    require(isinstance(raw, dict), "identity: expected object")
    require(len(raw) <= MAX_IDENTITIES, f"identity: exceeds {MAX_IDENTITIES} records")
    missing = sorted(REQUIRED_IDENTITY_KEYS - set(raw))
    require(not missing, f"identity: missing required key(s): {', '.join(missing)}")
    values: dict[str, str] = {}
    evidence_ids: dict[str, str] = {}
    for key, pair_raw in raw.items():
        ident = identifier(key, f"identity key {key!r}")
        pair = strict_object(
            pair_raw,
            f"identity.{ident}",
            {"reviewed", "observed", "evidence_id"},
        )
        reviewed = non_placeholder(pair["reviewed"], f"identity.{ident}.reviewed")
        observed = non_placeholder(pair["observed"], f"identity.{ident}.observed")
        if ident.endswith(("_sha1", "_md5", "_digest")):
            reject(f"identity.{ident}: non-SHA-256 pin name is forbidden")
        if ident.endswith("_sha256"):
            reviewed = sha256_pin(reviewed, f"identity.{ident}.reviewed")
            observed = sha256_pin(observed, f"identity.{ident}.observed")
        require(
            reviewed == observed,
            f"identity.{ident}: reviewed/observed mismatch "
            f"({reviewed!r} != {observed!r})",
        )
        values[ident] = reviewed
        evidence_ids[ident] = evidence_reference(
            pair["evidence_id"],
            f"identity.{ident}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
    require(values["slot"] in {"_a", "_b"}, "identity.slot: expected '_a' or '_b'")
    require(
        values["vbmeta_device_state"] in {"locked", "unlocked"},
        "identity.vbmeta_device_state: expected 'locked' or 'unlocked'",
    )
    require(
        values["verified_boot_state"] in {"green", "yellow", "orange"},
        "identity.verified_boot_state: expected a bootloader verified-boot state",
    )
    return values, evidence_ids


def parse_metadata_declaration(
    raw: Any,
    where: str,
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> dict[str, Any]:
    require(isinstance(raw, dict), f"{where}: expected object")
    state = raw.get("state")
    require(state in {"present", "absent"}, f"{where}.state: expected present|absent")
    if state == "present":
        item = strict_object(raw, where, {"state", "path", "sha256"})
        return {
            "state": "present",
            "path": canonical_relative(item["path"], f"{where}.path"),
            "sha256": sha256_pin(item["sha256"], f"{where}.sha256"),
        }
    item = strict_object(raw, where, {"state", "evidence_id"})
    return {
        "state": "absent",
        "evidence_id": evidence_reference(
            item["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        ),
    }


def parse_boot_chain(
    raw: Any,
    spec_dir: Path,
    identity_values: dict[str, str],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> list[Root]:
    boot = strict_object(
        raw,
        "boot_chain",
        {
            "inventory_complete",
            "dlkm_partitions_complete",
            "vendor_ramdisk_fragments_complete",
            "dlkm_discovery_evidence_id",
            "vendor_fragment_discovery_evidence_id",
            "roots",
        },
    )
    for key in (
        "inventory_complete",
        "dlkm_partitions_complete",
        "vendor_ramdisk_fragments_complete",
    ):
        require(boot[key] is True, f"boot_chain.{key}: must be true")
    evidence_reference(
        boot["dlkm_discovery_evidence_id"],
        "boot_chain.dlkm_discovery_evidence_id",
        mode=mode,
        catalog=catalog,
        uses=evidence_uses,
    )
    evidence_reference(
        boot["vendor_fragment_discovery_evidence_id"],
        "boot_chain.vendor_fragment_discovery_evidence_id",
        mode=mode,
        catalog=catalog,
        uses=evidence_uses,
    )

    roots_raw = strict_list(boot["roots"], "boot_chain.roots")
    require(bool(roots_raw), "boot_chain.roots: empty inventory")
    roots: list[Root] = []
    seen_ids: set[str] = set()
    seen_artifact_ids: set[str] = set()
    seen_partition_roots: set[tuple[str, str]] = set()
    target_slot = identity_values["slot"]

    for index, root_raw in enumerate(roots_raw):
        where = f"boot_chain.roots[{index}]"
        item = strict_object(
            root_raw,
            where,
            {
                "id",
                "kind",
                "partition",
                "slot",
                "state",
                "artifact_id",
                "artifact_sha256",
                "container_path",
                "directory",
                "evidence_id",
                "metadata",
            },
        )
        # Generated runtime keys add ``root.`` and a suffix; keeping root IDs
        # at 31 bytes guarantees every derived key remains below 64 bytes.
        root_id = identifier(item["id"], f"{where}.id", max_bytes=31)
        require(root_id not in seen_ids, f"{where}.id: duplicate root {root_id}")
        seen_ids.add(root_id)
        kind = identifier(item["kind"], f"{where}.kind")
        require(kind in ROOT_KINDS, f"{where}.kind: unknown root kind {kind}")
        partition = identifier(item["partition"], f"{where}.partition")
        if kind == "dlkm":
            require(
                partition.endswith("_dlkm"),
                f"{where}.partition: dlkm root must name a *_dlkm partition",
            )
        partition_key = (kind, partition)
        if kind != "vendor_ramdisk_fragment":
            require(
                partition_key not in seen_partition_roots,
                f"{where}: duplicate root for {kind}:{partition}",
            )
            seen_partition_roots.add(partition_key)
        slot = clean_text(item["slot"], f"{where}.slot", max_bytes=2)
        require(slot in {"_a", "_b"}, f"{where}.slot: expected '_a' or '_b'")
        require(
            slot == target_slot,
            f"{where}: wrong-slot artifact {slot}; reviewed slot is {target_slot}",
        )
        state = clean_text(item["state"], f"{where}.state")
        require(state in ROOT_STATES, f"{where}.state: invalid state {state!r}")
        artifact_id = identifier(item["artifact_id"], f"{where}.artifact_id")
        require(
            artifact_id not in seen_artifact_ids,
            f"{where}.artifact_id: duplicate {artifact_id}",
        )
        seen_artifact_ids.add(artifact_id)
        if state == "absent":
            require(
                item["artifact_sha256"] == "absent",
                f"{where}.artifact_sha256: absent roots must say 'absent'",
            )
            artifact_sha = "absent"
            require(
                item["container_path"] is None,
                f"{where}.container_path: absent roots must use null",
            )
            container_source = None
            container_display = None
        else:
            artifact_sha = sha256_pin(item["artifact_sha256"], f"{where}.artifact_sha256")
            require(
                item["container_path"] is not None,
                f"{where}.container_path: required for non-absent roots",
            )
            container_source, container_display = resolve_host_path(
                spec_dir, item["container_path"], f"{where}.container_path"
            )
            verify_file_pin(
                container_source,
                artifact_sha,
                f"{where}.container_path",
            )
            require(
                container_source.stat().st_size > 0,
                f"{where}.container_path: container artifact is empty",
            )
            container_source = container_source.resolve()

        if state == "module-bearing":
            require(item["directory"] is not None, f"{where}.directory: required")
            directory, directory_display = resolve_host_path(
                spec_dir, item["directory"], f"{where}.directory"
            )
            require_plain_directory(directory, f"{where}.directory")
        else:
            require(item["directory"] is None, f"{where}.directory: must be null")
            directory = None
            directory_display = None

        metadata_raw = strict_object(item["metadata"], f"{where}.metadata", METADATA_KEYS)
        metadata = {
            name: parse_metadata_declaration(
                metadata_raw[name],
                f"{where}.metadata.{name}",
                mode=mode,
                catalog=catalog,
                evidence_uses=evidence_uses,
            )
            for name in METADATA_KEYS
        }
        if state == "module-bearing":
            require(
                metadata["modules_dep"]["state"] == "present",
                f"{where}: a module-bearing root requires modules.dep",
            )
        else:
            require(
                all(metadata[name]["state"] == "absent" for name in METADATA_KEYS),
                f"{where}: absent/non-module-bearing roots must affirm metadata absence",
            )

        roots.append(
            Root(
                root_id=root_id,
                kind=kind,
                partition=partition,
                slot=slot,
                state=state,
                artifact_id=artifact_id,
                artifact_sha256=artifact_sha,
                container_source=container_source,
                container_display=container_display,
                directory=directory,
                directory_display=directory_display,
                evidence_id=evidence_reference(
                    item["evidence_id"],
                    f"{where}.evidence_id",
                    mode=mode,
                    catalog=catalog,
                    uses=evidence_uses,
                ),
                metadata=metadata,
            )
        )

    for required in REQUIRED_SINGLE_ROOTS:
        matches = [root for root in roots if (root.kind, root.partition) == required]
        require(
            len(matches) == 1,
            "boot_chain.roots: expected exactly one "
            f"{required[0]} root for partition {required[1]}",
        )
    dlkm_partitions = {root.partition for root in roots if root.kind == "dlkm"}
    missing_dlkm = sorted(REQUIRED_DLKM_PARTITIONS - dlkm_partitions)
    require(
        not missing_dlkm,
        "boot_chain.roots: *_dlkm inventory omits required partition(s): "
        f"{missing_dlkm}; discovered additional *_dlkm roots are permitted",
    )
    require(
        any(root.kind == "vendor_ramdisk_fragment" for root in roots),
        "boot_chain.roots: vendor ramdisk fragments require an explicit root "
        "(including an affirmative absent root)",
    )
    return roots


def derive_boot_chain_sha256(roots: list[Root]) -> str:
    """Hash only reviewed root identity, never local extraction path strings."""
    inventory = {
        "schema": "stock-kmi-boot-chain-inventory-v1",
        "roots": [
            {
                "artifact_id": root.artifact_id,
                "artifact_sha256": root.artifact_sha256,
                "id": root.root_id,
                "kind": root.kind,
                "partition": root.partition,
                "slot": root.slot,
                "state": root.state,
            }
            for root in sorted(roots, key=lambda item: item.root_id)
        ],
    }
    encoded = (
        json.dumps(
            inventory,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def parse_compliance(
    raw: Any,
    where: str,
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> dict[str, str]:
    row = strict_object(
        raw,
        where,
        {
            "source_class",
            "license_expression",
            "provenance",
            "redistribution",
            "evidence_id",
        },
    )
    source_class = clean_text(row["source_class"], f"{where}.source_class")
    redistribution = clean_text(
        row["redistribution"], f"{where}.redistribution"
    )
    if source_class == "pending" or redistribution == "pending":
        require(
            mode == "qualification",
            f"{where}: pending compliance classification is non-creditable",
        )
    else:
        require(
            source_class in SOURCE_CLASSES,
            f"{where}.source_class: unsupported class {source_class!r}",
        )
        require(
            redistribution in REDISTRIBUTION_CLASSES,
            f"{where}.redistribution: unsupported class {redistribution!r}",
        )
    license_expression = clean_text(
        row["license_expression"], f"{where}.license_expression"
    )
    provenance = clean_text(row["provenance"], f"{where}.provenance")
    for key, value in (
        ("license_expression", license_expression),
        ("provenance", provenance),
    ):
        if value == "pending":
            require(
                mode == "qualification",
                f"{where}.{key}: pending classification is non-creditable",
            )
        else:
            require(
                value.lower() not in PLACEHOLDERS,
                f"{where}.{key}: ambiguous placeholder {value!r}",
            )
    evidence_id = evidence_reference(
        row["evidence_id"],
        f"{where}.evidence_id",
        mode=mode,
        catalog=catalog,
        uses=evidence_uses,
    )
    return {
        "source_class": source_class,
        "license_expression": license_expression,
        "provenance": provenance,
        "redistribution": redistribution,
        "evidence_id": evidence_id,
    }


def governed_text(value: Any, where: str, mode: str) -> str:
    text = clean_text(value, where)
    if text == "pending":
        require(mode == "qualification", f"{where}: pending value is non-creditable")
    else:
        require(
            text.lower() not in PLACEHOLDERS,
            f"{where}: ambiguous placeholder {text!r}",
        )
    return text


def parse_governance(
    raw: Any,
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> dict[str, Any]:
    value = strict_object(
        raw,
        "governance",
        {
            "gate_a0",
            "accepted_platform_firmware",
            "update_security",
            "lifecycle_gate",
        },
    )
    gate = strict_object(
        value["gate_a0"],
        "governance.gate_a0",
        {
            "determination",
            "lawful_source",
            "extraction_static_analysis",
            "modified_environment_execution",
            "provider_exposure",
            "evidence_handling",
            "second_operator_path",
            "legacy_evidence",
            "evidence_id",
        },
    )
    determination = clean_text(
        gate["determination"], "governance.gate_a0.determination"
    )
    second_operator = clean_text(
        gate["second_operator_path"],
        "governance.gate_a0.second_operator_path",
    )
    legacy = clean_text(
        gate["legacy_evidence"], "governance.gate_a0.legacy_evidence"
    )
    lawful_source = clean_text(
        gate["lawful_source"], "governance.gate_a0.lawful_source"
    )
    extraction = clean_text(
        gate["extraction_static_analysis"],
        "governance.gate_a0.extraction_static_analysis",
    )
    execution = clean_text(
        gate["modified_environment_execution"],
        "governance.gate_a0.modified_environment_execution",
    )
    provider_exposure = clean_text(
        gate["provider_exposure"], "governance.gate_a0.provider_exposure"
    )
    evidence_handling = clean_text(
        gate["evidence_handling"], "governance.gate_a0.evidence_handling"
    )
    require(
        determination in {"affirmative", "pending"},
        "governance.gate_a0.determination: expected affirmative|pending",
    )
    require(
        second_operator in {"reproducible", "single_operator", "pending"},
        "governance.gate_a0.second_operator_path: invalid class",
    )
    require(
        legacy
        in {
            "none",
            "retrospective_record",
            "quarantined_reacquired",
            "pending",
        },
        "governance.gate_a0.legacy_evidence: invalid class",
    )
    require(
        lawful_source in {"authorized", "pending"},
        "governance.gate_a0.lawful_source: expected authorized|pending",
    )
    require(
        extraction in {"authorized", "pending"},
        "governance.gate_a0.extraction_static_analysis: "
        "expected authorized|pending",
    )
    require(
        execution in {"authorized", "pending"},
        "governance.gate_a0.modified_environment_execution: "
        "expected authorized|pending",
    )
    require(
        provider_exposure in {"authorized", "restricted", "prohibited", "pending"},
        "governance.gate_a0.provider_exposure: invalid class",
    )
    require(
        evidence_handling in {"approved", "pending"},
        "governance.gate_a0.evidence_handling: expected approved|pending",
    )
    if "pending" in {
        determination,
        lawful_source,
        extraction,
        execution,
        provider_exposure,
        evidence_handling,
        second_operator,
        legacy,
    }:
        require(
            mode == "qualification",
            "governance.gate_a0: pending determination is non-creditable",
        )
    gate_evidence = evidence_reference(
        gate["evidence_id"],
        "governance.gate_a0.evidence_id",
        mode=mode,
        catalog=catalog,
        uses=evidence_uses,
    )

    platform_rows = strict_list(
        value["accepted_platform_firmware"],
        "governance.accepted_platform_firmware",
    )
    require(
        bool(platform_rows),
        "governance.accepted_platform_firmware: explicit inventory is required",
    )
    platform: list[dict[str, str]] = []
    platform_ids: set[str] = set()
    for index, row_raw in enumerate(platform_rows):
        where = f"governance.accepted_platform_firmware[{index}]"
        row = strict_object(
            row_raw,
            where,
            {"artifact_id", "component", "load_stage", "sha256", "evidence_id"},
        )
        artifact_id = identifier(row["artifact_id"], f"{where}.artifact_id")
        require(
            artifact_id not in platform_ids,
            f"{where}.artifact_id: duplicate {artifact_id}",
        )
        platform_ids.add(artifact_id)
        component = non_placeholder(row["component"], f"{where}.component")
        load_stage = identifier(row["load_stage"], f"{where}.load_stage")
        require(
            load_stage in PLATFORM_FIRMWARE_STAGES,
            f"{where}.load_stage: not demonstrably pre-Expose",
        )
        digest = sha256_pin(row["sha256"], f"{where}.sha256")
        evidence_id = evidence_reference(
            row["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        platform.append(
            {
                "artifact_id": artifact_id,
                "component": component,
                "load_stage": load_stage,
                "sha256": digest,
                "evidence_id": evidence_id,
            }
        )

    update = strict_object(
        value["update_security"],
        "governance.update_security",
        {"owner", "review_trigger", "evidence_id"},
    )
    update_value = {
        "owner": governed_text(
            update["owner"], "governance.update_security.owner", mode
        ),
        "review_trigger": governed_text(
            update["review_trigger"],
            "governance.update_security.review_trigger",
            mode,
        ),
        "evidence_id": evidence_reference(
            update["evidence_id"],
            "governance.update_security.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        ),
    }
    lifecycle = strict_object(
        value["lifecycle_gate"],
        "governance.lifecycle_gate",
        {"owner", "action", "trigger", "evidence_id"},
    )
    lifecycle_action = clean_text(
        lifecycle["action"], "governance.lifecycle_gate.action"
    )
    require(
        lifecycle_action
        in {"native_replacement", "device_demotion", "device_retirement", "pending"},
        "governance.lifecycle_gate.action: invalid action",
    )
    if lifecycle_action == "pending":
        require(
            mode == "qualification",
            "governance.lifecycle_gate.action: pending action is non-creditable",
        )
    lifecycle_value = {
        "owner": governed_text(
            lifecycle["owner"], "governance.lifecycle_gate.owner", mode
        ),
        "action": lifecycle_action,
        "trigger": governed_text(
            lifecycle["trigger"], "governance.lifecycle_gate.trigger", mode
        ),
        "evidence_id": evidence_reference(
            lifecycle["evidence_id"],
            "governance.lifecycle_gate.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        ),
    }
    return {
        "gate_a0": {
            "determination": determination,
            "lawful_source": lawful_source,
            "extraction_static_analysis": extraction,
            "modified_environment_execution": execution,
            "provider_exposure": provider_exposure,
            "evidence_handling": evidence_handling,
            "second_operator_path": second_operator,
            "legacy_evidence": legacy,
            "evidence_id": gate_evidence,
        },
        "accepted_platform_firmware": sorted(
            platform, key=lambda item: item["artifact_id"]
        ),
        "update_security": update_value,
        "lifecycle_gate": lifecycle_value,
    }


def parse_artifacts(
    raw: Any,
    roots: list[Root],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> tuple[
    list[Artifact],
    dict[str, list[Artifact]],
    dict[tuple[str, str], Artifact],
    dict[tuple[str, str], Artifact],
]:
    artifacts_raw = strict_list(raw, "artifacts")
    require(len(artifacts_raw) <= MAX_MODULES * 8, "artifacts: inventory is unbounded")
    root_by_id = {root.root_id: root for root in roots}
    artifacts: list[Artifact] = []
    by_name: dict[str, list[Artifact]] = {}
    by_root_path: dict[tuple[str, str], Artifact] = {}
    by_root_name: dict[tuple[str, str], Artifact] = {}
    artifact_ids: set[str] = set()

    for index, artifact_raw in enumerate(artifacts_raw):
        where = f"artifacts[{index}]"
        item = strict_object(
            artifact_raw,
            where,
            {
                "kernel_name",
                "source_root_id",
                "path",
                "sha256",
                "artifact_id",
                "compliance",
            },
        )
        kernel_name = identifier(item["kernel_name"], f"{where}.kernel_name")
        root_id = identifier(item["source_root_id"], f"{where}.source_root_id")
        require(root_id in root_by_id, f"{where}: unknown root {root_id}")
        root = root_by_id[root_id]
        require(
            root.state == "module-bearing" and root.directory is not None,
            f"{where}: root {root_id} is not module-bearing",
        )
        path = canonical_relative(item["path"], f"{where}.path")
        require(
            path.endswith(".ko"),
            f"{where}.path: compressed modules are unsupported by manifest v1",
        )
        require(
            module_name_from_path(path) == kernel_name,
            f"{where}: kernel_name does not match filename {path}",
        )
        digest = sha256_pin(item["sha256"], f"{where}.sha256")
        artifact_id = identifier(item["artifact_id"], f"{where}.artifact_id")
        require(artifact_id not in artifact_ids, f"{where}: duplicate artifact_id {artifact_id}")
        artifact_ids.add(artifact_id)
        source = root.directory.joinpath(*PurePosixPath(path).parts)
        source_display = str(PurePosixPath(root.directory_display or "") / path)
        verify_runtime_artifact_pin(source, digest, where)
        compliance = parse_compliance(
            item["compliance"],
            f"{where}.compliance",
            mode=mode,
            catalog=catalog,
            evidence_uses=evidence_uses,
        )
        artifact = Artifact(
            kernel_name=kernel_name,
            root_id=root_id,
            path=path,
            source=source.resolve(),
            source_display=source_display,
            sha256=digest,
            artifact_id=artifact_id,
            source_class=compliance["source_class"],
            license_expression=compliance["license_expression"],
            provenance=compliance["provenance"],
            redistribution=compliance["redistribution"],
            provenance_evidence_id=compliance["evidence_id"],
        )
        key = (root_id, path)
        require(key not in by_root_path, f"{where}: duplicate root/path {root_id}:{path}")
        name_key = (root_id, kernel_name)
        require(
            name_key not in by_root_name,
            f"{where}: duplicate kernel name {kernel_name} within root {root_id}",
        )
        by_name.setdefault(kernel_name, []).append(artifact)
        by_root_path[key] = artifact
        by_root_name[name_key] = artifact
        artifacts.append(artifact)

    # @ref LLP 0137#stock-kmi-kernel-module-contract — inventory means every
    # module artifact in each discovered root, not only the desired union.
    for root in roots:
        if root.state != "module-bearing" or root.directory is None:
            continue
        discovered: set[str] = set()
        for path in root.directory.rglob("*"):
            if path.is_symlink() and is_module_file(path):
                reject(f"root {root.root_id}: symlink module is not attestable: {path}")
            if path.is_file() and is_module_file(path):
                discovered.add(path.relative_to(root.directory).as_posix())
        declared = {
            artifact.path for artifact in artifacts if artifact.root_id == root.root_id
        }
        missing = sorted(discovered - declared)
        phantom = sorted(declared - discovered)
        require(
            not missing and not phantom,
            f"root {root.root_id}: artifact inventory mismatch; "
            f"undeclared={missing}, missing={phantom}",
        )
    return artifacts, by_name, by_root_path, by_root_name


def parse_dependency_resolutions(
    raw: Any,
    roots: list[Root],
    by_root_path: dict[tuple[str, str], Artifact],
    by_root_name: dict[tuple[str, str], Artifact],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> dict[tuple[str, str], Artifact]:
    rows = strict_list(raw, "dependency_resolutions")
    root_ids = {root.root_id for root in roots}
    resolutions: dict[tuple[str, str], Artifact] = {}
    for index, row_raw in enumerate(rows):
        where = f"dependency_resolutions[{index}]"
        row = strict_object(
            row_raw,
            where,
            {
                "from_root_id",
                "from_module",
                "dependency_path",
                "to_root_id",
                "to_path",
                "rationale",
                "evidence_id",
            },
        )
        from_root = identifier(row["from_root_id"], f"{where}.from_root_id")
        from_module = identifier(row["from_module"], f"{where}.from_module")
        dependency_path = canonical_relative(
            row["dependency_path"], f"{where}.dependency_path"
        )
        to_root = identifier(row["to_root_id"], f"{where}.to_root_id")
        to_path = canonical_relative(row["to_path"], f"{where}.to_path")
        require(from_root in root_ids and to_root in root_ids, f"{where}: unknown root")
        from_artifact = by_root_name.get((from_root, from_module))
        require(
            from_artifact is not None,
            f"{where}: unknown from_module {from_module} in root {from_root}",
        )
        require(from_root != to_root, f"{where}: same-root override is forbidden")
        target = by_root_path.get((to_root, to_path))
        require(target is not None, f"{where}: target artifact {to_root}:{to_path} missing")
        require(
            (from_root, dependency_path) not in by_root_path,
            f"{where}: wrong-root override; {dependency_path} exists in {from_root}",
        )
        non_placeholder(row["rationale"], f"{where}.rationale")
        evidence_reference(
            row["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        key = (from_artifact.artifact_id, dependency_path)
        require(key not in resolutions, f"{where}: duplicate resolution")
        resolutions[key] = target
    return resolutions


def metadata_path(root: Root, declaration: dict[str, Any], where: str) -> Path:
    require(root.directory is not None, f"{where}: root directory unavailable")
    path = root.directory.joinpath(*PurePosixPath(declaration["path"]).parts)
    verify_metadata_pin(path, declaration["sha256"], where)
    return path


def parse_dependency_metadata(
    roots: list[Root],
    artifacts: list[Artifact],
    by_root_path: dict[tuple[str, str], Artifact],
    by_root_name: dict[tuple[str, str], Artifact],
    resolutions: dict[tuple[str, str], Artifact],
) -> tuple[
    dict[str, set[str]],
    dict[str, set[str]],
    dict[str, set[str]],
    list[dict[str, str]],
]:
    hard = {artifact.artifact_id: set() for artifact in artifacts}
    soft_pre = {artifact.artifact_id: set() for artifact in artifacts}
    soft_post = {artifact.artifact_id: set() for artifact in artifacts}
    seen_dep_lhs: set[str] = set()
    seen_soft_primary: set[str] = set()
    used_resolutions: set[tuple[str, str, str]] = set()
    metadata_report: list[dict[str, str]] = []

    for root in roots:
        if root.state != "module-bearing":
            continue
        dep_decl = root.metadata["modules_dep"]
        dep_file = metadata_path(
            root, dep_decl, f"root {root.root_id} modules.dep"
        )
        metadata_report.append(
            {
                "root_id": root.root_id,
                "kind": "modules_dep",
                "path": str(dep_file.resolve()),
                "sha256": dep_decl["sha256"],
            }
        )
        for line_number, raw_line in enumerate(
            read_metadata_text(dep_file, f"root {root.root_id} modules.dep"), 1
        ):
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            require(
                line.count(":") == 1,
                f"{dep_file}:{line_number}: malformed modules.dep record",
            )
            lhs_raw, rhs_raw = line.split(":", 1)
            lhs_path = canonical_relative(
                lhs_raw.strip(), f"{dep_file}:{line_number} lhs"
            )
            lhs = by_root_path.get((root.root_id, lhs_path))
            require(
                lhs is not None,
                f"{dep_file}:{line_number}: lhs artifact {lhs_path} is absent "
                f"from root {root.root_id}",
            )
            require(
                lhs.artifact_id not in seen_dep_lhs,
                f"{dep_file}:{line_number}: duplicate modules.dep lhs {lhs.artifact_id}",
            )
            seen_dep_lhs.add(lhs.artifact_id)
            for dep_raw in rhs_raw.split():
                dep_path = canonical_relative(
                    dep_raw, f"{dep_file}:{line_number} dependency"
                )
                target = by_root_path.get((root.root_id, dep_path))
                if target is None:
                    key = (lhs.artifact_id, dep_path)
                    target = resolutions.get(key)
                    require(
                        target is not None,
                        f"{dep_file}:{line_number}: unresolved dependency {dep_path} "
                        f"for {lhs.kernel_name}; add an explicit multi-root resolution",
                    )
                    used_resolutions.add(key)
                hard[lhs.artifact_id].add(target.artifact_id)

        soft_decl = root.metadata["modules_softdep"]
        if soft_decl["state"] == "present":
            soft_file = metadata_path(
                root, soft_decl, f"root {root.root_id} modules.softdep"
            )
            metadata_report.append(
                {
                    "root_id": root.root_id,
                    "kind": "modules_softdep",
                    "path": str(soft_file.resolve()),
                    "sha256": soft_decl["sha256"],
                }
            )
            for line_number, raw_line in enumerate(
                read_metadata_text(
                    soft_file, f"root {root.root_id} modules.softdep"
                ),
                1,
            ):
                line = raw_line.split("#", 1)[0].strip()
                if not line:
                    continue
                tokens = line.split()
                require(
                    len(tokens) >= 4 and tokens[0] == "softdep",
                    f"{soft_file}:{line_number}: malformed softdep",
                )
                primary = identifier(
                    tokens[1], f"{soft_file}:{line_number} primary module"
                ).replace("-", "_")
                primary_artifact = by_root_name.get((root.root_id, primary))
                require(
                    primary_artifact is not None,
                    f"{soft_file}:{line_number}: unknown {primary} in {root.root_id}",
                )
                require(
                    primary_artifact.artifact_id not in seen_soft_primary,
                    f"{soft_file}:{line_number}: duplicate softdep for "
                    f"{primary_artifact.artifact_id}",
                )
                seen_soft_primary.add(primary_artifact.artifact_id)
                destination: set[str] | None = None
                saw_marker = False
                for token in tokens[2:]:
                    if token == "pre:":
                        destination = soft_pre[primary_artifact.artifact_id]
                        saw_marker = True
                    elif token == "post:":
                        destination = soft_post[primary_artifact.artifact_id]
                        saw_marker = True
                    else:
                        require(
                            destination is not None,
                            f"{soft_file}:{line_number}: dependency before pre:/post:",
                        )
                        dep_name = identifier(
                            token.replace("-", "_"),
                            f"{soft_file}:{line_number} dependency",
                        )
                        dependency_artifact = by_root_name.get(
                            (root.root_id, dep_name)
                        )
                        require(
                            dependency_artifact is not None,
                            f"{soft_file}:{line_number}: unresolved or ambiguous "
                            f"softdep {dep_name} in {root.root_id}",
                        )
                        destination.add(dependency_artifact.artifact_id)
                require(saw_marker, f"{soft_file}:{line_number}: missing pre:/post:")

        load_decl = root.metadata["modules_load"]
        if load_decl["state"] == "present":
            load_file = metadata_path(
                root, load_decl, f"root {root.root_id} modules.load"
            )
            metadata_report.append(
                {
                    "root_id": root.root_id,
                    "kind": "modules_load",
                    "path": str(load_file.resolve()),
                    "sha256": load_decl["sha256"],
                }
            )
            seen_load: set[str] = set()
            for line_number, raw_line in enumerate(
                read_metadata_text(load_file, f"root {root.root_id} modules.load"),
                1,
            ):
                line = raw_line.split("#", 1)[0].strip()
                if not line:
                    continue
                require(
                    len(line.split()) == 1,
                    f"{load_file}:{line_number}: modules.load options are forbidden",
                )
                if "/" in line or ".ko" in line:
                    load_path = canonical_relative(
                        line, f"{load_file}:{line_number} module path"
                    )
                    target = by_root_path.get((root.root_id, load_path))
                else:
                    load_name = identifier(
                        line.replace("-", "_"),
                        f"{load_file}:{line_number} module name",
                    )
                    target = by_root_name.get((root.root_id, load_name))
                require(
                    target is not None,
                    f"{load_file}:{line_number}: unresolved or wrong-root module {line}",
                )
                require(
                    target.artifact_id not in seen_load,
                    f"{load_file}:{line_number}: duplicate modules.load entry "
                    f"{target.kernel_name}",
                )
                seen_load.add(target.artifact_id)

        ueventd_decl = root.metadata["ueventd"]
        if ueventd_decl["state"] == "present":
            ueventd_file = metadata_path(
                root, ueventd_decl, f"root {root.root_id} ueventd metadata"
            )
            read_metadata_text(
                ueventd_file, f"root {root.root_id} ueventd metadata"
            )
            metadata_report.append(
                {
                    "root_id": root.root_id,
                    "kind": "ueventd",
                    "path": str(ueventd_file.resolve()),
                    "sha256": ueventd_decl["sha256"],
                }
            )

    declared_ids = {artifact.artifact_id for artifact in artifacts}
    missing_lhs = sorted(declared_ids - seen_dep_lhs)
    require(
        not missing_lhs,
        f"modules.dep inventory omits artifact(s): {', '.join(missing_lhs)}",
    )
    unused = sorted(set(resolutions) - used_resolutions)
    require(not unused, f"unused dependency resolution(s): {unused}")
    return hard, soft_pre, soft_post, metadata_report


def parse_subsystems(
    raw: Any,
    by_artifact_id: dict[str, Artifact],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> list[str]:
    rows = strict_list(raw, "subsystems")
    require(bool(rows), "subsystems: at least one audited subsystem is required")
    seen_ids: set[str] = set()
    roots: list[str] = []
    for index, row_raw in enumerate(rows):
        where = f"subsystems[{index}]"
        row = strict_object(
            row_raw,
            where,
            {"id", "rationale", "root_modules", "evidence_id"},
        )
        subsystem_id = identifier(row["id"], f"{where}.id")
        require(subsystem_id not in seen_ids, f"{where}: duplicate id {subsystem_id}")
        seen_ids.add(subsystem_id)
        non_placeholder(row["rationale"], f"{where}.rationale")
        evidence_reference(
            row["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        module_rows = strict_list(row["root_modules"], f"{where}.root_modules")
        require(bool(module_rows), f"{where}.root_modules: empty")
        seen_modules: set[str] = set()
        for module_index, module_raw in enumerate(module_rows):
            artifact_id = identifier(
                module_raw, f"{where}.root_modules[{module_index}]"
            )
            require(
                artifact_id in by_artifact_id,
                f"{where}: unknown root artifact {artifact_id}",
            )
            require(
                artifact_id not in seen_modules,
                f"{where}: duplicate root artifact {artifact_id}",
            )
            seen_modules.add(artifact_id)
            roots.append(artifact_id)
    return roots


def dependency_closure(root_names: list[str], graph: dict[str, set[str]]) -> set[str]:
    closure: set[str] = set()
    stack = list(reversed(root_names))
    while stack:
        module = stack.pop()
        if module in closure:
            continue
        closure.add(module)
        stack.extend(sorted(graph[module], reverse=True))
    return closure


def validate_module_arguments(
    args: str, parameter_names: set[str], where: str
) -> None:
    if not args:
        return
    require("'" not in args and '"' not in args, f"{where}: quotes are forbidden")
    tokens = args.split(" ")
    require(
        all(tokens) and " ".join(tokens) == args,
        f"{where}: arguments require single-space separators",
    )
    seen: set[str] = set()
    for token in tokens:
        require("=" in token, f"{where}: expected identifier=value token {token!r}")
        key_raw, value = token.split("=", 1)
        key = identifier(key_raw, f"{where} key")
        require(bool(value), f"{where}: empty value for {key}")
        require(key not in seen, f"{where}: duplicate argument key {key}")
        seen.add(key)
        require(
            key in parameter_names,
            f"{where}: argument {key} lacks an expected_parameters attestation",
        )


def strongly_connected_components(
    nodes: set[str], graph: dict[str, set[str]]
) -> list[frozenset[str]]:
    index = 0
    indices: dict[str, int] = {}
    lowlink: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    components: list[frozenset[str]] = []

    def visit(node: str) -> None:
        nonlocal index
        indices[node] = index
        lowlink[node] = index
        index += 1
        stack.append(node)
        on_stack.add(node)
        for dependency in sorted(graph[node] & nodes):
            if dependency not in indices:
                visit(dependency)
                lowlink[node] = min(lowlink[node], lowlink[dependency])
            elif dependency in on_stack:
                lowlink[node] = min(lowlink[node], indices[dependency])
        if lowlink[node] == indices[node]:
            component: set[str] = set()
            while True:
                member = stack.pop()
                on_stack.remove(member)
                component.add(member)
                if member == node:
                    break
            components.append(frozenset(component))

    for node in sorted(nodes):
        if node not in indices:
            visit(node)
    return components


def parse_cycle_justifications(
    raw: Any,
    closure: set[str],
    graph: dict[str, set[str]],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> dict[str, frozenset[str]]:
    rows = strict_list(raw, "cycle_justifications")
    supplied: dict[frozenset[str], str] = {}
    for index, row_raw in enumerate(rows):
        where = f"cycle_justifications[{index}]"
        row = strict_object(
            row_raw, where, {"modules", "rationale", "evidence_id"}
        )
        module_values = strict_list(row["modules"], f"{where}.modules")
        members = frozenset(
            identifier(value, f"{where}.modules") for value in module_values
        )
        require(
            len(members) == len(module_values) and bool(members),
            f"{where}.modules: empty or duplicate",
        )
        non_placeholder(row["rationale"], f"{where}.rationale")
        evidence = evidence_reference(
            row["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        require(members not in supplied, f"{where}: duplicate cycle justification")
        supplied[members] = evidence

    actual: set[frozenset[str]] = set()
    for component in strongly_connected_components(closure, graph):
        if len(component) > 1:
            actual.add(component)
        elif component:
            member = next(iter(component))
            if member in graph[member]:
                actual.add(component)
    missing = sorted([sorted(value) for value in actual - set(supplied)])
    unused = sorted([sorted(value) for value in set(supplied) - actual])
    require(not missing, f"dependency cycle(s) lack explicit justification: {missing}")
    require(not unused, f"cycle justification(s) do not match an exact cycle: {unused}")
    # A written rationale records why cyclic source metadata exists, but v1's
    # runtime grammar can encode only prior dependencies.  Without a separately
    # reviewed linear cut, emitting even a justified SCC would create a
    # manifest that Stage0 cannot execute or preparse canonically.
    # @ref LLP 0137#stock-kmi-kernel-module-contract — fail closed before load.
    require(
        not actual,
        "dependency cycle(s) are justified but cannot be represented by "
        f"{RUNTIME_HEADER}: {sorted(sorted(value) for value in actual)}",
    )
    return {}


def parse_admission(
    raw: Any,
    mode: str,
    closure: set[str],
    by_artifact_id: dict[str, Artifact],
    hard: dict[str, set[str]],
    soft_pre: dict[str, set[str]],
    soft_post: dict[str, set[str]],
    cycle_membership: dict[str, frozenset[str]],
    claimed_roots: set[str],
    *,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> tuple[list[str], dict[str, Admission]]:
    admission_raw = strict_object(raw, "admission", {"load_order", "modules"})
    load_rows = strict_list(admission_raw["load_order"], "admission.load_order")
    require(len(load_rows) <= MAX_MODULES, f"admission.load_order exceeds {MAX_MODULES}")
    load_order = [
        identifier(value, f"admission.load_order[{index}]")
        for index, value in enumerate(load_rows)
    ]
    require(
        len(set(load_order)) == len(load_order),
        "admission.load_order: duplicate module",
    )
    require(
        set(load_order) == closure,
        "admission.load_order is not the exact audited closure; "
        f"missing={sorted(closure - set(load_order))}, "
        f"extra={sorted(set(load_order) - closure)}",
    )

    modules_raw = strict_list(admission_raw["modules"], "admission.modules")
    admissions: dict[str, Admission] = {}
    destinations: set[str] = set()
    parameter_count = 0
    for index, module_raw in enumerate(modules_raw):
        where = f"admission.modules[{index}]"
        row = strict_object(
            module_raw,
            where,
            {
                "kernel_name",
                "artifact_id",
                "source_root_id",
                "source_path",
                "staged_path",
                "args",
                "expected_parameters",
                "dependency_closed",
                "empirical",
                "expected_sig_ok",
                "signature_evidence_id",
            },
        )
        artifact_id = identifier(row["artifact_id"], f"{where}.artifact_id")
        require(
            artifact_id in by_artifact_id,
            f"{where}: unknown artifact {artifact_id}",
        )
        artifact = by_artifact_id[artifact_id]
        name = identifier(row["kernel_name"], f"{where}.kernel_name")
        require(
            name == artifact.kernel_name,
            f"{where}: kernel_name does not match selected artifact {artifact_id}",
        )
        source_root_id = identifier(
            row["source_root_id"], f"{where}.source_root_id"
        )
        source_path = canonical_relative(
            row["source_path"], f"{where}.source_path"
        )
        require(
            source_root_id == artifact.root_id and source_path == artifact.path,
            f"{where}: source root/path does not match selected artifact {artifact_id}",
        )
        require(
            artifact_id not in admissions,
            f"{where}: duplicate artifact {artifact_id}",
        )
        require(
            all(existing.kernel_name != name for existing in admissions.values()),
            f"{where}: admitted union selects multiple artifacts named {name}",
        )
        destination = canonical_absolute(
            row["staged_path"], f"{where}.staged_path", "/lib/modules/stock-kmi"
        )
        require(
            bool(MODULE_SUFFIX_RE.search(destination)),
            f"{where}.staged_path: unsupported module suffix",
        )
        require(destination not in destinations, f"{where}: duplicate staged path")
        destinations.add(destination)
        args = clean_text(
            row["args"],
            f"{where}.args",
            allow_empty=True,
            max_bytes=MAX_ARGUMENT_BYTES,
        )
        require(
            row["dependency_closed"] is True,
            f"{where}.dependency_closed: must explicitly be true",
        )
        parameters_raw = row["expected_parameters"]
        require(isinstance(parameters_raw, dict), f"{where}.expected_parameters: object")
        parameters: dict[str, str] = {}
        for parameter_name_raw, expected_raw in parameters_raw.items():
            parameter_name = identifier(
                parameter_name_raw, f"{where}.expected_parameters key"
            )
            expected = clean_text(
                expected_raw,
                f"{where}.expected_parameters.{parameter_name}",
                allow_empty=True,
                max_bytes=MAX_TEXT_BYTES,
            )
            parameters[parameter_name] = expected
            parameter_count += 1
        validate_module_arguments(args, set(parameters), f"{where}.args")
        empirical = strict_object(
            row["empirical"],
            f"{where}.empirical",
            {"status", "method", "evidence_id"},
        )
        status_value = clean_text(empirical["status"], f"{where}.empirical.status")
        require(
            status_value in {"necessary", "dependency_only", "pending"},
            f"{where}.empirical.status: expected "
            "necessary|dependency_only|pending",
        )
        if status_value == "necessary":
            method = identifier(empirical["method"], f"{where}.empirical.method")
            require(
                method in EMPIRICAL_METHODS,
                f"{where}.empirical.method: unsupported method {method}",
            )
            evidence_id = evidence_reference(
                empirical["evidence_id"],
                f"{where}.empirical.evidence_id",
                mode=mode,
                catalog=catalog,
                uses=evidence_uses,
            )
        elif status_value == "pending":
            method = clean_text(empirical["method"], f"{where}.empirical.method")
            require(method == "pending", f"{where}: pending audit must use method=pending")
            require(
                mode == "qualification",
                f"{where}: pending empirical status is non-creditable",
            )
            evidence_id = evidence_reference(
                empirical["evidence_id"],
                f"{where}.empirical.evidence_id",
                mode=mode,
                catalog=catalog,
                uses=evidence_uses,
            )
        else:
            method = clean_text(empirical["method"], f"{where}.empirical.method")
            require(
                method == "dependency_graph",
                f"{where}: dependency_only must use method=dependency_graph",
            )
            require(
                empirical["evidence_id"] is None,
                f"{where}: dependency_only must use evidence_id=null",
            )
            require(
                artifact_id not in claimed_roots,
                f"{where}: subsystem root {artifact_id} cannot be dependency_only",
            )
            evidence_id = None
        expected_sig_ok = row["expected_sig_ok"]
        require(
            isinstance(expected_sig_ok, bool),
            f"{where}.expected_sig_ok: expected boolean",
        )
        signature_evidence_id = evidence_reference(
            row["signature_evidence_id"],
            f"{where}.signature_evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        admissions[artifact_id] = Admission(
            kernel_name=name,
            staged_path=destination,
            args=args,
            parameters=parameters,
            empirical_status=status_value,
            empirical_method=method,
            empirical_evidence_id=evidence_id,
            expected_sig_ok=expected_sig_ok,
            signature_evidence_id=signature_evidence_id,
        )

    require(
        set(admissions) == closure,
        "admission.modules is not the exact audited closure; "
        f"missing={sorted(closure - set(admissions))}, "
        f"extra={sorted(set(admissions) - closure)}",
    )
    require(parameter_count <= MAX_PARAMETERS, "admission: too many parameters")

    positions = {name: index for index, name in enumerate(load_order)}

    def same_justified_cycle(left: str, right: str) -> bool:
        return (
            left in cycle_membership
            and cycle_membership.get(left) == cycle_membership.get(right)
        )

    for module in closure:
        for dependency in hard[module] | soft_pre[module]:
            if dependency not in closure or same_justified_cycle(module, dependency):
                continue
            require(
                positions[dependency] < positions[module],
                f"admission.load_order: {dependency} must precede {module}",
            )
        for dependency in soft_post[module]:
            if dependency not in closure or same_justified_cycle(module, dependency):
                continue
            require(
                positions[module] < positions[dependency],
                f"admission.load_order: softdep post module {dependency} "
                f"must follow {module}",
            )
    return load_order, admissions


def parse_firmware(
    raw: Any,
    spec_dir: Path,
    admissions: dict[str, Admission],
    *,
    mode: str,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> list[Firmware]:
    rows = strict_list(raw, "firmware")
    require(len(rows) <= MAX_FIRMWARE, f"firmware exceeds {MAX_FIRMWARE}")
    firmware: list[Firmware] = []
    request_paths: set[str] = set()
    staged_paths: set[str] = set()
    for index, row_raw in enumerate(rows):
        where = f"firmware[{index}]"
        row = strict_object(
            row_raw,
            where,
            {
                "request_path",
                "source_path",
                "staged_path",
                "sha256",
                "requester_module",
                "request_timing",
                "evidence_id",
                "compliance",
            },
        )
        request_path = canonical_relative(row["request_path"], f"{where}.request_path")
        source, source_display = resolve_host_path(
            spec_dir, row["source_path"], f"{where}.source_path"
        )
        digest = sha256_pin(row["sha256"], f"{where}.sha256")
        verify_runtime_artifact_pin(source, digest, where)
        staged = canonical_absolute(
            row["staged_path"], f"{where}.staged_path", "/lib/firmware"
        )
        require(
            staged == f"/lib/firmware/{request_path}",
            f"{where}.staged_path: must preserve the kernel request path",
        )
        requester = identifier(row["requester_module"], f"{where}.requester_module")
        require(
            any(item.kernel_name == requester for item in admissions.values()),
            f"{where}: requester is outside admitted union",
        )
        timing = identifier(row["request_timing"], f"{where}.request_timing")
        require(
            timing in {"synchronous", "late", "asynchronous"},
            f"{where}.request_timing: invalid timing {timing}",
        )
        # @ref LLP 0137#stock-kmi-kernel-module-contract — the V1 credit
        # boundary can attribute only requests made synchronously inside PID
        # 1's finit_module window.  Do not emit a manifest the runtime must
        # inevitably reject, even for a qualification build.
        require(
            timing == "synchronous",
            f"{where}.request_timing: stock-kmi-manifest-v1 supports only "
            "synchronous firmware requests",
        )
        evidence_id = evidence_reference(
            row["evidence_id"],
            f"{where}.evidence_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        compliance = parse_compliance(
            row["compliance"],
            f"{where}.compliance",
            mode=mode,
            catalog=catalog,
            evidence_uses=evidence_uses,
        )
        require(request_path not in request_paths, f"{where}: duplicate request_path")
        require(staged not in staged_paths, f"{where}: duplicate staged_path")
        request_paths.add(request_path)
        staged_paths.add(staged)
        firmware.append(
            Firmware(
                request_path=request_path,
                source=source.resolve(),
                source_display=source_display,
                staged_path=staged,
                sha256=digest,
                requester_module=requester,
                request_timing=timing,
                evidence_id=evidence_id,
                source_class=compliance["source_class"],
                license_expression=compliance["license_expression"],
                provenance=compliance["provenance"],
                redistribution=compliance["redistribution"],
                provenance_evidence_id=compliance["evidence_id"],
            )
        )
    return firmware


def parse_signature_policy(raw: Any) -> int:
    policy = strict_object(
        raw,
        "signature_policy",
        {"module_sig_protect", "firmware_fallback_disabled", "expected_taint"},
    )
    require(
        policy["module_sig_protect"] is True,
        "signature_policy.module_sig_protect: must be true",
    )
    require(
        policy["firmware_fallback_disabled"] is True,
        "signature_policy.firmware_fallback_disabled: must be true",
    )
    expected_taint = policy["expected_taint"]
    require(
        isinstance(expected_taint, int)
        and not isinstance(expected_taint, bool)
        and 0 <= expected_taint <= (2**64 - 1),
        "signature_policy.expected_taint: expected unsigned 64-bit decimal",
    )
    return expected_taint


def parse_sinks(
    raw: Any,
    mode: str,
    *,
    catalog: dict[str, Evidence],
    evidence_uses: dict[str, set[str]],
) -> list[Sink]:
    rows = strict_list(raw, "evidence_sinks")
    require(len(rows) == 2, "evidence_sinks: exactly two sinks are required")
    sinks: list[Sink] = []
    for row_index, row_raw in enumerate(rows):
        where = f"evidence_sinks[{row_index}]"
        row = strict_object(
            row_raw,
            where,
            {
                "index",
                "kind",
                "path",
                "independence_id",
                "proof_id",
                "pre_transaction",
                "required_modules",
                "provisioning",
            },
        )
        index = row["index"]
        require(
            isinstance(index, int) and not isinstance(index, bool) and index in {0, 1},
            f"{where}.index: expected 0|1",
        )
        kind = identifier(row["kind"], f"{where}.kind")
        require(
            kind in ALLOWED_SINK_KINDS,
            f"{where}.kind: unsupported pre-transaction sink {kind}",
        )
        path = canonical_absolute(row["path"], f"{where}.path")
        require(
            not any(
                path == prefix or path.startswith(prefix + "/")
                for prefix in FORBIDDEN_SINK_PREFIXES
            ),
            f"{where}.path: UFS/rootfs-backed paths do not qualify",
        )
        independence_id = non_placeholder(
            row["independence_id"], f"{where}.independence_id"
        )
        proof_id = evidence_reference(
            row["proof_id"],
            f"{where}.proof_id",
            mode=mode,
            catalog=catalog,
            uses=evidence_uses,
        )
        proof_sha256 = (
            "pending" if proof_id == "pending" else catalog[proof_id].sha256
        )
        provisioning_raw = row["provisioning"]
        if index == 0:
            require(
                provisioning_raw is None,
                f"{where}.provisioning: sink 0 must use null",
            )
            device_major = None
            device_minor = None
            sysfs_identity_sha256 = None
            provisioning_evidence_id = None
            provisioning_sha256 = None
        else:
            provisioning = strict_object(
                provisioning_raw,
                f"{where}.provisioning",
                {
                    "major",
                    "minor",
                    "driver_builtin",
                    "sysfs_identity_sha256",
                    "evidence_id",
                },
            )
            device_major = provisioning["major"]
            device_minor = provisioning["minor"]
            for field_name, number in (
                ("major", device_major),
                ("minor", device_minor),
            ):
                maximum = 4095 if field_name == "major" else 1048575
                require(
                    isinstance(number, int)
                    and not isinstance(number, bool)
                    and (1 if field_name == "major" else 0)
                    <= number
                    <= maximum,
                    f"{where}.provisioning.{field_name}: invalid dev_t component",
                )
            require(
                provisioning["driver_builtin"] is True,
                f"{where}.provisioning.driver_builtin: must be true",
            )
            sysfs_identity_sha256 = sha256_pin(
                provisioning["sysfs_identity_sha256"],
                f"{where}.provisioning.sysfs_identity_sha256",
            )
            provisioning_evidence_id = evidence_reference(
                provisioning["evidence_id"],
                f"{where}.provisioning.evidence_id",
                mode=mode,
                catalog=catalog,
                uses=evidence_uses,
            )
            provisioning_sha256 = (
                "pending"
                if provisioning_evidence_id == "pending"
                else catalog[provisioning_evidence_id].sha256
            )
        require(row["pre_transaction"] is True, f"{where}.pre_transaction: must be true")
        required_modules = strict_list(
            row["required_modules"], f"{where}.required_modules"
        )
        require(
            required_modules == [],
            f"{where}.required_modules: sink must not depend on the tested closure",
        )
        if mode == "creditable":
            require(
                proof_id != "pending",
                f"{where}.proof_id: pending evidence is non-creditable",
            )
        sinks.append(
            Sink(
                index=index,
                kind=kind,
                path=path,
                independence_id=independence_id,
                proof_id=proof_id,
                proof_sha256=proof_sha256,
                device_major=device_major,
                device_minor=device_minor,
                sysfs_identity_sha256=sysfs_identity_sha256,
                provisioning_evidence_id=provisioning_evidence_id,
                provisioning_sha256=provisioning_sha256,
            )
        )
    sinks.sort(key=lambda sink: sink.index)
    require([sink.index for sink in sinks] == [0, 1], "evidence_sinks: duplicate index")
    require(
        sinks[0].kind == "pmsg" and sinks[0].path == "/dev/pmsg0",
        "evidence_sinks: sink 0 must be pmsg at /dev/pmsg0",
    )
    require(
        sinks[1].kind == "reserved_memory"
        and sinks[1].path == "/dev/expose-emergency-record",
        "evidence_sinks: sink 1 must be reserved_memory at "
        "/dev/expose-emergency-record",
    )
    require(sinks[0].path != sinks[1].path, "evidence_sinks: paths are not independent")
    require(
        sinks[0].independence_id != sinks[1].independence_id,
        "evidence_sinks: independence IDs must differ",
    )
    if mode == "creditable":
        require(
            sinks[0].proof_id != sinks[1].proof_id
            and sinks[0].proof_sha256 != sinks[1].proof_sha256,
            "evidence_sinks: proof artifacts must be independent",
        )
    return sinks


def runtime_hex(value: str) -> str:
    return value.encode("utf-8").hex()


def bounded_tsv(lines: list[str], where: str, max_bytes: int) -> bytes:
    for line_number, line in enumerate(lines, 1):
        encoded = line.encode("utf-8")
        require(
            len(encoded) <= MAX_RUNTIME_LINE_BYTES,
            f"{where}:{line_number}: exceeds {MAX_RUNTIME_LINE_BYTES} bytes",
        )
        require("\n" not in line and "\r" not in line, f"{where}:{line_number}: newline")
    output = ("\n".join(lines) + "\n").encode("utf-8")
    require(len(output) <= max_bytes, f"{where}: exceeds {max_bytes} bytes")
    return output


def render_runtime_manifest(
    mode: str,
    identities: dict[str, str],
    roots: list[Root],
    expected_taint: int,
    sinks: list[Sink],
    load_order: list[str],
    admissions: dict[str, Admission],
    by_artifact_id: dict[str, Artifact],
    hard: dict[str, set[str]],
    soft_pre: dict[str, set[str]],
    soft_post: dict[str, set[str]],
    firmware: list[Firmware],
) -> bytes:
    runtime_identities = dict(identities)
    for root in roots:
        prefix = f"root.{root.root_id}"
        root_values = {
            f"{prefix}.artifact_id": root.artifact_id,
            f"{prefix}.artifact_sha256": root.artifact_sha256,
            f"{prefix}.partition": root.partition,
            f"{prefix}.slot": root.slot,
            f"{prefix}.state": root.state,
        }
        for key, value in root_values.items():
            identifier(key, f"generated identity key {key!r}")
            require(key not in runtime_identities, f"identity collision at {key}")
            runtime_identities[key] = value
    require(
        len(runtime_identities) <= MAX_IDENTITIES,
        f"runtime identity count exceeds {MAX_IDENTITIES}",
    )

    lines = [RUNTIME_HEADER, f"mode\t{mode}"]
    for key in sorted(runtime_identities):
        lines.append(f"identity\t{key}\t{runtime_hex(runtime_identities[key])}")
    lines.append(
        "policy\tmodule_sig_protect=1\tfirmware_fallback_disabled=1"
        f"\t{expected_taint}"
    )
    for sink in sinks:
        lines.append(
            f"sink\t{sink.index}\t{sink.kind}\t{runtime_hex(sink.path)}"
            f"\t{runtime_hex(sink.independence_id)}\t{sink.proof_sha256}"
        )
    for index, artifact_id in enumerate(load_order):
        admission = admissions[artifact_id]
        artifact = by_artifact_id[artifact_id]
        # softdep post modules are closure members loaded after this module;
        # the runtime dependency field is intentionally prior-only.
        dependencies = sorted(
            by_artifact_id[dependency].kernel_name
            for dependency in hard[artifact_id] | soft_pre[artifact_id]
        )
        dependency_field = ",".join(dependencies) if dependencies else "-"
        lines.append(
            f"module\t{index}\t{admission.kernel_name}"
            f"\t{runtime_hex(admission.staged_path)}"
            f"\t{artifact.sha256}\t{runtime_hex(admission.args)}"
            f"\t{dependency_field}\t{artifact.root_id}\t{artifact.artifact_id}"
            f"\tsig_ok={int(admission.expected_sig_ok)}"
        )
    parameter_rows = sorted(
        (admission.kernel_name, parameter_name, expected)
        for admission in admissions.values()
        for parameter_name, expected in admission.parameters.items()
    )
    for module_name, parameter_name, expected in parameter_rows:
        lines.append(
            f"parameter\t{module_name}\t{parameter_name}\t{runtime_hex(expected)}"
        )
    firmware_rows = sorted(firmware, key=lambda item: item.staged_path)
    for item in firmware_rows:
        lines.append(
            f"firmware\t{runtime_hex(item.staged_path)}\t{item.sha256}"
            f"\t{item.requester_module}\t{item.request_timing}"
        )
    lines.append(
        f"end\t{len(load_order)}\t{len(parameter_rows)}\t{len(firmware_rows)}"
    )
    return bounded_tsv(lines, "runtime.manifest", MAX_RUNTIME_BYTES)


def render_copy_plan(
    load_order: list[str],
    admissions: dict[str, Admission],
    by_artifact_id: dict[str, Artifact],
    firmware: list[Firmware],
) -> bytes:
    lines: list[str] = []
    destinations: set[str] = set()
    for artifact_id in load_order:
        artifact = by_artifact_id[artifact_id]
        destination = admissions[artifact_id].staged_path
        require(destination not in destinations, f"copy plan duplicate {destination}")
        destinations.add(destination)
        lines.append(
            f"module\t{artifact.source}\t{destination}\t{artifact.sha256}"
        )
    for item in sorted(firmware, key=lambda value: value.staged_path):
        require(item.staged_path not in destinations, f"copy plan duplicate {item.staged_path}")
        destinations.add(item.staged_path)
        lines.append(f"firmware\t{item.source}\t{item.staged_path}\t{item.sha256}")
    return bounded_tsv(lines, "copy-plan.tsv", MAX_RUNTIME_BYTES)


def render_build_env(identities: dict[str, str], sinks: list[Sink]) -> bytes:
    require(
        sinks[1].device_major is not None
        and sinks[1].device_minor is not None
        and sinks[1].sysfs_identity_sha256 is not None
        and sinks[1].provisioning_sha256 is not None,
        "build.env: sink 1 provisioning is incomplete",
    )
    assignments = [
        ("STOCK_KMI_EXPECTED_KERNEL_CONFIG_SHA256", identities["kernel_config_sha256"]),
        ("STOCK_KMI_EXPECTED_KMI_SHA256", identities["kmi_sha256"]),
        ("STOCK_KMI_EXPECTED_ABI_SHA256", identities["abi_sha256"]),
        ("STOCK_KMI_EXPECTED_COMPILER_SHA256", identities["compiler_sha256"]),
        ("STOCK_KMI_COMPILER", identities["compiler"]),
        ("STOCK_KMI_STOCK_BUILD", identities["stock_build"]),
        ("STOCK_KMI_KERNEL_SOURCE_SHA256", identities["kernel_source_sha256"]),
        ("STOCK_KMI_BOOT_CHAIN_SHA256", identities["boot_chain_sha256"]),
        (
            "STOCK_KMI_MODULE_SIGNING_CERT_SHA256",
            identities["module_signing_cert_sha256"],
        ),
        ("STOCK_KMI_EMERGENCY_SINK0_KIND", sinks[0].kind),
        ("STOCK_KMI_EMERGENCY_SINK0_PATH", sinks[0].path),
        ("STOCK_KMI_EMERGENCY_SINK1_KIND", sinks[1].kind),
        ("STOCK_KMI_EMERGENCY_SINK1_PATH", sinks[1].path),
        ("STOCK_KMI_EMERGENCY_SINK1_MAJOR", str(sinks[1].device_major)),
        ("STOCK_KMI_EMERGENCY_SINK1_MINOR", str(sinks[1].device_minor)),
        (
            "STOCK_KMI_EMERGENCY_SINK1_SYSFS_IDENTITY_SHA256",
            sinks[1].sysfs_identity_sha256,
        ),
        (
            "STOCK_KMI_EMERGENCY_SINK1_PROVISIONING_SHA256",
            sinks[1].provisioning_sha256,
        ),
    ]
    for key, value in assignments:
        require(
            bool(re.fullmatch(r"[A-Za-z0-9_./:-]+", value)),
            f"build.env {key}: value is outside the trusted raw-value alphabet",
        )
    return "".join(f"{key}={value}\n" for key, value in assignments).encode("utf-8")


def canonical_report(value: dict[str, Any]) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        + "\n"
    ).encode("utf-8")


def compile_spec(spec_path: Path, mode: str) -> CompileResult:
    require(mode in {"qualification", "creditable"}, "mode: invalid")
    require_plain_file(spec_path, "spec")
    raw_bytes = spec_path.read_bytes()
    require(len(raw_bytes) <= MAX_SPEC_BYTES, f"spec exceeds {MAX_SPEC_BYTES} bytes")
    require(raw_bytes.endswith(b"\n"), "spec: missing trailing newline")
    try:
        raw = json.loads(raw_bytes, object_pairs_hook=object_no_duplicates)
    except DuplicateKeyError:
        raise
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        reject(f"spec: invalid JSON: {exc}")
    top = strict_object(
        raw,
        "spec",
        {
            "schema",
            "evidence_catalog",
            "governance",
            "identity",
            "boot_chain",
            "artifacts",
            "dependency_resolutions",
            "cycle_justifications",
            "subsystems",
            "admission",
            "firmware",
            "signature_policy",
            "evidence_sinks",
        },
    )
    require(top["schema"] == SCHEMA, f"spec.schema: expected {SCHEMA}")
    spec_dir = spec_path.resolve().parent
    evidence_catalog = parse_evidence_catalog(top["evidence_catalog"], spec_dir)
    evidence_uses: dict[str, set[str]] = {}
    identities, identity_evidence = parse_identity(
        top["identity"],
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    governance = parse_governance(
        top["governance"],
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    roots = parse_boot_chain(
        top["boot_chain"],
        spec_dir,
        identities,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    derived_boot_chain_sha256 = derive_boot_chain_sha256(roots)
    require(
        identities["boot_chain_sha256"] == derived_boot_chain_sha256,
        "identity.boot_chain_sha256: does not match deterministic reviewed "
        f"root inventory digest {derived_boot_chain_sha256}",
    )
    artifacts, by_name, by_root_path, by_root_name = parse_artifacts(
        top["artifacts"],
        roots,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    by_artifact_id = {artifact.artifact_id: artifact for artifact in artifacts}
    resolutions = parse_dependency_resolutions(
        top["dependency_resolutions"],
        roots,
        by_root_path,
        by_root_name,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    hard, soft_pre, soft_post, metadata_report = parse_dependency_metadata(
        roots, artifacts, by_root_path, by_root_name, resolutions
    )
    subsystem_roots = parse_subsystems(
        top["subsystems"],
        by_artifact_id,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    graph = {
        artifact_id: hard[artifact_id]
        | soft_pre[artifact_id]
        | soft_post[artifact_id]
        for artifact_id in by_artifact_id
    }
    closure = dependency_closure(subsystem_roots, graph)
    order_graph = {
        artifact_id: set(hard[artifact_id] | soft_pre[artifact_id])
        for artifact_id in by_artifact_id
    }
    for primary, post_modules in soft_post.items():
        for post_module in post_modules:
            order_graph[post_module].add(primary)
    cycle_membership = parse_cycle_justifications(
        top["cycle_justifications"],
        set(by_artifact_id),
        order_graph,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    load_order, admissions = parse_admission(
        top["admission"],
        mode,
        closure,
        by_artifact_id,
        hard,
        soft_pre,
        soft_post,
        cycle_membership,
        set(subsystem_roots),
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    firmware = parse_firmware(
        top["firmware"],
        spec_dir,
        admissions,
        mode=mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )
    expected_taint = parse_signature_policy(top["signature_policy"])
    sinks = parse_sinks(
        top["evidence_sinks"],
        mode,
        catalog=evidence_catalog,
        evidence_uses=evidence_uses,
    )

    runtime = render_runtime_manifest(
        mode,
        identities,
        roots,
        expected_taint,
        sinks,
        load_order,
        admissions,
        by_artifact_id,
        hard,
        soft_pre,
        soft_post,
        firmware,
    )
    copy_plan = render_copy_plan(
        load_order, admissions, by_artifact_id, firmware
    )
    build_env = render_build_env(identities, sinks)

    report_value: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "mode": mode,
        "creditable": mode == "creditable",
        "qualification_label": (
            "creditable" if mode == "creditable" else "non-creditable-qualification"
        ),
        "spec_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "identity": [
            {
                "evidence_id": identity_evidence[key],
                "key": key,
                "value": identities[key],
            }
            for key in sorted(identities)
        ],
        "governance": governance,
        "inventory": {
            "root_count": len(roots),
            "artifact_count": len(artifacts),
            "boot_chain_sha256": derived_boot_chain_sha256,
            "artifacts": [
                {
                    "artifact_id": item.artifact_id,
                    "kernel_name": item.kernel_name,
                    "license_expression": item.license_expression,
                    "provenance": item.provenance,
                    "provenance_evidence_id": item.provenance_evidence_id,
                    "redistribution": item.redistribution,
                    "sha256": item.sha256,
                    "source_class": item.source_class,
                    "source_root_id": item.root_id,
                }
                for item in sorted(artifacts, key=lambda value: value.artifact_id)
            ],
            "roots": [
                {
                    "artifact_id": root.artifact_id,
                    "artifact_sha256": root.artifact_sha256,
                    "container_path": root.container_display,
                    "id": root.root_id,
                    "kind": root.kind,
                    "partition": root.partition,
                    "slot": root.slot,
                    "state": root.state,
                }
                for root in sorted(roots, key=lambda item: item.root_id)
            ],
            "metadata": sorted(
                metadata_report,
                key=lambda row: (row["root_id"], row["kind"], row["path"]),
            ),
        },
        "audited_union": [
            {
                "index": index,
                "kernel_name": admissions[artifact_id].kernel_name,
                "source_root_id": by_artifact_id[artifact_id].root_id,
                "source_path": by_artifact_id[artifact_id].path,
                "artifact_id": artifact_id,
                "sha256": by_artifact_id[artifact_id].sha256,
                "dependency_closed": True,
                "empirical_status": admissions[artifact_id].empirical_status,
                "empirical_method": admissions[artifact_id].empirical_method,
                "empirical_evidence_id": admissions[
                    artifact_id
                ].empirical_evidence_id,
                "expected_sig_ok": admissions[artifact_id].expected_sig_ok,
                "signature_evidence_id": admissions[
                    artifact_id
                ].signature_evidence_id,
                "source_class": by_artifact_id[artifact_id].source_class,
                "license_expression": by_artifact_id[
                    artifact_id
                ].license_expression,
                "provenance": by_artifact_id[artifact_id].provenance,
                "redistribution": by_artifact_id[artifact_id].redistribution,
                "provenance_evidence_id": by_artifact_id[
                    artifact_id
                ].provenance_evidence_id,
            }
            for index, artifact_id in enumerate(load_order)
        ],
        "firmware": [
            {
                "request_path": item.request_path,
                "staged_path": item.staged_path,
                "sha256": item.sha256,
                "requester_module": item.requester_module,
                "request_timing": item.request_timing,
                "evidence_id": item.evidence_id,
                "source_class": item.source_class,
                "license_expression": item.license_expression,
                "provenance": item.provenance,
                "redistribution": item.redistribution,
                "provenance_evidence_id": item.provenance_evidence_id,
            }
            for item in sorted(firmware, key=lambda value: value.staged_path)
        ],
        "evidence_sinks": [
            {
                "index": sink.index,
                "kind": sink.kind,
                "path": sink.path,
                "independence_id": sink.independence_id,
                "proof_id": sink.proof_id,
                "proof_sha256": sink.proof_sha256,
                "provisioning": (
                    None
                    if sink.index == 0
                    else {
                        "major": sink.device_major,
                        "minor": sink.device_minor,
                        "driver_builtin": True,
                        "sysfs_identity_sha256": sink.sysfs_identity_sha256,
                        "evidence_id": sink.provisioning_evidence_id,
                        "sha256": sink.provisioning_sha256,
                    }
                ),
            }
            for sink in sinks
        ],
        "evidence_catalog": [
            {
                "id": item.evidence_id,
                "path": item.source_display,
                "sha256": item.sha256,
                "uses": sorted(evidence_uses.get(item.evidence_id, set())),
            }
            for item in sorted(
                evidence_catalog.values(), key=lambda value: value.evidence_id
            )
        ],
        "outputs": {
            "runtime_manifest_sha256": hashlib.sha256(runtime).hexdigest(),
            "copy_plan_sha256": hashlib.sha256(copy_plan).hexdigest(),
            "build_env_sha256": hashlib.sha256(build_env).hexdigest(),
        },
    }
    report = canonical_report(report_value)
    return CompileResult(
        runtime_manifest=runtime,
        copy_plan=copy_plan,
        build_env=build_env,
        report=report,
        mode=mode,
        module_count=len(load_order),
        firmware_count=len(firmware),
    )


def atomic_write_outputs(output_dir: Path, result: CompileResult) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    require_plain_directory(output_dir, "output directory")
    outputs = {
        "runtime.manifest": result.runtime_manifest,
        "copy-plan.tsv": result.copy_plan,
        "build.env": result.build_env,
        "audit-report.json": result.report,
    }
    temporary: list[tuple[Path, Path]] = []
    try:
        for name, data in outputs.items():
            descriptor, temp_name = tempfile.mkstemp(
                prefix=f".{name}.", dir=output_dir
            )
            temp_path = Path(temp_name)
            with os.fdopen(descriptor, "wb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            temporary.append((temp_path, output_dir / name))
        for temp_path, final_path in temporary:
            os.replace(temp_path, final_path)
        directory_fd = os.open(output_dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        for temp_path, _ in temporary:
            try:
                temp_path.unlink()
            except FileNotFoundError:
                pass


def command_compile(args: argparse.Namespace) -> int:
    result = compile_spec(Path(args.spec), args.mode)
    atomic_write_outputs(Path(args.output_dir), result)
    label = "CREDITABLE" if result.mode == "creditable" else "NON-CREDITABLE"
    print(
        f"stock-kmi-check: OK mode={result.mode} label={label} "
        f"modules={result.module_count} firmware={result.firmware_count}"
    )
    return 0


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate and compile a stock-KMI necessity audit"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    compile_parser = subparsers.add_parser(
        "compile", help="compile an audit spec into builder/runtime artifacts"
    )
    compile_parser.add_argument("--spec", required=True, help="stock-kmi-audit-v1 JSON")
    compile_parser.add_argument(
        "--mode", required=True, choices=("qualification", "creditable")
    )
    compile_parser.add_argument("--output-dir", required=True)
    compile_parser.set_defaults(handler=command_compile)
    return parser


def main(argv: list[str]) -> int:
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except AuditError as exc:
        print(f"stock-kmi-check: ERROR: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"stock-kmi-check: ERROR: I/O failure: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
