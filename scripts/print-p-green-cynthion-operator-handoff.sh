#!/bin/bash
# Expose OS - print a read-only P-GREEN Cynthion operator handoff.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - handoffs must distinguish device-mode diagnostics from phone-host keyboard proof.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/print-p-green-cynthion-operator-handoff.sh [options]

Runs the read-only P-GREEN Cynthion readiness checker and prints a concise
operator handoff for the selected next diagnostic. This script does not start a
capture, move Cynthion bitstreams, run adb shell, reboot, flash, or fastboot
boot. It only writes status and handoff text artifacts.

Options:
  --diagnostic A|B     Diagnostic to print. A = N-SILVER-style device-mode ADB
                       through Cynthion. B = D6-relevant stock Android phone-host
                       keyboard attach. Default: A.
  --output-dir DIR     Directory for status and handoff artifacts.
  -h, --help           Show this help.

Environment:
  EXPOSE_BUILD_ROOT    Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DIAGNOSTIC=A
OUTPUT_DIR=""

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
        --output-dir)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --output-dir requires a path." >&2
                usage
                exit 2
            }
            OUTPUT_DIR="$2"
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
        diagnostic_key=diagnostic_a
        diagnostic_title="Diagnostic A: N-SILVER-style device-mode ADB through Cynthion"
        diagnostic_meaning="This is useful for proving P-GREEN Android device-mode ADB through the P-GREEN Cynthion inline path. It is not D6 keyboard proof."
        ;;
    B|b)
        DIAGNOSTIC=B
        diagnostic_key=diagnostic_b
        diagnostic_title="Diagnostic B: D6-relevant stock Android phone-host keyboard attach"
        diagnostic_meaning="This is the D6-relevant stock Android phone-host keyboard path. It can produce attach/reset/descriptor/configuration/interrupt-polling evidence, but it is not a custom Expose D6 boot by itself."
        ;;
    *)
        echo "ERROR: --diagnostic must be A or B." >&2
        usage
        exit 2
        ;;
esac

if [ -z "$OUTPUT_DIR" ]; then
    OUTPUT_DIR="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-cynthion-handoffs/$STAMP-diagnostic-$DIAGNOSTIC"
fi

mkdir -p "$OUTPUT_DIR"
STATUS_FILE="$OUTPUT_DIR/readiness-status.txt"
CHECKER_STDOUT="$OUTPUT_DIR/readiness-stdout.txt"
CHECKER_STDERR="$OUTPUT_DIR/readiness-stderr.txt"
HANDOFF_FILE="$OUTPUT_DIR/operator-handoff.md"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

value_from_status() {
    local key="$1"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$STATUS_FILE" 2>/dev/null || true
}

set +e
"$REPO_ROOT/scripts/check-p-green-cynthion-readiness.sh" \
    --status-file "$STATUS_FILE" > "$CHECKER_STDOUT" 2> "$CHECKER_STDERR"
checker_rc=$?
set -e

lane_status="$(value_from_status "${diagnostic_key}_lane_status")"
next_action="$(value_from_status "${diagnostic_key}_next_action")"
fallback_lane_status="$(value_from_status lane_status)"
fallback_next_action="$(value_from_status next_action)"
move_from="$(value_from_status "${diagnostic_key}_operator_move_from")"
move_to="$(value_from_status "${diagnostic_key}_operator_move_to")"
move_when="$(value_from_status "${diagnostic_key}_operator_move_when")"
restore_to="$(value_from_status "${diagnostic_key}_operator_restore_to")"
restore_when="$(value_from_status "${diagnostic_key}_operator_restore_when")"
confirm_required="$(value_from_status "${diagnostic_key}_operator_confirm_required")"
execute_confirm_required="$(value_from_status "${diagnostic_key}_execute_confirm_required")"
command="$(value_from_status "${diagnostic_key}_command")"
success_signal="$(value_from_status "${diagnostic_key}_success_signal")"
invalid_signal="$(value_from_status "${diagnostic_key}_invalid_signal")"
zero_packet_signal="$(value_from_status "${diagnostic_key}_zero_packet_signal")"
preflight_ready="$(value_from_status "${diagnostic_key}_preflight_ready")"
preflight_missing="$(value_from_status "${diagnostic_key}_preflight_missing")"
preflight_scope="$(value_from_status "${diagnostic_key}_preflight_scope")"
physical_topology_confirmed="$(value_from_status "${diagnostic_key}_physical_topology_confirmed")"
adb_state="$(value_from_status p_green_adb_state)"
adb_usb_path="$(value_from_status p_green_adb_usb_path)"
cynthion_present="$(value_from_status p_green_cynthion_present)"
local_lock_present="$(value_from_status local_cynthion_lock_present)"
latest_d6_audit_result="$(value_from_status latest_d6_audit_result)"
latest_d6_gap_count="$(value_from_status latest_d6_gap_count)"

