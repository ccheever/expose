#!/bin/bash
# Serial-pinned, no-dial N-CLEAR IMS bootstrap diagnostic.
#
# The temporary image contains no valid dial target and returns before its sole
# Voice Dial request. ACM bytes cross only a volatile FIFO into the exact
# admitted aggregate reducer; raw QMI/stage-0 output is never stored.

set -euo pipefail
export LC_ALL=C
umask 077
ulimit -c 0

SERIAL="00339362A001843"
USB_PORT="3-1"
STAGE0_USB_VENDOR="1d6b"
STAGE0_USB_PRODUCT_ID="0104"
STAGE0_USB_BCD_DEVICE="0001"
STAGE0_USB_MANUFACTURER="Expose OS"
STAGE0_USB_PRODUCT="Expose Stage0 Console"
STAGE0_USB_SERIAL="expose-stage0-clear"
PRODUCT="FroggerPro"
MODEL="A069P"
BUILD="2601281407"
SLOT_SUFFIX="_a"
FINGERPRINT="Nothing/FroggerPro/FroggerPro:16/BQ2A.250913.001-BP2A.250605.031.A3/2601281407:user/release-keys"
RUN_ROOT="${RUN_ROOT:-/home/ccheever/n-clear-rung17b-ims-diagnostic}"
BOOT_IMAGE="$RUN_ROOT/boot.img"
BUILD_IDENTITY="$RUN_ROOT/rung17-build-identity.txt"
INTEGRATION_INPUTS="$RUN_ROOT/integration-inputs.sha256"
QMI_BINARY="$RUN_ROOT/expose-qmi-cellular"
QMI_SOURCE="$RUN_ROOT/expose-qmi-cellular.c"
PAYLOAD="$RUN_ROOT/expose-rung17b-n-clear-ims-diagnostic-target.rc"
BUILDER="$RUN_ROOT/build-nothing-phone-nclear-rung17-cellular-probe-from-acm163.sh"
REDUCER="$RUN_ROOT/reduce_nclear_native_ims.py"
ADMISSION_TOOL="$RUN_ROOT/nclear_ims_admission.py"
KERNEL_MANIFEST="$RUN_ROOT/kernel-manifest.txt"
BUILTIN_INITRAMFS_MANIFEST="$RUN_ROOT/builtin-initramfs.manifest"
ADMISSION="$RUN_ROOT/diagnostic-admission.json"
EXPECTED_ADMISSION_SHA256="${EXPECTED_ADMISSION_SHA256:-}"
EXPECTED_STOCK_KERNEL_SHA256="${EXPECTED_STOCK_KERNEL_SHA256:-}"
EXPECTED_EXPERIMENT="${EXPECTED_EXPERIMENT:-disabled-baseline}"
LOCK_PATH="/home/ccheever/n-clear-phone.lock"
PYTHON_BIN="/usr/bin/python3"
PYTHON_LAUNCH=(
    /usr/bin/env -i LC_ALL=C PATH=/usr/bin:/bin PYTHONDONTWRITEBYTECODE=1
    "$PYTHON_BIN" -I -S
)
CAPTURE_SECONDS="${CAPTURE_SECONDS:-600}"
RESTORE_SECONDS=600
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EVIDENCE_ROOT=""
FIFO_PATH=""
ACM_PID=""
REDUCER_PID=""
TEMP_BOOT=0
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""

die() { echo "ERROR: $*" >&2; exit 1; }
is_sha256() { [[ "$1" =~ ^[0-9a-f]{64}$ ]]; }
sha256_file() { sha256sum -- "$1" | awk 'NR == 1 { print $1 }'; }
adb_host() { timeout 15 adb "$@"; }
fastboot_host() { timeout 15 fastboot "$@"; }

usb_attribute_matches() {
    local path="$1" expected="$2"
    [ -f "$path" ] && cmp -s -- "$path" <(printf '%s\n' "$expected")
}

usb_sysfs_matches() {
    usb_attribute_matches "/sys/bus/usb/devices/$USB_PORT/serial" "$SERIAL"
}

stage0_usb_descriptor_matches() {
    local root="$1"
    usb_attribute_matches "$root/idVendor" "$STAGE0_USB_VENDOR" &&
        usb_attribute_matches "$root/idProduct" "$STAGE0_USB_PRODUCT_ID" &&
        usb_attribute_matches "$root/bcdDevice" "$STAGE0_USB_BCD_DEVICE" &&
        usb_attribute_matches "$root/manufacturer" "$STAGE0_USB_MANUFACTURER" &&
        usb_attribute_matches "$root/product" "$STAGE0_USB_PRODUCT" &&
        usb_attribute_matches "$root/serial" "$STAGE0_USB_SERIAL"
}

stage0_usb_matches() {
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone — the temporary
    # gadget changes serial, so bind its complete descriptor to N-CLEAR's port.
    stage0_usb_descriptor_matches "/sys/bus/usb/devices/$USB_PORT"
}

