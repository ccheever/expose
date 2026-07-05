#!/bin/bash
# Expose OS - fixture tests for the N-SILVER readiness-watch summarizer.
# @ref LLP 0129#headless-analyzer-helper - readiness-watch summaries are read-only handoff state, not D6 proof.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
SUMMARIZER="$REPO_ROOT/scripts/summarize-n-silver-known-host-readiness-watch.sh"

assert_contains() {
    local label="$1"
    local needle="$2"
    local file="$3"

    if ! grep -Fq -- "$needle" "$file"; then
        echo "FAIL $label: missing '$needle' in $file" >&2
        exit 1
    fi
}

run_summarizer() {
    local root="$1"
    local stdout="$2"
    local stderr="$3"

    set +e
    "$SUMMARIZER" --watch-root "$root" > "$stdout" 2> "$stderr"
    local rc=$?
    set -e
    echo "$rc"
}

write_summary() {
    local dir="$1"
    local status="$2"
    local ready="$3"
    local poll_rc="$4"
    local console_locked="$5"
    local screen_locked="$6"

    mkdir -p "$dir"
    cat > "$dir/summary.txt" <<EOF
timestamp_utc=fixture
run_dir=$dir
runner=/fixture/runner
interval_s=1
iterations=1
label_prefix=fixture
latest_poll_index=1
latest_poll_timestamp_utc=fixture-poll
latest_poll_rc=$poll_rc
watch_status=$status
ready=$ready
ready_scope=software_preflight_only
mac_console_locked=$console_locked
mac_session_screen_locked=$screen_locked
mac_frontmost_app=FixtureApp
mac_lock_signal_conflict=no
latest_stdout_file=$dir/stdout.txt
latest_stderr_file=$dir/stderr.txt
poll_log=$dir/poll.log
safe_mode=check_ready_only
execute_used=no
topology_confirm_used=no
next_action=fixture_next_action
next_command=fixture_next_command
EOF
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/n-silver-readiness-watch-status-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

missing_root="$TMP_ROOT/missing-root"
missing_stdout="$TMP_ROOT/missing.stdout"
missing_stderr="$TMP_ROOT/missing.stderr"
missing_rc="$(run_summarizer "$missing_root" "$missing_stdout" "$missing_stderr")"
if [ "$missing_rc" -ne 1 ]; then
    echo "FAIL missing rc: expected 1, got $missing_rc" >&2
    exit 1
fi
assert_contains missing_status "readiness_watch_status=missing" "$missing_stdout"
assert_contains missing_next "next_action=run_readiness_watch" "$missing_stdout"

locked_root="$TMP_ROOT/locked-root"
write_summary "$locked_root/20260511T000000Z" BLOCKED_MAC_LOCKED no 1 Yes Yes
locked_stdout="$TMP_ROOT/locked.stdout"
locked_stderr="$TMP_ROOT/locked.stderr"
locked_rc="$(run_summarizer "$locked_root" "$locked_stdout" "$locked_stderr")"
if [ "$locked_rc" -ne 3 ]; then
    echo "FAIL locked rc: expected 3, got $locked_rc" >&2
    exit 1
fi
assert_contains locked_present "readiness_watch_status=present" "$locked_stdout"
assert_contains locked_source "status_source=latest_readiness_watch_summary" "$locked_stdout"
assert_contains locked_live "status_live_probe=no" "$locked_stdout"
assert_contains locked_status "watch_status=BLOCKED_MAC_LOCKED" "$locked_stdout"
assert_contains locked_safe "safe_mode=check_ready_only" "$locked_stdout"
assert_contains locked_execute "execute_used=no" "$locked_stdout"
assert_contains locked_confirm "topology_confirm_used=no" "$locked_stdout"

ready_root="$TMP_ROOT/ready-root"
write_summary "$ready_root/20260511T000000Z" READY_FOR_OPERATOR_CONFIRMED_EXECUTE yes 0 No unknown
ready_stdout="$TMP_ROOT/ready.stdout"
ready_stderr="$TMP_ROOT/ready.stderr"
ready_rc="$(run_summarizer "$ready_root" "$ready_stdout" "$ready_stderr")"
if [ "$ready_rc" -ne 0 ]; then
    echo "FAIL ready rc: expected 0, got $ready_rc" >&2
    exit 1
fi
assert_contains ready_status "watch_status=READY_FOR_OPERATOR_CONFIRMED_EXECUTE" "$ready_stdout"
assert_contains ready_ready "ready=yes" "$ready_stdout"
assert_contains ready_next "next_command=fixture_next_command" "$ready_stdout"

echo "PASS n-silver-known-host-readiness-watch-status"
