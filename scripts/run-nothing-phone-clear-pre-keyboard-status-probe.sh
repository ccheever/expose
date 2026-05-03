#!/bin/bash
# Expose OS - Clear Nothing temporary D1b/D4 pre-keyboard status probe
# @ref LLP 0120#d1-display-path-decision-all-active-lanes - D1b records phone-side display/console state before classifying the lane
# @ref LLP 0120#d4-usb-host--hid-keyboard - D4 needs a structured status checkpoint before USB keyboard role work

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage:
  scripts/run-nothing-phone-clear-pre-keyboard-status-probe.sh

Builds, then temporarily boots, a Clear/macOS no-handoff stage0 image that:
  - records display nodes, fb/DRM state, tty availability, and USB role paths;
  - returns structured status over the selected same-boot ACM or HID channel;
  - does not switch into USB keyboard/host role.

Important optional environment:
  CHANNEL                 hid or acm. Defaults to hid.
  LABEL                   Artifact label.
  PROBE_TAG               Runtime probe tag.
  BOOT_IMAGE              Existing boot.img to run. If unset, this script builds one.
  BUILD_ONLY              Set to 1 to build but not boot.
  SKIP_HOST_MONITORS      Set to 1 to run only the fastboot boot runner.
  FIRST_COMMAND           Host command sent after ACM/HID opens. Defaults to status. Set empty to disable.
  FINAL_COMMAND           Host command sent after status. Defaults to reboot. Set empty to disable.
  FINAL_DELAY_SECONDS     Delay before FINAL_COMMAND. Defaults to 35.
  STAGE0_DWELL_SECONDS    Stage0 no-handoff poll duration. Defaults to 45.
  STAGE0_PAYLOAD_RC       Optional /expose-tool rc file to package.
  METADATA_ACONFIG_PATTERNS
                          Optional space-separated /metadata/aconfig filename
                          globs for post-return evidence capture.
  NATIVE_INIT_STAGE0_USB_ROLE_FORCE
                          Set to 0 for payloads that own the USB role transition.
                          Defaults to 1 for legacy pre-keyboard status probes.
  NATIVE_INIT_STAGE0_USB_DRIVER_DIAG
                          Defaults to NATIVE_INIT_STAGE0_USB_ROLE_FORCE.
EOF
}

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

timestamp_utc() {
    date -u +%Y-%m-%dT%H:%M:%SZ
}

stamp_utc() {
    date -u +%Y%m%dT%H%M%SZ
}

wait_if_running() {
    local pid="$1"
    local label="$2"
    local status

    if [ -z "$pid" ]; then
        return 0
    fi

    set +e
    wait "$pid"
    status=$?
    set -e
    echo "${label}_status=$status" >>"$RUN_DIR/summary.txt"
}

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
    usage
    exit 0
fi

if [ "$#" -ne 0 ]; then
    usage
    exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
