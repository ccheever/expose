#!/usr/bin/env bash
# Produce the canonical serial-pinned boot transcript consumed by the
# stock-KMI emergency-record collector. This script never flashes or writes a
# partition; it requires an explicit attended --execute token.
# @ref LLP 0137#stock-kmi-kernel-module-contract — the post-reset reader is
# credited only when the exact reviewed image was temporarily booted and the
# same serial returned through the built-in recovery transport.
# @ref LLP 0126#first-rule-find-the-host-before-the-phone — every fastboot and
# adb operation is pinned to the literal reviewed serial.

set -euo pipefail
umask 077

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/run-stock-kmi-recovery-reader-temporary-boot.sh --execute \
    --serial DEVICE_SERIAL \
    --expected-wrapper-sha256 64_lowercase_hex \
    --recovery-image /reviewed/recovery-reader.img \
    --expected-recovery-image-sha256 64_lowercase_hex \
    --runtime-identity-sha256 64_lowercase_hex \
    --reader-helper-sha256 64_lowercase_hex \
    --authorization-capsule /reviewed/signed-capsule.yaml \
    --expected-authorization-capsule-sha256 64_lowercase_hex \
    --output-transcript /new/serial-pinned-boot.transcript

This is an attended, temporary-boot-only device action. Do not run it until
Gate A-0, the immutable qualification capsule, claims/locks, recovery plan,
physical-device check, and exact artifact review are complete. It executes
only serial-pinned `fastboot getvar product`, `fastboot getvar current-slot`,
`fastboot boot`, and bounded serial-pinned adb reads through a fresh private
loopback server; it contains no flash, erase, or set_active.
EOF
}

EXECUTE=0
SERIAL=""
EXPECTED_WRAPPER_SHA256=""
RECOVERY_IMAGE=""
EXPECTED_RECOVERY_IMAGE_SHA256=""
RUNTIME_IDENTITY_SHA256=""
READER_HELPER_SHA256=""
AUTHORIZATION_CAPSULE=""
EXPECTED_AUTHORIZATION_CAPSULE_SHA256=""
OUTPUT_TRANSCRIPT=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE=1
            shift
            ;;
        --serial)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            SERIAL="$2"
            shift 2
            ;;
        --expected-wrapper-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_WRAPPER_SHA256="$2"
            shift 2
            ;;
        --recovery-image)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            RECOVERY_IMAGE="$2"
            shift 2
            ;;
        --expected-recovery-image-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_RECOVERY_IMAGE_SHA256="$2"
            shift 2
            ;;
        --runtime-identity-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            RUNTIME_IDENTITY_SHA256="$2"
            shift 2
            ;;
        --reader-helper-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            READER_HELPER_SHA256="$2"
            shift 2
            ;;
        --authorization-capsule)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            AUTHORIZATION_CAPSULE="$2"
            shift 2
            ;;
        --expected-authorization-capsule-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_AUTHORIZATION_CAPSULE_SHA256="$2"
            shift 2
            ;;
        --output-transcript)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            OUTPUT_TRANSCRIPT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
done

if [ "$EXECUTE" -ne 1 ]; then
    echo "ERROR: attended temporary boot requires the literal --execute token" >&2
    exit 1
fi
if ! printf '%s\n' "$SERIAL" | grep -Eq '^[A-Za-z0-9._:-]+$'; then
    echo "ERROR: --serial must be a literal device serial" >&2
    exit 1
fi
for digest in \
    "$EXPECTED_WRAPPER_SHA256" \
    "$EXPECTED_RECOVERY_IMAGE_SHA256" \
    "$RUNTIME_IDENTITY_SHA256" \
    "$READER_HELPER_SHA256" \
    "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256"; do
    if ! printf '%s\n' "$digest" | grep -Eq '^[0-9a-f]{64}$'; then
        echo "ERROR: every expected digest must be canonical lowercase SHA-256" >&2
        exit 1
    fi
done
for input in "$RECOVERY_IMAGE" "$AUTHORIZATION_CAPSULE"; do
    if [ ! -f "$input" ] || [ -L "$input" ]; then
        echo "ERROR: reviewed inputs must be nonsymlink regular files" >&2
        exit 1
    fi
done
if [ -z "$OUTPUT_TRANSCRIPT" ] || [ -e "$OUTPUT_TRANSCRIPT" ]; then
    echo "ERROR: --output-transcript must name a new path" >&2
    exit 1
fi
for command in \
    adb \
    awk \
    cat \
    chmod \
    date \
    dirname \
    fastboot \
    git \
    grep \
    mktemp \
    python3 \
    rm \
    seq \
    sha256sum \
    sleep; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "ERROR: missing required command: $command" >&2
        exit 1
    fi
done
if ! python3 -c 'import yaml' >/dev/null 2>&1; then
    echo "ERROR: Python PyYAML is required for capsule authorization checks" >&2
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
WRAPPER_PATH="$REPO_ROOT/scripts/run-stock-kmi-recovery-reader-temporary-boot.sh"
EXECUTING_WRAPPER_PATH="$(
    python3 - "${BASH_SOURCE[0]}" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
CANONICAL_WRAPPER_PATH="$(
    python3 - "$WRAPPER_PATH" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
if [ "$EXECUTING_WRAPPER_PATH" != "$CANONICAL_WRAPPER_PATH" ]; then
    echo "ERROR: only the canonical reviewed temporary-boot wrapper may execute" >&2
    exit 1
