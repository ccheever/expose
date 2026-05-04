#!/bin/bash
# Expose OS - P-GREEN unattended post-restore transport supervisor
# @ref LLP 0134#p-green - Green can advance from MTP-only only after serial-pinned ADB authorization or bootloader transport appears.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/supervise-p-green-postrestore-unattended.sh [options]

Polls the P-GREEN lane status and, with --execute, starts the next allowed
post-restore action as soon as Green becomes reachable:
  - authorized ADB: run the full post-restore recapture + qualification chain;
  - fastboot only: capture the unlocked bootloader state, then keep polling;
  - qualification already passed: stop at the attended MAX77759 gate.

Default behavior is a single dry-run status/action decision. This script does
not run MAX77759, powered-hub, keyboard, or destructive rootfs actions.

Before --execute, the board must claim:
  build-machine-adb-server, build-machine-fastboot, build-machine-usb-p-green.

Options:
  --execute              Permit the supervisor to run the allowed next action.
  --status-root DIR      Directory for supervisor output.
  --interval-seconds N   Seconds between blocked polls. Default: 60.
  --max-iterations N     Number of polls before timeout. Default: 1.
  -h, --help             Show this help.

Environment:
  ANDROID_SERIAL / FASTBOOT_SERIAL   Defaults to P-GREEN serial 63180DLCQ000AN.
  EXPECTED_ADB_PRODUCT               Defaults to mustang.
  EXPECTED_FASTBOOT_PRODUCT          Defaults to mustang.
  EXPOSE_BUILD_ROOT                  Defaults to $HOME/expose-build.
  BOARD_FILE                         Defaults to docs/d6-fleet/board.md.
  LOCK_ROOT                          Defaults to $HOME/.expose/d6-fleet/locks.
  STATUS_CHECK_TIMEOUT_SECONDS       Defaults to 45. Set 0 to disable.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
BOARD_FILE="${BOARD_FILE:-$REPO_ROOT/docs/d6-fleet/board.md}"
LOCK_ROOT="${LOCK_ROOT:-$HOME/.expose/d6-fleet/locks}"
STATUS_CHECK_TIMEOUT_SECONDS="${STATUS_CHECK_TIMEOUT_SECONDS:-45}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor"
INTERVAL_SECONDS=60
MAX_ITERATIONS=1
EXECUTE="no"

P_GREEN_SERIAL="63180DLCQ000AN"
ADB_SERIAL="${ANDROID_SERIAL:-$P_GREEN_SERIAL}"
FASTBOOT_SERIAL="${FASTBOOT_SERIAL:-$ADB_SERIAL}"
EXPECTED_ADB_PRODUCT="${EXPECTED_ADB_PRODUCT:-mustang}"
EXPECTED_FASTBOOT_PRODUCT="${EXPECTED_FASTBOOT_PRODUCT:-mustang}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --execute)
            EXECUTE="yes"
            shift
            ;;
        --status-root)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-root requires a value." >&2; exit 2; }
            STATUS_ROOT="$2"
            shift 2
            ;;
        --interval-seconds)
            [ "$#" -ge 2 ] || { echo "ERROR: --interval-seconds requires a value." >&2; exit 2; }
            INTERVAL_SECONDS="$2"
            shift 2
            ;;
        --max-iterations)
            [ "$#" -ge 2 ] || { echo "ERROR: --max-iterations requires a value." >&2; exit 2; }
            MAX_ITERATIONS="$2"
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

case "$INTERVAL_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: --interval-seconds must be a non-negative integer." >&2
        exit 2
        ;;
esac

case "$MAX_ITERATIONS" in
    ''|*[!0-9]*)
        echo "ERROR: --max-iterations must be a positive integer." >&2
        exit 2
        ;;
esac

if [ "$MAX_ITERATIONS" -le 0 ]; then
    echo "ERROR: --max-iterations must be greater than zero." >&2
    exit 2
fi