adb_usb_matches() {
    local listing
    listing="$(adb_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        $1 == serial {
            count++
            state = $2
            for (i = 3; i <= NF; i++) if ($i == usb) port = 1
        }
        END { exit !(count == 1 && state == "device" && port == 1) }
    ' && usb_sysfs_matches
}

fastboot_listing_matches() {
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone — bind both
    # fastboot output layouts to the one admitted serial and physical USB port.
    awk -v serial="$SERIAL" -v usb="usb:$USB_PORT" '
        target_complete {
            if (NF == 1 && $1 ~ /^usb:/) bad = 1
            target_complete = 0
        }
        target_pending {
            if (NF == 1 && $1 == usb) {
                matches++
                target_complete = 1
            } else {
                bad = 1
            }
            target_pending = 0
            next
        }
        $1 == serial {
            target_rows++
            if (NF == 3 && $2 == "fastboot" && $3 == usb) {
                matches++
                target_complete = 1
            } else if (NF == 2 && $2 == "fastboot") {
                target_pending = 1
            } else {
                bad = 1
            }
            next
        }
        END {
            if (target_pending) bad = 1
            exit !(target_rows == 1 && matches == 1 && !bad)
        }
    '
}

fastboot_usb_matches() {
    local listing
    listing="$(fastboot_host devices -l 2>/dev/null || true)"
    printf '%s\n' "$listing" | fastboot_listing_matches && usb_sysfs_matches
}

adb_value() {
    local value
    value="$(adb_host -s "$SERIAL" shell "$@" 2>/dev/null | tr -d '\r')" || return 1
    [[ "$value" != *$'\n'* ]] || return 1
    printf '%s\n' "$value"
}

stock_identity_matches() {
    adb_usb_matches || return 1
    [ "$(adb_value getprop ro.product.device || true)" = "$PRODUCT" ] || return 1
    [ "$(adb_value getprop ro.product.model || true)" = "$MODEL" ] || return 1
    [ "$(adb_value getprop ro.build.version.incremental || true)" = "$BUILD" ] || return 1
    [ "$(adb_value getprop ro.boot.slot_suffix || true)" = "$SLOT_SUFFIX" ] || return 1
    [ "$(adb_value getprop ro.build.fingerprint || true)" = "$FINGERPRINT" ] || return 1
    [ "$(adb_value getprop sys.boot_completed || true)" = 1 ] || return 1
    [ "$(adb_kernel_sha256 || true)" = "$EXPECTED_STOCK_KERNEL_SHA256" ]
}

adb_kernel_sha256() {
    local kernel
    adb_usb_matches || return 1
    kernel="$(adb_value cat /proc/version || true)"
    [ -n "$kernel" ] || return 1
    printf '%s' "$kernel" | sha256sum | awk 'NR == 1 { print $1 }'
}

restore_adb_action() {
    local kernel_sha="$1"
    if [ -z "$kernel_sha" ] || [ "$kernel_sha" = "$EXPECTED_STOCK_KERNEL_SHA256" ]; then
        printf 'wait\n'
    else
        printf 'reboot\n'
    fi
}

fastboot_value() {
    local key="$1" output values count
    output="$(fastboot_host -s "$SERIAL" getvar "$key" 2>&1)" || return 1
    values="$(printf '%s\n' "$output" |
        sed -n -E "s/^(\(bootloader\)[[:space:]]*)?${key}:[[:space:]]*//p")"
    count="$(printf '%s\n' "$values" | awk 'NF { count++ } END { print count+0 }')"
    [ "$count" = 1 ] || return 1
    printf '%s\n' "$values"
}