fi
WRAPPER_PATH="$CANONICAL_WRAPPER_PATH"
WRAPPER_SHA256="$(sha256sum "$WRAPPER_PATH" | awk '{ print $1 }')"
if [ "$WRAPPER_SHA256" != "$EXPECTED_WRAPPER_SHA256" ]; then
    echo "ERROR: temporary-boot wrapper differs from the owner-reviewed digest" >&2
    exit 1
fi
ADB_PATH="$(
    python3 - "$(command -v adb)" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
FASTBOOT_PATH="$(
    python3 - "$(command -v fastboot)" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
ADB_SHA256="$(sha256sum "$ADB_PATH" | awk '{ print $1 }')"
FASTBOOT_SHA256="$(sha256sum "$FASTBOOT_PATH" | awk '{ print $1 }')"
COLLECTOR_PATH="$REPO_ROOT/scripts/collect-stock-kmi-emergency-record.sh"
PARSER_PATH="$REPO_ROOT/tools/stock-kmi-emergency-record/stock_kmi_emergency_record.py"
COLLECTOR_PATH="$(
    python3 - "$COLLECTOR_PATH" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
PARSER_PATH="$(
    python3 - "$PARSER_PATH" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
COLLECTOR_SHA256="$(sha256sum "$COLLECTOR_PATH" | awk '{ print $1 }')"
PARSER_SHA256="$(sha256sum "$PARSER_PATH" | awk '{ print $1 }')"
work_directory="$(mktemp -d "${TMPDIR:-/tmp}/stock-kmi-recovery-boot.XXXXXX")"
ADB_SERVER_HOST="127.0.0.1"
ADB_SERVER_PORT=""
ADB_SERVER_ENDPOINT=""
ADB_SERVER_PID=""
ADB_SERVER_ACTIVE=0
TRANSPORT_PRIVATE_HOME="$work_directory/transport-home"
TRANSPORT_PRIVATE_TMPDIR="$work_directory/transport-tmp"
mkdir -p "$TRANSPORT_PRIVATE_HOME" "$TRANSPORT_PRIVATE_TMPDIR"
chmod 0700 "$TRANSPORT_PRIVATE_HOME" "$TRANSPORT_PRIVATE_TMPDIR"

cleanup_private_adb_server() {
    local original_status=$?
    trap - EXIT INT TERM HUP
    if [ "$ADB_SERVER_ACTIVE" -eq 1 ] &&
            [ -n "$ADB_SERVER_PORT" ] &&
            [ -n "${SNAPSHOT_ADB:-}" ] &&
            [ -x "${SNAPSHOT_ADB:-}" ]; then
        # @ref LLP 0137#stock-kmi-kernel-module-contract — even the emergency
        # cleanup path addresses only this invocation's loopback server. It
        # must never contact or terminate ambient adb on tcp:5037.
        python3 - \
            "$SNAPSHOT_ADB" \
            "$ADB_SERVER_HOST" \
            "$ADB_SERVER_PORT" \
            "$ADB_SERVER_ENDPOINT" \
            "$TRANSPORT_PRIVATE_HOME" \
            "$TRANSPORT_PRIVATE_TMPDIR" <<'PY' >/dev/null 2>&1 || true
import subprocess
import sys

environment = {
    "HOME": sys.argv[5],
    "TMPDIR": sys.argv[6],
    "LANG": "C",
    "LC_ALL": "C",
    "ADB_SERVER_SOCKET": sys.argv[4],
}
try:
    subprocess.run(
        [sys.argv[1], "-H", sys.argv[2], "-P", sys.argv[3], "kill-server"],
        check=False,
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=5,
    )
except (OSError, subprocess.TimeoutExpired):
    pass
PY
    fi
    if [ "$ADB_SERVER_ACTIVE" -eq 1 ]; then
        if [ -n "$ADB_SERVER_PID" ] &&
                kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
            kill "$ADB_SERVER_PID" 2>/dev/null || true
        fi
        if [ -n "$ADB_SERVER_PID" ]; then
            wait "$ADB_SERVER_PID" 2>/dev/null || true
        fi
    fi
    rm -rf -- "$work_directory"
    exit "$original_status"
}
trap cleanup_private_adb_server EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

python3 - \
    "$RECOVERY_IMAGE" \
    "$work_directory/recovery-reader.img" \
    "$AUTHORIZATION_CAPSULE" \
    "$work_directory/authorization-capsule" \
    "$WRAPPER_PATH" \
    "$work_directory/temporary-boot-wrapper.sh" \
    "$ADB_PATH" \
    "$work_directory/adb" \
    "$FASTBOOT_PATH" \
    "$work_directory/fastboot" <<'PY'
import os
import pathlib
import stat
import sys

def snapshot(source_text: str, destination_text: str, maximum: int) -> None:
    source = pathlib.Path(source_text)
    destination = pathlib.Path(destination_text)
    fd = os.open(
        source,
        os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    output = -1
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or not (0 < before.st_size <= maximum):
            raise SystemExit(f"unbounded reviewed input: {source}")
        output = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
        copied = 0
        while copied < before.st_size:
            chunk = os.read(fd, min(65536, before.st_size - copied))
            if not chunk:
                raise SystemExit(f"reviewed input ended early: {source}")
            view = memoryview(chunk)
            while view:
                count = os.write(output, view)
                if count <= 0:
                    raise SystemExit(f"snapshot write failed: {destination}")
                view = view[count:]
            copied += len(chunk)
        if os.read(fd, 1):
            raise SystemExit(f"reviewed input grew during snapshot: {source}")
        after = os.fstat(fd)
        current = os.lstat(source)
        fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, field) != getattr(after, field) for field in fields):
            raise SystemExit(f"reviewed input changed during snapshot: {source}")
        if any(getattr(after, field) != getattr(current, field) for field in fields):
            raise SystemExit(f"reviewed input pathname changed: {source}")
        os.fsync(output)
    finally:
        os.close(fd)
        if output >= 0:
            os.close(output)