case "$STATUS_CHECK_TIMEOUT_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: STATUS_CHECK_TIMEOUT_SECONDS must be a non-negative integer." >&2
        exit 2
        ;;
esac

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        echo "ERROR: Missing required command: $1" >&2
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

latest_summary() {
    readlink -f "$1/latest/summary.txt" 2>/dev/null || true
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

require_board_claim() {
    local resource="$1"
    local lane

    if [ ! -f "$BOARD_FILE" ]; then
        echo "ERROR: Board file not found: $BOARD_FILE" >&2
        exit 2
    fi

    lane="$(board_claim_lane "$resource")"
    if [ "$lane" != "P-GREEN" ]; then
        echo "ERROR: --execute requires board claim $resource -> P-GREEN; got '${lane:-missing}'." >&2
        exit 2
    fi
}

require_lock_claim() {
    local resource="$1"
    local owner_file="$LOCK_ROOT/$resource.lock/owner"
    local lane

    if [ ! -f "$owner_file" ]; then
        echo "ERROR: --execute requires lock owner file: $owner_file" >&2
        exit 2
    fi

    lane="$(awk -F= '$1 == "lane" { print $2; exit }' "$owner_file" | trim)"
    if [ "$lane" != "P-GREEN" ]; then
        echo "ERROR: --execute requires lock $resource -> P-GREEN; got '${lane:-missing}'." >&2
        exit 2
    fi
}

require_execute_claims_and_locks() {
    local resource

    for resource in build-machine-adb-server build-machine-fastboot build-machine-usb-p-green; do
        require_board_claim "$resource"
        require_lock_claim "$resource"
    done
}

write_progress() {
    local progress_tmp="$PROGRESS_FILE.tmp"

    {
        echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        echo "supervisor_started_utc=$STAMP"
        echo "execute=$EXECUTE"
        echo "status_root=$STATUS_ROOT"
        echo "run_dir=$RUN_DIR"
        echo "iteration=$iteration"
        echo "status_check_timeout_seconds=$STATUS_CHECK_TIMEOUT_SECONDS"
        echo "checker_rc=$checker_rc"
        echo "lane_status=${lane_status:-missing}"
        echo "recapture_result=${recapture_result:-missing}"
        echo "qualification_result=${qualification_result:-missing}"
        echo "max77759_result=${max77759_result:-missing}"
        echo "d6_audit_result=${d6_audit_result:-missing}"
        echo "d6_audit_gap_count=${d6_audit_gap_count:-missing}"
        echo "later_destructive_capsule_present=${later_destructive_capsule_present:-missing}"
        echo "pixel_d6_payload_rc_present=${pixel_d6_payload_rc_present:-missing}"
        echo "rootfs_target_signed_off=${rootfs_target_signed_off:-missing}"
        echo "first_destructive_recovery_recorded=${first_destructive_recovery_recorded:-missing}"
        echo "next_operator_action=${next_operator_action:-missing}"
        echo "last_action=${last_action:-none}"
        echo "last_action_result=${last_action_result:-none}"
        echo "status_file=${status_file:-missing}"
        echo "log_file=${log_file:-missing}"
    } >"$progress_tmp"
    mv "$progress_tmp" "$PROGRESS_FILE"
}

run_status_check() {
    status_file="$RUN_DIR/p-green-status-$iter_stamp.txt"
    log_file="$RUN_DIR/p-green-status-$iter_stamp.log"

    set +e
    if [ "$STATUS_CHECK_TIMEOUT_SECONDS" -gt 0 ] && command -v timeout >/dev/null 2>&1; then
        timeout "$STATUS_CHECK_TIMEOUT_SECONDS" env \
            ANDROID_SERIAL="$ADB_SERIAL" \
            FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
            EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
            EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
            "$SCRIPT_DIR/check-p-green-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
        checker_rc=$?
    else
        ANDROID_SERIAL="$ADB_SERIAL" \
        FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
        EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
        EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
        "$SCRIPT_DIR/check-p-green-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
        checker_rc=$?
    fi
    set -e

    if [ "$checker_rc" -eq 124 ]; then
        lane_status=STATUS_CHECK_TIMEOUT
        recapture_result=STATUS_CHECK_TIMEOUT
        qualification_result=STATUS_CHECK_TIMEOUT
        max77759_result=STATUS_CHECK_TIMEOUT
        d6_audit_result=STATUS_CHECK_TIMEOUT
        d6_audit_gap_count=missing
        later_destructive_capsule_present=missing
        pixel_d6_payload_rc_present=missing
        rootfs_target_signed_off=missing
        first_destructive_recovery_recorded=missing
        next_operator_action=wait_for_next_supervisor_poll
    elif [ -f "$status_file" ]; then
        lane_status="$(summary_value lane_status "$status_file")"
        recapture_result="$(summary_value recapture_result "$status_file")"
        qualification_result="$(summary_value qualification_result "$status_file")"
        max77759_result="$(summary_value max77759_result "$status_file")"
        d6_audit_result="$(summary_value d6_audit_result "$status_file")"
        d6_audit_gap_count="$(summary_value d6_audit_gap_count "$status_file")"
        later_destructive_capsule_present="$(summary_value later_destructive_capsule_present "$status_file")"
        pixel_d6_payload_rc_present="$(summary_value pixel_d6_payload_rc_present "$status_file")"
        rootfs_target_signed_off="$(summary_value rootfs_target_signed_off "$status_file")"
        first_destructive_recovery_recorded="$(summary_value first_destructive_recovery_recorded "$status_file")"
        next_operator_action="$(summary_value next_operator_action "$status_file")"
    else
        lane_status=missing
        recapture_result=missing
        qualification_result=missing
        max77759_result=missing
        d6_audit_result=missing
        d6_audit_gap_count=missing
        later_destructive_capsule_present=missing
        pixel_d6_payload_rc_present=missing
        rootfs_target_signed_off=missing
        first_destructive_recovery_recorded=missing
        next_operator_action=missing
    fi
}

run_bootloader_recapture() {
    local action_stamp action_log action_summary action_rc

    action_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    action_log="$RUN_DIR/bootloader-recapture-$action_stamp.log"
    last_action=bootloader_recapture_execute

    set +e
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    "$SCRIPT_DIR/recapture-p-green-post-restore-state.sh" --execute --mode bootloader >"$action_log" 2>&1
    action_rc=$?
    set -e

    action_summary="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/post-restore-recapture-runs")"
    last_action_result="$(summary_value result "$action_summary")"
    summary_set action "$last_action"
    summary_set action_log "$action_log"
    summary_set action_exit_code "$action_rc"
    summary_set action_summary "${action_summary:-missing}"
    summary_set action_result "${last_action_result:-missing}"

    if [ "$action_rc" -ne 0 ]; then
        summary_set final_result FAIL_BOOTLOADER_RECAPTURE
        summary_set exit_status 4
        exit 4
    fi

    case "$last_action_result" in
        PASS_BOOTLOADER_RECAPTURED|PASS_BOOTLOADER_ONLY_RECAPTURED)
            return 0
            ;;
        *)
            summary_set final_result "FAIL_BOOTLOADER_RECAPTURE_${last_action_result:-UNKNOWN}"
            summary_set exit_status 4
            exit 4
            ;;
    esac
}

