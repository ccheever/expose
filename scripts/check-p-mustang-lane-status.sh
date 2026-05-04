#!/bin/bash
# Expose OS - read-only P-MUSTANG lane status checker
# @ref LLP 0134#p-mustang - Porcelain is parked until Green produces reviewed source-backed candidate evidence.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/check-p-mustang-lane-status.sh [--status-file PATH] [--check-device]

Runs read-only/dry-run P-MUSTANG gate checks and writes a key=value status file.
This script does not flash, reboot, or start a phone probe.

Options:
  --status-file PATH   Write status to PATH.
  --check-device       Include serial-pinned read-only P-MUSTANG stock check.
  -h, --help           Show this help.

Environment:
  EXPECTED_SERIAL      Defaults to P-MUSTANG serial 58160DLCQ001ZL.
  EXPOSE_BUILD_ROOT    Defaults to $HOME/expose-build.
  P_GREEN_SUPERVISOR_PROGRESS
                       Optional P-GREEN supervisor progress file.
  P_GREEN_SUPERVISOR_SUMMARY
                       Optional P-GREEN supervisor summary file.
  P_GREEN_SUPERVISOR_MAX_AGE_SECONDS
                       Defaults to 900. Stale progress changes lane status.
  P_GREEN_MAX77759_REVIEW_LOG
                       Optional P-GREEN MAX77759 handoff review output. When
                       unset, the intake checker may use its committed
                       P-MUSTANG review-gate fallback.
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-status"
STATUS_FILE=""
CHECK_DEVICE=no
EXPECTED_SERIAL="${EXPECTED_SERIAL:-58160DLCQ001ZL}"
GREEN_SUPERVISOR_PROGRESS="${P_GREEN_SUPERVISOR_PROGRESS:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest-progress.txt}"
GREEN_SUPERVISOR_SUMMARY="${P_GREEN_SUPERVISOR_SUMMARY:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-postrestore-supervisor/latest/summary.txt}"
GREEN_SUPERVISOR_MAX_AGE_SECONDS="${P_GREEN_SUPERVISOR_MAX_AGE_SECONDS:-900}"
GREEN_MAX77759_REVIEW_LOG_EXPLICIT=no
if [ "${P_GREEN_MAX77759_REVIEW_LOG+x}" = x ]; then
    GREEN_MAX77759_REVIEW_LOG_EXPLICIT=yes
fi
GREEN_MAX77759_REVIEW_LOG="${P_GREEN_MAX77759_REVIEW_LOG:-$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-green-max77759-handoff-runs/latest/review.txt}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-file requires a path." >&2; exit 2; }
            STATUS_FILE="$2"
            shift 2
            ;;
        --check-device)
            CHECK_DEVICE=yes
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

case "$GREEN_SUPERVISOR_MAX_AGE_SECONDS" in
    ''|*[!0-9]*)
        echo "ERROR: P_GREEN_SUPERVISOR_MAX_AGE_SECONDS must be a non-negative integer." >&2
        exit 2
        ;;
esac

if [ -z "$STATUS_FILE" ]; then
    STATUS_FILE="$STATUS_ROOT/p-mustang-status-$STAMP.txt"
fi

STATUS_DIR="$(dirname "$STATUS_FILE")"
LOG_DIR="$STATUS_DIR/logs-$STAMP"
mkdir -p "$LOG_DIR"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_value_or_missing() {
    local value

    value="$(summary_value "$1" "$2")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

is_uint() {
    case "$1" in
        ''|*[!0-9]*) return 1 ;;
        *) return 0 ;;
    esac
}

