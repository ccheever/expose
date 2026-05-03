#!/bin/bash
# Expose OS - Pixel 10 Pro XL stock-state capture
# @ref LLP 0105#phase-0-stock-capture-and-restore-confidence — capture stock Android facts before destructive changes so the Pixel path stays reversible and evidence-backed

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/stock-state"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
LABEL=""
FAILURES=()

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

capture_required() {
    local target="$1"
    local label="$2"
    shift
    shift
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    echo "ERROR: Required capture failed: $label" >&2
    echo "See: $target" >&2
    exit 1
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

adb_cmd() {
    # @ref LLP 0126#first-rule-find-the-host-before-the-phone - build-machine hosts multiple phones; stock captures must pin the intended serial.
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

capture_exec_out_text() {
    local remote_path="$1"
    local target="$2"
    if adb_cmd exec-out cat "$remote_path" 2>/dev/null | tr -d '\000' >"$target"; then
        return 0
    fi
    return 0
}

trim_cr() {
    tr -d '\r'
}

assert_adb_product() {
    local product

    product="$(adb_cmd shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

capture_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='trusty|titan|avb|verifiedboot|verity|ramoops|pstore|tensor|gxp|powervr|pvr|rogue|drm|dsi|panel|touch|fingerprint|wlan|wifi|bluetooth|modem|shannon|vendor_kernel_boot|vendor_boot|bootloader'

    if command -v rg >/dev/null 2>&1; then
        adb_cmd logcat -b all -d | rg -i "$pattern" >"$target" || true
    else
        adb_cmd logcat -b all -d | grep -Ei "$pattern" >"$target" || true
    fi
}

prop_from_capture() {
    local prop_name="$1"
    local prop_file="$2"

    awk -F'[][]' -v key="$prop_name" '$2 == key { print $4; exit }' "$prop_file"
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --label)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --label requires a value." >&2
                exit 1
            fi
            LABEL="$2"
            shift 2
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            exit 1
            ;;
    esac
done

if [ -n "$LABEL" ]; then
    OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${LABEL}"
else
    OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
fi

require_command adb

if ! adb_cmd get-state >/dev/null 2>&1; then
    echo "ERROR: No authorized adb device is connected." >&2
    echo "Enable USB debugging, connect the phone, and accept the host key prompt." >&2
    exit 1
fi

assert_adb_product
mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

capture_required "$OUTPUT_DIR/getprop.txt" "getprop" adb_cmd shell getprop

{
    echo "timestamp_utc=$STAMP"
    echo "label=${LABEL:-}"
    echo "serial=$(adb_cmd get-serialno)"
    echo "product=$(prop_from_capture ro.product.device "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "name=$(prop_from_capture ro.product.name "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "model=$(prop_from_capture ro.product.model "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "hardware=$(prop_from_capture ro.hardware "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "platform=$(prop_from_capture ro.board.platform "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "soc_manufacturer=$(prop_from_capture ro.soc.manufacturer "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "soc_model=$(prop_from_capture ro.soc.model "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "gpu_egl=$(prop_from_capture ro.hardware.egl "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "gpu_vulkan=$(prop_from_capture ro.hardware.vulkan "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "hardware_sku=$(prop_from_capture ro.boot.hardware.sku "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "build_id=$(prop_from_capture ro.build.id "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "build_fingerprint=$(prop_from_capture ro.build.fingerprint "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "bootloader=$(prop_from_capture ro.boot.bootloader "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "slot_suffix=$(prop_from_capture ro.boot.slot_suffix "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "bootloader_state=$(prop_from_capture ro.boot.vbmeta.device_state "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "verifiedbootstate=$(prop_from_capture ro.boot.verifiedbootstate "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "flash_locked=$(prop_from_capture ro.boot.flash.locked "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "first_api_level=$(prop_from_capture ro.product.first_api_level "$OUTPUT_DIR/getprop.txt" | trim_cr)"
    echo "baseband=$(prop_from_capture gsm.version.baseband "$OUTPUT_DIR/getprop.txt" | trim_cr)"
} >"$OUTPUT_DIR/summary.txt"

capture_optional "$OUTPUT_DIR/cpuinfo.txt" "cpuinfo" adb_cmd shell cat /proc/cpuinfo
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb_cmd shell cat /proc/version
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb_cmd shell cat /proc/cmdline
capture_required "$OUTPUT_DIR/dumpsys-display.txt" "dumpsys-display" adb_cmd shell dumpsys display
capture_optional "$OUTPUT_DIR/surfaceflinger.txt" "surfaceflinger" adb_cmd shell dumpsys SurfaceFlinger
capture_optional "$OUTPUT_DIR/wm-size.txt" "wm-size" adb_cmd shell wm size
capture_optional "$OUTPUT_DIR/wm-density.txt" "wm-density" adb_cmd shell wm density
capture_optional "$OUTPUT_DIR/getevent-lp.txt" "getevent-lp" adb_cmd shell getevent -lp
capture_required "$OUTPUT_DIR/service-list.txt" "service-list" adb_cmd shell service list
capture_optional "$OUTPUT_DIR/dev-block-by-name.txt" "dev-block-by-name" adb_cmd shell ls -l /dev/block/by-name
capture_optional "$OUTPUT_DIR/proc-device-tree-ls.txt" "proc-device-tree-ls" adb_cmd shell ls -R /proc/device-tree
capture_exec_out_text /proc/device-tree/model "$OUTPUT_DIR/device-tree-model.txt"
capture_exec_out_text /proc/device-tree/compatible "$OUTPUT_DIR/device-tree-compatible.txt"
capture_filtered_logcat "$OUTPUT_DIR/logcat-hardware-snippets.txt"

for mode_path in \
    /sys/class/drm/card0-DSI-1/modes \
    /sys/class/drm/card0-DSI-1/mode \
    /sys/class/graphics/fb0/modes
do
    capture_optional "$OUTPUT_DIR/display-modes.txt" "display-modes:$mode_path" adb_cmd shell cat "$mode_path"
    if [ -s "$OUTPUT_DIR/display-modes.txt" ]; then
        break
    fi
done

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved stock-state bundle to: $OUTPUT_DIR"