run_qualification_chain() {
    local action_stamp action_log action_summary action_rc

    action_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    action_log="$RUN_DIR/qualification-chain-$action_stamp.log"
    last_action=qualification_chain_execute

    set +e
    ANDROID_SERIAL="$ADB_SERIAL" \
    FASTBOOT_SERIAL="$FASTBOOT_SERIAL" \
    EXPECTED_ADB_PRODUCT="$EXPECTED_ADB_PRODUCT" \
    EXPECTED_FASTBOOT_PRODUCT="$EXPECTED_FASTBOOT_PRODUCT" \
    "$SCRIPT_DIR/run-p-green-postrestore-qualification-chain.sh" --execute >"$action_log" 2>&1
    action_rc=$?
    set -e

    action_summary="$(latest_summary "$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-qualification-chain-runs")"
    last_action_result="$(summary_value result "$action_summary")"
    summary_set action "$last_action"
    summary_set action_log "$action_log"
    summary_set action_exit_code "$action_rc"
    summary_set action_summary "${action_summary:-missing}"
    summary_set action_result "${last_action_result:-missing}"

    if [ "$action_rc" -eq 0 ] && [ "$last_action_result" = "PASS_QUALIFICATION_SMOKE" ]; then
        summary_set final_result PASS_QUALIFICATION_SMOKE
        summary_set exit_status 0
        exit 0
    fi

    summary_set final_result "FAIL_QUALIFICATION_${last_action_result:-UNKNOWN}"
    summary_set exit_status 5
    exit 5
}

