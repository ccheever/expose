#!/usr/bin/env python3
"""Offline verifier for the bounded Hermes/Fabric dependency boundary.

The lock deliberately remains non-buildable until every content-addressed
input named by the gate has been reviewed and filled.  This tool never
accesses the network or acquires a dependency.

@ref LLP 0138#bounded-hermesfabric-gate — dependency failure must become a
reproducible named boundary rather than an unconstrained build.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence


DEFAULT_LOCK = Path(__file__).with_name("input.lock")
MAX_LOCK_BYTES = 64 * 1024
MAX_TEXT_FILE_BYTES = 32 * 1024 * 1024

SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
OCI_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
KEY_RE = re.compile(r"^[a-z][a-z0-9_]*$")
GRADLE_XML_NAMESPACE = "https://schema.gradle.org/dependency-verification"
NATIVE_TARBALL_NAMES = frozenset(
    (
        "boost",
        "double-conversion",
        "fast_float",
        "fmt",
        "folly",
        "gflags",
        "glog",
        "hermes",
        "nlohmann-json",
    )
)
OCI_MANIFEST_MEDIA_TYPES = frozenset(
    (
        "application/vnd.oci.image.manifest.v1+json",
        "application/vnd.docker.distribution.manifest.v2+json",
    )
)
OCI_CONFIG_MEDIA_TYPES = frozenset(
    (
        "application/vnd.oci.image.config.v1+json",
        "application/vnd.docker.container.image.v1+json",
    )
)
OCI_LAYER_MEDIA_TYPES = frozenset(
    (
        "application/vnd.oci.image.layer.v1.tar",
        "application/vnd.oci.image.layer.v1.tar+gzip",
        "application/vnd.docker.image.rootfs.diff.tar.gzip",
    )
)

# These values are duplicated intentionally.  A lock edit cannot silently
# repin the reviewed experiment merely by changing one file.
FIXED_PINS: Mapping[str, str] = {
    "lock_format": "hermes-fabric-input-lock-v1",
    "react_native_tag": "v0.86.0",
    "react_native_tag_object": "72258ddf7b0b795bbafcbeb5930620b6500c7a06",
    "react_native_commit": "a632f9efe24bac8b3a113c78469948f55bde0f5d",
    "react_native_package": "0.86.0",
    "react": "19.2.3",
    "hermes_variant": "v1",
    "hermes_tag": "hermes-v250829098.0.14",
    "hermes_commit": "cb5bb3342f43d378cc2653e2ac9077a282b97637",
    "hermes_compiler": "250829098.0.14",
    "hermes_bytecode_version": "98",
    "yarn": "1.22.22",
    "node": "22.14.0",
    "android_compile_sdk": "36",
    "android_target_sdk": "36",
    "android_build_tools": "36.0.0",
    "android_ndk": "27.1.12297006",
    "android_gradle_plugin": "8.12.0",
    "cmake": "3.30.5",
    "linux_build_image": "reactnativecommunity/react-native-android",
    "linux_build_image_index": (
        "sha256:24ca7ab5a70ec0b78a81bdc5eeea5924c2531531d53971b6f2321aff08446c36"
    ),
    "linux_amd64_manifest": (
        "sha256:10ab6f44862b9fb9c1c64fb94566ce9f3c11f5a016f9061ef1a38f30a6bcc76f"
    ),
    "rn_yarn_lock_sha256": (
        "bdec14f873dacabff123ec077883a90f2a15271f68353dc1060f9ebc4ddf339d"
    ),
    "gradle": "9.3.1",
    "gradle_wrapper_properties_sha256": (
        "a180163249c7252412ddaee1c7adcf59f6494b1183136f690fbd9a3b8aaed00e"
    ),
    "gradle_distribution_sha256": (
        "b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06"
    ),
}

BLOCKER_KEYS: Sequence[str] = (
    "derived_build_image_digest",
    "derived_toolchain_probe_sha256",
    "gradle_verification_metadata_sha256",
    "native_tarball_manifest_sha256",
)
REVIEWED_BLOCKER_VALUES: Mapping[str, str] = {
    key: "UNSET" for key in BLOCKER_KEYS
}
# The current host/static slice deliberately has no creditable acquisition
# producer. Turning this on must be the same reviewed change that adds the
# image-executed toolchain producer, source-derived Gradle/native allowlists,
# and an end-to-end build-ready fixture.
BUILD_READY_ACTIVATION_IMPLEMENTED = False
ALL_KEYS = frozenset(FIXED_PINS) | frozenset(BLOCKER_KEYS)


class VerificationError(Exception):
    """One or more deterministic, operator-actionable rejections."""

    def __init__(self, messages: Iterable[str]):
        self.messages = tuple(messages)
        super().__init__("; ".join(self.messages))


def reject(message: str) -> None:
    raise VerificationError((message,))


def require(condition: bool, message: str) -> None:
    if not condition:
        reject(message)


def read_bounded(path: Path, maximum: int, label: str) -> bytes:
    require(
        path.is_file() and not path.is_symlink(),
        "{}: missing non-symlink regular file {}".format(label, path),
    )
    try:
        with path.open("rb") as source:
            raw = source.read(maximum + 1)
    except OSError as exc:
        reject("{}: read failed for {}: {}".format(label, path, exc))
    require(len(raw) <= maximum, "{}: exceeds {} bytes".format(label, maximum))
    return raw


def read_ascii(path: Path, maximum: int, label: str) -> str:
    raw = read_bounded(path, maximum, label)
    try:
        return raw.decode("ascii")
    except UnicodeDecodeError:
        reject("{}: expected ASCII".format(label))
    raise AssertionError("unreachable")


def parse_lock(path: Path) -> Dict[str, str]:
    raw = read_bounded(path, MAX_LOCK_BYTES, "input lock")
    require(b"\r" not in raw, "input lock: CR bytes are forbidden")
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError:
        reject("input lock: expected ASCII")

    values: Dict[str, str] = {}
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        require(
            line.count("=") == 1,
            "input lock:{}: expected exactly one '='".format(line_number),
        )
        key, value = line.split("=", 1)
        require(
            bool(KEY_RE.fullmatch(key)),
            "input lock:{}: invalid key {!r}".format(line_number, key),
        )
        require(key not in values, "input lock:{}: duplicate key {}".format(line_number, key))
        require(bool(value), "input lock:{}: empty value for {}".format(line_number, key))
        require(
            value == value.strip() and not any(ch.isspace() for ch in value),
            "input lock:{}: whitespace is forbidden in {}".format(line_number, key),
        )
        require(
            all(0x21 <= ord(ch) <= 0x7E for ch in value),
            "input lock:{}: non-printable value for {}".format(line_number, key),
        )
        values[key] = value

    missing = sorted(ALL_KEYS - set(values))
    unknown = sorted(set(values) - ALL_KEYS)
    require(not missing, "input lock: missing key(s): {}".format(", ".join(missing)))
    require(not unknown, "input lock: unknown key(s): {}".format(", ".join(unknown)))
    return values


def validate_lock(values: Mapping[str, str]) -> None:
    for key, expected in FIXED_PINS.items():
        observed = values[key]
        require(
            observed == expected,
            "input lock: {} mismatch: expected {!r}, observed {!r}".format(
                key, expected, observed
            ),
        )

    for key in ("react_native_tag_object", "react_native_commit", "hermes_commit"):
        require(bool(SHA1_RE.fullmatch(values[key])), "input lock: invalid {}".format(key))
    for key in (
        "rn_yarn_lock_sha256",
        "gradle_wrapper_properties_sha256",
        "gradle_distribution_sha256",
    ):
        require(bool(SHA256_RE.fullmatch(values[key])), "input lock: invalid {}".format(key))
    for key in ("linux_build_image_index", "linux_amd64_manifest"):
        require(bool(OCI_DIGEST_RE.fullmatch(values[key])), "input lock: invalid {}".format(key))

    derived = values["derived_build_image_digest"]
    require(
        derived == "UNSET" or bool(OCI_DIGEST_RE.fullmatch(derived)),
        "input lock: derived_build_image_digest must be UNSET or sha256:<64 lowercase hex>",
    )
    for key in (
        "derived_toolchain_probe_sha256",
        "gradle_verification_metadata_sha256",
        "native_tarball_manifest_sha256",
    ):
        value = values[key]
        require(
            value == "UNSET" or bool(SHA256_RE.fullmatch(value)),
            "input lock: {} must be UNSET or 64 lowercase hex".format(key),
        )
    for key, reviewed in REVIEWED_BLOCKER_VALUES.items():
        require(
            values[key] == reviewed,
            "input lock: {} differs from reviewed dynamic pin".format(key),
        )


def validate_cmake_environment(values: Mapping[str, str]) -> None:
    observed = os.environ.get("CMAKE_VERSION")
    if observed is not None:
        require(
            observed == values["cmake"],
            "environment: CMAKE_VERSION mismatch: expected {!r}, observed {!r}".format(
                values["cmake"], observed
            ),
        )


def sha256_file(path: Path) -> str:
    require(
        path.is_file() and not path.is_symlink(),
        "SHA-256 input: missing non-symlink regular file {}".format(path),
    )
    digest = hashlib.sha256()
    try:
        with path.open("rb") as source:
            while True:
                block = source.read(1024 * 1024)
                if not block:
                    break
                digest.update(block)
    except OSError as exc:
        reject("SHA-256 input: read failed for {}: {}".format(path, exc))
    return digest.hexdigest()


def git_query_environment() -> Dict[str, str]:
    environment = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_")
    }
    environment.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_PAGER": "cat",
            "GIT_TERMINAL_PROMPT": "0",
        }
    )
    return environment


def git_command(root: Path, args: Sequence[str]) -> List[str]:
    return [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "core.untrackedCache=false",
        "-C",
        str(root),
    ] + list(args)


def git_output(root: Path, args: Sequence[str]) -> str:
    command = git_command(root, args)
    try:
        completed = subprocess.run(
            command,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=15,
            env=git_query_environment(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        reject("{}: local git query failed: {}".format(root, exc))
    if completed.returncode != 0:
        detail = completed.stderr.strip() or "exit {}".format(completed.returncode)
        reject("{}: git {} failed: {}".format(root, " ".join(args), detail))
    return completed.stdout.strip()


def git_bytes_output(
    root: Path, args: Sequence[str], stdin: Optional[bytes] = None
) -> bytes:
    command = git_command(root, args)
    try:
        completed = subprocess.run(
            command,
            check=False,
            input=stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
            env=git_query_environment(),
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        reject("{}: local git query failed: {}".format(root, exc))
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", "replace").strip()
        reject(
            "{}: git {} failed: {}".format(
                root,
                " ".join(args),
                detail or "exit {}".format(completed.returncode),
            )
        )
    return completed.stdout


# @ref LLP 0138#bounded-hermesfabric-gate — status alone is not an exact-source
# attestation: assume-unchanged/skip-worktree can hide modified build inputs.
# Reject index bypasses and hash every raw tracked worktree byte without
# executing configured clean filters before accepting a pinned checkout.
def verify_tracked_worktree_bytes(root: Path) -> None:
    flag_records = git_bytes_output(root, ("ls-files", "-v", "-z")).split(b"\0")
    flag_records = [record for record in flag_records if record]
    flag_paths = []
    for record in flag_records:
        require(
            len(record) >= 3 and record[1:2] == b" ",
            "{}: malformed git ls-files flag record".format(root),
        )
        marker = record[:1]
        path = record[2:]
        require(
            marker == b"H",
            (
                "{}: tracked path {!r} carries a forbidden index state "
                "(assume-unchanged, skip-worktree, unmerged, or deleted)"
            ).format(root, path.decode("utf-8", "backslashreplace")),
        )
        flag_paths.append(path)

    stage_records = git_bytes_output(
        root, ("ls-files", "--stage", "-z")
    ).split(b"\0")
    stage_records = [record for record in stage_records if record]
    require(bool(stage_records), "{}: tracked source set is empty".format(root))
    expected_hashes = []
    stage_paths = []
    for record in stage_records:
        require(
            b"\t" in record,
            "{}: malformed git index record".format(root),
        )
        metadata, path = record.split(b"\t", 1)
        fields = metadata.split()
        require(
            len(fields) == 3,
            "{}: malformed git index metadata".format(root),
        )
        mode, blob_hash, stage = fields
        require(stage == b"0", "{}: unmerged index entry is forbidden".format(root))
        require(
            mode in (b"100644", b"100755"),
            (
                "{}: unsupported tracked mode {}; symlinks and "
                "gitlinks/submodules require an explicit reviewed closure"
            ).format(root, mode.decode("ascii", "replace")),
        )
        require(
            b"\n" not in path and b"\r" not in path,
            "{}: newline-bearing tracked paths are forbidden".format(root),
        )
        require(
            bool(re.fullmatch(rb"[0-9a-f]{40}", blob_hash)),
            "{}: expected SHA-1 source object format".format(root),
        )
        worktree_path = root / os.fsdecode(path)
        try:
            stat_result = os.lstat(worktree_path)
        except OSError as exc:
            reject("{}: lstat failed for {}: {}".format(root, worktree_path, exc))
        require(
            stat.S_ISREG(stat_result.st_mode),
            "{}: tracked path is not a regular file: {}".format(
                root, worktree_path
            ),
        )
        expected_executable = mode == b"100755"
        observed_executable = bool(stat_result.st_mode & 0o111)
        require(
            observed_executable == expected_executable,
            "{}: executable mode differs from the index: {}".format(
                root, worktree_path
            ),
        )
        stage_paths.append(path)
        expected_hashes.append(blob_hash)

    require(
        flag_paths == stage_paths,
        "{}: git index flag/stage path sets differ".format(root),
    )
    observed_hashes = git_bytes_output(
        root,
        ("hash-object", "--no-filters", "--stdin-paths"),
        b"\n".join(stage_paths) + b"\n",
    ).splitlines()
    require(
        len(observed_hashes) == len(expected_hashes),
        "{}: tracked-byte hash count differs from index".format(root),
    )
    mismatches = [
        path.decode("utf-8", "backslashreplace")
        for path, expected, observed in zip(
            stage_paths, expected_hashes, observed_hashes
        )
        if expected != observed
    ]
    require(
        not mismatches,
        "{}: tracked bytes differ from the index: {}".format(
            root, ", ".join(mismatches[:8])
        ),
    )


def verify_clean_checkout(root: Path, commit: str, refs: Mapping[str, str]) -> None:
    require(root.is_dir(), "source checkout: missing directory {}".format(root))
    require(
        git_output(root, ("rev-parse", "--is-inside-work-tree")) == "true",
        "{}: not a git work tree".format(root),
    )
    requested_root = root.resolve()
    observed_root = Path(
        git_output(root, ("rev-parse", "--show-toplevel"))
    ).resolve()
    require(
        requested_root == observed_root,
        (
            "{}: source path is not the exact Git top level {}; nested or "
            "ignored inherited trees are forbidden"
        ).format(root, observed_root),
    )
    observed_head = git_output(root, ("rev-parse", "HEAD"))
    require(
        observed_head == commit,
        "{}: HEAD mismatch: expected {}, observed {}".format(root, commit, observed_head),
    )
    for ref, expected in refs.items():
        observed = git_output(root, ("rev-parse", ref))
        require(
            observed == expected,
            "{}: {} mismatch: expected {}, observed {}".format(
                root, ref, expected, observed
            ),
        )
    staged = git_bytes_output(
        root,
        (
            "diff-index",
            "--cached",
            "--name-only",
            "--no-ext-diff",
            "--ignore-submodules=none",
            commit,
            "--",
        ),
    )
    require(
        not staged,
        "{}: index differs from pinned commit".format(root),
    )
    untracked = git_bytes_output(
        root, ("ls-files", "--others", "--exclude-standard", "-z")
    )
    ignored = git_bytes_output(
        root,
        ("ls-files", "--others", "--ignored", "--exclude-standard", "-z"),
    )
    require(
        not untracked and not ignored,
        "{}: checkout contains untracked or ignored worktree state".format(root),
    )
    verify_tracked_worktree_bytes(root)


def json_no_duplicates(pairs: List[Sequence[object]]) -> Dict[str, object]:
    result: Dict[str, object] = {}
    for pair in pairs:
        key = pair[0]
        value = pair[1]
        require(isinstance(key, str), "JSON object key must be text")
        require(key not in result, "JSON object: duplicate key {!r}".format(key))
        result[key] = value
    return result


def load_json(path: Path, label: str) -> Dict[str, object]:
    text = read_ascii(path, MAX_TEXT_FILE_BYTES, label)
    try:
        value = json.loads(text, object_pairs_hook=json_no_duplicates)
    except (json.JSONDecodeError, VerificationError) as exc:
        if isinstance(exc, VerificationError):
            raise
        reject("{}: invalid JSON: {}".format(label, exc))
    require(isinstance(value, dict), "{}: expected JSON object".format(label))
    return value


def require_exact_line(text: str, pattern: str, expected: str, label: str) -> None:
    values = re.findall(pattern, text, flags=re.MULTILINE)
    require(
        values == [expected],
        "{}: expected exactly one {!r}, observed {!r}".format(label, expected, values),
    )


def verify_react_native_source(root: Path, values: Mapping[str, str]) -> None:
    verify_clean_checkout(
        root,
        values["react_native_commit"],
        {
            "refs/tags/{}".format(values["react_native_tag"]): values[
                "react_native_tag_object"
            ],
            "refs/tags/{}^{{}}".format(values["react_native_tag"]): values[
                "react_native_commit"
            ],
        },
    )

    yarn_lock = root / "yarn.lock"
    wrapper = root / "gradle" / "wrapper" / "gradle-wrapper.properties"
    require(
        sha256_file(yarn_lock) == values["rn_yarn_lock_sha256"],
        "React Native source: yarn.lock SHA-256 mismatch",
    )
    require(
        sha256_file(wrapper) == values["gradle_wrapper_properties_sha256"],
        "React Native source: Gradle wrapper properties SHA-256 mismatch",
    )

    package = load_json(root / "package.json", "React Native root package.json")
    require(
        package.get("packageManager") == "yarn@{}".format(values["yarn"]),
        "React Native source: root packageManager mismatch",
    )
    rn_package = load_json(
        root / "packages" / "react-native" / "package.json",
        "React Native package.json",
    )
    require(
        rn_package.get("version") == values["react_native_package"],
        "React Native source: package version mismatch",
    )
    dependencies = rn_package.get("dependencies")
    peer_dependencies = rn_package.get("peerDependencies")
    require(isinstance(dependencies, dict), "React Native source: dependencies missing")
    require(
        dependencies.get("hermes-compiler") == values["hermes_compiler"],
        "React Native source: hermes-compiler mismatch",
    )
    require(
        isinstance(peer_dependencies, dict)
        and peer_dependencies.get("react") == "^{}".format(values["react"]),
        "React Native source: React peer range mismatch",
    )

    hermes_ref = read_ascii(
        root / "packages" / "react-native" / "sdks" / ".hermesv1version",
        256,
        "React Native .hermesv1version",
    )
    require(
        hermes_ref == values["hermes_tag"],
        "React Native source: .hermesv1version mismatch",
    )

    gradle_properties = read_ascii(
        root / "gradle.properties", MAX_TEXT_FILE_BYTES, "React Native gradle.properties"
    )
    require_exact_line(
        gradle_properties,
        r"^hermesV1Enabled=([^\s#]+)$",
        "true",
        "React Native gradle.properties hermesV1Enabled",
    )

    versions = read_ascii(
        root / "packages" / "react-native" / "gradle" / "libs.versions.toml",
        MAX_TEXT_FILE_BYTES,
        "React Native libs.versions.toml",
    )
    for key, lock_key in (
        ("targetSdk", "android_target_sdk"),
        ("compileSdk", "android_compile_sdk"),
        ("buildTools", "android_build_tools"),
        ("ndkVersion", "android_ndk"),
        ("agp", "android_gradle_plugin"),
    ):
        require_exact_line(
            versions,
            r'^{}\s*=\s*"([^"]+)"\s*$'.format(re.escape(key)),
            values[lock_key],
            "React Native libs.versions.toml {}".format(key),
        )

    fantom_build = read_ascii(
        root / "private" / "react-native-fantom" / "build.gradle.kts",
        MAX_TEXT_FILE_BYTES,
        "Fantom build.gradle.kts",
    )
    cmake_pattern = (
        r'^val cmakeVersion = System\.getenv\("CMAKE_VERSION"\) \?: "([^"]+)"\s*$'
    )
    require_exact_line(
        fantom_build, cmake_pattern, values["cmake"], "Fantom CMake version"
    )

    node_action = read_ascii(
        root / ".github" / "actions" / "setup-node" / "action.yml",
        MAX_TEXT_FILE_BYTES,
        "React Native setup-node action",
    )
    require(
        "    default: '{}'".format(values["node"]) in node_action,
        "React Native source: setup-node default mismatch",
    )


def verify_hermes_source(root: Path, values: Mapping[str, str]) -> None:
    tag_ref = "refs/tags/{}".format(values["hermes_tag"])
    verify_clean_checkout(
        root,
        values["hermes_commit"],
        {
            tag_ref: values["hermes_commit"],
            "{}^{{}}".format(tag_ref): values["hermes_commit"],
        },
    )
    package = load_json(
        root / "npm" / "hermes-compiler" / "package.json",
        "Hermes compiler package.json",
    )
    require(
        package.get("name") == "hermes-compiler",
        "Hermes source: compiler package name mismatch",
    )
    require(
        package.get("version") == values["hermes_compiler"],
        "Hermes source: compiler package version mismatch",
    )
    bytecode_version = read_ascii(
        root / "include" / "hermes" / "BCGen" / "HBC" / "BytecodeVersion.h",
        MAX_TEXT_FILE_BYTES,
        "Hermes BytecodeVersion.h",
    )
    require_exact_line(
        bytecode_version,
        r"^const static uint32_t BYTECODE_VERSION = ([0-9]+);$",
        values["hermes_bytecode_version"],
        "Hermes bytecode version",
    )


# @ref LLP 0138#bounded-hermesfabric-gate — UNSET inputs are an intentional
# hard boundary; valid-looking partial state must not start the build.
def require_build_ready(
    values: Mapping[str, str],
    react_native_source: Optional[Path],
    hermes_source: Optional[Path],
    base_image_index: Optional[Path],
    base_oci_layout: Optional[Path],
    derived_oci_layout: Optional[Path],
    derived_toolchain_probe: Optional[Path],
    gradle_distribution: Optional[Path],
    gradle_verification_metadata: Optional[Path],
    gradle_artifact_cache: Optional[Path],
    native_tarball_manifest: Optional[Path],
    native_tarball_cache: Optional[Path],
) -> None:
    blockers = [
        "build-ready blocker: {}=UNSET".format(key)
        for key in BLOCKER_KEYS
        if values[key] == "UNSET"
    ]
    if blockers:
        raise VerificationError(blockers)

    # @ref LLP 0138#bounded-hermesfabric-gate — schema-shaped evidence is not
    # provenance. Do not admit a lock-only/digest-only activation before the
    # real acquisition producer and source-derived closure checks exist.
    require(
        BUILD_READY_ACTIVATION_IMPLEMENTED,
        (
            "build-ready blocker: image-executed probe, source-derived "
            "dependency allowlists, and end-to-end activation fixture are "
            "not implemented"
        ),
    )

    required_paths = (
        ("react-native-source", react_native_source),
        ("hermes-source", hermes_source),
        ("base-image-index", base_image_index),
        ("base-oci-layout", base_oci_layout),
        ("derived-oci-layout", derived_oci_layout),
        ("derived-toolchain-probe", derived_toolchain_probe),
        ("gradle-distribution", gradle_distribution),
        ("gradle-verification-metadata", gradle_verification_metadata),
        ("gradle-artifact-cache", gradle_artifact_cache),
        ("native-tarball-manifest", native_tarball_manifest),
        ("native-tarball-cache", native_tarball_cache),
    )
    missing = [
        "build-ready blocker: --{} was not provided".format(option)
        for option, path in required_paths
        if path is None
    ]
    if missing:
        raise VerificationError(missing)


def verify_hashed_file(path: Path, expected: str, label: str) -> None:
    observed = sha256_file(path)
    require(
        observed == expected,
        "{}: SHA-256 mismatch: expected {}, observed {}".format(
            label, expected, observed
        ),
    )


def require_json_object(value: object, label: str) -> Dict[str, object]:
    require(isinstance(value, dict), "{}: expected JSON object".format(label))
    return value


def require_json_list(value: object, label: str) -> List[object]:
    require(isinstance(value, list), "{}: expected JSON array".format(label))
    return value


def verify_oci_blob(
    root: Path, descriptor: Mapping[str, object], label: str
) -> Path:
    digest = descriptor.get("digest")
    size = descriptor.get("size")
    require(
        isinstance(digest, str) and bool(OCI_DIGEST_RE.fullmatch(digest)),
        "{}: invalid sha256 digest".format(label),
    )
    require(
        isinstance(size, int) and not isinstance(size, bool) and size >= 0,
        "{}: invalid size".format(label),
    )
    algorithm, hexadecimal = digest.split(":", 1)
    require(algorithm == "sha256", "{}: unsupported digest algorithm".format(label))
    blob = root / "blobs" / "sha256" / hexadecimal
    require(blob.is_file(), "{}: missing blob {}".format(label, blob))
    observed_size = blob.stat().st_size
    require(
        observed_size == size,
        "{}: size mismatch: expected {}, observed {}".format(
            label, size, observed_size
        ),
    )
    verify_hashed_file(blob, hexadecimal, label)
    return blob


def sha256_uncompressed_layer(path: Path, media_type: str) -> str:
    digest = hashlib.sha256()
    if media_type == "application/vnd.oci.image.layer.v1.tar":
        source = path.open("rb")
    else:
        try:
            source = gzip.open(path, "rb")
        except OSError as exc:
            reject("OCI layer {}: invalid gzip stream: {}".format(path, exc))
    try:
        with source:
            while True:
                block = source.read(1024 * 1024)
                if not block:
                    break
                digest.update(block)
    except (OSError, EOFError) as exc:
        reject("OCI layer {}: decompression failed: {}".format(path, exc))
    return digest.hexdigest()


def verify_layer_archive(path: Path, media_type: str, label: str) -> str:
    mode = (
        "r|"
        if media_type == "application/vnd.oci.image.layer.v1.tar"
        else "r|gz"
    )
    members = 0
    try:
        with tarfile.open(path, mode) as archive:
            for member in archive:
                members += 1
                pure = Path(member.name)
                require(
                    member.name
                    and not pure.is_absolute()
                    and ".." not in pure.parts,
                    "{}: unsafe member path {!r}".format(label, member.name),
                )
                require(
                    member.isfile()
                    or member.isdir()
                    or member.issym()
                    or member.islnk(),
                    "{}: unsupported special member {!r}".format(
                        label, member.name
                    ),
                )
    except (tarfile.TarError, OSError, EOFError) as exc:
        reject("{}: invalid tar layer: {}".format(label, exc))
    require(members > 0, "{}: empty tar layer".format(label))
    return sha256_uncompressed_layer(path, media_type)


def verify_image_layout(
    root: Path, expected_manifest_digest: str, label: str
) -> Dict[str, object]:
    require(root.is_dir(), "{}: missing directory {}".format(label, root))
    layout = load_json(root / "oci-layout", "{} oci-layout".format(label))
    require(
        layout == {"imageLayoutVersion": "1.0.0"},
        "{} oci-layout: expected imageLayoutVersion 1.0.0 only".format(label),
    )
    index = load_json(root / "index.json", "{} index".format(label))
    require(
        index.get("schemaVersion") == 2,
        "{} index: schemaVersion must be 2".format(label),
    )
    manifests = require_json_list(
        index.get("manifests"), "{} index manifests".format(label)
    )
    require(
        len(manifests) == 1,
        "{} index: expected exactly one platform manifest".format(label),
    )
    descriptor = require_json_object(
        manifests[0], "{} manifest descriptor".format(label)
    )
    require(
        descriptor.get("mediaType") in OCI_MANIFEST_MEDIA_TYPES,
        "{} manifest descriptor: unexpected mediaType".format(label),
    )
    require(
        descriptor.get("digest") == expected_manifest_digest,
        "{} manifest descriptor: digest differs from input lock".format(label),
    )
    platform = require_json_object(
        descriptor.get("platform"), "{} manifest platform".format(label)
    )
    require(
        platform.get("os") == "linux" and platform.get("architecture") == "amd64",
        "{} manifest platform: expected linux/amd64".format(label),
    )
    manifest_path = verify_oci_blob(root, descriptor, "{} manifest".format(label))
    manifest = load_json(manifest_path, "{} manifest".format(label))
    require(
        manifest.get("schemaVersion") == 2,
        "{} manifest: schemaVersion must be 2".format(label),
    )
    require(
        manifest.get("mediaType") in OCI_MANIFEST_MEDIA_TYPES,
        "{} manifest: unexpected mediaType".format(label),
    )

    config = require_json_object(
        manifest.get("config"), "{} config descriptor".format(label)
    )
    require(
        config.get("mediaType") in OCI_CONFIG_MEDIA_TYPES,
        "{} config descriptor: unexpected mediaType".format(label),
    )
    config_path = verify_oci_blob(root, config, "{} config".format(label))
    config_json = load_json(config_path, "{} config".format(label))
    require(
        config_json.get("os") == "linux"
        and config_json.get("architecture") == "amd64",
        "{} config: expected linux/amd64".format(label),
    )

    layers = require_json_list(manifest.get("layers"), "{} layers".format(label))
    require(bool(layers), "{} layers: expected at least one layer".format(label))
    rootfs = require_json_object(
        config_json.get("rootfs"), "{} config rootfs".format(label)
    )
    require(
        rootfs.get("type") == "layers",
        "{} config rootfs: type must be layers".format(label),
    )
    diff_ids = require_json_list(
        rootfs.get("diff_ids"), "{} config rootfs diff_ids".format(label)
    )
    require(
        len(diff_ids) == len(layers),
        "{} config rootfs: diff_ids/layers count mismatch".format(label),
    )

    normalized_layers: List[Dict[str, object]] = []
    for index, raw_layer in enumerate(layers):
        layer_label = "{} layer {}".format(label, index)
        layer = require_json_object(raw_layer, layer_label)
        media_type = layer.get("mediaType")
        require(
            media_type in OCI_LAYER_MEDIA_TYPES,
            "{}: unexpected mediaType".format(layer_label),
        )
        path = verify_oci_blob(root, layer, layer_label)
        diff_id = diff_ids[index]
        require(
            isinstance(diff_id, str) and bool(OCI_DIGEST_RE.fullmatch(diff_id)),
            "{}: invalid config diff_id".format(layer_label),
        )
        observed_diff_id = verify_layer_archive(path, str(media_type), layer_label)
        require(
            diff_id == "sha256:" + observed_diff_id,
            "{}: config diff_id mismatch".format(layer_label),
        )
        normalized_layers.append(dict(layer))
    return {"config": config_json, "layers": normalized_layers}


def verify_registry_image_index(
    path: Path, expected_index_digest: str, expected_manifest_digest: str
) -> None:
    verify_hashed_file(
        path, expected_index_digest.removeprefix("sha256:"), "base registry index"
    )
    index = load_json(path, "base registry index")
    require(
        index.get("schemaVersion") == 2,
        "base registry index: schemaVersion must be 2",
    )
    manifests = require_json_list(
        index.get("manifests"), "base registry index manifests"
    )
    matches = []
    for raw_descriptor in manifests:
        descriptor = require_json_object(
            raw_descriptor, "base registry manifest descriptor"
        )
        platform = require_json_object(
            descriptor.get("platform"), "base registry manifest platform"
        )
        if (
            platform.get("os") == "linux"
            and platform.get("architecture") == "amd64"
        ):
            matches.append(descriptor)
    require(
        len(matches) == 1,
        "base registry index: expected exactly one linux/amd64 manifest",
    )
    require(
        matches[0].get("digest") == expected_manifest_digest,
        "base registry index: linux/amd64 digest mismatch",
    )


def derived_image_labels(values: Mapping[str, str]) -> Dict[str, str]:
    return {
        "org.opencontainers.image.base.name": values["linux_build_image"],
        "org.opencontainers.image.base.digest": values["linux_amd64_manifest"],
        "io.expose.hermes-fabric.cmake": values["cmake"],
        "io.expose.hermes-fabric.node": values["node"],
        "io.expose.hermes-fabric.yarn": values["yarn"],
        "io.expose.hermes-fabric.android.compile-sdk": values[
            "android_compile_sdk"
        ],
        "io.expose.hermes-fabric.android.build-tools": values[
            "android_build_tools"
        ],
        "io.expose.hermes-fabric.android.ndk": values["android_ndk"],
    }


def verify_derived_toolchain_probe(
    path: Path, expected_sha256: str, values: Mapping[str, str]
) -> None:
    verify_hashed_file(path, expected_sha256, "derived toolchain probe")
    probe = load_json(path, "derived toolchain probe")
    expected = {
        "format": "hermes-fabric-derived-toolchain-probe-v1",
        "derived_build_image_digest": values["derived_build_image_digest"],
        "os": "linux",
        "architecture": "amd64",
        "cc_present": True,
        "cxx_present": True,
        "java_present": True,
        "javac_present": True,
        "ninja_present": True,
        "cmake": values["cmake"],
        "node": values["node"],
        "yarn": values["yarn"],
        "android_compile_sdk": values["android_compile_sdk"],
        "android_build_tools": values["android_build_tools"],
        "android_ndk": values["android_ndk"],
    }
    require(
        probe == expected,
        "derived toolchain probe: values differ from reviewed input lock",
    )


# @ref LLP 0138#bounded-hermesfabric-gate — a digest string alone is not an
# acquired image. Build admission verifies the pinned registry index and base
# layout, then requires a structurally valid derived image whose layer prefix
# is exactly that base. A separate reviewed probe attests the in-image
# toolchain; labels alone are not treated as runnable-tool evidence.
def verify_derived_oci_layout(
    base_index: Path,
    base_root: Path,
    derived_root: Path,
    values: Mapping[str, str],
) -> None:
    verify_registry_image_index(
        base_index,
        values["linux_build_image_index"],
        values["linux_amd64_manifest"],
    )
    base = verify_image_layout(
        base_root, values["linux_amd64_manifest"], "base OCI"
    )
    derived = verify_image_layout(
        derived_root, values["derived_build_image_digest"], "derived OCI"
    )
    base_layers = require_json_list(base.get("layers"), "base OCI verified layers")
    derived_layers = require_json_list(
        derived.get("layers"), "derived OCI verified layers"
    )
    require(
        len(derived_layers) > len(base_layers),
        "derived OCI: expected at least one layer beyond the pinned base",
    )
    for index, base_layer in enumerate(base_layers):
        derived_layer = require_json_object(
            derived_layers[index], "derived OCI inherited layer {}".format(index)
        )
        base_descriptor = require_json_object(
            base_layer, "base OCI inherited layer {}".format(index)
        )
        require(
            derived_layer.get("digest") == base_descriptor.get("digest")
            and derived_layer.get("size") == base_descriptor.get("size"),
            "derived OCI: layer prefix differs from pinned base at index {}".format(
                index
            ),
        )
    config = require_json_object(derived.get("config"), "derived OCI verified config")
    runtime_config = require_json_object(
        config.get("config"), "derived OCI runtime config"
    )
    labels = require_json_object(
        runtime_config.get("Labels"), "derived OCI runtime labels"
    )
    for key, expected in derived_image_labels(values).items():
        require(
            labels.get(key) == expected,
            "derived OCI label {} mismatch".format(key),
        )


def verify_gradle_distribution(path: Path, values: Mapping[str, str]) -> None:
    verify_hashed_file(
        path, values["gradle_distribution_sha256"], "Gradle distribution"
    )
    required = {
        "gradle-{}/bin/gradle".format(values["gradle"]),
        "gradle-{}/lib/gradle-core-{}.jar".format(
            values["gradle"], values["gradle"]
        ),
    }
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            bad = archive.testzip()
    except (OSError, zipfile.BadZipFile) as exc:
        reject("Gradle distribution: invalid ZIP: {}".format(exc))
    require(bad is None, "Gradle distribution: corrupt member {}".format(bad))
    require(
        required <= names,
        "Gradle distribution: missing pinned Gradle executable/core entries",
    )


def verify_gradle_metadata(
    path: Path, expected_sha256: str, artifact_cache: Path
) -> None:
    verify_hashed_file(path, expected_sha256, "Gradle verification metadata")
    raw = read_bounded(
        path, MAX_TEXT_FILE_BYTES, "Gradle verification metadata"
    )
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        reject("Gradle verification metadata: invalid XML: {}".format(exc))
    namespace = "{{{}}}".format(GRADLE_XML_NAMESPACE)
    require(
        root.tag == namespace + "verification-metadata",
        "Gradle verification metadata: wrong root namespace/name",
    )
    configuration = root.find(namespace + "configuration")
    components = root.find(namespace + "components")
    require(
        configuration is not None and components is not None,
        "Gradle verification metadata: configuration/components are required",
    )
    verify_metadata = configuration.find(namespace + "verify-metadata")
    require(
        verify_metadata is not None
        and (verify_metadata.text or "").strip() == "true",
        "Gradle verification metadata: verify-metadata must be true",
    )
    # @ref LLP 0138#bounded-hermesfabric-gate — a trusted-artifact bypass can
    # make Gradle accept bytes outside the retained SHA-256 closure.
    require(
        configuration.find(namespace + "trusted-artifacts") is None,
        "Gradle verification metadata: trusted-artifacts bypass is forbidden",
    )
    component_count = 0
    artifact_count = 0
    coordinates = set()
    artifact_hashes = set()
    for component in components.findall(namespace + "component"):
        component_count += 1
        coordinate = (
            component.get("group"),
            component.get("name"),
            component.get("version"),
        )
        require(
            all(coordinate) and coordinate not in coordinates,
            "Gradle verification metadata: invalid/duplicate component",
        )
        coordinates.add(coordinate)
        artifacts = component.findall(namespace + "artifact")
        require(
            bool(artifacts),
            "Gradle verification metadata: component has no artifacts",
        )
        for artifact in artifacts:
            artifact_count += 1
            require(
                bool(artifact.get("name")),
                "Gradle verification metadata: artifact name is required",
            )
            checksums = artifact.findall(namespace + "sha256")
            require(
                len(checksums) == 1
                and bool(SHA256_RE.fullmatch(checksums[0].get("value") or "")),
                "Gradle verification metadata: every artifact needs one SHA-256",
            )
            artifact_hashes.add(checksums[0].get("value"))
            require(
                not list(artifact.findall(namespace + "sha1"))
                and not list(artifact.findall(namespace + "md5")),
                "Gradle verification metadata: weak checksums are forbidden",
            )
    require(
        component_count > 0 and artifact_count > 0,
        "Gradle verification metadata: empty dependency closure",
    )
    require(
        artifact_cache.is_dir(),
        "Gradle artifact cache: missing directory {}".format(artifact_cache),
    )
    cache_entries = list(artifact_cache.iterdir())
    require(
        all(entry.is_file() and not entry.is_symlink() for entry in cache_entries),
        "Gradle artifact cache: entries must be non-symlink regular files",
    )
    observed_names = {entry.name for entry in cache_entries}
    require(
        observed_names == artifact_hashes,
        "Gradle artifact cache: content-addressed closure differs from metadata",
    )
    for sha256 in sorted(artifact_hashes):
        verify_hashed_file(
            artifact_cache / sha256, sha256, "Gradle artifact {}".format(sha256)
        )


def verify_download_archive(path: Path, label: str) -> None:
    members = 0
    try:
        with tarfile.open(path, "r:*") as archive:
            for member in archive:
                members += 1
                pure = Path(member.name)
                require(
                    member.name
                    and not pure.is_absolute()
                    and ".." not in pure.parts,
                    "{}: unsafe member path {!r}".format(label, member.name),
                )
    except (tarfile.TarError, OSError, EOFError) as exc:
        reject("{}: invalid tar archive: {}".format(label, exc))
    require(members > 0, "{}: empty tar archive".format(label))


def verify_native_tarball_manifest(
    path: Path, expected_sha256: str, tarball_cache: Path
) -> None:
    verify_hashed_file(path, expected_sha256, "native tarball manifest")
    manifest = load_json(path, "native tarball manifest")
    require(
        manifest.get("format") == "hermes-fabric-native-tarballs-v1",
        "native tarball manifest: wrong format",
    )
    raw_entries = require_json_list(
        manifest.get("entries"), "native tarball manifest entries"
    )
    require(
        len(raw_entries) == len(NATIVE_TARBALL_NAMES),
        "native tarball manifest: expected exact audited dependency set",
    )
    names = set()
    urls = set()
    filenames = set()
    require(
        tarball_cache.is_dir(),
        "native tarball cache: missing directory {}".format(tarball_cache),
    )
    for raw_entry in raw_entries:
        entry = require_json_object(raw_entry, "native tarball entry")
        require(
            set(entry) == {"name", "url", "sha256", "filename", "size"},
            "native tarball entry: expected name/url/sha256/filename/size only",
        )
        name = entry.get("name")
        url = entry.get("url")
        sha256 = entry.get("sha256")
        filename = entry.get("filename")
        size = entry.get("size")
        require(
            isinstance(name, str)
            and name in NATIVE_TARBALL_NAMES
            and name not in names,
            "native tarball entry: unknown/duplicate name",
        )
        require(
            isinstance(url, str) and url not in urls,
            "native tarball entry: invalid/duplicate URL",
        )
        parsed = urllib.parse.urlsplit(url)
        require(
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and not parsed.fragment,
            "native tarball entry: URL must be credential-free HTTPS",
        )
        require(
            isinstance(sha256, str) and bool(SHA256_RE.fullmatch(sha256)),
            "native tarball entry: invalid SHA-256",
        )
        require(
            isinstance(filename, str)
            and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", filename))
            and filename not in filenames,
            "native tarball entry: invalid/duplicate filename",
        )
        require(
            isinstance(size, int) and not isinstance(size, bool) and size > 0,
            "native tarball entry: invalid size",
        )
        artifact = tarball_cache / filename
        require(
            artifact.is_file() and not artifact.is_symlink(),
            "native tarball entry: missing non-symlink artifact {}".format(
                artifact
            ),
        )
        require(
            artifact.stat().st_size == size,
            "native tarball entry: size mismatch for {}".format(filename),
        )
        verify_hashed_file(artifact, sha256, "native tarball {}".format(name))
        verify_download_archive(artifact, "native tarball {}".format(name))
        names.add(name)
        urls.add(url)
        filenames.add(filename)
    require(
        names == NATIVE_TARBALL_NAMES,
        "native tarball manifest: dependency set mismatch",
    )
    cache_entries = list(tarball_cache.iterdir())
    require(
        all(entry.is_file() and not entry.is_symlink() for entry in cache_entries)
        and {entry.name for entry in cache_entries} == filenames,
        "native tarball cache: exact manifest closure required",
    )


def verify_inputs(
    lock_path: Path,
    phase: str,
    react_native_source: Optional[Path] = None,
    hermes_source: Optional[Path] = None,
    base_image_index: Optional[Path] = None,
    base_oci_layout: Optional[Path] = None,
    derived_oci_layout: Optional[Path] = None,
    derived_toolchain_probe: Optional[Path] = None,
    gradle_distribution: Optional[Path] = None,
    gradle_verification_metadata: Optional[Path] = None,
    gradle_artifact_cache: Optional[Path] = None,
    native_tarball_manifest: Optional[Path] = None,
    native_tarball_cache: Optional[Path] = None,
) -> Dict[str, str]:
    require(phase in ("static", "build-ready"), "unknown verification phase {!r}".format(phase))
    values = parse_lock(lock_path)
    validate_lock(values)
    validate_cmake_environment(values)

    build_artifact_options = (
        ("base-image-index", base_image_index),
        ("base-oci-layout", base_oci_layout),
        ("derived-oci-layout", derived_oci_layout),
        ("derived-toolchain-probe", derived_toolchain_probe),
        ("gradle-distribution", gradle_distribution),
        ("gradle-verification-metadata", gradle_verification_metadata),
        ("gradle-artifact-cache", gradle_artifact_cache),
        ("native-tarball-manifest", native_tarball_manifest),
        ("native-tarball-cache", native_tarball_cache),
    )
    if phase == "static":
        forbidden = [
            "static phase: build-only option --{} is forbidden".format(option)
            for option, path in build_artifact_options
            if path is not None
        ]
        if forbidden:
            raise VerificationError(forbidden)

    if phase == "build-ready":
        require_build_ready(
            values,
            react_native_source,
            hermes_source,
            base_image_index,
            base_oci_layout,
            derived_oci_layout,
            derived_toolchain_probe,
            gradle_distribution,
            gradle_verification_metadata,
            gradle_artifact_cache,
            native_tarball_manifest,
            native_tarball_cache,
        )
    if react_native_source is not None:
        verify_react_native_source(react_native_source, values)
    if hermes_source is not None:
        verify_hermes_source(hermes_source, values)
    if phase == "build-ready":
        assert base_image_index is not None
        assert base_oci_layout is not None
        assert derived_oci_layout is not None
        assert derived_toolchain_probe is not None
        assert gradle_distribution is not None
        assert gradle_verification_metadata is not None
        assert gradle_artifact_cache is not None
        assert native_tarball_manifest is not None
        assert native_tarball_cache is not None
        verify_derived_oci_layout(
            base_image_index,
            base_oci_layout,
            derived_oci_layout,
            values,
        )
        verify_derived_toolchain_probe(
            derived_toolchain_probe,
            values["derived_toolchain_probe_sha256"],
            values,
        )
        verify_gradle_distribution(gradle_distribution, values)
        verify_gradle_metadata(
            gradle_verification_metadata,
            values["gradle_verification_metadata_sha256"],
            gradle_artifact_cache,
        )
        verify_native_tarball_manifest(
            native_tarball_manifest,
            values["native_tarball_manifest_sha256"],
            native_tarball_cache,
        )

    return {
        "lock_sha256": sha256_file(lock_path),
        "react_native_source": (
            "verified" if react_native_source is not None else "not-provided"
        ),
        "hermes_source": "verified" if hermes_source is not None else "not-provided",
        "base_image_index": (
            "verified"
            if phase == "build-ready" and base_image_index is not None
            else "not-provided"
        ),
        "base_oci_layout": (
            "verified"
            if phase == "build-ready" and base_oci_layout is not None
            else "not-provided"
        ),
        "derived_oci_layout": (
            "verified"
            if phase == "build-ready" and derived_oci_layout is not None
            else "not-provided"
        ),
        "derived_toolchain_probe": (
            "verified"
            if phase == "build-ready" and derived_toolchain_probe is not None
            else "not-provided"
        ),
        "gradle_distribution": (
            "verified"
            if phase == "build-ready" and gradle_distribution is not None
            else "not-provided"
        ),
        "gradle_verification_metadata": (
            "verified"
            if phase == "build-ready"
            and gradle_verification_metadata is not None
            else "not-provided"
        ),
        "gradle_artifact_cache": (
            "verified"
            if phase == "build-ready" and gradle_artifact_cache is not None
            else "not-provided"
        ),
        "native_tarball_manifest": (
            "verified"
            if phase == "build-ready" and native_tarball_manifest is not None
            else "not-provided"
        ),
        "native_tarball_cache": (
            "verified"
            if phase == "build-ready" and native_tarball_cache is not None
            else "not-provided"
        ),
    }


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify bounded Hermes/Fabric inputs without network access"
    )
    parser.add_argument("--lock", type=Path, default=DEFAULT_LOCK)
    parser.add_argument(
        "--phase", choices=("static", "build-ready"), default="static"
    )
    parser.add_argument("--react-native-source", type=Path)
    parser.add_argument("--hermes-source", type=Path)
    parser.add_argument("--base-image-index", type=Path)
    parser.add_argument("--base-oci-layout", type=Path)
    parser.add_argument("--derived-oci-layout", type=Path)
    parser.add_argument("--derived-toolchain-probe", type=Path)
    parser.add_argument("--gradle-distribution", type=Path)
    parser.add_argument("--gradle-verification-metadata", type=Path)
    parser.add_argument("--gradle-artifact-cache", type=Path)
    parser.add_argument("--native-tarball-manifest", type=Path)
    parser.add_argument("--native-tarball-cache", type=Path)
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    try:
        result = verify_inputs(
            args.lock,
            args.phase,
            react_native_source=args.react_native_source,
            hermes_source=args.hermes_source,
            base_image_index=args.base_image_index,
            base_oci_layout=args.base_oci_layout,
            derived_oci_layout=args.derived_oci_layout,
            derived_toolchain_probe=args.derived_toolchain_probe,
            gradle_distribution=args.gradle_distribution,
            gradle_verification_metadata=args.gradle_verification_metadata,
            gradle_artifact_cache=args.gradle_artifact_cache,
            native_tarball_manifest=args.native_tarball_manifest,
            native_tarball_cache=args.native_tarball_cache,
        )
    except VerificationError as exc:
        print("hermes_fabric_gate_verifier=FAIL")
        print("phase={}".format(args.phase))
        for message in exc.messages:
            print("error={}".format(message))
        return 2

    print("hermes_fabric_gate_verifier=PASS")
    print("phase={}".format(args.phase))
    for key in (
        "lock_sha256",
        "react_native_source",
        "hermes_source",
        "base_image_index",
        "base_oci_layout",
        "derived_oci_layout",
        "derived_toolchain_probe",
        "gradle_distribution",
        "gradle_verification_metadata",
        "gradle_artifact_cache",
        "native_tarball_manifest",
        "native_tarball_cache",
    ):
        print("{}={}".format(key, result[key]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
