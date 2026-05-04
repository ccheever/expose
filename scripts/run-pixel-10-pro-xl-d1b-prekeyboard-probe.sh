#!/bin/bash
# Expose OS - Pixel 10 Pro XL D1b no-handoff pre-keyboard probe runner
# @ref LLP 0120#d1-display-path-decision-all-active-lanes - Pixel D1b must distinguish stock display inference from no-handoff phone evidence
# @ref LLP 0108#operational-implications-for-phase-0 - Pixel init_boot writes stay bounded by an immediate stock restore path

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh

Runs a prepared Pixel D1b init_boot image that:
  - runs expose-init as PID 1 without handing off to stock init;
  - loads the conservative UFS + display DRM module list;
  - records pre-keyboard display/DRI/fb/tty status;
  - exits back to bootloader, restores stock init_boot, boots Android, then
    captures previous-boot pmsg/logcat evidence.

Important optional environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to Pixel serial 58160DLCQ001ZL.
  PROBE_INIT_BOOT_IMAGE              Prepared D1b init_boot image.
  EXPECTED_PROBE_INIT_BOOT_SHA256    Optional SHA-256 guard for the probe image.
  PROBE_BOOT_IMAGE                   Source common/GKI boot image to fastboot boot.
  STOCK_INIT_BOOT_IMAGE              Stock init_boot image to restore.
  SUMMARY_PATH                       Output summary path.
  WAIT_FOR_FASTBOOT_RETURN_SECONDS   Defaults to 600; Pixel no-handoff display
                                     probes have returned after several minutes.
  RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS
                                     Defaults to 600; if the primary wait
                                     times out, keep watching for fastboot and
                                     restore stock before failing.
  POLL_LOG_PATH                      Host USB visibility poll log.
  USB_POLL_INTERVAL_SECONDS          Defaults to 10.
  ENABLE_LINUX_ACM_MONITOR           Set to 1 to run the Linux ttyACM monitor.
  ACM_MONITOR_OUTPUT_DIR             Output directory for the ttyACM monitor.
  METADATA_ACONFIG_PATTERNS          Optional space-separated filename globs
                                     under /metadata/aconfig to pull after
                                     stock Android returns.
EOF
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/images"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

PIXEL_SERIAL="${PIXEL_SERIAL:-58160DLCQ001ZL}"
ADB_SERIAL="${ANDROID_SERIAL:-$PIXEL_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"

PROBE_LABEL="${PROBE_LABEL:-pixel-d1b-display-drm-core-prekbd-nohandoff-001}"
PROBE_INIT_BOOT_IMAGE="${PROBE_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/images/pixel-d1b-display-drm-core-prekbd-nohandoff-001/init_boot.img}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-047c2de0722c3d98f08a8fcfe931773d73bc5bb3ce37c0d57daeb954605bc552}"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002/boot.img}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
SUMMARY_PATH="${SUMMARY_PATH:-$OUTPUT_ROOT/pixel-d1b-prekeyboard-$STAMP.summary.txt}"
POLL_LOG_PATH="${POLL_LOG_PATH:-${SUMMARY_PATH%.summary.txt}.poll.txt}"
WAIT_FOR_FASTBOOT_RETURN_SECONDS="${WAIT_FOR_FASTBOOT_RETURN_SECONDS:-600}"
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS="${RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS:-600}"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-180}"
WAIT_FOR_BOOT_COMPLETED_SECONDS="${WAIT_FOR_BOOT_COMPLETED_SECONDS:-180}"
POST_RESTORE_SETTLE_SECONDS="${POST_RESTORE_SETTLE_SECONDS:-5}"
USB_POLL_INTERVAL_SECONDS="${USB_POLL_INTERVAL_SECONDS:-10}"
ENABLE_LINUX_ACM_MONITOR="${ENABLE_LINUX_ACM_MONITOR:-0}"
ACM_MONITOR_OUTPUT_DIR="${ACM_MONITOR_OUTPUT_DIR:-${SUMMARY_PATH%.summary.txt}.acm-monitor}"
ACM_MONITOR_OPEN_TIMEOUT_SECONDS="${ACM_MONITOR_OPEN_TIMEOUT_SECONDS:-$WAIT_FOR_FASTBOOT_RETURN_SECONDS}"
ACM_MONITOR_CAPTURE_SECONDS="${ACM_MONITOR_CAPTURE_SECONDS:-$WAIT_FOR_FASTBOOT_RETURN_SECONDS}"
ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS="${ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS:-2}"
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-/data/local/tmp/expose-stage0-marker.txt}"
DURABLE_STAGE0_MARKER_PATH="${DURABLE_STAGE0_MARKER_PATH:-/metadata/aconfig/boot/expose-pixel-d4-typec-ladder-live.txt}"
METADATA_ACONFIG_PATTERNS="${METADATA_ACONFIG_PATTERNS:-}"