CHANNEL="${CHANNEL:-hid}"
BUILD_ONLY="${BUILD_ONLY:-0}"
SKIP_HOST_MONITORS="${SKIP_HOST_MONITORS:-0}"
HOST_WAIT_SECONDS="${HOST_WAIT_SECONDS:-150}"
HOST_CAPTURE_SECONDS="${HOST_CAPTURE_SECONDS:-70}"
HOST_MONITOR_SECONDS="${HOST_MONITOR_SECONDS:-180}"
FIRST_COMMAND="${FIRST_COMMAND-status}"
FIRST_DELAY_SECONDS="${FIRST_DELAY_SECONDS:-2}"
FINAL_COMMAND="${FINAL_COMMAND-reboot}"
FINAL_DELAY_SECONDS="${FINAL_DELAY_SECONDS:-35}"
WAIT_FOR_HANDOFF_SECONDS="${WAIT_FOR_HANDOFF_SECONDS:-8}"
WAIT_FOR_RETURN_SECONDS="${WAIT_FOR_RETURN_SECONDS:-240}"
STAGE0_DWELL_SECONDS="${STAGE0_DWELL_SECONDS:-45}"
STAGE0_CONTROL_SECONDS="${STAGE0_CONTROL_SECONDS:-8}"
STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS="${STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS:-0}"
STAGE0_USB_ROLE_FORCE_INTERVAL="${STAGE0_USB_ROLE_FORCE_INTERVAL:-5}"
NATIVE_INIT_STAGE0_USB_ROLE_FORCE="${NATIVE_INIT_STAGE0_USB_ROLE_FORCE:-1}"
NATIVE_INIT_STAGE0_USB_DRIVER_DIAG="${NATIVE_INIT_STAGE0_USB_DRIVER_DIAG:-$NATIVE_INIT_STAGE0_USB_ROLE_FORCE}"
METADATA_ACONFIG_PATTERNS="${METADATA_ACONFIG_PATTERNS:-}"
STAGE0_MODULE_LOAD_PASSES="${STAGE0_MODULE_LOAD_PASSES:-4}"
STAGE0_PAYLOAD_RC="${STAGE0_PAYLOAD_RC:-}"
DEFAULT_NOTHING_OTA_PAYLOAD_DIR="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/ota-payload/FroggerPro_B4.1-260323-1635"
EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="${EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE:-}"
EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_MODULE_BASE_DIR="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR:-}"
EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-}"
if [ -z "$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" ] &&
        [ -z "$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" ] &&
        [ -f "$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/vendor_dlkm-extra-module-list.txt" ] &&
        [ -d "$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/vendor_dlkm.erofs/lib/modules" ]; then
    EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/vendor_dlkm-extra-module-list.txt"
    EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/vendor_dlkm.erofs/lib/modules"
    EXPOSE_INIT_EXTRA_MODULE_BASE_DIR="${EXPOSE_INIT_EXTRA_MODULE_BASE_DIR:-/lib/modules}"
fi
if [ -z "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" ] &&
        [ -z "$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" ] &&
        [ -f "$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/modem-extract/adsp-cdsp-firmware-list.txt" ] &&
        [ -d "$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/modem-extract/adsp-cdsp-firmware" ]; then
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/modem-extract/adsp-cdsp-firmware-list.txt"
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="$DEFAULT_NOTHING_OTA_PAYLOAD_DIR/modem-extract/adsp-cdsp-firmware"
    EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR="${EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR:-/lib/firmware}"
fi
TARGET_MARKER_PATH="${TARGET_MARKER_PATH:-/metadata/aconfig/expose-clear-d4-keyboard-hostdiag-live.txt}"
MAKE_JOBS="${MAKE_JOBS:-24}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-${ANDROID_SERIAL:-}}"

case "$CHANNEL" in
    hid|acm)
        ;;
    *)
        echo "ERROR: CHANNEL must be hid or acm: $CHANNEL" >&2
        exit 1
        ;;
esac

LABEL="${LABEL:-bootimg-builtin-native-stage0-d1b-prekeyboard-${CHANNEL}-001-clear}"
PROBE_TAG="${PROBE_TAG:-builtin-native-stage0-d1b-prekeyboard-${CHANNEL}-001}"
PROBE_LABEL="${PROBE_LABEL:-$LABEL}"
BOOT_IMAGE="${BOOT_IMAGE:-}"
RUN_STAMP="$(stamp_utc)"
RUN_DIR="$OUTPUT_ROOT/${RUN_STAMP}-${PROBE_LABEL}-orchestrator"
HOST_USB_MONITOR_PID=""
HOST_CONTROL_PID=""
BOOT_RUNNER_STATUS=""

require_command date
require_command mkdir

mkdir -p "$RUN_DIR"
ln -sfn "$(basename "$RUN_DIR")" "$OUTPUT_ROOT/latest-pre-keyboard-orchestrator"

