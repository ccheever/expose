#!/bin/bash
# Expose OS - summarize the latest P-GREEN Cynthion operator handoff.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - generated handoffs are read-only status, not D6 proof.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/summarize-p-green-cynthion-handoff-status.sh [options]

Prints the latest generated P-GREEN Cynthion handoff summary for Diagnostic A
or B. This script is read-only: it does not run adb, fastboot, Cynthion
captures, Packetry, reboots, flashes, bitstream switches, or the readiness
checker.

Options:
  --diagnostic A|B     Diagnostic to summarize. Default: A.
  --handoff-root DIR   Handoff root directory.
  -h, --help           Show this help.
EOF
}

EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
HANDOFF_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs"
DIAGNOSTIC=A

while [ "$#" -gt 0 ]; do
    case "$1" in
        --diagnostic)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --diagnostic requires A or B." >&2
                usage
                exit 2
            }
            DIAGNOSTIC="$2"
            shift 2
            ;;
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

case "$DIAGNOSTIC" in
    A|a)
        DIAGNOSTIC=A
        ;;
    B|b)
        DIAGNOSTIC=B
        ;;
    *)
        echo "ERROR: --diagnostic must be A or B." >&2
        usage
        exit 2
        ;;
esac

print_missing() {
    local status="$1"
    local next_action="$2"

    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "diagnostic=$DIAGNOSTIC"
    echo "handoff_status=$status"
    echo "next_action=$next_action"
}

if [ ! -d "$HANDOFF_ROOT" ]; then
    print_missing missing generate_operator_handoff
    exit 1
fi

latest_dir="$(find "$HANDOFF_ROOT" -mindepth 1 -maxdepth 1 -type d -name "*-diagnostic-$DIAGNOSTIC" 2>/dev/null | sort | tail -n 1)"
if [ -z "$latest_dir" ]; then
    print_missing missing generate_operator_handoff
    exit 1
fi

summary_file="$latest_dir/summary.txt"
handoff_file="$latest_dir/operator-handoff.md"
if [ ! -f "$summary_file" ]; then
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "diagnostic=$DIAGNOSTIC"
    echo "latest_dir=$latest_dir"
    echo "summary_file=$summary_file"
    echo "handoff_status=missing_summary"
    echo "next_action=inspect_handoff_directory"
    exit 1
fi

value_from_summary() {
    local key="$1"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$summary_file" 2>/dev/null || true
}

summary_timestamp_utc="$(value_from_summary timestamp_utc)"
checker_rc="$(value_from_summary checker_rc)"
lane_status="$(value_from_summary lane_status)"
preflight_ready="$(value_from_summary preflight_ready)"
preflight_missing="$(value_from_summary preflight_missing)"
preflight_scope="$(value_from_summary preflight_scope)"
physical_topology_confirmed="$(value_from_summary physical_topology_confirmed)"
confirm_required="$(value_from_summary confirm_required)"
execute_confirm_required="$(value_from_summary execute_confirm_required)"
move_from="$(value_from_summary move_from)"
move_to="$(value_from_summary move_to)"
move_when="$(value_from_summary move_when)"
restore_when="$(value_from_summary restore_when)"
restore_to="$(value_from_summary restore_to)"
command="$(value_from_summary command)"
success_signal="$(value_from_summary success_signal)"
invalid_signal="$(value_from_summary invalid_signal)"
zero_packet_signal="$(value_from_summary zero_packet_signal)"
latest_d6_audit_result="$(value_from_summary latest_d6_audit_result)"
latest_d6_gap_count="$(value_from_summary latest_d6_gap_count)"

summary_timestamp_utc="${summary_timestamp_utc:-missing}"
checker_rc="${checker_rc:-missing}"
lane_status="${lane_status:-missing}"
preflight_ready="${preflight_ready:-missing}"
preflight_missing="${preflight_missing:-missing}"
preflight_scope="${preflight_scope:-missing}"
physical_topology_confirmed="${physical_topology_confirmed:-missing}"
confirm_required="${confirm_required:-missing}"
execute_confirm_required="${execute_confirm_required:-missing}"
move_from="${move_from:-missing}"
move_to="${move_to:-missing}"
move_when="${move_when:-missing}"
restore_when="${restore_when:-missing}"
restore_to="${restore_to:-missing}"
command="${command:-missing}"
success_signal="${success_signal:-missing}"
invalid_signal="${invalid_signal:-missing}"
zero_packet_signal="${zero_packet_signal:-not_applicable}"
latest_d6_audit_result="${latest_d6_audit_result:-missing}"
latest_d6_gap_count="${latest_d6_gap_count:-missing}"

if [ "$preflight_ready" != yes ]; then
    next_action="fix_missing_preflight_items_before_cable_move"
    next_command="./scripts/check-p-green-cynthion-readiness.sh"
    exit_status=3
elif [ "$physical_topology_confirmed" = yes ]; then
    next_action="execute_guarded_diagnostic_${DIAGNOSTIC}"
    next_command="$command"
    exit_status=0
else
    next_action="operator_confirm_diagnostic_${DIAGNOSTIC}_topology_then_execute_wrapper"
    next_command="$command"
    exit_status=3
fi

{
    echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
    echo "handoff_root=$HANDOFF_ROOT"
    echo "diagnostic=$DIAGNOSTIC"
    echo "latest_dir=$latest_dir"
    echo "summary_file=$summary_file"
    echo "handoff_file=$handoff_file"
    echo "handoff_status=present"
    echo "status_source=latest_generated_handoff_summary"
    echo "status_source_timestamp_utc=$summary_timestamp_utc"
    echo "status_live_probe=no"
    echo "checker_rc=$checker_rc"
    echo "lane_status=$lane_status"
    echo "preflight_ready=$preflight_ready"
    echo "preflight_missing=$preflight_missing"
    echo "preflight_scope=$preflight_scope"
    echo "physical_topology_confirmed=$physical_topology_confirmed"
    echo "confirm_required=$confirm_required"
    echo "execute_confirm_required=$execute_confirm_required"
    echo "move_from=$move_from"
    echo "move_to=$move_to"
    echo "move_when=$move_when"
    echo "restore_when=$restore_when"
    echo "restore_to=$restore_to"
    echo "command=$command"
    echo "success_signal=$success_signal"
    echo "invalid_signal=$invalid_signal"
    echo "zero_packet_signal=$zero_packet_signal"
    echo "latest_d6_audit_result=$latest_d6_audit_result"
    echo "latest_d6_gap_count=$latest_d6_gap_count"
    echo "next_action=$next_action"
    echo "next_command=$next_command"
}

exit "$exit_status"
