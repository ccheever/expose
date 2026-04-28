#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock-state capture
#
# Capture the non-destructive hardware and software state that is readable
# over adb before modifying the device further.
#
# Usage: ./collect-nothing-phone-device-info.sh

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/stock-state"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
FAILURES=()

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

capture_optional() {
    local target="$1"
    local label="$2"
    shift
    shift
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    FAILURES+=("$label")
    return 0
}

capture_exec_out_text_optional() {
    local remote_path="$1"
    local target="$2"
    local label="$3"

    if adb exec-out cat "$remote_path" 2>/dev/null | perl -0pe 's/\0//g' >"$target"; then
        return 0
    fi

    FAILURES+=("$label")
    return 0
}

capture_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='fts|focal|goodix|touch|panel|dsi|display|mdss|drm|adreno|kgsl|gpu|ath1|wlan|bluetooth|qca|cnss|wcn|qrtr|qmi|modem|rmtfs|remoteproc|camera|camx|chi|sensor|gyro|accel|proximity|magnet|light'

    if command -v rg >/dev/null 2>&1; then
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -d | rg -i '$pattern' || true"
    else
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -d | grep -Ei '$pattern' || true"
    fi
}

trim_cr() {
    tr -d '\r'
}

assert_adb_product() {
    local product

    if [ -z "$EXPECTED_ADB_PRODUCT" ]; then
        return 0
    fi

    product="$(adb shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to capture adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

require_command adb
require_command perl

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: No authorized adb device is connected." >&2
    echo "Enable USB debugging, connect the phone, and accept the host key prompt." >&2
    exit 1
fi

assert_adb_product

mkdir -p "$OUTPUT_DIR"
ln -sfn "$STAMP" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$(adb get-serialno)"
    echo "product=$(adb shell getprop ro.product.device | trim_cr)"
    echo "model=$(adb shell getprop ro.product.model | trim_cr)"
    echo "hardware=$(adb shell getprop ro.hardware | trim_cr)"
    echo "platform=$(adb shell getprop ro.board.platform | trim_cr)"
    echo "soc_model=$(adb shell getprop ro.soc.model | trim_cr)"
    echo "gpu_egl=$(adb shell getprop ro.hardware.egl | trim_cr)"
    echo "gpu_vulkan=$(adb shell getprop ro.hardware.vulkan | trim_cr)"
    echo "build_fingerprint=$(adb shell getprop ro.build.fingerprint | trim_cr)"
    echo "bootloader=$(adb shell getprop ro.boot.bootloader | trim_cr)"
    echo "slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "bootloader_state=$(adb shell getprop ro.boot.vbmeta.device_state | trim_cr)"
    echo "baseband=$(adb shell getprop gsm.version.baseband | trim_cr)"
    echo "default_network=$(adb shell getprop ro.telephony.default_network | trim_cr)"
} >"$OUTPUT_DIR/summary.txt"

capture_optional "$OUTPUT_DIR/getprop.txt" "getprop" adb shell getprop
capture_optional "$OUTPUT_DIR/cpuinfo.txt" "cpuinfo" adb shell cat /proc/cpuinfo
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb shell cat /proc/version
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb shell cat /proc/cmdline
capture_optional "$OUTPUT_DIR/dumpsys-display.txt" "dumpsys-display" adb shell dumpsys display
capture_optional "$OUTPUT_DIR/surfaceflinger.txt" "surfaceflinger" adb shell dumpsys SurfaceFlinger
capture_optional "$OUTPUT_DIR/wm-size.txt" "wm-size" adb shell wm size
capture_optional "$OUTPUT_DIR/wm-density.txt" "wm-density" adb shell wm density
capture_optional "$OUTPUT_DIR/getevent-lp.txt" "getevent-lp" adb shell getevent -lp
capture_optional "$OUTPUT_DIR/service-list.txt" "service-list" adb shell service list
# @ref LLP 0118#9-immediate-driver-study-workstream - clean driver-study evidence
capture_optional "$OUTPUT_DIR/dumpsys-sensorservice.txt" "dumpsys-sensorservice" adb shell dumpsys sensorservice
capture_optional "$OUTPUT_DIR/dumpsys-media-camera.txt" "dumpsys-media-camera" adb shell dumpsys media.camera
capture_optional "$OUTPUT_DIR/dumpsys-connectivity.txt" "dumpsys-connectivity" adb shell dumpsys connectivity
capture_filtered_logcat "$OUTPUT_DIR/logcat-hardware-snippets.txt"
capture_optional "$OUTPUT_DIR/display-modes.txt" "display-modes-drm" adb shell cat /sys/class/drm/card0-DSI-1/modes
if [ ! -s "$OUTPUT_DIR/display-modes.txt" ]; then
    capture_optional "$OUTPUT_DIR/display-modes.txt" "display-modes-fb" adb shell cat /sys/class/graphics/fb0/modes
fi
capture_exec_out_text_optional /proc/device-tree/model "$OUTPUT_DIR/device-tree-model.txt" "device-tree-model"
capture_exec_out_text_optional /proc/device-tree/compatible "$OUTPUT_DIR/device-tree-compatible.txt" "device-tree-compatible"
capture_optional "$OUTPUT_DIR/proc-device-tree-ls.txt" "proc-device-tree-ls" adb shell ls -R /proc/device-tree

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved stock-state bundle to: $OUTPUT_DIR"