PROBE_FLASHED=0
INIT_BOOT_PARTITION=""
ACM_MONITOR_PID=""

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

trim_cr() {
    tr -d '\r'
}

sha256_file() {
    sha256sum "$1" | awk '{ print $1 }'
}

adb_cmd() {
    adb -s "$ADB_SERIAL" "$@"
}

fastboot_cmd() {
    fastboot -s "$FASTBOOT_SERIAL" "$@"
}

getprop_value() {
    local key="$1"
    adb_cmd shell getprop "$key" 2>/dev/null | trim_cr
}

fastboot_has_target() {
    fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
}

list_node_glob() {
    local node
    local found=0

    for node in "$@"; do
        if [ -e "$node" ]; then
            found=1
            ls -l "$node"
        fi
    done

    if [ "$found" -eq 0 ]; then
        echo "none"
    fi
}

capture_host_usb_snapshot() {
    local label="$1"

    {
        echo "=== $label seconds=$SECONDS utc=$(date -u +%Y%m%dT%H%M%SZ) ==="
        echo "[adb devices]"
        adb devices || true
        echo "[fastboot devices]"
        fastboot devices || true
        if command -v lsusb >/dev/null 2>&1; then
            echo "[lsusb pixel/expose/google]"
            lsusb | grep -Ei '18d1|1d6b|Google|Pixel|Expose' || true
        fi
        echo "[ttyACM]"
        list_node_glob /dev/ttyACM*
        echo "[hidraw]"
        list_node_glob /dev/hidraw*
        echo "[input-events]"
        list_node_glob /dev/input/event*
    } >>"$POLL_LOG_PATH" 2>&1
}

assert_adb_product() {
    local product

    product="$(getprop_value ro.product.device || true)"
    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing adb product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

assert_fastboot_product() {
    local product

    product="$(
        fastboot_cmd getvar product 2>&1 |
            awk -F': ' '$1 ~ /product/ { print $2; exit }' |
            trim_cr
    )"
    if [ "$product" != "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        echo "ERROR: Refusing fastboot product '$product'; expected '$EXPECTED_FASTBOOT_PRODUCT'." >&2
        exit 1
    fi
}

wait_for_fastboot() {
    local timeout="$1"
    local deadline=$((SECONDS + timeout))

    while [ "$SECONDS" -lt "$deadline" ]; do
        if fastboot_has_target; then
            return 0
        fi
        sleep 1
    done
    return 1
}

wait_for_fastboot_return_with_poll() {
    local timeout="$1"
    local deadline=$((SECONDS + timeout))
    local last_poll=0

    : >"$POLL_LOG_PATH"
    capture_host_usb_snapshot "probe-wait-start"
    last_poll="$SECONDS"

    while [ "$SECONDS" -lt "$deadline" ]; do
        if fastboot_has_target; then
            capture_host_usb_snapshot "probe-fastboot-return"
            return 0
        fi

        if [ $((SECONDS - last_poll)) -ge "$USB_POLL_INTERVAL_SECONDS" ]; then
            capture_host_usb_snapshot "probe-wait"
            last_poll="$SECONDS"
        fi
        sleep 1
    done

    capture_host_usb_snapshot "probe-wait-timeout"
    return 1
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))

    adb_cmd wait-for-device
    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_cmd shell true >/dev/null 2>&1; then
            return 0
        fi
        sleep 1
    done

    echo "ERROR: Timed out waiting for adb shell (${WAIT_FOR_ADB_SECONDS}s)." >&2
    exit 1
}

wait_for_boot_completed() {
    local deadline=$((SECONDS + WAIT_FOR_BOOT_COMPLETED_SECONDS))

    wait_for_adb_shell
    while [ "$SECONDS" -lt "$deadline" ]; do
        if [ "$(getprop_value sys.boot_completed)" = "1" ]; then
            return 0
        fi
        sleep 2
    done

    echo "ERROR: Timed out waiting for sys.boot_completed=1 (${WAIT_FOR_BOOT_COMPLETED_SECONDS}s)." >&2
    exit 1
}

