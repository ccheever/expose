#!/bin/bash
# Expose OS - Pixel 10a stock admission capture
# @ref LLP 0134#p-lavender — Pixel 10a must prove its own identity before D6 probes

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/stock-state"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LABEL="p-lavender-admission"
SERIAL="${ANDROID_SERIAL:-}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-}"
FAILURES=()

usage() {
    cat >&2 <<'EOF'
Usage: scripts/capture-pixel-10a-stock-admission.sh [--serial SERIAL] [--label LABEL] [--expected-product PRODUCT]

Runs a read-only Pixel 10a stock Android admission capture. If --serial is not
provided, the script may list transports with `adb devices -l` and choose one
ADB-visible candidate whose listing identifies Pixel 10a / stallion. All target
reads after discovery use `adb -s SERIAL`.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

trim_cr() {
    tr -d '\r'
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

prop_from_capture() {
    local prop_name="$1"
    local prop_file="$2"

    awk -F'[][]' -v key="$prop_name" '$2 == key { print $4; exit }' "$prop_file"
}

capture_exec_out_text() {
    local remote_path="$1"
    local target="$2"
    if adb -s "$SERIAL" exec-out cat "$remote_path" 2>/dev/null | tr -d '\000' >"$target"; then
        return 0
    fi
    return 0
}

find_adb_candidate() {
    local devices_file="$1"

    awk '
        $2 == "device" &&
        ($0 ~ /product:stallion/ || $0 ~ /model:Pixel_10a/ || $0 ~ /device:stallion/) {
            print $1
        }
    ' "$devices_file"
}

assert_target_state() {
    local state

    state="$(adb -s "$SERIAL" get-state 2>/dev/null | trim_cr || true)"
    if [ "$state" != "device" ]; then
        echo "ERROR: ADB serial '$SERIAL' is not in device state (state='$state')." >&2
        exit 1
    fi
}

assert_expected_product_if_set() {
    local product

    if [ -z "$EXPECTED_ADB_PRODUCT" ]; then
        return 0
    fi

    product="$(adb -s "$SERIAL" shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing serial '$SERIAL' product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --serial)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --serial requires a value." >&2
                exit 1
            fi
            SERIAL="$2"
            shift 2
            ;;
        --label)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --label requires a value." >&2
                exit 1
            fi
            LABEL="$2"
            shift 2
            ;;
        --expected-product)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --expected-product requires a value." >&2
                exit 1
            fi
            EXPECTED_ADB_PRODUCT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
done

require_command adb
OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${LABEL}"
mkdir -p "$OUTPUT_DIR"

capture_required "$OUTPUT_DIR/adb-devices-l.txt" "adb-devices-l" adb devices -l
if command -v fastboot >/dev/null 2>&1; then
    capture_optional "$OUTPUT_DIR/fastboot-devices-l.txt" "fastboot-devices-l" fastboot devices -l
fi

if [ -z "$SERIAL" ]; then
    mapfile -t candidates < <(find_adb_candidate "$OUTPUT_DIR/adb-devices-l.txt")
    if [ "${#candidates[@]}" -ne 1 ]; then
        echo "ERROR: Expected exactly one ADB-visible Pixel 10a/stallion candidate; found ${#candidates[@]}." >&2
        echo "See: $OUTPUT_DIR/adb-devices-l.txt" >&2
        exit 1
    fi
    SERIAL="${candidates[0]}"
fi

assert_target_state
assert_expected_product_if_set

ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "label=$LABEL"
    echo "serial=$SERIAL"
    echo "host=$(hostname)"
    echo "script=$0"
} >"$OUTPUT_DIR/manifest.txt"

capture_required "$OUTPUT_DIR/getprop.txt" "getprop" adb -s "$SERIAL" shell getprop

{
    echo "timestamp_utc=$STAMP"
    echo "label=$LABEL"
    echo "serial=$SERIAL"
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

capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb -s "$SERIAL" shell cat /proc/cmdline
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb -s "$SERIAL" shell cat /proc/version
capture_optional "$OUTPUT_DIR/cpuinfo.txt" "cpuinfo" adb -s "$SERIAL" shell cat /proc/cpuinfo
capture_optional "$OUTPUT_DIR/dev-block-by-name.txt" "dev-block-by-name" adb -s "$SERIAL" shell ls -l /dev/block/by-name
capture_optional "$OUTPUT_DIR/dumpsys-display.txt" "dumpsys-display" adb -s "$SERIAL" shell dumpsys display
capture_optional "$OUTPUT_DIR/surfaceflinger.txt" "surfaceflinger" adb -s "$SERIAL" shell dumpsys SurfaceFlinger
capture_optional "$OUTPUT_DIR/wm-size.txt" "wm-size" adb -s "$SERIAL" shell wm size
capture_optional "$OUTPUT_DIR/wm-density.txt" "wm-density" adb -s "$SERIAL" shell wm density
capture_optional "$OUTPUT_DIR/getevent-lp.txt" "getevent-lp" adb -s "$SERIAL" shell getevent -lp
capture_exec_out_text /proc/device-tree/model "$OUTPUT_DIR/device-tree-model.txt"
capture_exec_out_text /proc/device-tree/compatible "$OUTPUT_DIR/device-tree-compatible.txt"

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved Pixel 10a stock admission bundle to: $OUTPUT_DIR"