move_from="${move_from:-missing}"
move_to="${move_to:-missing}"
move_when="${move_when:-missing}"
restore_to="${restore_to:-missing}"
restore_when="${restore_when:-missing}"
confirm_required="${confirm_required:-missing}"
execute_confirm_required="${execute_confirm_required:-missing}"
command="${command:-missing}"
success_signal="${success_signal:-missing}"
invalid_signal="${invalid_signal:-missing}"
zero_packet_signal="${zero_packet_signal:-not_applicable}"
preflight_ready="${preflight_ready:-missing}"
preflight_missing="${preflight_missing:-missing}"
preflight_scope="${preflight_scope:-missing}"
physical_topology_confirmed="${physical_topology_confirmed:-missing}"
lane_status="${lane_status:-${fallback_lane_status:-missing}}"
next_action="${next_action:-${fallback_next_action:-missing}}"
adb_state="${adb_state:-missing}"
adb_usb_path="${adb_usb_path:-missing}"
cynthion_present="${cynthion_present:-missing}"
local_lock_present="${local_lock_present:-missing}"
latest_d6_audit_result="${latest_d6_audit_result:-missing}"
latest_d6_gap_count="${latest_d6_gap_count:-missing}"

{
    echo "# P-GREEN Cynthion Operator Handoff"
    echo
    echo "Generated: $STAMP"
    echo
    echo "## Selected Step"
    echo
    echo "$diagnostic_title"
    echo
    echo "$diagnostic_meaning"
    echo
    echo "## Live Readiness"
    echo
    echo "- checker_rc: \`$checker_rc\`"
    echo "- lane_status: \`$lane_status\`"
    echo "- next_action: \`$next_action\`"
    echo "- software_preflight_ready: \`$preflight_ready\`"
    echo "- software_preflight_missing: \`$preflight_missing\`"
    echo "- preflight_scope: \`$preflight_scope\`"
    echo "- physical_topology_confirmed: \`$physical_topology_confirmed\`"
    echo "- p_green_adb_state: \`$adb_state\`"
    echo "- p_green_adb_usb_path: \`$adb_usb_path\`"
    echo "- p_green_cynthion_present: \`$cynthion_present\`"
    echo "- local_cynthion_lock_present: \`$local_lock_present\`"
    echo "- execute_confirm_required: \`$execute_confirm_required\`"
    echo "- latest_d6_audit_result: \`$latest_d6_audit_result\`"
    echo "- latest_d6_gap_count: \`$latest_d6_gap_count\`"
    echo
    echo "## Before Starting"
    echo
    echo "Confirm this topology:"
    echo
    echo "\`\`\`text"
    printf '%s\n' "$confirm_required" | tr ',' '\n'
    echo "\`\`\`"
    echo
    echo "## Cable Move"
    echo
    echo "Move when:"
    echo
    echo "\`\`\`text"
    echo "$move_when"
    echo "\`\`\`"
    echo
    echo "Move from:"
    echo
    echo "\`\`\`text"
    echo "$move_from"
    echo "\`\`\`"
    echo
    echo "Move to:"
    echo
    echo "\`\`\`text"
    echo "$move_to"
    echo "\`\`\`"
    echo
    echo "Restore when:"
    echo
    echo "\`\`\`text"
    echo "$restore_when"
    echo "\`\`\`"
    echo
    echo "Restore to:"
    echo
    echo "\`\`\`text"
    echo "$restore_to"
    echo "\`\`\`"
    echo
    echo "## Command"
    echo
    echo "\`\`\`sh"
    echo "$command"
    echo "\`\`\`"
    echo
    echo "## Signals"
    echo
    echo "- success: \`$success_signal\`"
    echo "- invalid: \`$invalid_signal\`"
    echo "- zero_packet: \`$zero_packet_signal\`"
    echo
    echo "## Artifacts"
    echo
    echo "- status: \`$STATUS_FILE\`"
    echo "- checker stdout: \`$CHECKER_STDOUT\`"
    echo "- checker stderr: \`$CHECKER_STDERR\`"
} > "$HANDOFF_FILE"

{
    echo "timestamp_utc=$STAMP"
    echo "diagnostic=$DIAGNOSTIC"
    echo "checker_rc=$checker_rc"
    echo "handoff_file=$HANDOFF_FILE"
    echo "status_file=$STATUS_FILE"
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
} > "$SUMMARY_FILE"

cat "$HANDOFF_FILE"

if [ "$checker_rc" -ne 0 ]; then
    exit "$checker_rc"
fi
if [ "$preflight_ready" != yes ]; then
    exit 3
fi