restore_stock_if_needed() {
    if [ "$PROBE_FLASHED" -eq 0 ]; then
        return
    fi

    {
        echo "trap_restore_begin=1"
        if ! fastboot_has_target; then
            if adb_cmd get-state >/dev/null 2>&1; then
                adb_cmd reboot bootloader || true
                wait_for_fastboot 60 || true
            fi
        fi
        if fastboot_has_target; then
            assert_fastboot_product
            fastboot_cmd flash "$INIT_BOOT_PARTITION" "$STOCK_INIT_BOOT_IMAGE"
            fastboot_cmd reboot
            PROBE_FLASHED=0
            echo "trap_restore_done=1"
        else
            echo "trap_restore_done=0"
            echo "trap_restore_warning=no_adb_or_fastboot_target"
        fi
    } >>"$SUMMARY_PATH" 2>&1 || true
}

start_acm_monitor() {
    if [ "$ENABLE_LINUX_ACM_MONITOR" != "1" ]; then
        return 0
    fi

    mkdir -p "$(dirname "$ACM_MONITOR_OUTPUT_DIR")"
    "$SCRIPT_DIR/monitor-linux-usb-serial-console.sh" \
        --label "$PROBE_LABEL-acm-monitor" \
        --open-timeout "$ACM_MONITOR_OPEN_TIMEOUT_SECONDS" \
        --capture-seconds "$ACM_MONITOR_CAPTURE_SECONDS" \
        --first-write status \
        --first-write-delay "$ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS" \
        --output-dir "$ACM_MONITOR_OUTPUT_DIR" \
        >"$ACM_MONITOR_OUTPUT_DIR.stdout.txt" \
        2>"$ACM_MONITOR_OUTPUT_DIR.stderr.txt" &
    ACM_MONITOR_PID="$!"
    {
        echo "acm_monitor_enabled=1"
        echo "acm_monitor_pid=$ACM_MONITOR_PID"
        echo "acm_monitor_output_dir=$ACM_MONITOR_OUTPUT_DIR"
        echo "acm_monitor_stdout=$ACM_MONITOR_OUTPUT_DIR.stdout.txt"
        echo "acm_monitor_stderr=$ACM_MONITOR_OUTPUT_DIR.stderr.txt"
    } >>"$SUMMARY_PATH"
}

stop_acm_monitor() {
    if [ -z "$ACM_MONITOR_PID" ]; then
        return 0
    fi

    if kill -0 "$ACM_MONITOR_PID" >/dev/null 2>&1; then
        sleep 2
    fi
    if kill -0 "$ACM_MONITOR_PID" >/dev/null 2>&1; then
        kill "$ACM_MONITOR_PID" >/dev/null 2>&1 || true
    fi
    wait "$ACM_MONITOR_PID" >/dev/null 2>&1 || true
    ACM_MONITOR_PID=""
}

write_fastboot_return_restore_begin() {
    {
        echo "fastboot_return_product=$(fastboot_cmd getvar product 2>&1 | awk -F': ' '$1 ~ /product/ { print $2; exit }' | trim_cr)"
        echo "fastboot_return_slot=$(fastboot_cmd getvar current-slot 2>&1 | awk -F': ' '/current-slot/ { gsub(/\r/, "", $2); print $2; exit }')"
        echo "restore_stock_init_boot_begin=1"
    } >>"$SUMMARY_PATH"
}

cleanup() {
    stop_acm_monitor
    restore_stock_if_needed
}

capture_post_restore_evidence() {
    local evidence_dir

    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    PROBE_LABEL="$PROBE_LABEL-postrestore" \
    PROBE_BOOT_IMAGE="$PROBE_BOOT_IMAGE" \
    TARGET_MARKER_PATH="$TARGET_MARKER_PATH" \
    DURABLE_STAGE0_MARKER_PATH="$DURABLE_STAGE0_MARKER_PATH" \
    METADATA_ACONFIG_PATTERNS="$METADATA_ACONFIG_PATTERNS" \
    WAIT_FOR_ADB_SECONDS="$WAIT_FOR_ADB_SECONDS" \
    WAIT_FOR_BOOT_COMPLETED_SECONDS="$WAIT_FOR_BOOT_COMPLETED_SECONDS" \
    "$SCRIPT_DIR/collect-pixel-10-pro-xl-probe-evidence.sh" >>"$SUMMARY_PATH" 2>&1

    evidence_dir="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-evidence/latest")"
    echo "$evidence_dir"
}

require_command adb
require_command fastboot
require_command awk
require_command grep
require_command readlink
require_command sha256sum

if [ ! -f "$PROBE_INIT_BOOT_IMAGE" ]; then
    echo "ERROR: Probe init_boot image not found: $PROBE_INIT_BOOT_IMAGE" >&2
    exit 1
