#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro post-probe evidence capture
# @ref LLP 0110#b-observability-first-probe-design - Nothing probes should optimize for evidence rather than heroics
# @ref LLP 0112#required-postboot-captures - the postboot evidence bundle must make degraded captures explicit

set -euo pipefail

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="${OUTPUT_DIR:-$OUTPUT_ROOT/$STAMP}"
WAIT_FOR_ADB_SECONDS="${WAIT_FOR_ADB_SECONDS:-120}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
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

trim_cr() {
    tr -d '\r'
}

fastboot_has_device() {
    command -v fastboot >/dev/null 2>&1 && fastboot devices 2>/dev/null | grep -q .
}

assert_adb_product_if_available() {
    local product

    product="$(adb shell getprop ro.product.device 2>/dev/null | trim_cr || true)"
    if [ -n "$product" ] && [ "$product" != "$EXPECTED_ADB_PRODUCT" ]; then
        echo "ERROR: Refusing to use adb device product '$product'; expected '$EXPECTED_ADB_PRODUCT'." >&2
        exit 1
    fi
}

capture_filtered_logcat() {
    local target="$1"
    local pattern
    pattern='fts|focal|goodix|touch|panel|dsi|display|mdss|drm|adreno|a7|wlan|wifi|bluetooth|qca|qrtr|qmi|modem|pstore|ramoops|panic|bootloader|vendor_boot|init_boot'

    if command -v rg >/dev/null 2>&1; then
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -b all -d | rg -i '$pattern' || true"
    else
        capture_optional "$target" "logcat-filtered" bash -lc "adb logcat -b all -d | grep -Ei '$pattern' || true"
    fi
}

wait_for_adb_shell() {
    local deadline=$((SECONDS + WAIT_FOR_ADB_SECONDS))
    local last_state=""

    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb get-state >/dev/null 2>&1 && adb shell true >/dev/null 2>&1; then
            return 0
        fi

        if fastboot_has_device; then
            echo "ERROR: Probe did not return to Android; device is visible in fastboot mode." >&2
            exit 1
        fi

        last_state="$(adb devices 2>/dev/null | awk 'NR > 1 && NF >= 2 { print $2; exit }')"
        if [ "$last_state" = "unauthorized" ]; then
            echo "Waiting for adb authorization prompt to be accepted on the phone..." >&2
        fi
        sleep 2
    done

    echo "ERROR: Timed out waiting for adb after probe (${WAIT_FOR_ADB_SECONDS}s)." >&2
    if [ -n "$last_state" ]; then
        echo "Last adb state observed: $last_state" >&2
    fi
    exit 1
}

require_command adb

echo "Waiting for device to become reachable over adb"
wait_for_adb_shell
assert_adb_product_if_available

mkdir -p "$OUTPUT_DIR"
if [ "$OUTPUT_DIR" = "$OUTPUT_ROOT/$STAMP" ]; then
    ln -sfn "$STAMP" "$OUTPUT_ROOT/latest"
fi

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$(adb get-serialno)"
    echo "adb_state=$(adb get-state 2>/dev/null | trim_cr || true)"
    echo "bootmode=$(adb shell getprop ro.bootmode | trim_cr)"
    echo "build_fingerprint=$(adb shell getprop ro.build.fingerprint | trim_cr)"
    echo "slot_suffix=$(adb shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "verifiedbootstate=$(adb shell getprop ro.boot.verifiedbootstate | trim_cr)"
    echo "flash_locked=$(adb shell getprop ro.boot.flash.locked | trim_cr)"
    echo "bootloader=$(adb shell getprop ro.boot.bootloader | trim_cr)"
    echo "sys_boot_completed=$(adb shell getprop sys.boot_completed | trim_cr)"
} >"$OUTPUT_DIR/summary.txt"

capture_required "$OUTPUT_DIR/getprop.txt" "getprop" adb shell getprop
capture_optional "$OUTPUT_DIR/proc-cmdline.txt" "proc-cmdline" adb shell cat /proc/cmdline
capture_optional "$OUTPUT_DIR/proc-version.txt" "proc-version" adb shell cat /proc/version
capture_required "$OUTPUT_DIR/logcat-all.txt" "logcat-all" adb logcat -b all -d
capture_optional "$OUTPUT_DIR/dmesg.txt" "dmesg" adb shell dmesg
capture_filtered_logcat "$OUTPUT_DIR/logcat-filtered.txt"
capture_optional "$OUTPUT_DIR/pstore-ls.txt" "pstore-ls" adb shell ls -R /sys/fs/pstore
capture_optional "$OUTPUT_DIR/proc-last-kmsg.txt" "proc-last-kmsg" adb shell cat /proc/last_kmsg

mkdir -p "$OUTPUT_DIR/pstore"
adb pull /sys/fs/pstore "$OUTPUT_DIR/pstore" >"$OUTPUT_DIR/pstore-pull.txt" 2>&1 || true

if [ "${#FAILURES[@]}" -gt 0 ]; then
    printf '%s\n' "${FAILURES[@]}" >"$OUTPUT_DIR/capture-failures.txt"
fi

echo "Saved probe-evidence bundle to: $OUTPUT_DIR"
