#!/bin/bash
# Expose OS - summarize the unattended N-SILVER Cynthion watch.
# @ref LLP 0126#build-machine-linux-usb-host - status summary is read-only and does not touch phone transports.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/summarize-n-silver-watch-status.sh [options]

Prints the current N-SILVER passive-trigger watcher state from the build-machine
status root. This script is read-only: it does not run adb, fastboot, Cynthion
captures, Packetry, reboots, flashes, or bitstream switches.

Options:
  --status-root DIR       Watch output directory.
  --trigger-root DIR      Passive inventory trigger output directory.
  -h, --help              Show this help.

Exit status:
  0  Summary printed.
  2  Bad command-line usage.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-passive-trigger-watch"
TRIGGER_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger"

while [ "$#" -gt 0 ]; do
    case "$1" in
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

progress_file="$STATUS_ROOT/latest-progress.txt"
summary_file="$STATUS_ROOT/latest/summary.txt"
continuation_file="$STATUS_ROOT/latest-continuation.txt"
pid_file="$STATUS_ROOT/watcher.pid"

value_from_file() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

progress_value() {
    value_from_file "$1" "$progress_file"
}

summary_value() {
    value_from_file "$1" "$summary_file"
}

continuation_value() {
    value_from_file "$1" "$continuation_file"
}

watcher_count="$(pgrep -fc "[w]atch-n-silver-cynthion-status.sh.*$STATUS_ROOT" 2>/dev/null || true)"
continuation_count="$(pgrep -fc "[c]ontinue-n-silver-passive-trigger-watch.sh.*$STATUS_ROOT" 2>/dev/null || true)"
trigger_file_count="$(find "$TRIGGER_ROOT" -maxdepth 2 -type f 2>/dev/null | wc -l | tr -d '[:space:]')"
trigger_dir_count="$(find "$TRIGGER_ROOT" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | wc -l | tr -d '[:space:]')"
handler_summary_count="$(find "$TRIGGER_ROOT" -maxdepth 2 -type f -name handler-summary.txt 2>/dev/null | wc -l | tr -d '[:space:]')"
passive_inventory_dir_count="$(find "$TRIGGER_ROOT" -mindepth 2 -maxdepth 2 -type d -name passive-inventory 2>/dev/null | wc -l | tr -d '[:space:]')"
last_handler_summary="$(find "$TRIGGER_ROOT" -maxdepth 2 -type f -name handler-summary.txt 2>/dev/null | sort | tail -n 1)"
pid_file_value="$(cat "$pid_file" 2>/dev/null | tr -d '[:space:]' || true)"

handler_value() {
    if [ -n "$last_handler_summary" ]; then
        value_from_file "$1" "$last_handler_summary"
    fi
}

lane_status="$(progress_value lane_status)"
silver_adb_state="$(progress_value silver_adb_state)"
silver_fastboot_present="$(progress_value silver_fastboot_present)"
lowlevel_usb_relevant_present="$(progress_value lowlevel_usb_relevant_present)"
cynthion_present="$(progress_value cynthion_present)"
cynthion_dry_run_guarded="$(progress_value cynthion_dry_run_guarded)"
d6_audit_result="$(progress_value d6_audit_result)"
next_action="$(progress_value next_action)"
iteration="$(progress_value iteration)"
max_iterations="$(summary_value max_iterations)"
remaining_iterations=missing
if [ -n "$iteration" ] && [ -n "$max_iterations" ]; then
    case "$iteration:$max_iterations" in
        *[!0-9:]*|:*|*:)
            ;;
        *)
            remaining_iterations=$((max_iterations - iteration))
            if [ "$remaining_iterations" -lt 0 ]; then
                remaining_iterations=0
            fi
            ;;
    esac
fi

if [ "${watcher_count:-0}" -gt 0 ]; then
    watch_coverage=active
elif [ "$(summary_value final_result)" = BASELINE_TIMEOUT ] && [ "${continuation_count:-0}" -gt 0 ]; then
    watch_coverage=awaiting_continuation
else
    watch_coverage=stopped
fi

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "status_root=$STATUS_ROOT"
    echo "trigger_root=$TRIGGER_ROOT"
    echo "progress_file=$progress_file"
    echo "summary_file=$summary_file"
    echo "continuation_file=$continuation_file"
    echo "watcher_pid=${pid_file_value:-missing}"
    echo "watcher_count=${watcher_count:-0}"
    echo "continuation_count=${continuation_count:-0}"
    echo "trigger_file_count=$trigger_file_count"
    echo "trigger_dir_count=$trigger_dir_count"
    echo "handler_summary_count=$handler_summary_count"
    echo "passive_inventory_dir_count=$passive_inventory_dir_count"
    echo "last_handler_summary=${last_handler_summary:-missing}"
    echo "last_handler_result=$(handler_value result)"
    echo "last_handler_exit_status=$(handler_value exit_status)"
    echo "watch_coverage=$watch_coverage"
    echo "watcher_started_utc=$(progress_value watcher_started_utc)"
    echo "progress_timestamp_utc=$(progress_value timestamp_utc)"
    echo "iteration=${iteration:-missing}"
    echo "max_iterations=${max_iterations:-missing}"
    echo "remaining_iterations=$remaining_iterations"
    echo "final_result=$(summary_value final_result)"
    echo "summary_exit_status=$(summary_value exit_status)"
    echo "final_status_change_command_rc=$(summary_value final_status_change_command_rc)"
    echo "lane_status=${lane_status:-missing}"
    echo "silver_adb_state=${silver_adb_state:-missing}"
    echo "silver_fastboot_present=${silver_fastboot_present:-missing}"
    echo "lowlevel_usb_relevant_present=${lowlevel_usb_relevant_present:-missing}"
    echo "cynthion_present=${cynthion_present:-missing}"
    echo "cynthion_dry_run_guarded=${cynthion_dry_run_guarded:-missing}"
    echo "d6_audit_result=${d6_audit_result:-missing}"
    echo "next_action=${next_action:-missing}"
    echo "continuation_after_pid=$(continuation_value after_pid)"
    echo "continuation_new_watcher_pid=$(continuation_value new_watcher_pid)"
    echo "continuation_result=$(continuation_value result)"
}

if [ "$lane_status" = "TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED" ] ||
    [ "$lane_status" = "TRANSPORT_FASTBOOT_VISIBLE_PASSIVE_INVENTORY_REQUIRED" ]; then
    echo "operator_message=inspect passive inventory trigger output before any display or rootfs work"
elif [ "$lowlevel_usb_relevant_present" = yes ]; then
    echo "operator_message=inspect low-level USB identity before phone commands"
else
    echo "operator_message=cable-check or recover Silver until serial 00339362A000940 or a relevant recovery identity appears"
fi