file_mtime_epoch() {
    stat -Lc %Y "$1" 2>/dev/null || stat -L -f %m "$1" 2>/dev/null || stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || printf 'missing\n'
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

: >"$STATUS_FILE"
write_status timestamp_utc "$STAMP"
write_status expected_serial "$EXPECTED_SERIAL"
write_status check_device "$CHECK_DEVICE"
write_status status_file "$STATUS_FILE"
write_status log_dir "$LOG_DIR"

GREEN_STATUS_FILE="$STATUS_DIR/p-green-status-for-p-mustang-$STAMP.txt"
INTAKE_STATUS_FILE="$STATUS_DIR/p-mustang-intake-$STAMP.txt"

GREEN_STATUS_SOURCE=direct_checker
GREEN_SUPERVISOR_STATUS_FILE=""
GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS=missing
GREEN_SUPERVISOR_FINAL_RESULT=missing
GREEN_SUPERVISOR_EXIT_STATUS=missing
GREEN_SUPERVISOR_ACTION=missing
GREEN_SUPERVISOR_ACTION_RESULT=missing
GREEN_SUPERVISOR_TERMINAL=no
GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH=missing
GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=missing
GREEN_SUPERVISOR_PROGRESS_STALE=missing
if [ -f "$GREEN_SUPERVISOR_SUMMARY" ]; then
    GREEN_SUPERVISOR_FINAL_RESULT="$(summary_value_or_missing final_result "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_EXIT_STATUS="$(summary_value_or_missing exit_status "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_ACTION="$(summary_value_or_missing action "$GREEN_SUPERVISOR_SUMMARY")"
    GREEN_SUPERVISOR_ACTION_RESULT="$(summary_value_or_missing action_result "$GREEN_SUPERVISOR_SUMMARY")"
    if [ "$GREEN_SUPERVISOR_FINAL_RESULT" != missing ]; then
        GREEN_SUPERVISOR_TERMINAL=yes
    fi
fi
if [ -f "$GREEN_SUPERVISOR_PROGRESS" ]; then
    GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH="$(file_mtime_epoch "$GREEN_SUPERVISOR_PROGRESS")"
    if is_uint "$GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH"; then
        NOW_EPOCH="$(date -u +%s)"
        GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=$((NOW_EPOCH - GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH))
        if [ "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS" -lt 0 ]; then
            GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS=0
        fi
        if [ "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS" -gt "$GREEN_SUPERVISOR_MAX_AGE_SECONDS" ]; then
            GREEN_SUPERVISOR_PROGRESS_STALE=yes
        else
            GREEN_SUPERVISOR_PROGRESS_STALE=no
        fi
    else
        GREEN_SUPERVISOR_PROGRESS_STALE=unknown
    fi
    GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS="$(summary_value_or_missing status_check_timeout_seconds "$GREEN_SUPERVISOR_PROGRESS")"
    GREEN_SUPERVISOR_STATUS_FILE="$(summary_value status_file "$GREEN_SUPERVISOR_PROGRESS")"
    if [ -n "$GREEN_SUPERVISOR_STATUS_FILE" ] &&
        [ "$GREEN_SUPERVISOR_STATUS_FILE" != missing ] &&
        [ -f "$GREEN_SUPERVISOR_STATUS_FILE" ]; then
        GREEN_STATUS_FILE="$GREEN_SUPERVISOR_STATUS_FILE"
        GREEN_STATUS_SOURCE=supervisor_latest_progress
        write_status green_lane_status_exit_code "$(summary_value_or_missing checker_rc "$GREEN_SUPERVISOR_PROGRESS")"
        write_status green_lane_status_log "$(summary_value_or_missing log_file "$GREEN_SUPERVISOR_PROGRESS")"
    elif [ -n "$(summary_value lane_status "$GREEN_SUPERVISOR_PROGRESS")" ]; then
        GREEN_STATUS_FILE="$GREEN_SUPERVISOR_PROGRESS"
        GREEN_STATUS_SOURCE=supervisor_latest_progress_progress_only
        write_status green_lane_status_exit_code "$(summary_value_or_missing checker_rc "$GREEN_SUPERVISOR_PROGRESS")"
        write_status green_lane_status_log "$(summary_value_or_missing log_file "$GREEN_SUPERVISOR_PROGRESS")"
    fi
fi

if [ "$GREEN_STATUS_SOURCE" = direct_checker ]; then
    run_capture green_lane_status \
        "$SCRIPT_DIR/check-p-green-lane-status.sh" \
        --status-file "$GREEN_STATUS_FILE"
fi

write_status green_status_file "$GREEN_STATUS_FILE"
write_status green_status_source "$GREEN_STATUS_SOURCE"
write_status green_supervisor_progress "$GREEN_SUPERVISOR_PROGRESS"
write_status green_supervisor_summary "$GREEN_SUPERVISOR_SUMMARY"
write_status green_supervisor_status_file "${GREEN_SUPERVISOR_STATUS_FILE:-missing}"
write_status green_supervisor_status_check_timeout_seconds "$GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS"
write_status green_supervisor_terminal "$GREEN_SUPERVISOR_TERMINAL"
write_status green_supervisor_final_result "$GREEN_SUPERVISOR_FINAL_RESULT"
write_status green_supervisor_exit_status "$GREEN_SUPERVISOR_EXIT_STATUS"
write_status green_supervisor_action "$GREEN_SUPERVISOR_ACTION"
write_status green_supervisor_action_result "$GREEN_SUPERVISOR_ACTION_RESULT"
write_status green_supervisor_max_age_seconds "$GREEN_SUPERVISOR_MAX_AGE_SECONDS"
write_status green_supervisor_progress_mtime_epoch "$GREEN_SUPERVISOR_PROGRESS_MTIME_EPOCH"
write_status green_supervisor_progress_age_seconds "$GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS"
write_status green_supervisor_progress_stale "$GREEN_SUPERVISOR_PROGRESS_STALE"
write_status green_supervisor_iteration "$(summary_value_or_missing iteration "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_supervisor_last_action "$(summary_value_or_missing last_action "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_supervisor_last_action_result "$(summary_value_or_missing last_action_result "$GREEN_SUPERVISOR_PROGRESS")"
write_status green_lane_status "$(summary_value lane_status "$GREEN_STATUS_FILE")"
write_status green_recapture_result "$(summary_value recapture_result "$GREEN_STATUS_FILE")"
write_status green_qualification_result "$(summary_value qualification_result "$GREEN_STATUS_FILE")"
write_status green_max77759_result "$(summary_value max77759_result "$GREEN_STATUS_FILE")"
write_status green_max77759_gate_gap_count "$(summary_value max77759_gate_gap_count "$GREEN_STATUS_FILE")"
write_status green_d6_audit_result "$(summary_value_or_missing d6_audit_result "$GREEN_STATUS_FILE")"
write_status green_d6_audit_gap_count "$(summary_value_or_missing d6_audit_gap_count "$GREEN_STATUS_FILE")"
write_status green_d6_audit_pass_count "$(summary_value_or_missing d6_audit_pass_count "$GREEN_STATUS_FILE")"

GREEN_NEXT_OPERATOR_ACTION="$(summary_value next_operator_action "$GREEN_STATUS_FILE")"
if [ -z "$GREEN_NEXT_OPERATOR_ACTION" ]; then
    GREEN_NEXT_OPERATOR_ACTION=review_green_status_file
    case "$(summary_value lane_status "$GREEN_STATUS_FILE")" in
        BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER)
            GREEN_NEXT_OPERATOR_ACTION=enable_authorize_usb_debugging_or_hold_power_volume_down_for_bootloader
            ;;
        READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN)
            GREEN_NEXT_OPERATOR_ACTION=run_p_green_postrestore_qualification_chain_execute
            ;;
        READY_FOR_BOOTLOADER_ONLY_RECAPTURE)
            GREEN_NEXT_OPERATOR_ACTION=run_p_green_bootloader_recapture_then_authorize_adb
            ;;
        READY_FOR_MAX77759_ATTENDED_GATE)
            GREEN_NEXT_OPERATOR_ACTION=operator_attended_p_green_max77759_handoff_then_board_review
            ;;
        BLOCKED_TARGET_ABSENT)
            GREEN_NEXT_OPERATOR_ACTION=reconnect_green_to_build_machine_or_place_in_bootloader
            ;;
    esac
