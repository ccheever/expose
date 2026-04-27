#!/bin/bash
# Expose OS - Pixel 10 Pro XL two-point target-process lifecycle probe runner
# @ref LLP 0108#busybox-wrapper-process-proof-on-normal-boot — once wrapper-side execution was proven in an early adb-visible window, the next question is whether a chosen target process survives until fully settled Android or disappears across a later boot boundary

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-10-pro-xl-init-boot-probe.img}"
STOCK_IMAGE="${STOCK_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
AVBTOOL_CACHE_DIR="${AVBTOOL_CACHE_DIR:-$EXPOSE_BUILD_ROOT/tools}"
CONTROL_PROP_KEY="${CONTROL_PROP_KEY:-ro.bootimage.build.id}"
CONTROL_PROP_VALUE="${CONTROL_PROP_VALUE:-CP1A.260405.006}"
WRAPPER_MODE="${WRAPPER_MODE:-linger-busybox-ps-with-build-prop}"
BUSYBOX_LINGER_SECONDS="${BUSYBOX_LINGER_SECONDS:-180}"
BUSYBOX_DELAYED_LINGER_DELAY_SECONDS="${BUSYBOX_DELAYED_LINGER_DELAY_SECONDS:-20}"
BUSYBOX_HELPER_DELAY_SECONDS="${BUSYBOX_HELPER_DELAY_SECONDS:-20}"
NATIVE_LINGER_SECONDS="${NATIVE_LINGER_SECONDS:-180}"
NATIVE_LINGER_DELAY_SECONDS="${NATIVE_LINGER_DELAY_SECONDS:-0}"
NATIVE_LINGER_DELAY_MILLISECONDS="${NATIVE_LINGER_DELAY_MILLISECONDS:-$((NATIVE_LINGER_DELAY_SECONDS * 1000))}"
EARLY_CAPTURE_WINDOW_SECONDS="${EARLY_CAPTURE_WINDOW_SECONDS:-45}"
EARLY_POLL_INTERVAL_SECONDS="${EARLY_POLL_INTERVAL_SECONDS:-1}"
POST_BOOT_COMPLETED_SETTLE_SECONDS="${POST_BOOT_COMPLETED_SETTLE_SECONDS:-5}"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-120}"
TARGET_PROCESS_NAME="${TARGET_PROCESS_NAME:-busybox}"
TARGET_PROCESS_PREFIX="${TARGET_PROCESS_PREFIX:-busybox}"
TARGET_PROCESS_DISPLAY_NAME="${TARGET_PROCESS_DISPLAY_NAME:-BusyBox}"
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-}"
SUMMARY_BASENAME="${SUMMARY_BASENAME:-pixel-init-boot-busybox-lifecycle-probe}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
PROBE_FLASHED=0

trim_cr() {
    tr -d '\r'
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sanitize_for_filename() {
    printf '%s' "$1" | tr -c 'A-Za-z0-9._-' '-'
}

ensure_avbtool() {
    if [ -n "${AVBTOOL_PY:-}" ]; then
        export AVBTOOL_PY
        return
    fi

    if command -v avbtool >/dev/null 2>&1; then
        return
    fi

    require_command curl
    require_command base64

    mkdir -p "$AVBTOOL_CACHE_DIR"
    AVBTOOL_PY="$AVBTOOL_CACHE_DIR/avbtool.py"
    if [ ! -f "$AVBTOOL_PY" ]; then
        curl -L --silent "https://android.googlesource.com/platform/external/avb/+/main/avbtool.py?format=TEXT" |
            base64 -d >"$AVBTOOL_PY"
        chmod 0755 "$AVBTOOL_PY"
    fi
    export AVBTOOL_PY
}

restore_stock_if_needed() {
    if [ "$PROBE_FLASHED" -eq 0 ]; then
        return
    fi

    {
        echo "Restoring stock init_boot (trap)"
        "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE"
    } >>"$SUMMARY_PATH" 2>&1 || true
}

getprop_value() {
    local key="$1"
    adb shell getprop "$key" 2>/dev/null | trim_cr
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))

    adb wait-for-device
    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb shell true >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done

    echo "ERROR: Timed out waiting for adb shell (${WAIT_FOR_ADB_SECONDS}s)." >&2
    exit 1
}