snapshot(sys.argv[1], sys.argv[2], 2 * 1024 * 1024 * 1024)
snapshot(sys.argv[3], sys.argv[4], 16 * 1024 * 1024)
snapshot(sys.argv[5], sys.argv[6], 1024 * 1024)
snapshot(sys.argv[7], sys.argv[8], 256 * 1024 * 1024)
snapshot(sys.argv[9], sys.argv[10], 256 * 1024 * 1024)
PY

SNAPSHOT_IMAGE="$work_directory/recovery-reader.img"
SNAPSHOT_CAPSULE="$work_directory/authorization-capsule"
SNAPSHOT_ADB="$work_directory/adb"
SNAPSHOT_FASTBOOT="$work_directory/fastboot"
if [ "$(sha256sum "$SNAPSHOT_IMAGE" | awk '{ print $1 }')" != \
        "$EXPECTED_RECOVERY_IMAGE_SHA256" ] ||
        [ "$(sha256sum "$SNAPSHOT_CAPSULE" | awk '{ print $1 }')" != \
            "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256" ] ||
        [ "$(sha256sum "$work_directory/temporary-boot-wrapper.sh" |
            awk '{ print $1 }')" != "$EXPECTED_WRAPPER_SHA256" ] ||
        [ "$(sha256sum "$SNAPSHOT_ADB" | awk '{ print $1 }')" != \
            "$ADB_SHA256" ] ||
        [ "$(sha256sum "$SNAPSHOT_FASTBOOT" | awk '{ print $1 }')" != \
            "$FASTBOOT_SHA256" ]; then
    echo "ERROR: snapshotted image, capsule, wrapper, or transport digest differs" >&2
    exit 1
fi
chmod 0500 "$SNAPSHOT_ADB" "$SNAPSHOT_FASTBOOT"

# @ref LLP 0137#stock-kmi-kernel-module-contract — a co-recorded capsule hash
# is not authority. Project the exact externally hash-pinned YAML bytes into
# the minimum machine-checkable temporary-boot authorization before the first
# fastboot or adb operation.
AUTHORIZED_PRODUCT="$(python3 - \
    "$SNAPSHOT_CAPSULE" \
    "$SERIAL" \
    "$EXPECTED_WRAPPER_SHA256" \
    "$EXPECTED_RECOVERY_IMAGE_SHA256" \
    "$RUNTIME_IDENTITY_SHA256" \
    "$READER_HELPER_SHA256" \
    "$ADB_PATH" \
    "$ADB_SHA256" \
    "$FASTBOOT_PATH" \
    "$FASTBOOT_SHA256" \
    "$COLLECTOR_PATH" \
    "$COLLECTOR_SHA256" \
    "$PARSER_PATH" \
    "$PARSER_SHA256" <<'PY'
import datetime
import hashlib
import os
import pathlib
import re
import stat
import sys

import yaml


class UniqueSafeLoader(yaml.SafeLoader):
    pass


def construct_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"duplicate YAML key: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


UniqueSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    construct_mapping,
)

raw = pathlib.Path(sys.argv[1]).read_bytes()
if b"\0" in raw or b"\r" in raw or not raw.endswith(b"\n"):
    raise SystemExit("authorization capsule must be LF-terminated without NUL/CR")
try:
    text = raw.decode("utf-8")
except UnicodeDecodeError as error:
    raise SystemExit("authorization capsule must be UTF-8") from error
try:
    for event in yaml.parse(text):
        if (
            isinstance(event, yaml.events.AliasEvent)
            or getattr(event, "anchor", None) is not None
        ):
            raise SystemExit("authorization capsule may not use YAML anchors or aliases")
    document = yaml.load(text, Loader=UniqueSafeLoader)
except (ValueError, yaml.YAMLError) as error:
    raise SystemExit(f"authorization capsule is invalid: {error}") from error
if not isinstance(document, dict):
    raise SystemExit("authorization capsule root must be a mapping")


def field(path):
    value = document
    for name in path.split("."):
        if not isinstance(value, dict) or name not in value:
            raise SystemExit(f"authorization capsule lacks {path}")
        value = value[name]
    return value


def require_equal(path, expected):
    observed = field(path)
    if observed != expected or type(observed) is not type(expected):
        raise SystemExit(f"authorization capsule {path} is not authorized")


def require_true(path):
    require_equal(path, True)