restore_stock() {
    local deadline kernel_sha next_action=0

    [ "$TEMP_BOOT" -eq 1 ] || return 0
    deadline=$((SECONDS + RESTORE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if stock_identity_matches; then
            TEMP_BOOT=0
            return 0
        fi
        if [ "$SECONDS" -ge "$next_action" ]; then
            if fastboot_usb_matches; then
                if fastboot_host -s "$SERIAL" reboot >/dev/null 2>&1; then
                    next_action=$((SECONDS + 20))
                fi
            elif adb_usb_matches; then
                kernel_sha="$(adb_kernel_sha256 || true)"
                if [ "$(restore_adb_action "$kernel_sha")" = reboot ] &&
                        adb_host -s "$SERIAL" reboot >/dev/null 2>&1; then
                    next_action=$((SECONDS + 20))
                fi
            fi
        fi
        sleep 1
    done
    return 1
}

terminate_pid() {
    local pid="$1" target="$1"
    [ -n "$pid" ] || return 0
    if [ "${2:-}" = group ]; then target="-$pid"; fi
    kill -TERM -- "$target" 2>/dev/null || true
    if ! timeout 5 tail --pid="$pid" -f /dev/null >/dev/null 2>&1; then
        kill -KILL -- "$target" 2>/dev/null || true
    fi
    wait "$pid" 2>/dev/null || true
}

cleanup() {
    local status=$?

    trap - EXIT
    trap '' INT TERM HUP
    if [ -n "$ACM_PID" ]; then
        terminate_pid "$ACM_PID"
    fi
    if [ -n "$REDUCER_PID" ]; then
        terminate_pid "$REDUCER_PID"
    fi
    if ! restore_stock; then
        echo "ERROR: N-CLEAR exact-stock restoration was not proved" >&2
        status=1
    fi
    [ -z "$FIFO_PATH" ] || rm -f -- "$FIFO_PATH" || true
    [ -z "$BOOT_SNAPSHOT" ] || rm -f -- "$BOOT_SNAPSHOT" || true
    [ -z "$REDUCER_SNAPSHOT" ] || rm -f -- "$REDUCER_SNAPSHOT" || true
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP

verify_admission() {
    "${PYTHON_LAUNCH[@]}" - "$EXPECTED_ADMISSION_SHA256" "$EXPECTED_EXPERIMENT" \
        "$ADMISSION" \
        boot_image "$BOOT_IMAGE" \
        build_identity "$BUILD_IDENTITY" \
        integration_inputs "$INTEGRATION_INPUTS" \
        qmi_binary "$QMI_BINARY" \
        qmi_source "$QMI_SOURCE" \
        payload "$PAYLOAD" \
        builder "$BUILDER" \
        runner "$0" \
        reducer "$REDUCER" \
        admission_tool "$ADMISSION_TOOL" \
        kernel_manifest "$KERNEL_MANIFEST" \
        builtin_initramfs_manifest "$BUILTIN_INITRAMFS_MANIFEST" <<'PY'
import hashlib
import json
import os
import stat
import sys

EXPECTED_ROLES = {
    "admission_tool", "boot_image", "build_identity", "builder",
    "builtin_initramfs_manifest", "integration_inputs", "kernel_manifest",
    "payload", "qmi_binary", "qmi_source", "reducer", "runner",
}
MAX_FILE_BYTES = 256 * 1024 * 1024
MAX_JSON_BYTES = 128 * 1024

def fail():
    raise SystemExit("rooted diagnostic admission verification failed")

def snapshot(path, retain=False):
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE_BYTES
                or before.st_uid != os.geteuid() or before.st_nlink != 1
                or before.st_mode & 0o022):
            fail()
        digest = hashlib.sha256()
        chunks = []
        consumed = 0
        while True:
            chunk = os.read(fd, min(1024 * 1024, MAX_FILE_BYTES - consumed + 1))
            if not chunk:
                break
            consumed += len(chunk)
            if consumed > MAX_FILE_BYTES:
                fail()
            digest.update(chunk)
            if retain:
                chunks.append(chunk)
        after = os.fstat(fd)
        fields = lambda value: (
            value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns,
        )
        if fields(before) != fields(after) or consumed != before.st_size:
            fail()
        return b"".join(chunks), {"sha256": digest.hexdigest(), "size": consumed}
    finally:
        os.close(fd)

def strict_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail()
        result[key] = value
    return result

try:
    expected_sha, experiment, admission_path, *role_args = sys.argv[1:]
    if len(role_args) % 2 or len(expected_sha) != 64:
        fail()
    paths = dict(zip(role_args[0::2], role_args[1::2]))
    if set(paths) != EXPECTED_ROLES:
        fail()
    raw, admission_identity = snapshot(admission_path, retain=True)
    if (len(raw) > MAX_JSON_BYTES or admission_identity["sha256"] != expected_sha
            or not raw.endswith(b"\n")):
        fail()
    document = json.loads(raw, object_pairs_hook=strict_object)
    canonical = (json.dumps(document, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=True) + "\n").encode("ascii")
    if canonical != raw or set(document) != {"experiment", "files", "safety", "schema"}:
        fail()
    if document["schema"] != "nclear-rung17b-ims-diagnostic-admission-v5":
        fail()
    if document["experiment"] != experiment:
        fail()
    schedule = {
        "disabled-baseline": (0, 0, 1, 0, 8, 0),
        "all-settings-read-only": (1, 0, 1, 0, 8, 0),
        "ims-owner-post-dfs-settings-read-only": (0, 1, 1, 0, 8, 9),
        "ims-owner-passive-connected-post-dfs-settings-read-only": (
            0, 1, 0, 1, 7, 8
        ),
    }.get(experiment)
    if schedule is None or document["safety"] != {
        "call_action": "compile-time-disabled",
        "dial_literal": "invalid-diagnostic-sentinel",
        "ims_owner_connected_indication_required": schedule[3],
        "ims_owner_connection_status_request_count": schedule[2],
        "ims_owner_immediate_settings_transaction": schedule[4],
        "ims_owner_post_dfs_settings_request_count": schedule[1],
        "ims_owner_post_dfs_settings_transaction": schedule[5],
        "imsa_pre_reverse_filter_attempts": 60,
        "imsa_pre_reverse_filter_interval_us": 1000000,
        "target_credit": "none",
        "wds_policy_settings_request_count": schedule[0],
    }:
        fail()
    if not isinstance(document["files"], dict) or set(document["files"]) != EXPECTED_ROLES:
        fail()
    semantic_roles = {
        "admission_tool", "build_identity", "builtin_initramfs_manifest",
        "integration_inputs", "kernel_manifest",
    }
    rooted_snapshots = {}
    for role, path in paths.items():
        retained, identity = snapshot(path, retain=(role in semantic_roles))
        if document["files"].get(role) != identity:
            fail()
        rooted_snapshots[role] = (retained, identity)

    try:
        admitted_verifier = {
            "__name__": "admitted_nclear_ims_admission",
            "__file__": paths["admission_tool"],
        }
        exec(
            compile(
                rooted_snapshots["admission_tool"][0],
                paths["admission_tool"],
                "exec",
            ),
            admitted_verifier,
        )
        admitted_verifier["_validate_document"](
            document, experiment, rooted_snapshots
        )
    except BaseException:
        fail()
    for role in ("boot_image", "build_identity", "reducer", "runner"):
        print(role + "=" + document["files"][role]["sha256"])
except (OSError, UnicodeError, ValueError, TypeError, KeyError):
    fail()
PY
}

positive_remaining_seconds() {
    local deadline="$1" now="$2" remaining
    remaining=$((deadline - now))
    # GNU timeout treats zero as unbounded, so the capture boundary must fail.
    [ "$remaining" -gt 0 ] || return 1
    printf '%s\n' "$remaining"
}

capture_reader_action() {
    case "$1" in
        # The Linux gadget can enumerate more than once.  EOF or an I/O error
        # closes only that tty generation; keep the FIFO writer alive.
        0|1) printf 'retry\n' ;;
        124) printf 'done\n' ;;
        *) return 1 ;;
    esac
}

