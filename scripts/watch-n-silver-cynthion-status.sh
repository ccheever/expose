#!/bin/bash
# Expose OS - poll read-only N-SILVER transport and Cynthion status.
# @ref LLP 0126#build-machine-linux-usb-host - build-machine has multiple phones; this watcher only inventories transports.
# @ref LLP 0129#headless-analyzer-helper - watcher delegates selected dry-runs to the guarded status checker.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/watch-n-silver-cynthion-status.sh [options]

Polls scripts/check-n-silver-cynthion-status.sh and writes per-iteration status
files, a live progress file, and a final summary. This script does not run adb
shell, fastboot boot, reboot, flash, switch Cynthion bitstreams, start Packetry,
or execute analyzer captures.

Options:
  --status-root DIR       Directory for watch output.
  --interval-seconds N    Seconds between polls. Default: 300.
  --max-iterations N      Number of polls before timeout. Default: 96.
  --baseline-status NAME  Status treated as unchanged.
                           Default: BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY.
  --status-change-command COMMAND
                          Run COMMAND with N_SILVER_* environment variables
                          when lane status changes from the baseline. Disabled
                          by default.
  -h, --help              Show this help.

Exit status:
  0  Lane status changed from the baseline status.
  3  Max iterations reached while still blocked at the baseline status.
  1  Status checker errored or wrote malformed output.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-status-watch"
INTERVAL_SECONDS=300
MAX_ITERATIONS=96
BASELINE_STATUS=BLOCKED_TRANSPORT_ABSENT_CYNTHION_READY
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
        echo "silver_adb_state=${last_silver_adb_state:-missing}"
        echo "silver_fastboot_present=${last_silver_fastboot_present:-missing}"
        echo "lowlevel_usb_relevant_present=${last_lowlevel_usb_relevant_present:-missing}"
        echo "lowlevel_usb_relevant_first=${last_lowlevel_usb_relevant_first:-missing}"
        echo "lowlevel_usb_relevant_log=${last_lowlevel_usb_relevant_log:-missing}"
        echo "cynthion_present=${last_cynthion_present:-missing}"
        echo "cynthion_dry_run_guarded=${last_cynthion_dry_run_guarded:-missing}"
        echo "next_action=${last_next_action:-missing}"
        echo "d6_audit_result=${last_d6_audit_result:-missing}"
        echo "d6_audit_gaps=${last_d6_audit_gaps:-missing}"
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
    N_SILVER_WATCH_RESULT=STATUS_CHANGED \
        N_SILVER_LANE_STATUS="$last_status" \
        N_SILVER_ADB_STATE="$last_silver_adb_state" \
        N_SILVER_FASTBOOT_PRESENT="$last_silver_fastboot_present" \
        N_SILVER_LOWLEVEL_USB_RELEVANT_PRESENT="$last_lowlevel_usb_relevant_present" \
        N_SILVER_LOWLEVEL_USB_RELEVANT_FIRST="$last_lowlevel_usb_relevant_first" \
        N_SILVER_LOWLEVEL_USB_RELEVANT_LOG="$last_lowlevel_usb_relevant_log" \
        N_SILVER_CYNTHION_PRESENT="$last_cynthion_present" \
        N_SILVER_CYNTHION_DRY_RUN_GUARDED="$last_cynthion_dry_run_guarded" \
        N_SILVER_NEXT_ACTION="$last_next_action" \
        N_SILVER_D6_AUDIT_RESULT="$last_d6_audit_result" \
        N_SILVER_D6_AUDIT_GAPS="$last_d6_audit_gaps" \
        N_SILVER_STATUS_FILE="$last_status_file" \
        N_SILVER_SUMMARY_FILE="$SUMMARY_FILE" \
        N_SILVER_PROGRESS_FILE="$PROGRESS_FILE" \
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
} >"$SUMMARY_FILE"

