#!/bin/bash
# Expose OS - macOS vendor HID control monitor for Nothing stage0 probes
# @ref LLP 0114#m10-same-boot-usb-control-surface - HID is the first macOS class path that matched a stage0 control interface

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
PROBE_LABEL="${PROBE_LABEL:-macos-usb-hid-control}"
VENDOR_ID="${VENDOR_ID:-0x1d6b}"
PRODUCT_ID="${PRODUCT_ID:-0x0106}"
WAIT_SECONDS="${WAIT_SECONDS:-150}"
CAPTURE_SECONDS="${CAPTURE_SECONDS:-45}"
FIRST_COMMAND="${FIRST_COMMAND:-status}"
FIRST_DELAY_SECONDS="${FIRST_DELAY_SECONDS:-1}"
FINAL_COMMAND="${FINAL_COMMAND:-}"
FINAL_DELAY_SECONDS="${FINAL_DELAY_SECONDS:-0}"
OUTPUT_DIR_ARG=""

usage() {
    cat >&2 <<EOF
Usage: $0 [--label LABEL] [--wait-seconds SECONDS] [--capture-seconds SECONDS]
          [--first-command TEXT] [--first-delay SECONDS]
          [--final-command TEXT] [--final-delay SECONDS] [--output-dir DIR]

Waits for the Expose Stage0 vendor-defined HID device, records incoming input
reports, and optionally sends 64-byte output-report commands.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

require_nonnegative_integer() {
    local name="$1"
    local value="$2"

    case "$value" in
        ""|*[!0-9]*)
            echo "ERROR: $name must be a non-negative integer: $value" >&2
            exit 1
            ;;
    esac
}

timestamp_utc() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

stamp_utc() {
    date -u +%Y%m%dT%H%M%SZ
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --label)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            PROBE_LABEL="$1"
            ;;
        --wait-seconds)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            WAIT_SECONDS="$1"
            ;;
        --capture-seconds)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            CAPTURE_SECONDS="$1"
            ;;
        --first-command)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FIRST_COMMAND="$1"
            ;;
        --first-delay)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FIRST_DELAY_SECONDS="$1"
            ;;
        --final-command)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FINAL_COMMAND="$1"
            ;;
        --final-delay)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            FINAL_DELAY_SECONDS="$1"
            ;;
        --output-dir)
            shift
            [ "$#" -gt 0 ] || { usage; exit 1; }
            OUTPUT_DIR_ARG="$1"
            ;;
        --help|-h)
            usage
            exit 0
            ;;
        *)
            echo "ERROR: Unknown argument: $1" >&2
            usage
            exit 1
            ;;
    esac
    shift
done

require_nonnegative_integer WAIT_SECONDS "$WAIT_SECONDS"
require_nonnegative_integer CAPTURE_SECONDS "$CAPTURE_SECONDS"
require_nonnegative_integer FIRST_DELAY_SECONDS "$FIRST_DELAY_SECONDS"
require_nonnegative_integer FINAL_DELAY_SECONDS "$FINAL_DELAY_SECONDS"
require_command clang

if [ "$(uname -s)" != "Darwin" ]; then
    echo "ERROR: HID control monitor requires macOS IOHID" >&2
    exit 1
fi

STAMP="$(stamp_utc)"
if [ -n "$OUTPUT_DIR_ARG" ]; then
    OUTPUT_DIR="$OUTPUT_DIR_ARG"
else
    OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${PROBE_LABEL}"
fi

mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest-host-hid-control"

HELPER="$OUTPUT_DIR/macos-stage0-hid-control"
SOURCE="$REPO_ROOT/src/host/macos-stage0-hid-control.c"

{
    echo "timestamp_utc=$STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "vendor_id=$VENDOR_ID"
    echo "product_id=$PRODUCT_ID"
    echo "wait_seconds=$WAIT_SECONDS"
    echo "capture_seconds=$CAPTURE_SECONDS"
    echo "first_command=$FIRST_COMMAND"
    echo "first_delay_seconds=$FIRST_DELAY_SECONDS"
    echo "final_command=$FINAL_COMMAND"
    echo "final_delay_seconds=$FINAL_DELAY_SECONDS"
    echo "host_kernel=$(uname -srm)"
    echo "source=$SOURCE"
} >"$OUTPUT_DIR/summary.txt"

clang -Wall -Wextra -Werror \
    -framework IOKit \
    -framework CoreFoundation \
    "$SOURCE" \
    -o "$HELPER" \
    >"$OUTPUT_DIR/compile.stdout.txt" 2>"$OUTPUT_DIR/compile.stderr.txt"

set +e
"$HELPER" \
    --vendor-id "$VENDOR_ID" \
    --product-id "$PRODUCT_ID" \
    --wait-seconds "$WAIT_SECONDS" \
    --capture-seconds "$CAPTURE_SECONDS" \
    --first-command "$FIRST_COMMAND" \
    --first-delay "$FIRST_DELAY_SECONDS" \
    --final-command "$FINAL_COMMAND" \
    --final-delay "$FINAL_DELAY_SECONDS" \
    --input-bin "$OUTPUT_DIR/input-reports.bin" \
    >"$OUTPUT_DIR/hid-events.tsv" 2>"$OUTPUT_DIR/hid-stderr.txt"
helper_status=$?
set -e

{
    echo "finished_utc=$(timestamp_utc)"
    echo "helper_status=$helper_status"
    if [ -f "$OUTPUT_DIR/hid-events.tsv" ]; then
        echo "input_report_count=$(grep -c 'event=input_report' "$OUTPUT_DIR/hid-events.tsv" || true)"
        echo "send_report_count=$(grep -c 'event=send_report' "$OUTPUT_DIR/hid-events.tsv" || true)"
        echo "device_found_count=$(grep -c 'event=device_found' "$OUTPUT_DIR/hid-events.tsv" || true)"
    fi
    if [ -f "$OUTPUT_DIR/input-reports.bin" ]; then
        echo "input_report_bytes=$(wc -c <"$OUTPUT_DIR/input-reports.bin" | tr -d ' ')"
    fi
} >>"$OUTPUT_DIR/summary.txt"

echo "Saved host HID control bundle to: $OUTPUT_DIR"
exit "$helper_status"
