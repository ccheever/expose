#!/bin/bash
# Expose OS Phase 0 — temporary boot wrapper
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — use temporary fastboot boot before writing any persistent partition

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOOT_IMAGE="${1:-$EXPOSE_BUILD_ROOT/images/boot-expose.img}"
ADB_SERIAL="${ANDROID_SERIAL:-}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-}"

trim_cr() {
    tr -d '\r'
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

fastboot_cmd() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot -s "$FASTBOOT_SERIAL" "$@"
    else
        fastboot "$@"
    fi
}

adb_device_count() {
    adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { count += 1 } END { print count + 0 }'
}

fastboot_device_count() {
    fastboot devices 2>/dev/null | awk 'NF >= 1 { count += 1 } END { print count + 0 }'
}

fastboot_has_target() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
        return
    fi
    fastboot devices 2>/dev/null | grep -q .
}

wait_for_fastboot() {
    local attempts="${1:-45}"
    for _ in $(seq 1 "$attempts"); do
        if fastboot_has_target; then
            return 0
        fi
        sleep 1
    done
    return 1
}

assert_adb_product() {
    local product

    if [ -z "$EXPECTED_ADB_PRODUCT" ]; then
        return 0
    fi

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

    if [ -z "$EXPECTED_FASTBOOT_PRODUCT" ]; then
        return 0
    fi

    product="$(
        fastboot_cmd getvar product 2>&1 |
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

if [ ! -f "$BOOT_IMAGE" ]; then
    echo "ERROR: Boot image not found: $BOOT_IMAGE" >&2
    exit 1
fi

if ! command -v fastboot >/dev/null 2>&1; then
    echo "ERROR: fastboot is required." >&2
    exit 1
fi

if [ -z "$ADB_SERIAL" ] && [ "$(adb_device_count)" -gt 1 ]; then
    echo "ERROR: Multiple adb devices are connected. Set ANDROID_SERIAL to the target device." >&2
    exit 1
fi

if [ -z "$FASTBOOT_SERIAL" ] && [ "$(fastboot_device_count)" -gt 0 ]; then
    echo "ERROR: A device is already visible in fastboot, but FASTBOOT_SERIAL/ANDROID_SERIAL is not set." >&2
    echo "Refusing to guess which fastboot target to use." >&2
    exit 1
fi

if fastboot_has_target; then
    echo "Device already present in fastboot mode"
else
    if ! command -v adb >/dev/null 2>&1; then
        echo "ERROR: adb is required when the device is not already in fastboot mode." >&2
        exit 1
    fi

    if ! adb_cmd get-state >/dev/null 2>&1; then
        echo "ERROR: No device is available over adb or fastboot." >&2
        echo "Either connect a booted Android device with USB debugging enabled," >&2
        echo "or place the phone in fastboot mode manually and retry." >&2
        exit 1
    fi

    assert_adb_product
    echo "Rebooting device to bootloader"
    adb_cmd reboot bootloader

    if ! wait_for_fastboot 60; then
        echo "ERROR: Device did not appear in fastboot mode." >&2
        exit 1
    fi
fi

assert_fastboot_product
echo "Temporarily booting $BOOT_IMAGE"
fastboot_cmd boot "$BOOT_IMAGE"
