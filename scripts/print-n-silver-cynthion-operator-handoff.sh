#!/bin/bash
# Expose OS - print a read-only N-SILVER Cynthion operator handoff.
# @ref LLP 0129#headless-analyzer-helper - same-analyzer known-host key evidence should precede HID interpretation on phone captures.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/print-n-silver-cynthion-operator-handoff.sh [options]

Runs the read-only N-SILVER known-host baseline readiness path and prints a
concise operator handoff for the next attended step. This script does not start
a capture, move Cynthion bitstreams, run adb shell, reboot, flash, or fastboot
boot. It only writes status and handoff text artifacts.

Options:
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
OUTPUT_DIR=""

while [ "$#" -gt 0 ]; do
    case "$1" in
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

if [ -z "$OUTPUT_DIR" ]; then
    OUTPUT_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-cynthion-handoffs/$STAMP-known-host-baseline"
fi

mkdir -p "$OUTPUT_DIR"
CHECK_STDOUT="$OUTPUT_DIR/check-ready-stdout.txt"
CHECK_STDERR="$OUTPUT_DIR/check-ready-stderr.txt"
ALLOW_STDOUT="$OUTPUT_DIR/check-ready-allow-locked-stdout.txt"
ALLOW_STDERR="$OUTPUT_DIR/check-ready-allow-locked-stderr.txt"
AUDIT_STDOUT="$OUTPUT_DIR/d6-audit.txt"
HANDOFF_FILE="$OUTPUT_DIR/operator-handoff.md"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

value_from_file() {
    local key="$1"
    local file="$2"
    awk -F= -v key="$key" '$1 == key { print substr($0, index($0, "=") + 1); exit }' "$file" 2>/dev/null || true
}

set +e
"$REPO_ROOT/scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh" \
    --check-ready \
    --duration 2 \
    --label n-silver-known-host-operator-handoff-check-ready \
    > "$CHECK_STDOUT" 2> "$CHECK_STDERR"
check_rc=$?
set -e

TOPOLOGY_SOURCE="$CHECK_STDOUT"
allow_rc=not_run
if ! grep -q '^n_silver_known_host_capture_topology_' "$TOPOLOGY_SOURCE"; then
    set +e
    "$REPO_ROOT/scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh" \
        --check-ready \
        --allow-locked \
        --duration 2 \
        --label n-silver-known-host-operator-handoff-topology-check \
        > "$ALLOW_STDOUT" 2> "$ALLOW_STDERR"
    allow_rc=$?
    set -e
    if grep -q '^n_silver_known_host_capture_topology_' "$ALLOW_STDOUT"; then
        TOPOLOGY_SOURCE="$ALLOW_STDOUT"
    fi
fi

set +e
"$REPO_ROOT/scripts/audit-n-silver-d6-completion.sh" \
    --manifest "$REPO_ROOT/docs/d6-fleet/templates/n-silver-d6-claimed-run.manifest.template" \
    > "$AUDIT_STDOUT" 2>&1
audit_rc=$?
set -e

ready="$(value_from_file n_silver_known_host_keypress_baseline_ready "$CHECK_STDOUT")"
ready="${ready:-no}"
ready_scope="$(value_from_file n_silver_known_host_keypress_baseline_ready_scope "$CHECK_STDOUT")"
ready_scope="${ready_scope:-not_ready}"
mac_console_locked="$(value_from_file mac_console_locked "$CHECK_STDOUT")"
mac_session_screen_locked="$(value_from_file mac_session_screen_locked "$CHECK_STDOUT")"
mac_lock_signal_conflict="$(value_from_file mac_lock_signal_conflict "$CHECK_STDOUT")"
mac_frontmost_app="$(value_from_file mac_frontmost_app "$CHECK_STDOUT")"
confirm_required="$(value_from_file n_silver_known_host_execute_confirm_required "$CHECK_STDOUT")"
confirm_state="$(value_from_file n_silver_known_host_execute_confirmed "$CHECK_STDOUT")"
capture_phone="$(value_from_file n_silver_known_host_capture_topology_phone "$TOPOLOGY_SOURCE")"
capture_control="$(value_from_file n_silver_known_host_capture_topology_control "$TOPOLOGY_SOURCE")"
capture_target_c="$(value_from_file n_silver_known_host_capture_topology_target_c "$TOPOLOGY_SOURCE")"
capture_target_a="$(value_from_file n_silver_known_host_capture_topology_target_a "$TOPOLOGY_SOURCE")"
restore_phone="$(value_from_file n_silver_known_host_restore_topology_phone "$TOPOLOGY_SOURCE")"
restore_control="$(value_from_file n_silver_known_host_restore_topology_control "$TOPOLOGY_SOURCE")"
restore_target_c="$(value_from_file n_silver_known_host_restore_topology_target_c "$TOPOLOGY_SOURCE")"
restore_adb="$(value_from_file n_silver_known_host_restore_adb_required "$TOPOLOGY_SOURCE")"
audit_result="$(awk -F= '$1 == "audit_result" { print $2; exit }' "$AUDIT_STDOUT" 2>/dev/null || true)"
pass_count="$(awk -F= '$1 == "pass_count" { print $2; exit }' "$AUDIT_STDOUT" 2>/dev/null || true)"
gap_count="$(awk -F= '$1 == "gap_count" { print $2; exit }' "$AUDIT_STDOUT" 2>/dev/null || true)"

