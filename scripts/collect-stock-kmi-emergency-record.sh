#!/usr/bin/env bash
# Collect and validate the independent stock-KMI reserved-memory sink.
# @ref LLP 0137#stock-kmi-kernel-module-contract — recovery must retrieve the
# second pre-UFS record after reset without loading the rejected module union.
# @ref LLP 0126#first-rule-find-the-host-before-the-phone — every device read
# is explicitly serial-pinned; this helper never selects an ambient adb target.

set -euo pipefail
umask 077

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || {
    cd "$SCRIPT_DIR/.."
    pwd
})"
PARSER="$REPO_ROOT/tools/stock-kmi-emergency-record/stock_kmi_emergency_record.py"
COLLECTOR_PATH="$REPO_ROOT/scripts/collect-stock-kmi-emergency-record.sh"
EXECUTING_COLLECTOR_PATH="$(
    python3 - "${BASH_SOURCE[0]}" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
COLLECTOR_PATH="$(
    python3 - "$COLLECTOR_PATH" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
PARSER="$(
    python3 - "$PARSER" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
DEVICE_PATH="/dev/expose-emergency-record"
RECOVERY_RUNTIME_IDENTITY_PATH="/etc/expose-recovery-reader.identity"
RECOVERY_RUNTIME_MANIFEST_PATH="/etc/expose-recovery-reader.runtime-manifest"
READER_HELPER="/expose-emergency-record-reader"
SYSFS_PATH=""
SERIAL=""
EXPECTED_PRODUCT=""
EXPECTED_CURRENT_SLOT=""
OUTPUT_DIR=""
EXPECTED_PROVISIONING_SHA256=""
EXPECTED_SYSFS_IDENTITY_SHA256=""
EXPECTED_MAJOR=""
EXPECTED_MINOR=""
EXPECTED_PHYSICAL_ADDRESS=""
EXPECTED_REGION_SIZE=""
EXPECTED_NONCE=""
EXPECTED_EVENT=""
EXPECTED_FAILURE_CODE=""
EXPECTED_PRIMARY_FAILURE_CODE=""
RECOVERY_IMAGE=""
EXPECTED_RECOVERY_IMAGE_SHA256=""
RECOVERY_RUNTIME_MANIFEST=""
EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256=""
EXPECTED_READER_HELPER_SHA256=""
RECOVERY_BOOT_TRANSCRIPT=""
EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256=""
EXPECTED_RECOVERY_BOOT_WRAPPER_SHA256=""
EXPECTED_AUTHORIZATION_CAPSULE_SHA256=""
EXPECTED_ADB_PATH=""
EXPECTED_ADB_SHA256=""
EXPECTED_FASTBOOT_PATH=""
EXPECTED_FASTBOOT_SHA256=""
EXPECTED_COLLECTOR_PATH=""
EXPECTED_COLLECTOR_SHA256=""
EXPECTED_PARSER_PATH=""
EXPECTED_PARSER_SHA256=""
ADB_COMMAND_TIMEOUT_SECONDS=30
ADB_SERVER_HOST="127.0.0.1"
ADB_SERVER_PORT=""
ADB_SERVER_ENDPOINT=""
ADB_SERVER_PID=""
ADB_SERVER_ACTIVE=0
TRANSPORT_WORK_DIRECTORY=""
TRANSPORT_PRIVATE_HOME=""
TRANSPORT_PRIVATE_TMPDIR=""

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/collect-stock-kmi-emergency-record.sh \
    --serial DEVICE_SERIAL \
    --expected-product PRODUCT \
    --expected-current-slot _a|_b \
    --output-dir /new/evidence/directory \
    --expected-provisioning-sha256 64_lowercase_hex \
    --expected-sysfs-identity-sha256 64_lowercase_hex \
    --expected-major CANONICAL_DECIMAL \
    --expected-minor CANONICAL_DECIMAL \
    --expected-physical-address 0x0000000000000000 \
    --expected-region-size 0x0000000000010000 \
    --expected-nonce CANONICAL_DECIMAL \
    --expected-event failure|credit-boundary \
    [--expected-failure-code IDENTIFIER] \
    [--expected-primary-failure-code IDENTIFIER] \
    --recovery-image /reviewed/recovery-reader.img \
    --expected-recovery-image-sha256 64_lowercase_hex \
    --recovery-runtime-manifest /reviewed/runtime-components.manifest \
    --expected-recovery-runtime-identity-sha256 64_lowercase_hex \
    --expected-reader-helper-sha256 64_lowercase_hex \
    --recovery-boot-transcript /reviewed/serial-pinned-boot.transcript \
    --expected-recovery-boot-transcript-sha256 64_lowercase_hex \
    --expected-recovery-boot-wrapper-sha256 64_lowercase_hex \
    --expected-authorization-capsule-sha256 64_lowercase_hex \
    --expected-adb-path /reviewed/absolute/adb \
    --expected-adb-sha256 64_lowercase_hex \
    --expected-fastboot-path /reviewed/absolute/fastboot \
    --expected-fastboot-sha256 64_lowercase_hex \
    --expected-collector-path /reviewed/absolute/collector \
    --expected-collector-sha256 64_lowercase_hex \
    --expected-parser-path /reviewed/absolute/parser \
    --expected-parser-sha256 64_lowercase_hex

Run this only after booting the reviewed recovery-reader artifact with the
same built-in emergency-record driver, physical range, and provisioning pin.
The reader must expose empty /proc/modules and kernel.modprobe plus
kernel.modules_disabled=1 before and after collection: its transport and
storage path are built in and do not depend on the rejected closure. The
script performs read-only, serial-pinned adb collection, requires a record
from the named transaction, runs only a fresh private loopback adb server from
the reviewed snapshot (never ambient tcp:5037), never clears the region, and
never falls back to /dev/mem. The raw retained-DRAM dump may contain sensitive
residual bytes and must stay inside the owner-approved private evidence
boundary.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: missing required command: $1" >&2
        exit 1
    fi
}

capture_bounded() {
    local byte_limit="$1"
    shift
    python3 - \
        "$ADB_COMMAND_TIMEOUT_SECONDS" \
        "$byte_limit" \
        "$TRANSPORT_PRIVATE_HOME" \
        "$TRANSPORT_PRIVATE_TMPDIR" \
        "$ADB_SERVER_ENDPOINT" \
        "$@" <<'PY'
import os
import select
import subprocess
import sys
import time

timeout = int(sys.argv[1], 10)
stdout_limit = int(sys.argv[2], 10)
stderr_limit = 64 * 1024
process = subprocess.Popen(
    sys.argv[6:],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    env={
        "HOME": sys.argv[3],
        "TMPDIR": sys.argv[4],
        "LANG": "C",
        "LC_ALL": "C",
        "ADB_SERVER_SOCKET": sys.argv[5],
    },
)
assert process.stdout is not None
assert process.stderr is not None
deadline = time.monotonic() + timeout
stdout_output = bytearray()
stderr_output = bytearray()
streams = {
    process.stdout.fileno(): (
        process.stdout,
        stdout_output,
        stdout_limit,
        "stdout",
    ),
    process.stderr.fileno(): (
        process.stderr,
        stderr_output,
        stderr_limit,
        "stderr",
    ),
}
try:
    while streams:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(sys.argv[6:], timeout)
        ready, _, _ = select.select(list(streams), [], [], remaining)
        if not ready:
            raise subprocess.TimeoutExpired(sys.argv[6:], timeout)
        for descriptor in ready:
            stream, output, limit, stream_name = streams[descriptor]
            chunk = os.read(descriptor, min(65536, limit + 1 - len(output)))
            if not chunk:
                stream.close()
                del streams[descriptor]
                continue
            output.extend(chunk)
            if len(output) > limit:
                print(
                    f"ERROR: serial-pinned adb {stream_name} exceeds reviewed bound",
                    file=sys.stderr,
                )
                raise SystemExit(125)
    remaining = max(0.0, deadline - time.monotonic())
    status = process.wait(timeout=remaining)
except subprocess.TimeoutExpired:
    print("ERROR: serial-pinned adb command timed out", file=sys.stderr)
    process.kill()
    process.wait()
    raise SystemExit(124)
except BaseException:
    process.kill()
    process.wait()
    raise
sys.stdout.buffer.write(stdout_output)
sys.stderr.buffer.write(stderr_output)
if status != 0:
    raise SystemExit(status)
PY
}

cleanup_private_adb_server() {
    local original_status=$?
    trap - EXIT INT TERM HUP
    if [ "$ADB_SERVER_ACTIVE" -eq 1 ] &&
            [ -n "$ADB_SERVER_PORT" ] &&
            [ -n "${COLLECTION_ADB:-}" ] &&
            [ -x "${COLLECTION_ADB:-}" ]; then
        # @ref LLP 0137#stock-kmi-kernel-module-contract — collector cleanup
        # is scoped to its private loopback server and may never touch the
        # ambient adb default at tcp:5037.
        python3 - \
            "$COLLECTION_ADB" \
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
        if [ -n "$ADB_SERVER_PID" ] &&
                kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
            kill "$ADB_SERVER_PID" 2>/dev/null || true
        fi
        if [ -n "$ADB_SERVER_PID" ]; then
            wait "$ADB_SERVER_PID" 2>/dev/null || true
        fi
    fi
    if [ -n "$TRANSPORT_WORK_DIRECTORY" ] &&
            [ -d "$TRANSPORT_WORK_DIRECTORY" ]; then
        rm -rf -- "$TRANSPORT_WORK_DIRECTORY"
    fi
    exit "$original_status"
}
trap cleanup_private_adb_server EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
trap 'exit 129' HUP

