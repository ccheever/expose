#!/bin/bash
# Expose OS - Nothing Phone (4a) Pro transient boot probe runner
# @ref LLP 0109#phase-3-transient-probes-only — every reversible Nothing boot probe should capture the same pre/post evidence ladder

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
OUTPUT_ROOT="$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence"
BOOT_IMAGE="${BOOT_IMAGE:-$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/archive/FroggerPro_B4.1-260323-1635/image-boot/boot.img}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-FroggerPro}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-FroggerPro}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-${ANDROID_SERIAL:-}}"
ADB_SERIAL="${ANDROID_SERIAL:-$FASTBOOT_SERIAL}"
WAIT_FOR_RETURN_SECONDS="${WAIT_FOR_RETURN_SECONDS:-180}"
WAIT_FOR_HANDOFF_SECONDS="${WAIT_FOR_HANDOFF_SECONDS:-30}"
TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE="${TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE:-0}"
PROBE_LABEL="${PROBE_LABEL:-stock-boot-control}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUTPUT_DIR="$OUTPUT_ROOT/${STAMP}-${PROBE_LABEL}"
ENABLE_LINUX_ACM_MONITOR="${ENABLE_LINUX_ACM_MONITOR:-0}"
ACM_MONITOR_OUTPUT_DIR="${ACM_MONITOR_OUTPUT_DIR:-$OUTPUT_DIR/acm-monitor}"
ACM_MONITOR_OPEN_TIMEOUT_SECONDS="${ACM_MONITOR_OPEN_TIMEOUT_SECONDS:-$WAIT_FOR_RETURN_SECONDS}"
ACM_MONITOR_CAPTURE_SECONDS="${ACM_MONITOR_CAPTURE_SECONDS:-$WAIT_FOR_RETURN_SECONDS}"
ACM_MONITOR_FIRST_WRITE="${ACM_MONITOR_FIRST_WRITE:-status}"
ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS="${ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS:-2}"
ACM_MONITOR_FINAL_WRITE="${ACM_MONITOR_FINAL_WRITE:-}"
ACM_MONITOR_FINAL_WRITE_DELAY_SECONDS="${ACM_MONITOR_FINAL_WRITE_DELAY_SECONDS:-0}"
METADATA_ACONFIG_PATTERNS="${METADATA_ACONFIG_PATTERNS:-}"
ACM_MONITOR_PID=""

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
        exit 1
    fi
}

trim_cr() {
    tr -d '\r'
}

fastboot_cmd() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot -s "$FASTBOOT_SERIAL" "$@"
    else
        fastboot "$@"
    fi
}

fastboot_has_device() {
    if [ -n "$FASTBOOT_SERIAL" ]; then
        fastboot devices 2>/dev/null | awk '{ print $1 }' | grep -Fx -q "$FASTBOOT_SERIAL"
    else
        fastboot devices 2>/dev/null | grep -q .
    fi
}

adb_cmd() {
    if [ -n "$ADB_SERIAL" ]; then
        adb -s "$ADB_SERIAL" "$@"
    else
        adb "$@"
    fi
}

adb_ready() {
    adb_cmd get-state >/dev/null 2>&1 && adb_cmd shell true >/dev/null 2>&1
}

record_line() {
    printf '%s\n' "$1" | tee -a "$OUTPUT_DIR/summary.txt"
}

append_file_if_present() {
    local key="$1"
    local target="$2"
    if [ -f "$target" ]; then
        record_line "$key=$target"
    fi
}

start_acm_monitor() {
    if [ "$ENABLE_LINUX_ACM_MONITOR" != "1" ]; then
        return 0
    fi

    # @ref LLP 0120#same-boot-evidence-and-control — live ACM catches stage0 state before stock handoff erases it.
    mkdir -p "$(dirname "$ACM_MONITOR_OUTPUT_DIR")"
    "$SCRIPT_DIR/monitor-linux-usb-serial-console.sh" \
        --label "$PROBE_LABEL-acm-monitor" \
        --open-timeout "$ACM_MONITOR_OPEN_TIMEOUT_SECONDS" \
        --capture-seconds "$ACM_MONITOR_CAPTURE_SECONDS" \
        --first-write "$ACM_MONITOR_FIRST_WRITE" \
        --first-write-delay "$ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS" \
        --final-write "$ACM_MONITOR_FINAL_WRITE" \
        --final-write-delay "$ACM_MONITOR_FINAL_WRITE_DELAY_SECONDS" \
        --output-dir "$ACM_MONITOR_OUTPUT_DIR" \
        >"$ACM_MONITOR_OUTPUT_DIR.stdout.txt" \
        2>"$ACM_MONITOR_OUTPUT_DIR.stderr.txt" &
    ACM_MONITOR_PID="$!"

    record_line "acm_monitor_enabled=1"
    record_line "acm_monitor_pid=$ACM_MONITOR_PID"
    record_line "acm_monitor_output_dir=$ACM_MONITOR_OUTPUT_DIR"
    record_line "acm_monitor_stdout=$ACM_MONITOR_OUTPUT_DIR.stdout.txt"
    record_line "acm_monitor_stderr=$ACM_MONITOR_OUTPUT_DIR.stderr.txt"
}

