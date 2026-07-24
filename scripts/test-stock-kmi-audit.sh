#!/bin/bash
# Host-only stock-KMI audit compiler fixtures.  No adb/fastboot/device access.
# @ref LLP 0137#stock-kmi-kernel-module-contract — audit and manifest gate tests.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
TEST_TMP="$(mktemp -d "${TMPDIR:-/tmp}/expose-stock-kmi-audit.XXXXXX")"
trap 'rm -rf -- "$TEST_TMP"' EXIT

${CC:-cc} \
    -std=c11 -Wall -Wextra -Werror -pedantic \
    "$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi.c" \
    "$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi_manifest_check.c" \
    -o "$TEST_TMP/stock-kmi-manifest-check"

STOCK_KMI_MANIFEST_CHECKER="$TEST_TMP/stock-kmi-manifest-check" \
    python3 -B "$REPO_ROOT/tools/stock-kmi-check/test_stock_kmi_check.py"