while [ "$#" -gt 0 ]; do
    case "$1" in
        --serial)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            SERIAL="$2"
            shift 2
            ;;
        --expected-product)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PRODUCT="$2"
            shift 2
            ;;
        --expected-current-slot)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_CURRENT_SLOT="$2"
            shift 2
            ;;
        --output-dir)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        --expected-provisioning-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PROVISIONING_SHA256="$2"
            shift 2
            ;;
        --expected-sysfs-identity-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_SYSFS_IDENTITY_SHA256="$2"
            shift 2
            ;;
        --expected-major)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_MAJOR="$2"
            shift 2
            ;;
        --expected-minor)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_MINOR="$2"
            shift 2
            ;;
        --expected-physical-address)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PHYSICAL_ADDRESS="$2"
            shift 2
            ;;
        --expected-region-size)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_REGION_SIZE="$2"
            shift 2
            ;;
        --expected-nonce)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_NONCE="$2"
            shift 2
            ;;
        --expected-event)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_EVENT="$2"
            shift 2
            ;;
        --expected-failure-code)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_FAILURE_CODE="$2"
            shift 2
            ;;
        --expected-primary-failure-code)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PRIMARY_FAILURE_CODE="$2"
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
        --recovery-runtime-manifest)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            RECOVERY_RUNTIME_MANIFEST="$2"
            shift 2
            ;;
        --expected-recovery-runtime-identity-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256="$2"
            shift 2
            ;;
        --expected-reader-helper-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_READER_HELPER_SHA256="$2"
            shift 2
            ;;
        --recovery-boot-transcript)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            RECOVERY_BOOT_TRANSCRIPT="$2"
            shift 2
            ;;
        --expected-recovery-boot-transcript-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256="$2"
            shift 2
            ;;
        --expected-recovery-boot-wrapper-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_RECOVERY_BOOT_WRAPPER_SHA256="$2"
            shift 2
            ;;
        --expected-authorization-capsule-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_AUTHORIZATION_CAPSULE_SHA256="$2"
            shift 2
            ;;
        --expected-adb-path)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_ADB_PATH="$2"
            shift 2
            ;;
        --expected-adb-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_ADB_SHA256="$2"
            shift 2
            ;;
        --expected-fastboot-path)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_FASTBOOT_PATH="$2"
            shift 2
            ;;
        --expected-fastboot-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_FASTBOOT_SHA256="$2"
            shift 2
            ;;
        --expected-collector-path)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_COLLECTOR_PATH="$2"
            shift 2
            ;;
        --expected-collector-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_COLLECTOR_SHA256="$2"
            shift 2
            ;;
        --expected-parser-path)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PARSER_PATH="$2"
            shift 2
            ;;
        --expected-parser-sha256)
            [ "$#" -ge 2 ] || { usage; exit 1; }
            EXPECTED_PARSER_SHA256="$2"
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

if ! printf '%s\n' "$SERIAL" | grep -Eq '^[A-Za-z0-9._:-]+$'; then
    echo "ERROR: --serial is required and must be a literal device serial" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_PRODUCT" |
        grep -Eq '^[A-Za-z0-9._-]{1,64}$'; then
    echo "ERROR: --expected-product is required and must be canonical" >&2
    exit 1
fi
if [ "$EXPECTED_CURRENT_SLOT" != "_a" ] &&
        [ "$EXPECTED_CURRENT_SLOT" != "_b" ]; then
    echo "ERROR: --expected-current-slot must be _a or _b" >&2
    exit 1
fi
if [ -z "$OUTPUT_DIR" ]; then
    echo "ERROR: --output-dir is required" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_PROVISIONING_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-provisioning-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_SYSFS_IDENTITY_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-sysfs-identity-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_MAJOR" |
        grep -Eq '^[1-9][0-9]{0,3}$' ||
        [ "$EXPECTED_MAJOR" -gt 4095 ] ||
        ! printf '%s\n' "$EXPECTED_MINOR" |
            grep -Eq '^(0|[1-9][0-9]{0,6})$' ||
        [ "$EXPECTED_MINOR" -gt 1048575 ]; then
    echo "ERROR: --expected-major/--expected-minor are outside Linux dev_t" >&2
    exit 1
fi
SYSFS_PATH="/sys/dev/char/$EXPECTED_MAJOR:$EXPECTED_MINOR"
if ! printf '%s\n' "$EXPECTED_NONCE" |
        grep -Eq '^[1-9][0-9]{0,19}$'; then
    echo "ERROR: --expected-nonce must be canonical nonzero decimal" >&2
    exit 1
fi
case "$EXPECTED_EVENT" in
    failure|credit-boundary) ;;
    *)
        echo "ERROR: --expected-event must be failure or credit-boundary" >&2
        exit 1
        ;;
esac
if [ "$EXPECTED_EVENT" = "failure" ]; then
    if ! printf '%s\n' "$EXPECTED_FAILURE_CODE" |
            grep -Eq '^[a-z][a-z0-9_]{0,63}$'; then
        echo "ERROR: failure collection requires --expected-failure-code" >&2
        exit 1
    fi
    if ! printf '%s\n' "$EXPECTED_PRIMARY_FAILURE_CODE" |
            grep -Eq '^[a-z][a-z0-9_]{0,63}$'; then
        echo "ERROR: failure collection requires --expected-primary-failure-code" >&2
        exit 1
    fi
elif [ -n "$EXPECTED_FAILURE_CODE$EXPECTED_PRIMARY_FAILURE_CODE" ]; then
    echo "ERROR: failure-code arguments are valid only for a failure event" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_RECOVERY_IMAGE_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-recovery-image-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-recovery-runtime-identity-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_READER_HELPER_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-reader-helper-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-recovery-boot-transcript-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_RECOVERY_BOOT_WRAPPER_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-recovery-boot-wrapper-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-authorization-capsule-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_ADB_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-adb-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_FASTBOOT_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-fastboot-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_COLLECTOR_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-collector-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if ! printf '%s\n' "$EXPECTED_PARSER_SHA256" |
        grep -Eq '^[0-9a-f]{64}$'; then
    echo "ERROR: --expected-parser-sha256 must be canonical lowercase hex" >&2
    exit 1
fi
if [ ! -f "$RECOVERY_IMAGE" ] || [ -L "$RECOVERY_IMAGE" ]; then
    echo "ERROR: --recovery-image must name the reviewed regular artifact" >&2
    exit 1
fi
if [ ! -f "$RECOVERY_RUNTIME_MANIFEST" ] ||
        [ -L "$RECOVERY_RUNTIME_MANIFEST" ]; then
    echo "ERROR: --recovery-runtime-manifest must name the reviewed regular manifest" >&2
    exit 1
fi
if [ ! -f "$RECOVERY_BOOT_TRANSCRIPT" ] ||
        [ -L "$RECOVERY_BOOT_TRANSCRIPT" ]; then
    echo "ERROR: --recovery-boot-transcript must name the reviewed regular transcript" >&2
    exit 1
fi
OUTPUT_DIR="$(
    python3 - "$OUTPUT_DIR" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=False))
PY
)"
if [ -e "$OUTPUT_DIR" ]; then
    echo "ERROR: output path already exists; refusing to overwrite: $OUTPUT_DIR" >&2
    exit 1
fi

require_command adb
require_command awk
require_command cmp
require_command fastboot
require_command git
require_command grep
require_command mkdir
require_command mktemp
require_command python3
require_command rm
require_command sha256sum
require_command sleep
test -f "$PARSER" || {
    echo "ERROR: missing emergency-record parser: $PARSER" >&2
    exit 1
}
OBSERVED_ADB_PATH="$(
    python3 - "$(command -v adb)" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
OBSERVED_FASTBOOT_PATH="$(
    python3 - "$(command -v fastboot)" <<'PY'
import pathlib
import sys

