#!/bin/bash
# Expose OS - fixture tests for the N-SILVER Cynthion handoff summarizer.
# @ref LLP 0129#headless-analyzer-helper - handoff summaries are no-device artifacts, not D6 proof.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
SUMMARIZER="$REPO_ROOT/scripts/summarize-n-silver-cynthion-handoff-status.sh"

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
    local stdout="$2"
    local stderr="$3"

    set +e
    "$SUMMARIZER" --handoff-root "$root" > "$stdout" 2> "$stderr"
    local rc=$?
    set -e
    echo "$rc"
}

write_summary() {
    local dir="$1"
    local ready="$2"
    local check_rc="$3"
    local console_locked="$4"
    local screen_locked="$5"
    local lock_conflict="$6"

    mkdir -p "$dir"
    touch "$dir/operator-handoff.md"
    cat > "$dir/summary.txt" <<EOF
timestamp_utc=fixture
check_ready_rc=$check_rc
software_preflight_ready=$ready
mac_console_locked=$console_locked
mac_session_screen_locked=$screen_locked
mac_lock_signal_conflict=$lock_conflict
mac_frontmost_app=FixtureApp
execute_confirm_required=n-silver-known-host-topology-ready
execute_confirmed=no
capture_phone=direct_build_machine_adb
capture_control=build_machine
capture_target_c=this_mac
capture_target_a=known_keyboard
restore_phone=cynthion_target_a
restore_control=build_machine
restore_target_c=build_machine
restore_adb=00339362A000940
latest_d6_audit_result=FAIL_D6_INCOMPLETE
latest_d6_pass_count=4
latest_d6_gap_count=25
EOF
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/n-silver-handoff-status-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

missing_root="$TMP_ROOT/missing-root"
missing_stdout="$TMP_ROOT/missing-stdout.txt"
missing_stderr="$TMP_ROOT/missing-stderr.txt"
missing_rc="$(run_summarizer "$missing_root" "$missing_stdout" "$missing_stderr")"
assert_eq missing_rc 1 "$missing_rc"
assert_contains missing_status "handoff_status=missing" "$missing_stdout"
assert_contains missing_next "next_action=generate_operator_handoff" "$missing_stdout"

locked_root="$TMP_ROOT/locked-root"
write_summary "$locked_root/20260511T000000Z-known-host-baseline" no 1 Yes Yes yes
locked_stdout="$TMP_ROOT/locked-stdout.txt"
locked_stderr="$TMP_ROOT/locked-stderr.txt"
locked_rc="$(run_summarizer "$locked_root" "$locked_stdout" "$locked_stderr")"
assert_eq locked_rc 3 "$locked_rc"
assert_contains locked_source "status_source=latest_generated_handoff_summary" "$locked_stdout"
assert_contains locked_live "status_live_probe=no" "$locked_stdout"
assert_contains locked_ready "software_preflight_ready=no" "$locked_stdout"
assert_contains locked_frontmost "mac_frontmost_app=FixtureApp" "$locked_stdout"
assert_contains locked_confirm "execute_confirm_required=n-silver-known-host-topology-ready" "$locked_stdout"
assert_contains locked_next "next_action=unlock_and_focus_mac_then_recheck_known_host_readiness" "$locked_stdout"
assert_contains locked_next_command "next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --check-ready --label n-silver-known-host-pre-execute-ready" "$locked_stdout"
assert_contains locked_d6 "latest_d6_audit_result=FAIL_D6_INCOMPLETE" "$locked_stdout"

inspect_root="$TMP_ROOT/inspect-root"
write_summary "$inspect_root/20260511T000000Z-known-host-baseline" no 2 No unknown no
inspect_stdout="$TMP_ROOT/inspect-stdout.txt"
inspect_stderr="$TMP_ROOT/inspect-stderr.txt"
inspect_rc="$(run_summarizer "$inspect_root" "$inspect_stdout" "$inspect_stderr")"
assert_eq inspect_rc 3 "$inspect_rc"
assert_contains inspect_next "next_action=inspect_handoff_check_ready_logs" "$inspect_stdout"

ready_root="$TMP_ROOT/ready-root"
write_summary "$ready_root/20260511T000000Z-known-host-baseline" yes 0 No unknown no
ready_stdout="$TMP_ROOT/ready-stdout.txt"
ready_stderr="$TMP_ROOT/ready-stderr.txt"
ready_rc="$(run_summarizer "$ready_root" "$ready_stdout" "$ready_stderr")"
assert_eq ready_rc 0 "$ready_rc"
assert_contains ready_source_timestamp "status_source_timestamp_utc=fixture" "$ready_stdout"
assert_contains ready_next "next_action=operator_set_known_host_topology_and_execute_baseline" "$ready_stdout"
assert_contains ready_next_command "next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --confirm-topology n-silver-known-host-topology-ready --label n-silver-dell-known-host-keypress-baseline" "$ready_stdout"
assert_contains ready_capture "capture_target_c=this_mac" "$ready_stdout"
assert_contains ready_restore "restore_adb=00339362A000940" "$ready_stdout"

echo "PASS n-silver-cynthion-handoff-status"
