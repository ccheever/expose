#!/bin/bash
# Expose OS - read-only P-GREEN lane status checker
# @ref LLP 0134#p-green - Green's admission/qualification/MAX77759/018 gates must stay explicit and serial-pinned.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-green-lane-status.sh [--status-file PATH]

Runs read-only/dry-run P-GREEN gate checks and writes a key=value status file.
This script does not run adb shell, reboot, flash, or start a phone probe.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-GREEN serial 63180DLCQ000AN.
  D6_MANIFEST_FILE                   Defaults to P-GREEN claimed-run template.
  D6_ROOTFS_BUNDLE                   Defaults to reviewed P-GREEN rootfs bundle.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-status"
STATUS_FILE=""

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"
D6_MANIFEST_FILE="${D6_MANIFEST_FILE:-$REPO_ROOT/docs/d6-fleet/templates/p-green-d6-claimed-run.manifest.template}"
D6_ROOTFS_BUNDLE="${D6_ROOTFS_BUNDLE:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/d6-rootfs-bundles/20260504T012419Z-p-green-d6-metadata-rootfs-audit}"
DESTRUCTIVE_CAPSULE="docs/d6-fleet/runs/20260504T031100Z-p-green-metadata-rootfs-destructive-capsule.md"
PIXEL_D6_PAYLOAD_RC="src/phase0/nothing-builtin-init/payload/expose-drm-pixel-card0-keyboard-shell-d6-metadata-rootfs-target.rc"
ROOTFS_REVIEWER="scripts/review-pixel-d6-metadata-rootfs-bundle.sh"
MODULE_BIND_AUDIT_018_RUNNER="scripts/run-p-green-module-bind-audit-018.sh"
MODULE_BIND_AUDIT_018_REVIEWER="scripts/review-p-green-module-bind-audit-018.sh"
MAX77759_REVIEW_DOC="docs/d6-fleet/runs/20260504T081329Z-p-green-max77759-review-result.md"
ROOTFS_DECISION="docs/pixel-rootfs-target-decision.md"
DECISIONS_FILE="docs/d6-fleet/decisions.md"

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

if [ "$ADB_SERIAL" != "$P_GREEN_SERIAL" ] || [ "$FASTBOOT_SERIAL" != "$P_GREEN_SERIAL" ]; then
    echo "ERROR: P-GREEN status checks must pin both transports to $P_GREEN_SERIAL." >&2
    echo "ANDROID_SERIAL=$ADB_SERIAL FASTBOOT_SERIAL=$FASTBOOT_SERIAL" >&2
    exit 1
fi

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-green-status-$STAMP.txt"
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

path_present() {
    if [ -e "$REPO_ROOT/$1" ]; then
        printf 'yes\n'
    else
        printf 'no\n'
    fi
}

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status android_serial "$ADB_SERIAL"
write_status fastboot_serial "$FASTBOOT_SERIAL"
write_status expected_adb_product "$EXPECTED_ADB_PRODUCT"
write_status expected_fastboot_product "$EXPECTED_FASTBOOT_PRODUCT"
write_status d6_manifest_file "$D6_MANIFEST_FILE"
write_status d6_rootfs_bundle "$D6_ROOTFS_BUNDLE"
write_status later_destructive_capsule "$DESTRUCTIVE_CAPSULE"
write_status later_destructive_capsule_present "$(path_present "$DESTRUCTIVE_CAPSULE")"
write_status pixel_d6_payload_rc "$PIXEL_D6_PAYLOAD_RC"
write_status pixel_d6_payload_rc_present "$(path_present "$PIXEL_D6_PAYLOAD_RC")"
write_status rootfs_reviewer_present "$(path_present "$ROOTFS_REVIEWER")"
write_status module_bind_audit_018_runner "$MODULE_BIND_AUDIT_018_RUNNER"
write_status module_bind_audit_018_runner_present "$(path_present "$MODULE_BIND_AUDIT_018_RUNNER")"
write_status module_bind_audit_018_reviewer "$MODULE_BIND_AUDIT_018_REVIEWER"
write_status module_bind_audit_018_reviewer_present "$(path_present "$MODULE_BIND_AUDIT_018_REVIEWER")"
write_status max77759_review_doc "$MAX77759_REVIEW_DOC"
write_status max77759_review_doc_present "$(path_present "$MAX77759_REVIEW_DOC")"
write_status rootfs_decision "$ROOTFS_DECISION"
write_status rootfs_decision_present "$(path_present "$ROOTFS_DECISION")"
write_status decisions_file "$DECISIONS_FILE"
write_status decisions_file_present "$(path_present "$DECISIONS_FILE")"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"