{
    echo "timestamp_utc=$RUN_STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "channel=$CHANNEL"
    echo "repo_root=$REPO_ROOT"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "build_only=$BUILD_ONLY"
    echo "skip_host_monitors=$SKIP_HOST_MONITORS"
    echo "stage0_dwell_seconds=$STAGE0_DWELL_SECONDS"
    echo "stage0_control_seconds=$STAGE0_CONTROL_SECONDS"
    echo "stage0_payload_dispatch_delay_seconds=$STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS"
    echo "native_init_stage0_usb_role_force=$NATIVE_INIT_STAGE0_USB_ROLE_FORCE"
    echo "native_init_stage0_usb_driver_diag=$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG"
    echo "metadata_aconfig_patterns=$METADATA_ACONFIG_PATTERNS"
    echo "expose_init_extra_module_copy_source=$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE"
    echo "expose_init_extra_module_source_dir=$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR"
    echo "expose_init_extra_firmware_source=$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE"
    echo "expose_init_extra_firmware_source_dir=$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR"
    echo "stage0_payload_rc=$STAGE0_PAYLOAD_RC"
    echo "target_marker_path=$TARGET_MARKER_PATH"
    echo "first_command=$FIRST_COMMAND"
    echo "first_delay_seconds=$FIRST_DELAY_SECONDS"
    echo "final_command=$FINAL_COMMAND"
    echo "final_delay_seconds=$FINAL_DELAY_SECONDS"
} >"$RUN_DIR/summary.txt"