print(pathlib.Path(sys.argv[1]).resolve(strict=True))
PY
)"
if [ "$OBSERVED_ADB_PATH" != "$EXPECTED_ADB_PATH" ] ||
        [ "$OBSERVED_FASTBOOT_PATH" != "$EXPECTED_FASTBOOT_PATH" ] ||
        [ "$EXECUTING_COLLECTOR_PATH" != "$COLLECTOR_PATH" ] ||
        [ "$COLLECTOR_PATH" != "$EXPECTED_COLLECTOR_PATH" ] ||
        [ "$PARSER" != "$EXPECTED_PARSER_PATH" ] ||
        [ "$(sha256sum "$OBSERVED_ADB_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_ADB_SHA256" ] ||
        [ "$(sha256sum "$OBSERVED_FASTBOOT_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$COLLECTOR_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_COLLECTOR_SHA256" ] ||
        [ "$(sha256sum "$PARSER" | awk '{ print $1 }')" != \
            "$EXPECTED_PARSER_SHA256" ]; then
    echo "ERROR: recovery evidence tool path or digest differs from reviewed input" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR/inputs" "$OUTPUT_DIR/sysfs"
chmod 0700 "$OUTPUT_DIR" "$OUTPUT_DIR/inputs" "$OUTPUT_DIR/sysfs"
TRANSPORT_WORK_DIRECTORY="$(
    mktemp -d "${TMPDIR:-/tmp}/stock-kmi-collector-transport.XXXXXX"
)"
TRANSPORT_PRIVATE_HOME="$TRANSPORT_WORK_DIRECTORY/home"
TRANSPORT_PRIVATE_TMPDIR="$TRANSPORT_WORK_DIRECTORY/tmp"
mkdir -p "$TRANSPORT_PRIVATE_HOME" "$TRANSPORT_PRIVATE_TMPDIR"
chmod 0700 "$TRANSPORT_WORK_DIRECTORY" \
    "$TRANSPORT_PRIVATE_HOME" \
    "$TRANSPORT_PRIVATE_TMPDIR"
# @ref LLP 0137#stock-kmi-kernel-module-contract — all local artifact
# validation and evidence capture uses private snapshots from stable fds.
python3 - \
    "$RECOVERY_IMAGE" \
    "$OUTPUT_DIR/inputs/recovery-reader.img" \
    "$RECOVERY_RUNTIME_MANIFEST" \
    "$OUTPUT_DIR/inputs/runtime-components.manifest" \
    "$RECOVERY_BOOT_TRANSCRIPT" \
    "$OUTPUT_DIR/inputs/recovery-boot-transcript.txt" \
    "$OBSERVED_ADB_PATH" \
    "$OUTPUT_DIR/inputs/adb" \
    "$OBSERVED_FASTBOOT_PATH" \
    "$OUTPUT_DIR/inputs/fastboot" \
    "$COLLECTOR_PATH" \
    "$OUTPUT_DIR/inputs/collector.sh" \
    "$PARSER" \
    "$OUTPUT_DIR/inputs/parser.py" <<'PY'
import os
import pathlib
import stat
import sys

def snapshot(source_text: str, destination_text: str, maximum: int) -> None:
    source = pathlib.Path(source_text)
    destination = pathlib.Path(destination_text)
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    source_fd = os.open(source, flags)
    destination_fd = -1
    try:
        before = os.fstat(source_fd)
        if (
            not stat.S_ISREG(before.st_mode)
            or before.st_size <= 0
            or before.st_size > maximum
        ):
            raise SystemExit(f"snapshot input is not a bounded regular file: {source}")
        destination_fd = os.open(
            destination,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o400,
        )
        copied = 0
        while copied < before.st_size:
            chunk = os.read(source_fd, min(65536, before.st_size - copied))
            if not chunk:
                raise SystemExit(f"snapshot input ended early: {source}")
            view = memoryview(chunk)
            while view:
                count = os.write(destination_fd, view)
                if count <= 0:
                    raise SystemExit(f"snapshot write failed: {destination}")
                view = view[count:]
            copied += len(chunk)
        if os.read(source_fd, 1):
            raise SystemExit(f"snapshot input grew while reading: {source}")
        after = os.fstat(source_fd)
        current = os.lstat(source)
        identity = (
            "st_dev",
            "st_ino",
            "st_mode",
            "st_size",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        if any(getattr(before, name) != getattr(after, name) for name in identity):
            raise SystemExit(f"snapshot input changed while reading: {source}")
        if any(getattr(after, name) != getattr(current, name) for name in identity):
            raise SystemExit(f"snapshot pathname changed while reading: {source}")
        os.fsync(destination_fd)
    finally:
        os.close(source_fd)
        if destination_fd >= 0:
            os.close(destination_fd)

snapshot(sys.argv[1], sys.argv[2], 2 * 1024 * 1024 * 1024)
snapshot(sys.argv[3], sys.argv[4], 64 * 1024)
snapshot(sys.argv[5], sys.argv[6], 1024 * 1024)
snapshot(sys.argv[7], sys.argv[8], 256 * 1024 * 1024)
snapshot(sys.argv[9], sys.argv[10], 256 * 1024 * 1024)
snapshot(sys.argv[11], sys.argv[12], 1024 * 1024)
snapshot(sys.argv[13], sys.argv[14], 4 * 1024 * 1024)
PY
RECOVERY_IMAGE="$OUTPUT_DIR/inputs/recovery-reader.img"
RECOVERY_RUNTIME_MANIFEST="$OUTPUT_DIR/inputs/runtime-components.manifest"
RECOVERY_BOOT_TRANSCRIPT="$OUTPUT_DIR/inputs/recovery-boot-transcript.txt"
COLLECTION_ADB="$OUTPUT_DIR/inputs/adb"
COLLECTION_FASTBOOT="$OUTPUT_DIR/inputs/fastboot"
COLLECTION_COLLECTOR="$OUTPUT_DIR/inputs/collector.sh"
PARSER_SOURCE_PATH="$PARSER"
PARSER="$OUTPUT_DIR/inputs/parser.py"
chmod 0500 "$COLLECTION_ADB"
if [ "$(sha256sum "$COLLECTION_ADB" | awk '{ print $1 }')" != \
        "$EXPECTED_ADB_SHA256" ] ||
        [ "$(sha256sum "$COLLECTION_FASTBOOT" | awk '{ print $1 }')" != \
            "$EXPECTED_FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$COLLECTION_COLLECTOR" | awk '{ print $1 }')" != \
            "$EXPECTED_COLLECTOR_SHA256" ] ||
        [ "$(sha256sum "$PARSER_SOURCE_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_PARSER_SHA256" ] ||
        [ "$(sha256sum "$PARSER" | awk '{ print $1 }')" != \
            "$EXPECTED_PARSER_SHA256" ]; then
    echo "ERROR: snapshotted recovery evidence tool digest differs" >&2
    exit 1
fi

if ! region_normalized="$(
    python3 - "$EXPECTED_PHYSICAL_ADDRESS" "$EXPECTED_REGION_SIZE" <<'PY'
import re
import sys

def parse(value, name):
    if re.fullmatch(r"0x[0-9a-f]{1,16}", value or "") is None:
        raise SystemExit(f"{name} must be canonical lowercase 0x hexadecimal")
    return int(value, 16)

base = parse(sys.argv[1], "physical address")
size = parse(sys.argv[2], "region size")
if base == 0 or base % (64 * 1024):
    raise SystemExit("physical address must be nonzero and 64-KiB aligned")
if size < 64 * 1024 or size > 1024 * 1024 or size & (size - 1):
    raise SystemExit("region size must be a power of two from 64 KiB through 1 MiB")
if base + size > 2**64:
    raise SystemExit("physical range overflows 64 bits")
print(f"0x{base:016x}\t0x{size:016x}\t{size}")
PY
)"; then
    echo "ERROR: invalid reviewed emergency-record range" >&2
    exit 1
fi
IFS=$'\t' read -r \
    EXPECTED_PHYSICAL_ADDRESS \
    EXPECTED_REGION_SIZE \
    EXPECTED_REGION_SIZE_DECIMAL \
    <<<"$region_normalized"
observed_recovery_image_sha256="$(
    sha256sum -- "$RECOVERY_IMAGE" | awk '{ print $1 }'
)"
if [ "$observed_recovery_image_sha256" != \
        "$EXPECTED_RECOVERY_IMAGE_SHA256" ]; then
    echo "ERROR: recovery-reader artifact differs from the reviewed digest" >&2
    exit 1
fi
observed_runtime_manifest_sha256="$(
    sha256sum -- "$RECOVERY_RUNTIME_MANIFEST" | awk '{ print $1 }'
)"
if [ "$observed_runtime_manifest_sha256" != \
        "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" ]; then
    echo "ERROR: reviewed recovery runtime manifest differs from its identity" >&2
    exit 1
fi
python3 - "$RECOVERY_RUNTIME_MANIFEST" <<'PY'
import pathlib
import re
import sys

raw = pathlib.Path(sys.argv[1]).read_bytes()
if not raw.endswith(b"\n") or b"\0" in raw or b"\r" in raw:
    raise SystemExit("recovery runtime manifest must be LF-terminated without NUL/CR")
try:
    lines = raw.decode("ascii").splitlines()
except UnicodeDecodeError as error:
    raise SystemExit("recovery runtime manifest must be ASCII") from error
if not lines or lines[0] != "stock-kmi-recovery-reader-runtime-v1":
    raise SystemExit("recovery runtime manifest has the wrong header")
required = {
    "adb_transport_config",
    "adb_transport_source",
    "compiler",
    "emergency_record_driver",
    "emergency_record_provisioning",
    "init_source",
    "kernel_config",
    "kernel_source",
    "reader_source",
}
rows = []
for number, line in enumerate(lines[1:], 2):
    match = re.fullmatch(r"component ([a-z][a-z0-9_]{0,63}) ([0-9a-f]{64})", line)
    if match is None:
        raise SystemExit(f"recovery runtime manifest line {number} is noncanonical")
    rows.append(match.groups())
