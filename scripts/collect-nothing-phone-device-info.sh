#!/bin/bash
# Expose OS — Nothing Phone (4a) Pro stock-state capture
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

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

capture() {
    local target="$1"
    shift
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    return 0
}

capture_exec_out_text() {
    local remote_path="$1"
    local target="$2"
    if adb exec-out cat "$remote_path" 2>/dev/null | perl -0pe 's/\0//g' >"$target"; then
        return 0
    fi
    return 0
}

trim_cr() {
    tr -d '\r'
}

require_command adb
require_command perl

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: No authorized adb device is connected." >&2
    echo "Enable USB debugging, connect the phone, and accept the host key prompt." >&2
    exit 1
fi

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

capture "$OUTPUT_DIR/getprop.txt" adb shell getprop
capture "$OUTPUT_DIR/cpuinfo.txt" adb shell cat /proc/cpuinfo
capture "$OUTPUT_DIR/proc-version.txt" adb shell cat /proc/version
capture "$OUTPUT_DIR/proc-cmdline.txt" adb shell cat /proc/cmdline
capture "$OUTPUT_DIR/dumpsys-display.txt" adb shell dumpsys display
capture "$OUTPUT_DIR/surfaceflinger.txt" adb shell dumpsys SurfaceFlinger
capture "$OUTPUT_DIR/wm-size.txt" adb shell wm size
capture "$OUTPUT_DIR/wm-density.txt" adb shell wm density
capture "$OUTPUT_DIR/getevent-lp.txt" adb shell getevent -lp
capture "$OUTPUT_DIR/service-list.txt" adb shell service list
capture "$OUTPUT_DIR/logcat-hardware-snippets.txt" bash -lc "adb logcat -d | rg -i 'fts|focal|goodix|touch|panel|dsi|display|mdss|drm|adreno|a7|ath1|wlan|bluetooth|qca|qrtr|qmi|modem|sun' || true"
capture "$OUTPUT_DIR/display-modes.txt" adb shell cat /sys/class/drm/card0-DSI-1/modes
if [ ! -s "$OUTPUT_DIR/display-modes.txt" ]; then
    capture "$OUTPUT_DIR/display-modes.txt" adb shell cat /sys/class/graphics/fb0/modes
fi
capture_exec_out_text /proc/device-tree/model "$OUTPUT_DIR/device-tree-model.txt"
capture_exec_out_text /proc/device-tree/compatible "$OUTPUT_DIR/device-tree-compatible.txt"
capture "$OUTPUT_DIR/proc-device-tree-ls.txt" adb shell ls -R /proc/device-tree

echo "Saved stock-state bundle to: $OUTPUT_DIR"
