#!/bin/bash
# Expose OS - read-only N-SILVER transport and Cynthion status checker.
# @ref LLP 0126#build-machine-linux-usb-host - build-machine has multiple phones; this script only inventories transports.
# @ref LLP 0129#headless-analyzer-helper - selected Cynthion checks must be serial-specific and dry-run by default.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-n-silver-cynthion-status.sh [--status-file PATH]

Runs read-only N-SILVER blocker checks and writes key=value status. This script
does not run adb shell, fastboot boot, reboot, flash, switch Cynthion bitstreams,
start Packetry, or execute an analyzer capture. It only lists host transports,
lists low-level USB identities, lists Cynthion analyzers, and runs selected
Cynthion dry-runs.

Environment:
  EXPOSE_BUILD_ROOT              Defaults to $HOME/expose-build.
  N_SILVER_SERIAL                Defaults to 00339362A000940.
  N_SILVER_CYNTHION_SERIAL       Defaults to 2a3a4adf30c460de.
  CYNTHION_PYTHON                Defaults to the build-machine Cynthion venv
                                  when present, otherwise python3.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-status"
STATUS_FILE=""

N_SILVER_SERIAL="${N_SILVER_SERIAL:-00339362A000940}"
N_SILVER_CYNTHION_SERIAL="${N_SILVER_CYNTHION_SERIAL:-2a3a4adf30c460de}"
DEFAULT_CYNTHION_PYTHON="$HOME/expose-build/tools/cynthion-venv/bin/python"
if [ -z "${CYNTHION_PYTHON:-}" ]; then
    if [ -x "$DEFAULT_CYNTHION_PYTHON" ]; then
        CYNTHION_PYTHON="$DEFAULT_CYNTHION_PYTHON"
    else
        CYNTHION_PYTHON=python3
    fi
fi
CYNTHION_HELPER="$REPO_ROOT/scripts/cynthion-analyzer-headless-capture.py"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --status-file requires a path." >&2
                usage
                exit 2
            }
            STATUS_FILE="$2"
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

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/n-silver-cynthion-status-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

write_status() {
    printf '%s=%s\n' "$1" "$2" >>"$STATUS_FILE"
}

run_capture() {
    local label="$1"
    shift
    local log="$LOG_DIR/$label.log"

    set +e
    "$@" >"$log" 2>&1
    local rc=$?
    set -e
    write_status "${label}_exit_code" "$rc"
    write_status "${label}_log" "$log"
    return 0
}

capture_lowlevel_usb_inventory() {
    local log="$LOG_DIR/lowlevel_usb_inventory.log"

    set +e
    {
        if [ ! -d /sys/bus/usb/devices ]; then
            echo "sysfs_usb_devices_missing=yes"
        else
            find /sys/bus/usb/devices -maxdepth 1 -type l | sort | while IFS= read -r device_path; do
                local vendor product serial manufacturer product_name busnum devnum

                vendor="$(cat "$device_path/idVendor" 2>/dev/null || true)"
                product="$(cat "$device_path/idProduct" 2>/dev/null || true)"
                serial="$(cat "$device_path/serial" 2>/dev/null || true)"
                manufacturer="$(cat "$device_path/manufacturer" 2>/dev/null || true)"
                product_name="$(cat "$device_path/product" 2>/dev/null || true)"
                busnum="$(cat "$device_path/busnum" 2>/dev/null || true)"
                devnum="$(cat "$device_path/devnum" 2>/dev/null || true)"

                if [ -n "$vendor$product$serial$manufacturer$product_name" ]; then
                    printf '%s bus=%s dev=%s vid=%s pid=%s serial=%s manufacturer=%s product=%s\n' \
                        "$(basename "$device_path")" "$busnum" "$devnum" "$vendor" "$product" \
                        "$serial" "$manufacturer" "$product_name"
                fi
            done
        fi
    } >"$log" 2>&1
    local rc=$?
    set -e
    write_status lowlevel_usb_inventory_exit_code "$rc"
    write_status lowlevel_usb_inventory_log "$log"
}