capture_acm() {
    local deadline device device_path reader_action remaining reader_pid=""
    local reader_status saw_acm=0
    local -a matches

    capture_child_cleanup() {
        trap - EXIT
        trap '' INT TERM HUP
        [ -z "$reader_pid" ] || terminate_pid "$reader_pid" group
    }
    trap capture_child_cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM HUP
    deadline=$((SECONDS + CAPTURE_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if [ "$saw_acm" = 1 ] && fastboot_usb_matches; then
            return 0
        fi
        stage0_usb_matches || { sleep 1; continue; }
        matches=()
        for device in /dev/ttyACM*; do
            [ -c "$device" ] || continue
            device_path="$(readlink -f "/sys/class/tty/${device##*/}/device" 2>/dev/null || true)"
            case "$device_path" in
                *"/$USB_PORT/"*|*"/$USB_PORT:"*) matches+=("$device") ;;
            esac
        done
        [ "${#matches[@]}" -le 1 ] || return 1
        if [ "${#matches[@]}" = 1 ]; then
            stage0_usb_matches || return 1
            saw_acm=1
            remaining="$(positive_remaining_seconds "$deadline" "$SECONDS")" ||
                return 1
            setsid timeout "$remaining" stdbuf -o0 cat "${matches[0]}" &
            reader_pid=$!
            if wait "$reader_pid"; then
                reader_status=0
            else
                reader_status=$?
            fi
            reader_pid=""
            reader_action="$(capture_reader_action "$reader_status")" || return 1
            case "$reader_action" in
                retry) sleep 1; continue ;;
                done) return 0 ;;
                *) return 1 ;;
            esac
        fi
        sleep 1
    done
    return 1
}

summary_value() {
    local key="$1" value count
    value="$(awk -F= -v key="$key" '$1 == key { print $2; count++ } END { if (count != 1) exit 1 }' "$EVIDENCE_ROOT/ims-summary.txt")" ||
        die "summary key is absent or duplicated: $key"
    [[ "$value" =~ ^[0-9]+$ ]] || die "summary value is not canonical: $key"
    printf '%s\n' "$value"
}

validate_summary() {
    "${PYTHON_LAUNCH[@]}" - "$EVIDENCE_ROOT/ims-summary.txt" <<'PY'
import re
import sys

expected = (
    "qmi_begin", "diagnostic_mode", "wds_policy_ready",
    "wds_policy_settings_success",
    "ims_owner_connection_status_request_success",
    "ims_owner_connected_indication_success",
    "ims_owner_immediate_settings_transaction", "dfs_policy_success_steps",
    "ims_owner_post_dfs_settings_success",
    "ims_owner_post_dfs_settings_transaction",
    "imsa_pre_samples", "imsa_pre_registration_max",
    "imsa_registration_samples", "imsa_registration_max",
    "imsa_voice_samples", "imsa_voice_available_wwan_samples",
    "imsa_query_failures", "imsa_ready", "imsa_timeout",
    "dfs_socket_query_batches", "voice_dial_records",
    "voice_dial_disabled_records", "dsd_initial_success",
    "ims_upstream_chain_success", "imsa_pre_gate_success",
    "dfs_socket_path_success", "imsa_final_status_success",
    "diagnostic_call_path_disabled", "qmi_call_done",
    "qmi_cellular_done", "payload_done", "payload_fail_fast",
)
try:
    raw = open(sys.argv[1], "rb").read()
except OSError:
    raise SystemExit(1)
lines = raw.splitlines(keepends=True)
if len(lines) != len(expected):
    raise SystemExit(1)
for key, line in zip(expected, lines):
    match = re.fullmatch((re.escape(key) + r"=([0-9]+)\n").encode(), line)
    if match is None or int(match.group(1)) > 1000:
        raise SystemExit(1)
PY
}

