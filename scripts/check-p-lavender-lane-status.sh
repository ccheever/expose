#!/bin/bash
# Expose OS - read-only P-LAVENDER lane status checker
# @ref LLP 0134#p-lavender - Lavender's stallion gates must stay explicit and serial-pinned.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-lavender-lane-status.sh [--status-file PATH]

Runs read-only/dry-run P-LAVENDER gate checks and writes a key=value status
file. This script does not run adb shell, reboot, flash, or start a phone
probe.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-LAVENDER serial 5B281JEA315841.
  D6_MANIFEST_FILE                   Defaults to P-LAVENDER claimed-run template.
  D6_ROOTFS_BUNDLE                   Defaults to reviewed P-LAVENDER rootfs bundle.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10a/p-lavender-status"
STATUS_FILE=""

P_LAVENDER_SERIAL="5B281JEA315841"
ADB_SERIAL="${ANDROID_SERIAL:-$P_LAVENDER_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-stallion}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-stallion}"
D6_MANIFEST_FILE="${D6_MANIFEST_FILE:-$REPO_ROOT/docs/d6-fleet/templates/p-lavender-d6-claimed-run.manifest.template}"
D6_ROOTFS_BUNDLE="${D6_ROOTFS_BUNDLE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10a/d6-rootfs-bundles/20260504T030822Z-p-lavender-d6-metadata-rootfs-source-doc-pin-001}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            if [ "$#" -lt 2 ]; then
                echo "ERROR: --status-file requires a path." >&2
                usage
                exit 1
            fi
            STATUS_FILE="$2"
            shift 2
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

if [ "$ADB_SERIAL" != "$P_LAVENDER_SERIAL" ] || [ "$FASTBOOT_SERIAL" != "$P_LAVENDER_SERIAL" ]; then
    echo "ERROR: P-LAVENDER status checks must pin both transports to $P_LAVENDER_SERIAL." >&2
    echo "ANDROID_SERIAL=$ADB_SERIAL FASTBOOT_SERIAL=$FASTBOOT_SERIAL" >&2
    exit 1
fi

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-lavender-status-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

write_status() {
    printf '%s=%s\n' "$1" "$2" >>"$STATUS_FILE"
}

run_capture() {
    local label="$1"
    shift
    local log="$LOG_DIR/$label.log"

    set +e
    "$@" >"$log" 2>&1
    local rc=$?
    set -e
    write_status "${label}_exit_code" "$rc"
    write_status "${label}_log" "$log"
    return 0
}

latest_summary() {
    readlink -f "$1/latest/summary.txt" 2>/dev/null || true
}

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status android_serial "$ADB_SERIAL"
write_status fastboot_serial "$FASTBOOT_SERIAL"
write_status expected_adb_product "$EXPECTED_ADB_PRODUCT"
write_status expected_fastboot_product "$EXPECTED_FASTBOOT_PRODUCT"
write_status d6_manifest_file "$D6_MANIFEST_FILE"
write_status d6_rootfs_bundle "$D6_ROOTFS_BUNDLE"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"

PRIOR_QUAL_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10a/p-lavender-qualification-chain-runs")"
PRIOR_QUAL_RESULT=""
if [ -f "$PRIOR_QUAL_SUMMARY" ]; then
    PRIOR_QUAL_RESULT="$(summary_value result "$PRIOR_QUAL_SUMMARY")"
fi
write_status prior_qualification_summary "${PRIOR_QUAL_SUMMARY:-missing}"
write_status prior_qualification_result "${PRIOR_QUAL_RESULT:-missing}"

run_capture recapture_dry_run env \
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    "$SCRIPT_DIR/recapture-p-lavender-post-restore-state.sh"

