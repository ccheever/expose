#!/bin/bash
# Expose OS - poll read-only P-LAVENDER lane status until it changes or times out.
# @ref LLP 0134#p-lavender - Lavender remains blocked until ADB authorization or bootloader transport appears.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/watch-p-lavender-lane-status.sh [options]

Polls scripts/check-p-lavender-lane-status.sh and writes per-iteration status
files, a live progress file, and a final summary. This script does not run adb
shell, reboot, flash, or start a phone probe.

Options:
  --status-root DIR       Directory for watch output.
  --interval-seconds N    Seconds between polls. Default: 300.
  --max-iterations N      Number of polls before timeout. Default: 12.
  --baseline-status NAME  Status treated as unchanged.
                           Default: BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER.
  --status-change-command COMMAND
                          Run COMMAND with P_LAVENDER_* environment variables
                          when lane status changes from the baseline. Disabled
                          by default.
  -h, --help              Show this help.

Exit status:
  0  Lane status changed from the baseline status.
  3  Max iterations reached while still blocked at the baseline status.
  1  Status checker errored or wrote malformed output.
  2  Bad command-line usage.

Example local audio alert:
  scripts/watch-p-lavender-lane-status.sh --status-change-command \
    'say "P Lavender transport changed. Check the status file."'

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-LAVENDER serial 5B281JEA315841.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/p-lavender-status-watch"
INTERVAL_SECONDS=300
MAX_ITERATIONS=12
BASELINE_STATUS=BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
STATUS_CHANGE_COMMAND=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-root requires a value." >&2; exit 2; }
            STATUS_ROOT="$2"
            shift 2
            ;;
        --interval-seconds)
            [ "$#" -ge 2 ] || { echo "ERROR: --interval-seconds requires a value." >&2; exit 2; }
            INTERVAL_SECONDS="$2"
            shift 2
            ;;
        --max-iterations)
            [ "$#" -ge 2 ] || { echo "ERROR: --max-iterations requires a value." >&2; exit 2; }
            MAX_ITERATIONS="$2"
            shift 2
            ;;
        --baseline-status)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-status requires a value." >&2; exit 2; }
            BASELINE_STATUS="$2"
            shift 2
            ;;
        --status-change-command)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-change-command requires a value." >&2; exit 2; }
            STATUS_CHANGE_COMMAND="$2"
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

case "$INTERVAL_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: --interval-seconds must be a non-negative integer." >&2
        exit 2
        ;;
esac

case "$MAX_ITERATIONS" in
    ''|*[!0-9]*)
        echo "ERROR: --max-iterations must be a positive integer." >&2
        exit 2
        ;;
esac

if [ "$MAX_ITERATIONS" -le 0 ]; then
    echo "ERROR: --max-iterations must be greater than zero." >&2
    exit 2
fi

RUN_DIR="$STATUS_ROOT/$STAMP"
SUMMARY_FILE="$RUN_DIR/summary.txt"
PROGRESS_FILE="$RUN_DIR/progress.txt"
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$STATUS_ROOT/latest"
ln -sfn "$STAMP/progress.txt" "$STATUS_ROOT/latest-progress.txt"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

write_progress() {
    local progress_tmp="$PROGRESS_FILE.tmp"

    {
        echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        echo "watcher_started_utc=$STAMP"
        echo "status_root=$STATUS_ROOT"
        echo "run_dir=$RUN_DIR"
        echo "iteration=$iteration"
        echo "checker_rc=$checker_rc"
        echo "lane_status=${last_status:-missing}"
        echo "recapture_result=${last_recapture_result:-missing}"
        echo "recapture_adb_state=${last_recapture_adb_state:-missing}"
        echo "recapture_fastboot_present=${last_recapture_fastboot_present:-missing}"
        echo "recapture_usb_present=${last_recapture_usb_present:-missing}"
        echo "qualification_result=${last_qualification_result:-missing}"
        echo "d6_audit_result=${last_d6_audit_result:-missing}"
        echo "d6_audit_gap_count=${last_d6_audit_gap_count:-missing}"
        echo "next_operator_action=${last_next_operator_action:-missing}"
        echo "status_file=$last_status_file"
        echo "log_file=$log_file"
    } >"$progress_tmp"
    mv "$progress_tmp" "$PROGRESS_FILE"
}

run_status_change_command() {
    local command_rc

    if [ -z "$STATUS_CHANGE_COMMAND" ]; then
        summary_set final_status_change_command_rc not_configured
        return
    fi

    set +e
    P_LAVENDER_WATCH_RESULT=STATUS_CHANGED \
        P_LAVENDER_LANE_STATUS="$last_status" \
        P_LAVENDER_RECAPTURE_RESULT="$last_recapture_result" \
        P_LAVENDER_RECAPTURE_ADB_STATE="$last_recapture_adb_state" \
        P_LAVENDER_RECAPTURE_FASTBOOT_PRESENT="$last_recapture_fastboot_present" \
        P_LAVENDER_RECAPTURE_USB_PRESENT="$last_recapture_usb_present" \
        P_LAVENDER_QUALIFICATION_RESULT="$last_qualification_result" \
        P_LAVENDER_D6_AUDIT_RESULT="$last_d6_audit_result" \
        P_LAVENDER_D6_AUDIT_GAP_COUNT="$last_d6_audit_gap_count" \
        P_LAVENDER_NEXT_OPERATOR_ACTION="$last_next_operator_action" \
        P_LAVENDER_STATUS_FILE="$last_status_file" \
        P_LAVENDER_SUMMARY_FILE="$SUMMARY_FILE" \
        P_LAVENDER_PROGRESS_FILE="$PROGRESS_FILE" \
        sh -c "$STATUS_CHANGE_COMMAND"
    command_rc=$?
    set -e

    summary_set final_status_change_command_rc "$command_rc"
    printf 'status_change_command_rc=%s\n' "$command_rc"
}