wait_for_boot_completed() {
    wait_for_adb_shell
    until [ "$(getprop_value sys.boot_completed)" = "1" ]; do
        sleep 2
    done
}

target_process_ps_line() {
    adb shell ps -A -o USER,PID,PPID,NAME,ARGS 2>/dev/null |
        trim_cr |
        awk -v needle="$TARGET_PROCESS_NAME" 'index($0, needle) { print; exit }' || true
}

first_line_or_empty() {
    local path="$1"
    sed -n '1p' "$path" 2>/dev/null | trim_cr || true
}

marker_signal_value() {
    local line="$1"

    if [ -z "$line" ]; then
        echo no
        return
    fi

    if printf '%s\n' "$line" | grep -Eq '^(cat|ls): '; then
        echo no
        return
    fi

    echo yes
}

summary_field() {
    local key="$1"
    local file="$2"
    awk -F= -v key="$key" '$1 == key { print $2; exit }' "$file" 2>/dev/null | trim_cr || true
}

require_command adb
require_command readlink
require_command grep

if [ ! -f "$STOCK_IMAGE" ]; then
    echo "ERROR: Stock init_boot image not found: $STOCK_IMAGE" >&2
    exit 1
fi

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: Device is not reachable over adb." >&2
    exit 1
fi

ensure_avbtool

SAFE_KEY="$(sanitize_for_filename "$CONTROL_PROP_KEY")"
SAFE_WRAPPER_MODE="$(sanitize_for_filename "$WRAPPER_MODE")"
SUMMARY_PATH="$OUTPUT_ROOT/${SUMMARY_BASENAME}-${SAFE_WRAPPER_MODE}-${SAFE_KEY}-${STAMP}.summary.txt"

trap restore_stock_if_needed EXIT

mkdir -p "$OUTPUT_ROOT"

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_image=$STOCK_IMAGE"
    echo "wrapper_mode=$WRAPPER_MODE"
    echo "control_prop_key=$CONTROL_PROP_KEY"
    echo "control_prop_value=$CONTROL_PROP_VALUE"
    echo "busybox_linger_seconds=$BUSYBOX_LINGER_SECONDS"
    echo "busybox_delayed_linger_delay_seconds=$BUSYBOX_DELAYED_LINGER_DELAY_SECONDS"
    echo "busybox_helper_delay_seconds=$BUSYBOX_HELPER_DELAY_SECONDS"
    echo "native_linger_seconds=$NATIVE_LINGER_SECONDS"
    echo "native_linger_delay_seconds=$NATIVE_LINGER_DELAY_SECONDS"
    echo "native_linger_delay_milliseconds=$NATIVE_LINGER_DELAY_MILLISECONDS"
    echo "early_capture_window_seconds=$EARLY_CAPTURE_WINDOW_SECONDS"
    echo "early_poll_interval_seconds=$EARLY_POLL_INTERVAL_SECONDS"
    echo "post_boot_completed_settle_seconds=$POST_BOOT_COMPLETED_SETTLE_SECONDS"
    echo "preflash_adb_state=$(adb get-state)"
    echo "preflash_slot_suffix=$(getprop_value ro.boot.slot_suffix)"
    echo "preflash_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
    if [ -n "${AVBTOOL_PY:-}" ]; then
        echo "avbtool_py=$AVBTOOL_PY"
    fi
    echo "target_process_name=$TARGET_PROCESS_NAME"
    echo "target_process_prefix=$TARGET_PROCESS_PREFIX"
    echo "target_process_display_name=$TARGET_PROCESS_DISPLAY_NAME"
    echo "target_marker_path=$TARGET_MARKER_PATH"
    echo "Building $TARGET_PROCESS_DISPLAY_NAME lifecycle init_boot probe"
} >"$SUMMARY_PATH"

WRAPPER_MODE="$WRAPPER_MODE" \
RAMDISK_PROP_KEY="$CONTROL_PROP_KEY" \
RAMDISK_PROP_VALUE="$CONTROL_PROP_VALUE" \
BUSYBOX_LINGER_SECONDS="$BUSYBOX_LINGER_SECONDS" \
BUSYBOX_DELAYED_LINGER_DELAY_SECONDS="$BUSYBOX_DELAYED_LINGER_DELAY_SECONDS" \
BUSYBOX_HELPER_DELAY_SECONDS="$BUSYBOX_HELPER_DELAY_SECONDS" \
NATIVE_LINGER_SECONDS="$NATIVE_LINGER_SECONDS" \
NATIVE_LINGER_DELAY_SECONDS="$NATIVE_LINGER_DELAY_SECONDS" \
NATIVE_LINGER_DELAY_MILLISECONDS="$NATIVE_LINGER_DELAY_MILLISECONDS" \
"$SCRIPT_DIR/build-pixel-10-pro-xl-init-boot-probe-image.sh" >>"$SUMMARY_PATH" 2>&1