fi
if [ ! -f "$PROBE_BOOT_IMAGE" ]; then
    echo "ERROR: Probe boot image not found: $PROBE_BOOT_IMAGE" >&2
    exit 1
fi
if [ ! -f "$STOCK_INIT_BOOT_IMAGE" ]; then
    echo "ERROR: Stock init_boot image not found: $STOCK_INIT_BOOT_IMAGE" >&2
    exit 1
fi

PROBE_INIT_BOOT_SHA256="$(sha256_file "$PROBE_INIT_BOOT_IMAGE")"
if [ -n "$EXPECTED_PROBE_INIT_BOOT_SHA256" ] &&
        [ "$PROBE_INIT_BOOT_SHA256" != "$EXPECTED_PROBE_INIT_BOOT_SHA256" ]; then
    echo "ERROR: Probe init_boot SHA-256 mismatch." >&2
    echo "expected=$EXPECTED_PROBE_INIT_BOOT_SHA256" >&2
    echo "actual=$PROBE_INIT_BOOT_SHA256" >&2
    exit 1
fi

mkdir -p "$(dirname "$SUMMARY_PATH")"
trap cleanup EXIT

{
    echo "timestamp_utc=$STAMP"
    echo "summary_path=$SUMMARY_PATH"
    echo "probe_label=$PROBE_LABEL"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "probe_init_boot_image=$PROBE_INIT_BOOT_IMAGE"
    echo "probe_init_boot_image_sha256=$PROBE_INIT_BOOT_SHA256"
    echo "probe_boot_image=$PROBE_BOOT_IMAGE"
    echo "probe_boot_image_sha256=$(sha256_file "$PROBE_BOOT_IMAGE")"
    echo "stock_init_boot_image=$STOCK_INIT_BOOT_IMAGE"
    echo "stock_init_boot_image_sha256=$(sha256_file "$STOCK_INIT_BOOT_IMAGE")"
    echo "poll_log_path=$POLL_LOG_PATH"
    echo "usb_poll_interval_seconds=$USB_POLL_INTERVAL_SECONDS"
    echo "wait_for_fastboot_return_seconds=$WAIT_FOR_FASTBOOT_RETURN_SECONDS"
    echo "recovery_watch_after_timeout_seconds=$RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS"
    echo "enable_linux_acm_monitor=$ENABLE_LINUX_ACM_MONITOR"
    echo "acm_monitor_output_dir=$ACM_MONITOR_OUTPUT_DIR"
    echo "acm_monitor_open_timeout_seconds=$ACM_MONITOR_OPEN_TIMEOUT_SECONDS"
    echo "acm_monitor_capture_seconds=$ACM_MONITOR_CAPTURE_SECONDS"
    echo "acm_monitor_first_write_delay_seconds=$ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS"
    echo "target_marker_path=$TARGET_MARKER_PATH"
    echo "durable_stage0_marker_path=$DURABLE_STAGE0_MARKER_PATH"
    echo "metadata_aconfig_patterns=$METADATA_ACONFIG_PATTERNS"
    echo "host_user=$(id -un 2>/dev/null || true)"
    echo "host_groups=$(id -nG 2>/dev/null | tr ' ' ',' || true)"
    if command -v sudo >/dev/null 2>&1 && sudo -n true >/dev/null 2>&1; then
        echo "host_sudo_nopasswd=1"
    else
        echo "host_sudo_nopasswd=0"
    fi
    echo "preflight_adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "preflight_product=$(getprop_value ro.product.device || true)"
    echo "preflight_build_fingerprint=$(getprop_value ro.build.fingerprint || true)"
    echo "preflight_proc_version=$(adb_cmd shell cat /proc/version 2>/dev/null | trim_cr || true)"
} >"$SUMMARY_PATH"

assert_adb_product
adb_cmd reboot bootloader
if ! wait_for_fastboot 60; then
    echo "ERROR: Device did not enter fastboot." >&2
    exit 1
fi
assert_fastboot_product

ACTIVE_SLOT="$(
    fastboot_cmd getvar current-slot 2>&1 |
        awk -F': ' '/current-slot/ { gsub(/\r/, "", $2); print $2; exit }'
)"
if [ -z "$ACTIVE_SLOT" ]; then
    echo "ERROR: Could not determine active slot." >&2
    exit 1
fi
INIT_BOOT_PARTITION="init_boot_${ACTIVE_SLOT}"

{
    echo "active_slot=$ACTIVE_SLOT"
    echo "init_boot_partition=$INIT_BOOT_PARTITION"
    echo "flash_probe_init_boot_begin=1"
} >>"$SUMMARY_PATH"