fi
case "$GREEN_STATUS_SOURCE:$GREEN_SUPERVISOR_PROGRESS_STALE" in
    supervisor_latest_progress*:yes)
        if [ "$GREEN_SUPERVISOR_TERMINAL" != yes ]; then
            GREEN_NEXT_OPERATOR_ACTION=check_or_restart_p_green_supervisor
        fi
        ;;
esac
case "$GREEN_SUPERVISOR_FINAL_RESULT:$GREEN_NEXT_OPERATOR_ACTION" in
    PASS_QUALIFICATION_SMOKE:none|PASS_QUALIFICATION_SMOKE:review_green_status_file|PASS_QUALIFICATION_SMOKE:run_p_green_postrestore_qualification_chain_execute)
        GREEN_NEXT_OPERATOR_ACTION=wait_for_p_green_max77759_attended_gate_or_board_review
        ;;
esac
write_status green_next_operator_action "$GREEN_NEXT_OPERATOR_ACTION"

intake_args=(
    --status-file "$INTAKE_STATUS_FILE"
    --green-status-file "$GREEN_STATUS_FILE"
)
if [ "$GREEN_MAX77759_REVIEW_LOG_EXPLICIT" = yes ]; then
    intake_args+=(--green-max77759-review-log "$GREEN_MAX77759_REVIEW_LOG")