require_equal("packet_schema", "n-clear-stock-kmi-item-12-qualification-v1")
require_equal("template_status", "owner_authorized")
require_equal("attention_class", "attended")
require_equal("lane_id", "N-CLEAR")
require_equal("qualification.classification", "hardening_qualification")
require_equal("qualification.llp_0138_operation_class", "runtime_mutation")
require_equal("qualification.creditable_phone_run", False)
require_equal("qualification.d6_candidate", False)
require_equal("qualification.qualifies_as_d6", False)
require_true("qualification.temporary_boot_only")
require_true("qualification.one_fresh_boot_per_subrun")
require_true("qualification.sequence_locked")
require_equal("device.serial", sys.argv[2])
require_equal("serial_pinning.android_serial", sys.argv[2])
require_equal("serial_pinning.fastboot_serial", sys.argv[2])
require_true("serial_pinning.every_device_command_explicitly_pinned")
require_true("serial_pinning.command_transcript_reviewed_before_run")
require_true("governance.gate_a0_owner_signed")
require_true("governance.qualification_risk_owner_signed")
require_equal("governance.gate_a0.determination", "affirmative")
require_equal("governance.gate_a0.lawful_source", "authorized")
require_equal("governance.gate_a0.extraction_static_analysis", "authorized")
require_equal("governance.gate_a0.modified_environment_execution", "authorized")
if field("governance.gate_a0.provider_exposure") not in {
    "authorized",
    "restricted",
}:
    raise SystemExit("authorization capsule Gate A0 provider exposure is not allowed")
require_equal("governance.gate_a0.evidence_handling", "approved")
if field("governance.gate_a0.second_operator_path") not in {
    "reproducible",
    "single_operator",
}:
    raise SystemExit("authorization capsule Gate A0 second-operator path is invalid")
if field("governance.gate_a0.legacy_evidence") not in {
    "none",
    "retrospective_record",
    "quarantined_reacquired",
}:
    raise SystemExit("authorization capsule Gate A0 legacy-evidence state is invalid")
gate_a0_evidence_id = field("governance.gate_a0.evidence_id")
if (
    not isinstance(gate_a0_evidence_id, str)
    or not (1 <= len(gate_a0_evidence_id) <= 256)
    or "MUST" in gate_a0_evidence_id
    or gate_a0_evidence_id.lower() in {"pending", "none", "n/a", "na"}
):
    raise SystemExit("authorization capsule Gate A0 evidence id is incomplete")
require_true("coordination.incompatible_claims_checked")
require_true("coordination.live_process_conflicts_checked")
require_true("atomic_locks.locks_held_for_entire_session")
require_true("atomic_locks.owner_matches_claim_register")
for path in (
    "preflight.workstream_b_items_1_through_11_passed",
    "preflight.exact_repo_clean",
    "preflight.exact_arm64_kernel_and_fixture_build_passed",
    "preflight.gate_a0_passed",
    "preflight.claims_and_locks_valid",
    "preflight.stock_restore_or_reboot_path_dry_reviewed",
    "preflight.both_sinks_built_in_and_available_before_modules",
    "preflight.no_modules_preloaded_baseline_proved",
    "owner_pre_run_approval.claims_locks_and_operator_actions_reviewed",
    "owner_pre_run_approval.risk_and_recovery_envelope_reviewed",
    "owner_pre_run_approval.no_flash_boundary_reviewed",
    "writes.no_flash",
):
    require_true(path)
require_equal("owner_pre_run_approval.decision", "approved")
require_true("owner_pre_run_approval.exact_artifact_index_reviewed")
require_equal("host.adb_path", sys.argv[7])
require_equal("host.adb_sha256", sys.argv[8])
require_true("host.adb_private_server_required")
require_true("host.ambient_adb_server_forbidden")
require_true("host.transport_process_environment_explicit_minimal")
require_true("host.ambient_adb_auth_material_forbidden")
require_equal("host.recovery_transport_requires_host_adb_keys", False)
require_true("host.trusted_host_base_reviewed")
require_true("host.workspace_immutable_under_session_lock")
require_equal("host.fastboot_path", sys.argv[9])
require_equal("host.fastboot_sha256", sys.argv[10])


def require_attested_host_file(path_field, digest_field):
    path_value = field(path_field)
    digest_value = field(digest_field)
    if (
        not isinstance(path_value, str)
        or not pathlib.Path(path_value).is_absolute()
        or not isinstance(digest_value, str)
        or re.fullmatch(r"[0-9a-f]{64}", digest_value) is None
    ):
        raise SystemExit(f"authorization capsule {path_field} is noncanonical")
    path = pathlib.Path(path_value)
    descriptor = os.open(
        path,
        os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
    )
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or not (0 < before.st_size <= 16 * 1024 * 1024):
            raise SystemExit(f"authorization capsule {path_field} is not bounded")
        data = bytearray()
        while len(data) < before.st_size:
            chunk = os.read(descriptor, min(65536, before.st_size - len(data)))
            if not chunk:
                raise SystemExit(f"authorization capsule {path_field} ended early")
            data.extend(chunk)
        if os.read(descriptor, 1):
            raise SystemExit(f"authorization capsule {path_field} grew during read")
        after = os.fstat(descriptor)
        current = os.lstat(path)
        identity = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
        if any(getattr(before, name) != getattr(after, name) for name in identity):
            raise SystemExit(f"authorization capsule {path_field} changed during read")
        if any(getattr(after, name) != getattr(current, name) for name in identity):
            raise SystemExit(f"authorization capsule {path_field} pathname changed")
        if hashlib.sha256(data).hexdigest() != digest_value:
            raise SystemExit(f"authorization capsule {digest_field} differs")
    finally:
        os.close(descriptor)


