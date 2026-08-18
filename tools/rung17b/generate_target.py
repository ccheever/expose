#!/usr/bin/env python3
"""Validate and generate the shared fail-closed rung-17b target contract."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Any


# @ref LLP 0157#17b-phone-call — call, data, and audio evidence must describe
# one exact provisioned phone; no service-specific fallback may fill a gap.

ROOT_KEYS = {
    "admin_wds",
    "audio",
    "audio_assets",
    "carrier",
    "evidence",
    "identity",
    "ims_wds",
    "imsa_readiness",
    "internet_wds",
    "pdc",
    "qmi_bindings",
    "schema",
    "time",
    "uim",
}

GROUP_KEYS = {
    "identity": {
        "build",
        "fingerprint",
        "model",
        "product",
        "serial",
        "slot",
        "target_id",
    },
    "uim": {"application_type", "physical_slot", "provisioning_session_type"},
    "pdc": {"selector"},
    "time": {"base", "persistence_path"},
    "qmi_bindings": {"dsd", "imsa", "imss", "nas", "voice"},
    "imsa_readiness": {
        "registration",
        "registration_technology",
        "voice_service",
        "voice_technology",
    },
    "admin_wds": {
        "apn",
        "binding",
        "call_type",
        "extended_technology",
        "family",
        "mux",
    },
    "ims_wds": {
        "apn_tlv_policy",
        "binding",
        "call_type",
        "expected_apn",
        "family",
        "interface",
        "mux",
        "profile_3gpp",
        "profile_3gpp2",
        "qos_binding",
        "route",
    },
    "internet_wds": {
        "apn",
        "binding",
        "family",
        "interface",
        "mux",
        "profile",
    },
    "carrier": {"label", "plmn"},
    "audio": {"mode", "rx_aif", "rx_session", "tx_aif", "tx_session", "vsid"},
    "audio_assets": {"acdb", "qwsp"},
    "evidence": {
        "audio_mode",
        "carrier_wds",
        "identity",
        "imsa",
        "pdc",
        "subscription_map",
        "time_boots",
    },
}

EVIDENCE_KEYS = {"path", "sha256"}
ASSET_KEYS = {"name", "sha256", "size"}
TIME_BOOT_KEYS = {"path", "sha256"}
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
TARGET_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")
SIMPLE_LABEL = re.compile(r"[A-Za-z0-9_.:+-]{1,127}\Z")
FINGERPRINT = re.compile(r"[A-Za-z0-9_.:/+-]{1,255}\Z")
ASSET_BASENAME = re.compile(r"[A-Za-z0-9_.+-]{1,127}\Z")
INTERFACE = re.compile(r"[A-Za-z0-9_.-]{1,15}\Z")
PLMN = re.compile(r"[0-9]{5,6}\Z")
APN = re.compile(r"[A-Za-z0-9.-]{1,100}\Z")
BOOT_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z\Z")
MAX_STRUCTURED_BYTES = 1024 * 1024

AUDIO_TUPLES = {
    "MMode1": (106, 108, 0x11C05000),
    "MMode2": (107, 109, 0x11DC5000),
}


class TargetError(ValueError):
    pass


@dataclass(frozen=True)
class FileSnapshot:
    data: bytes
    identity: tuple[int, int]
    path: str


def reject_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise TargetError("duplicate JSON key")
        result[key] = value
    return result


def canonical_bytes(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True) + "\n").encode("ascii")


def reject_float(value: str) -> Any:
    raise TargetError("floats are forbidden")


def reject_constant(value: str) -> Any:
    raise TargetError(f"non-finite numbers are forbidden: {value}")


def parse_strict_json(raw: bytes, pointer: str,
                      require_canonical: bool) -> Any:
    try:
        text = raw.decode("utf-8", errors="strict")
        value = json.loads(text, object_pairs_hook=reject_duplicate_pairs,
                           parse_float=reject_float,
                           parse_constant=reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError) as error:
        raise TargetError(f"{pointer} is not strict JSON: {error}") from error
    if require_canonical and raw != canonical_bytes(value):
        raise TargetError(f"{pointer} is not canonical JSON")
    return value


def read_repo_file(repo_root: Path, path_text: str,
                   pointer: str) -> FileSnapshot:
    relative = Path(path_text)
    if (relative.is_absolute() or not relative.parts or
            any(part in ("", ".", "..") for part in relative.parts) or
            relative.as_posix() != path_text):
        raise TargetError(f"{pointer} must be a normalized repository path")

    directory_fd = -1
    file_fd = -1
    try:
        directory_fd = os.open(repo_root, os.O_RDONLY | os.O_DIRECTORY |
                               os.O_CLOEXEC | os.O_NOFOLLOW)
        for component in relative.parts[:-1]:
            next_fd = os.open(component, os.O_RDONLY | os.O_DIRECTORY |
                              os.O_CLOEXEC | os.O_NOFOLLOW,
                              dir_fd=directory_fd)
            os.close(directory_fd)
            directory_fd = next_fd
        file_fd = os.open(relative.parts[-1], os.O_RDONLY | os.O_CLOEXEC |
                          os.O_NOFOLLOW, dir_fd=directory_fd)
        status = os.fstat(file_fd)
        if not stat.S_ISREG(status.st_mode):
            raise TargetError(f"{pointer} is not a regular file")
        if status.st_size < 0 or status.st_size > MAX_STRUCTURED_BYTES:
            raise TargetError(f"{pointer} exceeds the structured-file limit")
        chunks: list[bytes] = []
        remaining = status.st_size
        while remaining:
            chunk = os.read(file_fd, min(remaining, 65536))
            if not chunk:
                raise TargetError(f"{pointer} changed while being read")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(file_fd, 1):
            raise TargetError(f"{pointer} changed while being read")
        final_status = os.fstat(file_fd)
        if ((status.st_dev, status.st_ino, status.st_size) !=
                (final_status.st_dev, final_status.st_ino,
                 final_status.st_size)):
            raise TargetError(f"{pointer} changed while being read")
        return FileSnapshot(b"".join(chunks),
                            (status.st_dev, status.st_ino), path_text)
    except OSError as error:
        raise TargetError(f"{pointer} cannot be opened without symlinks: "
                          f"{error.strerror}") from error
    finally:
        if file_fd >= 0:
            os.close(file_fd)
        if directory_fd >= 0:
            os.close(directory_fd)


def require_object(value: Any, pointer: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TargetError(f"{pointer} must be an object")
    return value


def require_exact_keys(value: dict[str, Any], keys: set[str], pointer: str) -> None:
    missing = sorted(keys - value.keys())
    unknown = sorted(value.keys() - keys)
    if missing:
        raise TargetError(f"{pointer} missing keys: {', '.join(missing)}")
    if unknown:
        raise TargetError(f"{pointer} unknown keys: {', '.join(unknown)}")


def integer(value: Any, pointer: str, minimum: int, maximum: int,
            nullable: bool = True) -> int | None:
    if value is None and nullable:
        return None
    if type(value) is not int or not minimum <= value <= maximum:
        raise TargetError(f"{pointer} must be an integer in {minimum}..{maximum}")
    return value


def string(value: Any, pointer: str, pattern: re.Pattern[str] | None = None,
           nullable: bool = True) -> str | None:
    if value is None and nullable:
        return None
    if not isinstance(value, str) or isinstance(value, bool) or not value:
        raise TargetError(f"{pointer} must be a nonempty string")
    if pattern is not None and pattern.fullmatch(value) is None:
        raise TargetError(f"{pointer} has invalid syntax")
    return value


def validate_evidence_ref(value: Any, pointer: str, repo_root: Path,
                          require_ready: bool) -> FileSnapshot | None:
    obj = require_object(value, pointer)
    require_exact_keys(obj, EVIDENCE_KEYS, pointer)
    path_text = string(obj["path"], f"{pointer}/path", nullable=True)
    digest = string(obj["sha256"], f"{pointer}/sha256", HEX64, nullable=True)
    if (path_text is None) != (digest is None):
        raise TargetError(f"{pointer} path and sha256 must be set together")
    if path_text is None:
        if require_ready:
            raise TargetError(f"{pointer}/path is unresolved")
        return None
    snapshot = read_repo_file(repo_root, path_text, f"{pointer}/path")
    actual = hashlib.sha256(snapshot.data).hexdigest()
    if actual != digest:
        raise TargetError(f"{pointer}/sha256 mismatch: {actual}")
    return snapshot


def target_identity(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "build": manifest["identity"]["build"],
        "serial": manifest["identity"]["serial"],
        "slot": manifest["identity"]["slot"],
    }


def expected_attestation(manifest: dict[str, Any], key: str) -> dict[str, Any]:
    observations = {
        "identity": manifest["identity"],
        "subscription_map": {
            "audio": manifest["audio"],
            "pdc_selector": manifest["pdc"]["selector"],
            "qmi_bindings": manifest["qmi_bindings"],
            "uim": manifest["uim"],
        },
        "pdc": {
            "active_config_present": True,
            "config_info_success": True,
            "pending_config_present": False,
            "selector": manifest["pdc"]["selector"],
        },
        "carrier_wds": {
            "admin_wds": manifest["admin_wds"],
            "carrier": manifest["carrier"],
            "ims_wds": manifest["ims_wds"],
            "internet_wds": manifest["internet_wds"],
        },
        "imsa": manifest["imsa_readiness"],
        "audio_mode": {
            "audio": manifest["audio"],
            "audio_assets": manifest["audio_assets"],
        },
    }
    return {
        "kind": f"rung17b_{key}",
        "observation": observations[key],
        "schema": 1,
        "target": target_identity(manifest),
    }


def validate_structured_attestation(manifest: dict[str, Any], key: str,
                                    repo_root: Path,
                                    require_ready: bool) -> None:
    pointer = f"/evidence/{key}"
    snapshot = validate_evidence_ref(manifest["evidence"][key], pointer,
                                     repo_root, require_ready)
    if snapshot is None:
        return
    observed = parse_strict_json(snapshot.data, pointer,
                                 require_canonical=True)
    expected = expected_attestation(manifest, key)
    if observed != expected:
        raise TargetError(f"{pointer} does not attest the manifest fields")


def first_null(value: Any, pointer: str = "") -> str | None:
    if value is None:
        return pointer or "/"
    if isinstance(value, dict):
        for key in sorted(value):
            found = first_null(value[key], f"{pointer}/{key}")
            if found is not None:
                return found
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found = first_null(item, f"{pointer}/{index}")
            if found is not None:
                return found
    return None


def validate_time_boots(manifest: dict[str, Any], repo_root: Path,
                        require_ready: bool) -> None:
    boots = manifest["evidence"]["time_boots"]
    if not isinstance(boots, list):
        raise TargetError("/evidence/time_boots must be an array")
    if require_ready and len(boots) < 2:
        raise TargetError("/evidence/time_boots requires two independent boots")
    paths: set[str] = set()
    file_identities: set[tuple[int, int]] = set()
    source_identities: set[tuple[int, int]] = set()
    observations: list[dict[str, Any]] = []
    for index, boot in enumerate(boots):
        pointer = f"/evidence/time_boots/{index}"
        obj = require_object(boot, pointer)
        require_exact_keys(obj, TIME_BOOT_KEYS, pointer)
        snapshot = validate_evidence_ref(obj, pointer, repo_root,
                                         require_ready)
        if snapshot is None:
            continue
        if obj["path"] in paths:
            raise TargetError("time boot evidence paths must be distinct")
        paths.add(obj["path"])
        if snapshot.identity in file_identities:
            raise TargetError("time boot evidence files must be distinct inodes")
        file_identities.add(snapshot.identity)
        attestation = require_object(
            parse_strict_json(snapshot.data, pointer, require_canonical=True),
            pointer)
        require_exact_keys(attestation,
                           {"kind", "observation", "schema", "target"},
                           pointer)
        integer(attestation["schema"], f"{pointer}/schema", 1, 1,
                nullable=False)
        if attestation["kind"] != "rung17b_time_boot":
            raise TargetError(f"{pointer}/kind is not rung17b_time_boot")
        if attestation["target"] != target_identity(manifest):
            raise TargetError(f"{pointer}/target identity mismatch")
        observation = require_object(attestation["observation"],
                                     f"{pointer}/observation")
        require_exact_keys(observation,
                           {"base", "boot_id", "first_genoff", "last_genoff",
                            "source_trace"}, f"{pointer}/observation")
        integer(observation["base"], f"{pointer}/observation/base", 2, 2,
                nullable=False)
        integer(observation["first_genoff"],
                f"{pointer}/observation/first_genoff", 1,
                0xFFFFFFFFFFFFFFFF, nullable=False)
        integer(observation["last_genoff"],
                f"{pointer}/observation/last_genoff", 1,
                0xFFFFFFFFFFFFFFFF, nullable=False)
        # @ref LLP 0157#17b-phone-call — this is descriptive host capture
        # time. Distinct sealed proof nonces/inodes establish boot epochs.
        string(observation["boot_id"],
               f"{pointer}/observation/boot_id", BOOT_ID,
               nullable=False)
        source = validate_evidence_ref(
            observation["source_trace"],
            f"{pointer}/observation/source_trace", repo_root, True)
        assert source is not None
        if source.identity in source_identities:
            raise TargetError("time boot source traces must be distinct inodes")
        source_identities.add(source.identity)
        observations.append(observation)
    if require_ready:
        for observation in observations:
            if observation["base"] != manifest["time"]["base"]:
                raise TargetError("time boot base mismatch")
        for previous, current in zip(observations, observations[1:]):
            if previous["last_genoff"] != current["first_genoff"]:
                raise TargetError(
                    "time boot observations do not prove persisted continuity")


def validate_manifest(manifest: Any, repo_root: Path,
                      require_ready: bool) -> dict[str, Any]:
    root = require_object(manifest, "/")
    require_exact_keys(root, ROOT_KEYS, "/")
    integer(root["schema"], "/schema", 1, 1, nullable=False)
    for group, keys in GROUP_KEYS.items():
        require_exact_keys(require_object(root[group], f"/{group}"), keys,
                           f"/{group}")

    identity = root["identity"]
    string(identity["target_id"], "/identity/target_id", TARGET_ID,
           nullable=False)
    for key in ("product", "model", "serial", "build"):
        string(identity[key], f"/identity/{key}", SIMPLE_LABEL, nullable=False)
    string(identity["slot"], "/identity/slot", re.compile(r"_[ab]\Z"),
           nullable=False)
    string(identity["fingerprint"], "/identity/fingerprint", FINGERPRINT,
           nullable=False)

    uim = root["uim"]
    integer(uim["physical_slot"], "/uim/physical_slot", 1, 3)
    integer(uim["provisioning_session_type"],
            "/uim/provisioning_session_type", 0, 255)
    integer(uim["application_type"], "/uim/application_type", 0, 255)
    integer(root["pdc"]["selector"], "/pdc/selector", 0, 2)
    integer(root["time"]["base"], "/time/base", 2, 2, nullable=False)
    string(root["time"]["persistence_path"], "/time/persistence_path",
           re.compile(r"/mnt/vendor/persist/time/ats_2\Z"), nullable=False)

    for key, value in root["qmi_bindings"].items():
        integer(value, f"/qmi_bindings/{key}", 0, 2)
    for key, value in root["imsa_readiness"].items():
        integer(value, f"/imsa_readiness/{key}", 0, 0xFF)

    admin = root["admin_wds"]
    string(admin["apn"], "/admin_wds/apn", APN)
    integer(admin["binding"], "/admin_wds/binding", 0, 0xFFFFFFFF)
    integer(admin["call_type"], "/admin_wds/call_type", 0, 0xFF)
    integer(admin["extended_technology"],
            "/admin_wds/extended_technology", 0, 0xFFFF)
    integer(admin["family"], "/admin_wds/family", 4, 6)
    if admin["family"] not in (None, 4, 6):
        raise TargetError("/admin_wds/family must be 4 or 6")
    integer(admin["mux"], "/admin_wds/mux", 0, 0xFF)

    ims = root["ims_wds"]
    string(ims["apn_tlv_policy"], "/ims_wds/apn_tlv_policy",
           re.compile(r"(present|absent)\Z"))
    string(ims["expected_apn"], "/ims_wds/expected_apn", APN)
    string(ims["interface"], "/ims_wds/interface", INTERFACE)
    integer(ims["binding"], "/ims_wds/binding", 0, 0xFFFFFFFF)
    integer(ims["qos_binding"], "/ims_wds/qos_binding", 0, 0xFFFFFFFF)
    integer(ims["call_type"], "/ims_wds/call_type", 0, 0xFF)
    integer(ims["family"], "/ims_wds/family", 4, 6)
    if ims["family"] not in (None, 4, 6):
        raise TargetError("/ims_wds/family must be 4 or 6")
    integer(ims["mux"], "/ims_wds/mux", 0, 0xFF)
    integer(ims["profile_3gpp"], "/ims_wds/profile_3gpp", 0, 0xFF)
    integer(ims["profile_3gpp2"], "/ims_wds/profile_3gpp2", 0, 0xFF)
    integer(ims["route"], "/ims_wds/route", 0, 0xFFFFFFFF)

    internet = root["internet_wds"]
    string(internet["apn"], "/internet_wds/apn", APN)
    string(internet["interface"], "/internet_wds/interface", INTERFACE)
    integer(internet["binding"], "/internet_wds/binding", 0, 0xFFFFFFFF)
    integer(internet["family"], "/internet_wds/family", 4, 6)
    if internet["family"] not in (None, 4, 6):
        raise TargetError("/internet_wds/family must be 4 or 6")
    integer(internet["mux"], "/internet_wds/mux", 0, 0xFF)
    integer(internet["profile"], "/internet_wds/profile", 0, 0xFF)

    carrier = root["carrier"]
    string(carrier["plmn"], "/carrier/plmn", PLMN)
    string(carrier["label"], "/carrier/label", SIMPLE_LABEL)

    audio = root["audio"]
    mode = string(audio["mode"], "/audio/mode",
                  re.compile(r"MMode[12]\Z"))
    rx_session = integer(audio["rx_session"], "/audio/rx_session", 0, 0xFFFF)
    tx_session = integer(audio["tx_session"], "/audio/tx_session", 0, 0xFFFF)
    vsid = integer(audio["vsid"], "/audio/vsid", 0, 0xFFFFFFFF)
    string(audio["rx_aif"], "/audio/rx_aif", SIMPLE_LABEL,
           nullable=not require_ready)
    string(audio["tx_aif"], "/audio/tx_aif", SIMPLE_LABEL,
           nullable=not require_ready)
    tuple_values = (mode, rx_session, tx_session, vsid)
    if any(value is None for value in tuple_values):
        if any(value is not None for value in tuple_values):
            raise TargetError("audio mode/session/VSID tuple must be all set or all null")
    elif AUDIO_TUPLES[mode] != (rx_session, tx_session, vsid):
        raise TargetError("audio mode/session/VSID tuple is not admitted")

    for asset_name in ("acdb", "qwsp"):
        pointer = f"/audio_assets/{asset_name}"
        asset = require_object(root["audio_assets"][asset_name], pointer)
        require_exact_keys(asset, ASSET_KEYS, pointer)
        string(asset["name"], f"{pointer}/name", ASSET_BASENAME,
               nullable=not require_ready)
        integer(asset["size"], f"{pointer}/size", 1, 0xFFFFFFFF,
                nullable=not require_ready)
        string(asset["sha256"], f"{pointer}/sha256", HEX64,
               nullable=not require_ready)

    evidence = root["evidence"]
    for key in sorted(GROUP_KEYS["evidence"] - {"time_boots"}):
        validate_structured_attestation(root, key, repo_root, require_ready)
    validate_time_boots(root, repo_root, require_ready)

    if require_ready:
        unresolved = first_null(root)
        if unresolved is not None:
            raise TargetError(f"call-ready target has unresolved value: {unresolved}")
    return root


def c_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=True)


def header_bytes(manifest: dict[str, Any], digest: str) -> bytes:
    identity = manifest["identity"]
    audio = manifest["audio"]
    assets = manifest["audio_assets"]
    canonical = canonical_bytes(manifest).decode("ascii")
    lines = [
        "#ifndef EXPOSE_RUNG17B_TARGET_GENERATED_H",
        "#define EXPOSE_RUNG17B_TARGET_GENERATED_H",
        "",
        "#include <stdint.h>",
        "",
        "#define EXPOSE_RUNG17B_TARGET_CALL_READY 1",
        "#define EXPOSE_RUNG17B_TARGET_SCHEMA 1u",
        f"#define EXPOSE_RUNG17B_TARGET_ID {c_string(identity['target_id'])}",
        f"#define EXPOSE_RUNG17B_TARGET_MANIFEST_SHA256 {c_string(digest)}",
        f"#define EXPOSE_RUNG17B_TARGET_MANIFEST_CANONICAL {c_string(canonical)}",
        f"#define EXPOSE_RUNG17B_TARGET_MANIFEST_BYTES {len(canonical.encode('ascii'))}u",
        f"#define EXPOSE_RUNG17B_TARGET_SERIAL {c_string(identity['serial'])}",
        f"#define EXPOSE_RUNG17B_TARGET_PRODUCT {c_string(identity['product'])}",
        f"#define EXPOSE_RUNG17B_TARGET_MODEL {c_string(identity['model'])}",
        f"#define EXPOSE_RUNG17B_TARGET_BUILD {c_string(identity['build'])}",
        f"#define EXPOSE_RUNG17B_TARGET_SLOT {c_string(identity['slot'])}",
        f"#define EXPOSE_RUNG17B_TARGET_FINGERPRINT {c_string(identity['fingerprint'])}",
        f"#define EXPOSE_RUNG17B_UIM_PHYSICAL_SLOT {manifest['uim']['physical_slot']}u",
        f"#define EXPOSE_RUNG17B_UIM_SESSION_TYPE {manifest['uim']['provisioning_session_type']}u",
        f"#define EXPOSE_RUNG17B_UIM_APPLICATION_TYPE {manifest['uim']['application_type']}u",
        f"#define EXPOSE_RUNG17B_PDC_TARGET_SELECTOR {manifest['pdc']['selector']}",
        f"#define EXPOSE_RUNG17B_TIME_BASE {manifest['time']['base']}u",
        f"#define EXPOSE_RUNG17B_TIME_PERSISTENCE_PATH {c_string(manifest['time']['persistence_path'])}",
    ]
    for key in ("voice", "nas", "dsd", "imss", "imsa"):
        lines.append(f"#define EXPOSE_RUNG17B_QMI_{key.upper()}_BINDING "
                     f"{manifest['qmi_bindings'][key]}u")
    for key in ("registration", "registration_technology", "voice_service",
                "voice_technology"):
        lines.append(f"#define EXPOSE_RUNG17B_IMSA_{key.upper()} "
                     f"{manifest['imsa_readiness'][key]}u")
    lines.extend([
        f"#define EXPOSE_RUNG17B_CARRIER_PLMN {c_string(manifest['carrier']['plmn'])}",
        f"#define EXPOSE_RUNG17B_CARRIER_LABEL {c_string(manifest['carrier']['label'])}",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_BINDING {manifest['admin_wds']['binding']}u",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_MUX {manifest['admin_wds']['mux']}u",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_FAMILY {manifest['admin_wds']['family']}u",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_APN {c_string(manifest['admin_wds']['apn'])}",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_EXTENDED_TECHNOLOGY {manifest['admin_wds']['extended_technology']}u",
        f"#define EXPOSE_RUNG17B_ADMIN_WDS_CALL_TYPE {manifest['admin_wds']['call_type']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_BINDING {manifest['ims_wds']['binding']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_QOS_BINDING {manifest['ims_wds']['qos_binding']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_MUX {manifest['ims_wds']['mux']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_INTERFACE {c_string(manifest['ims_wds']['interface'])}",
        f"#define EXPOSE_RUNG17B_IMS_WDS_FAMILY {manifest['ims_wds']['family']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_PROFILE_3GPP {manifest['ims_wds']['profile_3gpp']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_PROFILE_3GPP2 {manifest['ims_wds']['profile_3gpp2']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_CALL_TYPE {manifest['ims_wds']['call_type']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_ROUTE {manifest['ims_wds']['route']}u",
        f"#define EXPOSE_RUNG17B_IMS_WDS_APN_TLV_POLICY {c_string(manifest['ims_wds']['apn_tlv_policy'])}",
        f"#define EXPOSE_RUNG17B_IMS_WDS_EXPECTED_APN {c_string(manifest['ims_wds']['expected_apn'])}",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_BINDING {manifest['internet_wds']['binding']}u",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_MUX {manifest['internet_wds']['mux']}u",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_INTERFACE {c_string(manifest['internet_wds']['interface'])}",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_FAMILY {manifest['internet_wds']['family']}u",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_PROFILE {manifest['internet_wds']['profile']}u",
        f"#define EXPOSE_RUNG17B_INTERNET_WDS_APN {c_string(manifest['internet_wds']['apn'])}",
    ])
    lines.extend([
        f"#define EXPOSE_RUNG17B_AUDIO_MODE {c_string(audio['mode'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_RX_SESSION {audio['rx_session']}u",
        f"#define EXPOSE_RUNG17B_AUDIO_TX_SESSION {audio['tx_session']}u",
        f"#define EXPOSE_RUNG17B_AUDIO_VSID UINT32_C(0x{audio['vsid']:08x})",
        f"#define EXPOSE_RUNG17B_AUDIO_RX_AIF {c_string(audio['rx_aif'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_TX_AIF {c_string(audio['tx_aif'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_ACDB_NAME {c_string(assets['acdb']['name'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_ACDB_SIZE {assets['acdb']['size']}LL",
        f"#define EXPOSE_RUNG17B_AUDIO_ACDB_SHA256 {c_string(assets['acdb']['sha256'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_QWSP_NAME {c_string(assets['qwsp']['name'])}",
        f"#define EXPOSE_RUNG17B_AUDIO_QWSP_SIZE {assets['qwsp']['size']}LL",
        f"#define EXPOSE_RUNG17B_AUDIO_QWSP_SHA256 {c_string(assets['qwsp']['sha256'])}",
        "",
        "#endif",
        "",
    ])
    return "\n".join(lines).encode("ascii")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--repo-root", type=Path)
    parser.add_argument("--require-call-ready", action="store_true")
    parser.add_argument("--output-header", type=Path)
    parser.add_argument("--output-json", type=Path)
    parser.add_argument("--output-sha256", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    repo_root = (args.repo_root or Path(__file__).resolve().parents[2]).resolve()
    try:
        input_absolute = Path(os.path.abspath(args.input))
        # Resolve directory aliases such as macOS /tmp -> /private/tmp while
        # deliberately leaving the final component unresolved; the no-follow
        # open below must still reject a manifest symlink.
        input_absolute = input_absolute.parent.resolve() / input_absolute.name
        try:
            input_relative = input_absolute.relative_to(repo_root)
        except ValueError as error:
            raise TargetError("/input must be inside the repository") from error
        input_snapshot = read_repo_file(repo_root, input_relative.as_posix(),
                                        "/input")
        raw = input_snapshot.data
        manifest = parse_strict_json(raw, "/input", require_canonical=True)
        validated = validate_manifest(manifest, repo_root,
                                      args.require_call_ready)
    except TargetError as error:
        raise SystemExit(f"target validation failed: {error}")
    canonical = canonical_bytes(validated)
    digest = hashlib.sha256(canonical).hexdigest()

    outputs = (args.output_header, args.output_json, args.output_sha256)
    if any(output is not None for output in outputs) and not args.require_call_ready:
        raise SystemExit("refusing outputs without --require-call-ready")
    if args.require_call_ready and args.output_header is None:
        raise SystemExit("--require-call-ready requires --output-header")
    if args.output_header is not None:
        atomic_write(args.output_header, header_bytes(validated, digest))
    if args.output_json is not None:
        atomic_write(args.output_json, canonical)
    if args.output_sha256 is not None:
        atomic_write(args.output_sha256, f"{digest}\n".encode("ascii"))
    print(f"rung17b_target status={'call-ready' if args.require_call_ready else 'draft-valid'} "
          f"id={validated['identity']['target_id']} sha256={digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