fsync_paths() {
    "${PYTHON_LAUNCH[@]}" - "$@" <<'PY'
import os
import sys
for path in sys.argv[1:]:
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0))
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
PY
}

[ "$#" -eq 1 ] || die "pass --verify-artifacts-only or --execute-unattended-no-dial"
MODE="$1"
case "$MODE" in
    --verify-artifacts-only|--execute-unattended-no-dial) ;;
    *) die "pass --verify-artifacts-only or --execute-unattended-no-dial" ;;
esac
is_sha256 "$EXPECTED_ADMISSION_SHA256" || die "set the externally reviewed EXPECTED_ADMISSION_SHA256"
if [ "$MODE" = "--execute-unattended-no-dial" ]; then
    is_sha256 "$EXPECTED_STOCK_KERNEL_SHA256" ||
        die "set the externally reviewed EXPECTED_STOCK_KERNEL_SHA256"
fi
case "$EXPECTED_EXPERIMENT" in
    disabled-baseline|all-settings-read-only|ims-owner-post-dfs-settings-read-only|ims-owner-passive-connected-post-dfs-settings-read-only) ;;
    *) die "EXPECTED_EXPERIMENT is invalid" ;;
esac
[[ "$CAPTURE_SECONDS" =~ ^[0-9]+$ ]] &&
    [ "$CAPTURE_SECONDS" -ge 240 ] && [ "$CAPTURE_SECONDS" -le 600 ] ||
    die "CAPTURE_SECONDS must be within 240..600"
for command_name in grep; do
    command -v "$command_name" >/dev/null 2>&1 || die "$command_name is unavailable"
done
[ -x "$PYTHON_BIN" ] && [ ! -w "$PYTHON_BIN" ] ||
    die "the fixed OS Python interpreter is missing or writable"
[ -x /usr/bin/env ] && [ ! -w /usr/bin/env ] ||
    die "the fixed environment launcher is missing or writable"
if [ "$MODE" = "--execute-unattended-no-dial" ]; then
    for command_name in adb fastboot flock sha256sum stat timeout stdbuf \
            readlink mkfifo tail setsid cp id awk sed tr cmp; do
        command -v "$command_name" >/dev/null 2>&1 || die "$command_name is unavailable"
    done
fi
for artifact in "$BOOT_IMAGE" "$BUILD_IDENTITY" "$INTEGRATION_INPUTS" \
        "$QMI_BINARY" "$QMI_SOURCE" "$PAYLOAD" "$BUILDER" "$REDUCER" \
        "$ADMISSION_TOOL" "$KERNEL_MANIFEST" \
        "$BUILTIN_INITRAMFS_MANIFEST" "$ADMISSION"; do
    [ -f "$artifact" ] && [ ! -L "$artifact" ] || die "a diagnostic admission artifact is missing or a symlink"
done
admission_values="$(verify_admission)" || die "diagnostic artifact admission failed"
mapfile -t admission_lines <<<"$admission_values"
[ "${#admission_lines[@]}" -eq 4 ] || die "diagnostic admission output changed"
[[ "${admission_lines[0]}" =~ ^boot_image=([0-9a-f]{64})$ ]] ||
    die "diagnostic boot admission is malformed"
ADMITTED_BOOT_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[1]}" =~ ^build_identity=([0-9a-f]{64})$ ]] ||
    die "diagnostic build-identity admission is malformed"
ADMITTED_BUILD_IDENTITY_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[2]}" =~ ^reducer=([0-9a-f]{64})$ ]] ||
    die "diagnostic reducer admission is malformed"
ADMITTED_REDUCER_SHA256="${BASH_REMATCH[1]}"
[[ "${admission_lines[3]}" =~ ^runner=([0-9a-f]{64})$ ]] ||
    die "diagnostic runner admission is malformed"
ADMITTED_RUNNER_SHA256="${BASH_REMATCH[1]}"
grep -Fqx "diagnostic_experiment=$EXPECTED_EXPERIMENT" "$BUILD_IDENTITY" ||
    die "build identity does not match the selected experiment"
if [ "$MODE" = "--verify-artifacts-only" ]; then
    echo "N-CLEAR diagnostic artifact admission verified"
    exit 0
fi

mkdir -p "$RUN_ROOT/runs"
chmod 0700 "$RUN_ROOT" "$RUN_ROOT/runs"
"${PYTHON_LAUNCH[@]}" - "$LOCK_PATH" <<'PY' || die "fixed N-CLEAR lock is unsafe"
import os
import stat
import sys
path = sys.argv[1]
flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
fd = os.open(path, flags, 0o600)
try:
    value = os.fstat(fd)
    if (not stat.S_ISREG(value.st_mode) or value.st_uid != os.geteuid()
            or value.st_nlink != 1 or stat.S_IMODE(value.st_mode) != 0o600):
        raise SystemExit(1)
