#!/bin/bash
# Expose OS - summarize the latest N-SILVER known-host readiness watch.
# @ref LLP 0129#headless-analyzer-helper - readiness-watch summaries are read-only handoff state, not D6 proof.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: ./scripts/summarize-n-silver-known-host-readiness-watch.sh [options]

Prints the latest generated N-SILVER known-host readiness-watch summary. This
script is read-only: it does not run adb, fastboot, Cynthion captures, Packetry,
reboots, flashes, bitstream switches, or the readiness wrapper.

Options:
  --watch-root DIR       Readiness watch root directory.
  -h, --help             Show this help.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
WATCH_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-known-host-readiness-watch"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --watch-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --watch-root requires a value." >&2
                usage
                exit 2
            }
            WATCH_ROOT="$2"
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

if [ ! -d "$WATCH_ROOT" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "watch_root=$WATCH_ROOT"
    echo "readiness_watch_status=missing"
    echo "next_action=run_readiness_watch"
    exit 1
fi

latest_dir="$(find "$WATCH_ROOT" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort | tail -n 1)"
if [ -z "$latest_dir" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "watch_root=$WATCH_ROOT"
    echo "readiness_watch_status=missing"
    echo "next_action=run_readiness_watch"
    exit 1
fi

summary_file="$latest_dir/summary.txt"
if [ ! -f "$summary_file" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "watch_root=$WATCH_ROOT"
    echo "latest_dir=$latest_dir"
    echo "summary_file=$summary_file"
    echo "readiness_watch_status=missing_summary"
    echo "next_action=inspect_readiness_watch_directory"
    exit 1
fi

value_from_summary() {
    local key="$1"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$summary_file" 2>/dev/null || true
}

summary_timestamp_utc="$(value_from_summary timestamp_utc)"
run_dir="$(value_from_summary run_dir)"
runner="$(value_from_summary runner)"
interval_s="$(value_from_summary interval_s)"
iterations="$(value_from_summary iterations)"
latest_poll_index="$(value_from_summary latest_poll_index)"
latest_poll_timestamp_utc="$(value_from_summary latest_poll_timestamp_utc)"
latest_poll_rc="$(value_from_summary latest_poll_rc)"
watch_status="$(value_from_summary watch_status)"
ready="$(value_from_summary ready)"
ready_scope="$(value_from_summary ready_scope)"
mac_console_locked="$(value_from_summary mac_console_locked)"
mac_session_screen_locked="$(value_from_summary mac_session_screen_locked)"
mac_frontmost_app="$(value_from_summary mac_frontmost_app)"
mac_lock_signal_conflict="$(value_from_summary mac_lock_signal_conflict)"
latest_stdout_file="$(value_from_summary latest_stdout_file)"
latest_stderr_file="$(value_from_summary latest_stderr_file)"
poll_log="$(value_from_summary poll_log)"
safe_mode="$(value_from_summary safe_mode)"
execute_used="$(value_from_summary execute_used)"
topology_confirm_used="$(value_from_summary topology_confirm_used)"
next_action="$(value_from_summary next_action)"
next_command="$(value_from_summary next_command)"

summary_timestamp_utc="${summary_timestamp_utc:-missing}"
run_dir="${run_dir:-missing}"
runner="${runner:-missing}"
interval_s="${interval_s:-missing}"
iterations="${iterations:-missing}"
latest_poll_index="${latest_poll_index:-missing}"
latest_poll_timestamp_utc="${latest_poll_timestamp_utc:-missing}"
latest_poll_rc="${latest_poll_rc:-missing}"
watch_status="${watch_status:-missing}"
ready="${ready:-missing}"
ready_scope="${ready_scope:-missing}"
mac_console_locked="${mac_console_locked:-missing}"
mac_session_screen_locked="${mac_session_screen_locked:-missing}"
mac_frontmost_app="${mac_frontmost_app:-missing}"
mac_lock_signal_conflict="${mac_lock_signal_conflict:-missing}"
latest_stdout_file="${latest_stdout_file:-missing}"
latest_stderr_file="${latest_stderr_file:-missing}"
poll_log="${poll_log:-missing}"
safe_mode="${safe_mode:-missing}"
execute_used="${execute_used:-missing}"
topology_confirm_used="${topology_confirm_used:-missing}"
next_action="${next_action:-missing}"
next_command="${next_command:-missing}"

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "watch_root=$WATCH_ROOT"
    echo "latest_dir=$latest_dir"
    echo "summary_file=$summary_file"
    echo "readiness_watch_status=present"
    echo "status_source=latest_readiness_watch_summary"
    echo "status_source_timestamp_utc=$summary_timestamp_utc"
    echo "status_live_probe=no"
    echo "run_dir=$run_dir"
    echo "runner=$runner"
    echo "interval_s=$interval_s"
    echo "iterations=$iterations"
    echo "latest_poll_index=$latest_poll_index"
    echo "latest_poll_timestamp_utc=$latest_poll_timestamp_utc"
    echo "latest_poll_rc=$latest_poll_rc"
    echo "watch_status=$watch_status"
    echo "ready=$ready"
    echo "ready_scope=$ready_scope"
    echo "mac_console_locked=$mac_console_locked"
    echo "mac_session_screen_locked=$mac_session_screen_locked"
    echo "mac_frontmost_app=$mac_frontmost_app"
    echo "mac_lock_signal_conflict=$mac_lock_signal_conflict"
    echo "latest_stdout_file=$latest_stdout_file"
    echo "latest_stderr_file=$latest_stderr_file"
    echo "poll_log=$poll_log"
    echo "safe_mode=$safe_mode"
    echo "execute_used=$execute_used"
    echo "topology_confirm_used=$topology_confirm_used"
    echo "next_action=$next_action"
    echo "next_command=$next_command"
}

if [ "$watch_status" = READY_FOR_OPERATOR_CONFIRMED_EXECUTE ] && [ "$ready" = yes ]; then
    exit 0
fi
exit 3
