#!/bin/bash
# Expose OS - poll read-only N-PINK lane status until evidence appears or status changes.
# @ref LLP 0134#n-pink - Pink phone work remains attended; this watcher only reads host status.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/watch-n-pink-lane-status.sh [options]

Polls scripts/check-n-pink-lane-status.sh --check-windows and writes
per-iteration status files plus a final summary. This script does not run adb,
fastboot, flash, reboot, or start a phone probe.

Options:
  --status-root DIR       Directory for watch output.
  --interval-seconds N    Seconds between polls. Default: 300.
  --max-iterations N      Number of polls before timeout. Default: 12.
  --baseline-status NAME  Status treated as unchanged.
                           Default: BLOCKED_OPERATOR_ATTENDED_KEYBOARD.
  --windows-ssh TARGET    SSH target for the Windows bench.
                           Default: cchee@100.85.26.90.
  --status-change-command COMMAND
                         Run COMMAND with N_PINK_* environment variables when
                         lane status changes or volatile-run evidence appears.
                         Disabled by default.
  -h, --help              Show this help.

Exit status:
  0  Lane status changed or matching volatile-run evidence appeared.
  3  Max iterations reached while still blocked at the baseline status.
  1  Status checker errored or wrote malformed output.
  2  Bad command-line usage.

Example local audio alert:
  scripts/watch-n-pink-lane-status.sh --status-change-command \
    'say "N Pink evidence is ready. Check the status file."'
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-pink-status-watch"
INTERVAL_SECONDS=300
MAX_ITERATIONS=12
BASELINE_STATUS=BLOCKED_OPERATOR_ATTENDED_KEYBOARD
WINDOWS_SSH="${WINDOWS_SSH:-cchee@100.85.26.90}"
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
        --windows-ssh)
            [ "$#" -ge 2 ] || { echo "ERROR: --windows-ssh requires a value." >&2; exit 2; }
            WINDOWS_SSH="$2"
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
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$STATUS_ROOT/latest"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

{
    echo "timestamp_utc=$STAMP"
    echo "status_root=$STATUS_ROOT"
    echo "run_dir=$RUN_DIR"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "baseline_status=$BASELINE_STATUS"
    echo "windows_ssh=$WINDOWS_SSH"
    echo "status_change_command=${STATUS_CHANGE_COMMAND:-none}"
} >"$SUMMARY_FILE"

last_status=missing
last_status_file=missing
last_exit_code=missing
last_d6_audit_result=missing
last_d6_audit_gap_count=missing
last_windows_poller_count=missing
last_windows_volatile_drill_count=missing
last_windows_volatile_zip_count=missing
last_windows_volatile_latest_drill=missing
last_windows_volatile_latest_zip=missing

run_status_change_command() {
    local result="$1"
    local command_rc

    if [ -z "$STATUS_CHANGE_COMMAND" ]; then
        summary_set final_status_change_command_rc not_configured
        return
    fi

    set +e
    N_PINK_WATCH_RESULT="$result" \
        N_PINK_LANE_STATUS="$last_status" \
        N_PINK_D6_AUDIT_RESULT="$last_d6_audit_result" \
        N_PINK_D6_AUDIT_GAP_COUNT="$last_d6_audit_gap_count" \
        N_PINK_WINDOWS_POLLER_COUNT="$last_windows_poller_count" \
        N_PINK_WINDOWS_VOLATILE_DRILL_COUNT="$last_windows_volatile_drill_count" \
        N_PINK_WINDOWS_VOLATILE_ZIP_COUNT="$last_windows_volatile_zip_count" \
        N_PINK_WINDOWS_VOLATILE_LATEST_DRILL="$last_windows_volatile_latest_drill" \
        N_PINK_WINDOWS_VOLATILE_LATEST_ZIP="$last_windows_volatile_latest_zip" \
        N_PINK_STATUS_FILE="$last_status_file" \
        N_PINK_SUMMARY_FILE="$SUMMARY_FILE" \
        sh -c "$STATUS_CHANGE_COMMAND"
    command_rc=$?
    set -e

    summary_set final_status_change_command_rc "$command_rc"
    printf 'status_change_command_rc=%s\n' "$command_rc"
}