stop_acm_monitor() {
    if [ -z "$ACM_MONITOR_PID" ]; then
        return 0
    fi

    if kill -0 "$ACM_MONITOR_PID" >/dev/null 2>&1; then
        sleep 2
    fi
    if kill -0 "$ACM_MONITOR_PID" >/dev/null 2>&1; then
        kill "$ACM_MONITOR_PID" >/dev/null 2>&1 || true
    fi
    wait "$ACM_MONITOR_PID" >/dev/null 2>&1 || true
    ACM_MONITOR_PID=""

    append_file_if_present "acm_monitor_summary" "$ACM_MONITOR_OUTPUT_DIR/summary.txt"
    append_file_if_present "acm_monitor_serial_read" "$ACM_MONITOR_OUTPUT_DIR/serial-read.txt"
}

cleanup() {
    stop_acm_monitor
}

require_command adb
require_command fastboot
require_command sha256sum

if [ ! -f "$BOOT_IMAGE" ]; then
    echo "ERROR: Boot image not found: $BOOT_IMAGE" >&2
    exit 1
fi

mkdir -p "$OUTPUT_DIR"
ln -sfn "$(basename "$OUTPUT_DIR")" "$OUTPUT_ROOT/latest"

{
    echo "timestamp_utc=$STAMP"
    echo "probe_label=$PROBE_LABEL"
    echo "boot_image=$BOOT_IMAGE"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "wait_for_return_seconds=$WAIT_FOR_RETURN_SECONDS"
    echo "wait_for_handoff_seconds=$WAIT_FOR_HANDOFF_SECONDS"
    echo "tolerate_fastboot_boot_status_read_failure=$TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE"
    echo "enable_linux_acm_monitor=$ENABLE_LINUX_ACM_MONITOR"
    echo "acm_monitor_output_dir=$ACM_MONITOR_OUTPUT_DIR"
    echo "acm_monitor_open_timeout_seconds=$ACM_MONITOR_OPEN_TIMEOUT_SECONDS"
    echo "acm_monitor_capture_seconds=$ACM_MONITOR_CAPTURE_SECONDS"
    echo "acm_monitor_first_write=$ACM_MONITOR_FIRST_WRITE"
    echo "acm_monitor_first_write_delay_seconds=$ACM_MONITOR_FIRST_WRITE_DELAY_SECONDS"
    echo "acm_monitor_final_write=$ACM_MONITOR_FINAL_WRITE"
    echo "acm_monitor_final_write_delay_seconds=$ACM_MONITOR_FINAL_WRITE_DELAY_SECONDS"
    echo "metadata_aconfig_patterns=$METADATA_ACONFIG_PATTERNS"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
} >"$OUTPUT_DIR/summary.txt"

trap cleanup EXIT

sha256sum "$BOOT_IMAGE" >"$OUTPUT_DIR/boot-image.sha256"
ln -sfn "$BOOT_IMAGE" "$OUTPUT_DIR/boot.img"

latest_stock_summary="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/stock-state/latest/summary.txt" 2>/dev/null || true)"
if [ -n "$latest_stock_summary" ] && [ -f "$latest_stock_summary" ]; then
    cp "$latest_stock_summary" "$OUTPUT_DIR/latest-stock-state-summary.txt"
    while IFS= read -r line; do
        case "$line" in
            build_fingerprint=*|bootloader_state=*|slot_suffix=*|bootloader=*)
                record_line "baseline_${line}"
                ;;
        esac
    done <"$latest_stock_summary"
fi

if [ -n "$FASTBOOT_SERIAL" ]; then
    adb_state="$(adb -s "$FASTBOOT_SERIAL" get-state 2>/dev/null | trim_cr || true)"
    record_line "adb_state_before_probe=${adb_state:-}"
fi

echo "Capturing pre-probe bootloader state"
REBOOT_AFTER_CAPTURE=no \
FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
ANDROID_SERIAL="${ANDROID_SERIAL:-}" \
"$SCRIPT_DIR/capture-nothing-phone-bootloader-state.sh" --label "pre-${PROBE_LABEL}-fastboot" \
    >"$OUTPUT_DIR/pre-bootloader-capture.txt" 2>&1
pre_bundle="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/bootloader-state/latest" 2>/dev/null || true)"
append_file_if_present "pre_bootloader_bundle_summary" "$pre_bundle/summary.txt"
record_line "pre_bootloader_bundle=$pre_bundle"