names = [name for name, _digest in rows]
if names != sorted(names) or len(names) != len(set(names)) or set(names) != required:
    raise SystemExit("recovery runtime manifest component set/order is invalid")
PY
observed_boot_transcript_sha256="$(
    sha256sum -- "$RECOVERY_BOOT_TRANSCRIPT" | awk '{ print $1 }'
)"
if [ "$observed_boot_transcript_sha256" != \
        "$EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256" ]; then
    echo "ERROR: recovery boot transcript differs from the reviewed digest" >&2
    exit 1
fi
transcript_runtime_values="$(python3 - \
    "$RECOVERY_BOOT_TRANSCRIPT" \
    "$SERIAL" \
    "$EXPECTED_RECOVERY_IMAGE_SHA256" \
    "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" \
    "$EXPECTED_READER_HELPER_SHA256" \
    "$EXPECTED_RECOVERY_BOOT_WRAPPER_SHA256" \
    "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256" \
    "$EXPECTED_PRODUCT" \
    "$EXPECTED_ADB_PATH" \
    "$EXPECTED_ADB_SHA256" \
    "$EXPECTED_FASTBOOT_PATH" \
    "$EXPECTED_FASTBOOT_SHA256" \
    "$EXPECTED_COLLECTOR_PATH" \
    "$EXPECTED_COLLECTOR_SHA256" \
    "$EXPECTED_PARSER_PATH" \
    "$EXPECTED_PARSER_SHA256" \
    "$EXPECTED_CURRENT_SLOT" <<'PY'
import base64
import binascii
import datetime
import pathlib
import re
import sys

raw = pathlib.Path(sys.argv[1]).read_bytes()
if not raw.endswith(b"\n") or b"\0" in raw or b"\r" in raw:
    raise SystemExit("recovery boot transcript must be LF-terminated without NUL/CR")
try:
    lines = raw.decode("ascii").splitlines()
except UnicodeDecodeError as error:
    raise SystemExit("recovery boot transcript must be ASCII") from error
keys = [
    "wrapper_sha256",
    "authorization_capsule_sha256",
    "serial",
    "product",
    "current_slot",
    "recovery_image_sha256",
    "runtime_identity_sha256",
    "reader_helper_sha256",
    "adb_path",
    "adb_sha256",
    "fastboot_path",
    "fastboot_sha256",
    "collector_path",
    "collector_sha256",
    "parser_path",
    "parser_sha256",
    "transport_execution",
    "transport_environment",
    "adb_server_endpoint",
    "adb_server_port",
    "adb_server_binary_execution",
    "adb_server_process_id",
    "adb_server_start_operation",
    "adb_server_ready",
    "adb_server_stdout_base64",
    "adb_server_stderr_base64",
    "adb_server_kill_operation",
    "adb_server_kill_exit_status",
    "adb_server_kill_stdout_base64",
    "adb_server_kill_stderr_base64",
    "adb_server_exit_status",
    "adb_server_terminated",
    "ambient_adb_server_used",
    "temporary_boot_only",
    "started_utc",
    "finished_utc",
    "fastboot_getvar_operation",
    "fastboot_getvar_exit_status",
    "fastboot_getvar_stdout_base64",
    "fastboot_getvar_stderr_base64",
    "fastboot_current_slot_operation",
    "fastboot_current_slot_exit_status",
    "fastboot_current_slot_stdout_base64",
    "fastboot_current_slot_stderr_base64",
    "fastboot_boot_operation",
    "fastboot_boot_exit_status",
    "fastboot_boot_stdout_base64",
    "fastboot_boot_stderr_base64",
    "adb_get_state_operation",
    "adb_get_state_exit_status",
    "adb_get_state_stdout_base64",
    "adb_get_state_stderr_base64",
    "recovery_boot_id_operation",
    "recovery_boot_id_exit_status",
    "recovery_boot_id_stdout_base64",
    "recovery_boot_id_stderr_base64",
    "transcript_complete",
]
if len(lines) != len(keys) + 1 or lines[0] != "stock-kmi-recovery-boot-transcript-v1":
    raise SystemExit("recovery boot transcript has the wrong exact line count/header")
values = {}
for number, (line, expected_key) in enumerate(zip(lines[1:], keys), 2):
    if "=" not in line:
        raise SystemExit(f"recovery boot transcript line {number} lacks '='")
    key, value = line.split("=", 1)
    if key != expected_key:
        raise SystemExit(f"recovery boot transcript line {number} has the wrong key/order")
    values[key] = value

expected = {
    "wrapper_sha256": sys.argv[6],
    "authorization_capsule_sha256": sys.argv[7],
    "serial": sys.argv[2],
    "product": sys.argv[8],
    "current_slot": sys.argv[17],
    "recovery_image_sha256": sys.argv[3],
    "runtime_identity_sha256": sys.argv[4],
    "reader_helper_sha256": sys.argv[5],
    "adb_path": sys.argv[9],
    "adb_sha256": sys.argv[10],
    "fastboot_path": sys.argv[11],
    "fastboot_sha256": sys.argv[12],
    "collector_path": sys.argv[13],
    "collector_sha256": sys.argv[14],
    "parser_path": sys.argv[15],
    "parser_sha256": sys.argv[16],
    "transport_execution": "private_snapshots_private_adb_server",
    "transport_environment": "explicit_minimal_private_home",
    "adb_server_binary_execution": "reviewed_private_snapshot",
    "adb_server_start_operation": "nodaemon:server",
    "adb_server_ready": "yes",
    "adb_server_kill_operation": "kill-server",
    "adb_server_kill_exit_status": "0",
    "adb_server_exit_status": "0",
    "adb_server_terminated": "yes",
    "ambient_adb_server_used": "no",
    "temporary_boot_only": "yes",
    "fastboot_getvar_operation": "getvar:product",
    "fastboot_getvar_exit_status": "0",
    "fastboot_current_slot_operation": "getvar:current-slot",
    "fastboot_current_slot_exit_status": "0",
    "fastboot_boot_operation": "boot",
    "fastboot_boot_exit_status": "0",
    "adb_get_state_operation": "private-server:get-state",
    "adb_get_state_exit_status": "0",
    "recovery_boot_id_operation": "private-server:exec-out:cat:/proc/sys/kernel/random/boot_id",
    "recovery_boot_id_exit_status": "0",
    "transcript_complete": "yes",
}
for key, expected_value in expected.items():
    if values[key] != expected_value:
        raise SystemExit(f"recovery boot transcript {key} differs from reviewed input")

timestamp_pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
timestamps = []
for key in ("started_utc", "finished_utc"):
    value = values[key]
    if re.fullmatch(timestamp_pattern, value) is None:
        raise SystemExit(f"recovery boot transcript {key} is noncanonical")
    try:
        timestamps.append(datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ"))
    except ValueError as error:
        raise SystemExit(f"recovery boot transcript {key} is invalid") from error
if timestamps[1] < timestamps[0]:
    raise SystemExit("recovery boot transcript timestamps are reversed")

endpoint_match = re.fullmatch(
    r"tcp:127\.0\.0\.1:([1-9][0-9]{3,4})",
    values["adb_server_endpoint"],
)
if endpoint_match is None:
    raise SystemExit("recovery boot transcript private adb endpoint is noncanonical")
port = int(endpoint_match.group(1), 10)
if (
    port < 1024
    or port > 65535
    or port == 5037
    or values["adb_server_port"] != str(port)
):
    raise SystemExit("recovery boot transcript uses an ambient or invalid adb port")
if re.fullmatch(r"[1-9][0-9]{0,9}", values["adb_server_process_id"]) is None:
    raise SystemExit("recovery boot transcript adb server pid is noncanonical")

decoded = {}
for key in (
    "adb_server_stdout_base64",
    "adb_server_stderr_base64",
    "adb_server_kill_stdout_base64",
    "adb_server_kill_stderr_base64",
    "fastboot_getvar_stdout_base64",
    "fastboot_getvar_stderr_base64",
    "fastboot_current_slot_stdout_base64",
    "fastboot_current_slot_stderr_base64",
    "fastboot_boot_stdout_base64",
    "fastboot_boot_stderr_base64",
    "adb_get_state_stdout_base64",
    "adb_get_state_stderr_base64",
    "recovery_boot_id_stdout_base64",
    "recovery_boot_id_stderr_base64",
):
    value = values[key]
    try:
        payload = base64.b64decode(value.encode("ascii"), validate=True)
    except (ValueError, binascii.Error) as error:
        raise SystemExit(f"recovery boot transcript {key} is invalid base64") from error
    if base64.b64encode(payload).decode("ascii") != value:
        raise SystemExit(f"recovery boot transcript {key} is noncanonical base64")
    if len(payload) > 1024 * 1024:
        raise SystemExit(f"recovery boot transcript {key} exceeds 1 MiB")
    decoded[key] = payload
for key in ("adb_server_stdout_base64", "adb_server_stderr_base64"):
    if len(decoded[key]) > 64 * 1024:
        raise SystemExit(f"recovery boot transcript {key} exceeds 64 KiB")
for key, payload in decoded.items():
    if key not in {"adb_server_stdout_base64", "adb_server_stderr_base64"} and len(
        payload
    ) > 32 * 1024:
        raise SystemExit(f"recovery boot transcript {key} exceeds 32 KiB")
getvar_output = (
    decoded["fastboot_getvar_stdout_base64"]
    + decoded["fastboot_getvar_stderr_base64"]
)
product_matches = re.findall(
    rb"(?:^|\n)(?:\(bootloader\) )?product: ([A-Za-z0-9._-]{1,64})(?:\r?\n|$)",
    getvar_output,
)
if product_matches != [values["product"].encode("ascii")]:
    raise SystemExit("recovery boot transcript has wrong fastboot product evidence")
slot_output = (
    decoded["fastboot_current_slot_stdout_base64"]
    + decoded["fastboot_current_slot_stderr_base64"]
)
slot_matches = re.findall(
    rb"(?:^|\n)(?:\(bootloader\) )?current-slot: ([ab])(?:\r?\n|$)",
    slot_output,
)
if [b"_" + value for value in slot_matches] != [
    values["current_slot"].encode("ascii")
]:
    raise SystemExit("recovery boot transcript has wrong fastboot slot evidence")
boot_output = (
    decoded["fastboot_boot_stdout_base64"]
    + decoded["fastboot_boot_stderr_base64"]
)
if not boot_output:
    raise SystemExit("recovery boot transcript lacks fastboot boot evidence")
if decoded["adb_get_state_stdout_base64"] != b"device\n":
    raise SystemExit("recovery boot transcript lacks the exact adb device end-state")
boot_id = decoded["recovery_boot_id_stdout_base64"]
if re.fullmatch(
    rb"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\n",
    boot_id,
) is None:
    raise SystemExit("recovery boot transcript has a noncanonical boot_id")
print(
    "\t".join(
        (
            boot_id[:-1].decode("ascii"),
            values["adb_server_endpoint"],
            values["adb_server_port"],
        )
    )
)
PY
)"
IFS=$'\t' read -r \
    EXPECTED_RECOVERY_BOOT_ID \
    TRANSCRIPT_ADB_SERVER_ENDPOINT \
    TRANSCRIPT_ADB_SERVER_PORT \
    <<<"$transcript_runtime_values"

