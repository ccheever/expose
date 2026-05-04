#!/bin/bash
# Expose OS - guarded P-GREEN read-only module/bind audit 018 runner
# @ref LLP 0134#p-green - Green takes further Pixel USB phone actions only after the MAX77759 negative result is narrowed to a sharper source-backed diagnostic.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-green-module-bind-audit-018.sh [--execute] [--attended-hub-ack]

Default behavior is a dry-run gate check. The phone run requires both:
  --execute
  --attended-hub-ack

The acknowledgement means an operator is present for the Green physical USB
topology, powered-hub/keyboard observation, and button recovery if automatic
fastboot return fails. This script does not replace D6 board claims.

Before execution, the board must claim:
  operator, build-machine-adb-server, build-machine-fastboot,
  build-machine-usb-p-green, powered-hub-keyboard,
  pixel-destructive-write.

Before execution, local filesystem locks must claim:
  build-machine-adb-server, build-machine-fastboot, build-machine-usb-p-green,
  pixel-destructive-write.

Environment:
  QUALIFICATION_CHAIN_SUMMARY   Defaults to latest P-GREEN qualification-chain summary.
  ANDROID_SERIAL                Defaults to 63180DLCQ000AN.
  FASTBOOT_SERIAL               Defaults to ANDROID_SERIAL.
  EXPOSE_BUILD_ROOT             Defaults to $HOME/expose-build.
  BOARD_FILE                    Defaults to docs/d6-fleet/board.md.
  LOCK_ROOT                     Defaults to $HOME/.expose/d6-fleet/locks.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOARD_FILE="${BOARD_FILE:-$REPO_ROOT/docs/d6-fleet/board.md}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_ID="$STAMP"
OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
SUMMARY_FILE="$OUTPUT_DIR/summary.txt"

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
EXECUTE="no"
ATTENDED_HUB_ACK="no"

QUALIFICATION_CHAIN_SUMMARY="${QUALIFICATION_CHAIN_SUMMARY:-}"
if [ -z "$QUALIFICATION_CHAIN_SUMMARY" ]; then
    QUALIFICATION_CHAIN_SUMMARY="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/latest/summary.txt"
fi

PROBE_INIT_BOOT_IMAGE="${PROBE_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/images/p-green-module-bind-audit-018-readonly/init_boot.img}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-2cbc3573bb05594d8c0fc1dd4b1ad52c10478d5271830d0c919f470800a010a4}"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7}"
EXPECTED_SHA256SUMS_SHA256="${EXPECTED_SHA256SUMS_SHA256:-10c4c2ad4520f77a3fc2a0b417bb4dd89ce35b2ce9cb2b9d117d160323d04a09}"
SHA256SUMS_FILE="${SHA256SUMS_FILE:-$EXPOSE_BUILD_ROOT/images/p-green-module-bind-audit-018-readonly/SHA256SUMS}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE="yes"
            shift
            ;;
        --attended-hub-ack)
            ATTENDED_HUB_ACK="yes"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 2
            ;;
    esac
done

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$1" | awk '{ print $1 }'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$1" | awk '{ print $1 }'
    else
        echo "ERROR: Missing required command: sha256sum or shasum." >&2
        exit 1
    fi
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

trim() {
    awk '{$1=$1; print}'
}

board_claim_lane() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($4)
            exit
        }
    ' "$BOARD_FILE"
}

board_claim_expires() {
    local resource="$1"

    awk -F'|' -v resource="$resource" '
        function trim_value(value) {
            gsub(/^[[:space:]]+|[[:space:]]+$/, "", value)
            return value
        }
        trim_value($2) == resource {
            print trim_value($6)
            exit
        }
    ' "$BOARD_FILE"
}

record_board_claim() {
    local resource="$1"
    local lane="missing"
    local expires="missing"

    if [ -f "$BOARD_FILE" ]; then
        lane="$(board_claim_lane "$resource")"
        expires="$(board_claim_expires "$resource")"
    fi
    summary_set "board_${resource}_lane" "${lane:-missing}"
    summary_set "board_${resource}_expires" "${expires:-missing}"
}

