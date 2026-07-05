#!/bin/bash
# Expose OS - fixture tests for P-GREEN Cynthion wrapper execute guards.
# @ref LLP 0129#phone-side-baseline-after-known-host-pass - attended captures require an explicit topology token before hardware access.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-green-cynthion-wrapper-guards.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

check_missing_confirm() {
    local name="$1"
    local wrapper="$2"
    local ready_line="$3"
    local expected_token="$4"
    local stdout="$TMP_ROOT/$name.stdout"
    local stderr="$TMP_ROOT/$name.stderr"

    set +e
    "$wrapper" --execute --duration 1 --countdown 0 > "$stdout" 2> "$stderr"
    local rc=$?
    set -e

    if [ "$rc" -ne 2 ]; then
        echo "FAIL $name missing confirm rc: expected 2, got $rc" >&2
        exit 1
    fi
    if ! grep -Fq -- "--execute requires --confirm-topology $expected_token" "$stderr"; then
        echo "FAIL $name missing confirm error text" >&2
        exit 1
    fi
    if ! grep -Fq "$ready_line" "$stdout"; then
        echo "FAIL $name missing ready=no guard output" >&2
        exit 1
    fi
}

check_missing_confirm \
    diagnostic-a \
    "$REPO_ROOT/scripts/run-p-green-cynthion-adb-inline-attended.sh" \
    "p_green_cynthion_adb_inline_ready=no" \
    "p-green-diagnostic-a-topology-ready"

check_missing_confirm \
    diagnostic-b \
    "$REPO_ROOT/scripts/run-p-green-stock-android-cynthion-keyboard-attach-attended.sh" \
    "p_green_stock_android_cynthion_attach_ready=no" \
    "p-green-diagnostic-b-topology-ready"

echo "PASS p-green-cynthion-wrapper-guards"