# @ref LLP 0137#stock-kmi-kernel-module-contract — collection uses a fresh
# foreground server spawned from the private, digest-checked adb snapshot.
# Explicit -H/-P selectors on every client call exclude ambient tcp:5037.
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
printf '%s\n' "$ADB_SERVER_ENDPOINT" \
    >"$OUTPUT_DIR/collection-adb-server.endpoint.txt"
printf '%s\n' "$ADB_SERVER_PORT" \
    >"$OUTPUT_DIR/collection-adb-server.port.txt"
printf '%s\n' "$EXPECTED_ADB_SHA256" \
    >"$OUTPUT_DIR/collection-adb-server.binary-sha256.txt"
python3 - \
    "$COLLECTION_ADB" \
    "$ADB_SERVER_ENDPOINT" \
    "$TRANSPORT_PRIVATE_HOME" \
    "$TRANSPORT_PRIVATE_TMPDIR" \
    "$OUTPUT_DIR/collection-adb-server.stdout.txt" \
    "$OUTPUT_DIR/collection-adb-server.stderr.txt" <<'PY' &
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
printf '%s\n' "$ADB_SERVER_PID" \
    >"$OUTPUT_DIR/collection-adb-server.pid.txt"
if ! kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
    echo "ERROR: private collection adb server failed before readiness" >&2
    exit 1
fi

adb_cmd=(
    "$COLLECTION_ADB"
    -H "$ADB_SERVER_HOST"
    -P "$ADB_SERVER_PORT"
    -s "$SERIAL"
)
adb_ready=0
for ((adb_attempt = 1; adb_attempt <= 30; adb_attempt++)); do
    if ! kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
        break
    fi
    adb_get_state_status=0
    ADB_SERVER_SOCKET="$ADB_SERVER_ENDPOINT" \
        capture_bounded 64 "${adb_cmd[@]}" get-state \
        >"$OUTPUT_DIR/collection-adb-get-state.txt" \
        2>"$OUTPUT_DIR/collection-adb-get-state.stderr.txt" ||
        adb_get_state_status=$?
    if [ "$adb_get_state_status" -eq 0 ] &&
            [ "$(<"$OUTPUT_DIR/collection-adb-get-state.txt")" = "device" ] &&
            kill -0 "$ADB_SERVER_PID" 2>/dev/null; then
        adb_ready=1
        break
    fi
    sleep 1
done
printf '%s\n' "${adb_get_state_status:-1}" \
    >"$OUTPUT_DIR/collection-adb-get-state.status.txt"
if [ "$adb_ready" -ne 1 ]; then
    echo "ERROR: serial-pinned recovery reader is not in adb device state" >&2
    exit 1
fi
ADB_SERVER_SOCKET="$ADB_SERVER_ENDPOINT" capture_bounded 64 \
    "${adb_cmd[@]}" exec-out cat /proc/sys/kernel/random/boot_id \
    >"$OUTPUT_DIR/recovery-boot-id.txt"
if ! python3 - \
        "$OUTPUT_DIR/recovery-boot-id.txt" \
        "$EXPECTED_RECOVERY_BOOT_ID" <<'PY'
import pathlib
import sys

observed = pathlib.Path(sys.argv[1]).read_bytes()
expected = (sys.argv[2] + "\n").encode("ascii")
if observed != expected:
    raise SystemExit("running recovery boot_id differs from temporary-boot transcript")
PY
then
    echo "ERROR: recovery boot transcript is stale or belongs to another boot" >&2
    exit 1
fi
# @ref LLP 0137#stock-kmi-kernel-module-contract — prove the recovery reader
# is already no-module and autoload-disabled before executing any helper or
# collecting any other remote evidence.
capture_bounded 1048576 "${adb_cmd[@]}" shell cat /proc/modules \
    >"$OUTPUT_DIR/proc-modules.txt"
capture_bounded 4096 "${adb_cmd[@]}" shell cat /proc/sys/kernel/modprobe \
    >"$OUTPUT_DIR/kernel-modprobe.txt"
capture_bounded 4096 "${adb_cmd[@]}" shell cat /proc/sys/kernel/modules_disabled \
    >"$OUTPUT_DIR/kernel-modules-disabled.txt"
if [ -s "$OUTPUT_DIR/proc-modules.txt" ]; then
    echo "ERROR: recovery reader loaded modules; rejected-closure independence is unproved" >&2
    exit 1
fi
if ! python3 - \
        "$OUTPUT_DIR/kernel-modprobe.txt" \
        "$OUTPUT_DIR/kernel-modules-disabled.txt" <<'PY'
import pathlib
import sys

if pathlib.Path(sys.argv[1]).read_bytes() != b"\n":
    raise SystemExit("recovery kernel.modprobe is not exactly empty")
if pathlib.Path(sys.argv[2]).read_bytes() != b"1\n":
    raise SystemExit("recovery kernel.modules_disabled is not exactly one")
PY
then
    echo "ERROR: recovery kernel did not irreversibly disable module loading" >&2
    exit 1
fi

runtime_identity_status=0
capture_bounded 65 "${adb_cmd[@]}" exec-out cat "$RECOVERY_RUNTIME_IDENTITY_PATH" \
    >"$OUTPUT_DIR/recovery-runtime-identity.txt" \
    2>"$OUTPUT_DIR/recovery-runtime-identity.stderr.txt" ||
    runtime_identity_status=$?
printf '%s\n' "$runtime_identity_status" \
    >"$OUTPUT_DIR/recovery-runtime-identity.status.txt"
if [ "$runtime_identity_status" -ne 0 ] ||
        ! python3 - \
            "$OUTPUT_DIR/recovery-runtime-identity.txt" \
            "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" <<'PY'
import pathlib
import sys

observed = pathlib.Path(sys.argv[1]).read_bytes()
expected = (sys.argv[2] + "\n").encode("ascii")
if observed != expected:
    raise SystemExit(
        "recovery runtime identity must be exactly 64 lowercase hex bytes plus LF"
    )
PY
then
    echo "ERROR: recovery-reader runtime identity differs from reviewed input" >&2
    exit 1
fi

runtime_manifest_status=0
capture_bounded 65536 "${adb_cmd[@]}" exec-out cat "$RECOVERY_RUNTIME_MANIFEST_PATH" \
    >"$OUTPUT_DIR/recovery-runtime-components.manifest" \
    2>"$OUTPUT_DIR/recovery-runtime-components.stderr.txt" ||
    runtime_manifest_status=$?
printf '%s\n' "$runtime_manifest_status" \
    >"$OUTPUT_DIR/recovery-runtime-components.status.txt"
if [ "$runtime_manifest_status" -ne 0 ] ||
        ! cmp -s \
            "$RECOVERY_RUNTIME_MANIFEST" \
            "$OUTPUT_DIR/recovery-runtime-components.manifest"; then
    echo "ERROR: running recovery component manifest differs from reviewed bytes" >&2
    exit 1
fi