finally:
    os.close(fd)
PY
lock_stat="$(stat -Lc '%d:%i:%h:%u:%g:%a' "$LOCK_PATH")"
exec 9<>"$LOCK_PATH"
[ "$(stat -Lc '%d:%i:%h:%u:%g:%a' "/proc/$$/fd/9")" = "$lock_stat" ] &&
    [ "$(stat -Lc '%d:%i:%h:%u:%g:%a' "$LOCK_PATH")" = "$lock_stat" ] ||
    die "fixed N-CLEAR lock identity changed"
flock -n 9 || die "another session owns N-CLEAR"

EVIDENCE_ROOT="$(mktemp -d "$RUN_ROOT/runs/${STAMP}.nclear-ims.XXXXXX")"
chmod 0700 "$EVIDENCE_ROOT"
image_stat_before="$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")"
image_sha_before="$ADMITTED_BOOT_SHA256"
admission_sha="$EXPECTED_ADMISSION_SHA256"
runner_sha="$ADMITTED_RUNNER_SHA256"
reducer_sha="$ADMITTED_REDUCER_SHA256"
build_identity_sha="$ADMITTED_BUILD_IDENTITY_SHA256"
BOOT_SNAPSHOT="$EVIDENCE_ROOT/.admitted-boot.img"
REDUCER_SNAPSHOT="$EVIDENCE_ROOT/.admitted-reducer.py"
cp --reflink=auto -- "$BOOT_IMAGE" "$BOOT_SNAPSHOT"
cp -- "$REDUCER" "$REDUCER_SNAPSHOT"
chmod 0400 "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
[ "$(sha256_file "$BOOT_SNAPSHOT")" = "$ADMITTED_BOOT_SHA256" ] ||
    die "private boot snapshot differs from admission"
[ "$(sha256_file "$REDUCER_SNAPSHOT")" = "$ADMITTED_REDUCER_SHA256" ] ||
    die "private reducer snapshot differs from admission"

adb_usb_matches || die "N-CLEAR is not exactly present on its pinned ADB/USB transport"
stock_identity_matches || die "N-CLEAR exact stock identity is not ready"
stock_kernel_before="$(adb_value cat /proc/version)"
stock_identity_matches || die "N-CLEAR stock identity changed during preflight"
stock_kernel_sha="$(printf '%s' "$stock_kernel_before" | sha256sum | awk '{ print $1 }')"
[ "$stock_kernel_sha" = "$EXPECTED_STOCK_KERNEL_SHA256" ] ||
    die "N-CLEAR stock kernel differs from its external admission"

{
    echo "schema=nclear-rung17b-ims-diagnostic-launch-v3"
    echo "timestamp_utc=$STAMP"
    echo "serial=$SERIAL"
    echo "usb_port=$USB_PORT"
    echo "product=$PRODUCT"
    echo "model=$MODEL"
    echo "build=$BUILD"
    echo "slot=$SLOT_SUFFIX"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "admission_sha256=$admission_sha"
    echo "image_sha256=$image_sha_before"
    echo "image_stat=$image_stat_before"
    echo "build_identity_sha256=$build_identity_sha"
    echo "runner_sha256=$runner_sha"
    echo "reducer_sha256=$reducer_sha"
    echo "stock_kernel_sha256=$stock_kernel_sha"
    echo "call_action=compile-time-disabled"
    echo "target_credit=none"
    echo "restore_required=true"
} >"$EVIDENCE_ROOT/launch-receipt.txt"
chmod 0600 "$EVIDENCE_ROOT/launch-receipt.txt"
fsync_paths "$EVIDENCE_ROOT/launch-receipt.txt" "$EVIDENCE_ROOT" "$RUN_ROOT/runs"

# Restoration is armed before the first command that changes phone state.
TEMP_BOOT=1
adb_host -s "$SERIAL" reboot bootloader
fastboot_deadline=$((SECONDS + 90))
while [ "$SECONDS" -lt "$fastboot_deadline" ]; do
    fastboot_usb_matches && break
    sleep 1
done
fastboot_usb_matches || die "N-CLEAR did not enter pinned fastboot"
[ "$(fastboot_value product)" = "$PRODUCT" ] || die "fastboot product changed"
[ "$(fastboot_value current-slot)" = a ] || die "fastboot slot changed"
[ "$(fastboot_value unlocked)" = yes ] || die "temporary boot requires the reviewed unlocked N-CLEAR"
[ "$(verify_admission)" = "$admission_values" ] ||
    die "diagnostic artifacts changed before temporary boot"
[ "$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")" = "$image_stat_before" ] ||
    die "boot image identity changed before launch"

FIFO_PATH="$EVIDENCE_ROOT/.acm.pipe"
mkfifo -m 0600 "$FIFO_PATH"
: >"$EVIDENCE_ROOT/reducer-status.txt"
chmod 0600 "$EVIDENCE_ROOT/reducer-status.txt"
"${PYTHON_LAUNCH[@]}" "$REDUCER_SNAPSHOT" \
    <"$FIFO_PATH" >"$EVIDENCE_ROOT/ims-summary.txt" \
    2>"$EVIDENCE_ROOT/reducer-status.txt" &
