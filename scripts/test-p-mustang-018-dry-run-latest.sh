#!/bin/bash
# Expose OS - no-device fixture for P-MUSTANG 018 dry-run latest publishing.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel)"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-latest-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

OUTPUT_ROOT="$TMP_ROOT/runs"
BOARD_FILE="$TMP_ROOT/board.md"
LOCK_ROOT="$TMP_ROOT/locks"
STOCK_ORACLE="$TMP_ROOT/stock-oracle-summary.txt"
mkdir -p "$OUTPUT_ROOT/old-ready" "$LOCK_ROOT"
ln -sfn old-ready "$OUTPUT_ROOT/latest"

cat >"$OUTPUT_ROOT/old-ready/summary.txt" <<'EOF_OLD'
result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
source_ref=old-ready-source
EOF_OLD

cat >"$BOARD_FILE" <<'EOF_BOARD'
Operator status: unavailable-asleep-no-attended-runs

| Resource | Host/serial | Lane | Holder | Expires | Notes |
|---|---|---|---|---|---|
| operator | n/a | - | - | - | fixture |
| powered-hub-keyboard | n/a | - | - | - | fixture |
| build-machine-adb-server | build-machine | - | - | - | fixture |
| build-machine-fastboot | build-machine | - | - | - | fixture |
| build-machine-usb-p-mustang | 58160DLCQ001ZL | - | - | - | fixture |
| pixel-destructive-write | mustang | - | - | - | fixture |
EOF_BOARD

cat >"$STOCK_ORACLE" <<'EOF_STOCK'
result=STOCK_USB_ORACLE_CAPTURE_COMPLETE
ro_product_device=mustang
ro_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys
sys_boot_completed=1
EOF_STOCK

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

run_fixture() {
    local out_file="$1"
    shift

    P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT="$OUTPUT_ROOT" \
    P_MUSTANG_STOCK_ORACLE_SUMMARY="$STOCK_ORACLE" \
    BOARD_FILE="$BOARD_FILE" \
    LOCK_ROOT="$LOCK_ROOT" \
    "$REPO_ROOT/scripts/run-p-mustang-module-bind-audit-018.sh" "$@" >"$out_file"
}

MISSING_OUT="$TMP_ROOT/missing.out"
run_fixture "$MISSING_OUT"

if [ "$(readlink "$OUTPUT_ROOT/latest")" != old-ready ]; then
    echo "FAIL blocked dry run clobbered latest" >&2
    cat "$MISSING_OUT" >&2
    exit 1
fi

blocked_summary="$(find "$OUTPUT_ROOT" -mindepth 2 -maxdepth 2 -name summary.txt -not -path '*/old-ready/*' | sort | tail -1)"
if [ "$(summary_value result "$blocked_summary")" != BLOCKED_GATES_INCOMPLETE ]; then
    echo "FAIL blocked dry run result" >&2
    cat "$blocked_summary" >&2
    exit 1
fi
if [ "$(summary_value latest_updated "$blocked_summary")" != no ]; then
    echo "FAIL blocked dry run latest_updated should be no" >&2
    cat "$blocked_summary" >&2
    exit 1
fi
echo "PASS blocked_dry_run_preserves_latest"

ARTIFACT_ROOT="$TMP_ROOT/artifacts"
PROBE_BOOT_DIR="$ARTIFACT_ROOT/probe-boot"
mkdir -p "$PROBE_BOOT_DIR"
PROBE_INIT_BOOT="$ARTIFACT_ROOT/init_boot.img"
PROBE_BOOT="$PROBE_BOOT_DIR/boot.img"
STOCK_INIT_BOOT="$ARTIFACT_ROOT/stock-init_boot.img"
SHA256SUMS="$ARTIFACT_ROOT/SHA256SUMS"

printf 'probe init boot\n' >"$PROBE_INIT_BOOT"
printf 'probe boot\n' >"$PROBE_BOOT"
printf 'stock init boot\n' >"$STOCK_INIT_BOOT"
printf 'artifact sums\n' >"$SHA256SUMS"
cat >"$PROBE_BOOT_DIR/manifest.txt" <<'EOF_MANIFEST'
probe_label=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002
boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002 panic=30
EOF_MANIFEST

READY_OUT="$TMP_ROOT/ready.out"
PROBE_INIT_BOOT_IMAGE="$PROBE_INIT_BOOT" \
EXPECTED_PROBE_INIT_BOOT_SHA256="$(sha256_file "$PROBE_INIT_BOOT")" \
PROBE_BOOT_IMAGE="$PROBE_BOOT" \
EXPECTED_PROBE_BOOT_SHA256="$(sha256_file "$PROBE_BOOT")" \
STOCK_INIT_BOOT_IMAGE="$STOCK_INIT_BOOT" \
EXPECTED_STOCK_INIT_BOOT_SHA256="$(sha256_file "$STOCK_INIT_BOOT")" \
SHA256SUMS_FILE="$SHA256SUMS" \
EXPECTED_SHA256SUMS_SHA256="$(sha256_file "$SHA256SUMS")" \
    run_fixture "$READY_OUT"

latest_run="$(readlink "$OUTPUT_ROOT/latest")"
if [ "$latest_run" = old-ready ]; then
    echo "FAIL ready dry run did not update latest" >&2
    cat "$READY_OUT" >&2
    exit 1
fi

ready_summary="$OUTPUT_ROOT/$latest_run/summary.txt"
if [ "$(summary_value result "$ready_summary")" != DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE ]; then
    echo "FAIL ready dry run result" >&2
    cat "$ready_summary" >&2
    exit 1
fi
if [ "$(summary_value latest_updated "$ready_summary")" != yes ]; then
    echo "FAIL ready dry run latest_updated should be yes" >&2
    cat "$ready_summary" >&2
    exit 1
fi
echo "PASS ready_dry_run_updates_latest"
