#!/bin/bash
# Expose OS - handle N-SILVER watcher status changes conservatively.
# @ref LLP 0126#build-machine-linux-usb-host - build-machine has multiple phones; phone reads must remain serial-pinned.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/handle-n-silver-status-change-passive-inventory.sh [--output-root DIR]

Runs only after watch-n-silver-cynthion-status.sh reports a status change. It
invokes the serial-pinned passive inventory wrapper only when N-SILVER is
visible on ADB or fastboot. Other status changes are recorded but do not run
phone commands.

Exit status:
  0  Handler completed; passive inventory may have passed.
  3  Transport changed to fastboot-only or still blocked; recorded for review.
  1  Passive inventory failed.
  2  Bad command-line usage.

Environment:
  EXPOSE_BUILD_ROOT          Defaults to $HOME/expose-build.
  N_SILVER_LANE_STATUS      Set by watch-n-silver-cynthion-status.sh.
  N_SILVER_ADB_STATE        Set by watch-n-silver-cynthion-status.sh.
  N_SILVER_FASTBOOT_PRESENT Set by watch-n-silver-cynthion-status.sh.
  N_SILVER_LOWLEVEL_USB_RELEVANT_PRESENT
                             Set by watch-n-silver-cynthion-status.sh.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/n-silver-passive-inventory-trigger"
OUTPUT_DIR=""

while [ "$#" -gt 0 ]; do
    case "$1" in
        --output-root)
            [ "$#" -ge 2 ] || {
                echo "ERROR: --output-root requires a value." >&2
                usage
                exit 2
            }
            OUTPUT_ROOT="$2"
            shift 2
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

OUTPUT_DIR="$OUTPUT_ROOT/$STAMP"
mkdir -p "$OUTPUT_DIR"
SUMMARY_FILE="$OUTPUT_DIR/handler-summary.txt"

LANE_STATUS="${N_SILVER_LANE_STATUS:-missing}"
ADB_STATE="${N_SILVER_ADB_STATE:-missing}"
FASTBOOT_PRESENT="${N_SILVER_FASTBOOT_PRESENT:-missing}"

{
    echo "timestamp_utc=$STAMP"
    echo "output_dir=$OUTPUT_DIR"
    echo "lane_status=$LANE_STATUS"
    echo "silver_adb_state=$ADB_STATE"
    echo "silver_fastboot_present=$FASTBOOT_PRESENT"
    echo "lowlevel_usb_relevant_present=${N_SILVER_LOWLEVEL_USB_RELEVANT_PRESENT:-missing}"
    echo "lowlevel_usb_relevant_first=${N_SILVER_LOWLEVEL_USB_RELEVANT_FIRST:-missing}"
    echo "lowlevel_usb_relevant_log=${N_SILVER_LOWLEVEL_USB_RELEVANT_LOG:-missing}"
    echo "status_file=${N_SILVER_STATUS_FILE:-missing}"
    echo "watch_summary_file=${N_SILVER_SUMMARY_FILE:-missing}"
    echo "watch_progress_file=${N_SILVER_PROGRESS_FILE:-missing}"
} >"$SUMMARY_FILE"

case "$LANE_STATUS" in
    TRANSPORT_ADB_VISIBLE_PASSIVE_INVENTORY_REQUIRED|TRANSPORT_FASTBOOT_VISIBLE_PASSIVE_INVENTORY_REQUIRED)
        ;;
    *)
        {
            echo "result=NO_PASSIVE_INVENTORY_FOR_STATUS"
            echo "next_action=inspect_status_change_before_phone_commands"
            echo "exit_status=3"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 3
        ;;
esac

INVENTORY_DIR="$OUTPUT_DIR/passive-inventory"
INVENTORY_LOG="$OUTPUT_DIR/passive-inventory.log"

set +e
"$SCRIPT_DIR/capture-n-silver-passive-inventory.sh" --output-dir "$INVENTORY_DIR" >"$INVENTORY_LOG" 2>&1
inventory_rc=$?
set -e

{
    echo "passive_inventory_dir=$INVENTORY_DIR"
    echo "passive_inventory_log=$INVENTORY_LOG"
    echo "passive_inventory_rc=$inventory_rc"
} >>"$SUMMARY_FILE"

case "$inventory_rc" in
    0)
        {
            echo "result=PASSIVE_INVENTORY_CAPTURED"
            echo "next_action=record_board_handoff_before_any_phone_run"
            echo "exit_status=0"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 0
        ;;
    4)
        {
            echo "result=FASTBOOT_ONLY_PASSIVE_INVENTORY_CAPTURED"
            echo "next_action=operator_decide_reboot_or_keep_bootloader_visible"
            echo "exit_status=3"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 3
        ;;
    3)
        {
            echo "result=TRANSPORT_LOST_BEFORE_PASSIVE_INVENTORY"
            echo "next_action=continue_read_only_watch"
            echo "exit_status=3"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 3
        ;;
    *)
        {
            echo "result=PASSIVE_INVENTORY_FAILED"
            echo "next_action=inspect_passive_inventory_log"
            echo "exit_status=1"
        } >>"$SUMMARY_FILE"
        cat "$SUMMARY_FILE"
        exit 1
        ;;
esac