if [ -z "$BOOT_IMAGE" ]; then
    # @ref LLP 0128#progress-note-2026-05-01t2055z-clear-fixed-closure-role-split - Clear
    # USB host candidates need the fixed smp2p/PAS/PMIC GLINK closure before
    # UCSI and DWC3 role work.
    DEFAULT_USB_MODULES=$'smp2p.ko\nsmp2p_sleepstate.ko\nqcom_q6v5_pas.ko\nqti_pmic_glink.ko\nucsi_qti_glink.ko\nqti_battery_debug.ko\nqti_battery_charger.ko\ncharger-ulog-glink.ko\nqti-glink-adc.ko\npmic-glink-debug.ko\neud.ko\nwcd_usbss_i2c.ko\nrepeater.ko\ndwc3-msm.ko\nphy-msm-m31-eusb2.ko\nphy-msm-snps-eusb2.ko\nphy-msm-ssusb-qmp.ko\nrepeater-qti-pmic-eusb2.ko\nfsa4480-i2c.ko\naltmode-glink.ko\nxhci-sideband.ko\nusb_f_gsi.ko\nusb_f_cdev.ko\nusb_f_qdss.ko'
    BOOT_CMDLINE_APPEND="${BOOT_CMDLINE_APPEND:-rdinit=/expose-init init=/expose-init expose.probe=$PROBE_TAG panic=30 ramoops.mem_address=0xaffbff000 ramoops.mem_size=0x400000 ramoops.record_size=0 ramoops.console_size=0x200000 ramoops.pmsg_size=0x200000 ramoops.ftrace_size=0 ramoops.mem_type=2}"

    echo "Building pre-keyboard status boot image"
    LABEL="$LABEL" \
    PROBE_TAG="$PROBE_TAG" \
    NATIVE_INIT_STAGE0_POLL_NO_HANDOFF=1 \
    NATIVE_INIT_STAGE0_EXIT_BOOTLOADER=1 \
    NATIVE_INIT_STAGE0_DURABLE_EVIDENCE=1 \
    NATIVE_INIT_STAGE0_PMSG_EVIDENCE=1 \
    NATIVE_INIT_STAGE0_EXPLICIT_DEV=1 \
    NATIVE_INIT_STAGE0_LOAD_VENDOR_MODULES=1 \
    NATIVE_INIT_STAGE0_STORAGE_PROBE=1 \
    NATIVE_INIT_STAGE0_CONTROL_PLANE=1 \
    NATIVE_INIT_STAGE0_USB_CONTROL=1 \
    NATIVE_INIT_STAGE0_USB_CONTROL_BIND=1 \
    NATIVE_INIT_STAGE0_USB_GADGET_HID="$([ "$CHANNEL" = "hid" ] && echo 1 || echo 0)" \
    NATIVE_INIT_STAGE0_USB_ROLE_FORCE="$NATIVE_INIT_STAGE0_USB_ROLE_FORCE" \
    NATIVE_INIT_STAGE0_USB_DRIVER_DIAG="$NATIVE_INIT_STAGE0_USB_DRIVER_DIAG" \
    NATIVE_INIT_STAGE0_PRE_KEYBOARD_STATUS=1 \
    NATIVE_INIT_STAGE0_PAYLOAD=1 \
    VENDOR_MODULE_EXPAND_DEPS=1 \
    VENDOR_MODULE_EXTRA_LOAD_ENTRIES="${VENDOR_MODULE_EXTRA_LOAD_ENTRIES:-$DEFAULT_USB_MODULES}" \
    EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE="$EXPOSE_INIT_EXTRA_MODULE_COPY_SOURCE" \
    EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR="$EXPOSE_INIT_EXTRA_MODULE_SOURCE_DIR" \
    EXPOSE_INIT_EXTRA_MODULE_BASE_DIR="$EXPOSE_INIT_EXTRA_MODULE_BASE_DIR" \
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE="$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE" \
    EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR="$EXPOSE_INIT_EXTRA_FIRMWARE_SOURCE_DIR" \
    EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR="$EXPOSE_INIT_EXTRA_FIRMWARE_BASE_DIR" \
    STAGE0_MODULE_LOAD_PASSES="$STAGE0_MODULE_LOAD_PASSES" \
    STAGE0_CONTROL_SECONDS="$STAGE0_CONTROL_SECONDS" \
    STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS="$STAGE0_PAYLOAD_DISPATCH_DELAY_SECONDS" \
    STAGE0_DWELL_SECONDS="$STAGE0_DWELL_SECONDS" \
    STAGE0_PAYLOAD_RC="$STAGE0_PAYLOAD_RC" \
    STAGE0_USB_ROLE_FORCE_INTERVAL="$STAGE0_USB_ROLE_FORCE_INTERVAL" \
    KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-expose-d1b-prekbd}" \
    MAKE_JOBS="$MAKE_JOBS" \
    BOOT_CMDLINE_APPEND="$BOOT_CMDLINE_APPEND" \
    "$SCRIPT_DIR/build-nothing-phone-builtin-initramfs-boot-probe.sh" \
        >"$RUN_DIR/build.stdout.txt" 2>"$RUN_DIR/build.stderr.txt"

    BOOT_IMAGE="$EXPOSE_BUILD_ROOT/probes/nothing-4a-pro/$LABEL/boot.img"
fi

echo "boot_image=$BOOT_IMAGE" >>"$RUN_DIR/summary.txt"
if [ ! -f "$BOOT_IMAGE" ]; then
    echo "ERROR: Boot image not found: $BOOT_IMAGE" >&2
    exit 1
fi

if [ "$BUILD_ONLY" = "1" ]; then
    echo "result=build_only" >>"$RUN_DIR/summary.txt"
    echo "Built boot image: $BOOT_IMAGE"
    exit 0
fi

require_command adb
require_command fastboot