REDUCER_PID=$!
capture_acm >"$FIFO_PATH" &
ACM_PID=$!

timeout 180 fastboot -s "$SERIAL" boot "$BOOT_SNAPSHOT" \
    >"$EVIDENCE_ROOT/fastboot-boot.txt" 2>&1

transport_returned=0
transport_deadline=$((SECONDS + 600))
while [ "$SECONDS" -lt "$transport_deadline" ]; do
    if fastboot_usb_matches || stock_identity_matches; then
        transport_returned=1
        break
    fi
    sleep 1
done
[ "$transport_returned" = 1 ] || die "temporary image did not return on a pinned transport"

if ! wait "$ACM_PID"; then
    ACM_PID=""
    die "pinned ACM producer failed"
fi
ACM_PID=""
if ! wait "$REDUCER_PID"; then
    REDUCER_PID=""
    die "privacy-filtered ACM reduction failed"
fi
REDUCER_PID=""
[ ! -s "$EVIDENCE_ROOT/reducer-status.txt" ] ||
    die "privacy-filtered reducer reported a closed failure code"
rm -f -- "$EVIDENCE_ROOT/reducer-status.txt"
rm -f -- "$FIFO_PATH"
FIFO_PATH=""
chmod 0600 "$EVIDENCE_ROOT/ims-summary.txt" "$EVIDENCE_ROOT/fastboot-boot.txt"

restore_stock || die "N-CLEAR did not return to exact stock"
stock_identity_matches || die "postflight exact stock identity changed"
[ "$(verify_admission)" = "$admission_values" ] ||
    die "diagnostic artifacts changed during the run"
[ "$(stat -Lc '%d:%i:%f:%h:%u:%g:%s:%Y:%Z' "$BOOT_IMAGE")" = "$image_stat_before" ] ||
    die "boot image identity changed during the run"
rm -f -- "$BOOT_SNAPSHOT" "$REDUCER_SNAPSHOT"
BOOT_SNAPSHOT=""
REDUCER_SNAPSHOT=""

summary="$EVIDENCE_ROOT/ims-summary.txt"
validate_summary || die "privacy-filtered summary schema changed"
[ "$(summary_value qmi_begin)" = 1 ] || die "native QMI did not start exactly once"
[ "$(summary_value diagnostic_mode)" = 1 ] || die "no-dial diagnostic marker is absent"
[ "$(summary_value wds_policy_ready)" = 1 ] || die "WDS policy owner was not ready exactly once"
[ "$(summary_value dfs_policy_success_steps)" = 5 ] || die "DFS policy prefix was incomplete"
[ "$(summary_value dsd_initial_success)" = 1 ] || die "dual DSD initialization was not proved"
[ "$(summary_value ims_upstream_chain_success)" = 1 ] || die "DSD/rebind/IMS policy chain was not proved"
[ "$(summary_value imsa_query_failures)" = 0 ] || die "an IMSA query failed"
[ "$(summary_value voice_dial_records)" = 0 ] || die "a forbidden dial record was observed"
[ "$(summary_value diagnostic_call_path_disabled)" = 1 ] || die "diagnostic call path status changed"
[ "$(summary_value qmi_call_done)" = 1 ] || die "native IMS bootstrap summary is absent"
[ "$(summary_value qmi_cellular_done)" = 1 ] || die "native cellular summary is absent"
[ "$(summary_value payload_done)" = 1 ] || die "stage0 recipe did not complete"
[ "$(summary_value payload_fail_fast)" = 0 ] || die "stage0 fail-fast marker was observed"

settings_count="$(summary_value wds_policy_settings_success)"
post_dfs_settings_count="$(summary_value ims_owner_post_dfs_settings_success)"
status_request_count="$(summary_value ims_owner_connection_status_request_success)"
connected_indication_count="$(summary_value ims_owner_connected_indication_success)"
immediate_settings_transaction="$(summary_value ims_owner_immediate_settings_transaction)"
post_dfs_settings_transaction="$(summary_value ims_owner_post_dfs_settings_transaction)"
case "$EXPECTED_EXPERIMENT:$settings_count:$post_dfs_settings_count:$status_request_count:$connected_indication_count:$immediate_settings_transaction:$post_dfs_settings_transaction" in
    disabled-baseline:0:0:1:0:8:0|all-settings-read-only:1:0:1:0:8:0|ims-owner-post-dfs-settings-read-only:0:1:1:0:8:9|ims-owner-passive-connected-post-dfs-settings-read-only:0:1:0:1:7:8) ;;
    *) die "observed IMS-owner transaction schedule does not match the admitted experiment" ;;