ROOTFS_SIGNED_OFF=no
if grep -F -q '[x] Charlie has reviewed this doc and recorded approval here.' "$REPO_ROOT/$ROOTFS_DECISION" 2>/dev/null; then
    ROOTFS_SIGNED_OFF=yes
fi
write_status rootfs_target_signed_off "$ROOTFS_SIGNED_OFF"

FIRST_DESTRUCTIVE_UNLOCK=no
if awk -F'|' '
    NR > 2 {
        decision = tolower($3)
        if (decision !~ /^[[:space:]]*no[[:space:]]/ &&
            decision ~ /destructive-write/ &&
            decision ~ /(unlock|recovery|recovered)/ &&
            decision ~ /(approved|clean|recorded|unlocked)/) {
            found = 1
        }
    }
    END { exit found ? 0 : 1 }
' "$REPO_ROOT/$DECISIONS_FILE" 2>/dev/null; then
    FIRST_DESTRUCTIVE_UNLOCK=yes
fi
write_status first_destructive_recovery_recorded "$FIRST_DESTRUCTIVE_UNLOCK"

PRIOR_QUAL_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs")"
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
    "$SCRIPT_DIR/recapture-p-green-post-restore-state.sh"

RECAPTURE_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/post-restore-recapture-runs")"
RECAPTURE_RESULT="$(summary_value result "$RECAPTURE_SUMMARY")"
write_status recapture_summary "$RECAPTURE_SUMMARY"
write_status recapture_result "${RECAPTURE_RESULT:-missing}"
write_status recapture_adb_state "$(summary_value adb_state "$RECAPTURE_SUMMARY")"
write_status recapture_fastboot_present "$(summary_value fastboot_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_present "$(summary_value usb_present "$RECAPTURE_SUMMARY")"
write_status recapture_usb_sysfs_first_line "$(summary_value usb_sysfs_first_line "$RECAPTURE_SUMMARY")"

QUALIFICATION_FOR_MAX="$PRIOR_QUAL_SUMMARY"
QUALIFICATION_RESULT="$PRIOR_QUAL_RESULT"
if [ "$PRIOR_QUAL_RESULT" != "PASS_QUALIFICATION_SMOKE" ]; then
    run_capture qualification_chain_dry_run env \
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
        "$SCRIPT_DIR/run-p-green-postrestore-qualification-chain.sh"
    QUALIFICATION_FOR_MAX="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs")"
    QUALIFICATION_RESULT="$(summary_value result "$QUALIFICATION_FOR_MAX")"
else
    write_status qualification_chain_dry_run_exit_code skipped_existing_pass
fi
write_status qualification_summary "${QUALIFICATION_FOR_MAX:-missing}"
write_status qualification_result "${QUALIFICATION_RESULT:-missing}"

run_capture max77759_handoff_dry_run env \
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    QUALIFICATION_CHAIN_SUMMARY="$QUALIFICATION_FOR_MAX" \
    "$SCRIPT_DIR/run-p-green-max77759-handoff.sh"

MAX_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs")"
write_status max77759_summary "$MAX_SUMMARY"
write_status max77759_result "$(summary_value result "$MAX_SUMMARY")"
write_status max77759_gate_gap_count "$(summary_value gate_gap_count "$MAX_SUMMARY")"
write_status max77759_probe_init_boot_status "$(summary_value probe_init_boot_status "$MAX_SUMMARY")"
write_status max77759_probe_boot_status "$(summary_value probe_boot_status "$MAX_SUMMARY")"
write_status max77759_stock_init_boot_status "$(summary_value stock_init_boot_status "$MAX_SUMMARY")"

MAX77759_REVIEWED_NEGATIVE=no
if grep -F -q 'result=FAIL_MATCHES_BASELINE_SPLIT' "$REPO_ROOT/$MAX77759_REVIEW_DOC" 2>/dev/null; then
    MAX77759_REVIEWED_NEGATIVE=yes