helper_capture_status=0
capture_bounded 16777216 "${adb_cmd[@]}" exec-out cat "$READER_HELPER" \
    >"$OUTPUT_DIR/expose-emergency-record-reader" \
    2>"$OUTPUT_DIR/reader-helper-capture.stderr.txt" ||
    helper_capture_status=$?
printf '%s\n' "$helper_capture_status" \
    >"$OUTPUT_DIR/reader-helper-capture.status.txt"
if [ "$helper_capture_status" -ne 0 ] ||
        ! python3 - \
            "$OUTPUT_DIR/expose-emergency-record-reader" \
            "$EXPECTED_READER_HELPER_SHA256" <<'PY'
import hashlib
import pathlib
import sys

observed = hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest()
if observed != sys.argv[2]:
    raise SystemExit("reader helper binary SHA-256 mismatch")
PY
then
    echo "ERROR: recovery-reader helper differs from reviewed input" >&2
    exit 1
fi

helper_identity_status=0
capture_bounded 65 "${adb_cmd[@]}" exec-out "$READER_HELPER" --identity \
    >"$OUTPUT_DIR/reader-helper-identity.txt" \
    2>"$OUTPUT_DIR/reader-helper-identity.stderr.txt" ||
    helper_identity_status=$?
printf '%s\n' "$helper_identity_status" \
    >"$OUTPUT_DIR/reader-helper-identity.status.txt"
if [ "$helper_identity_status" -ne 0 ] ||
        ! python3 - \
            "$OUTPUT_DIR/reader-helper-identity.txt" \
            "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" <<'PY'
import pathlib
import sys

observed = pathlib.Path(sys.argv[1]).read_bytes()
expected = (sys.argv[2] + "\n").encode("ascii")
if observed != expected:
    raise SystemExit(
        "reader helper identity must be exactly the reviewed runtime SHA plus LF"
    )
PY
then
    echo "ERROR: reader helper is not bound to the reviewed recovery runtime" >&2
    exit 1
fi

capture_bounded 4096 "${adb_cmd[@]}" shell uname -a >"$OUTPUT_DIR/uname.txt"
capture_bounded 65536 "${adb_cmd[@]}" shell cat /proc/cmdline >"$OUTPUT_DIR/proc-cmdline.txt"
capture_bounded 4096 "${adb_cmd[@]}" shell ls -l "$DEVICE_PATH" >"$OUTPUT_DIR/device-node.txt"
# @ref LLP 0137#stock-kmi-kernel-module-contract — bind sysfs evidence to
# the actual character-device tuple before the reviewed same-fd reader opens it.
capture_bounded 128 "${adb_cmd[@]}" exec-out stat -c '%t:%T' "$DEVICE_PATH" \
    >"$OUTPUT_DIR/device-rdev-before.txt"
if ! python3 - \
        "$OUTPUT_DIR/device-rdev-before.txt" \
        "$EXPECTED_MAJOR" \
        "$EXPECTED_MINOR" <<'PY'
import pathlib
import re
import sys

raw = pathlib.Path(sys.argv[1]).read_bytes()
if re.fullmatch(rb"(?:0|[1-9a-f][0-9a-f]*):(?:0|[1-9a-f][0-9a-f]*)\n", raw) is None:
    raise SystemExit("device rdev is not one canonical lowercase hexadecimal tuple")
major_hex, minor_hex = raw[:-1].decode("ascii").split(":", 1)
if int(major_hex, 16) != int(sys.argv[2], 10) or int(minor_hex, 16) != int(
    sys.argv[3], 10
):
    raise SystemExit("device-node rdev differs from reviewed major/minor")
PY
then
    echo "ERROR: emergency-record device node has the wrong rdev" >&2
    exit 1
fi
capture_bounded 4096 "${adb_cmd[@]}" shell readlink "$SYSFS_PATH" >"$OUTPUT_DIR/sysfs/link.txt"
capture_bounded 16384 "${adb_cmd[@]}" shell cat "$SYSFS_PATH/uevent" >"$OUTPUT_DIR/sysfs/uevent.txt"

for attribute in \
    format \
    physical_address \
    region_size \
    slot_size \
    max_payload \
    provisioning_sha256 \
    record_count \
    poisoned \
    first_bad_slot; do
    capture_bounded 1024 "${adb_cmd[@]}" shell cat "$SYSFS_PATH/$attribute" \
        >"$OUTPUT_DIR/sysfs/$attribute.txt"
done

python3 "$PARSER" \
    --sysfs-directory "$OUTPUT_DIR/sysfs" \
    --major "$EXPECTED_MAJOR" \
    --minor "$EXPECTED_MINOR" \
    --expected-provisioning-sha256 "$EXPECTED_PROVISIONING_SHA256" \
    >"$OUTPUT_DIR/sysfs-identity.json"
observed_sysfs_identity="$(
    python3 - "$OUTPUT_DIR/sysfs-identity.json" <<'PY'
import json
import pathlib
import sys

print(
    json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))[
        "sysfs_identity_sha256"
    ]
)
PY
)"
if [ "$observed_sysfs_identity" != "$EXPECTED_SYSFS_IDENTITY_SHA256" ]; then
    echo "ERROR: recovery driver sysfs identity differs from reviewed input" >&2
    exit 1
fi

if ! python3 - \
        "$OUTPUT_DIR/sysfs" \
        "$EXPECTED_PROVISIONING_SHA256" \
        "$EXPECTED_PHYSICAL_ADDRESS" \
        "$EXPECTED_REGION_SIZE_DECIMAL" <<'PY'
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1])
expected = {
    "format.txt": b"stock-kmi-emergency-record-v1\n",
    "physical_address.txt": f"{sys.argv[3]}\n".encode("ascii"),
    "region_size.txt": f"{sys.argv[4]}\n".encode("ascii"),
    "slot_size.txt": b"1024\n",
    "max_payload.txt": b"512\n",
    "provisioning_sha256.txt": f"{sys.argv[2]}\n".encode("ascii"),
    "poisoned.txt": b"0\n",
    "first_bad_slot.txt": b"0\n",
}
for name, value in expected.items():
    if (root / name).read_bytes() != value:
        raise SystemExit(f"noncanonical or mismatched sysfs attribute: {name}")
count = (root / "record_count.txt").read_bytes()
if re.fullmatch(rb"(?:0|[1-9][0-9]*)\n", count) is None:
    raise SystemExit("noncanonical sysfs record_count")
if int(count[:-1], 10) > int(sys.argv[4], 10) // 1024:
    raise SystemExit("sysfs record_count exceeds region geometry")
PY
then
    echo "ERROR: recovery driver sysfs state differs from reviewed input" >&2
    exit 1
fi
expected_cmdline_token="expose_emergency_record=$EXPECTED_PHYSICAL_ADDRESS,$EXPECTED_REGION_SIZE,$EXPECTED_PROVISIONING_SHA256"
if ! python3 - "$OUTPUT_DIR/proc-cmdline.txt" "$expected_cmdline_token" <<'PY'
import pathlib
import sys

raw = pathlib.Path(sys.argv[1]).read_bytes()
if b"\x00" in raw or b"\r" in raw:
    raise SystemExit("malformed /proc/cmdline")
tokens = raw.decode("ascii").strip().split()
matches = [token for token in tokens if token.startswith("expose_emergency_record=")]
if matches != [sys.argv[2]]:
    raise SystemExit("recovery cmdline has missing, duplicate, or wrong emergency-record pin")
PY
then
    echo "ERROR: recovery reader did not boot with the exact reviewed range token" >&2
    exit 1
fi
RAW_REGION="$OUTPUT_DIR/emergency-record.raw"
reader_status=0
# @ref LLP 0137#stock-kmi-kernel-module-contract — pathname stat followed by
# pathname cat has a substitution window. The reviewed recovery helper opens
# once, fstats that fd, checks S_ISCHR plus exact dev_t, and streams that fd.
capture_bounded "$EXPECTED_REGION_SIZE_DECIMAL" \
    "${adb_cmd[@]}" exec-out "$READER_HELPER" \
    --device "$DEVICE_PATH" \
    --major "$EXPECTED_MAJOR" \
    --minor "$EXPECTED_MINOR" \
    --size "$EXPECTED_REGION_SIZE_DECIMAL" \
    >"$RAW_REGION" \
    2>"$OUTPUT_DIR/reader-helper-read.stderr.txt" ||
    reader_status=$?
printf '%s\n' "$reader_status" >"$OUTPUT_DIR/reader-helper-read.status.txt"
if [ "$reader_status" -ne 0 ]; then
    echo "ERROR: same-fd emergency-record helper read failed" >&2
    exit 1
fi
capture_bounded 128 "${adb_cmd[@]}" exec-out stat -c '%t:%T' "$DEVICE_PATH" \
    >"$OUTPUT_DIR/device-rdev-after.txt"
if ! cmp -s \
        "$OUTPUT_DIR/device-rdev-before.txt" \
        "$OUTPUT_DIR/device-rdev-after.txt"; then
    echo "ERROR: emergency-record device rdev changed during collection" >&2
    exit 1