last_status=missing
last_status_file=missing
last_silver_adb_state=missing
last_silver_fastboot_present=missing
last_lowlevel_usb_relevant_present=missing
last_lowlevel_usb_relevant_first=missing
last_lowlevel_usb_relevant_log=missing
last_cynthion_present=missing
last_cynthion_dry_run_guarded=missing
last_next_action=missing
last_d6_audit_result=missing
last_d6_audit_gaps=missing

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
    iter_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    status_file="$RUN_DIR/n-silver-cynthion-status-$iter_stamp.txt"
    log_file="$RUN_DIR/n-silver-cynthion-status-$iter_stamp.log"

    set +e
    "$SCRIPT_DIR/check-n-silver-cynthion-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    checker_rc=$?
    set -e

    last_status_file="$status_file"
    if [ -f "$status_file" ]; then
        last_status="$(summary_value lane_status "$status_file")"
        last_silver_adb_state="$(summary_value silver_adb_state "$status_file")"
        last_silver_fastboot_present="$(summary_value silver_fastboot_present "$status_file")"
        last_lowlevel_usb_relevant_present="$(summary_value lowlevel_usb_relevant_present "$status_file")"
        last_lowlevel_usb_relevant_first="$(summary_value lowlevel_usb_relevant_first "$status_file")"
        last_lowlevel_usb_relevant_log="$(summary_value lowlevel_usb_relevant_log "$status_file")"
        last_cynthion_present="$(summary_value cynthion_present "$status_file")"
        last_cynthion_dry_run_guarded="$(summary_value cynthion_dry_run_guarded "$status_file")"
        last_next_action="$(summary_value next_action "$status_file")"
        last_d6_audit_result="$(summary_value d6_audit_result "$status_file")"
        last_d6_audit_gaps="$(summary_value d6_audit_gaps "$status_file")"
    else
        last_status=missing
        last_silver_adb_state=missing
        last_silver_fastboot_present=missing
        last_lowlevel_usb_relevant_present=missing
        last_lowlevel_usb_relevant_first=missing
        last_lowlevel_usb_relevant_log=missing
        last_cynthion_present=missing
        last_cynthion_dry_run_guarded=missing
        last_next_action=missing
        last_d6_audit_result=missing
        last_d6_audit_gaps=missing
    fi

    printf 'iteration=%s checker_rc=%s lane_status=%s silver_adb_state=%s silver_fastboot_present=%s lowlevel_usb_relevant_present=%s cynthion_present=%s cynthion_dry_run_guarded=%s next_action=%s status_file=%s\n' \
        "$iteration" "$checker_rc" "${last_status:-missing}" \
        "${last_silver_adb_state:-missing}" "${last_silver_fastboot_present:-missing}" \
        "${last_lowlevel_usb_relevant_present:-missing}" \
        "${last_cynthion_present:-missing}" "${last_cynthion_dry_run_guarded:-missing}" \
        "${last_next_action:-missing}" "$status_file"
    write_progress

    if { [ "$checker_rc" -ne 0 ] && [ "$checker_rc" -ne 3 ]; } ||
        [ -z "$last_status" ] || [ "$last_status" = missing ]; then
        summary_set final_result ERROR_STATUS_CHECK
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "${last_status:-missing}"
        summary_set final_silver_adb_state "${last_silver_adb_state:-missing}"
        summary_set final_silver_fastboot_present "${last_silver_fastboot_present:-missing}"
        summary_set final_lowlevel_usb_relevant_present "${last_lowlevel_usb_relevant_present:-missing}"
        summary_set final_lowlevel_usb_relevant_first "${last_lowlevel_usb_relevant_first:-missing}"
        summary_set final_lowlevel_usb_relevant_log "${last_lowlevel_usb_relevant_log:-missing}"
        summary_set final_cynthion_present "${last_cynthion_present:-missing}"
        summary_set final_cynthion_dry_run_guarded "${last_cynthion_dry_run_guarded:-missing}"
        summary_set final_next_action "${last_next_action:-missing}"
        summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
        summary_set final_d6_audit_gaps "${last_d6_audit_gaps:-missing}"
        summary_set final_status_file "$last_status_file"
        summary_set exit_status 1
        exit 1
    fi

    if [ "$last_status" != "$BASELINE_STATUS" ]; then
        summary_set final_result STATUS_CHANGED
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "$last_status"
        summary_set final_silver_adb_state "${last_silver_adb_state:-missing}"
        summary_set final_silver_fastboot_present "${last_silver_fastboot_present:-missing}"
        summary_set final_lowlevel_usb_relevant_present "${last_lowlevel_usb_relevant_present:-missing}"
        summary_set final_lowlevel_usb_relevant_first "${last_lowlevel_usb_relevant_first:-missing}"
        summary_set final_lowlevel_usb_relevant_log "${last_lowlevel_usb_relevant_log:-missing}"
        summary_set final_cynthion_present "${last_cynthion_present:-missing}"
        summary_set final_cynthion_dry_run_guarded "${last_cynthion_dry_run_guarded:-missing}"
        summary_set final_next_action "${last_next_action:-missing}"
        summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
        summary_set final_d6_audit_gaps "${last_d6_audit_gaps:-missing}"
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

summary_set final_result BASELINE_TIMEOUT
summary_set final_iteration "$MAX_ITERATIONS"
summary_set final_checker_rc "$checker_rc"
summary_set final_lane_status "${last_status:-missing}"
summary_set final_silver_adb_state "${last_silver_adb_state:-missing}"
summary_set final_silver_fastboot_present "${last_silver_fastboot_present:-missing}"
summary_set final_lowlevel_usb_relevant_present "${last_lowlevel_usb_relevant_present:-missing}"
summary_set final_lowlevel_usb_relevant_first "${last_lowlevel_usb_relevant_first:-missing}"
summary_set final_lowlevel_usb_relevant_log "${last_lowlevel_usb_relevant_log:-missing}"
summary_set final_cynthion_present "${last_cynthion_present:-missing}"
summary_set final_cynthion_dry_run_guarded "${last_cynthion_dry_run_guarded:-missing}"
summary_set final_next_action "${last_next_action:-missing}"
summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
summary_set final_d6_audit_gaps "${last_d6_audit_gaps:-missing}"
summary_set final_status_file "$last_status_file"
summary_set exit_status 3
exit 3
