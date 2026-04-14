#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro stock-kernel probe runner
# @ref LLP 0110#week-2-reversible-probe-execution - the first allowed hardware execution target on the reserve unit is a reversible temporary probe
# @ref LLP 0112#canonical-layout - this runner should produce one self-describing evidence bundle per probe run

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-bundles}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LABEL="${LABEL:-stock-kernel-probe}"
BUNDLE_DIR="${BUNDLE_DIR:-$OUTPUT_ROOT/$STAMP-$LABEL}"
PROBE_IMAGE="${PROBE_IMAGE:-$EXPOSE_BUILD_ROOT/images/boot-expose-stock-kernel.img}"
ARCHIVE_ROOT_EFFECTIVE="${ARCHIVE_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635}"
STOCK_KERNEL_IMAGE_EFFECTIVE="${STOCK_KERNEL_IMAGE:-$ARCHIVE_ROOT_EFFECTIVE/unpacked/boot/kernel}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
PROBE_MARKER="${PROBE_MARKER:-froggerpro_stock_kernel_probe_$STAMP}"
PROBE_INIT_PATH="${PROBE_INIT_PATH:-/init}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
FASTBOOT_SERIAL_EFFECTIVE="${FASTBOOT_SERIAL:-$ADB_SERIAL}"

trim_cr() {
    tr -d '\r'
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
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
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

require_command adb
require_command sha256sum

find_probe_marker_hits() {
    local output_file="$1"

    if command -v rg >/dev/null 2>&1; then
        rg -n --fixed-strings "$PROBE_MARKER" \
            "$BUNDLE_DIR/postboot/logcat-all.txt" \
            "$BUNDLE_DIR/postboot/logcat-filtered.txt" \
            "$BUNDLE_DIR/postboot/proc-cmdline.txt" \
            >"$output_file" 2>/dev/null
        return $?
    fi

    grep -RnF "$PROBE_MARKER" \
        "$BUNDLE_DIR/postboot/logcat-all.txt" \
        "$BUNDLE_DIR/postboot/logcat-filtered.txt" \
        "$BUNDLE_DIR/postboot/proc-cmdline.txt" \
        >"$output_file" 2>/dev/null
}

if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
    echo "ERROR: Multiple adb devices are connected. Set ANDROID_SERIAL to the Nothing device." >&2
    exit 1
fi

if ! adb get-state >/dev/null 2>&1; then
    echo "ERROR: Device is not reachable over adb." >&2
    exit 1
fi

assert_adb_product

mkdir -p "$BUNDLE_DIR" "$BUNDLE_DIR/artifacts"
ln -sfn "$(basename "$BUNDLE_DIR")" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "label=$LABEL"
    echo "device_serial=$(adb get-serialno)"
    echo "device_product=$(adb shell getprop ro.product.device | trim_cr)"
    echo "device_model=$(adb shell getprop ro.product.model | trim_cr)"
    echo "android_serial_env=${ADB_SERIAL:-}"
    echo "fastboot_serial_env=${FASTBOOT_SERIAL_EFFECTIVE:-}"
    echo "probe_marker=$PROBE_MARKER"
    echo "probe_init_path=$PROBE_INIT_PATH"
    echo "build_fingerprint_pre=$(adb shell getprop ro.build.fingerprint | trim_cr)"
    echo "slot_suffix_pre=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "probe_image=$PROBE_IMAGE"
    echo "stock_input_root=$ARCHIVE_ROOT_EFFECTIVE"
    echo "stock_kernel_image=$STOCK_KERNEL_IMAGE_EFFECTIVE"
    echo "build_log=$BUNDLE_DIR/build.log"
    echo "boot_log=$BUNDLE_DIR/boot.log"
    echo "postboot_dir=$BUNDLE_DIR/postboot"
} >"$BUNDLE_DIR/summary.txt"

{
    echo "script_runner=$SCRIPT_DIR/run-nothing-phone-stock-kernel-probe.sh"
    echo "script_builder=$SCRIPT_DIR/build-phase0-stock-kernel-probe-image.sh"
    echo "script_boot=$SCRIPT_DIR/fastboot-boot-nothing-phone-probe.sh"
    echo "script_postboot=$SCRIPT_DIR/collect-nothing-phone-probe-evidence.sh"
    echo "expose_build_root=$EXPOSE_BUILD_ROOT"
    echo "android_serial=${ADB_SERIAL:-}"
    echo "fastboot_serial=${FASTBOOT_SERIAL_EFFECTIVE:-}"
    echo "probe_marker=$PROBE_MARKER"
    echo "probe_init_path=$PROBE_INIT_PATH"
    echo "archive_root=$ARCHIVE_ROOT_EFFECTIVE"
    echo "stock_kernel_image=$STOCK_KERNEL_IMAGE_EFFECTIVE"
    echo "probe_image=$PROBE_IMAGE"
} >"$BUNDLE_DIR/inputs.txt"

PROBE_MARKER="$PROBE_MARKER" PROBE_INIT_PATH="$PROBE_INIT_PATH" \
    "$SCRIPT_DIR/build-phase0-stock-kernel-probe-image.sh" >"$BUNDLE_DIR/build.log" 2>&1

if [ ! -f "$PROBE_IMAGE" ]; then
    echo "ERROR: Probe image was not created: $PROBE_IMAGE" >&2
    exit 1
fi

sha256sum "$PROBE_IMAGE" >"$BUNDLE_DIR/artifacts/boot-image.sha256"
{
    echo "probe_image_sha256=$(awk '{print $1}' "$BUNDLE_DIR/artifacts/boot-image.sha256")"
} >>"$BUNDLE_DIR/summary.txt"

ANDROID_SERIAL="$ADB_SERIAL" FASTBOOT_SERIAL="$FASTBOOT_SERIAL_EFFECTIVE" \
    "$SCRIPT_DIR/fastboot-boot-nothing-phone-probe.sh" "$PROBE_IMAGE" >"$BUNDLE_DIR/boot.log" 2>&1

OUTPUT_DIR="$BUNDLE_DIR/postboot" ANDROID_SERIAL="$ADB_SERIAL" FASTBOOT_SERIAL="$FASTBOOT_SERIAL_EFFECTIVE" \
    "$SCRIPT_DIR/collect-nothing-phone-probe-evidence.sh" >"$BUNDLE_DIR/postboot.log" 2>&1

if find_probe_marker_hits "$BUNDLE_DIR/postboot/probe-marker-hits.txt"; then
    echo "probe_marker_observed=yes" >>"$BUNDLE_DIR/summary.txt"
else
    echo "probe_marker_observed=no" >>"$BUNDLE_DIR/summary.txt"
    echo "ERROR: Probe marker '$PROBE_MARKER' was not observed in the postboot evidence bundle." >&2
    cat "$BUNDLE_DIR/summary.txt"
    exit 1
fi

cat "$BUNDLE_DIR/summary.txt"
