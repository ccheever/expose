#!/bin/bash
# Expose OS - guarded P-GREEN MAX77759 USB data-switch handoff runner
# @ref LLP 0134#p-green - Green takes risky Pixel USB variables only after restore recaptures and qualification.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/run-p-green-max77759-handoff.sh [--execute] [--attended-hub-ack]

Default behavior is a dry-run gate check. The phone run requires both:
  --execute
  --attended-hub-ack

The acknowledgement means an operator is present to move Green from the
build-machine USB cable to the powered hub/keyboard during the payload switch
window, and to recover with buttons if automatic fastboot return fails.

This script does not replace D6 board claims. Before execution, claim:
  operator, build-machine-adb-server, build-machine-fastboot,
  build-machine-usb-p-green, powered-hub-keyboard.

Environment:
  QUALIFICATION_CHAIN_SUMMARY   Defaults to latest P-GREEN qualification-chain summary.
  ANDROID_SERIAL                Defaults to 63180DLCQ000AN.
  FASTBOOT_SERIAL               Defaults to ANDROID_SERIAL.
  EXPOSE_BUILD_ROOT             Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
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
    QUALIFICATION_CHAIN_SUMMARY="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs/latest/summary.txt" 2>/dev/null || true)"
fi

PROBE_INIT_BOOT_IMAGE="${PROBE_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/images/p-green-max77759-usbsw-rootdiag-001-attended-wait/init_boot.img}"
EXPECTED_PROBE_INIT_BOOT_SHA256="${EXPECTED_PROBE_INIT_BOOT_SHA256:-e49ff8b201c199c0a8c1d3ec95ad343380a083c2b4bd71d95a33bf769badf8d0}"
PROBE_BOOT_IMAGE="${PROBE_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/probe-images/p-green-max77759-usbsw-builtin-initramfs-pmsg-poll-handoff-001/boot.img}"
EXPECTED_PROBE_BOOT_SHA256="${EXPECTED_PROBE_BOOT_SHA256:-2ba1d2acdd8f6493ba442135bce033845bfc361d8e9d889c0f76326a1b946749}"
STOCK_INIT_BOOT_IMAGE="${STOCK_INIT_BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/factory-images/mustang-cp1a.260405.005-factory-7d9d8273/unpacked/image/init_boot.img}"
EXPECTED_STOCK_INIT_BOOT_SHA256="${EXPECTED_STOCK_INIT_BOOT_SHA256:-65d428ae0f32fe69b43ef52263af5923c9d2dc651fa4b0defc6f878bde342ef7}"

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
            exit 1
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
    sha256sum "$1" | awk '{ print $1 }'
}

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

check_file_hash() {
    local label="$1"
    local path="$2"
    local expected="$3"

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

require_command adb
require_command fastboot
require_command sha256sum

mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "attended_hub_ack=$ATTENDED_HUB_ACK"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "qualification_chain_summary=$QUALIFICATION_CHAIN_SUMMARY"
    echo "output_dir=$OUTPUT_DIR"
} >"$SUMMARY_FILE"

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
    "stock_init_boot:$STOCK_INIT_BOOT_IMAGE:$EXPECTED_STOCK_INIT_BOOT_SHA256"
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
    echo "P-GREEN MAX77759 handoff is blocked; see $SUMMARY_FILE"
    if [ "$EXECUTE" = "yes" ]; then
        exit 2
    fi
    exit 0
fi

if [ "$EXECUTE" != "yes" ]; then
    summary_set result DRY_RUN_READY_FOR_ATTENDED_EXECUTE
    echo "P-GREEN MAX77759 handoff gates pass; rerun with --execute --attended-hub-ack during an attended hub window."
    echo "Saved dry run to: $OUTPUT_DIR"
    exit 0
fi

if [ "$ATTENDED_HUB_ACK" != "yes" ]; then
    summary_set result BLOCKED_ATTENDED_HUB_ACK_MISSING
    echo "ERROR: --execute requires --attended-hub-ack for the physical hub/keyboard move." >&2
    exit 2
fi

LABEL="p-green-max77759-usbsw-rootdiag-001-attended-wait-run-$STAMP"
RUN_SUMMARY="$EXPOSE_BUILD_ROOT/images/$LABEL.summary.txt"
RUN_LOG="$OUTPUT_DIR/max77759-handoff.log"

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
WAIT_FOR_FASTBOOT_RETURN_SECONDS=1500 \
RECOVERY_WATCH_AFTER_TIMEOUT_SECONDS=600 \
USB_POLL_INTERVAL_SECONDS=5 \
METADATA_ACONFIG_PATTERNS='expose-pixel-d4-017-*.txt' \
DURABLE_STAGE0_MARKER_PATH=/metadata/aconfig/expose-pixel-d4-017-marker-done.txt \
"$SCRIPT_DIR/run-pixel-10-pro-xl-d1b-prekeyboard-probe.sh" | tee "$RUN_LOG"

summary_set run_label "$LABEL"
summary_set run_summary "$RUN_SUMMARY"
summary_set run_log "$RUN_LOG"
summary_set result MAX77759_HANDOFF_RUN_COMPLETE_REVIEW_REQUIRED
