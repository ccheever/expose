#!/usr/bin/env python3
"""Capture or verify an LLP 0143 native-toolchain closure.

The capture operation hashes a predeclared set of complete roots without
compiling a target or learning an allowlist from a build trace. The resulting
closure manifest is stored beneath a digest-addressed CAS directory; the small
per-host manifest is suitable for review and check-in.

@ref LLP 0143#hermetic-integration-build — native compilers, SDK/sysroot
bytes, tools, and symlinks are owner-approved inputs, not ambient host state.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Mapping, Sequence


FORMAT_SPEC = "exact-native-toolchain-capture-spec-v1"
FORMAT_CLOSURE = "exact-native-toolchain-closure-v1"
FORMAT_HOST = "exact-native-toolchain-host-v1"
MAX_SPEC_BYTES = 1024 * 1024
MAX_MANIFEST_BYTES = 512 * 1024 * 1024
MAX_VERSION_BYTES = 64 * 1024
READ_CHUNK = 1024 * 1024
SHA256_LENGTH = 64
REQUIRED_TOOL_ROLES = frozenset(
    {
        "archiver",
        "cargo",
        "c_compiler",
        "cxx_compiler",
        "linker",
        "ranlib",
        "rustc",
    }
)
OPTIONAL_TOOL_ROLES = frozenset({"pkg_config"})
ALL_TOOL_ROLES = REQUIRED_TOOL_ROLES | OPTIONAL_TOOL_ROLES


class CaptureError(Exception):
    """A deterministic, operator-actionable admission failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CaptureError(message)


def canonical_bytes(value: Any) -> bytes:
    return (
        json.dumps(
            value,
            ensure_ascii=False,
            separators=(",", ":"),
            sort_keys=True,
        )
        + "\n"
    ).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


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
        raise CaptureError(f"could not hash {path}: {exc}") from exc
    return digest.hexdigest()


def read_bounded(path: Path, maximum: int, label: str) -> bytes:
    require(path.is_file() and not path.is_symlink(), f"{label}: not a regular file: {path}")
    try:
        with path.open("rb") as source:
            value = source.read(maximum + 1)
    except OSError as exc:
        raise CaptureError(f"{label}: could not read {path}: {exc}") from exc
    require(len(value) <= maximum, f"{label}: exceeds {maximum} bytes: {path}")
    return value


