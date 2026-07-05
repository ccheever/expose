#!/bin/bash
# Expose OS - fixture tests for N-SILVER known-host wrapper local guards.
# @ref LLP 0129#headless-analyzer-helper - local execute guards prevent accidental captures from the restored pass-through topology.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
WRAPPER="$REPO_ROOT/scripts/run-n-silver-cynthion-known-host-keyboard-baseline-attended.sh"

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/n-silver-known-host-wrapper-guard.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

stdout="$TMP_ROOT/stdout.txt"
stderr="$TMP_ROOT/stderr.txt"

set +e
"$WRAPPER" --execute --duration 1 --countdown 0 > "$stdout" 2> "$stderr"
rc=$?
set -e

if [ "$rc" -ne 2 ]; then
    echo "FAIL missing confirm rc: expected 2, got $rc" >&2
    exit 1
fi
if ! grep -Fq -- "--execute requires --confirm-topology n-silver-known-host-topology-ready" "$stderr"; then
    echo "FAIL missing confirm error text" >&2
    exit 1
fi
if ! grep -Fq "n_silver_known_host_keypress_baseline_ready=no" "$stdout"; then
    echo "FAIL missing ready=no guard output" >&2
    exit 1
fi

echo "PASS n-silver-known-host-wrapper-guard"