require_attested_host_file(
    "host.host_identity_evidence_path",
    "host.host_identity_evidence_sha256",
)
require_attested_host_file(
    "host.trusted_host_base_manifest_path",
    "host.trusted_host_base_manifest_sha256",
)
require_attested_host_file(
    "governance.gate_a0_determination_path",
    "governance.gate_a0_determination_sha256",
)
require_equal(
    "restore.emergency_record_reader.collector_path",
    sys.argv[11],
)
require_equal(
    "restore.emergency_record_reader.collector_sha256",
    sys.argv[12],
)
require_equal(
    "restore.emergency_record_reader.parser_path",
    sys.argv[13],
)
require_equal(
    "restore.emergency_record_reader.parser_sha256",
    sys.argv[14],
)
require_equal(
    "restore.emergency_record_reader.image_sha256",
    sys.argv[4],
)
require_equal(
    "restore.emergency_record_reader.runtime_component_manifest_reviewed_sha256",
    sys.argv[5],
)
require_equal(
    "restore.emergency_record_reader.runtime_identity_sha256",
    sys.argv[5],
)
require_equal(
    "restore.emergency_record_reader.reader_helper_sha256",
    sys.argv[6],
)
require_equal(
    "restore.emergency_record_reader.temporary_boot_wrapper_sha256",
    sys.argv[3],
)
for path in (
    "restore.emergency_record_reader.built_in_transport",
    "restore.emergency_record_reader.private_adb_server_required",
    "restore.emergency_record_reader.ambient_adb_server_forbidden",
    "restore.emergency_record_reader.transport_process_environment_explicit_minimal",
    "restore.emergency_record_reader.ambient_adb_auth_material_forbidden",
    "restore.emergency_record_reader.expected_proc_modules_empty_before_and_after_collection",
    "restore.emergency_record_reader.expected_kernel_modprobe_empty_before_and_after_collection",
    "restore.emergency_record_reader.expected_kernel_modules_disabled_1_before_and_after_collection",
):
    require_true(path)

product = field("device.product")
if not isinstance(product, str) or re.fullmatch(r"[A-Za-z0-9._-]{1,64}", product) is None:
    raise SystemExit("authorization capsule device.product is noncanonical")
current_slot = field("device.current_slot")
if current_slot not in {"_a", "_b"}:
    raise SystemExit("authorization capsule device.current_slot is noncanonical")
require_equal("identity_pins.slot.reviewed", current_slot)
signer = field("owner_pre_run_approval.signer_name")
expected_signer = field("owner_pre_run_approval.expected_signer")
if (
    not isinstance(signer, str)
    or signer != "Charlie Cheever"
    or signer != expected_signer
    or not signer
    or "MUST" in signer
):
    raise SystemExit("authorization capsule signer is absent or differs")
signature_method = field("owner_pre_run_approval.signature_method")
if signature_method != "attended_owner_confirmation":
    raise SystemExit(
        "authorization capsule requires live attended owner confirmation"
    )
signature_value = field("owner_pre_run_approval.signature_value_or_detached_path")
if (
    not isinstance(signature_value, str)
    or not (1 <= len(signature_value) <= 1024)
    or "MUST" in signature_value
    or signature_value.lower() in {"none", "unsigned", "n/a", "na", "pending"}
):
    raise SystemExit("authorization capsule signature value is not completed")


def utc(path):
    value = field(path)
    if not isinstance(value, str) or re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",
        value,
    ) is None:
        raise SystemExit(f"authorization capsule {path} is noncanonical")
    try:
        return datetime.datetime.strptime(
            value,
            "%Y-%m-%dT%H:%M:%SZ",
        ).replace(tzinfo=datetime.timezone.utc)
    except ValueError as error:
        raise SystemExit(f"authorization capsule {path} is invalid") from error


signed = utc("owner_pre_run_approval.signed_at_utc")
expires = utc("owner_pre_run_approval.expires_at_utc")
now = datetime.datetime.now(datetime.timezone.utc)
if signed > now + datetime.timedelta(minutes=5):
    raise SystemExit("authorization capsule signature time is in the future")
if expires <= now:
    raise SystemExit("authorization capsule approval has expired")
if expires <= signed or expires - signed > datetime.timedelta(hours=24):
    raise SystemExit("authorization capsule approval window exceeds 24 hours")
print(f"{product}\t{current_slot}")
PY
)"
IFS=$'\t' read -r AUTHORIZED_PRODUCT AUTHORIZED_CURRENT_SLOT \
    <<<"$AUTHORIZED_PRODUCT"