def read_json(path: Path, maximum: int, label: str) -> Any:
    raw = read_bounded(path, maximum, label)

    def reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        output: dict[str, Any] = {}
        for key, value in pairs:
            if key in output:
                raise CaptureError(f"{label}: duplicate object key {key!r}")
            output[key] = value
        return output

    try:
        return json.loads(
            raw,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(
                CaptureError(f"{label}: non-finite number {value}")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CaptureError(f"{label}: invalid UTF-8 JSON: {exc}") from exc


def validate_name(value: Any, label: str) -> str:
    require(isinstance(value, str) and value, f"{label}: expected a nonempty string")
    require(value.isascii(), f"{label}: expected ASCII")
    require(
        all(character.isalnum() or character in "._-" for character in value),
        f"{label}: only ASCII letters, digits, '.', '_', and '-' are allowed",
    )
    return value


def validate_logical_path(value: Any, label: str, *, allow_dot: bool = False) -> str:
    require(isinstance(value, str), f"{label}: expected string")
    require(value != "", f"{label}: empty path")
    require("\\" not in value, f"{label}: backslash is forbidden")
    require(not value.startswith("/"), f"{label}: absolute logical path is forbidden")
    if allow_dot and value == ".":
        return value
    components = value.split("/")
    require(
        all(component not in ("", ".", "..") for component in components),
        f"{label}: noncanonical component",
    )
    require(
        all(ord(character) >= 0x20 and character != "\x7f" for character in value),
        f"{label}: control byte is forbidden",
    )
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CaptureError(f"{label}: path is not valid UTF-8") from exc
    return value


def validate_sha256(value: Any, label: str) -> str:
    require(
        isinstance(value, str)
        and len(value) == SHA256_LENGTH
        and all(character in "0123456789abcdef" for character in value),
        f"{label}: expected lowercase SHA-256",
    )
    return value


def validate_nonnegative_int(value: Any, label: str) -> int:
    require(
        isinstance(value, int) and not isinstance(value, bool) and value >= 0,
        f"{label}: expected nonnegative integer",
    )
    return value


def validate_mode(value: Any, label: str) -> int:
    value = validate_nonnegative_int(value, label)
    require(value <= 0o7777, f"{label}: invalid POSIX mode")
    return value


def split_logical_reference(value: Any, label: str) -> tuple[str, str]:
    require(isinstance(value, str), f"{label}: expected string")
    require(value.count(":") == 1, f"{label}: expected root:path")
    root, path = value.split(":", 1)
    validate_name(root, f"{label} root")
    validate_logical_path(path, f"{label} path", allow_dot=True)
    return root, path


def logical_reference(root: str, path: str) -> str:
    return f"{root}:{path}"


def canonical_path(path: Path, label: str, *, must_exist: bool) -> Path:
    require(path.is_absolute(), f"{label}: expected absolute path")
    try:
        resolved = path.resolve(strict=must_exist)
    except (OSError, RuntimeError) as exc:
        raise CaptureError(f"{label}: cannot resolve {path}: {exc}") from exc
    if must_exist:
        require(resolved == path, f"{label}: path is not canonical: {path}")
    return resolved


def validate_sorted_unique_strings(values: Any, label: str) -> list[str]:
    require(isinstance(values, list), f"{label}: expected list")
    require(all(isinstance(value, str) for value in values), f"{label}: expected strings")
    require(values == sorted(set(values)), f"{label}: must be sorted and unique")
    return values


def mode_bits(metadata: os.stat_result) -> int:
    return stat.S_IMODE(metadata.st_mode)


def path_is_within(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def parse_spec(path: Path) -> dict[str, Any]:
    value = read_json(path, MAX_SPEC_BYTES, "capture spec")
    require(isinstance(value, dict), "capture spec: expected object")
    allowed = {
        "allowed_cross_root_symlinks",
        "deployment_target",
        "format",
        "host_id",
        "native_link_inputs",
        "roots",
        "target_triple",
        "tools",
    }
    require(set(value) == allowed, "capture spec: missing or unknown top-level field")
    require(value["format"] == FORMAT_SPEC, f"capture spec: expected format {FORMAT_SPEC}")
    validate_name(value["host_id"], "capture spec host_id")
    validate_name(value["target_triple"], "capture spec target_triple")
    require(
        isinstance(value["deployment_target"], str) and value["deployment_target"],
        "capture spec deployment_target: expected nonempty string",
    )
    require(isinstance(value["roots"], list) and value["roots"], "capture spec: roots required")
    require(isinstance(value["tools"], list) and value["tools"], "capture spec: tools required")
    tool_roles: set[str] = set()
    tool_role_order: list[str] = []
    for index, item in enumerate(value["tools"]):
        label = f"capture spec tools[{index}]"
        require(isinstance(item, dict), f"{label}: expected object")
        require(
            set(item)
            in (
                {"name", "path", "version_args"},
                {"name", "path", "version_args", "version_exit"},
            ),
            f"{label}: invalid fields",
        )
        role = validate_name(item["name"], f"{label}.name")
        require(role in ALL_TOOL_ROLES, f"{label}.name: unknown tool role")
        require(role not in tool_roles, f"{label}.name: duplicate tool role")
        require(
            isinstance(item["path"], str) and Path(item["path"]).is_absolute(),
            f"{label}.path: expected absolute path",
        )
        require(
            isinstance(item["version_args"], list)
            and all(
                isinstance(argument, str) and "\x00" not in argument
                for argument in item["version_args"]
            ),
            f"{label}.version_args: invalid",
        )
        expected_exit = item.get("version_exit", 0)
        require(
            isinstance(expected_exit, int)
            and not isinstance(expected_exit, bool)
            and 0 <= expected_exit <= 255,
            f"{label}.version_exit: invalid",
        )
        tool_roles.add(role)
        tool_role_order.append(role)
    require(
        REQUIRED_TOOL_ROLES <= tool_roles <= ALL_TOOL_ROLES,
        "capture spec tools: roles must contain exactly the required roles "
        f"{sorted(REQUIRED_TOOL_ROLES)} plus optional {sorted(OPTIONAL_TOOL_ROLES)}",
    )
    require(
        tool_role_order == sorted(tool_role_order),
        "capture spec tools: roles must be sorted",
    )
    link_inputs = validate_sorted_unique_strings(
        value["native_link_inputs"], "capture spec native_link_inputs"
    )
    require(link_inputs, "capture spec native_link_inputs: at least one entry is required")
    for index, reference in enumerate(link_inputs):
        split_logical_reference(
            reference, f"capture spec native_link_inputs[{index}]"
        )
    cross_root = value["allowed_cross_root_symlinks"]
    require(
        isinstance(cross_root, list),
        "capture spec allowed_cross_root_symlinks: expected list",
    )
    canonical_cross_root: list[dict[str, str]] = []
    for index, item in enumerate(cross_root):
        label = f"capture spec allowed_cross_root_symlinks[{index}]"
        require(isinstance(item, dict), f"{label}: expected object")
        require(
            set(item) == {"destination", "source", "target"},
            f"{label}: invalid fields",
        )
        split_logical_reference(item["source"], f"{label}.source")
        split_logical_reference(item["destination"], f"{label}.destination")
        target = validate_symlink_target(item["target"], f"{label}.target")
        canonical_cross_root.append(
            {
                "destination": item["destination"],
                "source": item["source"],
                "target": target,
            }
        )
    require(
        cross_root
        == sorted(
            canonical_cross_root,
            key=lambda item: (item["source"], item["target"], item["destination"]),
        )
        and len({item["source"] for item in canonical_cross_root})
        == len(canonical_cross_root),
        "capture spec allowed_cross_root_symlinks: must be source-sorted with unique sources",
    )
    return value


def declared_roots(
    spec: Mapping[str, Any], *, require_physical_roots: bool
) -> list[tuple[str, Path]]:
    """Validate the exact logical-to-absolute root map in a capture spec.

    A coordinator can validate a transferred manifest from another host
    without having that host's absolute roots mounted.  The capture and
    recapture paths additionally require those roots to exist and to be real,
    canonical filesystem objects.
    """

    roots: list[tuple[str, Path]] = []
    names: set[str] = set()
    canonical_paths: set[Path] = set()
    for index, item in enumerate(spec["roots"]):
        require(isinstance(item, dict), f"capture spec roots[{index}]: expected object")
        require(set(item) == {"name", "path"}, f"capture spec roots[{index}]: invalid fields")
        name = validate_name(item["name"], f"capture spec roots[{index}].name")
        require(name not in names, f"capture spec: duplicate root name {name}")
        raw_path = item["path"]
        require(
            isinstance(raw_path, str) and Path(raw_path).is_absolute(),
            f"capture spec root {name}: expected absolute path",
        )
        candidate = Path(raw_path)
        require(
            Path(os.path.normpath(raw_path)) == candidate,
            f"capture spec root {name}: path is not lexically canonical",
        )
        if require_physical_roots:
            canonical = canonical_path(
                candidate, f"capture spec root {name}", must_exist=True
            )
            try:
                metadata = candidate.lstat()
            except OSError as exc:
                raise CaptureError(
                    f"capture spec root {name}: cannot stat {candidate}: {exc}"
                ) from exc
            require(
                not stat.S_ISLNK(metadata.st_mode),
                f"capture spec root {name}: root is a symlink",
            )
            require(
                stat.S_ISDIR(metadata.st_mode) or stat.S_ISREG(metadata.st_mode),
                f"capture spec root {name}: expected regular file or directory",
            )
        else:
            canonical = candidate
        require(canonical not in canonical_paths, f"capture spec: duplicate root {canonical}")
        for other_name, other in roots:
            require(
                not path_is_within(canonical, other) and not path_is_within(other, canonical),
                f"capture spec roots overlap: {name}={canonical} and {other_name}={other}",
            )
        names.add(name)
        canonical_paths.add(canonical)
        roots.append((name, canonical))
    return sorted(roots)


def admit_roots(spec: Mapping[str, Any]) -> list[tuple[str, Path]]:
    return declared_roots(spec, require_physical_roots=True)


def scan_root(name: str, root: Path) -> tuple[list[dict[str, Any]], dict[Path, str]]:
    entries: list[dict[str, Any]] = []
    physical_to_logical: dict[Path, str] = {root: logical_reference(name, ".")}
    try:
        root_metadata = root.lstat()
    except OSError as exc:
        raise CaptureError(f"toolchain root {name}: cannot stat {root}: {exc}") from exc
    if stat.S_ISREG(root_metadata.st_mode):
        return (
            [
                {
                    "mode": mode_bits(root_metadata),
                    "path": ".",
                    "root": name,
                    "sha256": sha256_file(root),
                    "size": root_metadata.st_size,
                    "type": "regular",
                }
            ],
            physical_to_logical,
        )

    def visit(directory: Path, relative: str) -> None:
        try:
            children = sorted(
                os.scandir(directory), key=lambda entry: os.fsencode(entry.name)
            )
        except OSError as exc:
            raise CaptureError(
                f"toolchain root {name}: cannot enumerate {directory}: {exc}"
            ) from exc
        for child in children:
            child_relative = child.name if relative == "." else f"{relative}/{child.name}"
            validate_logical_path(child_relative, f"toolchain root {name}")
            child_path = Path(child.path)
            try:
                metadata = child.stat(follow_symlinks=False)
            except OSError as exc:
                raise CaptureError(
                    f"toolchain root {name}: cannot stat {child_path}: {exc}"
                ) from exc
            physical_to_logical[child_path] = logical_reference(name, child_relative)
            entry: dict[str, Any] = {
                "mode": mode_bits(metadata),
                "path": child_relative,
                "root": name,
            }
            if stat.S_ISDIR(metadata.st_mode):
                entry["type"] = "directory"
                entries.append(entry)
                visit(child_path, child_relative)
            elif stat.S_ISREG(metadata.st_mode):
                entry.update(
                    {
                        "sha256": sha256_file(child_path),
                        "size": metadata.st_size,
                        "type": "regular",
                    }
                )
                entries.append(entry)
            elif stat.S_ISLNK(metadata.st_mode):
                try:
                    target = os.readlink(child_path)
                except OSError as exc:
                    raise CaptureError(
                        f"toolchain root {name}: cannot read symlink {child_path}: {exc}"
                    ) from exc
                validate_symlink_target(target, f"toolchain symlink {child_path}")
                entry.update({"target": target, "type": "symlink"})
                entries.append(entry)
            else:
                raise CaptureError(f"toolchain root {name}: non-regular entry {child_path}")

    entries.append(
        {
            "mode": mode_bits(root_metadata),
            "path": ".",
            "root": name,
            "type": "directory",
        }
    )
    visit(root, ".")
    return entries, physical_to_logical


def entry_reference(entry: Mapping[str, Any]) -> str:
    return logical_reference(entry["root"], entry["path"])


def validate_symlink_target(target: Any, label: str) -> str:
    require(isinstance(target, str) and target, f"{label}: empty symlink target")
    require("\x00" not in target, f"{label}: NUL is forbidden")
    require(not Path(target).is_absolute(), f"{label}: absolute target is forbidden")
    require(
        all(ord(character) >= 0x20 and character != "\x7f" for character in target),
        f"{label}: control byte is forbidden",
    )
    try:
        target.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise CaptureError(f"{label}: target is not valid UTF-8") from exc
    return target


def lexical_symlink_target(source: Path, target: str) -> Path:
    """Return the lexical endpoint without hiding leave-and-return traversal.

    The caller separately identifies the source root. This helper deliberately
    does not call realpath: realpath can hide a leave-and-return edge.
    """

    validate_symlink_target(target, f"toolchain symlink {source}")
    return Path(os.path.normpath(os.fspath(source.parent / target)))


def path_left_root(source: Path, root: Path, target: str) -> bool:
    relative_parent = source.parent.relative_to(root)
    stack = [] if relative_parent == Path(".") else list(relative_parent.parts)
    left = False
    for component in target.split("/"):
        if component in ("", "."):
            continue
        if component == "..":
            if stack:
                stack.pop()
            else:
                left = True
        else:
            stack.append(component)
    return left


def root_for_physical_path(
    path: Path, roots: Sequence[tuple[str, Path]]
) -> tuple[str, Path] | None:
    for name, root in roots:
        if path_is_within(path, root):
            return name, root
    return None


def resolve_manifest_path(
    initial: Path,
    *,
    entries_by_physical: Mapping[Path, Mapping[str, Any]],
    physical_to_logical: Mapping[Path, str],
    roots: Sequence[tuple[str, Path]],
) -> tuple[str, list[str]]:
    """Resolve a path while admitting every symlink hop from the manifest."""

    pending = list(initial.parts)
    current = Path(pending.pop(0)) if pending else Path("/")
    if not current.is_absolute():
        current = Path("/")
    seen: set[Path] = set()
    symlink_hops: list[str] = []
    maximum_hops = len(entries_by_physical) + 1
    while pending:
        current = current / pending.pop(0)
        entry = entries_by_physical.get(current)
        if entry is None or entry["type"] != "symlink":
            continue
        require(current not in seen, f"toolchain symlink cycle: {current}")
        seen.add(current)
        require(
            len(seen) <= maximum_hops,
            f"toolchain symlink resolution exceeds manifest bound: {initial}",
        )
        source_root = root_for_physical_path(current, roots)
        require(source_root is not None, f"toolchain symlink source is outside roots: {current}")
        target = entry["target"]
        endpoint = lexical_symlink_target(current, target)
        require(
            root_for_physical_path(endpoint, roots) is not None,
            f"toolchain symlink escapes declared roots: {current} -> {target}",
        )
        symlink_hops.append(physical_to_logical[current])
        pending = list(endpoint.parts) + pending
        current = Path(pending.pop(0)) if pending else Path("/")
        if not current.is_absolute():
            current = Path("/")
    reference = physical_to_logical.get(current)
    require(
        reference is not None,
        f"toolchain symlink target is not separately manifested: {initial} -> {current}",
    )
    return reference, symlink_hops


def validate_symlinks(
    entries: Sequence[Mapping[str, Any]],
    roots: Sequence[tuple[str, Path]],
    physical_to_logical: Mapping[Path, str],
) -> tuple[dict[str, list[str]], list[dict[str, str]]]:
    root_map = dict(roots)
    entries_by_reference = {entry_reference(entry): entry for entry in entries}
    entries_by_physical = {
        root_map[entry["root"]] / entry["path"]: entry for entry in entries
    }
    chains: dict[str, list[str]] = {}
    cross_root: list[dict[str, str]] = []
    for entry in entries:
        if entry["type"] != "symlink":
            continue
        source = root_map[entry["root"]] / entry["path"]
        target = entry["target"]
        endpoint = lexical_symlink_target(source, target)
        endpoint_root = root_for_physical_path(endpoint, roots)
        require(
            endpoint_root is not None,
            f"toolchain symlink escapes declared roots: {source} -> {target}",
        )
        source_left_root = path_left_root(source, root_map[entry["root"]], target)
        is_cross_root = source_left_root or endpoint_root[0] != entry["root"]
        final_reference, intermediate_hops = resolve_manifest_path(
            endpoint,
            entries_by_physical=entries_by_physical,
            physical_to_logical=physical_to_logical,
            roots=roots,
        )
        final_entry = entries_by_reference[final_reference]
        require(
            final_entry["type"] != "symlink",
            f"toolchain symlink did not resolve to a terminal entry: {source}",
        )
        source_reference = entry_reference(entry)
        chains[source_reference] = [
            source_reference,
            *intermediate_hops,
            final_reference,
        ]
        if is_cross_root:
            direct_destination = physical_to_logical.get(endpoint)
            require(
                direct_destination is not None,
                "cross-root symlink destination is not separately manifested: "
                f"{source} -> {endpoint}",
            )
            cross_root.append(
                {
                    "destination": direct_destination,
                    "source": source_reference,
                    "target": target,
                }
            )
    cross_root.sort(key=lambda item: (item["source"], item["target"], item["destination"]))
    return chains, cross_root


def capture_entries(
    roots: Sequence[tuple[str, Path]],
    allowed_cross_root_symlinks: Sequence[Mapping[str, str]],
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    entries: list[dict[str, Any]] = []
    physical_to_logical: dict[Path, str] = {}
    for name, root in roots:
        root_entries, root_paths = scan_root(name, root)
        entries.extend(root_entries)
        physical_to_logical.update(root_paths)
    entries.sort(key=lambda entry: (entry["root"], entry["path"]))
    chains, discovered_cross_root = validate_symlinks(
        entries, roots, physical_to_logical
    )
    # @ref LLP 0143#hermetic-integration-build — root-union exceptions are exact edges.
    require(
        discovered_cross_root == list(allowed_cross_root_symlinks),
        "capture spec allowed_cross_root_symlinks differs from discovered "
        f"cross-root/leave-return edges: expected={list(allowed_cross_root_symlinks)!r} "
        f"discovered={discovered_cross_root!r}",
    )
    return entries, chains


def tool_version(path: Path, arguments: Sequence[str], expected_exit: int) -> str:
    environment = {
        "HOME": "/nonexistent",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": "",
        "TZ": "UTC",
    }
    try:
        completed = subprocess.run(
            [str(path), *arguments],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=environment,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CaptureError(f"could not query tool version for {path}: {exc}") from exc
    require(
        completed.returncode == expected_exit,
        f"tool version query for {path} exited {completed.returncode}, expected {expected_exit}",
    )
    require(len(completed.stdout) <= MAX_VERSION_BYTES, f"tool version output too large: {path}")
    try:
        output = completed.stdout.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CaptureError(f"tool version output is not UTF-8: {path}") from exc
    return output.replace("\r\n", "\n").rstrip("\n")


def capture_tools(
    spec: Mapping[str, Any],
    roots: Sequence[tuple[str, Path]],
    entries: Sequence[Mapping[str, Any]],
    symlink_chains: Mapping[str, Sequence[str]],
) -> list[dict[str, Any]]:
    by_reference = {entry_reference(entry): entry for entry in entries}
    physical_to_reference = {
        root / entry["path"]: entry_reference(entry)
        for root_name, root in roots
        for entry in entries
        if entry["root"] == root_name
    }
    root_map = dict(roots)
    output: list[dict[str, Any]] = []
    names: set[str] = set()
    for index, item in enumerate(spec["tools"]):
        require(isinstance(item, dict), f"capture spec tools[{index}]: expected object")
        require(
            set(item) in (
                {"name", "path", "version_args"},
                {"name", "path", "version_args", "version_exit"},
            ),
            f"capture spec tools[{index}]: invalid fields",
        )
        name = validate_name(item["name"], f"capture spec tools[{index}].name")
        require(name not in names, f"capture spec: duplicate tool name {name}")
        raw_path = item["path"]
        require(
            isinstance(raw_path, str) and Path(raw_path).is_absolute(),
            f"capture spec tool {name}: expected absolute path",
        )
        declared = Path(raw_path)
        require(
            Path(os.path.normpath(raw_path)) == declared,
            f"capture spec tool {name}: path is not lexically canonical",
        )
        declared_reference = physical_to_reference.get(declared)
        require(
            declared_reference is not None,
            f"capture spec tool {name}: declared entry is not manifested",
        )
        declared_entry = by_reference[declared_reference]
        resolved_reference = (
            symlink_chains[declared_reference][-1]
            if declared_entry["type"] == "symlink"
            else declared_reference
        )
        entry = by_reference[resolved_reference]
        require(
            entry["type"] == "regular",
            f"capture spec tool {name}: target is not a manifested regular file",
        )
        matched_root: Path | None = None
        for root_name, root in roots:
            if entry["root"] == root_name:
                matched_root = root
                break
        require(matched_root is not None, f"capture spec tool {name}: outside declared roots")
        resolved_path = matched_root / entry["path"]
        try:
            actual_resolved = declared.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise CaptureError(
                f"capture spec tool {name}: cannot resolve {declared}: {exc}"
            ) from exc
        require(
            actual_resolved == resolved_path,
            f"capture spec tool {name}: manifest resolution differs from filesystem",
        )
        require(entry["mode"] & 0o111 != 0, f"capture spec tool {name}: target is not executable")
        arguments = item["version_args"]
        require(
            isinstance(arguments, list)
            and all(isinstance(argument, str) and "\x00" not in argument for argument in arguments),
            f"capture spec tool {name}: invalid version_args",
        )
        expected_exit = item.get("version_exit", 0)
        require(
            isinstance(expected_exit, int) and 0 <= expected_exit <= 255,
            f"capture spec tool {name}: invalid version_exit",
        )
        output.append(
            {
                "declared_entry": declared_reference,
                "declared_path": str(declared),
                "name": name,
                "resolved_entry": resolved_reference,
                "sha256": entry["sha256"],
                "version_args": arguments,
                "version_exit": expected_exit,
                "version_output": tool_version(declared, arguments, expected_exit),
            }
        )
        names.add(name)
    require(
        REQUIRED_TOOL_ROLES <= names <= ALL_TOOL_ROLES,
        "capture spec tools: roles must contain exactly the required roles "
        f"{sorted(REQUIRED_TOOL_ROLES)} plus optional {sorted(OPTIONAL_TOOL_ROLES)}",
    )
    return sorted(output, key=lambda item: item["name"])


def entry_identity(entry: Mapping[str, Any]) -> dict[str, Any]:
    identity = {
        "entry": entry_reference(entry),
        "mode": entry["mode"],
        "type": entry["type"],
    }
    if entry["type"] == "regular":
        identity.update({"sha256": entry["sha256"], "size": entry["size"]})
    elif entry["type"] == "symlink":
        identity["target"] = entry["target"]
    return identity


def capture_link_inputs(
    spec: Mapping[str, Any],
    entries: Sequence[Mapping[str, Any]],
    symlink_chains: Mapping[str, Sequence[str]],
) -> list[dict[str, Any]]:
    # @ref LLP 0143#hermetic-integration-build — linking uses reviewed entries only.
    by_reference = {entry_reference(entry): entry for entry in entries}
    output: list[dict[str, Any]] = []
    for index, declared_reference in enumerate(spec["native_link_inputs"]):
        entry = by_reference.get(declared_reference)
        require(
            entry is not None,
            f"capture spec native_link_inputs[{index}]: entry is not manifested",
        )
        require(
            entry["type"] in {"regular", "symlink"},
            f"capture spec native_link_inputs[{index}]: expected regular file or symlink",
        )
        resolved_reference = (
            symlink_chains[declared_reference][-1]
            if entry["type"] == "symlink"
            else declared_reference
        )
        resolved = by_reference[resolved_reference]
        require(
            resolved["type"] == "regular",
            f"capture spec native_link_inputs[{index}]: does not resolve to a regular file",
        )
        chain = (
            list(symlink_chains[declared_reference])
            if entry["type"] == "symlink"
            else [declared_reference]
        )
        identities = [entry_identity(by_reference[reference]) for reference in chain]
        output.append(
            {
                "declared_entry": declared_reference,
                "identities": identities,
                "resolved_entry": resolved_reference,
            }
        )
    return output


def atomic_write(path: Path, value: bytes) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{path.name}.", dir=path.parent
        )
    except OSError as exc:
        raise CaptureError(f"could not prepare atomic write for {path}: {exc}") from exc
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as destination:
            destination.write(value)
            destination.flush()
            os.fsync(destination.fileno())
        os.replace(temporary, path)
    except OSError as exc:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise CaptureError(f"could not atomically write {path}: {exc}") from exc
    except BaseException:
        try:
            temporary.unlink()
        except OSError:
            pass
        raise


def reject_control_paths_inside_roots(
    spec_path: Path,
    output_path: Path,
    cas_root: Path,
    roots: Sequence[tuple[str, Path]],
) -> tuple[Path, Path, Path]:
    canonical_spec = canonical_path(spec_path, "capture spec", must_exist=True)
    canonical_output = canonical_path(
        output_path.absolute(), "host manifest output", must_exist=False
    )
    canonical_cas = canonical_path(cas_root.absolute(), "CAS root", must_exist=False)
    for label, path in (
        ("capture spec", canonical_spec),
        ("host manifest output", canonical_output),
        ("CAS root", canonical_cas),
    ):
        for root_name, root in roots:
            require(
                not path_is_within(path, root),
                f"{label} is inside captured root {root_name}: {path}",
            )
    return canonical_spec, canonical_output, canonical_cas


def capture(spec_path: Path, output_path: Path, cas_root: Path) -> dict[str, Any]:
    spec = parse_spec(spec_path)
    roots = admit_roots(spec)
    root_names = {name for name, _ in roots}
    for index, reference in enumerate(spec["native_link_inputs"]):
        root_name, _ = split_logical_reference(
            reference, f"capture spec native_link_inputs[{index}]"
        )
        require(
            root_name in root_names,
            f"capture spec native_link_inputs[{index}]: unknown root {root_name}",
        )
    for index, record in enumerate(spec["allowed_cross_root_symlinks"]):
        for field in ("source", "destination"):
            root_name, _ = split_logical_reference(
                record[field],
                f"capture spec allowed_cross_root_symlinks[{index}].{field}",
            )
            require(
                root_name in root_names,
                "capture spec allowed_cross_root_symlinks"
                f"[{index}].{field}: unknown root {root_name}",
            )
    spec_path, output_path, cas_root = reject_control_paths_inside_roots(
        spec_path, output_path, cas_root, roots
    )
    entries, symlink_chains = capture_entries(
        roots, spec["allowed_cross_root_symlinks"]
    )
    closure = {
        "allowed_cross_root_symlinks": spec["allowed_cross_root_symlinks"],
        "deployment_target": spec["deployment_target"],
        "entries": entries,
        "format": FORMAT_CLOSURE,
        "host_id": spec["host_id"],
        "roots": {name: str(path) for name, path in roots},
        "target_triple": spec["target_triple"],
    }
    closure_bytes = canonical_bytes(closure)
    closure_sha256 = sha256_bytes(closure_bytes)
    pointer = f"cas://native-toolchain/sha256/{closure_sha256}"
    native_link_inputs = capture_link_inputs(spec, entries, symlink_chains)
    tools = capture_tools(spec, roots, entries, symlink_chains)
    closure_path = (
        cas_root
        / "native-toolchain"
        / "sha256"
        / closure_sha256
        / "manifest.v1.json"
    )
    if closure_path.exists():
        require(
            read_bounded(closure_path, MAX_MANIFEST_BYTES, "existing closure manifest")
            == closure_bytes,
            f"CAS collision or corrupt existing closure: {closure_path}",
        )
    else:
        atomic_write(closure_path, closure_bytes)

    host_manifest = {
        "capture_program_sha256": sha256_file(Path(__file__).resolve()),
        "capture_spec_sha256": sha256_file(spec_path),
        "closure": {
            "byte_size": len(closure_bytes),
            "format": FORMAT_CLOSURE,
            "sha256": closure_sha256,
            "storage_pointer": pointer,
        },
        "deployment_target": spec["deployment_target"],
        "format": FORMAT_HOST,
        "host_id": spec["host_id"],
        "native_link_inputs": native_link_inputs,
        "roots": {name: str(path) for name, path in roots},
        "target_triple": spec["target_triple"],
        "tools": tools,
    }
    atomic_write(output_path, canonical_bytes(host_manifest))
    return host_manifest


def pointer_path(cas_root: Path, pointer: Any, expected_digest: Any) -> Path:
    prefix = "cas://native-toolchain/sha256/"
    require(
        isinstance(pointer, str) and pointer.startswith(prefix),
        "host manifest: invalid native-toolchain storage pointer",
    )
    digest = pointer[len(prefix) :]
    validate_sha256(digest, "host manifest native-toolchain pointer digest")
    validate_sha256(expected_digest, "host manifest closure.sha256")
    require(
        digest == expected_digest,
        "host manifest: storage pointer digest differs from closure SHA-256",
    )
    return cas_root / "native-toolchain" / "sha256" / digest / "manifest.v1.json"


def require_fields(value: Any, expected: set[str], label: str) -> Mapping[str, Any]:
    require(isinstance(value, dict), f"{label}: expected object")
    require(set(value) == expected, f"{label}: missing or unknown field")
    return value


def validate_cross_root_records(value: Any, label: str) -> list[dict[str, str]]:
    require(isinstance(value, list), f"{label}: expected list")
    output: list[dict[str, str]] = []
    for index, item in enumerate(value):
        item_label = f"{label}[{index}]"
        require_fields(item, {"destination", "source", "target"}, item_label)
        split_logical_reference(item["source"], f"{item_label}.source")
        split_logical_reference(item["destination"], f"{item_label}.destination")
        validate_symlink_target(item["target"], f"{item_label}.target")
        output.append(dict(item))
    require(
        output
        == sorted(
            output,
            key=lambda item: (item["source"], item["target"], item["destination"]),
        )
        and len({item["source"] for item in output}) == len(output),
        f"{label}: must be source-sorted with unique sources",
    )
    return output


def validate_closure_manifest(
    value: Any,
    *,
    require_physical_roots: bool = True,
) -> tuple[dict[str, Mapping[str, Any]], dict[str, list[str]]]:
    closure = require_fields(
        value,
        {
            "allowed_cross_root_symlinks",
            "deployment_target",
            "entries",
            "format",
            "host_id",
            "roots",
            "target_triple",
        },
        "closure manifest",
    )
    require(
        closure["format"] == FORMAT_CLOSURE,
        f"closure manifest: expected format {FORMAT_CLOSURE}",
    )
    validate_name(closure["host_id"], "closure manifest host_id")
    validate_name(closure["target_triple"], "closure manifest target_triple")
    require(
        isinstance(closure["deployment_target"], str)
        and closure["deployment_target"],
        "closure manifest deployment_target: expected nonempty string",
    )
    roots = closure["roots"]
    require(isinstance(roots, dict) and roots, "closure manifest roots: expected object")
    validated_roots: dict[str, Path] = {}
    for name, raw_path in roots.items():
        validate_name(name, "closure manifest root name")
        require(
            isinstance(raw_path, str) and Path(raw_path).is_absolute(),
            f"closure manifest root {name}: expected absolute path",
        )
        path = Path(raw_path)
        require(
            Path(os.path.normpath(raw_path)) == path,
            f"closure manifest root {name}: path is not canonical",
        )
        if require_physical_roots:
            canonical = canonical_path(
                path, f"closure manifest root {name}", must_exist=True
            )
            try:
                root_metadata = path.lstat()
            except OSError as exc:
                raise CaptureError(
                    f"closure manifest root {name}: cannot stat {path}: {exc}"
                ) from exc
            require(
                not stat.S_ISLNK(root_metadata.st_mode),
                f"closure manifest root {name}: root is a symlink",
            )
        else:
            canonical = path
        validated_roots[name] = canonical
    root_items = sorted(validated_roots.items())
    for index, (name, path) in enumerate(root_items):
        for other_name, other_path in root_items[:index]:
            require(
                not path_is_within(path, other_path)
                and not path_is_within(other_path, path),
                "closure manifest roots overlap: "
                f"{name}={path} and {other_name}={other_path}",
            )

    entries = closure["entries"]
    require(isinstance(entries, list) and entries, "closure manifest entries: expected list")
    by_reference: dict[str, Mapping[str, Any]] = {}
    ordering: list[tuple[str, str]] = []
    for index, entry in enumerate(entries):
        label = f"closure manifest entries[{index}]"
        require(isinstance(entry, dict), f"{label}: expected object")
        entry_type = entry.get("type")
        common = {"mode", "path", "root", "type"}
        if entry_type == "directory":
            require_fields(entry, common, label)
        elif entry_type == "regular":
            require_fields(entry, common | {"sha256", "size"}, label)
            validate_sha256(entry["sha256"], f"{label}.sha256")
            validate_nonnegative_int(entry["size"], f"{label}.size")
        elif entry_type == "symlink":
            require_fields(entry, common | {"target"}, label)
            validate_symlink_target(entry["target"], f"{label}.target")
        else:
            raise CaptureError(f"{label}.type: invalid entry type")
        validate_mode(entry["mode"], f"{label}.mode")
        root_name = validate_name(entry["root"], f"{label}.root")
        require(root_name in roots, f"{label}.root: unknown root")
        path = validate_logical_path(entry["path"], f"{label}.path", allow_dot=True)
        reference = logical_reference(root_name, path)
        require(reference not in by_reference, f"{label}: duplicate entry {reference}")
        by_reference[reference] = entry
        ordering.append((root_name, path))
    require(ordering == sorted(ordering), "closure manifest entries: not sorted")
    for root_name in roots:
        root_entry = by_reference.get(logical_reference(root_name, "."))
        require(
            root_entry is not None,
            f"closure manifest entries: missing root entry {root_name}:.",
        )
        require(
            root_entry["type"] in {"directory", "regular"},
            f"closure manifest entries: invalid root entry type {root_name}:.",
        )
    for reference, entry in by_reference.items():
        if entry["path"] == ".":
            continue
        parent_path = Path(entry["path"]).parent.as_posix()
        parent_path = "." if parent_path == "." else parent_path
        parent = by_reference.get(logical_reference(entry["root"], parent_path))
        require(
            parent is not None and parent["type"] == "directory",
            f"closure manifest entry {reference}: parent directory is not manifested",
        )
    allowed_cross_root = validate_cross_root_records(
        closure["allowed_cross_root_symlinks"],
        "closure manifest allowed_cross_root_symlinks",
    )
    physical_to_logical = {
        validated_roots[entry["root"]] / entry["path"]: reference
        for reference, entry in by_reference.items()
    }
    symlink_chains, discovered_cross_root = validate_symlinks(
        list(by_reference.values()),
        root_items,
        physical_to_logical,
    )
    require(
        discovered_cross_root == allowed_cross_root,
        "closure manifest allowed_cross_root_symlinks differs from entries",
    )
    return by_reference, symlink_chains


def validate_identity(
    value: Any,
    label: str,
    closure_entries: Mapping[str, Mapping[str, Any]],
) -> str:
    require(isinstance(value, dict), f"{label}: expected object")
    entry_type = value.get("type")
    common = {"entry", "mode", "type"}
    if entry_type == "regular":
        require_fields(value, common | {"sha256", "size"}, label)
    elif entry_type == "symlink":
        require_fields(value, common | {"target"}, label)
    else:
        raise CaptureError(f"{label}.type: expected regular or symlink")
    reference = value["entry"]
    split_logical_reference(reference, f"{label}.entry")
    closure_entry = closure_entries.get(reference)
    require(closure_entry is not None, f"{label}.entry: not in closure")
    require(
        value == entry_identity(closure_entry),
        f"{label}: identity differs from closure entry",
    )
    return reference


def validate_host_manifest(
    value: Any,
    closure: Mapping[str, Any],
    closure_entries: Mapping[str, Mapping[str, Any]],
    symlink_chains: Mapping[str, Sequence[str]],
) -> None:
    host = require_fields(
        value,
        {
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
        "host manifest",
    )
    require(host["format"] == FORMAT_HOST, f"host manifest: expected format {FORMAT_HOST}")
    validate_sha256(host["capture_program_sha256"], "host manifest capture_program_sha256")
    validate_sha256(host["capture_spec_sha256"], "host manifest capture_spec_sha256")
    validate_name(host["host_id"], "host manifest host_id")
    validate_name(host["target_triple"], "host manifest target_triple")
    require(
        isinstance(host["deployment_target"], str) and host["deployment_target"],
        "host manifest deployment_target: expected nonempty string",
    )
    require(
        host["host_id"] == closure["host_id"]
        and host["target_triple"] == closure["target_triple"]
        and host["deployment_target"] == closure["deployment_target"],
        "host manifest identity differs from closure manifest",
    )
    require(host["roots"] == closure["roots"], "host manifest roots differ from closure")

    link_inputs = host["native_link_inputs"]
    require(
        isinstance(link_inputs, list) and link_inputs,
        "host manifest native_link_inputs: expected nonempty list",
    )
    declared_order: list[str] = []
    for index, record in enumerate(link_inputs):
        label = f"host manifest native_link_inputs[{index}]"
        require_fields(record, {"declared_entry", "identities", "resolved_entry"}, label)
        declared = record["declared_entry"]
        resolved = record["resolved_entry"]
        split_logical_reference(declared, f"{label}.declared_entry")
        split_logical_reference(resolved, f"{label}.resolved_entry")
        identities = record["identities"]
        require(isinstance(identities, list) and identities, f"{label}.identities: required")
        identity_references = [
            validate_identity(identity, f"{label}.identities[{identity_index}]", closure_entries)
            for identity_index, identity in enumerate(identities)
        ]
        require(
            identity_references[0] == declared and identity_references[-1] == resolved,
            f"{label}: identity chain endpoints differ",
        )
        expected_chain = (
            list(symlink_chains[declared])
            if closure_entries[declared]["type"] == "symlink"
            else [declared]
        )
        require(
            identity_references == expected_chain,
            f"{label}: identity chain differs from closure symlink resolution",
        )
        require(
            closure_entries[resolved]["type"] == "regular",
            f"{label}.resolved_entry: expected regular file",
        )
        declared_order.append(declared)
    require(
        declared_order == sorted(set(declared_order)),
        "host manifest native_link_inputs: must be declared-entry sorted and unique",
    )

    tools = host["tools"]
    require(isinstance(tools, list), "host manifest tools: expected list")
    names: list[str] = []
    for index, tool in enumerate(tools):
        label = f"host manifest tools[{index}]"
        require_fields(
            tool,
            {
                "declared_entry",
                "declared_path",
                "name",
                "resolved_entry",
                "sha256",
                "version_args",
                "version_exit",
                "version_output",
            },
            label,
        )
        name = validate_name(tool["name"], f"{label}.name")
        require(name in ALL_TOOL_ROLES, f"{label}.name: unknown tool role")
        split_logical_reference(tool["declared_entry"], f"{label}.declared_entry")
        split_logical_reference(tool["resolved_entry"], f"{label}.resolved_entry")
        require(
            tool["declared_entry"] in closure_entries,
            f"{label}.declared_entry: not in closure",
        )
        resolved_entry = closure_entries.get(tool["resolved_entry"])
        require(
            resolved_entry is not None and resolved_entry["type"] == "regular",
            f"{label}.resolved_entry: not a regular closure entry",
        )
        validate_sha256(tool["sha256"], f"{label}.sha256")
        require(
            tool["sha256"] == resolved_entry["sha256"],
            f"{label}.sha256: differs from closure entry",
        )
        declared_root, declared_relative = split_logical_reference(
            tool["declared_entry"], f"{label}.declared_entry"
        )
        require(
            isinstance(tool["declared_path"], str)
            and Path(tool["declared_path"]).is_absolute()
            and Path(os.path.normpath(tool["declared_path"])) == Path(tool["declared_path"]),
            f"{label}.declared_path: expected canonical absolute path",
        )
        require(
            Path(tool["declared_path"])
            == Path(closure["roots"][declared_root]) / declared_relative,
            f"{label}.declared_path: differs from declared closure entry",
        )
        expected_resolved = (
            symlink_chains[tool["declared_entry"]][-1]
            if closure_entries[tool["declared_entry"]]["type"] == "symlink"
            else tool["declared_entry"]
        )
        require(
            tool["resolved_entry"] == expected_resolved,
            f"{label}.resolved_entry: differs from closure symlink resolution",
        )
        require(
            isinstance(tool["version_args"], list)
            and all(
                isinstance(argument, str) and "\x00" not in argument
                for argument in tool["version_args"]
            ),
            f"{label}.version_args: invalid",
        )
        require(
            isinstance(tool["version_exit"], int)
            and not isinstance(tool["version_exit"], bool)
            and 0 <= tool["version_exit"] <= 255,
            f"{label}.version_exit: invalid",
        )
        require(
            isinstance(tool["version_output"], str),
            f"{label}.version_output: expected string",
        )
        names.append(name)
    require(
        names == sorted(set(names))
        and REQUIRED_TOOL_ROLES <= set(names) <= ALL_TOOL_ROLES,
        "host manifest tools: invalid required/optional role set or ordering",
    )


def validate_capture_artifacts(
    spec_path: Path,
    host_path: Path,
    cas_root: Path,
    *,
    expected_capture_program_sha256: str | None = None,
    require_physical_roots: bool,
) -> tuple[dict[str, Any], bytes, dict[str, Any], bytes]:
    """Validate a host/closure pair and bind it to one exact checked-in spec.

    ``require_physical_roots=False`` is the transfer-verification mode used by
    the acquisition coordinator for a capture produced on another machine. It
    still validates the complete manifest topology and every symlink chain;
    only byte-for-byte recapture of the remote absolute roots remains a task
    for that remote host.
    """

    # @ref LLP 0143#hermetic-integration-build — producer and coordinator
    # share one topology/spec verifier, so transfer cannot weaken closure
    # admission.
    spec = parse_spec(spec_path)
    roots = declared_roots(spec, require_physical_roots=require_physical_roots)
    spec_path, host_path, cas_root = reject_control_paths_inside_roots(
        spec_path, host_path, cas_root, roots
    )
    expected_host = read_bounded(host_path, MAX_MANIFEST_BYTES, "host manifest")
    host = read_json(host_path, MAX_MANIFEST_BYTES, "host manifest")
    require(
        canonical_bytes(host) == expected_host,
        "host manifest: noncanonical JSON",
    )
    require(isinstance(host, dict), "host manifest: expected object")
    require(
        set(host)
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
        "host manifest: missing or unknown field",
    )
    closure_record = require_fields(
        host["closure"],
        {"byte_size", "format", "sha256", "storage_pointer"},
        "host manifest closure",
    )
    require(
        closure_record["format"] == FORMAT_CLOSURE,
        f"host manifest closure.format: expected {FORMAT_CLOSURE}",
    )
    validate_nonnegative_int(closure_record["byte_size"], "host manifest closure.byte_size")
    closure_path = pointer_path(
        cas_root, closure_record["storage_pointer"], closure_record["sha256"]
    )
    closure_bytes = read_bounded(closure_path, MAX_MANIFEST_BYTES, "closure manifest")
    require(
        sha256_bytes(closure_bytes) == closure_record["sha256"],
        "closure manifest: SHA-256 mismatch",
    )
    require(
        len(closure_bytes) == closure_record["byte_size"],
        "closure manifest: size mismatch",
    )
    closure = read_json(closure_path, MAX_MANIFEST_BYTES, "closure manifest")
    require(
        canonical_bytes(closure) == closure_bytes,
        "closure manifest: noncanonical JSON",
    )
    closure_entries, symlink_chains = validate_closure_manifest(
        closure, require_physical_roots=require_physical_roots
    )
    validate_host_manifest(host, closure, closure_entries, symlink_chains)
    expected_roots = {name: str(path) for name, path in roots}
    require(
        closure["roots"] == expected_roots,
        "capture artifacts: closure roots differ from exact capture spec",
    )
    require(
        closure["host_id"] == spec["host_id"]
        and closure["target_triple"] == spec["target_triple"]
        and closure["deployment_target"] == spec["deployment_target"],
        "capture artifacts: host/target/deployment differs from exact capture spec",
    )
    require(
        closure["allowed_cross_root_symlinks"]
        == spec["allowed_cross_root_symlinks"],
        "capture artifacts: cross-root symlink authority differs from exact capture spec",
    )
    require(
        host["capture_spec_sha256"] == sha256_file(spec_path),
        "capture artifacts: capture spec SHA-256 differs",
    )
    expected_program = (
        sha256_file(Path(__file__).resolve())
        if expected_capture_program_sha256 is None
        else validate_sha256(
            expected_capture_program_sha256,
            "expected capture program SHA-256",
        )
    )
    require(
        host["capture_program_sha256"] == expected_program,
        "capture artifacts: capture program SHA-256 differs",
    )
    require(
        [record["declared_entry"] for record in host["native_link_inputs"]]
        == spec["native_link_inputs"],
        "capture artifacts: native link-input authority differs from exact capture spec",
    )
    spec_tools = {item["name"]: item for item in spec["tools"]}
    require(
        set(spec_tools) == {item["name"] for item in host["tools"]},
        "capture artifacts: tool roles differ from exact capture spec",
    )
    for tool in host["tools"]:
        expected = spec_tools[tool["name"]]
        require(
            tool["declared_path"] == expected["path"]
            and tool["version_args"] == expected["version_args"]
            and tool["version_exit"] == expected.get("version_exit", 0),
            f"capture artifacts: tool {tool['name']} differs from exact capture spec",
        )
    return host, expected_host, closure, closure_bytes


def verify(spec_path: Path, host_path: Path, cas_root: Path) -> None:
    host, expected_host, _, _ = validate_capture_artifacts(
        spec_path,
        host_path,
        cas_root,
        require_physical_roots=True,
    )
    # @ref LLP 0143#hermetic-integration-build — verification cannot widen the real CAS.
    with tempfile.TemporaryDirectory(prefix="exact-native-toolchain-verify-") as temporary:
        recaptured_path = Path(temporary) / "host.v1.json"
        recaptured_cas = Path(temporary) / "cas"
        recaptured = capture(spec_path, recaptured_path, recaptured_cas)
        require(
            canonical_bytes(recaptured) == expected_host,
            "native-toolchain closure differs from the approved host manifest",
        )


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    subcommands = root.add_subparsers(dest="command", required=True)
    for name in ("capture", "verify"):
        command = subcommands.add_parser(name)
        command.add_argument("--spec", type=Path, required=True)
        command.add_argument("--host-manifest", type=Path, required=True)
        command.add_argument("--cas-root", type=Path, required=True)
    return root


def main(arguments: Sequence[str] | None = None) -> int:
    options = parser().parse_args(arguments)
    try:
        if options.command == "capture":
            host = capture(options.spec, options.host_manifest, options.cas_root)
            print("native_toolchain_capture=PASS")
            print(f"host_id={host['host_id']}")
            print(f"closure_sha256={host['closure']['sha256']}")
        else:
            verify(options.spec, options.host_manifest, options.cas_root)
            print("native_toolchain_verify=PASS")
        return 0
    except (CaptureError, OSError) as exc:
        print("native_toolchain_capture=FAIL")
        print(f"error={exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
