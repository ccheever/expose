#!/bin/bash
# Expose OS - serial-pinned N-SILVER passive transport inventory.
# @ref LLP 0126#build-machine-linux-usb-host - build-machine has multiple phones; every phone read must be serial-pinned.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/capture-n-silver-passive-inventory.sh [--output-dir DIR]

Captures a read-only, serial-pinned N-SILVER transport inventory. This script
does not run adb shell commands unless serial 00339362A000940 is visible as an
authorized ADB device, and it does not reboot, flash, fastboot boot, or read
display/debugfs state.

Exit status:
  0  Passive inventory captured.
  3  N-SILVER is absent from ADB and fastboot.
  4  N-SILVER is visible only in fastboot; bootloader inventory captured.
  1  Wrong product or required read failed.
  2  Bad command-line usage.

Environment:
  EXPOSE_BUILD_ROOT      Defaults to $HOME/expose-build.
  N_SILVER_SERIAL       Defaults to 00339362A000940.
  EXPECTED_ADB_PRODUCT  Defaults to FroggerPro.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
N_SILVER_SERIAL="${N_SILVER_SERIAL:-00339362A000940}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-passive-inventory"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --output-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --output-dir requires a value." >&2
                usage
                exit 2
            }
            OUTPUT_DIR="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

trim_cr() {
    tr -d '\r'
}

adb_state_for_serial() {
    awk -v serial="$N_SILVER_SERIAL" '$1 == serial { print $2; found = 1; exit } END { if (!found) print "absent" }'
}

fastboot_present_for_serial() {
    awk -v serial="$N_SILVER_SERIAL" '$1 == serial { found = 1 } END { print found ? "yes" : "no" }'
}

adb_silver() {
    adb -s "$N_SILVER_SERIAL" "$@"
}

fastboot_silver() {
    fastboot -s "$N_SILVER_SERIAL" "$@"
}

require_command adb
require_command fastboot

mkdir -p "$OUTPUT_DIR"
update_latest() {
    if [ "$(dirname "$OUTPUT_DIR")" = "$OUTPUT_ROOT" ]; then
        ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"
    fi
}
update_latest

ADB_DEVICES_FILE="$OUTPUT_DIR/adb-devices-l.txt"
FASTBOOT_DEVICES_FILE="$OUTPUT_DIR/fastboot-devices.txt"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

adb devices -l >"$ADB_DEVICES_FILE" 2>&1 || true
fastboot devices >"$FASTBOOT_DEVICES_FILE" 2>&1 || true

ADB_STATE="$(adb_state_for_serial <"$ADB_DEVICES_FILE" | trim_cr)"
FASTBOOT_PRESENT="$(fastboot_present_for_serial <"$FASTBOOT_DEVICES_FILE" | trim_cr)"

{
    echo "timestamp_utc=$STAMP"
    echo "serial=$N_SILVER_SERIAL"
    echo "output_dir=$OUTPUT_DIR"
    echo "adb_devices_file=$ADB_DEVICES_FILE"
    echo "fastboot_devices_file=$FASTBOOT_DEVICES_FILE"
    echo "adb_state=$ADB_STATE"
    echo "fastboot_present=$FASTBOOT_PRESENT"
} >"$SUMMARY_FILE"

if [ "$ADB_STATE" = absent ] && [ "$FASTBOOT_PRESENT" != yes ]; then
    {
        echo "result=BLOCKED_TRANSPORT_ABSENT"
        echo "next_action=cable_check_or_recover_silver_until_serial_visible"
        echo "exit_status=3"
    } >>"$SUMMARY_FILE"
    cat "$SUMMARY_FILE"
    exit 3
fi

if [ "$ADB_STATE" != device ]; then
    if [ "$FASTBOOT_PRESENT" = yes ]; then
        fastboot_silver getvar all >"$OUTPUT_DIR/fastboot-getvar-all.txt" 2>&1 || true
        {
            echo "result=FASTBOOT_ONLY_PASSIVE_INVENTORY"
            echo "fastboot_getvar_all=$OUTPUT_DIR/fastboot-getvar-all.txt"
            echo "next_action=operator_decide_reboot_or_keep_bootloader_visible"
            echo "exit_status=4"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 4
    fi

    {
        echo "result=BLOCKED_ADB_STATE_$ADB_STATE"
        echo "next_action=authorize_usb_debugging_or_enter_bootloader"
        echo "exit_status=3"
    } >>"$SUMMARY_FILE"
    cat "$SUMMARY_FILE"
    exit 3
fi

PRODUCT="$(adb_silver shell getprop ro.product.device 2>/dev/null | trim_cr)"
if [ "$PRODUCT" != "$EXPECTED_ADB_PRODUCT" ]; then
    {
        echo "result=FAIL_WRONG_PRODUCT"
        echo "expected_product=$EXPECTED_ADB_PRODUCT"
        echo "actual_product=${PRODUCT:-missing}"
        echo "exit_status=1"
    } >>"$SUMMARY_FILE"
    cat "$SUMMARY_FILE"
    exit 1
fi

{
    echo "adb_get_state=$(adb_silver get-state | trim_cr)"
    echo "ro.serialno=$(adb_silver shell getprop ro.serialno | trim_cr)"
    echo "ro.product.device=$PRODUCT"
    echo "ro.product.model=$(adb_silver shell getprop ro.product.model | trim_cr)"
    echo "ro.product.name=$(adb_silver shell getprop ro.product.name | trim_cr)"
    echo "ro.boot.slot_suffix=$(adb_silver shell getprop ro.boot.slot_suffix | trim_cr)"
    echo "ro.boot.verifiedbootstate=$(adb_silver shell getprop ro.boot.verifiedbootstate | trim_cr)"
    echo "sys.boot_completed=$(adb_silver shell getprop sys.boot_completed | trim_cr)"
    echo "ro.build.fingerprint=$(adb_silver shell getprop ro.build.fingerprint | trim_cr)"
    echo "uname=$(adb_silver shell uname -a | trim_cr)"
    echo "result=PASSIVE_INVENTORY_ADB_READY"
    echo "next_action=record_board_handoff_before_any_phone_run"
    echo "exit_status=0"
} >>"$SUMMARY_FILE"

cat "$SUMMARY_FILE"