{
    echo "timestamp_utc=$STAMP"
    echo "status_root=$STATUS_ROOT"
    echo "run_dir=$RUN_DIR"
    echo "progress_file=$PROGRESS_FILE"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "baseline_status=$BASELINE_STATUS"
    echo "status_change_command=${STATUS_CHANGE_COMMAND:-none}"
    echo "android_serial=${ANDROID_SERIAL:-5B281JEA315841}"
    echo "fastboot_serial=${FASTBOOT_SERIAL:-${ANDROID_SERIAL:-5B281JEA315841}}"
} >"$SUMMARY_FILE"

last_status=missing
last_status_file=missing
last_exit_code=missing
last_recapture_result=missing
last_recapture_adb_state=missing
last_recapture_fastboot_present=missing
last_recapture_usb_present=missing
last_qualification_result=missing
last_d6_audit_result=missing
last_d6_audit_gap_count=missing
last_next_operator_action=missing

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
    iter_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    status_file="$RUN_DIR/p-lavender-status-$iter_stamp.txt"
    log_file="$RUN_DIR/p-lavender-status-$iter_stamp.log"

    set +e
    "$SCRIPT_DIR/check-p-lavender-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    checker_rc=$?
    set -e

    last_status_file="$status_file"
    last_exit_code="$checker_rc"
    if [ -f "$status_file" ]; then
        last_status="$(summary_value lane_status "$status_file")"
        last_recapture_result="$(summary_value recapture_result "$status_file")"
        last_recapture_adb_state="$(summary_value recapture_adb_state "$status_file")"
        last_recapture_fastboot_present="$(summary_value recapture_fastboot_present "$status_file")"
        last_recapture_usb_present="$(summary_value recapture_usb_present "$status_file")"
        last_qualification_result="$(summary_value qualification_result "$status_file")"
        last_d6_audit_result="$(summary_value d6_audit_result "$status_file")"
        last_d6_audit_gap_count="$(summary_value d6_audit_gap_count "$status_file")"
        last_next_operator_action="$(summary_value next_operator_action "$status_file")"
    else
        last_status=missing
        last_recapture_result=missing
        last_recapture_adb_state=missing
        last_recapture_fastboot_present=missing
        last_recapture_usb_present=missing
        last_qualification_result=missing
        last_d6_audit_result=missing
        last_d6_audit_gap_count=missing
        last_next_operator_action=missing
    fi

    printf 'iteration=%s checker_rc=%s lane_status=%s recapture_result=%s adb_state=%s fastboot_present=%s usb_present=%s qualification_result=%s d6_audit_result=%s d6_audit_gap_count=%s next_operator_action=%s status_file=%s\n' \
        "$iteration" "$checker_rc" "${last_status:-missing}" "${last_recapture_result:-missing}" \
        "${last_recapture_adb_state:-missing}" "${last_recapture_fastboot_present:-missing}" \
        "${last_recapture_usb_present:-missing}" "${last_qualification_result:-missing}" \
        "${last_d6_audit_result:-missing}" "${last_d6_audit_gap_count:-missing}" \
        "${last_next_operator_action:-missing}" "$status_file"
    write_progress

    if { [ "$checker_rc" -ne 0 ] && [ "$checker_rc" -ne 3 ]; } ||
        [ -z "$last_status" ] || [ "$last_status" = missing ]; then
        summary_set final_result ERROR_STATUS_CHECK
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "${last_status:-missing}"
        summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
        summary_set final_d6_audit_gap_count "${last_d6_audit_gap_count:-missing}"
        summary_set final_status_file "$last_status_file"
        summary_set exit_status 1
        exit 1
    fi

    if [ "$last_status" != "$BASELINE_STATUS" ]; then
        summary_set final_result STATUS_CHANGED
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "$last_status"
        summary_set final_recapture_result "$last_recapture_result"
        summary_set final_recapture_adb_state "$last_recapture_adb_state"
        summary_set final_recapture_fastboot_present "$last_recapture_fastboot_present"
        summary_set final_recapture_usb_present "$last_recapture_usb_present"
        summary_set final_qualification_result "$last_qualification_result"
        summary_set final_d6_audit_result "$last_d6_audit_result"
        summary_set final_d6_audit_gap_count "$last_d6_audit_gap_count"
        summary_set final_next_operator_action "$last_next_operator_action"
        summary_set final_status_file "$last_status_file"
        run_status_change_command
        summary_set exit_status 0
        exit 0
    fi

    if [ "$iteration" -lt "$MAX_ITERATIONS" ]; then
        sleep "$INTERVAL_SECONDS"
    fi
    iteration=$((iteration + 1))
done

summary_set final_result TIMEOUT_BASELINE_STATUS
summary_set final_iteration "$MAX_ITERATIONS"
summary_set final_checker_rc "$last_exit_code"
summary_set final_lane_status "$last_status"
summary_set final_recapture_result "$last_recapture_result"
summary_set final_recapture_adb_state "$last_recapture_adb_state"
summary_set final_recapture_fastboot_present "$last_recapture_fastboot_present"
summary_set final_recapture_usb_present "$last_recapture_usb_present"
summary_set final_qualification_result "$last_qualification_result"
summary_set final_d6_audit_result "$last_d6_audit_result"
summary_set final_d6_audit_gap_count "$last_d6_audit_gap_count"
summary_set final_next_operator_action "$last_next_operator_action"
summary_set final_status_file "$last_status_file"
summary_set exit_status 3
exit 3