fi
if [ "$CHECK_DEVICE" = yes ]; then
    intake_args+=(--check-device)
fi

run_capture mustang_intake \
    "$SCRIPT_DIR/check-p-mustang-max77759-intake.sh" \
    "${intake_args[@]}"

write_status intake_status_file "$INTAKE_STATUS_FILE"
write_status intake_result "$(summary_value intake_result "$INTAKE_STATUS_FILE")"
write_status intake_gate_result "$(summary_value gate_result "$INTAKE_STATUS_FILE")"
write_status intake_artifact_gaps "$(summary_value artifact_gaps "$INTAKE_STATUS_FILE")"
write_status intake_gap_count "$(summary_value gap_count "$INTAKE_STATUS_FILE")"
write_status intake_pass_count "$(summary_value pass_count "$INTAKE_STATUS_FILE")"
write_status intake_exit_status "$(summary_value exit_status "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_log "$(summary_value green_max77759_review_log "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_requested_log "$(summary_value_or_missing green_max77759_review_requested_log "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_result "$(summary_value green_max77759_review_result "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_pass_count "$(summary_value green_max77759_review_pass_count "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_gap_count "$(summary_value green_max77759_review_gap_count "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_verdict "$(summary_value green_max77759_review_candidate_verdict "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_downstream "$(summary_value green_max77759_review_candidate_downstream "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_hid "$(summary_value green_max77759_review_candidate_hid "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_input "$(summary_value green_max77759_review_candidate_input "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_candidate_usb_comm_true "$(summary_value green_max77759_review_candidate_usb_comm_true "$INTAKE_STATUS_FILE")"
write_status green_max77759_review_passed "$(summary_value green_max77759_review_passed "$INTAKE_STATUS_FILE")"
write_status d6_audit_result "$(summary_value d6_audit_result "$INTAKE_STATUS_FILE")"
write_status d6_audit_gap_count "$(summary_value d6_audit_gap_count "$INTAKE_STATUS_FILE")"
write_status d6_audit_pass_count "$(summary_value d6_audit_pass_count "$INTAKE_STATUS_FILE")"
write_status d6_audit_exit_status "$(summary_value d6_audit_exit_status "$INTAKE_STATUS_FILE")"

