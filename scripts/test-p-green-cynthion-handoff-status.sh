#!/bin/bash
# Expose OS - fixture tests for the P-GREEN Cynthion handoff summarizer.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - generated handoff summaries are read-only and not D6 proof.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
SUMMARIZER="$REPO_ROOT/scripts/summarize-p-green-cynthion-handoff-status.sh"

assert_eq() {
    local label="$1"
    local expected="$2"
    local actual="$3"

    if [ "$actual" != "$expected" ]; then
        echo "FAIL $label: expected '$expected', got '$actual'" >&2
        exit 1
    fi
}

assert_contains() {
    local label="$1"
    local needle="$2"
    local file="$3"

    if ! grep -Fq "$needle" "$file"; then
        echo "FAIL $label: missing '$needle' in $file" >&2
        exit 1
    fi
}

run_summarizer() {
    local root="$1"
    local diagnostic="$2"
    local stdout="$3"
    local stderr="$4"

    set +e
    "$SUMMARIZER" --diagnostic "$diagnostic" --handoff-root "$root" > "$stdout" 2> "$stderr"
    local rc=$?
    set -e
    echo "$rc"
}

write_summary() {
    local dir="$1"
    local diagnostic="$2"
    local preflight_ready="$3"
    local topology_confirmed="$4"
    local diagnostic_lower

    mkdir -p "$dir"
    touch "$dir/operator-handoff.md"
    diagnostic_lower="$(printf '%s' "$diagnostic" | tr '[:upper:]' '[:lower:]')"
    cat > "$dir/summary.txt" <<EOF
timestamp_utc=fixture-$diagnostic
diagnostic=$diagnostic
checker_rc=0
handoff_file=$dir/operator-handoff.md
status_file=$dir/readiness-status.txt
lane_status=READY_FOR_OPERATOR_CONFIRMED_P_GREEN_CYNTHION_DIAGNOSTIC_$diagnostic
preflight_ready=$preflight_ready
preflight_missing=none
preflight_scope=software_only
physical_topology_confirmed=$topology_confirmed
confirm_required=CONTROL_to_build_machine,TARGET_C_to_build_machine,TARGET_A_empty,P_GREEN_direct_build_machine_ADB
execute_confirm_required=p-green-diagnostic-${diagnostic_lower}-topology-ready
move_from=usb:4-2 sysfs=/sys/bus/usb/devices/4-2 id=18d1:4ee7 manufacturer=Google product=Pixel 10 Pro XL serial=63180DLCQ000AN speed=5000
move_to=Cynthion_TARGET_A
move_when=after_capture_window_START
restore_when=after_capture_window_END
restore_to=direct_build_machine_USB_ADB
command=./scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --confirm-topology p-green-diagnostic-${diagnostic_lower}-topology-ready
success_signal=success-$diagnostic
invalid_signal=invalid-$diagnostic
zero_packet_signal=not_applicable
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_gap_count=25
EOF
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-green-handoff-status-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

missing_root="$TMP_ROOT/missing-root"
missing_stdout="$TMP_ROOT/missing-stdout.txt"
missing_stderr="$TMP_ROOT/missing-stderr.txt"
missing_rc="$(run_summarizer "$missing_root" A "$missing_stdout" "$missing_stderr")"
assert_eq missing_rc 1 "$missing_rc"
assert_contains missing_status "handoff_status=missing" "$missing_stdout"
assert_contains missing_next "next_action=generate_operator_handoff" "$missing_stdout"

unconfirmed_root="$TMP_ROOT/unconfirmed-root"
write_summary "$unconfirmed_root/20260511T000000Z-diagnostic-A" A yes no
write_summary "$unconfirmed_root/20260511T000001Z-diagnostic-B" B yes no
unconfirmed_stdout="$TMP_ROOT/unconfirmed-stdout.txt"
unconfirmed_stderr="$TMP_ROOT/unconfirmed-stderr.txt"
unconfirmed_rc="$(run_summarizer "$unconfirmed_root" A "$unconfirmed_stdout" "$unconfirmed_stderr")"
assert_eq unconfirmed_rc 3 "$unconfirmed_rc"
assert_contains unconfirmed_source "status_source=latest_generated_handoff_summary" "$unconfirmed_stdout"
assert_contains unconfirmed_live "status_live_probe=no" "$unconfirmed_stdout"
assert_contains unconfirmed_diag "diagnostic=A" "$unconfirmed_stdout"
assert_contains unconfirmed_scope "preflight_scope=software_only" "$unconfirmed_stdout"
assert_contains unconfirmed_physical "physical_topology_confirmed=no" "$unconfirmed_stdout"
assert_contains unconfirmed_next "next_action=operator_confirm_diagnostic_A_topology_then_execute_wrapper" "$unconfirmed_stdout"
assert_contains unconfirmed_d6 "latest_d6_audit_result=FAIL_D6_INCOMPLETE" "$unconfirmed_stdout"

blocked_root="$TMP_ROOT/blocked-root"
write_summary "$blocked_root/20260511T000000Z-diagnostic-B" B no no
blocked_stdout="$TMP_ROOT/blocked-stdout.txt"
blocked_stderr="$TMP_ROOT/blocked-stderr.txt"
blocked_rc="$(run_summarizer "$blocked_root" B "$blocked_stdout" "$blocked_stderr")"
assert_eq blocked_rc 3 "$blocked_rc"
assert_contains blocked_next "next_action=fix_missing_preflight_items_before_cable_move" "$blocked_stdout"
assert_contains blocked_command "next_command=./scripts/check-p-green-cynthion-readiness.sh" "$blocked_stdout"
assert_contains blocked_diag "diagnostic=B" "$blocked_stdout"

confirmed_root="$TMP_ROOT/confirmed-root"
write_summary "$confirmed_root/20260511T000000Z-diagnostic-A" A yes yes
confirmed_stdout="$TMP_ROOT/confirmed-stdout.txt"
confirmed_stderr="$TMP_ROOT/confirmed-stderr.txt"
confirmed_rc="$(run_summarizer "$confirmed_root" A "$confirmed_stdout" "$confirmed_stderr")"
assert_eq confirmed_rc 0 "$confirmed_rc"
assert_contains confirmed_source_timestamp "status_source_timestamp_utc=fixture-A" "$confirmed_stdout"
assert_contains confirmed_physical "physical_topology_confirmed=yes" "$confirmed_stdout"
assert_contains confirmed_next "next_action=execute_guarded_diagnostic_A" "$confirmed_stdout"
assert_contains confirmed_command "next_command=./scripts/run-p-green-cynthion-adb-inline-attended.sh --execute --confirm-topology p-green-diagnostic-a-topology-ready" "$confirmed_stdout"

echo "PASS p-green-cynthion-handoff-status"