fi
write_status max77759_reviewed_negative "$MAX77759_REVIEWED_NEGATIVE"

if [ -x "$REPO_ROOT/$MODULE_BIND_AUDIT_018_RUNNER" ]; then
    run_capture module_bind_audit_018_dry_run env \
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
        QUALIFICATION_CHAIN_SUMMARY="$QUALIFICATION_FOR_MAX" \
        "$REPO_ROOT/$MODULE_BIND_AUDIT_018_RUNNER"
    MODULE_BIND_SUMMARY="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs")"
else
    write_status module_bind_audit_018_dry_run_exit_code missing_runner
    MODULE_BIND_SUMMARY=""
fi
write_status module_bind_audit_018_summary "${MODULE_BIND_SUMMARY:-missing}"
write_status module_bind_audit_018_result "$(summary_value result "$MODULE_BIND_SUMMARY")"
write_status module_bind_audit_018_gate_gap_count "$(summary_value gate_gap_count "$MODULE_BIND_SUMMARY")"
write_status module_bind_audit_018_probe_init_boot_status "$(summary_value probe_init_boot_status "$MODULE_BIND_SUMMARY")"
write_status module_bind_audit_018_probe_boot_status "$(summary_value probe_boot_status "$MODULE_BIND_SUMMARY")"
write_status module_bind_audit_018_stock_init_boot_status "$(summary_value stock_init_boot_status "$MODULE_BIND_SUMMARY")"

run_capture d6_audit env \
    EXPECTED_LANE=P-GREEN \
    EXPECTED_SERIAL="$P_GREEN_SERIAL" \
    EXPECTED_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    "$SCRIPT_DIR/audit-p-green-d6-completion.sh" \
    --manifest "$D6_MANIFEST_FILE" \
    --rootfs-bundle "$D6_ROOTFS_BUNDLE"
D6_AUDIT_LOG="$(summary_value d6_audit_log "$STATUS_FILE")"
write_status d6_audit_result "$(summary_value audit_result "$D6_AUDIT_LOG")"
write_status d6_audit_pass_count "$(summary_value pass_count "$D6_AUDIT_LOG")"
write_status d6_audit_gap_count "$(summary_value gap_count "$D6_AUDIT_LOG")"

LANE_STATUS="UNKNOWN"
NEXT_OPERATOR_ACTION="none"
case "$RECAPTURE_RESULT" in
    DRY_RUN_ADB_READY)
        if [ "$QUALIFICATION_RESULT" = "PASS_QUALIFICATION_SMOKE" ]; then
            if [ "$MAX77759_REVIEWED_NEGATIVE" = yes ] &&
                [ "$(summary_value result "$MODULE_BIND_SUMMARY")" = "DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE" ]; then
                LANE_STATUS="READY_FOR_MODULE_BIND_AUDIT_018_ATTENDED_GATE"
                NEXT_OPERATOR_ACTION="claim_green_build_machine_operator_hub_locks_then_run_module_bind_audit_018"
            else
                LANE_STATUS="READY_FOR_MAX77759_ATTENDED_GATE"
                NEXT_OPERATOR_ACTION="move_green_to_powered_hub_keyboard_for_attended_max77759"
            fi
        else
            LANE_STATUS="READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN"
        fi
        ;;
    DRY_RUN_FASTBOOT_READY)
        LANE_STATUS="READY_FOR_BOOTLOADER_ONLY_RECAPTURE"
        NEXT_OPERATOR_ACTION="after_bootloader_recapture_return_to_stock_android_and_authorize_adb"
        ;;
    DRY_RUN_USB_ONLY)
        LANE_STATUS="BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER"
        NEXT_OPERATOR_ACTION="enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader"
        ;;
    DRY_RUN_TARGET_ABSENT)
        LANE_STATUS="BLOCKED_TARGET_ABSENT"
        NEXT_OPERATOR_ACTION="connect_green_to_build_machine_or_enter_bootloader"
        ;;
    DRY_RUN_ADB_*)
        LANE_STATUS="BLOCKED_${RECAPTURE_RESULT}"
        NEXT_OPERATOR_ACTION="authorize_usb_debugging_if_prompt_visible"
        ;;
esac

write_status lane_status "$LANE_STATUS"
write_status next_operator_action "$NEXT_OPERATOR_ACTION"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