echo "Temporarily booting probe image"
start_acm_monitor
set +e
fastboot_cmd boot "$BOOT_IMAGE" >"$OUTPUT_DIR/fastboot-boot.txt" 2>&1
fastboot_boot_status=$?
set -e
if [ "$fastboot_boot_status" -ne 0 ]; then
    if [ "$TOLERATE_FASTBOOT_BOOT_STATUS_READ_FAILURE" = "1" ] &&
            grep -q "Sending 'boot.img'.*OKAY" "$OUTPUT_DIR/fastboot-boot.txt" &&
            grep -Eq "Status read failed|usb_read failed" "$OUTPUT_DIR/fastboot-boot.txt"; then
        record_line "fastboot_boot_status=$fastboot_boot_status"
        record_line "fastboot_boot_warning=status_read_failed_after_upload"
    else
        record_line "result=fastboot_boot_failed"
        echo "ERROR: fastboot boot failed. See $OUTPUT_DIR/fastboot-boot.txt" >&2
        exit 1
    fi
fi

result_state="unknown"
saw_handoff="no"
handoff_deadline=$((SECONDS + WAIT_FOR_HANDOFF_SECONDS))

while [ "$SECONDS" -lt "$handoff_deadline" ]; do
    if adb_ready; then
        result_state="android"
        saw_handoff="yes"
        break
    fi

    if ! fastboot_has_device; then
        saw_handoff="yes"
        break
    fi

    sleep 1
done

record_line "saw_fastboot_handoff=$saw_handoff"

if [ "$result_state" = "unknown" ] && [ "$saw_handoff" = "no" ] && fastboot_has_device; then
    result_state="fastboot-no-handoff"
fi

if [ "$result_state" = "unknown" ]; then
    deadline=$((SECONDS + WAIT_FOR_RETURN_SECONDS))
    while [ "$SECONDS" -lt "$deadline" ]; do
        if adb_ready; then
            result_state="android"
            break
        fi

        if [ "$saw_handoff" = "yes" ] && fastboot_has_device; then
            result_state="fastboot"
            break
        fi

        sleep 2
    done
fi

record_line "result=$result_state"
stop_acm_monitor

case "$result_state" in
    android)
        echo "Capturing Android-side post-probe evidence"
        ANDROID_SERIAL="${ANDROID_SERIAL:-}" \
        METADATA_ACONFIG_PATTERNS="$METADATA_ACONFIG_PATTERNS" \
        "$SCRIPT_DIR/collect-nothing-phone-probe-evidence.sh" --label "$PROBE_LABEL" \
            >"$OUTPUT_DIR/post-probe-evidence.txt" 2>&1
        post_evidence_bundle="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/probe-evidence/latest" 2>/dev/null || true)"
        append_file_if_present "post_probe_evidence_bundle_summary" "$post_evidence_bundle/summary.txt"
        record_line "post_probe_evidence_bundle=$post_evidence_bundle"

        echo "Capturing post-probe bootloader state"
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        ANDROID_SERIAL="${ANDROID_SERIAL:-}" \
        "$SCRIPT_DIR/capture-nothing-phone-bootloader-state.sh" --label "post-${PROBE_LABEL}-fastboot" \
            >"$OUTPUT_DIR/post-bootloader-capture.txt" 2>&1
        post_bootloader_bundle="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/bootloader-state/latest" 2>/dev/null || true)"
        append_file_if_present "post_bootloader_bundle_summary" "$post_bootloader_bundle/summary.txt"
        record_line "post_bootloader_bundle=$post_bootloader_bundle"
        ;;
    fastboot|fastboot-no-handoff)
        echo "Capturing fastboot-visible post-probe state"
        REBOOT_AFTER_CAPTURE=no \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        ANDROID_SERIAL="${ANDROID_SERIAL:-}" \
        "$SCRIPT_DIR/capture-nothing-phone-bootloader-state.sh" --label "post-${PROBE_LABEL}-fastboot" \
            >"$OUTPUT_DIR/post-bootloader-capture.txt" 2>&1
        post_bootloader_bundle="$(readlink -f "$EXPOSE_BUILD_ROOT/firmware/nothing-4a-pro/bootloader-state/latest" 2>/dev/null || true)"
        append_file_if_present "post_bootloader_bundle_summary" "$post_bootloader_bundle/summary.txt"
        record_line "post_bootloader_bundle=$post_bootloader_bundle"
        echo "Probe returned to fastboot; device left in fastboot for manual review." >&2
        exit 2
        ;;
    *)
        record_line "result_detail=timed_out_waiting_for_android_or_fastboot"
        echo "Probe outcome is ambiguous; device not visible in adb or fastboot within timeout." >&2
        exit 3
        ;;
esac

echo "Saved probe runner bundle to: $OUTPUT_DIR"
