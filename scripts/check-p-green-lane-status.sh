#!/bin/bash
# Expose OS - read-only P-GREEN lane status checker
# @ref LLP 0134#p-green - Green's admission/qualification/MAX77759 gates must stay explicit and serial-pinned.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-green-lane-status.sh [--status-file PATH]

Runs read-only/dry-run P-GREEN gate checks and writes a key=value status file.
This script does not run adb shell, reboot, flash, or start a phone probe.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-GREEN serial 63180DLCQ000AN.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-status"
STATUS_FILE=""

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --status-file requires a path." >&2
                usage
                exit 1
            fi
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
            exit 1
            ;;
    esac
done

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-green-status-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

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

latest_summary() {
    readlink -f "$1/latest/summary.txt" 2>/dev/null || true
}

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status android_serial "$ADB_SERIAL"
write_status fastboot_serial "$FASTBOOT_SERIAL"
write_status expected_adb_product "$EXPECTED_ADB_PRODUCT"
write_status expected_fastboot_product "$EXPECTED_FASTBOOT_PRODUCT"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"

PRIOR_QUAL_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs")"
PRIOR_QUAL_RESULT=""
if [ -f "$PRIOR_QUAL_SUMMARY" ]; then
    PRIOR_QUAL_RESULT="$(summary_value result "$PRIOR_QUAL_SUMMARY")"
fi
write_status prior_qualification_summary "${PRIOR_QUAL_SUMMARY:-missing}"
write_status prior_qualification_result "${PRIOR_QUAL_RESULT:-missing}"

run_capture recapture_dry_run env \
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    "$SCRIPT_DIR/recapture-p-green-post-restore-state.sh"

RECAPTURE_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/post-restore-recapture-runs")"
RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_SUMMARY")"
write_status recapture_summary "$RECAPTURE_SUMMARY"
write_status recapture_result "${RECAPTURE_RESULT:-missing}"
write_status recapture_adb_state "$(summary_value adb_state "$RECAPTURE_SUMMARY")"
write_status recapture_fastboot_present "$(summary_value fastboot_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_present "$(summary_value usb_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_sysfs_first_line "$(summary_value usb_sysfs_first_line "$RECAPTURE_SUMMARY")"

QUALIFICATION_FOR_MAX="$PRIOR_QUAL_SUMMARY"
QUALIFICATION_RESULT="$PRIOR_QUAL_RESULT"
if [ "$PRIOR_QUAL_RESULT" != "PASS_QUALIFICATION_SMOKE" ]; then
    run_capture qualification_chain_dry_run env \
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
        "$SCRIPT_DIR/run-p-green-postrestore-qualification-chain.sh"
    QUALIFICATION_FOR_MAX="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs")"
    QUALIFICATION_RESULT="$(summary_value result "$QUALIFICATION_FOR_MAX")"
else
    write_status qualification_chain_dry_run_exit_code skipped_existing_pass
fi
write_status qualification_summary "${QUALIFICATION_FOR_MAX:-missing}"
write_status qualification_result "${QUALIFICATION_RESULT:-missing}"

run_capture max77759_handoff_dry_run env \
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    QUALIFICATION_CHAIN_SUMMARY="$QUALIFICATION_FOR_MAX" \
    "$SCRIPT_DIR/run-p-green-max77759-handoff.sh"

MAX_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs")"
write_status max77759_summary "$MAX_SUMMARY"
write_status max77759_result "$(summary_value result "$MAX_SUMMARY")"
write_status max77759_gate_gap_count "$(summary_value gate_gap_count "$MAX_SUMMARY")"
write_status max77759_probe_init_boot_status "$(summary_value probe_init_boot_status "$MAX_SUMMARY")"
write_status max77759_probe_boot_status "$(summary_value probe_boot_status "$MAX_SUMMARY")"
write_status max77759_stock_init_boot_status "$(summary_value stock_init_boot_status "$MAX_SUMMARY")"

LANE_STATUS="UNKNOWN"
case "$RECAPTURE_RESULT" in
    DRY_RUN_ADB_READY)
        if [ "$QUALIFICATION_RESULT" = "PASS_QUALIFICATION_SMOKE" ]; then
            LANE_STATUS="READY_FOR_MAX77759_ATTENDED_GATE"
        else
            LANE_STATUS="READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN"
        fi
        ;;
    DRY_RUN_FASTBOOT_READY)
        LANE_STATUS="READY_FOR_BOOTLOADER_ONLY_RECAPTURE"
        ;;
    DRY_RUN_USB_ONLY)
        LANE_STATUS="BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER"
        ;;
    DRY_RUN_TARGET_ABSENT)
        LANE_STATUS="BLOCKED_TARGET_ABSENT"
        ;;
    DRY_RUN_ADB_*)
        LANE_STATUS="BLOCKED_${RECAPTURE_RESULT}"
        ;;
esac

write_status lane_status "$LANE_STATUS"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
