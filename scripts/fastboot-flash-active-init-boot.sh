#!/bin/bash
# Expose OS Phase 0 — flash init_boot on the active slot
# @ref LLP 0058#step-0-boot-linux-and-secondary-target-feasibility — more invasive boot experiments should still stay narrowly scoped to reversible boot partitions

set -euo pipefail

IMAGE_PATH="${1:-}"

if [ -z "$IMAGE_PATH" ]; then
    echo "Usage: $0 /path/to/init_boot.img" >&2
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

fastboot_has_device() {
    fastboot devices | grep -q .
}

if fastboot_has_device; then
    echo "Device already visible in fastboot; skipping adb reboot"
else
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