require_board_claim() {
    local resource="$1"
    local lane
    local expires
    local now_epoch
    local expires_epoch

    if [ ! -f "$BOARD_FILE" ]; then
        summary_set result BLOCKED_BOARD_FILE_MISSING
        summary_set blocked_board_file "$BOARD_FILE"
        echo "ERROR: Board file not found: $BOARD_FILE" >&2
        exit 2
    fi

    lane="$(board_claim_lane "$resource")"
    if [ "$lane" != "P-GREEN" ]; then
        summary_set result BLOCKED_BOARD_CLAIM_NOT_P_GREEN
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_lane P-GREEN
        summary_set blocked_actual_lane "${lane:-missing}"
        echo "ERROR: --execute requires board claim $resource -> P-GREEN; got '${lane:-missing}'." >&2
        exit 2
    fi

    expires="$(board_claim_expires "$resource")"
    if [ -z "$expires" ] || [ "$expires" = "-" ]; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRY_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "${expires:-missing}"
        echo "ERROR: --execute requires non-expired board claim $resource; expires is '${expires:-missing}'." >&2
        exit 2
    fi

    now_epoch="$(date -u +%s)"
    if ! expires_epoch="$(date -u -d "$expires" +%s 2>/dev/null)"; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRY_UNPARSEABLE
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: Could not parse board expiry for $resource: $expires" >&2
        exit 2
    fi
    if [ "$expires_epoch" -le "$now_epoch" ]; then
        summary_set result BLOCKED_BOARD_CLAIM_EXPIRED
        summary_set blocked_resource "$resource"
        summary_set blocked_expires "$expires"
        echo "ERROR: --execute requires current board claim $resource; expired at $expires." >&2
        exit 2
    fi
}

record_lock_claim() {
    local resource="$1"
    local owner_file
    local lane="missing"

    owner_file="$(lock_owner_file "$resource")"
    if [ -f "$owner_file" ]; then
        lane="$(lock_owner_lane "$owner_file")"
    fi
    summary_set "lock_${resource}_lane" "${lane:-missing}"
    summary_set "lock_${resource}_owner_file" "$owner_file"
}

lock_owner_file() {
    local resource="$1"
    local owner_file

    for owner_file in \
        "$LOCK_ROOT/$resource.lock/owner" \
        "$LOCK_ROOT/$resource.lock/claim.txt" \
        "$LOCK_ROOT/$resource/owner" \
        "$LOCK_ROOT/$resource/claim.txt" \
        "$LOCK_ROOT/$resource.lock" \
        "$LOCK_ROOT/$resource"
    do
        if [ -f "$owner_file" ]; then
            echo "$owner_file"
            return
        fi
    done

    echo "$LOCK_ROOT/$resource.lock/owner"
}

lock_owner_lane() {
    local owner_file="$1"
    local lane

    lane="$(awk -F= '$1 == "lane" { print $2; exit }' "$owner_file" | trim)"
    if [ -n "$lane" ]; then
        echo "$lane"
        return
    fi

    lane="$(awk -F: 'tolower($1) == "lane" { print $2; exit }' "$owner_file" | trim)"
    if [ -n "$lane" ]; then
        echo "$lane"
        return
    fi

    awk -F'|' 'NF >= 2 { print $2; exit }' "$owner_file" | trim
}

require_lock_claim() {
    local resource="$1"
    local owner_file
    local lane

    owner_file="$(lock_owner_file "$resource")"
    if [ ! -f "$owner_file" ]; then
        summary_set result BLOCKED_LOCK_OWNER_MISSING
        summary_set blocked_resource "$resource"
        summary_set blocked_owner_file "$owner_file"
        echo "ERROR: --execute requires lock owner file: $owner_file" >&2
        exit 2
    fi

    lane="$(lock_owner_lane "$owner_file")"
    if [ "$lane" != "P-GREEN" ]; then
        summary_set result BLOCKED_LOCK_NOT_P_GREEN
        summary_set blocked_resource "$resource"
        summary_set blocked_expected_lane P-GREEN
        summary_set blocked_actual_lane "${lane:-missing}"
        echo "ERROR: --execute requires lock $resource -> P-GREEN; got '${lane:-missing}'." >&2
        exit 2
    fi
}

require_execute_claims_and_locks() {
    local resource

    for resource in operator build-machine-adb-server build-machine-fastboot build-machine-usb-p-green powered-hub-keyboard pixel-destructive-write; do
        require_board_claim "$resource"
    done

    for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-green pixel-destructive-write; do
        require_lock_claim "$resource"
    done
}

check_file_hash() {
    local label="$1"
    local path="$2"
    local expected="$3"
    local actual

    summary_set "${label}_path" "$path"
    summary_set "${label}_expected_sha256" "$expected"
    if [ ! -f "$path" ]; then
        summary_set "${label}_status" missing
        return 1
    fi
    actual="$(sha256_file "$path")"
    summary_set "${label}_actual_sha256" "$actual"
    if [ "$actual" != "$expected" ]; then
        summary_set "${label}_status" mismatch
        return 1
    fi
    summary_set "${label}_status" pass
    return 0
}

require_command awk
require_command date
require_command mkdir

mkdir -p "$OUTPUT_ROOT"
collision=1
while [ -e "$OUTPUT_DIR" ]; do
    RUN_ID="$STAMP-$collision"
    OUTPUT_DIR="$OUTPUT_ROOT/$RUN_ID"
    SUMMARY_FILE="$OUTPUT_DIR/summary.txt"
    collision=$((collision + 1))