fi
capture_bounded 16777216 "${adb_cmd[@]}" exec-out cat "$READER_HELPER" \
    >"$OUTPUT_DIR/expose-emergency-record-reader.after" \
    2>"$OUTPUT_DIR/reader-helper-recapture.stderr.txt"
if ! cmp -s \
        "$OUTPUT_DIR/expose-emergency-record-reader" \
        "$OUTPUT_DIR/expose-emergency-record-reader.after"; then
    echo "ERROR: recovery-reader helper changed during collection" >&2
    exit 1
fi
capture_bounded 65 "${adb_cmd[@]}" exec-out "$READER_HELPER" --identity \
    >"$OUTPUT_DIR/reader-helper-identity.after.txt" \
    2>"$OUTPUT_DIR/reader-helper-identity.after.stderr.txt"
if ! cmp -s \
        "$OUTPUT_DIR/reader-helper-identity.txt" \
        "$OUTPUT_DIR/reader-helper-identity.after.txt"; then
    echo "ERROR: recovery-reader helper identity changed during collection" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR/sysfs-after"
chmod 0700 "$OUTPUT_DIR/sysfs-after"
capture_bounded 4096 "${adb_cmd[@]}" shell readlink "$SYSFS_PATH" \
    >"$OUTPUT_DIR/sysfs-after/link.txt"
capture_bounded 16384 "${adb_cmd[@]}" shell cat "$SYSFS_PATH/uevent" \
    >"$OUTPUT_DIR/sysfs-after/uevent.txt"
for attribute in \
    format \
    physical_address \
    region_size \
    slot_size \
    max_payload \
    provisioning_sha256 \
    record_count \
    poisoned \
    first_bad_slot; do
    capture_bounded 1024 "${adb_cmd[@]}" shell cat "$SYSFS_PATH/$attribute" \
        >"$OUTPUT_DIR/sysfs-after/$attribute.txt"
done
for captured_name in \
    link \
    uevent \
    format \
    physical_address \
    region_size \
    slot_size \
    max_payload \
    provisioning_sha256 \
    record_count \
    poisoned \
    first_bad_slot; do
    if ! cmp -s \
            "$OUTPUT_DIR/sysfs/$captured_name.txt" \
            "$OUTPUT_DIR/sysfs-after/$captured_name.txt"; then
        echo "ERROR: recovery driver sysfs state changed during collection" >&2
        exit 1
    fi
done
python3 "$PARSER" \
    --sysfs-directory "$OUTPUT_DIR/sysfs-after" \
    --major "$EXPECTED_MAJOR" \
    --minor "$EXPECTED_MINOR" \
    --expected-provisioning-sha256 "$EXPECTED_PROVISIONING_SHA256" \
    >"$OUTPUT_DIR/sysfs-identity-after.json"
if ! cmp -s \
        "$OUTPUT_DIR/sysfs-identity.json" \
        "$OUTPUT_DIR/sysfs-identity-after.json"; then
    echo "ERROR: recovery driver sysfs identity changed during collection" >&2
    exit 1
fi
# @ref LLP 0137#stock-kmi-kernel-module-contract — the independent reader
# remains no-module and autoload-disabled through the complete retained-record
# read and re-attestation, not merely at its initial recovery baseline.
capture_bounded 1048576 "${adb_cmd[@]}" shell cat /proc/modules \
    >"$OUTPUT_DIR/proc-modules-after.txt"
capture_bounded 4096 "${adb_cmd[@]}" shell cat /proc/sys/kernel/modprobe \
    >"$OUTPUT_DIR/kernel-modprobe-after.txt"
capture_bounded 4096 "${adb_cmd[@]}" shell cat /proc/sys/kernel/modules_disabled \
    >"$OUTPUT_DIR/kernel-modules-disabled-after.txt"
capture_bounded 64 \
    "${adb_cmd[@]}" exec-out cat /proc/sys/kernel/random/boot_id \
    >"$OUTPUT_DIR/recovery-boot-id-after.txt"
if [ -s "$OUTPUT_DIR/proc-modules-after.txt" ] ||
        ! cmp -s \
            "$OUTPUT_DIR/proc-modules.txt" \
            "$OUTPUT_DIR/proc-modules-after.txt" ||
        ! cmp -s \
            "$OUTPUT_DIR/kernel-modprobe.txt" \
            "$OUTPUT_DIR/kernel-modprobe-after.txt" ||
        ! cmp -s \
            "$OUTPUT_DIR/kernel-modules-disabled.txt" \
            "$OUTPUT_DIR/kernel-modules-disabled-after.txt" ||
        ! cmp -s \
            "$OUTPUT_DIR/recovery-boot-id.txt" \
            "$OUTPUT_DIR/recovery-boot-id-after.txt"; then
    echo "ERROR: recovery boot or module/autoload state changed during collection" >&2
    exit 1
fi

collection_adb_kill_status=0
capture_bounded 65536 \
    "$COLLECTION_ADB" \
    -H "$ADB_SERVER_HOST" \
    -P "$ADB_SERVER_PORT" \
    kill-server \
    >"$OUTPUT_DIR/collection-adb-server-kill.stdout.txt" \
    2>"$OUTPUT_DIR/collection-adb-server-kill.stderr.txt" ||
    collection_adb_kill_status=$?
printf '%s\n' "$collection_adb_kill_status" \
    >"$OUTPUT_DIR/collection-adb-server-kill.status.txt"
collection_adb_server_exit_status=0
wait "$ADB_SERVER_PID" || collection_adb_server_exit_status=$?
ADB_SERVER_ACTIVE=0
printf '%s\n' "$collection_adb_server_exit_status" \
    >"$OUTPUT_DIR/collection-adb-server-exit.status.txt"
if [ "$collection_adb_kill_status" -ne 0 ] ||
        [ "$collection_adb_server_exit_status" -ne 0 ]; then
    echo "ERROR: private collection adb server did not terminate cleanly" >&2
    exit 1
fi
python3 - \
    "$OUTPUT_DIR/collection-adb-server.stdout.txt" \
    "$OUTPUT_DIR/collection-adb-server.stderr.txt" <<'PY'
import pathlib
import sys

for value in sys.argv[1:]:
    path = pathlib.Path(value)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 64 * 1024:
        raise SystemExit("private collection adb server output exceeds 64 KiB")
PY
{
    echo "stock-kmi-private-adb-server-v1"
    echo "endpoint=$ADB_SERVER_ENDPOINT"
    echo "port=$ADB_SERVER_PORT"
    echo "binary_sha256=$EXPECTED_ADB_SHA256"
    echo "binary_execution=reviewed_private_snapshot"
    echo "transport_environment=explicit_minimal_private_home"
    echo "start_operation=nodaemon:server"
    echo "ready=yes"
    echo "kill_operation=kill-server"
    echo "kill_exit_status=0"
    echo "server_exit_status=0"
    echo "terminated=yes"
    echo "ambient_adb_server_used=no"
} >"$OUTPUT_DIR/collection-adb-server.lifecycle.txt"

parser_transaction_args=(
    --expected-provisioning-sha256 "$EXPECTED_PROVISIONING_SHA256"
    --expected-nonce "$EXPECTED_NONCE"
    --expected-event "$EXPECTED_EVENT"
    --require-zero-free-slots
)
if [ "$EXPECTED_EVENT" = "failure" ]; then
    parser_transaction_args+=(
        --expected-failure-code "$EXPECTED_FAILURE_CODE"
        --expected-primary-failure-code "$EXPECTED_PRIMARY_FAILURE_CODE"
    )
fi
python3 "$PARSER" \
    "${parser_transaction_args[@]}" \
    "$RAW_REGION" >"$OUTPUT_DIR/emergency-record.json"

python3 - \
    "$RAW_REGION" \
    "$OUTPUT_DIR/emergency-record.json" \
    "$SERIAL" \
    "$EXPECTED_PROVISIONING_SHA256" \
    "$EXPECTED_NONCE" \
    "$EXPECTED_EVENT" \
    "$EXPECTED_FAILURE_CODE" \
    "$EXPECTED_PRIMARY_FAILURE_CODE" \
    "$EXPECTED_RECOVERY_IMAGE_SHA256" \
    "$EXPECTED_SYSFS_IDENTITY_SHA256" \
    "$EXPECTED_PHYSICAL_ADDRESS" \
    "$EXPECTED_REGION_SIZE" \
    "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" \
    "$EXPECTED_READER_HELPER_SHA256" \
    "$EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256" \
    "$EXPECTED_RECOVERY_BOOT_WRAPPER_SHA256" \
    "$EXPECTED_AUTHORIZATION_CAPSULE_SHA256" \
    "$EXPECTED_RECOVERY_BOOT_ID" \
    "$EXPECTED_PRODUCT" \
    "$EXPECTED_ADB_PATH" \
    "$EXPECTED_ADB_SHA256" \
    "$EXPECTED_FASTBOOT_PATH" \
    "$EXPECTED_FASTBOOT_SHA256" \
    "$EXPECTED_COLLECTOR_PATH" \
    "$EXPECTED_COLLECTOR_SHA256" \
    "$EXPECTED_PARSER_PATH" \
    "$EXPECTED_PARSER_SHA256" \
    "$EXPECTED_CURRENT_SLOT" \
    "$TRANSCRIPT_ADB_SERVER_ENDPOINT" \
    "$TRANSCRIPT_ADB_SERVER_PORT" \
    "$ADB_SERVER_ENDPOINT" \
    "$ADB_SERVER_PORT" \
    >"$OUTPUT_DIR/summary.txt" <<'PY'
