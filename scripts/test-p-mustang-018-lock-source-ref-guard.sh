#!/bin/bash
# Expose OS - no-device fixture for P-MUSTANG 018 lock freshness enforcement.
# @ref LLP 0134#atomic-locks - An attended Pixel execute must bind shared locks to the exact source revision and live claim window that prepared the run.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

future_utc() {
    date -u -d '+1 hour' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return
    date -u -v+1H +%Y-%m-%dT%H:%M:%SZ
}

past_utc() {
    date -u -d '-1 hour' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return
    date -u -v-1H +%Y-%m-%dT%H:%M:%SZ
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

assert_eq() {
    local label="$1"
    local expected="$2"
    local actual="$3"

    if [ "$actual" != "$expected" ]; then
        echo "FAIL $label: expected '$expected', got '$actual'" >&2
        exit 1
    fi
}

assert_not_exists() {
    local label="$1"
    local path="$2"

    if [ -e "$path" ]; then
        echo "FAIL $label: unexpected path exists: $path" >&2
        exit 1
    fi
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    else
        shasum -a 256 "$1" | awk '{ print $1 }'
    fi
}

write_board() {
    local path="$1"
    local expires="$2"
    local resource

    {
        echo "# Synthetic P-MUSTANG Board"
        echo
        echo "Updated: 2099-01-01T00:00:00Z"
        echo "Operator status: available-attended-window"
        echo
        echo "| Resource | Holder | Lane | Since | Expires | Purpose | Evidence |"
        echo "| --- | --- | --- | --- | --- | --- | --- |"
        for resource in operator powered-hub-keyboard build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
            echo "| $resource | Codex P-MUSTANG | P-MUSTANG | 2099-01-01T00:00:00Z | $expires | p-mustang-module-bind-audit-018 | fixture |"
        done
    } >"$path"
}

write_lock() {
    local lock_root="$1"
    local resource="$2"
    local source_ref="$3"
    local expires="${4:-$(future_utc)}"
    local lock_dir="$lock_root/$resource.lock"

    mkdir -p "$lock_dir"
    {
        echo "lane=P-MUSTANG"
        echo "source_ref=$source_ref"
        echo "expires_utc=$expires"
        echo "resource=$resource"
    } >"$lock_dir/owner"
}

write_lock_without_expiry() {
    local lock_root="$1"
    local resource="$2"
    local source_ref="$3"
    local lock_dir="$lock_root/$resource.lock"

    mkdir -p "$lock_dir"
    {
        echo "lane=P-MUSTANG"
        echo "source_ref=$source_ref"
        echo "resource=$resource"
    } >"$lock_dir/owner"
}

write_fresh_expected_locks() {
    local expires="$1"
    local resource

    rm -rf "$LOCK_ROOT_FIXTURE"
    for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
        write_lock "$LOCK_ROOT_FIXTURE" "$resource" "$EXPECTED_SOURCE_REF" "$expires"
    done
}

run_runner() {
    local output_root="$1"
    local stdout="$2"
    local stderr="$3"

    set +e
    PATH="$BIN_ROOT:$PATH" \
        P_MUSTANG_EXPECTED_SOURCE_REF="$EXPECTED_SOURCE_REF" \
        P_MUSTANG_STOCK_ORACLE_SUMMARY="$STOCK_ORACLE_SUMMARY" \
        PROBE_INIT_BOOT_IMAGE="$PROBE_INIT_BOOT_IMAGE_FIXTURE" \
        EXPECTED_PROBE_INIT_BOOT_SHA256="$(sha256_file "$PROBE_INIT_BOOT_IMAGE_FIXTURE")" \
        PROBE_BOOT_IMAGE="$PROBE_BOOT_IMAGE_FIXTURE" \
        EXPECTED_PROBE_BOOT_SHA256="$(sha256_file "$PROBE_BOOT_IMAGE_FIXTURE")" \
        STOCK_INIT_BOOT_IMAGE="$STOCK_INIT_BOOT_IMAGE_FIXTURE" \
        EXPECTED_STOCK_INIT_BOOT_SHA256="$(sha256_file "$STOCK_INIT_BOOT_IMAGE_FIXTURE")" \
        SHA256SUMS_FILE="$SHA256SUMS_FILE_FIXTURE" \
        EXPECTED_SHA256SUMS_SHA256="$(sha256_file "$SHA256SUMS_FILE_FIXTURE")" \
        P_MUSTANG_MODULE_BIND_AUDIT_018_OUTPUT_ROOT="$output_root" \
        BOARD_FILE="$BOARD_FILE_FIXTURE" \
        LOCK_ROOT="$LOCK_ROOT_FIXTURE" \
        "$REPO_ROOT/scripts/run-p-mustang-module-bind-audit-018.sh" --execute --attended-hub-ack \
        >"$stdout" 2>"$stderr"
    RUNNER_RC=$?
    set -e
}

latest_summary() {
    find "$1" -mindepth 2 -maxdepth 2 -name summary.txt | sort | tail -1
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-lock-source-ref-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

EXPECTED_SOURCE_REF=fixture-source-ref
OLD_SOURCE_REF=old-source-ref
FUTURE_EXPIRY="$(future_utc)"
PAST_EXPIRY="$(past_utc)"
BOARD_FILE_FIXTURE="$TMP_ROOT/board.md"
LOCK_ROOT_FIXTURE="$TMP_ROOT/locks"
OUTPUT_ROOT="$TMP_ROOT/runs"
ARTIFACT_ROOT="$TMP_ROOT/artifacts"
BIN_ROOT="$TMP_ROOT/bin"
STOCK_ORACLE_SUMMARY="$TMP_ROOT/stock-oracle-summary.txt"
PROBE_INIT_BOOT_IMAGE_FIXTURE="$ARTIFACT_ROOT/probe-init_boot.img"
PROBE_BOOT_DIR="$ARTIFACT_ROOT/probe-boot"
PROBE_BOOT_IMAGE_FIXTURE="$PROBE_BOOT_DIR/boot.img"
STOCK_INIT_BOOT_IMAGE_FIXTURE="$ARTIFACT_ROOT/stock-init_boot.img"
SHA256SUMS_FILE_FIXTURE="$ARTIFACT_ROOT/SHA256SUMS"
ADB_CALLED="$TMP_ROOT/adb-called"
FASTBOOT_CALLED="$TMP_ROOT/fastboot-called"

mkdir -p "$ARTIFACT_ROOT" "$PROBE_BOOT_DIR" "$BIN_ROOT"
write_board "$BOARD_FILE_FIXTURE" "$FUTURE_EXPIRY"

for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang; do
    write_lock "$LOCK_ROOT_FIXTURE" "$resource" "$EXPECTED_SOURCE_REF" "$FUTURE_EXPIRY"
done
write_lock "$LOCK_ROOT_FIXTURE" pixel-destructive-write "$OLD_SOURCE_REF" "$FUTURE_EXPIRY"

{
    echo "result=STOCK_USB_ORACLE_CAPTURE_COMPLETE"
    echo "ro_product_device=mustang"
    echo "ro_build_fingerprint=google/mustang/mustang:16/CP1A.260405.005/15001963:user/release-keys"
    echo "sys_boot_completed=1"
} >"$STOCK_ORACLE_SUMMARY"

printf 'fixture probe init boot\n' >"$PROBE_INIT_BOOT_IMAGE_FIXTURE"
printf 'fixture neutral probe boot\n' >"$PROBE_BOOT_IMAGE_FIXTURE"
printf 'fixture stock init boot\n' >"$STOCK_INIT_BOOT_IMAGE_FIXTURE"
printf 'fixture sha manifest\n' >"$SHA256SUMS_FILE_FIXTURE"
{
    echo "probe_label=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002"
    echo "boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002 panic=30"
} >"$PROBE_BOOT_DIR/manifest.txt"

cat >"$BIN_ROOT/adb" <<EOF_ADB
#!/bin/bash
touch '$ADB_CALLED'
exit 99
EOF_ADB
cat >"$BIN_ROOT/fastboot" <<EOF_FASTBOOT
#!/bin/bash
touch '$FASTBOOT_CALLED'
exit 99
EOF_FASTBOOT
chmod +x "$BIN_ROOT/adb" "$BIN_ROOT/fastboot"

run_runner "$OUTPUT_ROOT" "$TMP_ROOT/source-ref-stdout.txt" "$TMP_ROOT/source-ref-stderr.txt"

assert_eq exit_code 2 "$RUNNER_RC"
assert_not_exists latest_not_updated "$OUTPUT_ROOT/latest"
SUMMARY_FILE="$(latest_summary "$OUTPUT_ROOT")"

assert_eq result BLOCKED_LOCK_SOURCE_REF_MISMATCH "$(summary_value result "$SUMMARY_FILE")"
assert_eq gate_gap_count 0 "$(summary_value gate_gap_count "$SUMMARY_FILE")"
assert_eq source_ref "$EXPECTED_SOURCE_REF" "$(summary_value source_ref "$SUMMARY_FILE")"
assert_eq source_ref_status env_override "$(summary_value source_ref_status "$SUMMARY_FILE")"
assert_eq blocked_resource pixel-destructive-write "$(summary_value blocked_resource "$SUMMARY_FILE")"
assert_eq blocked_expected_source_ref "$EXPECTED_SOURCE_REF" "$(summary_value blocked_expected_source_ref "$SUMMARY_FILE")"
assert_eq blocked_actual_source_ref "$OLD_SOURCE_REF" "$(summary_value blocked_actual_source_ref "$SUMMARY_FILE")"
assert_eq lock_build_machine_adb_source_ref "$EXPECTED_SOURCE_REF" "$(summary_value lock_build-machine-adb-server_source_ref "$SUMMARY_FILE")"
assert_eq lock_build_machine_adb_expires "$FUTURE_EXPIRY" "$(summary_value lock_build-machine-adb-server_expires "$SUMMARY_FILE")"
assert_eq lock_pixel_source_ref "$OLD_SOURCE_REF" "$(summary_value lock_pixel-destructive-write_source_ref "$SUMMARY_FILE")"
assert_eq lock_pixel_expires "$FUTURE_EXPIRY" "$(summary_value lock_pixel-destructive-write_expires "$SUMMARY_FILE")"
assert_not_exists adb_not_called "$ADB_CALLED"
assert_not_exists fastboot_not_called "$FASTBOOT_CALLED"

write_fresh_expected_locks "$FUTURE_EXPIRY"
write_lock "$LOCK_ROOT_FIXTURE" pixel-destructive-write "$EXPECTED_SOURCE_REF" "$PAST_EXPIRY"
EXPIRED_OUTPUT_ROOT="$TMP_ROOT/runs-expired"
run_runner "$EXPIRED_OUTPUT_ROOT" "$TMP_ROOT/expired-stdout.txt" "$TMP_ROOT/expired-stderr.txt"

assert_eq expired_exit_code 2 "$RUNNER_RC"
assert_not_exists expired_latest_not_updated "$EXPIRED_OUTPUT_ROOT/latest"
EXPIRED_SUMMARY_FILE="$(latest_summary "$EXPIRED_OUTPUT_ROOT")"
assert_eq expired_result BLOCKED_LOCK_EXPIRED "$(summary_value result "$EXPIRED_SUMMARY_FILE")"
assert_eq expired_resource pixel-destructive-write "$(summary_value blocked_resource "$EXPIRED_SUMMARY_FILE")"
assert_eq expired_expires "$PAST_EXPIRY" "$(summary_value blocked_expires "$EXPIRED_SUMMARY_FILE")"
assert_eq expired_lock_expires "$PAST_EXPIRY" "$(summary_value lock_pixel-destructive-write_expires "$EXPIRED_SUMMARY_FILE")"
assert_not_exists expired_adb_not_called "$ADB_CALLED"
assert_not_exists expired_fastboot_not_called "$FASTBOOT_CALLED"

write_fresh_expected_locks "$FUTURE_EXPIRY"
rm -rf "$LOCK_ROOT_FIXTURE/pixel-destructive-write.lock"
write_lock_without_expiry "$LOCK_ROOT_FIXTURE" pixel-destructive-write "$EXPECTED_SOURCE_REF"
MISSING_EXPIRY_OUTPUT_ROOT="$TMP_ROOT/runs-missing-expiry"
run_runner "$MISSING_EXPIRY_OUTPUT_ROOT" "$TMP_ROOT/missing-expiry-stdout.txt" "$TMP_ROOT/missing-expiry-stderr.txt"

assert_eq missing_expiry_exit_code 2 "$RUNNER_RC"
assert_not_exists missing_expiry_latest_not_updated "$MISSING_EXPIRY_OUTPUT_ROOT/latest"
MISSING_EXPIRY_SUMMARY_FILE="$(latest_summary "$MISSING_EXPIRY_OUTPUT_ROOT")"
assert_eq missing_expiry_result BLOCKED_LOCK_EXPIRY_MISSING "$(summary_value result "$MISSING_EXPIRY_SUMMARY_FILE")"
assert_eq missing_expiry_resource pixel-destructive-write "$(summary_value blocked_resource "$MISSING_EXPIRY_SUMMARY_FILE")"
assert_eq missing_expiry_expires missing "$(summary_value blocked_expires "$MISSING_EXPIRY_SUMMARY_FILE")"
assert_eq missing_expiry_lock_expires missing "$(summary_value lock_pixel-destructive-write_expires "$MISSING_EXPIRY_SUMMARY_FILE")"
assert_not_exists missing_expiry_adb_not_called "$ADB_CALLED"
assert_not_exists missing_expiry_fastboot_not_called "$FASTBOOT_CALLED"

echo "PASS p-mustang-018-lock-freshness-guard"
