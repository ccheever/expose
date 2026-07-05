#!/bin/bash
# Expose OS - continue the N-SILVER passive-trigger watcher after timeout.
# @ref LLP 0126#build-machine-linux-usb-host - N-SILVER unattended follow-up must avoid duplicate Cynthion claimers.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/continue-n-silver-passive-trigger-watch.sh --after-pid PID [options]

Waits for an existing N-SILVER passive-trigger watcher to exit. If that watcher
ended only because it reached the unchanged baseline timeout, this script starts
a new passive-trigger watcher. If the watcher exited because status changed or
because the checker errored, this script records that and does not start a new
watcher.

Options:
  --after-pid PID         Existing watcher PID to wait for.
  --status-root DIR       Watch output directory.
  --trigger-root DIR      Passive inventory trigger output directory.
  --interval-seconds N    Seconds between polls for the next watcher. Default: 300.
  --max-iterations N      Number of polls for the next watcher. Default: 96.
  --pid-file PATH         PID file for the launched watcher.
  --wait-seconds N        Seconds between after-pid liveness checks. Default: 60.
  --dry-run               Record whether continuation would launch, but do not
                          start a watcher.
  -h, --help              Show this help.

Exit status:
  0  Continuation launched, or no continuation was needed after a status change.
  1  Could not inspect the completed watcher summary or launch continuation.
  2  Bad command-line usage.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch"
TRIGGER_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger"
INTERVAL_SECONDS=300
MAX_ITERATIONS=96
WAIT_SECONDS=60
AFTER_PID=""
PID_FILE="$STATUS_ROOT/watcher.pid"
PID_FILE_ARG_SET=no
DRY_RUN=no

while [ "$#" -gt 0 ]; do
    case "$1" in
        --after-pid)
            [ "$#" -ge 2 ] || { echo "ERROR: --after-pid requires a value." >&2; exit 2; }
            AFTER_PID="$2"
            shift 2
            ;;
        --status-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-root requires a value." >&2; exit 2; }
            STATUS_ROOT="$2"
            shift 2
            ;;
        --trigger-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --trigger-root requires a value." >&2; exit 2; }
            TRIGGER_ROOT="$2"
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
        --pid-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --pid-file requires a value." >&2; exit 2; }
            PID_FILE="$2"
            PID_FILE_ARG_SET=yes
            shift 2
            ;;
        --wait-seconds)
            [ "$#" -ge 2 ] || { echo "ERROR: --wait-seconds requires a value." >&2; exit 2; }
            WAIT_SECONDS="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN=yes
            shift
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

case "$AFTER_PID" in
    ''|*[!0-9]*)
        echo "ERROR: --after-pid must be a positive integer." >&2
        exit 2
        ;;
esac

for value_name in INTERVAL_SECONDS MAX_ITERATIONS WAIT_SECONDS; do
    value="${!value_name}"
    case "$value" in
        ''|*[!0-9]*)
            echo "ERROR: ${value_name} must be a non-negative integer." >&2
            exit 2
            ;;
    esac
done

if [ "$MAX_ITERATIONS" -le 0 ]; then
    echo "ERROR: --max-iterations must be greater than zero." >&2
    exit 2
fi

if [ "$PID_FILE_ARG_SET" = no ]; then
    PID_FILE="$STATUS_ROOT/watcher.pid"
fi

mkdir -p "$STATUS_ROOT" "$(dirname "$PID_FILE")"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
SUMMARY_FILE="$STATUS_ROOT/continuation-$STAMP.txt"
ln -sfn "$(basename "$SUMMARY_FILE")" "$STATUS_ROOT/latest-continuation.txt"

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

progress_file="$STATUS_ROOT/latest-progress.txt"
after_run_dir=""
if [ -f "$progress_file" ]; then
    after_run_dir="$(summary_value run_dir "$progress_file")"
fi

after_pid_still_target_watcher() {
    local command

    command="$(ps -p "$AFTER_PID" -o command= 2>/dev/null || true)"
    [ -n "$command" ] &&
        printf '%s\n' "$command" | grep -Fq "watch-n-silver-cynthion-status.sh" &&
        printf '%s\n' "$command" | grep -Fq "$STATUS_ROOT"
}