run_capture() {
    local timeout_seconds="$1"
    local stdout_path="$2"
    local stderr_path="$3"
    shift 3
    python3 - \
        "$timeout_seconds" \
        "$stdout_path" \
        "$stderr_path" \
        "$TRANSPORT_PRIVATE_HOME" \
        "$TRANSPORT_PRIVATE_TMPDIR" \
        "$ADB_SERVER_ENDPOINT" \
        "$@" <<'PY'
import os
import pathlib
import select
import subprocess
import sys
import time

limit = 32 * 1024
process = subprocess.Popen(
    sys.argv[7:],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    env={
        "HOME": sys.argv[4],
        "TMPDIR": sys.argv[5],
        "LANG": "C",
        "LC_ALL": "C",
        **({"ADB_SERVER_SOCKET": sys.argv[6]} if sys.argv[6] else {}),
    },
)
assert process.stdout is not None
assert process.stderr is not None
stdout_fd = process.stdout.fileno()
stderr_fd = process.stderr.fileno()
buffers = {
    stdout_fd: bytearray(),
    stderr_fd: bytearray(),
}
streams = {
    stdout_fd: process.stdout,
    stderr_fd: process.stderr,
}
deadline = time.monotonic() + int(sys.argv[1], 10)
status = 1
try:
    while streams:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(sys.argv[7:], int(sys.argv[1], 10))
        ready, _, _ = select.select(list(streams), [], [], remaining)
        if not ready:
            raise subprocess.TimeoutExpired(sys.argv[7:], int(sys.argv[1], 10))
        for descriptor in ready:
            stream = streams[descriptor]
            output = buffers[descriptor]
            chunk = os.read(descriptor, min(65536, limit + 1 - len(output)))
            if not chunk:
                stream.close()
                del streams[descriptor]
                continue
            output.extend(chunk)
            if len(output) > limit:
                raise RuntimeError("captured command output exceeds 32 KiB")
    remaining = max(0.0, deadline - time.monotonic())
    status = process.wait(timeout=remaining)
except subprocess.TimeoutExpired:
    status = 124
except RuntimeError:
    status = 125
finally:
    if process.poll() is None:
        process.kill()
        process.wait()
    pathlib.Path(sys.argv[2]).write_bytes(buffers[stdout_fd])
    pathlib.Path(sys.argv[3]).write_bytes(buffers[stderr_fd])
if status == 124:
    print("ERROR: serial-pinned device command timed out", file=sys.stderr)
elif status == 125:
    print("ERROR: serial-pinned device command output exceeded 32 KiB", file=sys.stderr)
raise SystemExit(status)
PY
}

started_utc="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"
run_capture 30 \
    "$work_directory/fastboot-getvar.stdout" \
    "$work_directory/fastboot-getvar.stderr" \
    "$SNAPSHOT_FASTBOOT" -s "$SERIAL" getvar product
if ! python3 - \
        "$work_directory/fastboot-getvar.stdout" \
        "$work_directory/fastboot-getvar.stderr" \
        "$AUTHORIZED_PRODUCT" <<'PY'
import pathlib
import re
import sys

combined = pathlib.Path(sys.argv[1]).read_bytes() + pathlib.Path(sys.argv[2]).read_bytes()
matches = re.findall(
    rb"(?:^|\n)(?:\(bootloader\) )?product: ([A-Za-z0-9._-]{1,64})(?:\r?\n|$)",
    combined,
)
if matches != [sys.argv[3].encode("ascii")]:
    raise SystemExit("fastboot product differs from the authorized capsule")
PY
then
    echo "ERROR: serial-pinned fastboot product evidence is missing" >&2
    exit 1
fi
run_capture 30 \
    "$work_directory/fastboot-current-slot.stdout" \
    "$work_directory/fastboot-current-slot.stderr" \
    "$SNAPSHOT_FASTBOOT" -s "$SERIAL" getvar current-slot
if ! python3 - \
        "$work_directory/fastboot-current-slot.stdout" \
        "$work_directory/fastboot-current-slot.stderr" \
        "$AUTHORIZED_CURRENT_SLOT" <<'PY'
import pathlib
import re
import sys

combined = pathlib.Path(sys.argv[1]).read_bytes() + pathlib.Path(sys.argv[2]).read_bytes()
matches = re.findall(
    rb"(?:^|\n)(?:\(bootloader\) )?current-slot: ([ab])(?:\r?\n|$)",
    combined,
)
normalized = [b"_" + value for value in matches]
if normalized != [sys.argv[3].encode("ascii")]:
    raise SystemExit("fastboot current slot differs from the authorized capsule")
PY
then
    echo "ERROR: serial-pinned fastboot current-slot evidence is missing" >&2
    exit 1
fi
run_capture 120 \
    "$work_directory/fastboot-boot.stdout" \
    "$work_directory/fastboot-boot.stderr" \
    "$SNAPSHOT_FASTBOOT" -s "$SERIAL" boot "$SNAPSHOT_IMAGE"

# @ref LLP 0137#stock-kmi-kernel-module-contract — isolate this attended
# transaction from any ambient adb server. The reviewed snapshot itself runs
# one foreground server on a fresh loopback endpoint; every client invocation
# carries that endpoint explicitly and the child must remain alive throughout.
ADB_SERVER_PORT="$(python3 - <<'PY'
import socket

for _attempt in range(32):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    if port != 5037:
        print(port)
        break
else:
    raise SystemExit("could not allocate a non-ambient private adb port")
PY
)"
if ! printf '%s\n' "$ADB_SERVER_PORT" |
        grep -Eq '^[1-9][0-9]{3,4}$' ||
        [ "$ADB_SERVER_PORT" -lt 1024 ] ||
        [ "$ADB_SERVER_PORT" -gt 65535 ] ||
        [ "$ADB_SERVER_PORT" -eq 5037 ]; then
    echo "ERROR: failed to allocate a canonical private adb endpoint" >&2
    exit 1
fi
ADB_SERVER_ENDPOINT="tcp:$ADB_SERVER_HOST:$ADB_SERVER_PORT"
python3 - \
    "$SNAPSHOT_ADB" \
    "$ADB_SERVER_ENDPOINT" \
    "$TRANSPORT_PRIVATE_HOME" \
    "$TRANSPORT_PRIVATE_TMPDIR" \
    "$work_directory/adb-server.stdout" \
    "$work_directory/adb-server.stderr" <<'PY' &
import os
import resource
import sys