esac
pre_samples="$(summary_value imsa_pre_samples)"
registration_samples="$(summary_value imsa_registration_samples)"
voice_query_samples="$(summary_value imsa_voice_samples)"
voice_samples="$(summary_value imsa_voice_available_wwan_samples)"
[ "$pre_samples" -ge 1 ] || die "no exact-boundary IMSA observation was retained"
[ "$registration_samples" -ge 1 ] || die "no final IMSA registration observation was retained"
[ "$voice_query_samples" = "$registration_samples" ] ||
    die "final IMSA registration/service observations are not paired"
pre_gate="$(summary_value imsa_pre_gate_success)"
dfs_socket="$(summary_value dfs_socket_path_success)"
[ "$pre_gate" = 0 ] || [ "$pre_gate" = 1 ] || die "pre-socket gate count is invalid"
[ "$dfs_socket" = "$pre_gate" ] || die "DFS socket ownership crossed the IMSA gate"

registration_max="$(summary_value imsa_registration_max)"
pre_registration_max="$(summary_value imsa_pre_registration_max)"
case "$pre_gate:$pre_registration_max:$pre_samples" in
    1:1:*|1:2:*)
        [ "$pre_samples" -le 60 ] || die "IMSA boundary sample count overflowed"
        ;;
    0:0:60) ;;
    *) die "IMSA policy-boundary result is not fully observed" ;;
esac
dfs_batches="$(summary_value dfs_socket_query_batches)"
case "$pre_gate:$dfs_socket:$dfs_batches" in
    1:1:1|1:1:2|1:1:3|1:1:4|1:1:5|1:1:6|1:1:7|1:1:8) ;;
    0:0:0) ;;
    *) die "reverse-filter query ownership differs from the IMSA boundary" ;;
esac
imsa_ready="$(summary_value imsa_ready)"
imsa_timeout="$(summary_value imsa_timeout)"
imsa_final_success="$(summary_value imsa_final_status_success)"
case "$imsa_final_success:$imsa_ready:$imsa_timeout:$registration_samples" in
    1:1:0:*)
        [ "$registration_samples" -le 16 ] || die "IMSA final sample count overflowed"
        [ "$registration_max" = 2 ] || die "IMSA ready marker lacks registered state"
        [ "$voice_samples" -ge 1 ] || die "IMSA ready marker lacks available WWAN voice"
        ;;
    0:0:1:16) ;;
    *) die "IMSA final query result is not fully observed" ;;
esac
case "$pre_registration_max:$registration_max" in
    2:*) result="registered-at-policy-boundary" ;;
    1:*) result="registering-at-policy-boundary" ;;
    0:2) result="registered-after-policy-boundary" ;;
    0:1) result="registering-after-policy-boundary" ;;
    0:0) result="unregistered" ;;
    *) die "IMSA registration projection is outside its closed enum" ;;
esac

{
    echo "schema=nclear-rung17b-ims-diagnostic-result-v5"
    echo "result=$result"
    echo "experiment=$EXPECTED_EXPERIMENT"
    echo "call_placed=false"
    echo "credit=false"
    echo "admission_sha256=$admission_sha"
    echo "image_sha256=$image_sha_before"
    echo "build_identity_sha256=$build_identity_sha"
    echo "runner_sha256=$runner_sha"
    echo "reducer_sha256=$reducer_sha"
    echo "wds_policy_settings_success=$settings_count"
    echo "ims_owner_connection_status_request_success=$status_request_count"
    echo "ims_owner_connected_indication_success=$connected_indication_count"
    echo "ims_owner_immediate_settings_transaction=$immediate_settings_transaction"
    echo "ims_owner_post_dfs_settings_success=$post_dfs_settings_count"
    echo "ims_owner_post_dfs_settings_transaction=$post_dfs_settings_transaction"
    echo "imsa_pre_samples=$pre_samples"
    echo "imsa_registration_samples=$registration_samples"
    echo "imsa_voice_samples=$voice_query_samples"
    echo "imsa_voice_available_wwan_samples=$voice_samples"
    echo "imsa_pre_registration_max=$pre_registration_max"
    echo "imsa_registration_max=$registration_max"
    echo "ims_summary_sha256=$(sha256_file "$summary")"
    echo "stock_restored=true"
} >"$EVIDENCE_ROOT/result.txt"
chmod 0600 "$EVIDENCE_ROOT/result.txt"

fsync_paths "$EVIDENCE_ROOT/launch-receipt.txt" \
    "$EVIDENCE_ROOT/fastboot-boot.txt" "$summary" \
    "$EVIDENCE_ROOT/result.txt" "$EVIDENCE_ROOT" "$RUN_ROOT/runs"
latest_tmp="$RUN_ROOT/.LATEST.${STAMP}.$$"
printf '%s\n' "$EVIDENCE_ROOT" >"$latest_tmp"
chmod 0600 "$latest_tmp"
fsync_paths "$latest_tmp"
mv -T "$latest_tmp" "$RUN_ROOT/LATEST"
fsync_paths "$RUN_ROOT/runs" "$RUN_ROOT"

echo "N-CLEAR no-dial IMS diagnostic complete: result=$result"
echo "Evidence: $EVIDENCE_ROOT"