{
    echo "timestamp_utc=$STAMP"
    echo "after_pid=$AFTER_PID"
    echo "status_root=$STATUS_ROOT"
    echo "trigger_root=$TRIGGER_ROOT"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "wait_seconds=$WAIT_SECONDS"
    echo "pid_file=$PID_FILE"
    echo "after_run_dir=${after_run_dir:-missing}"
    echo "dry_run=$DRY_RUN"
} >"$SUMMARY_FILE"

while after_pid_still_target_watcher; do
    sleep "$WAIT_SECONDS"
done

summary_set after_pid_exit_detected_utc "$(date -u +%Y%m%dT%H%M%SZ)"

if [ -n "$after_run_dir" ] && [ -f "$after_run_dir/summary.txt" ]; then
    COMPLETED_SUMMARY="$after_run_dir/summary.txt"
else
    COMPLETED_SUMMARY="$STATUS_ROOT/latest/summary.txt"
fi
if [ ! -f "$COMPLETED_SUMMARY" ]; then
    summary_set result "NO_COMPLETED_SUMMARY"
    summary_set exit_status 1
    cat "$SUMMARY_FILE"
    exit 1
fi

final_result="$(summary_value final_result "$COMPLETED_SUMMARY")"
final_status="$(summary_value final_lane_status "$COMPLETED_SUMMARY")"
completed_progress="$(summary_value progress_file "$COMPLETED_SUMMARY")"
if [ -z "$completed_progress" ] && [ -n "$after_run_dir" ]; then
    completed_progress="$after_run_dir/progress.txt"
fi
baseline_status="$(summary_value baseline_status "$COMPLETED_SUMMARY")"
completed_max_iterations="$(summary_value max_iterations "$COMPLETED_SUMMARY")"
progress_iteration=""
progress_lane_status=""
if [ -n "$completed_progress" ] && [ -f "$completed_progress" ]; then
    progress_iteration="$(summary_value iteration "$completed_progress")"
    progress_lane_status="$(summary_value lane_status "$completed_progress")"
fi

if [ -z "$final_result" ] &&
    [ -n "$completed_max_iterations" ] &&
    [ "$progress_iteration" = "$completed_max_iterations" ] &&
    [ -n "$baseline_status" ] &&
    [ "$progress_lane_status" = "$baseline_status" ]; then
    final_result=BASELINE_TIMEOUT
    summary_set completed_final_result_inferred yes
fi

summary_set completed_summary "$COMPLETED_SUMMARY"
summary_set completed_final_result "${final_result:-missing}"
summary_set completed_final_lane_status "${final_status:-missing}"
summary_set completed_progress "${completed_progress:-missing}"
summary_set completed_progress_iteration "${progress_iteration:-missing}"
summary_set completed_progress_lane_status "${progress_lane_status:-missing}"

if [ "$final_result" != "BASELINE_TIMEOUT" ]; then
    summary_set result "NO_CONTINUATION_FOR_FINAL_RESULT"
    summary_set exit_status 0
    cat "$SUMMARY_FILE"
    exit 0
fi

if [ "$DRY_RUN" = yes ]; then
    summary_set result "DRY_RUN_WOULD_LAUNCH_CONTINUATION"
    summary_set exit_status 0
    cat "$SUMMARY_FILE"
    exit 0
fi

launch_log="$STATUS_ROOT/continuation-launch-$STAMP.log"
set +e
"$REPO_ROOT/scripts/start-n-silver-passive-trigger-watch.sh" \
    --status-root "$STATUS_ROOT" \
    --trigger-root "$TRIGGER_ROOT" \
    --interval-seconds "$INTERVAL_SECONDS" \
    --max-iterations "$MAX_ITERATIONS" \
    --pid-file "$PID_FILE" >"$launch_log" 2>&1
launch_rc=$?
set -e

summary_set launch_log "$launch_log"
summary_set launch_rc "$launch_rc"

if [ "$launch_rc" -ne 0 ]; then
    summary_set result "CONTINUATION_LAUNCH_FAILED"
    summary_set exit_status 1
    cat "$SUMMARY_FILE"
    exit 1
fi

new_pid="$(awk -F= '$1 == "watcher_pid" { print $2; exit }' "$launch_log" 2>/dev/null | tr -d '\r')"
already_running="$(awk -F= '$1 == "already_running" { print $2; exit }' "$launch_log" 2>/dev/null | tr -d '\r')"
summary_set new_watcher_pid "${new_pid:-missing}"
summary_set start_already_running "${already_running:-missing}"
summary_set result "CONTINUATION_LAUNCHED"
summary_set exit_status 0
cat "$SUMMARY_FILE"
exit 0
