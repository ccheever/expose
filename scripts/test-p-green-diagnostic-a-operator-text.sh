#!/bin/bash
# Expose OS - static checks for P-GREEN Diagnostic A operator text.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - Diagnostic A is a device-mode isolation test and must not ask for the phone move before capture starts.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
WRAPPER="$REPO_ROOT/scripts/run-p-green-cynthion-adb-inline-attended.sh"

assert_contains() {
    local label="$1"
    local needle="$2"

    if ! grep -Fq "$needle" "$WRAPPER"; then
        echo "FAIL $label: missing '$needle'" >&2
        exit 1
    fi
}

assert_not_contains() {
    local label="$1"
    local needle="$2"

    if grep -Fq "$needle" "$WRAPPER"; then
        echo "FAIL $label: stale text still present: '$needle'" >&2
        exit 1
    fi
}

assert_contains usage_precapture "P-GREEN Cynthion TARGET A: empty until capture_window=START."
assert_contains dry_run_precapture "dry-run: pre-capture topology: CONTROL build-machine, TARGET C build-machine, TARGET A empty, P-GREEN direct build-machine USB/ADB"
assert_contains dry_run_move "dry-run: move P-GREEN to Cynthion TARGET A only after capture_window=START"
assert_contains execute_precapture "Pre-capture topology: CONTROL build-machine; TARGET C build-machine; TARGET A empty; P-GREEN direct build-machine USB/ADB."
assert_contains execute_no_early_move "Do not move P-GREEN before capture_window=START."
assert_contains summary_precapture "pre_capture_topology=CONTROL build-machine; TARGET C build-machine; TARGET A empty; P-GREEN direct build-machine USB/ADB"
assert_contains summary_move "capture_move=after capture_window=START move P-GREEN to Cynthion TARGET A"
assert_not_contains stale_dry_run "dry-run: operator should set topology: CONTROL build-machine, TARGET C build-machine, TARGET A P-GREEN"

echo "PASS p-green-diagnostic-a-operator-text"
