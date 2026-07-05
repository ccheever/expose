#!/bin/bash
# Expose OS - fixture tests for the N-SILVER known-host readiness watcher.
# @ref LLP 0129#headless-analyzer-helper - the watcher must only poll --check-ready and never execute capture.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
WATCHER="$REPO_ROOT/scripts/watch-n-silver-known-host-readiness.sh"

assert_contains() {
    local label="$1"
    local needle="$2"
    local file="$3"

    if ! grep -Fq -- "$needle" "$file"; then
        echo "FAIL $label: missing '$needle' in $file" >&2
        exit 1
    fi
}

assert_not_contains() {
    local label="$1"
    local needle="$2"
    local file="$3"

    if grep -Fq -- "$needle" "$file"; then
        echo "FAIL $label: unexpected '$needle' in $file" >&2
        exit 1
    fi
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/n-silver-readiness-watch-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

runner="$TMP_ROOT/fake-runner.sh"
cat > "$runner" <<'EOF'
#!/bin/bash
set -euo pipefail

for arg in "$@"; do
    case "$arg" in
        --execute|--confirm-topology)
            echo "unexpected unsafe arg: $arg" >&2
            exit 99
            ;;
    esac
done

if [ "${SLEEP_BEFORE:-0}" != 0 ]; then
    sleep "$SLEEP_BEFORE"
fi

if [ "${READY:-no}" = yes ]; then
    cat <<'READYOUT'
n_silver_known_host_keypress_baseline_preflight=begin
mac_console_locked=No
mac_session_screen_locked=unknown
mac_frontmost_app=TextEdit
mac_lock_signal_conflict=no
n_silver_known_host_keypress_baseline_preflight=pass
n_silver_known_host_keypress_baseline_ready=yes
n_silver_known_host_keypress_baseline_ready_scope=software_preflight_only
READYOUT
    exit 0
fi

cat <<'LOCKEDOUT'
n_silver_known_host_keypress_baseline_preflight=begin
mac_console_locked=Yes
mac_session_screen_locked=Yes
mac_frontmost_app=Messages
mac_lock_signal_conflict=yes
n_silver_known_host_keypress_baseline_ready=no
LOCKEDOUT
echo "ERROR: this Mac reports a locked console" >&2
exit 1
EOF
chmod +x "$runner"

duplicate_out="$TMP_ROOT/duplicate.out"
duplicate_err="$TMP_ROOT/duplicate.err"
duplicate_root="$TMP_ROOT/duplicate-runs"
SLEEP_BEFORE=2 "$WATCHER" --runner "$runner" --output-root "$duplicate_root" --iterations 1 --interval 1 > "$duplicate_out.bg" 2> "$duplicate_err.bg" &
duplicate_bg_pid=$!

for _ in 1 2 3 4 5; do
    [ -d "$duplicate_root/.active-watch.lock" ] && break
    sleep 0.2
done

set +e
"$WATCHER" --runner "$runner" --output-root "$duplicate_root" --iterations 1 --interval 1 > "$duplicate_out" 2> "$duplicate_err"
duplicate_rc=$?
wait "$duplicate_bg_pid"
duplicate_bg_rc=$?
set -e

if [ "$duplicate_rc" -ne 4 ]; then
    echo "FAIL duplicate rc: expected 4, got $duplicate_rc" >&2
    exit 1
fi
if [ "$duplicate_bg_rc" -ne 3 ]; then
    echo "FAIL duplicate bg rc: expected 3, got $duplicate_bg_rc" >&2
    exit 1
fi
assert_contains duplicate_status "n_silver_known_host_readiness_watch=already_running" "$duplicate_out"
assert_contains duplicate_safe "safe_mode=check_ready_only" "$duplicate_out"
assert_contains duplicate_execute "execute_used=no" "$duplicate_out"
assert_contains duplicate_confirm "topology_confirm_used=no" "$duplicate_out"

locked_out="$TMP_ROOT/locked.out"
locked_err="$TMP_ROOT/locked.err"
locked_root="$TMP_ROOT/locked-runs"
set +e
"$WATCHER" --runner "$runner" --output-root "$locked_root" --iterations 1 --interval 1 > "$locked_out" 2> "$locked_err"
locked_rc=$?
set -e

if [ "$locked_rc" -ne 3 ]; then
    echo "FAIL locked rc: expected 3, got $locked_rc" >&2
    exit 1
fi
assert_contains locked_status "poll_status=BLOCKED_MAC_LOCKED" "$locked_out"
assert_contains locked_safe "safe_mode=check_ready_only" "$locked_out"
assert_not_contains locked_execute "--execute" "$locked_out"

locked_summary="$(find "$locked_root" -mindepth 2 -maxdepth 2 -name summary.txt | sort | tail -1)"
assert_contains locked_summary_status "watch_status=BLOCKED_MAC_LOCKED" "$locked_summary"
assert_contains locked_summary_execute "execute_used=no" "$locked_summary"
assert_contains locked_summary_confirm "topology_confirm_used=no" "$locked_summary"

ready_out="$TMP_ROOT/ready.out"
ready_err="$TMP_ROOT/ready.err"
ready_root="$TMP_ROOT/ready-runs"
set +e
READY=yes "$WATCHER" --runner "$runner" --output-root "$ready_root" --iterations 1 --interval 1 > "$ready_out" 2> "$ready_err"
ready_rc=$?
set -e

if [ "$ready_rc" -ne 0 ]; then
    echo "FAIL ready rc: expected 0, got $ready_rc" >&2
    exit 1
fi
assert_contains ready_status "poll_status=READY_FOR_OPERATOR_CONFIRMED_EXECUTE" "$ready_out"
assert_contains ready_marker "n_silver_known_host_readiness_watch=ready" "$ready_out"

ready_summary="$(find "$ready_root" -mindepth 2 -maxdepth 2 -name summary.txt | sort | tail -1)"
assert_contains ready_summary_status "watch_status=READY_FOR_OPERATOR_CONFIRMED_EXECUTE" "$ready_summary"
assert_contains ready_summary_command "next_command=./scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh --execute --confirm-topology n-silver-known-host-topology-ready --label n-silver-dell-known-host-keypress-baseline" "$ready_summary"
assert_contains ready_summary_execute "execute_used=no" "$ready_summary"
assert_contains ready_summary_confirm "topology_confirm_used=no" "$ready_summary"

echo "PASS n-silver-known-host-readiness-watch"