done
mkdir -p "$OUTPUT_DIR"
ln -sfn "$RUN_ID" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "run_id=$RUN_ID"
    echo "execute=$EXECUTE"
    echo "attended_hub_ack=$ATTENDED_HUB_ACK"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "qualification_chain_summary=$QUALIFICATION_CHAIN_SUMMARY"
    echo "output_dir=$OUTPUT_DIR"
    echo "board_file=$BOARD_FILE"
    echo "lock_root=$LOCK_ROOT"
} >"$SUMMARY_FILE"

for resource in operator build-machine-adb-server build-machine-fastboot build-machine-usb-p-green powered-hub-keyboard pixel-destructive-write; do
    record_board_claim "$resource"
done
for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-green pixel-destructive-write; do
    record_lock_claim "$resource"
done

GAP_COUNT=0
QUALIFICATION_RESULT=""
if [ -f "$QUALIFICATION_CHAIN_SUMMARY" ]; then
    QUALIFICATION_RESULT="$(summary_value result "$QUALIFICATION_CHAIN_SUMMARY")"
else
    GAP_COUNT=$((GAP_COUNT + 1))
fi
summary_set qualification_result "${QUALIFICATION_RESULT:-missing}"
if [ "$QUALIFICATION_RESULT" != "PASS_QUALIFICATION_SMOKE" ]; then
    GAP_COUNT=$((GAP_COUNT + 1))
fi

for spec in \
    "probe_init_boot:$PROBE_INIT_BOOT_IMAGE:$EXPECTED_PROBE_INIT_BOOT_SHA256" \
    "probe_boot:$PROBE_BOOT_IMAGE:$EXPECTED_PROBE_BOOT_SHA256" \
    "stock_init_boot:$STOCK_INIT_BOOT_IMAGE:$EXPECTED_STOCK_INIT_BOOT_SHA256" \
    "artifact_sha256s:$SHA256SUMS_FILE:$EXPECTED_SHA256SUMS_SHA256"
do
    IFS=: read -r label path expected <<EOF_SPEC
$spec
EOF_SPEC
    if ! check_file_hash "$label" "$path" "$expected"; then
        GAP_COUNT=$((GAP_COUNT + 1))
    fi
done

summary_set gate_gap_count "$GAP_COUNT"

if [ "$GAP_COUNT" -ne 0 ]; then
    summary_set result BLOCKED_GATES_INCOMPLETE
    echo "P-GREEN module/bind audit 018 is blocked; see $SUMMARY_FILE"
    if [ "$EXECUTE" = "yes" ]; then
        exit 2
    fi
    exit 0
fi

if [ "$EXECUTE" != "yes" ]; then
    summary_set result DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
    echo "P-GREEN module/bind audit 018 artifact gates pass; execution still requires P-GREEN board claims, locks, and --attended-hub-ack."
    echo "Saved dry run to: $OUTPUT_DIR"
    exit 0
fi

if [ "$ATTENDED_HUB_ACK" != "yes" ]; then
    summary_set result BLOCKED_ATTENDED_HUB_ACK_MISSING
    echo "ERROR: --execute requires --attended-hub-ack for physical hub/keyboard observation and recovery." >&2
    exit 2
fi

require_command adb
require_command fastboot
require_command tee
require_execute_claims_and_locks

LABEL="p-green-module-bind-audit-018-readonly-run-$RUN_ID"
RUN_SUMMARY="$EXPOSE_BUILD_ROOT/images/$LABEL.summary.txt"
RUN_LOG="$OUTPUT_DIR/module-bind-audit-018.log"
summary_set run_label "$LABEL"
summary_set run_summary "$RUN_SUMMARY"
summary_set run_log "$RUN_LOG"
summary_set result MODULE_BIND_AUDIT_018_RUNNING

ANDROID_SERIAL="$ADB_SERIAL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
PIXEL_SERIAL="$ADB_SERIAL" \
EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
PROBE_LABEL="$LABEL" \
PROBE_INIT_BOOT_IMAGE="$PROBE_INIT_BOOT_IMAGE" \
EXPECTED_PROBE_INIT_BOOT_SHA256="$EXPECTED_PROBE_INIT_BOOT_SHA256" \
PROBE_BOOT_IMAGE="$PROBE_BOOT_IMAGE" \
STOCK_INIT_BOOT_IMAGE="$STOCK_INIT_BOOT_IMAGE" \
SUMMARY_PATH="$RUN_SUMMARY" \
POLL_LOG_PATH="${RUN_SUMMARY%.summary.txt}.poll.txt" \
WAIT_FOR_FASTBOOT_RETURN_SECONDS=1200 \
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS=600 \
USB_POLL_INTERVAL_SECONDS=5 \
METADATA_ACONFIG_PATTERNS='expose-pixel-d4-018-*.txt' \
DURABLE_STAGE0_MARKER_PATH=/metadata/aconfig/expose-pixel-d4-018-module-bind-audit-phase.txt \
"$SCRIPT_DIR/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh" | tee "$RUN_LOG"

summary_set result MODULE_BIND_AUDIT_018_RUN_COMPLETE_REVIEW_REQUIRED
