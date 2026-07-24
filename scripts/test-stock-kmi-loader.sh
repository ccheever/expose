#!/usr/bin/env bash
# Host-only executable tests for the LLP 0137 fail-closed transaction.
# @ref LLP 0137#stock-kmi-kernel-module-contract — the production state
# machine and strict whole-file parser are tested through injected operations.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || {
    cd "$SCRIPT_DIR/.." && pwd
})"
BACKEND_SOURCE="$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/stock_kmi_linux.c"
KERNEL_BUILDER="$REPO_ROOT/scripts/build-nothing-phone-source-kernel-boot-probe.sh"

# The executable core supplies the injected firmware-failure cases. These
# source assertions pin the two production-only provenance gates that require
# exact-kernel sysfs/Kconfig inputs unavailable to a portable host process.
grep -Fq 'EXPOSE_STOCK_KMI_FIRMWARE_SEARCH_PATH_RUNTIME_PATH' \
    "$BACKEND_SOURCE"
grep -Fq "search_path[0] != '\\0'" "$BACKEND_SOURCE"
grep -Fq 'CONFIG_EXTRA_FIRMWARE=""' "$KERNEL_BUILDER"
grep -Fq 'CONFIG_FIRMWARE_IN_KERNEL=y' "$KERNEL_BUILDER"

"$REPO_ROOT/src/phase0/nothing-builtin-init/stock-kmi/run-tests.sh"