adb_state_for_serial() {
    local file="$1"

    awk -v serial="$N_SILVER_SERIAL" '$1 == serial { print $2; found = 1; exit } END { if (!found) print "absent" }' "$file" 2>/dev/null | tr -d '\r'
}

fastboot_present_for_serial() {
    local file="$1"

    awk -v serial="$N_SILVER_SERIAL" '$1 == serial { found = 1 } END { print found ? "yes" : "no" }' "$file" 2>/dev/null | tr -d '\r'
}

first_matching_line() {
    local pattern="$1"
    local file="$2"

    grep -F "$pattern" "$file" 2>/dev/null | head -n 1 | tr -d '\r' || true
}

lowlevel_usb_relevant_lines() {
    local file="$1"

    grep -Ei "$N_SILVER_SERIAL|Nothing|Frogger|QUSB|Qualcomm|vid=05c6|vid=2a70" "$file" 2>/dev/null || true
}

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status lane N-SILVER
write_status phone_serial "$N_SILVER_SERIAL"
write_status cynthion_serial "$N_SILVER_CYNTHION_SERIAL"
write_status repo_root "$REPO_ROOT"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"
write_status cynthion_python "$CYNTHION_PYTHON"
write_status cynthion_helper "$CYNTHION_HELPER"

run_capture adb_devices_l adb devices -l
ADB_LOG="$LOG_DIR/adb_devices_l.log"
ADB_STATE="$(adb_state_for_serial "$ADB_LOG")"
write_status silver_adb_state "$ADB_STATE"

run_capture fastboot_devices fastboot devices
FASTBOOT_LOG="$LOG_DIR/fastboot_devices.log"
FASTBOOT_PRESENT="$(fastboot_present_for_serial "$FASTBOOT_LOG")"
write_status silver_fastboot_present "$FASTBOOT_PRESENT"

capture_lowlevel_usb_inventory
LOWLEVEL_USB_LOG="$LOG_DIR/lowlevel_usb_inventory.log"
LOWLEVEL_RELEVANT_LOG="$LOG_DIR/lowlevel_usb_relevant.log"
lowlevel_usb_relevant_lines "$LOWLEVEL_USB_LOG" >"$LOWLEVEL_RELEVANT_LOG"
LOWLEVEL_RELEVANT_COUNT="$(wc -l <"$LOWLEVEL_RELEVANT_LOG" | tr -d ' ')"
LOWLEVEL_RELEVANT_FIRST="$(head -n 1 "$LOWLEVEL_RELEVANT_LOG" | tr -d '\r' || true)"
if [ "$LOWLEVEL_RELEVANT_COUNT" -gt 0 ]; then
    LOWLEVEL_RELEVANT_PRESENT=yes
else
    LOWLEVEL_RELEVANT_PRESENT=no
fi
write_status lowlevel_usb_relevant_present "$LOWLEVEL_RELEVANT_PRESENT"
write_status lowlevel_usb_relevant_count "$LOWLEVEL_RELEVANT_COUNT"
write_status lowlevel_usb_relevant_log "$LOWLEVEL_RELEVANT_LOG"
write_status lowlevel_usb_relevant_first "${LOWLEVEL_RELEVANT_FIRST:-missing}"

