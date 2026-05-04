#!/bin/bash
# Expose OS - fixture tests for the P-MUSTANG 018 blocker summarizer.
# @ref LLP 0134#claim-rules - The summarized blocker must distinguish operator, board, and lock gaps.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

assert_eq() {
    local label="$1"
    local expected="$2"
    local actual="$3"

    if [ "$actual" != "$expected" ]; then
        echo "FAIL $label: expected '$expected', got '$actual'" >&2
        exit 1
    fi
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-blocker-summary-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

BLOCKED_STATUS="$TMP_ROOT/blocked.txt"
BLOCKED_SUMMARY="$TMP_ROOT/blocked-summary.txt"
READY_STATUS="$TMP_ROOT/ready.txt"
READY_SUMMARY="$TMP_ROOT/ready-summary.txt"
SOURCE_REF_STATUS="$TMP_ROOT/source-ref.txt"
SOURCE_REF_SUMMARY="$TMP_ROOT/source-ref-summary.txt"

{
    echo "lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY"
    echo "next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018"
    echo "mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE"
    echo "mustang_018_gate_gap_count=0"
    echo "mustang_018_summary_source_ref=fixture-summary-source-ref"
    echo "mustang_018_summary_source_ref_status=fixture"
    echo "mustang_018_source_ref=fixture-source-ref"
    echo "mustang_018_source_ref_status=fixture"
    echo "mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING"
    echo "mustang_018_attended_preflight_gap_count=17"
    echo "mustang_018_attended_preflight_gaps=operator_unavailable,board_operator_lane_-,board_operator_expires_missing,board_powered-hub-keyboard_lane_-,board_powered-hub-keyboard_expires_missing,board_build-machine-adb-server_lane_-,board_build-machine-adb-server_expires_missing,board_build-machine-fastboot_lane_-,board_build-machine-fastboot_expires_missing,board_build-machine-usb-p-mustang_lane_-,board_build-machine-usb-p-mustang_expires_missing,board_pixel-destructive-write_lane_-,board_pixel-destructive-write_expires_missing,lock_build-machine-adb-server_lane_missing,lock_build-machine-fastboot_lane_missing,lock_build-machine-usb-p-mustang_lane_missing,lock_pixel-destructive-write_lane_missing"
    echo "mustang_018_required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "mustang_018_required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "mustang_018_claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh"
    echo "mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh"
    echo "mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh"
    echo "mustang_018_preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE"
    echo "mustang_018_attended_execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute"
    echo "d6_audit_result=FAIL_D6_INCOMPLETE"
    echo "d6_audit_gap_count=29"
    echo "d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback"
    echo "d6_audit_log=/tmp/fixture-d6-audit.txt"
} >"$BLOCKED_STATUS"

"$REPO_ROOT/scripts/summarize-p-mustang-018-blocker.sh" "$BLOCKED_STATUS" >"$BLOCKED_SUMMARY"

assert_eq blocked_result BLOCKED "$(summary_value summary_result "$BLOCKED_SUMMARY")"
assert_eq blocked_phone no "$(summary_value phone_run_authorized "$BLOCKED_SUMMARY")"
assert_eq blocked_operator yes "$(summary_value operator_blocker "$BLOCKED_SUMMARY")"
assert_eq blocked_gate no "$(summary_value gate_blocker "$BLOCKED_SUMMARY")"
assert_eq blocked_summary_source_ref fixture-summary-source-ref "$(summary_value mustang_018_summary_source_ref "$BLOCKED_SUMMARY")"
assert_eq blocked_source_ref fixture-source-ref "$(summary_value mustang_018_source_ref "$BLOCKED_SUMMARY")"
assert_eq blocked_source_ref_blocker no "$(summary_value source_ref_blocker "$BLOCKED_SUMMARY")"
assert_eq blocked_board "operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write" "$(summary_value board_claim_blockers "$BLOCKED_SUMMARY")"
assert_eq blocked_locks "build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write" "$(summary_value lock_blockers "$BLOCKED_SUMMARY")"
assert_eq blocked_count 3 "$(summary_value blocker_count "$BLOCKED_SUMMARY")"
assert_eq blocked_claim "./scripts/print-p-mustang-018-claim-plan.sh" "$(summary_value claim_plan_command "$BLOCKED_SUMMARY")"
assert_eq blocked_wakeup_packet "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$(summary_value wakeup_packet_command "$BLOCKED_SUMMARY")"
assert_eq blocked_build_machine_wakeup_packet "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh" "$(summary_value build_machine_wakeup_packet_command "$BLOCKED_SUMMARY")"
assert_eq blocked_d6 29 "$(summary_value d6_audit_gap_count "$BLOCKED_SUMMARY")"
assert_eq blocked_d6_gap_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value d6_audit_gap_keys "$BLOCKED_SUMMARY")"
assert_eq blocked_d6_log /tmp/fixture-d6-audit.txt "$(summary_value d6_audit_log "$BLOCKED_SUMMARY")"