stdout_fd = os.open(sys.argv[5], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
stderr_fd = os.open(sys.argv[6], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
os.dup2(stdout_fd, 1)
os.dup2(stderr_fd, 2)
os.close(stdout_fd)
os.close(stderr_fd)
resource.setrlimit(resource.RLIMIT_FSIZE, (64 * 1024, 64 * 1024))
os.execve(
    sys.argv[1],
    [sys.argv[1], "-L", sys.argv[2], "nodaemon", "server"],
    {
        "HOME": sys.argv[3],
        "TMPDIR": sys.argv[4],
        "LANG": "C",
        "LC_ALL": "C",
        "ADB_SERVER_SOCKET": sys.argv[2],
    },
)
PY
ADB_SERVER_PID=$!
ADB_SERVER_ACTIVE=1
if ! kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
    echo "ERROR: private adb server failed before its readiness check" >&2
    exit 1
fi

adb_status=1
for _attempt in $(seq 1 60); do
    if ! kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
        break
    fi
    if ADB_SERVER_SOCKET="$ADB_SERVER_ENDPOINT" run_capture 5 \
            "$work_directory/adb-get-state.stdout" \
            "$work_directory/adb-get-state.stderr" \
            "$SNAPSHOT_ADB" \
            -H "$ADB_SERVER_HOST" \
            -P "$ADB_SERVER_PORT" \
            -s "$SERIAL" get-state &&
            [ "$(cat "$work_directory/adb-get-state.stdout")" = "device" ] &&
            kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
        adb_status=0
        break
    fi
    sleep 1
done
if [ "$adb_status" -ne 0 ]; then
    echo "ERROR: serial-pinned recovery reader did not enter adb device state" >&2
    exit 1
fi
ADB_SERVER_SOCKET="$ADB_SERVER_ENDPOINT" run_capture 5 \
    "$work_directory/recovery-boot-id.stdout" \
    "$work_directory/recovery-boot-id.stderr" \
    "$SNAPSHOT_ADB" \
    -H "$ADB_SERVER_HOST" \
    -P "$ADB_SERVER_PORT" \
    -s "$SERIAL" exec-out cat /proc/sys/kernel/random/boot_id
if ! kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
    echo "ERROR: private adb server exited during recovery identity read" >&2
    exit 1
fi
if ! python3 - "$work_directory/recovery-boot-id.stdout" <<'PY'
import pathlib
import re
import sys

raw = pathlib.Path(sys.argv[1]).read_bytes()
if re.fullmatch(
    rb"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\n",
    raw,
) is None:
    raise SystemExit("recovery boot_id is not one canonical lowercase UUID")
PY
then
    echo "ERROR: running recovery boot identity is unavailable or malformed" >&2
    exit 1
fi

adb_server_kill_status=0
ADB_SERVER_SOCKET="$ADB_SERVER_ENDPOINT" run_capture 10 \
    "$work_directory/adb-server-kill.stdout" \
    "$work_directory/adb-server-kill.stderr" \
    "$SNAPSHOT_ADB" \
    -H "$ADB_SERVER_HOST" \
    -P "$ADB_SERVER_PORT" \
    kill-server ||
    adb_server_kill_status=$?
printf '%s\n' "$adb_server_kill_status" \
    >"$work_directory/adb-server-kill.status"
adb_server_exit_status=0
wait "$ADB_SERVER_PID" || adb_server_exit_status=$?
ADB_SERVER_ACTIVE=0
printf '%s\n' "$adb_server_exit_status" \
    >"$work_directory/adb-server-exit.status"
if [ "$adb_server_kill_status" -ne 0 ] ||
        [ "$adb_server_exit_status" -ne 0 ]; then
    echo "ERROR: private adb server did not terminate cleanly" >&2
    exit 1
fi
python3 - \
    "$work_directory/adb-server.stdout" \
    "$work_directory/adb-server.stderr" <<'PY'
import pathlib
import sys

for value in sys.argv[1:]:
    path = pathlib.Path(value)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 64 * 1024:
        raise SystemExit("private adb server output exceeds its 64-KiB bound")
PY
finished_utc="$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

python3 - \
    "$work_directory/canonical-transcript" \
    "$WRAPPER_SHA256" \
    "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256" \
    "$SERIAL" \
    "$EXPECTED_RECOVERY_IMAGE_SHA256" \
    "$RUNTIME_IDENTITY_SHA256" \
    "$READER_HELPER_SHA256" \
    "$started_utc" \
    "$finished_utc" \
    "$work_directory" \
    "$AUTHORIZED_PRODUCT" \
    "$ADB_PATH" \
    "$ADB_SHA256" \
    "$FASTBOOT_PATH" \
    "$FASTBOOT_SHA256" \
    "$COLLECTOR_PATH" \
    "$COLLECTOR_SHA256" \
    "$PARSER_PATH" \
    "$PARSER_SHA256" \
    "$ADB_SERVER_ENDPOINT" \
    "$ADB_SERVER_PORT" \
    "$ADB_SERVER_PID" \
    "$AUTHORIZED_CURRENT_SLOT" <<'PY'
import base64
import pathlib
import sys

output = pathlib.Path(sys.argv[1])
work = pathlib.Path(sys.argv[10])

def encoded(name: str) -> str:
    return base64.b64encode((work / name).read_bytes()).decode("ascii")

lines = [
    "stock-kmi-recovery-boot-transcript-v1",
    f"wrapper_sha256={sys.argv[2]}",
    f"authorization_capsule_sha256={sys.argv[3]}",
    f"serial={sys.argv[4]}",
    f"product={sys.argv[11]}",
    f"current_slot={sys.argv[23]}",
    f"recovery_image_sha256={sys.argv[5]}",
    f"runtime_identity_sha256={sys.argv[6]}",
    f"reader_helper_sha256={sys.argv[7]}",
    f"adb_path={sys.argv[12]}",
    f"adb_sha256={sys.argv[13]}",
    f"fastboot_path={sys.argv[14]}",
    f"fastboot_sha256={sys.argv[15]}",
    f"collector_path={sys.argv[16]}",
    f"collector_sha256={sys.argv[17]}",
    f"parser_path={sys.argv[18]}",
    f"parser_sha256={sys.argv[19]}",
    "transport_execution=private_snapshots_private_adb_server",
    "transport_environment=explicit_minimal_private_home",
    f"adb_server_endpoint={sys.argv[20]}",
    f"adb_server_port={sys.argv[21]}",
    "adb_server_binary_execution=reviewed_private_snapshot",
    f"adb_server_process_id={sys.argv[22]}",
    "adb_server_start_operation=nodaemon:server",
    "adb_server_ready=yes",
    f"adb_server_stdout_base64={encoded('adb-server.stdout')}",
    f"adb_server_stderr_base64={encoded('adb-server.stderr')}",
    "adb_server_kill_operation=kill-server",
    "adb_server_kill_exit_status=0",
    f"adb_server_kill_stdout_base64={encoded('adb-server-kill.stdout')}",
    f"adb_server_kill_stderr_base64={encoded('adb-server-kill.stderr')}",
    "adb_server_exit_status=0",
    "adb_server_terminated=yes",
    "ambient_adb_server_used=no",
    "temporary_boot_only=yes",
    f"started_utc={sys.argv[8]}",
    f"finished_utc={sys.argv[9]}",
    "fastboot_getvar_operation=getvar:product",
    "fastboot_getvar_exit_status=0",
    f"fastboot_getvar_stdout_base64={encoded('fastboot-getvar.stdout')}",
    f"fastboot_getvar_stderr_base64={encoded('fastboot-getvar.stderr')}",
    "fastboot_current_slot_operation=getvar:current-slot",
    "fastboot_current_slot_exit_status=0",
    f"fastboot_current_slot_stdout_base64={encoded('fastboot-current-slot.stdout')}",
    f"fastboot_current_slot_stderr_base64={encoded('fastboot-current-slot.stderr')}",
    "fastboot_boot_operation=boot",
    "fastboot_boot_exit_status=0",
    f"fastboot_boot_stdout_base64={encoded('fastboot-boot.stdout')}",
    f"fastboot_boot_stderr_base64={encoded('fastboot-boot.stderr')}",
    "adb_get_state_operation=private-server:get-state",
    "adb_get_state_exit_status=0",
    f"adb_get_state_stdout_base64={encoded('adb-get-state.stdout')}",
    f"adb_get_state_stderr_base64={encoded('adb-get-state.stderr')}",
    "recovery_boot_id_operation=private-server:exec-out:cat:/proc/sys/kernel/random/boot_id",
    "recovery_boot_id_exit_status=0",
    f"recovery_boot_id_stdout_base64={encoded('recovery-boot-id.stdout')}",
    f"recovery_boot_id_stderr_base64={encoded('recovery-boot-id.stderr')}",
    "transcript_complete=yes",
]
with output.open("xb") as stream:
    stream.write(("\n".join(lines) + "\n").encode("ascii"))
PY

if [ "$(sha256sum "$WRAPPER_PATH" | awk '{ print $1 }')" != \
        "$EXPECTED_WRAPPER_SHA256" ] ||
        [ "$(sha256sum "$ADB_PATH" | awk '{ print $1 }')" != \
            "$ADB_SHA256" ] ||
        [ "$(sha256sum "$SNAPSHOT_ADB" | awk '{ print $1 }')" != \
            "$ADB_SHA256" ] ||
        [ "$(sha256sum "$FASTBOOT_PATH" | awk '{ print $1 }')" != \
            "$FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$SNAPSHOT_FASTBOOT" | awk '{ print $1 }')" != \
            "$FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$COLLECTOR_PATH" | awk '{ print $1 }')" != \
            "$COLLECTOR_SHA256" ] ||
        [ "$(sha256sum "$PARSER_PATH" | awk '{ print $1 }')" != \
            "$PARSER_SHA256" ]; then
    echo "ERROR: temporary-boot wrapper or evidence tool changed while executing" >&2
    exit 1
fi
python3 - \
    "$work_directory/canonical-transcript" \
    "$OUTPUT_TRANSCRIPT" <<'PY'
import os
import sys

source_fd = os.open(
    sys.argv[1],
    os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
)
destination_fd = -1
try:
    data = os.read(source_fd, 1024 * 1024 + 1)
    if len(data) > 1024 * 1024 or os.read(source_fd, 1):
        raise SystemExit("canonical transcript exceeds its reviewed bound")
    destination_fd = os.open(
        sys.argv[2],
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        0o400,
    )
    view = memoryview(data)
    while view:
        count = os.write(destination_fd, view)
        if count <= 0:
            raise SystemExit("failed to publish canonical transcript")
        view = view[count:]
    os.fsync(destination_fd)
finally:
    os.close(source_fd)
    if destination_fd >= 0:
        os.close(destination_fd)
PY
echo "Saved serial-pinned recovery-reader boot transcript: $OUTPUT_TRANSCRIPT"