import hashlib
import json
import pathlib
import sys

raw_path = pathlib.Path(sys.argv[1])
report_path = pathlib.Path(sys.argv[2])
serial = sys.argv[3]
expected = sys.argv[4]
expected_nonce = sys.argv[5]
expected_event = sys.argv[6]
expected_failure_code = sys.argv[7]
expected_primary_failure_code = sys.argv[8]
recovery_image_sha256 = sys.argv[9]
sysfs_identity_sha256 = sys.argv[10]
physical_address = sys.argv[11]
region_size = sys.argv[12]
recovery_runtime_identity_sha256 = sys.argv[13]
reader_helper_sha256 = sys.argv[14]
recovery_boot_transcript_sha256 = sys.argv[15]
recovery_boot_wrapper_sha256 = sys.argv[16]
authorization_capsule_sha256 = sys.argv[17]
recovery_boot_id = sys.argv[18]
product = sys.argv[19]
adb_path = sys.argv[20]
adb_sha256 = sys.argv[21]
fastboot_path = sys.argv[22]
fastboot_sha256 = sys.argv[23]
collector_path = sys.argv[24]
collector_sha256 = sys.argv[25]
parser_path = sys.argv[26]
parser_sha256 = sys.argv[27]
current_slot = sys.argv[28]
transcript_adb_server_endpoint = sys.argv[29]
transcript_adb_server_port = sys.argv[30]
collection_adb_server_endpoint = sys.argv[31]
collection_adb_server_port = sys.argv[32]
raw = raw_path.read_bytes()
report = json.loads(report_path.read_text(encoding="utf-8"))
if report["region_sha256"] != hashlib.sha256(raw).hexdigest():
    raise SystemExit("parser report/raw digest mismatch")
if len(raw) != int(region_size, 16):
    raise SystemExit("reader helper returned the wrong region byte count")
sysfs_count = pathlib.Path(report_path.parent / "sysfs/record_count.txt").read_text().strip()
if not sysfs_count.isdecimal() or int(sysfs_count) != report["record_count"]:
    raise SystemExit("sysfs/parser record count mismatch")
match = report.get("transaction_match")
if not isinstance(match, dict):
    raise SystemExit("strict transaction matcher result is missing")
if (
    match.get("format") != "stock-kmi-transaction-match-v1"
    or match.get("nonce") != expected_nonce
    or match.get("sink") != 1
    or match.get("same_nonce_record_count") != 2
    or match.get("terminal_event") != expected_event
):
    raise SystemExit("strict transaction matcher result differs from reviewed inputs")
terminal = match.get("terminal")
if not isinstance(terminal, dict):
    raise SystemExit("strict transaction matcher terminal is missing")
if expected_event == "failure" and (
    terminal.get("code") != expected_failure_code
    or terminal.get("primary") != expected_primary_failure_code
):
    raise SystemExit("strict failure terminal differs from reviewed failure")
sequences = [match.get("preflight_sequence"), match.get("terminal_sequence")]
if (
    any(not isinstance(sequence, int) or isinstance(sequence, bool) for sequence in sequences)
    or sequences[0] >= sequences[1]
):
    raise SystemExit("strict transaction sequence result is invalid")
print("stock_kmi_emergency_record_capture_v1")
print(f"serial={serial}")
print(f"device_path=/dev/expose-emergency-record")
print(f"provisioning_sha256={expected}")
print(f"physical_address={physical_address}")
print(f"expected_region_size={region_size}")
print(f"recovery_image_sha256={recovery_image_sha256}")
print(f"recovery_runtime_identity_sha256={recovery_runtime_identity_sha256}")
print(f"reader_helper_sha256={reader_helper_sha256}")
print(f"recovery_boot_transcript_sha256={recovery_boot_transcript_sha256}")
print(f"recovery_boot_wrapper_sha256={recovery_boot_wrapper_sha256}")
print(f"authorization_capsule_sha256={authorization_capsule_sha256}")
print(f"recovery_boot_id={recovery_boot_id}")
print(f"product={product}")
print(f"current_slot={current_slot}")
print(f"adb_path={adb_path}")
print(f"adb_sha256={adb_sha256}")
print(f"fastboot_path={fastboot_path}")
print(f"fastboot_sha256={fastboot_sha256}")
print(f"collector_path={collector_path}")
print(f"collector_sha256={collector_sha256}")
print(f"parser_path={parser_path}")
print(f"parser_sha256={parser_sha256}")
print(f"temporary_boot_adb_server_endpoint={transcript_adb_server_endpoint}")
print(f"temporary_boot_adb_server_port={transcript_adb_server_port}")
print(f"collection_adb_server_endpoint={collection_adb_server_endpoint}")
print(f"collection_adb_server_port={collection_adb_server_port}")
print("transport_environment=explicit_minimal_private_home")
print("ambient_adb_server_used=no")
print(f"sysfs_identity_sha256={sysfs_identity_sha256}")
print(f"region_size={len(raw)}")
print(f"region_sha256={report['region_sha256']}")
print(f"record_count={report['record_count']}")
print(f"matched_event={expected_event}")
print(f"matched_nonce={expected_nonce}")
print(f"matched_failure_code={expected_failure_code or 'none'}")
print(f"matched_primary_failure_code={expected_primary_failure_code or 'none'}")
print(f"matched_preflight_sequence={sequences[0]}")
print(f"matched_terminal_sequence={sequences[1]}")
print(f"poisoned_sysfs={pathlib.Path(report_path.parent / 'sysfs/poisoned.txt').read_text().strip()}")
PY

if [ "$(sha256sum "$RECOVERY_IMAGE" | awk '{ print $1 }')" != \
        "$EXPECTED_RECOVERY_IMAGE_SHA256" ] ||
        [ "$(sha256sum "$RECOVERY_RUNTIME_MANIFEST" | awk '{ print $1 }')" != \
            "$EXPECTED_RECOVERY_RUNTIME_IDENTITY_SHA256" ] ||
        [ "$(sha256sum "$RECOVERY_BOOT_TRANSCRIPT" | awk '{ print $1 }')" != \
            "$EXPECTED_RECOVERY_BOOT_TRANSCRIPT_SHA256" ] ||
        [ "$(sha256sum "$OUTPUT_DIR/expose-emergency-record-reader" |
            awk '{ print $1 }')" != "$EXPECTED_READER_HELPER_SHA256" ] ||
        [ "$(sha256sum "$OBSERVED_ADB_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_ADB_SHA256" ] ||
        [ "$(sha256sum "$COLLECTION_ADB" | awk '{ print $1 }')" != \
            "$EXPECTED_ADB_SHA256" ] ||
        [ "$(sha256sum "$OBSERVED_FASTBOOT_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$COLLECTION_FASTBOOT" | awk '{ print $1 }')" != \
            "$EXPECTED_FASTBOOT_SHA256" ] ||
        [ "$(sha256sum "$COLLECTOR_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_COLLECTOR_SHA256" ] ||
        [ "$(sha256sum "$COLLECTION_COLLECTOR" | awk '{ print $1 }')" != \
            "$EXPECTED_COLLECTOR_SHA256" ] ||
        [ "$(sha256sum "$PARSER_SOURCE_PATH" | awk '{ print $1 }')" != \
            "$EXPECTED_PARSER_SHA256" ] ||
        [ "$(sha256sum "$PARSER" | awk '{ print $1 }')" != \
            "$EXPECTED_PARSER_SHA256" ] ||
        ! cmp -s \
            "$RECOVERY_RUNTIME_MANIFEST" \
            "$OUTPUT_DIR/recovery-runtime-components.manifest" ||
        ! cmp -s \
            "$OUTPUT_DIR/expose-emergency-record-reader" \
            "$OUTPUT_DIR/expose-emergency-record-reader.after"; then
    echo "ERROR: snapshotted or running recovery evidence changed during collection" >&2
    exit 1
fi

python3 - "$OUTPUT_DIR" >"$OUTPUT_DIR/sha256sums.txt" <<'PY'
import hashlib
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
for path in sorted(root.rglob("*")):
    if path.name == "sha256sums.txt":
        continue
    if path.is_symlink():
        raise SystemExit(f"unexpected symlink in evidence tree: {path}")
    if not path.is_file():
        continue
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    print(f"{digest}  {path.relative_to(root).as_posix()}")
PY

sha256_manifest_sha256="$(
    sha256sum "$OUTPUT_DIR/sha256sums.txt" | awk '{ print $1 }'
)"
{
    echo "stock-kmi-emergency-record-collection-complete-v1"
    echo "sha256sums_sha256=$sha256_manifest_sha256"
} >"$OUTPUT_DIR/collection.complete"
chmod 0400 "$OUTPUT_DIR/collection.complete"

echo "Saved stock-KMI emergency-record evidence: $OUTPUT_DIR"
