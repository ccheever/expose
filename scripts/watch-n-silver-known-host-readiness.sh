#!/bin/bash
# Expose OS - read-only watcher for N-SILVER known-host readiness.
# @ref LLP 0129#headless-analyzer-helper - readiness polling is not D6 proof and must never start capture.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="${OUTPUT_ROOT:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch}"
RUNNER="${RUNNER:-$REPO_ROOT/scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh}"
INTERVAL_S=300
ITERATIONS=96
LABEL_PREFIX="n-silver-known-host-readiness-watch"
LOCK_DIR="${LOCK_DIR:-}"

usage() {
    cat >&2 <<EOF
Usage: ./scripts/watch-n-silver-known-host-readiness.sh [options]

Polls the N-SILVER same-analyzer known-host keyboard-baseline readiness gate.
This script only invokes the wrapper with --check-ready. It never passes
--execute, never passes the topology-confirm token, never starts a Cynthion
capture, and never runs phone-side commands.

Options:
  --interval SECONDS     Delay between polls. Default: $INTERVAL_S.
  --iterations COUNT     Maximum poll count. Default: $ITERATIONS.
  --output-root DIR      Directory for timestamped watch logs.
  --runner PATH          Readiness wrapper to invoke. Default: $RUNNER.
  --label-prefix NAME    Label prefix passed to the readiness wrapper.
  --lock-dir DIR         Active-watch lock directory. Default: OUTPUT_ROOT/.active-watch.lock.
  -h, --help             Show this help.

Exit codes:
  0  readiness reached
  3  maximum polls reached without readiness
  4  another readiness watcher is already running
  2  invalid arguments or runner missing
EOF
}

positive_integer() {
    case "$1" in
        ''|*[!0-9]*)
            return 1
            ;;
    esac
    [ "$1" -gt 0 ]
}

summary_value() {
    local key="$1"
    local file="$2"
    awk -F= -v key="$key" '$1 == key { value=$2 } END { if (value != "") print value }' "$file" 2>/dev/null || true
}

release_lock() {
    if [ "${LOCK_HELD:-no}" = yes ]; then
        rm -f "$LOCK_DIR/pid" "$LOCK_DIR/started_at_utc" "$LOCK_DIR/run_dir"
        rmdir "$LOCK_DIR" 2>/dev/null || true
    fi
}

acquire_lock() {
    local existing_pid

    if mkdir "$LOCK_DIR" 2>/dev/null; then
        LOCK_HELD=yes
        trap release_lock EXIT INT TERM
        echo "$$" > "$LOCK_DIR/pid"
        date -u +%Y%m%dT%H%M%SZ > "$LOCK_DIR/started_at_utc"
        return 0
    fi

    existing_pid="$(cat "$LOCK_DIR/pid" 2>/dev/null || true)"
    if [ -n "$existing_pid" ] && kill -0 "$existing_pid" 2>/dev/null; then
        echo "n_silver_known_host_readiness_watch=already_running"
        echo "lock_dir=$LOCK_DIR"
        echo "existing_pid=$existing_pid"
        echo "safe_mode=check_ready_only"
        echo "execute_used=no"
        echo "topology_confirm_used=no"
        exit 4
    fi

    echo "warning=stale_readiness_watch_lock_removed"
    echo "lock_dir=$LOCK_DIR"
    rm -f "$LOCK_DIR/pid" "$LOCK_DIR/started_at_utc" "$LOCK_DIR/run_dir"
    rmdir "$LOCK_DIR" 2>/dev/null || {
        echo "ERROR: stale lock directory is not removable: $LOCK_DIR" >&2
        exit 4
    }

    if ! mkdir "$LOCK_DIR" 2>/dev/null; then
        echo "ERROR: could not acquire readiness watch lock: $LOCK_DIR" >&2
        exit 4
    fi
    LOCK_HELD=yes
    trap release_lock EXIT INT TERM
    echo "$$" > "$LOCK_DIR/pid"
    date -u +%Y%m%dT%H%M%SZ > "$LOCK_DIR/started_at_utc"
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --interval)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --interval requires a value." >&2
                usage
                exit 2
            }
            INTERVAL_S="$2"
            shift 2
            ;;
        --iterations)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --iterations requires a value." >&2
                usage
                exit 2
            }
            ITERATIONS="$2"
            shift 2
            ;;
        --output-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --output-root requires a value." >&2
                usage
                exit 2
            }
            OUTPUT_ROOT="$2"
            shift 2
            ;;
        --runner)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --runner requires a value." >&2
                usage
                exit 2
            }
            RUNNER="$2"
            shift 2
            ;;
        --label-prefix)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --label-prefix requires a value." >&2
                usage
                exit 2
            }
            LABEL_PREFIX="$2"
            shift 2
            ;;
        --lock-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --lock-dir requires a value." >&2
                usage
                exit 2
            }
            LOCK_DIR="$2"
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

if ! positive_integer "$INTERVAL_S"; then
    echo "ERROR: --interval must be a positive integer." >&2
    exit 2
fi
if ! positive_integer "$ITERATIONS"; then
    echo "ERROR: --iterations must be a positive integer." >&2
    exit 2
fi
if [ ! -x "$RUNNER" ]; then
    echo "ERROR: runner is not executable: $RUNNER" >&2
    exit 2
fi

mkdir -p "$OUTPUT_ROOT"
if [ -z "$LOCK_DIR" ]; then
    LOCK_DIR="$OUTPUT_ROOT/.active-watch.lock"
fi
acquire_lock

timestamp_utc="$(date -u +%Y%m%dT%H%M%SZ)"
run_dir="$OUTPUT_ROOT/$timestamp_utc"
mkdir -p "$run_dir"
summary_file="$run_dir/summary.txt"
poll_log="$run_dir/poll.log"
echo "$run_dir" > "$LOCK_DIR/run_dir"