fastboot_cmd flash "$INIT_BOOT_PARTITION" "$PROBE_INIT_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=1

echo "fastboot_boot_probe_begin=1" >>"$SUMMARY_PATH"
fastboot_cmd boot "$PROBE_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1
echo "fastboot_boot_probe_done=1" >>"$SUMMARY_PATH"
start_acm_monitor

if wait_for_fastboot_return_with_poll "$WAIT_FOR_FASTBOOT_RETURN_SECONDS"; then
    stop_acm_monitor
    echo "no_handoff_fastboot_return=1" >>"$SUMMARY_PATH"
    write_fastboot_return_restore_begin
else
    echo "no_handoff_fastboot_return=0" >>"$SUMMARY_PATH"
    if [ "$RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS" -gt 0 ]; then
        echo "recovery_watch_after_timeout_begin=1" >>"$SUMMARY_PATH"
        capture_host_usb_snapshot "recovery-watch-start"
        if wait_for_fastboot "$RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS"; then
            capture_host_usb_snapshot "recovery-watch-fastboot-return"
            echo "recovery_watch_after_timeout_return=1" >>"$SUMMARY_PATH"
            stop_acm_monitor
            write_fastboot_return_restore_begin
        else
            capture_host_usb_snapshot "recovery-watch-timeout"
            echo "recovery_watch_after_timeout_return=0" >>"$SUMMARY_PATH"
            echo "ERROR: Timed out waiting for no-handoff probe to return to fastboot." >&2
            exit 1
        fi
    else
        echo "ERROR: Timed out waiting for no-handoff probe to return to fastboot." >&2
        exit 1
    fi
fi

assert_fastboot_product
fastboot_cmd flash "$INIT_BOOT_PARTITION" "$STOCK_INIT_BOOT_IMAGE" >>"$SUMMARY_PATH" 2>&1
fastboot_cmd reboot >>"$SUMMARY_PATH" 2>&1
PROBE_FLASHED=0

wait_for_boot_completed
sleep "$POST_RESTORE_SETTLE_SECONDS"

EVIDENCE_DIR="$(capture_post_restore_evidence)"

{
    echo "postrestore_evidence_dir=$EVIDENCE_DIR"
    echo "postrestore_adb_state=$(adb_cmd get-state 2>/dev/null | trim_cr || true)"
    echo "postrestore_boot_completed=$(getprop_value sys.boot_completed)"
    echo "postrestore_build_fingerprint=$(getprop_value ro.build.fingerprint)"
    echo "postrestore_proc_version=$(adb_cmd shell cat /proc/version 2>/dev/null | trim_cr || true)"
    echo "postrestore_expose_stage0_last_count=$(grep -h -c 'EXPOSE-STAGE0' "$EVIDENCE_DIR"/logcat-last-*.txt 2>/dev/null | awk '{s+=$1} END {print s+0}')"
    echo "postrestore_pre_keyboard_count=$(grep -h -c 'pre_keyboard' "$EVIDENCE_DIR"/logcat-last-*.txt 2>/dev/null | awk '{s+=$1} END {print s+0}')"
    echo "postrestore_drm_marker_lines=$(grep -h 'pre_keyboard\\|stage0_poll\\|stage0_ufs\\|usb_.*bind\\|stage0_control\\|stage0_payload' "$EVIDENCE_DIR"/logcat-last-*.txt 2>/dev/null | tail -40 | tr '\n' '|' | trim_cr || true)"
    echo "postrestore_target_marker_compact=$(grep -E '^(mode|display_card0|display_card0_dev|display_mipi_dsi_bound|display_mipi_dsi_driver|display_primary_panel|payload_drm_inventory|payload_drm_target)=' "$EVIDENCE_DIR/target-marker.txt" 2>/dev/null | tr '\n' '|' | trim_cr || true)"
    echo "postrestore_durable_stage0_marker_compact=$(grep -E '^(version|kind|label|elapsed|host_delay_remaining|ladder_step|ladder_name|role_writes|sys_events|input_dev_entries|open_devices|key_events|last_code|last_value|last_name|led_ok|pixel_roles|pixel_drivers|typec|xhci|usb_counts|hidraw_entries|usb_power|tcpm_power|battery_status)=' "$EVIDENCE_DIR/durable-stage0-marker.txt" 2>/dev/null | tr '\n' '|' | trim_cr || true)"
    echo "result=done"
} >>"$SUMMARY_PATH"

cat "$SUMMARY_PATH"