require_command adb
require_command fastboot
require_command awk
require_command readlink

if [ "$EXECUTE" = "yes" ]; then
    require_execute_claims_and_locks
fi

RUN_DIR="$STATUS_ROOT/$STAMP"
SUMMARY_FILE="$RUN_DIR/summary.txt"
PROGRESS_FILE="$RUN_DIR/progress.txt"
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$STATUS_ROOT/latest"
ln -sfn "$STAMP/progress.txt" "$STATUS_ROOT/latest-progress.txt"

{
    echo "timestamp_utc=$STAMP"
    echo "execute=$EXECUTE"
    echo "status_root=$STATUS_ROOT"
    echo "run_dir=$RUN_DIR"
    echo "progress_file=$PROGRESS_FILE"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "android_serial=$ADB_SERIAL"
    echo "fastboot_serial=$FASTBOOT_SERIAL"
    echo "expected_adb_product=$EXPECTED_ADB_PRODUCT"
    echo "expected_fastboot_product=$EXPECTED_FASTBOOT_PRODUCT"
    echo "board_file=$BOARD_FILE"
    echo "lock_root=$LOCK_ROOT"
    echo "status_check_timeout_seconds=$STATUS_CHECK_TIMEOUT_SECONDS"
} >"$SUMMARY_FILE"

