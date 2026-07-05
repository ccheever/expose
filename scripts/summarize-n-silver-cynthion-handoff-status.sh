#!/bin/bash
# Expose OS - summarize the latest N-SILVER Cynthion operator handoff.
# @ref LLP 0129#headless-analyzer-helper - Cynthion handoff status is read-only and must not be treated as D6 proof.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/summarize-n-silver-cynthion-handoff-status.sh [options]

Prints the latest generated N-SILVER Cynthion known-host handoff summary. This
script is read-only: it does not run adb, fastboot, Cynthion captures, Packetry,
reboots, flashes, or bitstream switches.

Options:
  --handoff-root DIR     Handoff root directory.
  -h, --help             Show this help.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
HANDOFF_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-handoffs"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --handoff-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --handoff-root requires a value." >&2
                usage
                exit 2
            }
            HANDOFF_ROOT="$2"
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

if [ ! -d "$HANDOFF_ROOT" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "handoff_status=missing"
    echo "next_action=generate_operator_handoff"
    exit 1
fi

latest_dir="$(find "$HANDOFF_ROOT" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort | tail -n 1)"
if [ -z "$latest_dir" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "handoff_status=missing"
    echo "next_action=generate_operator_handoff"
    exit 1
fi

summary_file="$latest_dir/summary.txt"
handoff_file="$latest_dir/operator-handoff.md"

value_from_summary() {
    local key="$1"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$summary_file" 2>/dev/null || true
}

software_preflight_ready="$(value_from_summary software_preflight_ready)"
summary_timestamp_utc="$(value_from_summary timestamp_utc)"
check_ready_rc="$(value_from_summary check_ready_rc)"
mac_console_locked="$(value_from_summary mac_console_locked)"
mac_session_screen_locked="$(value_from_summary mac_session_screen_locked)"
mac_lock_signal_conflict="$(value_from_summary mac_lock_signal_conflict)"
mac_frontmost_app="$(value_from_summary mac_frontmost_app)"
execute_confirm_required="$(value_from_summary execute_confirm_required)"
execute_confirmed="$(value_from_summary execute_confirmed)"
capture_phone="$(value_from_summary capture_phone)"
capture_control="$(value_from_summary capture_control)"
capture_target_c="$(value_from_summary capture_target_c)"
capture_target_a="$(value_from_summary capture_target_a)"
restore_phone="$(value_from_summary restore_phone)"
restore_control="$(value_from_summary restore_control)"
restore_target_c="$(value_from_summary restore_target_c)"
restore_adb="$(value_from_summary restore_adb)"
d6_result="$(value_from_summary latest_d6_audit_result)"
d6_pass_count="$(value_from_summary latest_d6_pass_count)"
d6_gap_count="$(value_from_summary latest_d6_gap_count)"

software_preflight_ready="${software_preflight_ready:-missing}"
summary_timestamp_utc="${summary_timestamp_utc:-missing}"
check_ready_rc="${check_ready_rc:-missing}"
mac_console_locked="${mac_console_locked:-missing}"
mac_session_screen_locked="${mac_session_screen_locked:-missing}"
mac_lock_signal_conflict="${mac_lock_signal_conflict:-missing}"
mac_frontmost_app="${mac_frontmost_app:-missing}"
execute_confirm_required="${execute_confirm_required:-missing}"
execute_confirmed="${execute_confirmed:-missing}"
capture_phone="${capture_phone:-missing}"
capture_control="${capture_control:-missing}"
capture_target_c="${capture_target_c:-missing}"
capture_target_a="${capture_target_a:-missing}"
restore_phone="${restore_phone:-missing}"
restore_control="${restore_control:-missing}"
restore_target_c="${restore_target_c:-missing}"
restore_adb="${restore_adb:-missing}"
d6_result="${d6_result:-missing}"
d6_pass_count="${d6_pass_count:-missing}"
d6_gap_count="${d6_gap_count:-missing}"

if [ "$software_preflight_ready" = yes ]; then
    next_action="operator_set_known_host_topology_and_execute_baseline"
    next_command="./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --confirm-topology $execute_confirm_required --label n-silver-dell-known-host-keypress-baseline"
elif [ "$mac_console_locked" = Yes ] || [ "$mac_session_screen_locked" = Yes ]; then
    next_action="unlock_and_focus_mac_then_recheck_known_host_readiness"
    next_command="./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready"
else
    next_action="inspect_handoff_check_ready_logs"
    next_command="$handoff_file"
fi

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "latest_dir=$latest_dir"
    echo "summary_file=$summary_file"
    echo "handoff_file=$handoff_file"
    echo "handoff_status=present"
    echo "status_source=latest_generated_handoff_summary"
    echo "status_source_timestamp_utc=$summary_timestamp_utc"
    echo "status_live_probe=no"
    echo "check_ready_rc=$check_ready_rc"
    echo "software_preflight_ready=$software_preflight_ready"
    echo "mac_console_locked=$mac_console_locked"
    echo "mac_session_screen_locked=$mac_session_screen_locked"
    echo "mac_lock_signal_conflict=$mac_lock_signal_conflict"
    echo "mac_frontmost_app=$mac_frontmost_app"
    echo "execute_confirm_required=$execute_confirm_required"
    echo "execute_confirmed=$execute_confirmed"
    echo "capture_phone=$capture_phone"
    echo "capture_control=$capture_control"
    echo "capture_target_c=$capture_target_c"
    echo "capture_target_a=$capture_target_a"
    echo "restore_phone=$restore_phone"
    echo "restore_control=$restore_control"
    echo "restore_target_c=$restore_target_c"
    echo "restore_adb=$restore_adb"
    echo "latest_d6_audit_result=$d6_result"
    echo "latest_d6_pass_count=$d6_pass_count"
    echo "latest_d6_gap_count=$d6_gap_count"
    echo "next_action=$next_action"
    echo "next_command=$next_command"
}

if [ "$software_preflight_ready" = yes ]; then
    exit 0
fi
exit 3