{
    echo "timestamp_utc=$timestamp_utc"
    echo "run_dir=$run_dir"
    echo "lock_dir=$LOCK_DIR"
    echo "runner=$RUNNER"
    echo "interval_s=$INTERVAL_S"
    echo "iterations=$ITERATIONS"
    echo "label_prefix=$LABEL_PREFIX"
    echo "watch_status=started"
    echo "safe_mode=check_ready_only"
    echo "execute_used=no"
    echo "topology_confirm_used=no"
} > "$summary_file"

echo "n_silver_known_host_readiness_watch=begin"
echo "run_dir=$run_dir"
echo "lock_dir=$LOCK_DIR"
echo "summary_file=$summary_file"
echo "poll_log=$poll_log"
echo "runner=$RUNNER"
echo "interval_s=$INTERVAL_S"
echo "iterations=$ITERATIONS"
echo "safe_mode=check_ready_only"

poll=1
while [ "$poll" -le "$ITERATIONS" ]; do
    poll_timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
    poll_label="${LABEL_PREFIX}-${timestamp_utc}-poll-${poll}"
    stdout_file="$run_dir/check-ready-${poll}.stdout.txt"
    stderr_file="$run_dir/check-ready-${poll}.stderr.txt"

    set +e
    "$RUNNER" --check-ready --label "$poll_label" > "$stdout_file" 2> "$stderr_file"
    rc=$?
    set -e

    ready="$(summary_value n_silver_known_host_keypress_baseline_ready "$stdout_file")"
    ready_scope="$(summary_value n_silver_known_host_keypress_baseline_ready_scope "$stdout_file")"
    mac_console_locked="$(summary_value mac_console_locked "$stdout_file")"
    mac_session_screen_locked="$(summary_value mac_session_screen_locked "$stdout_file")"
    mac_frontmost_app="$(summary_value mac_frontmost_app "$stdout_file")"
    lock_conflict="$(summary_value mac_lock_signal_conflict "$stdout_file")"

    ready="${ready:-missing}"
    ready_scope="${ready_scope:-missing}"
    mac_console_locked="${mac_console_locked:-missing}"
    mac_session_screen_locked="${mac_session_screen_locked:-missing}"
    mac_frontmost_app="${mac_frontmost_app:-missing}"
    lock_conflict="${lock_conflict:-missing}"

    if [ "$rc" -eq 0 ] && [ "$ready" = yes ]; then
        status=READY_FOR_OPERATOR_CONFIRMED_EXECUTE
        next_action=operator_confirm_topology_then_execute_known_host_baseline
        next_command="./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --confirm-topology n-silver-known-host-topology-ready --label n-silver-dell-known-host-keypress-baseline"
    elif [ "$mac_console_locked" = Yes ] || [ "$mac_session_screen_locked" = Yes ]; then
        status=BLOCKED_MAC_LOCKED
        next_action=unlock_and_focus_mac_then_continue_readiness_watch_or_recheck
        next_command="./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready"
    else
        status=BLOCKED_INSPECT_READY_LOGS
        next_action=inspect_readiness_watch_logs
        next_command="$run_dir"
    fi

    {
        echo "poll_index=$poll"
        echo "poll_timestamp_utc=$poll_timestamp"
        echo "poll_rc=$rc"
        echo "poll_status=$status"
        echo "ready=$ready"
        echo "ready_scope=$ready_scope"
        echo "mac_console_locked=$mac_console_locked"
        echo "mac_session_screen_locked=$mac_session_screen_locked"
        echo "mac_frontmost_app=$mac_frontmost_app"
        echo "mac_lock_signal_conflict=$lock_conflict"
        echo "stdout_file=$stdout_file"
        echo "stderr_file=$stderr_file"
        echo "next_action=$next_action"
        echo "next_command=$next_command"
        echo
    } | tee -a "$poll_log"

    {
        echo "timestamp_utc=$timestamp_utc"
        echo "run_dir=$run_dir"
        echo "lock_dir=$LOCK_DIR"
        echo "runner=$RUNNER"
        echo "interval_s=$INTERVAL_S"
        echo "iterations=$ITERATIONS"
        echo "label_prefix=$LABEL_PREFIX"
        echo "latest_poll_index=$poll"
        echo "latest_poll_timestamp_utc=$poll_timestamp"
        echo "latest_poll_rc=$rc"
        echo "watch_status=$status"
        echo "ready=$ready"
        echo "ready_scope=$ready_scope"
        echo "mac_console_locked=$mac_console_locked"
        echo "mac_session_screen_locked=$mac_session_screen_locked"
        echo "mac_frontmost_app=$mac_frontmost_app"
        echo "mac_lock_signal_conflict=$lock_conflict"
        echo "latest_stdout_file=$stdout_file"
        echo "latest_stderr_file=$stderr_file"
        echo "poll_log=$poll_log"
        echo "safe_mode=check_ready_only"
        echo "execute_used=no"
        echo "topology_confirm_used=no"
        echo "next_action=$next_action"
        echo "next_command=$next_command"
    } > "$summary_file"

    if [ "$status" = READY_FOR_OPERATOR_CONFIRMED_EXECUTE ]; then
        echo "n_silver_known_host_readiness_watch=ready"
        echo "summary_file=$summary_file"
        exit 0
    fi

    if [ "$poll" -lt "$ITERATIONS" ]; then
        sleep "$INTERVAL_S"
    fi
    poll=$((poll + 1))
done

echo "n_silver_known_host_readiness_watch=not_ready"
echo "summary_file=$summary_file"
exit 3
