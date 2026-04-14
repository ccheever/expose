#!/bin/bash
# Expose OS Phase 0 - flash init_boot on the active slot
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility - more invasive boot experiments should still stay narrowly scoped to reversible boot partitions
# @ref LLP 0106#guardrails - persistent init_boot flashing is gated because a bad generic-ramdisk write can strand the device in Qualcomm 9008 EDL
# @ref LLP 0107#hard-rule - reserve hardware must not take persistent init_boot risk until the rescue path has been proven end to end on some other unit

set -euo pipefail

CONFIRM_FLAG="${1:-}"
IMAGE_PATH="${2:-}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-}"

if [ "$CONFIRM_FLAG" != "--i-understand-edl-risk" ] || [ -z "$IMAGE_PATH" ]; then
    echo "Usage: $0 --i-understand-edl-risk /path/to/init_boot.img" >&2
    echo "" >&2
    echo "This is a dangerous operation." >&2
    echo "Read LLP 0106 and LLP 0107 before using this helper." >&2
    exit 1
fi

if [ ! -f "$IMAGE_PATH" ]; then
    echo "ERROR: Image not found: $IMAGE_PATH" >&2
    exit 1
fi

if ! command -v adb >/dev/null 2>&1; then
    echo "ERROR: adb is required." >&2
    exit 1
fi

if ! command -v fastboot >/dev/null 2>&1; then
    echo "ERROR: fastboot is required." >&2
    exit 1
fi

trim_cr() {
    tr -d '\r'
}

fastboot_has_device() {
    fastboot devices 2>/dev/null | grep -q .
}

assert_adb_product() {
    local product

    if [ -z "$EXPECTED_ADB_PRODUCT" ]; then
        return 0
    fi

    product="$(adb shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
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

    if [ -z "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        return 0
    fi

    product="$(
        fastboot getvar product 2>&1 |
            awk -F': ' '$1 ~ /product/ { print $2; exit }' |
            trim_cr
    )"

    if [ -z "$product" ]; then
        echo "ERROR: Could not determine fastboot product." >&2
        exit 1
    fi

    if [ "$product" != "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        echo "ERROR: Refusing to use fastboot device product '$product'; expected '$EXPECTED_FASTBOOT_PRODUCT'." >&2
        exit 1
    fi
}

if fastboot_has_device; then
    echo "Device already visible in fastboot; skipping adb reboot"
else
    assert_adb_product
    echo "Rebooting device to bootloader"
    adb reboot bootloader
fi

for _ in $(seq 1 45); do
    if fastboot_has_device; then
        break
    fi
    sleep 1
done

if ! fastboot_has_device; then
    echo "ERROR: Device did not appear in fastboot mode." >&2
    exit 1
fi

assert_fastboot_product

ACTIVE_SLOT="$(
    fastboot getvar current-slot 2>&1 |
        awk -F': ' '/current-slot/ {gsub(/\r/, "", $2); print $2}'
)"

if [ -z "$ACTIVE_SLOT" ]; then
    echo "ERROR: Could not determine active slot." >&2
    exit 1
fi

PARTITION="init_boot_${ACTIVE_SLOT}"

echo "Flashing $IMAGE_PATH to $PARTITION"
fastboot flash "$PARTITION" "$IMAGE_PATH"

echo "Rebooting device"
fastboot reboot