{
    echo "final_lane_status=READY_FOR_018_ATTENDED_EXECUTE"
    echo "final_next_p_mustang_action=run_p_mustang_018_attended"
    echo "final_mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE"
    echo "final_mustang_018_gate_gap_count=0"
    echo "final_mustang_018_summary_source_ref=fixture-summary-source-ref"
    echo "final_mustang_018_summary_source_ref_status=fixture"
    echo "final_mustang_018_source_ref=fixture-source-ref"
    echo "final_mustang_018_source_ref_status=fixture"
    echo "final_mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE"
    echo "final_mustang_018_attended_preflight_gap_count=0"
    echo "final_mustang_018_attended_preflight_gaps=none"
    echo "final_mustang_018_required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "final_mustang_018_required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "final_mustang_018_claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh"
    echo "final_mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh"
    echo "final_mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh"
    echo "final_mustang_018_preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE"
    echo "final_mustang_018_attended_execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute"
    echo "final_mustang_018_review_packet_status=ready"
    echo "final_mustang_018_review_packet_result=READY_SUPPLIER_DEFER_FOLLOWUP"
    echo "final_mustang_018_review_packet_next_candidate=pixel_role_switch_supplier_bind_followup"
    echo "final_mustang_018_review_packet_next_action=board_review_then_prepare_supplier_or_devlink_one_delta_payload"
    echo "final_mustang_018_review_packet_phone_run_authorized=no"
    echo "final_mustang_018_review_packet_remote_summary=/tmp/synthetic/review-packets/20990101T000000Z/summary.txt"
    echo "final_d6_audit_result=FAIL_D6_INCOMPLETE"
    echo "final_d6_audit_gap_count=29"
    echo "final_d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback"
    echo "final_d6_audit_log=/tmp/fixture-d6-audit.txt"
} >"$READY_STATUS"

"$REPO_ROOT/scripts/summarize-p-mustang-018-blocker.sh" "$READY_STATUS" >"$READY_SUMMARY"

assert_eq ready_result READY_FOR_ATTENDED_EXECUTE "$(summary_value summary_result "$READY_SUMMARY")"
assert_eq ready_operator no "$(summary_value operator_blocker "$READY_SUMMARY")"
assert_eq ready_gate no "$(summary_value gate_blocker "$READY_SUMMARY")"
assert_eq ready_summary_source_ref fixture-summary-source-ref "$(summary_value mustang_018_summary_source_ref "$READY_SUMMARY")"
assert_eq ready_source_ref fixture-source-ref "$(summary_value mustang_018_source_ref "$READY_SUMMARY")"
assert_eq ready_source_ref_blocker no "$(summary_value source_ref_blocker "$READY_SUMMARY")"
assert_eq ready_board none "$(summary_value board_claim_blockers "$READY_SUMMARY")"
assert_eq ready_locks none "$(summary_value lock_blockers "$READY_SUMMARY")"
assert_eq ready_count 0 "$(summary_value blocker_count "$READY_SUMMARY")"
assert_eq ready_build_machine_wakeup_packet "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh" "$(summary_value build_machine_wakeup_packet_command "$READY_SUMMARY")"
assert_eq ready_review_packet ready "$(summary_value mustang_018_review_packet_status "$READY_SUMMARY")"
assert_eq ready_review_result READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value mustang_018_review_packet_result "$READY_SUMMARY")"
assert_eq ready_review_auth no "$(summary_value mustang_018_review_packet_phone_run_authorized "$READY_SUMMARY")"

{
    echo "lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY"
    echo "next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018"
    echo "mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE"
    echo "mustang_018_gate_gap_count=0"
    echo "mustang_018_summary_source_ref=old-summary-source-ref"
    echo "mustang_018_summary_source_ref_status=fixture"
    echo "mustang_018_source_ref=fixture-source-ref"
    echo "mustang_018_source_ref_status=fixture"
    echo "mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS"
    echo "mustang_018_attended_preflight_gap_count=1"
    echo "mustang_018_attended_preflight_gaps=lock_pixel-destructive-write_source_ref_mismatch"
    echo "mustang_018_required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "mustang_018_required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write"
    echo "mustang_018_claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh"
    echo "mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh"
    echo "mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh"
    echo "mustang_018_preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE"
    echo "mustang_018_attended_execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute"
    echo "d6_audit_result=FAIL_D6_INCOMPLETE"
    echo "d6_audit_gap_count=25"
    echo "d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback"
    echo "d6_audit_log=/tmp/fixture-d6-audit.txt"
} >"$SOURCE_REF_STATUS"

"$REPO_ROOT/scripts/summarize-p-mustang-018-blocker.sh" "$SOURCE_REF_STATUS" >"$SOURCE_REF_SUMMARY"

assert_eq source_ref_result BLOCKED "$(summary_value summary_result "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_operator no "$(summary_value operator_blocker "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_gate no "$(summary_value gate_blocker "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_summary_source old-summary-source-ref "$(summary_value mustang_018_summary_source_ref "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_board none "$(summary_value board_claim_blockers "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_locks pixel-destructive-write "$(summary_value lock_blockers "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_blocker yes "$(summary_value source_ref_blocker "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_blockers pixel-destructive-write "$(summary_value source_ref_blockers "$SOURCE_REF_SUMMARY")"
assert_eq source_ref_count 1 "$(summary_value blocker_count "$SOURCE_REF_SUMMARY")"

echo "PASS p-mustang-018-blocker-summary"