RECAPTURE_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10a/post-restore-recapture-runs")"
RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_SUMMARY")"
write_status recapture_summary "$RECAPTURE_SUMMARY"
write_status recapture_result "${RECAPTURE_RESULT:-missing}"
write_status recapture_adb_state "$(summary_value adb_state "$RECAPTURE_SUMMARY")"
write_status recapture_fastboot_present "$(summary_value fastboot_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_present "$(summary_value usb_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_sysfs_first_line "$(summary_value usb_sysfs_first_line "$RECAPTURE_SUMMARY")"

QUALIFICATION_SUMMARY="$PRIOR_QUAL_SUMMARY"
QUALIFICATION_RESULT="$PRIOR_QUAL_RESULT"
if [ "$PRIOR_QUAL_RESULT" != "PASS_QUALIFICATION_SMOKE" ]; then
    run_capture qualification_chain_dry_run env \
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
        "$SCRIPT_DIR/run-p-lavender-postrestore-qualification-chain.sh"
    QUALIFICATION_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10a/p-lavender-qualification-chain-runs")"
    QUALIFICATION_RESULT="$(summary_value result "$QUALIFICATION_SUMMARY")"
else
    write_status qualification_chain_dry_run_exit_code skipped_existing_pass
fi
write_status qualification_summary "${QUALIFICATION_SUMMARY:-missing}"
write_status qualification_result "${QUALIFICATION_RESULT:-missing}"
write_status qualification_probe_boot_image_result "$(summary_value probe_boot_image_result "$QUALIFICATION_SUMMARY")"
write_status qualification_probe_init_boot_image_result "$(summary_value probe_init_boot_image_result "$QUALIFICATION_SUMMARY")"
write_status qualification_stock_init_boot_image_result "$(summary_value stock_init_boot_image_result "$QUALIFICATION_SUMMARY")"

run_capture d6_audit env \
    EXPECTED_LANE=P-LAVENDER \
    EXPECTED_SERIAL="$P_LAVENDER_SERIAL" \
    EXPECTED_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    "$SCRIPT_DIR/audit-p-lavender-d6-completion.sh" \
    --manifest "$D6_MANIFEST_FILE" \
    --rootfs-bundle "$D6_ROOTFS_BUNDLE"
D6_AUDIT_LOG="$(summary_value d6_audit_log "$STATUS_FILE")"
write_status d6_audit_result "$(summary_value audit_result "$D6_AUDIT_LOG")"
write_status d6_audit_pass_count "$(summary_value pass_count "$D6_AUDIT_LOG")"
write_status d6_audit_gap_count "$(summary_value gap_count "$D6_AUDIT_LOG")"

LANE_STATUS="UNKNOWN"
EXIT_STATUS=3
NEXT_OPERATOR_ACTION="none"
case "$RECAPTURE_RESULT" in
    DRY_RUN_ADB_READY)
        if [ "$QUALIFICATION_RESULT" = "PASS_QUALIFICATION_SMOKE" ]; then
            LANE_STATUS="QUALIFICATION_SMOKE_PASSED_READY_FOR_NEXT_D6_GATE"
            EXIT_STATUS=0
            NEXT_OPERATOR_ACTION="none"
        else
            LANE_STATUS="READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN"
            EXIT_STATUS=0
            NEXT_OPERATOR_ACTION="none"
        fi
        ;;
    DRY_RUN_FASTBOOT_READY)
        LANE_STATUS="READY_FOR_BOOTLOADER_ONLY_RECAPTURE"
        EXIT_STATUS=0
        NEXT_OPERATOR_ACTION="after_bootloader_recapture_enable_adb_for_stock_capture"
        ;;
    DRY_RUN_USB_ONLY)
        LANE_STATUS="BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER"
        EXIT_STATUS=3
        NEXT_OPERATOR_ACTION="enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader"
        ;;
    DRY_RUN_TARGET_ABSENT)
        LANE_STATUS="BLOCKED_TARGET_ABSENT"
        EXIT_STATUS=3
        NEXT_OPERATOR_ACTION="connect_lavender_to_build_machine_or_enter_bootloader"
        ;;
    DRY_RUN_ADB_*)
        LANE_STATUS="BLOCKED_${RECAPTURE_RESULT}"
        EXIT_STATUS=3
        NEXT_OPERATOR_ACTION="authorize_usb_debugging_if_prompt_visible"
        ;;
    PASS_STOCK_AND_BOOTLOADER_RECAPTURED)
        LANE_STATUS="READY_FOR_QUALIFICATION_CHAIN"
        EXIT_STATUS=0
        NEXT_OPERATOR_ACTION="none"
        ;;
    *)
        LANE_STATUS="BLOCKED_UNKNOWN_RECAPTURE_RESULT"
        EXIT_STATUS=3
        NEXT_OPERATOR_ACTION="inspect_status_logs"
        ;;
esac

if [ "$QUALIFICATION_RESULT" = "DRY_RUN_BLOCKED_USB_ONLY" ]; then
    LANE_STATUS="BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER"
    EXIT_STATUS=3
    NEXT_OPERATOR_ACTION="enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader"
fi

write_status lane_status "$LANE_STATUS"
write_status next_operator_action "$NEXT_OPERATOR_ACTION"
write_status exit_status "$EXIT_STATUS"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
exit "$EXIT_STATUS"
