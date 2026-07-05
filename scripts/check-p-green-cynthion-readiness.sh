#!/bin/bash
# Expose OS - read-only P-GREEN Cynthion readiness status.
# @ref LLP 0126#build-machine-linux-usb-host - build-machine has multiple phones; every phone read must be serial-pinned.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - distinguish device-mode diagnostics from phone-host keyboard proof.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-green-cynthion-readiness.sh [--status-file PATH]

Writes a read-only key=value status for the current P-GREEN Cynthion handoff.
This script does not start an analyzer capture, move Cynthion bitstreams,
reboot, flash, fastboot boot, or run adb shell. It only checks current host
transport visibility, selected Cynthion analyzer visibility, local wrapper
lock state, and the current D6 audit boundary.

Environment:
  BUILD_HOST                   Defaults to build-machine.
  EXPOSE_BUILD_ROOT            Defaults to $HOME/expose-build.
  P_GREEN_PHONE_SERIAL         Defaults to 63180DLCQ000AN.
  P_GREEN_CYNTHION_SERIAL      Defaults to 293784df30c460de.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
BUILD_HOST="${BUILD_HOST:-build-machine}"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-cynthion-readiness"
STATUS_FILE=""

P_GREEN_PHONE_SERIAL="${P_GREEN_PHONE_SERIAL:-63180DLCQ000AN}"
P_GREEN_CYNTHION_SERIAL="${P_GREEN_CYNTHION_SERIAL:-293784df30c460de}"
LOCAL_CYNTHION_LOCK="$HOME/expose-build/cynthion/.locks/p-green-cynthion-$P_GREEN_CYNTHION_SERIAL.lock"
RUN_CARD="$REPO_ROOT/docs/d6-fleet/p-green-cynthion-run-card.md"
D6_AUDIT_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-d6-audits"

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
            echo "ERROR: unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-green-cynthion-readiness-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"
: > "$STATUS_FILE"

write_status() {
    printf '%s=%s\n' "$1" "$2" >> "$STATUS_FILE"
}

run_capture() {
    local label="$1"
    shift
    local log="$LOG_DIR/$label.log"

    set +e
    "$@" > "$log" 2>&1
    local rc=$?
    set -e
    write_status "${label}_exit_code" "$rc"
    write_status "${label}_log" "$log"
}

summary_value() {
    local key="$1"
    local file="$2"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$file" 2>/dev/null || true
}

adb_state_for_serial() {
    local file="$1"
    awk -v serial="$P_GREEN_PHONE_SERIAL" '$1 == serial { print $2; found=1; exit } END { if (!found) print "absent" }' "$file" 2>/dev/null | tr -d '\r'
}

adb_line_for_serial() {
    local file="$1"
    awk -v serial="$P_GREEN_PHONE_SERIAL" '$1 == serial { print; exit }' "$file" 2>/dev/null | tr -d '\r'
}

adb_usb_path_for_serial() {
    local file="$1"
    adb_line_for_serial "$file" | sed -n 's/.* usb:\([^ ]*\).*/\1/p'
}

safe_usb_path() {
    case "$1" in
        ''|missing|*[!A-Za-z0-9._:-]*)
            return 1
            ;;
        *)
            return 0
            ;;
    esac
}