{
    echo "Flashing $TARGET_PROCESS_DISPLAY_NAME lifecycle probe"
    "$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$PROBE_IMAGE"
} >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

{
    echo "Waiting for early adb-visible window"
} >>"$SUMMARY_PATH"
wait_for_adb_shell

EARLY_OBSERVED_TARGET_PROCESS_PS_LINE=""
EARLY_CAPTURE_REASON="window-timeout-before-boot_completed"
EARLY_OBSERVED_BOOT_COMPLETED="$(getprop_value sys.boot_completed)"
EARLY_OBSERVED_BOOT_COMPLETED_AT=""
EARLY_CAPTURE_DEADLINE=$((SECONDS + EARLY_CAPTURE_WINDOW_SECONDS))

while [ "$SECONDS" -lt "$EARLY_CAPTURE_DEADLINE" ]; do
    EARLY_OBSERVED_BOOT_COMPLETED="$(getprop_value sys.boot_completed)"
    if [ "$EARLY_OBSERVED_BOOT_COMPLETED" = "1" ] && [ -z "$EARLY_OBSERVED_BOOT_COMPLETED_AT" ]; then
        EARLY_OBSERVED_BOOT_COMPLETED_AT="$(date -u +%Y%m%dT%H%M%SZ)"
    fi
    EARLY_OBSERVED_TARGET_PROCESS_PS_LINE="$(target_process_ps_line)"
    if [ -n "$EARLY_OBSERVED_TARGET_PROCESS_PS_LINE" ]; then
        EARLY_CAPTURE_REASON="target-process-seen"
        break
    fi
    sleep "$EARLY_POLL_INTERVAL_SECONDS"
done

if [ -z "$EARLY_OBSERVED_TARGET_PROCESS_PS_LINE" ] && [ "$EARLY_OBSERVED_BOOT_COMPLETED" = "1" ]; then
    EARLY_CAPTURE_REASON="window-timeout-after-boot_completed"
fi