GREEN_LANE_STATUS="$(summary_value green_lane_status "$STATUS_FILE")"
INTAKE_RESULT="$(summary_value intake_result "$STATUS_FILE")"
INTAKE_EXIT_STATUS="$(summary_value intake_exit_status "$STATUS_FILE")"

LANE_STATUS=UNKNOWN
EXIT_STATUS=3

case "$INTAKE_RESULT" in
    READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL)
        LANE_STATUS=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL
        EXIT_STATUS=0
        ;;
    ERROR_*)
        LANE_STATUS="$INTAKE_RESULT"
        EXIT_STATUS=1
        ;;
    BLOCKED_NO_READY_GREEN_CANDIDATE)
        case "$GREEN_LANE_STATUS" in
            BLOCKED_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER)
                LANE_STATUS=BLOCKED_WAIT_GREEN_USB_ONLY_ENABLE_ADB_OR_BOOTLOADER
                ;;
            READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_RECAPTURE_AND_QUALIFICATION
                ;;
            READY_FOR_BOOTLOADER_ONLY_RECAPTURE)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_BOOTLOADER_RECAPTURE
                ;;
            READY_FOR_MAX77759_ATTENDED_GATE)
                LANE_STATUS=BLOCKED_GREEN_READY_FOR_MAX77759_ATTENDED_RUN
                ;;
            STATUS_CHECK_TIMEOUT)
                LANE_STATUS=BLOCKED_GREEN_STATUS_CHECK_TIMEOUT
                ;;
            *)
                LANE_STATUS=BLOCKED_NO_READY_GREEN_CANDIDATE
                ;;
        esac
        EXIT_STATUS=3
        ;;
    BLOCKED_GREEN_MAX77759_REVIEW_REQUIRED)
        LANE_STATUS=BLOCKED_GREEN_MAX77759_REVIEW_REQUIRED
        EXIT_STATUS=3
        ;;
    BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE)
        LANE_STATUS=BLOCKED_GREEN_MAX77759_REVIEWED_NEGATIVE
        EXIT_STATUS=3
        ;;
    *)
        if [ "$INTAKE_EXIT_STATUS" = 0 ]; then
            LANE_STATUS=READY_FOR_BOARD_REVIEW_NOT_PHONE_APPROVAL
            EXIT_STATUS=0
        elif [ "$INTAKE_EXIT_STATUS" = 1 ]; then
            LANE_STATUS=ERROR_INTAKE_CHECK
            EXIT_STATUS=1
        else
            LANE_STATUS=BLOCKED_UNKNOWN
            EXIT_STATUS=3
        fi
        ;;
esac

case "$GREEN_SUPERVISOR_FINAL_RESULT" in
    PASS_QUALIFICATION_SMOKE)
        if [ "$LANE_STATUS" = BLOCKED_GREEN_READY_FOR_RECAPTURE_AND_QUALIFICATION ] ||
            [ "$LANE_STATUS" = BLOCKED_NO_READY_GREEN_CANDIDATE ]; then
            LANE_STATUS=BLOCKED_GREEN_QUALIFIED_WAIT_MAX77759
        fi
        ;;
    FAIL_*|ERROR_*)
        LANE_STATUS=BLOCKED_GREEN_SUPERVISOR_FINAL_ERROR
        ;;
esac

case "$GREEN_STATUS_SOURCE:$GREEN_SUPERVISOR_PROGRESS_STALE:$GREEN_SUPERVISOR_TERMINAL" in
    supervisor_latest_progress*:yes:no)
        LANE_STATUS=BLOCKED_GREEN_SUPERVISOR_STALE
        ;;
esac

write_status lane_status "$LANE_STATUS"
write_status exit_status "$EXIT_STATUS"
ln -sfn "$(basename "$STATUS_FILE")" "$STATUS_DIR/latest.txt"

cat "$STATUS_FILE"
exit "$EXIT_STATUS"