capture_remote_usb_sysfs() {
    local usb_path="$1"
    local log="$LOG_DIR/remote_p_green_usb_sysfs.log"

    if ! safe_usb_path "$usb_path"; then
        {
            echo "sysfs_present=no"
            echo "sysfs_error=invalid_or_missing_usb_path"
        } > "$log"
        write_status remote_p_green_usb_sysfs_exit_code 0
        write_status remote_p_green_usb_sysfs_log "$log"
        return
    fi

    set +e
    ssh "$BUILD_HOST" "
        p='/sys/bus/usb/devices/$usb_path'
        if [ ! -d \"\$p\" ]; then
            echo 'sysfs_present=no'
            echo 'sysfs_error=path_missing'
            exit 0
        fi
        echo 'sysfs_present=yes'
        echo \"sysfs_path=\$p\"
        for f in busnum devnum devpath idVendor idProduct manufacturer product serial speed authorized bDeviceClass bDeviceSubClass bDeviceProtocol; do
            if [ -e \"\$p/\$f\" ]; then
                printf '%s=' \"\$f\"
                tr -d '\r\n' < \"\$p/\$f\"
                printf '\n'
            fi
        done
    " > "$log" 2>&1
    local rc=$?
    set -e
    write_status remote_p_green_usb_sysfs_exit_code "$rc"
    write_status remote_p_green_usb_sysfs_log "$log"
}

fastboot_present_for_serial() {
    local file="$1"
    awk -v serial="$P_GREEN_PHONE_SERIAL" '$1 == serial { found=1 } END { print found ? "yes" : "no" }' "$file" 2>/dev/null | tr -d '\r'
}

first_matching_line() {
    local pattern="$1"
    local file="$2"
    grep -F "$pattern" "$file" 2>/dev/null | head -n 1 | tr -d '\r' || true
}

latest_d6_audit() {
    find "$D6_AUDIT_DIR" -maxdepth 1 -type f -name '*.txt' -print 2>/dev/null | sort | tail -1
}

write_status timestamp_utc "$STAMP"
write_status lane P-GREEN
write_status phone_serial "$P_GREEN_PHONE_SERIAL"
write_status cynthion_serial "$P_GREEN_CYNTHION_SERIAL"
write_status repo_root "$REPO_ROOT"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"
write_status run_card "$RUN_CARD"
write_status build_host "$BUILD_HOST"

run_capture remote_adb_devices_l ssh "$BUILD_HOST" adb devices -l
ADB_LOG="$LOG_DIR/remote_adb_devices_l.log"
ADB_STATE="$(adb_state_for_serial "$ADB_LOG")"
ADB_LINE="$(adb_line_for_serial "$ADB_LOG")"
ADB_USB_PATH="$(adb_usb_path_for_serial "$ADB_LOG")"
write_status p_green_adb_state "$ADB_STATE"
write_status p_green_adb_line "${ADB_LINE:-missing}"
write_status p_green_adb_usb_path "${ADB_USB_PATH:-missing}"

capture_remote_usb_sysfs "${ADB_USB_PATH:-missing}"
USB_SYSFS_LOG="$LOG_DIR/remote_p_green_usb_sysfs.log"
USB_SYSFS_PRESENT="$(summary_value sysfs_present "$USB_SYSFS_LOG")"
USB_SYSFS_PATH="$(summary_value sysfs_path "$USB_SYSFS_LOG")"
USB_SYSFS_BUSNUM="$(summary_value busnum "$USB_SYSFS_LOG")"
USB_SYSFS_DEVNUM="$(summary_value devnum "$USB_SYSFS_LOG")"
USB_SYSFS_DEVPATH="$(summary_value devpath "$USB_SYSFS_LOG")"
USB_SYSFS_ID_VENDOR="$(summary_value idVendor "$USB_SYSFS_LOG")"
USB_SYSFS_ID_PRODUCT="$(summary_value idProduct "$USB_SYSFS_LOG")"
USB_SYSFS_MANUFACTURER="$(summary_value manufacturer "$USB_SYSFS_LOG")"
USB_SYSFS_PRODUCT="$(summary_value product "$USB_SYSFS_LOG")"
USB_SYSFS_SERIAL="$(summary_value serial "$USB_SYSFS_LOG")"
USB_SYSFS_SPEED="$(summary_value speed "$USB_SYSFS_LOG")"
USB_SYSFS_AUTHORIZED="$(summary_value authorized "$USB_SYSFS_LOG")"
P_GREEN_DIRECT_USB_MOVE_IDENTITY="usb:${ADB_USB_PATH:-missing} sysfs=${USB_SYSFS_PATH:-missing} id=${USB_SYSFS_ID_VENDOR:-missing}:${USB_SYSFS_ID_PRODUCT:-missing} manufacturer=${USB_SYSFS_MANUFACTURER:-missing} product=${USB_SYSFS_PRODUCT:-missing} serial=${USB_SYSFS_SERIAL:-missing} speed=${USB_SYSFS_SPEED:-missing}"
write_status p_green_direct_usb_sysfs_present "${USB_SYSFS_PRESENT:-missing}"
write_status p_green_direct_usb_sysfs_path "${USB_SYSFS_PATH:-missing}"
write_status p_green_direct_usb_busnum "${USB_SYSFS_BUSNUM:-missing}"
write_status p_green_direct_usb_devnum "${USB_SYSFS_DEVNUM:-missing}"
write_status p_green_direct_usb_devpath "${USB_SYSFS_DEVPATH:-missing}"
write_status p_green_direct_usb_id "${USB_SYSFS_ID_VENDOR:-missing}:${USB_SYSFS_ID_PRODUCT:-missing}"
write_status p_green_direct_usb_manufacturer "${USB_SYSFS_MANUFACTURER:-missing}"
write_status p_green_direct_usb_product "${USB_SYSFS_PRODUCT:-missing}"
write_status p_green_direct_usb_serial "${USB_SYSFS_SERIAL:-missing}"
write_status p_green_direct_usb_speed "${USB_SYSFS_SPEED:-missing}"
write_status p_green_direct_usb_authorized "${USB_SYSFS_AUTHORIZED:-missing}"
write_status p_green_direct_usb_move_identity "$P_GREEN_DIRECT_USB_MOVE_IDENTITY"

run_capture remote_fastboot_devices ssh "$BUILD_HOST" fastboot devices
FASTBOOT_LOG="$LOG_DIR/remote_fastboot_devices.log"
FASTBOOT_PRESENT="$(fastboot_present_for_serial "$FASTBOOT_LOG")"
write_status p_green_fastboot_present "$FASTBOOT_PRESENT"

run_capture remote_cynthion_list ssh "$BUILD_HOST" \
    "source ~/expose-build/tools/cynthion-venv/bin/activate; python - list" \
    < "$REPO_ROOT/scripts/cynthion-run-selected.py"
CYNTHION_LIST_LOG="$LOG_DIR/remote_cynthion_list.log"
CYNTHION_LINE="$(first_matching_line "serial=$P_GREEN_CYNTHION_SERIAL" "$CYNTHION_LIST_LOG")"
if [ -n "$CYNTHION_LINE" ]; then
    CYNTHION_PRESENT=yes
else
    CYNTHION_PRESENT=no
fi
write_status p_green_cynthion_present "$CYNTHION_PRESENT"
write_status p_green_cynthion_line "${CYNTHION_LINE:-missing}"

if [ -d "$LOCAL_CYNTHION_LOCK" ]; then
    LOCAL_LOCK_PRESENT=yes
    LOCAL_LOCK_OWNER="$(cat "$LOCAL_CYNTHION_LOCK/owner" 2>/dev/null | tr '\n' ';' || true)"
else
    LOCAL_LOCK_PRESENT=no
    LOCAL_LOCK_OWNER=missing
fi
write_status local_cynthion_lock "$LOCAL_CYNTHION_LOCK"
write_status local_cynthion_lock_present "$LOCAL_LOCK_PRESENT"
write_status local_cynthion_lock_owner "$LOCAL_LOCK_OWNER"

LATEST_AUDIT="$(latest_d6_audit || true)"
write_status latest_d6_audit "${LATEST_AUDIT:-missing}"
if [ -n "$LATEST_AUDIT" ] && [ -f "$LATEST_AUDIT" ]; then
    write_status latest_d6_audit_result "$(summary_value audit_result "$LATEST_AUDIT")"
    write_status latest_d6_pass_count "$(summary_value pass_count "$LATEST_AUDIT")"
    write_status latest_d6_gap_count "$(summary_value gap_count "$LATEST_AUDIT")"
else
    write_status latest_d6_audit_result missing
    write_status latest_d6_pass_count missing
    write_status latest_d6_gap_count missing
fi

diag_a_preflight_ready=no
diag_a_missing=""
if [ "$ADB_STATE" != device ]; then
    diag_a_missing="${diag_a_missing},p_green_direct_adb_device"
fi
if [ "$FASTBOOT_PRESENT" != no ]; then
    diag_a_missing="${diag_a_missing},p_green_fastboot_absent"
fi
if [ "$CYNTHION_PRESENT" != yes ]; then
    diag_a_missing="${diag_a_missing},p_green_cynthion_analyzer_present"
fi
if [ "$LOCAL_LOCK_PRESENT" != no ]; then
    diag_a_missing="${diag_a_missing},p_green_cynthion_local_lock_free"
fi
diag_a_missing="${diag_a_missing#,}"
if [ -z "$diag_a_missing" ]; then
    diag_a_preflight_ready=yes
    diag_a_missing=none
fi

write_status diagnostic_a_preflight_ready "$diag_a_preflight_ready"
write_status diagnostic_a_preflight_missing "$diag_a_missing"
write_status diagnostic_a_preflight_scope "software_only"
write_status diagnostic_a_physical_topology_confirmed "no"
write_status diagnostic_a_operator_confirm_required "CONTROL_to_build_machine,TARGET_C_to_build_machine,TARGET_A_empty,P_GREEN_direct_build_machine_ADB"
write_status diagnostic_a_operator_move_from "$P_GREEN_DIRECT_USB_MOVE_IDENTITY"
write_status diagnostic_a_operator_move_to "Cynthion_TARGET_A"
write_status diagnostic_a_operator_move_when "after_capture_window_START"
write_status diagnostic_a_operator_restore_to "direct_build_machine_USB_ADB"
write_status diagnostic_a_operator_restore_when "after_capture_window_END"
write_status diagnostic_a_execute_confirm_required "p-green-diagnostic-a-topology-ready"
write_status diagnostic_a_command "./scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --confirm-topology p-green-diagnostic-a-topology-ready --countdown 20 --changed-variable \"Diagnostic A: pre-capture TARGET A empty; move P-GREEN to TARGET A after capture_window=START\""
write_status diagnostic_a_success_signal "P-GREEN disappears from pre-capture direct USB identity and diagnostic_result=PASS_INLINE_ADB_THROUGH_CYNTHION"
write_status diagnostic_a_invalid_signal "diagnostic_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity"
write_status diagnostic_b_preflight_ready "$diag_a_preflight_ready"
write_status diagnostic_b_preflight_missing "$diag_a_missing"
write_status diagnostic_b_preflight_scope "software_only"
write_status diagnostic_b_physical_topology_confirmed "no"
write_status diagnostic_b_operator_confirm_required "CONTROL_to_build_machine,TARGET_A_Dell_KB216,TARGET_C_empty,P_GREEN_direct_build_machine_ADB"
write_status diagnostic_b_execute_confirm_required "p-green-diagnostic-b-topology-ready"
write_status diagnostic_b_command "./scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh --execute --confirm-topology p-green-diagnostic-b-topology-ready --run-audit --changed-variable \"<one physical variable>\""
write_status diagnostic_b_note "D6-relevant phone-host keyboard attach; run only after chosen physical variable is named"
write_status diagnostic_b_operator_move_from "$P_GREEN_DIRECT_USB_MOVE_IDENTITY"
write_status diagnostic_b_operator_move_to "Cynthion_TARGET_C"
write_status diagnostic_b_operator_move_when "after_capture_window_START"
write_status diagnostic_b_operator_restore_to "direct_build_machine_USB_ADB"
write_status diagnostic_b_operator_restore_when "after_capture_window_END"
write_status diagnostic_b_success_signal "phone_host_result=PHONE_HOST_BUS_TRAFFIC_CAPTURED or any attach/reset/descriptor/configuration/interrupt-polling milestone"
write_status diagnostic_b_zero_packet_signal "phone_host_result=ZERO_PACKET_AFTER_PHONE_MOVE"
write_status diagnostic_b_invalid_signal "phone_host_result=NO_PHYSICAL_TRANSITION_OBSERVED or poll keeps showing the pre-capture direct USB identity"

if [ "$diag_a_preflight_ready" = yes ]; then
    write_status diagnostic_a_lane_status "READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A"
    write_status diagnostic_a_next_action "operator_confirm_run_card_diagnostic_a_cable_state_then_execute_wrapper"
    write_status diagnostic_b_lane_status "READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_B"
    write_status diagnostic_b_next_action "operator_confirm_run_card_diagnostic_b_cable_state_then_execute_wrapper"
else
    write_status diagnostic_a_lane_status "BLOCKED_P_GREEN_CYNTHION_DIAGNOSTIC_A_PREFLIGHT"
    write_status diagnostic_a_next_action "fix_missing_preflight_items_before_cable_move"
    write_status diagnostic_b_lane_status "BLOCKED_P_GREEN_CYNTHION_DIAGNOSTIC_B_PREFLIGHT"
    write_status diagnostic_b_next_action "fix_missing_preflight_items_before_cable_move"
fi

lane_status=UNKNOWN
next_action=inspect_status
exit_status=3
if [ "$diag_a_preflight_ready" = yes ]; then
    lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_A
    next_action=operator_confirm_run_card_diagnostic_a_cable_state_then_execute_wrapper
    exit_status=0
else
    lane_status=BLOCKED_P_GREEN_CYNTHION_DIAGNOSTIC_A_PREFLIGHT
    next_action=fix_missing_preflight_items_before_cable_move
    exit_status=3
fi

write_status lane_status "$lane_status"
write_status next_action "$next_action"
write_status exit_status "$exit_status"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
exit "$exit_status"