{
    echo "early_capture_reason=$EARLY_CAPTURE_REASON"
    echo "early_observed_boot_completed=$EARLY_OBSERVED_BOOT_COMPLETED"
    echo "early_observed_boot_completed_at=$EARLY_OBSERVED_BOOT_COMPLETED_AT"
    echo "early_observed_target_process_ps_line=$EARLY_OBSERVED_TARGET_PROCESS_PS_LINE"
    echo "Capturing early probe evidence"
    TARGET_PROCESS_NAME="$TARGET_PROCESS_NAME" \
    TARGET_PROCESS_PREFIX="$TARGET_PROCESS_PREFIX" \
    TARGET_MARKER_PATH="$TARGET_MARKER_PATH" \
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

EARLY_EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
EARLY_TARGET_PROCESS_PS_LINE="$(grep -F "$TARGET_PROCESS_NAME" "$EARLY_EVIDENCE_DIR/ps-all.txt" 2>/dev/null | head -1 | trim_cr || true)"
EARLY_TARGET_PROCESS_PID="$(first_line_or_empty "$EARLY_EVIDENCE_DIR/${TARGET_PROCESS_PREFIX}-pid.txt")"
EARLY_TARGET_PROCESS_PARENT_PID="$(first_line_or_empty "$EARLY_EVIDENCE_DIR/${TARGET_PROCESS_PREFIX}-parent-pid.txt")"
EARLY_TARGET_MARKER_LINE="$(first_line_or_empty "$EARLY_EVIDENCE_DIR/target-marker.txt")"
EARLY_BOOT_COMPLETED="$(summary_field boot_completed "$EARLY_EVIDENCE_DIR/summary.txt")"
EARLY_PROC_UPTIME="$(first_line_or_empty "$EARLY_EVIDENCE_DIR/proc-uptime.txt")"

{
    echo "Waiting for boot_completed before late evidence capture"
} >>"$SUMMARY_PATH"
wait_for_boot_completed
sleep "$POST_BOOT_COMPLETED_SETTLE_SECONDS"

{
    echo "late_observed_boot_completed=$(getprop_value sys.boot_completed)"
    echo "Capturing late probe evidence"
    TARGET_PROCESS_NAME="$TARGET_PROCESS_NAME" \
    TARGET_PROCESS_PREFIX="$TARGET_PROCESS_PREFIX" \
    TARGET_MARKER_PATH="$TARGET_MARKER_PATH" \
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh"
} >>"$SUMMARY_PATH" 2>&1

LATE_EVIDENCE_DIR="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
LATE_TARGET_PROCESS_PS_LINE="$(grep -F "$TARGET_PROCESS_NAME" "$LATE_EVIDENCE_DIR/ps-all.txt" 2>/dev/null | head -1 | trim_cr || true)"
LATE_TARGET_PROCESS_PID="$(first_line_or_empty "$LATE_EVIDENCE_DIR/${TARGET_PROCESS_PREFIX}-pid.txt")"
LATE_TARGET_PROCESS_PARENT_PID="$(first_line_or_empty "$LATE_EVIDENCE_DIR/${TARGET_PROCESS_PREFIX}-parent-pid.txt")"
LATE_TARGET_MARKER_LINE="$(first_line_or_empty "$LATE_EVIDENCE_DIR/target-marker.txt")"
LATE_BOOT_COMPLETED="$(summary_field boot_completed "$LATE_EVIDENCE_DIR/summary.txt")"
LATE_PROC_UPTIME="$(first_line_or_empty "$LATE_EVIDENCE_DIR/proc-uptime.txt")"

{
    echo "early_probe_evidence_dir=$EARLY_EVIDENCE_DIR"
    echo "early_probe_boot_completed=$EARLY_BOOT_COMPLETED"
    echo "early_probe_proc_uptime=$EARLY_PROC_UPTIME"
    echo "early_probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$EARLY_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "early_probe_target_process_ps_line=$EARLY_TARGET_PROCESS_PS_LINE"
    echo "early_probe_target_process_pid=$EARLY_TARGET_PROCESS_PID"
    echo "early_probe_target_process_parent_pid=$EARLY_TARGET_PROCESS_PARENT_PID"
    echo "early_probe_target_process_signal=$([ -n "$EARLY_TARGET_PROCESS_PS_LINE" ] && echo yes || echo no)"
    echo "early_probe_target_marker_line=$EARLY_TARGET_MARKER_LINE"
    echo "early_probe_target_marker_signal=$(marker_signal_value "$EARLY_TARGET_MARKER_LINE")"
    echo "late_probe_evidence_dir=$LATE_EVIDENCE_DIR"
    echo "late_probe_boot_completed=$LATE_BOOT_COMPLETED"
    echo "late_probe_proc_uptime=$LATE_PROC_UPTIME"
    echo "late_probe_control_prop_line=$(grep -F "[$CONTROL_PROP_KEY]:" "$LATE_EVIDENCE_DIR/getprop.txt" | head -1 | trim_cr || true)"
    echo "late_probe_target_process_ps_line=$LATE_TARGET_PROCESS_PS_LINE"
    echo "late_probe_target_process_pid=$LATE_TARGET_PROCESS_PID"
    echo "late_probe_target_process_parent_pid=$LATE_TARGET_PROCESS_PARENT_PID"
    echo "late_probe_target_process_signal=$([ -n "$LATE_TARGET_PROCESS_PS_LINE" ] && echo yes || echo no)"
    echo "late_probe_target_marker_line=$LATE_TARGET_MARKER_LINE"
    echo "late_probe_target_marker_signal=$(marker_signal_value "$LATE_TARGET_MARKER_LINE")"
    echo "Restoring stock init_boot"
} >>"$SUMMARY_PATH"

"$SCRIPT_DIR/fastboot-flash-pixel-10-pro-xl-init-boot.sh" "$STOCK_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

wait_for_boot_completed

{
    echo "postrestore_adb_state=$(adb get-state)"
    echo "postrestore_boot_completed=$(getprop_value sys.boot_completed)"
    echo "postrestore_control_prop=$(getprop_value "$CONTROL_PROP_KEY")"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