if [ "$SKIP_HOST_MONITORS" != "1" ]; then
    if [ "$(uname -s)" = "Darwin" ]; then
        "$SCRIPT_DIR/monitor-macos-usb-enumeration.sh" \
            --label "$PROBE_LABEL-host-usb-monitor" \
            --seconds "$HOST_MONITOR_SECONDS" \
            --output-dir "$RUN_DIR/host-usb-monitor" \
            >"$RUN_DIR/host-usb-monitor.stdout.txt" 2>"$RUN_DIR/host-usb-monitor.stderr.txt" &
        HOST_USB_MONITOR_PID="$!"
        echo "host_usb_monitor_pid=$HOST_USB_MONITOR_PID" >>"$RUN_DIR/summary.txt"

        if [ "$CHANNEL" = "hid" ]; then
            "$SCRIPT_DIR/monitor-macos-usb-hid-control.sh" \
                --label "$PROBE_LABEL-host-hid-control" \
                --wait-seconds "$HOST_WAIT_SECONDS" \
                --capture-seconds "$HOST_CAPTURE_SECONDS" \
                --first-command "$FIRST_COMMAND" \
                --first-delay "$FIRST_DELAY_SECONDS" \
                --final-command "$FINAL_COMMAND" \
                --final-delay "$FINAL_DELAY_SECONDS" \
                --output-dir "$RUN_DIR/host-hid-control" \
                >"$RUN_DIR/host-hid-control.stdout.txt" 2>"$RUN_DIR/host-hid-control.stderr.txt" &
            HOST_CONTROL_PID="$!"
            echo "host_control_pid=$HOST_CONTROL_PID" >>"$RUN_DIR/summary.txt"
        else
            "$SCRIPT_DIR/monitor-macos-usb-serial-console.sh" \
                --label "$PROBE_LABEL-host-serial-console" \
                --open-timeout "$HOST_WAIT_SECONDS" \
                --capture-seconds "$HOST_CAPTURE_SECONDS" \
                --first-write "$FIRST_COMMAND" \
                --first-write-delay "$FIRST_DELAY_SECONDS" \
                --final-write "$FINAL_COMMAND" \
                --final-write-delay "$FINAL_DELAY_SECONDS" \
                --output-dir "$RUN_DIR/host-serial-console" \
                >"$RUN_DIR/host-serial-console.stdout.txt" 2>"$RUN_DIR/host-serial-console.stderr.txt" &
            HOST_CONTROL_PID="$!"
            echo "host_control_pid=$HOST_CONTROL_PID" >>"$RUN_DIR/summary.txt"
        fi
        sleep 3
    else
        echo "host_monitors_skipped=non_darwin" >>"$RUN_DIR/summary.txt"
    fi
fi

echo "Temporarily booting pre-keyboard status image"
set +e
BOOT_IMAGE="$BOOT_IMAGE" \
PROBE_LABEL="$PROBE_LABEL" \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
ANDROID_SERIAL="${ANDROID_SERIAL:-}" \
TARGET_MARKER_PATH="$TARGET_MARKER_PATH" \
METADATA_ACONFIG_PATTERNS="$METADATA_ACONFIG_PATTERNS" \
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}" \
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-FroggerPro}" \
WAIT_FOR_HANDOFF_SECONDS="$WAIT_FOR_HANDOFF_SECONDS" \
WAIT_FOR_RETURN_SECONDS="$WAIT_FOR_RETURN_SECONDS" \
"$SCRIPT_DIR/run-nothing-phone-boot-probe.sh" \
    >"$RUN_DIR/boot-runner.stdout.txt" 2>"$RUN_DIR/boot-runner.stderr.txt"
BOOT_RUNNER_STATUS=$?
set -e
echo "boot_runner_status=$BOOT_RUNNER_STATUS" >>"$RUN_DIR/summary.txt"

wait_if_running "$HOST_CONTROL_PID" "host_control"
wait_if_running "$HOST_USB_MONITOR_PID" "host_usb_monitor"

{
    echo "finished_utc=$(timestamp_utc)"
    echo "result=done"
    echo "boot_runner_status=$BOOT_RUNNER_STATUS"
} >>"$RUN_DIR/summary.txt"

echo "Saved pre-keyboard orchestrator bundle to: $RUN_DIR"
exit "$BOOT_RUNNER_STATUS"