finish_summary() {
    local result="$1"
    local iteration="$2"
    local exit_status="$3"

    summary_set final_result "$result"
    summary_set final_iteration "$iteration"
    summary_set final_checker_rc "$last_exit_code"
    summary_set final_lane_status "${last_status:-missing}"
    summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
    summary_set final_d6_audit_gap_count "${last_d6_audit_gap_count:-missing}"
    summary_set final_windows_poller_count "${last_windows_poller_count:-missing}"
    summary_set final_windows_volatile_drill_count "${last_windows_volatile_drill_count:-missing}"
    summary_set final_windows_volatile_zip_count "${last_windows_volatile_zip_count:-missing}"
    summary_set final_windows_volatile_latest_drill "${last_windows_volatile_latest_drill:-missing}"
    summary_set final_windows_volatile_latest_zip "${last_windows_volatile_latest_zip:-missing}"
    summary_set final_status_file "$last_status_file"
    summary_set exit_status "$exit_status"
}

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
    iter_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    status_file="$RUN_DIR/n-pink-status-$iter_stamp.txt"
    log_file="$RUN_DIR/n-pink-status-$iter_stamp.log"

    set +e
    "$SCRIPT_DIR/check-n-pink-lane-status.sh" \
        --check-windows \
        --windows-ssh "$WINDOWS_SSH" \
        --status-file "$status_file" >"$log_file" 2>&1
    checker_rc=$?
    set -e

    last_status_file="$status_file"
    last_exit_code="$checker_rc"
    if [ -f "$status_file" ]; then
        last_status="$(summary_value lane_status "$status_file")"
        last_d6_audit_result="$(summary_value d6_audit_result "$status_file")"
        last_d6_audit_gap_count="$(summary_value d6_audit_gap_count "$status_file")"
        last_windows_poller_count="$(summary_value windows_poller_count "$status_file")"
        last_windows_volatile_drill_count="$(summary_value windows_volatile_drill_count "$status_file")"
        last_windows_volatile_zip_count="$(summary_value windows_volatile_zip_count "$status_file")"
        last_windows_volatile_latest_drill="$(summary_value windows_volatile_latest_drill "$status_file")"
        last_windows_volatile_latest_zip="$(summary_value windows_volatile_latest_zip "$status_file")"
    else
        last_status=missing
        last_d6_audit_result=missing
        last_d6_audit_gap_count=missing
        last_windows_poller_count=missing
        last_windows_volatile_drill_count=missing
        last_windows_volatile_zip_count=missing
        last_windows_volatile_latest_drill=missing
        last_windows_volatile_latest_zip=missing
    fi

    printf 'iteration=%s checker_rc=%s lane_status=%s d6_audit_result=%s d6_audit_gap_count=%s windows_poller_count=%s windows_volatile_drill_count=%s windows_volatile_zip_count=%s status_file=%s\n' \
        "$iteration" "$checker_rc" "${last_status:-missing}" "${last_d6_audit_result:-missing}" \
        "${last_d6_audit_gap_count:-missing}" "${last_windows_poller_count:-missing}" \
        "${last_windows_volatile_drill_count:-missing}" "${last_windows_volatile_zip_count:-missing}" \
        "$status_file"

    if [ "$checker_rc" -ne 0 ] || [ -z "$last_status" ] || [ "$last_status" = missing ]; then
        finish_summary ERROR_STATUS_CHECK "$iteration" 1
        exit 1
    fi

    if [ "$last_status" != "$BASELINE_STATUS" ] && [ "$last_status" != "BLOCKED_STALE_WINDOWS_POLLER" ]; then
        finish_summary STATUS_CHANGED "$iteration" 0
        run_status_change_command STATUS_CHANGED
        exit 0
    fi

    if [ "${last_windows_poller_count:-missing}" = 0 ] &&
        { [ "${last_windows_volatile_drill_count:-0}" != 0 ] || [ "${last_windows_volatile_zip_count:-0}" != 0 ]; }; then
        finish_summary VOLATILE_EVIDENCE_AVAILABLE "$iteration" 0
        run_status_change_command VOLATILE_EVIDENCE_AVAILABLE
        exit 0
    fi

    if [ "$iteration" -lt "$MAX_ITERATIONS" ]; then
        sleep "$INTERVAL_SECONDS"
    fi
    iteration=$((iteration + 1))
done

finish_summary TIMEOUT_BASELINE_STATUS "$MAX_ITERATIONS" 3
exit 3