if [ -x "$CYNTHION_HELPER" ] || [ -f "$CYNTHION_HELPER" ]; then
    run_capture cynthion_self_test "$CYNTHION_PYTHON" "$CYNTHION_HELPER" self-test
    run_capture cynthion_list "$CYNTHION_PYTHON" "$CYNTHION_HELPER" list
    CYNTHION_LIST_LOG="$LOG_DIR/cynthion_list.log"
    CYNTHION_LINE="$(first_matching_line "serial=$N_SILVER_CYNTHION_SERIAL" "$CYNTHION_LIST_LOG")"
    if [ -n "$CYNTHION_LINE" ]; then
        CYNTHION_PRESENT=yes
    else
        CYNTHION_PRESENT=no
    fi
    write_status cynthion_present "$CYNTHION_PRESENT"
    write_status cynthion_line "${CYNTHION_LINE:-missing}"

    if [ "$CYNTHION_PRESENT" = yes ]; then
        run_capture cynthion_capture_dry_run "$CYNTHION_PYTHON" "$CYNTHION_HELPER" \
            capture \
            --serial "$N_SILVER_CYNTHION_SERIAL" \
            --speed auto \
            --duration 1 \
            --output "$STATUS_DIR/dry-run-n-silver-headless.pcap"
        run_capture cynthion_aux_dry_run "$CYNTHION_PYTHON" "$CYNTHION_HELPER" \
            aux-test \
            --serial "$N_SILVER_CYNTHION_SERIAL" \
            --output "$STATUS_DIR/dry-run-n-silver-aux-test.pcap"
        if grep -F -q "dry-run: no capture control request was sent" "$LOG_DIR/cynthion_capture_dry_run.log" &&
            grep -F -q "dry-run: no analyzer or AUX test-device control request was sent" "$LOG_DIR/cynthion_aux_dry_run.log"; then
            CYNTHION_DRY_RUN_GUARDED=yes
        else
            CYNTHION_DRY_RUN_GUARDED=no
        fi
    else
        write_status cynthion_capture_dry_run_exit_code skipped_cynthion_absent
        write_status cynthion_aux_dry_run_exit_code skipped_cynthion_absent
        CYNTHION_DRY_RUN_GUARDED=no
    fi
else
    write_status cynthion_self_test_exit_code missing_helper
    write_status cynthion_list_exit_code missing_helper
    write_status cynthion_capture_dry_run_exit_code missing_helper
    write_status cynthion_aux_dry_run_exit_code missing_helper
    write_status cynthion_present no
    write_status cynthion_line missing
    CYNTHION_PRESENT=no
    CYNTHION_DRY_RUN_GUARDED=no
fi
write_status cynthion_dry_run_guarded "$CYNTHION_DRY_RUN_GUARDED"

LANE_STATUS=UNKNOWN
NEXT_ACTION=inspect_status_logs
EXIT_STATUS=3
if [ "$ADB_STATE" != absent ]; then
    LANE_STATUS=TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED
    NEXT_ACTION=run_serial_pinned_passive_inventory_only
    EXIT_STATUS=0
elif [ "$FASTBOOT_PRESENT" = yes ]; then
    LANE_STATUS=TRANSPORT_FASTBOOT_VISIBLE_PASSIVE_INVENTORY_REQUIRED
    NEXT_ACTION=run_serial_pinned_passive_inventory_only
    EXIT_STATUS=0
elif [ "$LOWLEVEL_RELEVANT_PRESENT" = yes ]; then
    LANE_STATUS=TRANSPORT_LOWLEVEL_USB_VISIBLE_MANUAL_REVIEW_REQUIRED
    NEXT_ACTION=inspect_lowlevel_usb_inventory_before_phone_commands
    EXIT_STATUS=0
elif [ "$CYNTHION_PRESENT" != yes ]; then
    LANE_STATUS=BLOCKED_N_SILVER_CYNTHION_ANALYZER_ABSENT
    NEXT_ACTION=restore_or_reconnect_n_silver_cynthion_control
    EXIT_STATUS=3
elif [ "$CYNTHION_DRY_RUN_GUARDED" = yes ]; then
    LANE_STATUS=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
    NEXT_ACTION=cable_check_or_recover_silver_until_serial_visible
    EXIT_STATUS=3
else
    LANE_STATUS=BLOCKED_CYNTHION_DRY_RUN_GUARD_FAILED
    NEXT_ACTION=inspect_cynthion_status_logs
    EXIT_STATUS=1
fi

write_status lane_status "$LANE_STATUS"
write_status next_action "$NEXT_ACTION"
write_status d6_audit_result FAIL_D6_INCOMPLETE
write_status d6_audit_gaps "transport_absent,built_in_display_not_proven,keyboard_echo_not_proven,rootfs_persistence_not_proven,recovery_repro_not_proven"
write_status exit_status "$EXIT_STATUS"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
exit "$EXIT_STATUS"