mac_console_locked="${mac_console_locked:-unknown}"
mac_session_screen_locked="${mac_session_screen_locked:-unknown}"
mac_lock_signal_conflict="${mac_lock_signal_conflict:-unknown}"
mac_frontmost_app="${mac_frontmost_app:-unknown}"
confirm_required="${confirm_required:-n-silver-known-host-topology-ready}"
confirm_state="${confirm_state:-no}"
capture_phone="${capture_phone:-direct_build_machine_adb}"
capture_control="${capture_control:-build_machine}"
capture_target_c="${capture_target_c:-this_mac}"
capture_target_a="${capture_target_a:-known_keyboard}"
restore_phone="${restore_phone:-cynthion_target_a}"
restore_control="${restore_control:-build_machine}"
restore_target_c="${restore_target_c:-build_machine}"
restore_adb="${restore_adb:-00339362A000940}"
audit_result="${audit_result:-missing}"
pass_count="${pass_count:-missing}"
gap_count="${gap_count:-missing}"

{
    echo "# N-SILVER Cynthion Operator Handoff"
    echo
    echo "Generated: $STAMP"
    echo
    echo "## Selected Step"
    echo
    echo "Same-analyzer known-host keyboard baseline."
    echo
    echo "This proves whether the N-SILVER Cynthion analyzer/cable path can capture"
    echo "real keyboard reports before any later N-SILVER phone-host HID reports are"
    echo "treated as strong input evidence. It is not D6 by itself."
    echo
    echo "## Current Restored Topology Is Not The Capture Topology"
    echo
    echo "If the bench is currently wired as below, stop and rewire before running"
    echo "\`--execute\`:"
    echo
    echo "\`\`\`text"
    echo "Cynthion CONTROL  -> Linux build machine"
    echo "Cynthion TARGET C -> Linux build machine"
    echo "Cynthion TARGET A -> N-SILVER"
    echo "\`\`\`"
    echo
    echo "That is the stable Android device-mode pass-through / restore state. The"
    echo "known-host baseline instead needs N-SILVER direct on build-machine USB/ADB,"
    echo "this Mac on TARGET C, and the known keyboard on TARGET A."
    echo
    echo "## Live Readiness"
    echo
    echo "- check_ready_rc: \`$check_rc\`"
    echo "- allow_locked_topology_check_rc: \`$allow_rc\`"
    echo "- software_preflight_ready: \`$ready\`"
    echo "- software_preflight_scope: \`$ready_scope\`"
    echo "- mac_console_locked: \`$mac_console_locked\`"
    echo "- mac_session_screen_locked: \`$mac_session_screen_locked\`"
    echo "- mac_lock_signal_conflict: \`$mac_lock_signal_conflict\`"
    echo "- mac_frontmost_app: \`$mac_frontmost_app\`"
    echo "- execute_confirm_required: \`$confirm_required\`"
    echo "- execute_confirmed: \`$confirm_state\`"
    echo "- latest_d6_audit_result: \`$audit_result\`"
    echo "- latest_d6_pass_count: \`$pass_count\`"
    echo "- latest_d6_gap_count: \`$gap_count\`"
    echo
    echo "## Capture Topology"
    echo
    echo "\`\`\`text"
    echo "N-SILVER phone     -> $capture_phone"
    echo "Cynthion CONTROL  -> $capture_control"
    echo "Cynthion TARGET C -> $capture_target_c"
    echo "Cynthion TARGET A -> $capture_target_a"
    echo "\`\`\`"
    echo
    echo "Human-readable:"
    echo
    echo "\`\`\`text"
    echo "N-SILVER phone     -> direct Linux build-machine USB / ADB"
    echo "Cynthion CONTROL  -> Linux build machine"
    echo "Cynthion TARGET C -> this Mac"
    echo "Cynthion TARGET A -> known keyboard"
    echo "\`\`\`"
    echo
    echo "## Command"
    echo
    echo "\`\`\`sh"
    echo "./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh \\"
    echo "  --execute \\"
    echo "  --confirm-topology $confirm_required \\"
    echo "  --label n-silver-dell-known-host-keypress-baseline"
    echo "\`\`\`"
    echo
    echo "## During Capture"
    echo
    echo "Focus a visible non-secure text field on this Mac, type \`asdfasdf\`, then"
    echo "hold \`a\` for about three seconds."
    echo
    echo "## Success And Invalid Signals"
    echo
    echo "- success: \`classification=KEY_REPORT_BASELINE_PASS\` and \`ready_for_phone_cynthion_baseline=yes\`"
    echo "- invalid: wrong Cynthion serial, no endpoint polling, no key reports, locked/unfocused Mac, or N-SILVER absent from build-machine ADB without an explicit allow flag"
    echo "- D6 limit: this baseline alone is not D6 proof"
    echo
    echo "## Restore After Baseline"
    echo
    echo "\`\`\`text"
    echo "N-SILVER phone     -> $restore_phone"
    echo "Cynthion CONTROL  -> $restore_control"
    echo "Cynthion TARGET C -> $restore_target_c"
    echo "ADB required      -> $restore_adb device"
    echo "\`\`\`"
    echo
    echo "Human-readable:"
    echo
    echo "\`\`\`text"
    echo "Leave Cynthion CONTROL on the Linux build machine."
    echo "Restore Cynthion TARGET C to the Linux build machine."
    echo "Restore N-SILVER to Cynthion TARGET A."
    echo "Confirm build-machine ADB sees 00339362A000940 as device."
    echo "\`\`\`"
    echo
    echo "## Artifacts"
    echo
    echo "- check-ready stdout: \`$CHECK_STDOUT\`"
    echo "- check-ready stderr: \`$CHECK_STDERR\`"
    echo "- allow-locked topology stdout: \`$ALLOW_STDOUT\`"
    echo "- allow-locked topology stderr: \`$ALLOW_STDERR\`"
    echo "- D6 audit: \`$AUDIT_STDOUT\`"
} > "$HANDOFF_FILE"

