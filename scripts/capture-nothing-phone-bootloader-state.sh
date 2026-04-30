#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro bootloader-state capture
# @ref LLP 0109#tooling-gaps-to-close-first — the silver-unit track needs a repeatable fastboot-visible snapshot before unlock, after unlock, and around every transient probe

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/bootloader-state"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
REBOOT_AFTER_CAPTURE="${REBOOT_AFTER_CAPTURE:-yes}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-FroggerPro}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-${ANDROID_SERIAL:-}}"
ADB_SERIAL="${ANDROID_SERIAL:-$FASTBOOT_SERIAL}"
FASTBOOT_COMMAND_TIMEOUT_SECONDS="${FASTBOOT_COMMAND_TIMEOUT_SECONDS:-30}"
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
    shift 2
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
    shift 2
    if "$@" >"$target" 2>&1; then
        return 0
    fi
    FAILURES+=("$label")
    return 0
}

trim_cr() {
    tr -d '\r'
}

fastboot_has_device() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
    else
        fastboot devices 2>/dev/null | grep -q .
    fi
}

fastboot_cmd() {
    local fastboot_argv

    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot_argv=(-s "$FASTBOOT_SERIAL" "$@")
    else
        fastboot_argv=("$@")
    fi
    if command -v timeout >/dev/null 2>&1; then
        timeout "$FASTBOOT_COMMAND_TIMEOUT_SECONDS" fastboot "${fastboot_argv[@]}"
    else
        fastboot "${fastboot_argv[@]}"
    fi
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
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

wait_for_fastboot() {
    local attempts="${1:-45}"
    for _ in $(seq 1 "$attempts"); do
        if fastboot_has_device; then
            return 0
        fi
        sleep 1
    done
    return 1
}

fastboot_var() {
    local var_name="$1"

    fastboot_cmd getvar "$var_name" 2>&1 |
        awk -F': ' -v key="$var_name" '$1 == key { print $2; exit }' |
        trim_cr
}

capture_var_required() {
    local var_name="$1"
    local target="$2"
    capture_required "$target" "getvar:$var_name" fastboot_cmd getvar "$var_name"
}

capture_var_optional() {
    local var_name="$1"
    local target="$2"
    capture_optional "$target" "getvar:$var_name" fastboot_cmd getvar "$var_name"
}

assert_adb_product() {
    local product

    product="$(adb_cmd shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine adb product before rebooting to bootloader." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

assert_fastboot_product() {
    local product

    product="$(fastboot_var product || true)"
    if [ -z "$product" ]; then
        echo "ERROR: Could not determine fastboot product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        echo "ERROR: Refusing to use fastboot device product '$product'; expected '$EXPECTED_FASTBOOT_PRODUCT'." >&2
        exit 1
    fi
}

ensure_bootloader_fastboot() {
    local is_userspace

    if fastboot_has_device; then
        :
    else
        require_command adb
        if ! adb_cmd get-state >/dev/null 2>&1; then
            echo "ERROR: No device is available over adb or fastboot." >&2
            exit 1
        fi

        assert_adb_product
        echo "Rebooting device into bootloader"
        adb_cmd reboot bootloader
        if ! wait_for_fastboot 60; then
            echo "ERROR: Device did not appear in fastboot mode." >&2
            exit 1
        fi
    fi

    assert_fastboot_product
    is_userspace="$(fastboot_var is-userspace || true)"
    if [ "$is_userspace" = "yes" ]; then
        echo "Rebooting from userspace fastbootd to bootloader fastboot"
        fastboot_cmd reboot bootloader
        if ! wait_for_fastboot 60; then
            echo "ERROR: Device did not return to bootloader fastboot." >&2
            exit 1
        fi
        assert_fastboot_product
    fi
}

require_command fastboot

ensure_bootloader_fastboot
mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

capture_required "$OUTPUT_DIR/fastboot-devices.txt" "fastboot-devices" fastboot_cmd devices
capture_required "$OUTPUT_DIR/getvar-all.txt" "getvar-all" fastboot_cmd getvar all

if command -v rg >/dev/null 2>&1; then
    rg -i 'product|slot|unlock|secure|device[_-]?state|verified|vbmeta|anti|rollback|serial|hwid|pk' \
        "$OUTPUT_DIR/getvar-all.txt" >"$OUTPUT_DIR/bootloader-hints.txt" || true
else
    grep -Ei 'product|slot|unlock|secure|device[_-]?state|verified|vbmeta|anti|rollback|serial|hwid|pk' \
        "$OUTPUT_DIR/getvar-all.txt" >"$OUTPUT_DIR/bootloader-hints.txt" || true
fi

for var_name in \
    product \
    serialno \
    unlocked \
    secure \
    current-slot \
    slot-count
do
    capture_var_required "$var_name" "$OUTPUT_DIR/getvar-${var_name//:/-}.txt"
done

for var_name in \
    max-download-size \
    version \
    version-bootloader \
    version-baseband \
    is-userspace \
    battery-voltage \
    battery-soc-ok \
    off-mode-charge \
    charger-screen-enabled
do
    capture_var_optional "$var_name" "$OUTPUT_DIR/getvar-${var_name//:/-}.txt"
done

for part in \
    boot \
    init_boot \
    vendor_boot \
    dtbo \
    vbmeta \
    vbmeta_system \
    vbmeta_vendor \
    super \
    metadata \
    misc \
    userdata \
    vendor_dlkm \
    system_dlkm \
    odm_dlkm \
    boot_a \
    boot_b \
    init_boot_a \
    init_boot_b \
    vendor_boot_a \
    vendor_boot_b \
    dtbo_a \
    dtbo_b \
    vbmeta_a \
    vbmeta_b \
    vbmeta_system_a \
    vbmeta_system_b \
    vbmeta_vendor_a \
    vbmeta_vendor_b
do
    capture_var_optional "has-slot:$part" "$OUTPUT_DIR/getvar-has-slot-${part}.txt"
    capture_var_optional "partition-size:$part" "$OUTPUT_DIR/getvar-partition-size-${part}.txt"
    capture_var_optional "partition-type:$part" "$OUTPUT_DIR/getvar-partition-type-${part}.txt"
done

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "label=${LABEL:-}"
    echo "reboot_after_capture=$REBOOT_AFTER_CAPTURE"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "product=$(fastboot_var product || true)"
    echo "serialno=$(fastboot_var serialno || true)"
    echo "unlocked=$(fastboot_var unlocked || true)"
    echo "current_slot=$(fastboot_var current-slot || true)"
    echo "slot_count=$(fastboot_var slot-count || true)"
    echo "is_userspace=$(fastboot_var is-userspace || true)"
    echo "fastboot_devices=$(tr '\n' ';' <"$OUTPUT_DIR/fastboot-devices.txt")"
} >"$OUTPUT_DIR/summary.txt"

if [ "$REBOOT_AFTER_CAPTURE" = "yes" ]; then
    echo "Rebooting device back to Android"
    fastboot_cmd reboot >/dev/null 2>&1 || true
fi

echo "Saved bootloader-state bundle to: $OUTPUT_DIR"