last_action=none
last_action_result=none
checker_rc=missing
lane_status=missing
recapture_result=missing
qualification_result=missing
max77759_result=missing
d6_audit_result=missing
d6_audit_gap_count=missing
later_destructive_capsule_present=missing
pixel_d6_payload_rc_present=missing
rootfs_target_signed_off=missing
first_destructive_recovery_recorded=missing
next_operator_action=missing
status_file=missing
log_file=missing

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
    iter_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    run_status_check
    write_progress

    printf 'iteration=%s checker_rc=%s lane_status=%s recapture_result=%s qualification_result=%s max77759_result=%s d6_audit_result=%s d6_audit_gap_count=%s next_operator_action=%s action=%s status_file=%s\n' \
        "$iteration" "$checker_rc" "${lane_status:-missing}" "${recapture_result:-missing}" \
        "${qualification_result:-missing}" "${max77759_result:-missing}" \
        "${d6_audit_result:-missing}" "${d6_audit_gap_count:-missing}" \
        "${next_operator_action:-missing}" "$last_action" "$status_file"

    if { [ "$checker_rc" -ne 0 ] && [ "$checker_rc" -ne 124 ]; } ||
        [ -z "$lane_status" ] ||
        [ "$lane_status" = missing ]; then
        summary_set final_result ERROR_STATUS_CHECK
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_status_file "$status_file"
        summary_set final_d6_audit_result "${d6_audit_result:-missing}"
        summary_set final_d6_audit_gap_count "${d6_audit_gap_count:-missing}"
        summary_set final_later_destructive_capsule_present "${later_destructive_capsule_present:-missing}"
        summary_set final_pixel_d6_payload_rc_present "${pixel_d6_payload_rc_present:-missing}"
        summary_set final_rootfs_target_signed_off "${rootfs_target_signed_off:-missing}"
        summary_set final_first_destructive_recovery_recorded "${first_destructive_recovery_recorded:-missing}"
        summary_set exit_status 1
        exit 1
    fi

    case "$lane_status" in
        READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN)
            if [ "$EXECUTE" != "yes" ]; then
            summary_set final_result DRY_RUN_WOULD_RUN_QUALIFICATION_CHAIN
            summary_set final_iteration "$iteration"
            summary_set final_status_file "$status_file"
            summary_set final_d6_audit_result "$d6_audit_result"
            summary_set final_d6_audit_gap_count "$d6_audit_gap_count"
            summary_set final_later_destructive_capsule_present "$later_destructive_capsule_present"
            summary_set final_pixel_d6_payload_rc_present "$pixel_d6_payload_rc_present"
            summary_set final_rootfs_target_signed_off "$rootfs_target_signed_off"
            summary_set final_first_destructive_recovery_recorded "$first_destructive_recovery_recorded"
            summary_set exit_status 0
            exit 0
            fi
            run_qualification_chain
            ;;
        READY_FOR_BOOTLOADER_ONLY_RECAPTURE)
            if [ "$EXECUTE" != "yes" ]; then
            summary_set final_result DRY_RUN_WOULD_RUN_BOOTLOADER_RECAPTURE
            summary_set final_iteration "$iteration"
            summary_set final_status_file "$status_file"
            summary_set final_d6_audit_result "$d6_audit_result"
            summary_set final_d6_audit_gap_count "$d6_audit_gap_count"
            summary_set final_later_destructive_capsule_present "$later_destructive_capsule_present"
            summary_set final_pixel_d6_payload_rc_present "$pixel_d6_payload_rc_present"
            summary_set final_rootfs_target_signed_off "$rootfs_target_signed_off"
            summary_set final_first_destructive_recovery_recorded "$first_destructive_recovery_recorded"
            summary_set exit_status 0
            exit 0
            fi
            run_bootloader_recapture
            write_progress
            ;;
        READY_FOR_MAX77759_ATTENDED_GATE)
            summary_set final_result READY_FOR_MAX77759_ATTENDED_GATE
            summary_set final_iteration "$iteration"
            summary_set final_status_file "$status_file"
            summary_set final_d6_audit_result "$d6_audit_result"
            summary_set final_d6_audit_gap_count "$d6_audit_gap_count"
            summary_set final_later_destructive_capsule_present "$later_destructive_capsule_present"
            summary_set final_pixel_d6_payload_rc_present "$pixel_d6_payload_rc_present"
            summary_set final_rootfs_target_signed_off "$rootfs_target_signed_off"
            summary_set final_first_destructive_recovery_recorded "$first_destructive_recovery_recorded"
            summary_set exit_status 0
            exit 0
            ;;
    esac

    if [ "$iteration" -lt "$MAX_ITERATIONS" ]; then
        sleep "$INTERVAL_SECONDS"
    fi
    iteration=$((iteration + 1))
done

summary_set final_result TIMEOUT_NO_RUNNABLE_TRANSPORT
summary_set final_iteration "$MAX_ITERATIONS"
summary_set final_lane_status "$lane_status"
summary_set final_recapture_result "$recapture_result"
summary_set final_qualification_result "$qualification_result"
summary_set final_max77759_result "$max77759_result"
summary_set final_d6_audit_result "$d6_audit_result"
summary_set final_d6_audit_gap_count "$d6_audit_gap_count"
summary_set final_later_destructive_capsule_present "$later_destructive_capsule_present"
summary_set final_pixel_d6_payload_rc_present "$pixel_d6_payload_rc_present"
summary_set final_rootfs_target_signed_off "$rootfs_target_signed_off"
summary_set final_first_destructive_recovery_recorded "$first_destructive_recovery_recorded"
summary_set final_next_operator_action "$next_operator_action"
summary_set final_status_file "$status_file"
summary_set exit_status 3
exit 3