{
    echo "timestamp_utc=$STAMP"
    echo "check_ready_rc=$check_rc"
    echo "allow_locked_topology_check_rc=$allow_rc"
    echo "handoff_file=$HANDOFF_FILE"
    echo "check_stdout=$CHECK_STDOUT"
    echo "check_stderr=$CHECK_STDERR"
    echo "allow_stdout=$ALLOW_STDOUT"
    echo "allow_stderr=$ALLOW_STDERR"
    echo "d6_audit=$AUDIT_STDOUT"
    echo "software_preflight_ready=$ready"
    echo "software_preflight_scope=$ready_scope"
    echo "mac_console_locked=$mac_console_locked"
    echo "mac_session_screen_locked=$mac_session_screen_locked"
    echo "mac_lock_signal_conflict=$mac_lock_signal_conflict"
    echo "mac_frontmost_app=$mac_frontmost_app"
    echo "execute_confirm_required=$confirm_required"
    echo "execute_confirmed=$confirm_state"
    echo "capture_phone=$capture_phone"
    echo "capture_control=$capture_control"
    echo "capture_target_c=$capture_target_c"
    echo "capture_target_a=$capture_target_a"
    echo "restore_phone=$restore_phone"
    echo "restore_control=$restore_control"
    echo "restore_target_c=$restore_target_c"
    echo "restore_adb=$restore_adb"
    echo "latest_d6_audit_result=$audit_result"
    echo "latest_d6_pass_count=$pass_count"
    echo "latest_d6_gap_count=$gap_count"
    echo "audit_rc=$audit_rc"
} > "$SUMMARY_FILE"

cat "$HANDOFF_FILE"

if [ "$check_rc" -ne 0 ]; then
    exit "$check_rc"
fi
if [ "$ready" != yes ]; then
    exit 3
fi
