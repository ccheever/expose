#!/bin/bash
# Expose OS - poll read-only P-MUSTANG lane status until it changes or times out.
# @ref LLP 0134#p-mustang - Porcelain remains parked while 018 waits for an attended operator window.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/watch-p-mustang-lane-status.sh [options]

Polls scripts/check-p-mustang-lane-status.sh and writes per-iteration status
files, a live progress file, and a final summary. This script does not flash,
reboot, or start a phone probe.

Options:
  --status-root DIR       Directory for watch output.
  --interval-seconds N    Seconds between polls. Default: 300.
  --max-iterations N      Number of polls before timeout. Default: 12.
  --check-device          Include serial-pinned read-only P-MUSTANG stock check.
  --baseline-status NAME  Status treated as unchanged.
                           Default: BLOCKED_OPERATOR_UNAVAILABLE_018_READY.
  --status-change-command COMMAND
                          Run COMMAND with P_MUSTANG_* environment variables
                          when lane status changes from the baseline. Disabled
                          by default.
  -h, --help              Show this help.

Environment:
  P_MUSTANG_STATUS_CHECKER
                          Override the status checker command for fixture
                          tests. The command must accept --status-file.

Exit status:
  0  Lane status changed from the baseline status.
  3  Max iterations reached while still blocked at the baseline status.
  1  Status checker errored or wrote malformed output.
  2  Bad command-line usage.

Example local audio alert:
  scripts/watch-p-mustang-lane-status.sh --status-change-command \
    'say "P Mustang gate changed. Check the status file."'
EOF
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
EXPOSE_BUILD_ROOT="${EXPOSE_BUILD_ROOT:-$HOME/expose-build}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
STATUS_ROOT="$EXPOSE_BUILD_ROOT/firmware/pixel-10-pro-xl/p-mustang-status-watch"
INTERVAL_SECONDS=300
MAX_ITERATIONS=12
CHECK_DEVICE=no
BASELINE_STATUS=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
STATUS_CHANGE_COMMAND=""
D6_CHECKLIST_STATUS_KEYS="lane_identity expose_kernel_active expose_pid1 no_stock_init host_repeatable_boot built_in_display_text keyboard_shell_input rootfs_bundle_review rootfs_write_readback reboot_persistence power_cycle_persistence image_source_partition_recovery_doc non_operator_reproduction evidence_control_transition"

while [ "$#" -gt 0 ]; do
    case "$1" in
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
        --check-device)
            CHECK_DEVICE=yes
            shift
            ;;
        --baseline-status)
            [ "$#" -ge 2 ] || { echo "ERROR: --baseline-status requires a value." >&2; exit 2; }
            BASELINE_STATUS="$2"
            shift 2
            ;;
        --status-change-command)
            [ "$#" -ge 2 ] || { echo "ERROR: --status-change-command requires a value." >&2; exit 2; }
            STATUS_CHANGE_COMMAND="$2"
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

RUN_DIR="$STATUS_ROOT/$STAMP"
SUMMARY_FILE="$RUN_DIR/summary.txt"
PROGRESS_FILE="$RUN_DIR/progress.txt"
BLOCKER_SUMMARIZER="$SCRIPT_DIR/summarize-p-mustang-018-blocker.sh"
STATUS_CHECKER="${P_MUSTANG_STATUS_CHECKER:-$SCRIPT_DIR/check-p-mustang-lane-status.sh}"
mkdir -p "$RUN_DIR"
ln -sfn "$STAMP" "$STATUS_ROOT/latest"
ln -sfn "$STAMP/progress.txt" "$STATUS_ROOT/latest-progress.txt"

summary_value() {
    local key="$1"
    local file="$2"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$file" 2>/dev/null | tr -d '\r'
}

summary_set() {
    printf '%s=%s\n' "$1" "$2" >>"$SUMMARY_FILE"
}

d6_checklist_var_name() {
    printf 'last_mustang_018_build_machine_wakeup_remote_d6_checklist_%s_status' "$1"
}

d6_checklist_env_name() {
    local upper_item

    upper_item="$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]')"
    printf 'P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_CHECKLIST_%s_STATUS' "$upper_item"
}

set_build_machine_wakeup_remote_d6_checklist_missing() {
    local item
    local var_name

    last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=missing
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        var_name="$(d6_checklist_var_name "$item")"
        printf -v "$var_name" '%s' missing
    done
}

read_build_machine_wakeup_remote_d6_checklist_statuses() {
    local status_file="$1"
    local item
    local value
    local var_name

    last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items="$(summary_value mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items "$status_file")"
    [ -n "$last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items" ] || last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=missing
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        var_name="$(d6_checklist_var_name "$item")"
        value="$(summary_value "mustang_018_build_machine_wakeup_remote_d6_checklist_${item}_status" "$status_file")"
        [ -n "$value" ] || value=missing
        printf -v "$var_name" '%s' "$value"
    done
}

emit_build_machine_wakeup_remote_d6_checklist_statuses() {
    local item
    local var_name

    echo "mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=${last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items:-missing}"
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        var_name="$(d6_checklist_var_name "$item")"
        echo "mustang_018_build_machine_wakeup_remote_d6_checklist_${item}_status=${!var_name:-missing}"
    done
}

summary_set_build_machine_wakeup_remote_d6_checklist_statuses() {
    local item
    local var_name

    summary_set final_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items "${last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items:-missing}"
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        var_name="$(d6_checklist_var_name "$item")"
        summary_set "final_mustang_018_build_machine_wakeup_remote_d6_checklist_${item}_status" "${!var_name:-missing}"
    done
}

export_build_machine_wakeup_remote_d6_checklist_statuses() {
    local env_name
    local item
    local var_name

    export P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_PROMPT_TO_ARTIFACT_CHECKLIST_ITEMS="${last_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items:-missing}"
    for item in $D6_CHECKLIST_STATUS_KEYS; do
        env_name="$(d6_checklist_env_name "$item")"
        var_name="$(d6_checklist_var_name "$item")"
        export "$env_name=${!var_name:-missing}"
    done
}

write_progress() {
    local progress_tmp="$PROGRESS_FILE.tmp"

    {
        echo "timestamp_utc=$(date -u +%Y%m%dT%H%M%SZ)"
        echo "watcher_started_utc=$STAMP"
        echo "status_root=$STATUS_ROOT"
        echo "run_dir=$RUN_DIR"
        echo "iteration=$iteration"
        echo "checker_rc=$checker_rc"
        echo "lane_status=${last_status:-missing}"
        echo "next_p_mustang_action=${last_next_p_mustang_action:-missing}"
        echo "mustang_018_result=${last_mustang_018_result:-missing}"
        echo "mustang_018_gate_gap_count=${last_mustang_018_gate_gap_count:-missing}"
        echo "mustang_018_summary_source_ref=${last_mustang_018_summary_source_ref:-missing}"
        echo "mustang_018_source_ref=${last_mustang_018_source_ref:-missing}"
        echo "mustang_018_source_ref_status=${last_mustang_018_source_ref_status:-missing}"
        echo "mustang_018_attended_preflight_status=${last_mustang_018_attended_preflight_status:-missing}"
        echo "mustang_018_attended_preflight_gap_count=${last_mustang_018_attended_preflight_gap_count:-missing}"
        echo "mustang_018_attended_preflight_gaps=${last_mustang_018_attended_preflight_gaps:-missing}"
        echo "mustang_018_required_board_resources=${last_mustang_018_required_board_resources:-missing}"
        echo "mustang_018_required_lock_resources=${last_mustang_018_required_lock_resources:-missing}"
        echo "mustang_018_attended_execute_command=${last_mustang_018_attended_execute_command:-missing}"
        echo "mustang_018_claim_plan_command=${last_mustang_018_claim_plan_command:-missing}"
        echo "mustang_018_wakeup_packet_command=${last_mustang_018_wakeup_packet_command:-missing}"
        echo "mustang_018_build_machine_wakeup_packet_command=${last_mustang_018_build_machine_wakeup_packet_command:-missing}"
        echo "mustang_018_build_machine_wakeup_authoritative_summary=${last_mustang_018_build_machine_wakeup_authoritative_summary:-missing}"
        echo "mustang_018_build_machine_wakeup_summary=${last_mustang_018_build_machine_wakeup_summary:-missing}"
        echo "mustang_018_build_machine_wakeup_summary_source=${last_mustang_018_build_machine_wakeup_summary_source:-missing}"
        echo "mustang_018_build_machine_wakeup_summary_kind=${last_mustang_018_build_machine_wakeup_summary_kind:-missing}"
        echo "mustang_018_build_machine_wakeup_freshness_result=${last_mustang_018_build_machine_wakeup_freshness_result:-missing}"
        echo "mustang_018_build_machine_wakeup_freshness_gap_count=${last_mustang_018_build_machine_wakeup_freshness_gap_count:-missing}"
        echo "mustang_018_build_machine_wakeup_freshness_gaps=${last_mustang_018_build_machine_wakeup_freshness_gaps:-missing}"
        echo "mustang_018_build_machine_wakeup_expected_rootfs_source_ref=${last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref:-missing}"
        echo "mustang_018_build_machine_wakeup_expected_rootfs_doc_path=${last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=${last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=${last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches:-missing}"
        emit_build_machine_wakeup_remote_d6_checklist_statuses
        echo "mustang_018_build_machine_wakeup_local_d6_audit_log=${last_mustang_018_build_machine_wakeup_local_d6_audit_log:-missing}"
        echo "mustang_018_build_machine_wakeup_local_d6_audit_gap_file=${last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file:-missing}"
        echo "mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file=${last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file:-missing}"
        echo "mustang_018_build_machine_wakeup_local_candidate_scan_file=${last_mustang_018_build_machine_wakeup_local_candidate_scan_file:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_claim_plan_evidence=${last_remote_claim_plan_evidence:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status=${last_remote_claim_plan_evidence_status:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_claim_plan_since_utc=${last_remote_claim_plan_since_utc:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc=${last_remote_claim_plan_expires_utc:-missing}"
        echo "mustang_018_build_machine_wakeup_claim_plan_now_utc=${last_claim_plan_now_utc:-missing}"
        echo "mustang_018_build_machine_wakeup_claim_plan_expiry_status=${last_claim_plan_expiry_status:-missing}"
        echo "mustang_018_build_machine_wakeup_claim_plan_apply_policy=${last_claim_plan_apply_policy:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_attended_preflight_status=${last_remote_attended_preflight_status:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count=${last_remote_attended_preflight_gap_count:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_attended_preflight_gaps=${last_remote_attended_preflight_gaps:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_candidate_scan_result=${last_remote_candidate_scan_result:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_candidate_scan_scanned=${last_remote_candidate_scan_scanned:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_candidate_scan_ready=${last_remote_candidate_scan_ready:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_candidate_scan_malformed=${last_remote_candidate_scan_malformed:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_candidate_scan_file=${last_remote_candidate_scan_file:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_other_lane_claim_holders=${last_remote_other_lane_claim_holders:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_lane_status=${last_remote_green_lane_status:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_next_operator_action=${last_remote_green_next_operator_action:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=${last_remote_green_018_latest_result:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds=${last_remote_green_018_latest_age_seconds:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=${last_remote_green_018_latest_stale:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current=${last_remote_green_018_review_current:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=${last_remote_green_018_review_freshness_result:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result=${last_remote_green_018_review_next_result:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate=${last_remote_green_018_review_next_candidate:-missing}"
        echo "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized=${last_remote_green_018_review_phone_run_authorized:-missing}"
        echo "green_module_bind_audit_018_review_effective_authority=${last_green_018_review_effective_authority:-missing}"
        echo "green_module_bind_audit_018_review_effective_next_result=${last_green_018_review_effective_next_result:-missing}"
        echo "green_module_bind_audit_018_review_effective_next_candidate=${last_green_018_review_effective_next_candidate:-missing}"
        echo "green_module_bind_audit_018_review_effective_phone_run_authorized=${last_green_018_review_effective_phone_run_authorized:-missing}"
        echo "green_module_bind_audit_018_review_effective_discriminator_summary=${last_green_018_review_effective_discriminator_summary:-missing}"
        echo "mustang_018_preflight_ready_check=${last_mustang_018_preflight_ready_check:-missing}"
        echo "mustang_018_review_packet_status=${last_mustang_018_review_packet_status:-missing}"
        echo "mustang_018_review_packet_result=${last_mustang_018_review_packet_result:-missing}"
        echo "mustang_018_review_packet_next_candidate=${last_mustang_018_review_packet_next_candidate:-missing}"
        echo "mustang_018_review_packet_next_action=${last_mustang_018_review_packet_next_action:-missing}"
        echo "mustang_018_review_packet_phone_run_authorized=${last_mustang_018_review_packet_phone_run_authorized:-missing}"
        echo "mustang_018_review_packet_remote_summary=${last_mustang_018_review_packet_remote_summary:-missing}"
        echo "mustang_018_review_packet_role_switch_waiting_supplier_values=${last_mustang_018_review_packet_role_switch_waiting_supplier_values:-missing}"
        echo "mustang_018_review_packet_role_switch_waiting_supplier_active=${last_mustang_018_review_packet_role_switch_waiting_supplier_active:-missing}"
        echo "mustang_018_review_packet_role_switch_device_links=${last_mustang_018_review_packet_role_switch_device_links:-missing}"
        echo "mustang_018_review_packet_tcpm_debug_mux_host=${last_mustang_018_review_packet_tcpm_debug_mux_host:-missing}"
        echo "mustang_018_review_packet_tcpm_debug_pd_traffic=${last_mustang_018_review_packet_tcpm_debug_pd_traffic:-missing}"
        echo "mustang_018_review_packet_tcpm_debug_usb_comm_false=${last_mustang_018_review_packet_tcpm_debug_usb_comm_false:-missing}"
        echo "mustang_018_review_packet_tcpm_debug_usb_comm_true=${last_mustang_018_review_packet_tcpm_debug_usb_comm_true:-missing}"
        echo "mustang_018_review_packet_tcpc_regmap_present=${last_mustang_018_review_packet_tcpc_regmap_present:-missing}"
        echo "mustang_018_review_packet_tcpc_regmap_range_0_95=${last_mustang_018_review_packet_tcpc_regmap_range_0_95:-missing}"
        echo "mustang_018_probe_boot_status=${last_mustang_018_probe_boot_status:-missing}"
        echo "mustang_018_probe_boot_policy=${last_mustang_018_probe_boot_policy:-missing}"
        echo "mustang_018_probe_boot_policy_status=${last_mustang_018_probe_boot_policy_status:-missing}"
        echo "mustang_018_probe_boot_force_usb_comm_capable=${last_mustang_018_probe_boot_force_usb_comm_capable:-missing}"
        echo "mustang_018_board_operator_status=${last_mustang_018_board_operator_status:-missing}"
        echo "mustang_018_board_operator_lane=${last_mustang_018_board_operator_lane:-missing}"
        echo "mustang_018_board_powered-hub-keyboard_lane=${last_mustang_018_board_powered_hub_keyboard_lane:-missing}"
        echo "mustang_018_board_build-machine-adb-server_lane=${last_mustang_018_board_build_machine_adb_server_lane:-missing}"
        echo "mustang_018_board_build-machine-fastboot_lane=${last_mustang_018_board_build_machine_fastboot_lane:-missing}"
        echo "mustang_018_board_build-machine-usb-p-mustang_lane=${last_mustang_018_board_build_machine_usb_p_mustang_lane:-missing}"
        echo "mustang_018_board_pixel-destructive-write_lane=${last_mustang_018_board_pixel_destructive_write_lane:-missing}"
        echo "mustang_018_lock_build-machine-adb-server_lane=${last_mustang_018_lock_build_machine_adb_server_lane:-missing}"
        echo "mustang_018_lock_build-machine-fastboot_lane=${last_mustang_018_lock_build_machine_fastboot_lane:-missing}"
        echo "mustang_018_lock_build-machine-usb-p-mustang_lane=${last_mustang_018_lock_build_machine_usb_p_mustang_lane:-missing}"
        echo "mustang_018_lock_pixel-destructive-write_lane=${last_mustang_018_lock_pixel_destructive_write_lane:-missing}"
        echo "green_module_bind_audit_018_summary=${last_green_module_bind_audit_018_summary:-missing}"
        echo "green_module_bind_audit_018_result=${last_green_module_bind_audit_018_result:-missing}"
        echo "green_module_bind_audit_018_gate_gap_count=${last_green_module_bind_audit_018_gate_gap_count:-missing}"
        echo "green_module_bind_audit_018_qualification_result=${last_green_module_bind_audit_018_qualification_result:-missing}"
        echo "green_module_bind_audit_018_probe_init_boot_status=${last_green_module_bind_audit_018_probe_init_boot_status:-missing}"
        echo "green_module_bind_audit_018_probe_boot_status=${last_green_module_bind_audit_018_probe_boot_status:-missing}"
        echo "green_module_bind_audit_018_stock_init_boot_status=${last_green_module_bind_audit_018_stock_init_boot_status:-missing}"
        echo "green_module_bind_audit_018_artifact_sha256s_status=${last_green_module_bind_audit_018_artifact_sha256s_status:-missing}"
        echo "green_module_bind_audit_018_board_operator_lane=${last_green_module_bind_audit_018_board_operator_lane:-missing}"
        echo "green_module_bind_audit_018_board_powered-hub-keyboard_lane=${last_green_module_bind_audit_018_board_powered_hub_keyboard_lane:-missing}"
        echo "green_module_bind_audit_018_board_build-machine-adb-server_lane=${last_green_module_bind_audit_018_board_build_machine_adb_server_lane:-missing}"
        echo "green_module_bind_audit_018_board_build-machine-fastboot_lane=${last_green_module_bind_audit_018_board_build_machine_fastboot_lane:-missing}"
        echo "green_module_bind_audit_018_board_build-machine-usb-p-green_lane=${last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane:-missing}"
        echo "green_module_bind_audit_018_board_pixel-destructive-write_lane=${last_green_module_bind_audit_018_board_pixel_destructive_write_lane:-missing}"
        echo "green_module_bind_audit_018_lock_build-machine-adb-server_lane=${last_green_module_bind_audit_018_lock_build_machine_adb_server_lane:-missing}"
        echo "green_module_bind_audit_018_lock_build-machine-fastboot_lane=${last_green_module_bind_audit_018_lock_build_machine_fastboot_lane:-missing}"
        echo "green_module_bind_audit_018_lock_build-machine-usb-p-green_lane=${last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane:-missing}"
        echo "green_module_bind_audit_018_lock_pixel-destructive-write_lane=${last_green_module_bind_audit_018_lock_pixel_destructive_write_lane:-missing}"
        echo "green_status_source=${last_green_status_source:-missing}"
        echo "green_supervisor_status_check_timeout_seconds=${last_green_supervisor_status_check_timeout_seconds:-missing}"
        echo "green_supervisor_final_result=${last_green_supervisor_final_result:-missing}"
        echo "green_supervisor_action_result=${last_green_supervisor_action_result:-missing}"
        echo "green_supervisor_progress_age_seconds=${last_green_supervisor_progress_age_seconds:-missing}"
        echo "green_supervisor_progress_stale=${last_green_supervisor_progress_stale:-missing}"
        echo "green_supervisor_last_action=${last_green_supervisor_last_action:-missing}"
        echo "green_supervisor_last_action_result=${last_green_supervisor_last_action_result:-missing}"
        echo "green_lane_status=${last_green_lane_status:-missing}"
        echo "green_next_operator_action=${last_green_next_operator_action:-missing}"
        echo "green_recapture_result=${last_green_recapture_result:-missing}"
        echo "green_qualification_result=${last_green_qualification_result:-missing}"
        echo "green_max77759_result=${last_green_max77759_result:-missing}"
        echo "green_max77759_gate_gap_count=${last_green_max77759_gate_gap_count:-missing}"
        echo "green_max77759_review_result=${last_green_max77759_review_result:-missing}"
        echo "green_max77759_review_pass_count=${last_green_max77759_review_pass_count:-missing}"
        echo "green_max77759_review_gap_count=${last_green_max77759_review_gap_count:-missing}"
        echo "green_max77759_review_candidate_verdict=${last_green_max77759_review_candidate_verdict:-missing}"
        echo "green_max77759_review_candidate_downstream=${last_green_max77759_review_candidate_downstream:-missing}"
        echo "green_max77759_review_candidate_hid=${last_green_max77759_review_candidate_hid:-missing}"
        echo "green_max77759_review_candidate_input=${last_green_max77759_review_candidate_input:-missing}"
        echo "green_max77759_review_candidate_usb_comm_true=${last_green_max77759_review_candidate_usb_comm_true:-missing}"
        echo "green_max77759_review_passed=${last_green_max77759_review_passed:-missing}"
        echo "green_d6_audit_result=${last_green_d6_audit_result:-missing}"
        echo "green_d6_audit_pass_count=${last_green_d6_audit_pass_count:-missing}"
        echo "green_d6_audit_gap_count=${last_green_d6_audit_gap_count:-missing}"
        echo "intake_result=${last_intake_result:-missing}"
        echo "d6_audit_result=${last_d6_audit_result:-missing}"
        echo "d6_rootfs_bundle=${last_d6_rootfs_bundle:-missing}"
        echo "d6_rootfs_expected_source_ref=${last_d6_rootfs_expected_source_ref:-missing}"
        echo "d6_rootfs_expected_doc_path=${last_d6_rootfs_expected_doc_path:-missing}"
        echo "d6_audit_source_ref=${last_d6_audit_source_ref:-missing}"
        echo "d6_audit_source_ref_status=${last_d6_audit_source_ref_status:-missing}"
        echo "d6_audit_pass_count=${last_d6_audit_pass_count:-missing}"
        echo "d6_audit_gap_count=${last_d6_audit_gap_count:-missing}"
        echo "d6_audit_gap_keys=${last_d6_audit_gap_keys:-missing}"
        echo "d6_audit_minimum_next_step=${last_d6_audit_minimum_next_step:-missing}"
        echo "d6_audit_log=${last_d6_audit_log:-missing}"
        echo "d6_audit_effective_authority=${last_d6_audit_effective_authority:-missing}"
        echo "d6_audit_effective_result=${last_d6_audit_effective_result:-missing}"
        echo "d6_audit_effective_source_ref=${last_d6_audit_effective_source_ref:-missing}"
        echo "d6_audit_effective_source_ref_status=${last_d6_audit_effective_source_ref_status:-missing}"
        echo "d6_audit_effective_pass_count=${last_d6_audit_effective_pass_count:-missing}"
        echo "d6_audit_effective_gap_count=${last_d6_audit_effective_gap_count:-missing}"
        echo "d6_audit_effective_gap_keys=${last_d6_audit_effective_gap_keys:-missing}"
        echo "d6_audit_effective_log=${last_d6_audit_effective_log:-missing}"
        echo "d6_audit_effective_minimum_next_step=${last_d6_audit_effective_minimum_next_step:-missing}"
        echo "status_file=$last_status_file"
        echo "blocker_summary_file=${last_blocker_summary_file:-missing}"
        echo "source_ref_blocker=${last_source_ref_blocker:-missing}"
        echo "source_ref_blockers=${last_source_ref_blockers:-missing}"
        echo "blocker_reason=${last_blocker_reason:-missing}"
        echo "safe_unattended_action=${last_safe_unattended_action:-missing}"
        echo "board_claim_blocker_expiries=${last_board_claim_blocker_expiries:-missing}"
        echo "lock_blocker_expiries=${last_lock_blocker_expiries:-missing}"
        echo "board_claim_blocker_expired_resources=${last_board_claim_blocker_expired_resources:-missing}"
        echo "board_claim_blocker_missing_expiry_resources=${last_board_claim_blocker_missing_expiry_resources:-missing}"
        echo "lock_blocker_expired_resources=${last_lock_blocker_expired_resources:-missing}"
        echo "lock_blocker_missing_expiry_resources=${last_lock_blocker_missing_expiry_resources:-missing}"
        echo "blocking_claims_release_after_utc=${last_blocking_claims_release_after_utc:-missing}"
        echo "attended_preflight_effective_authority=${last_attended_preflight_effective_authority:-missing}"
        echo "attended_preflight_effective_status=${last_attended_preflight_effective_status:-missing}"
        echo "attended_preflight_effective_gap_count=${last_attended_preflight_effective_gap_count:-missing}"
        echo "attended_preflight_effective_gaps=${last_attended_preflight_effective_gaps:-missing}"
        echo "log_file=$log_file"
    } >"$progress_tmp"
    mv "$progress_tmp" "$PROGRESS_FILE"
}

summary_set_final_mustang_fields() {
    summary_set final_next_p_mustang_action "${last_next_p_mustang_action:-missing}"
    summary_set final_mustang_018_result "${last_mustang_018_result:-missing}"
    summary_set final_mustang_018_gate_gap_count "${last_mustang_018_gate_gap_count:-missing}"
    summary_set final_mustang_018_summary_source_ref "${last_mustang_018_summary_source_ref:-missing}"
    summary_set final_mustang_018_source_ref "${last_mustang_018_source_ref:-missing}"
    summary_set final_mustang_018_source_ref_status "${last_mustang_018_source_ref_status:-missing}"
    summary_set final_source_ref_blocker "${last_source_ref_blocker:-missing}"
    summary_set final_source_ref_blockers "${last_source_ref_blockers:-missing}"
    summary_set final_blocker_reason "${last_blocker_reason:-missing}"
    summary_set final_safe_unattended_action "${last_safe_unattended_action:-missing}"
    summary_set final_board_claim_blocker_expiries "${last_board_claim_blocker_expiries:-missing}"
    summary_set final_lock_blocker_expiries "${last_lock_blocker_expiries:-missing}"
    summary_set final_board_claim_blocker_expired_resources "${last_board_claim_blocker_expired_resources:-missing}"
    summary_set final_board_claim_blocker_missing_expiry_resources "${last_board_claim_blocker_missing_expiry_resources:-missing}"
    summary_set final_lock_blocker_expired_resources "${last_lock_blocker_expired_resources:-missing}"
    summary_set final_lock_blocker_missing_expiry_resources "${last_lock_blocker_missing_expiry_resources:-missing}"
    summary_set final_blocking_claims_release_after_utc "${last_blocking_claims_release_after_utc:-missing}"
    summary_set final_attended_preflight_effective_authority "${last_attended_preflight_effective_authority:-missing}"
    summary_set final_attended_preflight_effective_status "${last_attended_preflight_effective_status:-missing}"
    summary_set final_attended_preflight_effective_gap_count "${last_attended_preflight_effective_gap_count:-missing}"
    summary_set final_attended_preflight_effective_gaps "${last_attended_preflight_effective_gaps:-missing}"
    summary_set final_mustang_018_attended_preflight_status "${last_mustang_018_attended_preflight_status:-missing}"
    summary_set final_mustang_018_attended_preflight_gap_count "${last_mustang_018_attended_preflight_gap_count:-missing}"
    summary_set final_mustang_018_attended_preflight_gaps "${last_mustang_018_attended_preflight_gaps:-missing}"
    summary_set final_mustang_018_required_board_resources "${last_mustang_018_required_board_resources:-missing}"
    summary_set final_mustang_018_required_lock_resources "${last_mustang_018_required_lock_resources:-missing}"
    summary_set final_mustang_018_attended_execute_command "${last_mustang_018_attended_execute_command:-missing}"
    summary_set final_mustang_018_claim_plan_command "${last_mustang_018_claim_plan_command:-missing}"
    summary_set final_mustang_018_wakeup_packet_command "${last_mustang_018_wakeup_packet_command:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_packet_command "${last_mustang_018_build_machine_wakeup_packet_command:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_authoritative_summary "${last_mustang_018_build_machine_wakeup_authoritative_summary:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_summary "${last_mustang_018_build_machine_wakeup_summary:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_summary_source "${last_mustang_018_build_machine_wakeup_summary_source:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_summary_kind "${last_mustang_018_build_machine_wakeup_summary_kind:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_freshness_result "${last_mustang_018_build_machine_wakeup_freshness_result:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_freshness_gap_count "${last_mustang_018_build_machine_wakeup_freshness_gap_count:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_freshness_gaps "${last_mustang_018_build_machine_wakeup_freshness_gaps:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_expected_rootfs_source_ref "${last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_expected_rootfs_doc_path "${last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "${last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "${last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches:-missing}"
    summary_set_build_machine_wakeup_remote_d6_checklist_statuses
    summary_set final_mustang_018_build_machine_wakeup_local_d6_audit_log "${last_mustang_018_build_machine_wakeup_local_d6_audit_log:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_local_d6_audit_gap_file "${last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file "${last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_local_candidate_scan_file "${last_mustang_018_build_machine_wakeup_local_candidate_scan_file:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence "${last_remote_claim_plan_evidence:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "${last_remote_claim_plan_evidence_status:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_claim_plan_since_utc "${last_remote_claim_plan_since_utc:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc "${last_remote_claim_plan_expires_utc:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_claim_plan_now_utc "${last_claim_plan_now_utc:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_claim_plan_expiry_status "${last_claim_plan_expiry_status:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_claim_plan_apply_policy "${last_claim_plan_apply_policy:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_attended_preflight_status "${last_remote_attended_preflight_status:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count "${last_remote_attended_preflight_gap_count:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_attended_preflight_gaps "${last_remote_attended_preflight_gaps:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_candidate_scan_result "${last_remote_candidate_scan_result:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_candidate_scan_scanned "${last_remote_candidate_scan_scanned:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_candidate_scan_ready "${last_remote_candidate_scan_ready:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_candidate_scan_malformed "${last_remote_candidate_scan_malformed:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_candidate_scan_file "${last_remote_candidate_scan_file:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "${last_remote_other_lane_claim_holders:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_lane_status "${last_remote_green_lane_status:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_next_operator_action "${last_remote_green_next_operator_action:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result "${last_remote_green_018_latest_result:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds "${last_remote_green_018_latest_age_seconds:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "${last_remote_green_018_latest_stale:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current "${last_remote_green_018_review_current:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "${last_remote_green_018_review_freshness_result:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "${last_remote_green_018_review_next_result:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate "${last_remote_green_018_review_next_candidate:-missing}"
    summary_set final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized "${last_remote_green_018_review_phone_run_authorized:-missing}"
    summary_set final_green_module_bind_audit_018_review_effective_authority "${last_green_018_review_effective_authority:-missing}"
    summary_set final_green_module_bind_audit_018_review_effective_next_result "${last_green_018_review_effective_next_result:-missing}"
    summary_set final_green_module_bind_audit_018_review_effective_next_candidate "${last_green_018_review_effective_next_candidate:-missing}"
    summary_set final_green_module_bind_audit_018_review_effective_phone_run_authorized "${last_green_018_review_effective_phone_run_authorized:-missing}"
    summary_set final_green_module_bind_audit_018_review_effective_discriminator_summary "${last_green_018_review_effective_discriminator_summary:-missing}"
    summary_set final_mustang_018_preflight_ready_check "${last_mustang_018_preflight_ready_check:-missing}"
    summary_set final_mustang_018_review_packet_status "${last_mustang_018_review_packet_status:-missing}"
    summary_set final_mustang_018_review_packet_result "${last_mustang_018_review_packet_result:-missing}"
    summary_set final_mustang_018_review_packet_next_candidate "${last_mustang_018_review_packet_next_candidate:-missing}"
    summary_set final_mustang_018_review_packet_next_action "${last_mustang_018_review_packet_next_action:-missing}"
    summary_set final_mustang_018_review_packet_phone_run_authorized "${last_mustang_018_review_packet_phone_run_authorized:-missing}"
    summary_set final_mustang_018_review_packet_remote_summary "${last_mustang_018_review_packet_remote_summary:-missing}"
    summary_set final_mustang_018_review_packet_role_switch_waiting_supplier_values "${last_mustang_018_review_packet_role_switch_waiting_supplier_values:-missing}"
    summary_set final_mustang_018_review_packet_role_switch_waiting_supplier_active "${last_mustang_018_review_packet_role_switch_waiting_supplier_active:-missing}"
    summary_set final_mustang_018_review_packet_role_switch_device_links "${last_mustang_018_review_packet_role_switch_device_links:-missing}"
    summary_set final_mustang_018_review_packet_tcpm_debug_mux_host "${last_mustang_018_review_packet_tcpm_debug_mux_host:-missing}"
    summary_set final_mustang_018_review_packet_tcpm_debug_pd_traffic "${last_mustang_018_review_packet_tcpm_debug_pd_traffic:-missing}"
    summary_set final_mustang_018_review_packet_tcpm_debug_usb_comm_false "${last_mustang_018_review_packet_tcpm_debug_usb_comm_false:-missing}"
    summary_set final_mustang_018_review_packet_tcpm_debug_usb_comm_true "${last_mustang_018_review_packet_tcpm_debug_usb_comm_true:-missing}"
    summary_set final_mustang_018_review_packet_tcpc_regmap_present "${last_mustang_018_review_packet_tcpc_regmap_present:-missing}"
    summary_set final_mustang_018_review_packet_tcpc_regmap_range_0_95 "${last_mustang_018_review_packet_tcpc_regmap_range_0_95:-missing}"
    summary_set final_mustang_018_probe_boot_status "${last_mustang_018_probe_boot_status:-missing}"
    summary_set final_mustang_018_probe_boot_policy "${last_mustang_018_probe_boot_policy:-missing}"
    summary_set final_mustang_018_probe_boot_policy_status "${last_mustang_018_probe_boot_policy_status:-missing}"
    summary_set final_mustang_018_probe_boot_force_usb_comm_capable "${last_mustang_018_probe_boot_force_usb_comm_capable:-missing}"
    summary_set final_mustang_018_board_operator_status "${last_mustang_018_board_operator_status:-missing}"
    summary_set final_mustang_018_board_operator_lane "${last_mustang_018_board_operator_lane:-missing}"
    summary_set final_mustang_018_board_powered-hub-keyboard_lane "${last_mustang_018_board_powered_hub_keyboard_lane:-missing}"
    summary_set final_mustang_018_board_build-machine-adb-server_lane "${last_mustang_018_board_build_machine_adb_server_lane:-missing}"
    summary_set final_mustang_018_board_build-machine-fastboot_lane "${last_mustang_018_board_build_machine_fastboot_lane:-missing}"
    summary_set final_mustang_018_board_build-machine-usb-p-mustang_lane "${last_mustang_018_board_build_machine_usb_p_mustang_lane:-missing}"
    summary_set final_mustang_018_board_pixel-destructive-write_lane "${last_mustang_018_board_pixel_destructive_write_lane:-missing}"
    summary_set final_mustang_018_lock_build-machine-adb-server_lane "${last_mustang_018_lock_build_machine_adb_server_lane:-missing}"
    summary_set final_mustang_018_lock_build-machine-fastboot_lane "${last_mustang_018_lock_build_machine_fastboot_lane:-missing}"
    summary_set final_mustang_018_lock_build-machine-usb-p-mustang_lane "${last_mustang_018_lock_build_machine_usb_p_mustang_lane:-missing}"
    summary_set final_mustang_018_lock_pixel-destructive-write_lane "${last_mustang_018_lock_pixel_destructive_write_lane:-missing}"
}

write_blocker_summary() {
    local input_status_file="$1"
    local output_file="$2"
    local output_tmp="$output_file.tmp"

    if [ ! -f "$input_status_file" ]; then
        last_blocker_summary_file=missing
        return
    fi

    if [ ! -x "$BLOCKER_SUMMARIZER" ]; then
        {
            echo "summary_result=ERROR_SUMMARIZER_MISSING"
            echo "phone_run_authorized=no"
            echo "status_file=$input_status_file"
            echo "summarizer=$BLOCKER_SUMMARIZER"
        } >"$output_tmp"
    elif ! "$BLOCKER_SUMMARIZER" "$input_status_file" >"$output_tmp"; then
        {
            echo "summary_result=ERROR_SUMMARIZER_FAILED"
            echo "phone_run_authorized=no"
            echo "status_file=$input_status_file"
            echo "summarizer=$BLOCKER_SUMMARIZER"
        } >"$output_tmp"
    fi

    mv "$output_tmp" "$output_file"
    ln -sfn "$(basename "$output_file")" "$RUN_DIR/p-mustang-018-blocker-summary-latest.txt"
    last_blocker_summary_file="$output_file"
}

summary_set_final_green_018_fields() {
    summary_set final_green_module_bind_audit_018_summary "${last_green_module_bind_audit_018_summary:-missing}"
    summary_set final_green_module_bind_audit_018_result "${last_green_module_bind_audit_018_result:-missing}"
    summary_set final_green_module_bind_audit_018_gate_gap_count "${last_green_module_bind_audit_018_gate_gap_count:-missing}"
    summary_set final_green_module_bind_audit_018_qualification_result "${last_green_module_bind_audit_018_qualification_result:-missing}"
    summary_set final_green_module_bind_audit_018_probe_init_boot_status "${last_green_module_bind_audit_018_probe_init_boot_status:-missing}"
    summary_set final_green_module_bind_audit_018_probe_boot_status "${last_green_module_bind_audit_018_probe_boot_status:-missing}"
    summary_set final_green_module_bind_audit_018_stock_init_boot_status "${last_green_module_bind_audit_018_stock_init_boot_status:-missing}"
    summary_set final_green_module_bind_audit_018_artifact_sha256s_status "${last_green_module_bind_audit_018_artifact_sha256s_status:-missing}"
    summary_set final_green_module_bind_audit_018_board_operator_lane "${last_green_module_bind_audit_018_board_operator_lane:-missing}"
    summary_set final_green_module_bind_audit_018_board_powered-hub-keyboard_lane "${last_green_module_bind_audit_018_board_powered_hub_keyboard_lane:-missing}"
    summary_set final_green_module_bind_audit_018_board_build-machine-adb-server_lane "${last_green_module_bind_audit_018_board_build_machine_adb_server_lane:-missing}"
    summary_set final_green_module_bind_audit_018_board_build-machine-fastboot_lane "${last_green_module_bind_audit_018_board_build_machine_fastboot_lane:-missing}"
    summary_set final_green_module_bind_audit_018_board_build-machine-usb-p-green_lane "${last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane:-missing}"
    summary_set final_green_module_bind_audit_018_board_pixel-destructive-write_lane "${last_green_module_bind_audit_018_board_pixel_destructive_write_lane:-missing}"
    summary_set final_green_module_bind_audit_018_lock_build-machine-adb-server_lane "${last_green_module_bind_audit_018_lock_build_machine_adb_server_lane:-missing}"
    summary_set final_green_module_bind_audit_018_lock_build-machine-fastboot_lane "${last_green_module_bind_audit_018_lock_build_machine_fastboot_lane:-missing}"
    summary_set final_green_module_bind_audit_018_lock_build-machine-usb-p-green_lane "${last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane:-missing}"
    summary_set final_green_module_bind_audit_018_lock_pixel-destructive-write_lane "${last_green_module_bind_audit_018_lock_pixel_destructive_write_lane:-missing}"
}

run_status_change_command() {
    local command_rc

    if [ -z "$STATUS_CHANGE_COMMAND" ]; then
        summary_set final_status_change_command_rc not_configured
        return
    fi

    export_build_machine_wakeup_remote_d6_checklist_statuses

    set +e
    P_MUSTANG_WATCH_RESULT=STATUS_CHANGED \
        P_MUSTANG_LANE_STATUS="$last_status" \
        P_MUSTANG_NEXT_ACTION="$last_next_p_mustang_action" \
        P_MUSTANG_018_RESULT="$last_mustang_018_result" \
        P_MUSTANG_018_GATE_GAP_COUNT="$last_mustang_018_gate_gap_count" \
        P_MUSTANG_018_SUMMARY_SOURCE_REF="$last_mustang_018_summary_source_ref" \
        P_MUSTANG_018_SOURCE_REF="$last_mustang_018_source_ref" \
        P_MUSTANG_018_SOURCE_REF_STATUS="$last_mustang_018_source_ref_status" \
        P_MUSTANG_018_SOURCE_REF_BLOCKER="$last_source_ref_blocker" \
        P_MUSTANG_018_SOURCE_REF_BLOCKERS="$last_source_ref_blockers" \
        P_MUSTANG_BLOCKER_REASON="$last_blocker_reason" \
        P_MUSTANG_SAFE_UNATTENDED_ACTION="$last_safe_unattended_action" \
        P_MUSTANG_BOARD_CLAIM_BLOCKER_EXPIRIES="$last_board_claim_blocker_expiries" \
        P_MUSTANG_LOCK_BLOCKER_EXPIRIES="$last_lock_blocker_expiries" \
        P_MUSTANG_BOARD_CLAIM_BLOCKER_EXPIRED_RESOURCES="$last_board_claim_blocker_expired_resources" \
        P_MUSTANG_BOARD_CLAIM_BLOCKER_MISSING_EXPIRY_RESOURCES="$last_board_claim_blocker_missing_expiry_resources" \
        P_MUSTANG_LOCK_BLOCKER_EXPIRED_RESOURCES="$last_lock_blocker_expired_resources" \
        P_MUSTANG_LOCK_BLOCKER_MISSING_EXPIRY_RESOURCES="$last_lock_blocker_missing_expiry_resources" \
        P_MUSTANG_BLOCKING_CLAIMS_RELEASE_AFTER_UTC="$last_blocking_claims_release_after_utc" \
        P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_AUTHORITY="$last_attended_preflight_effective_authority" \
        P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_STATUS="$last_attended_preflight_effective_status" \
        P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_GAP_COUNT="$last_attended_preflight_effective_gap_count" \
        P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_GAPS="$last_attended_preflight_effective_gaps" \
        P_MUSTANG_018_ATTENDED_PREFLIGHT_STATUS="$last_mustang_018_attended_preflight_status" \
        P_MUSTANG_018_ATTENDED_PREFLIGHT_GAP_COUNT="$last_mustang_018_attended_preflight_gap_count" \
        P_MUSTANG_018_ATTENDED_PREFLIGHT_GAPS="$last_mustang_018_attended_preflight_gaps" \
        P_MUSTANG_018_REQUIRED_BOARD_RESOURCES="$last_mustang_018_required_board_resources" \
        P_MUSTANG_018_REQUIRED_LOCK_RESOURCES="$last_mustang_018_required_lock_resources" \
        P_MUSTANG_018_ATTENDED_EXECUTE_COMMAND="$last_mustang_018_attended_execute_command" \
        P_MUSTANG_018_CLAIM_PLAN_COMMAND="$last_mustang_018_claim_plan_command" \
        P_MUSTANG_018_WAKEUP_PACKET_COMMAND="$last_mustang_018_wakeup_packet_command" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_PACKET_COMMAND="$last_mustang_018_build_machine_wakeup_packet_command" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_AUTHORITATIVE_SUMMARY="$last_mustang_018_build_machine_wakeup_authoritative_summary" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_SUMMARY="$last_mustang_018_build_machine_wakeup_summary" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_SUMMARY_SOURCE="$last_mustang_018_build_machine_wakeup_summary_source" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_SUMMARY_KIND="$last_mustang_018_build_machine_wakeup_summary_kind" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_FRESHNESS_RESULT="$last_mustang_018_build_machine_wakeup_freshness_result" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_FRESHNESS_GAP_COUNT="$last_mustang_018_build_machine_wakeup_freshness_gap_count" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_FRESHNESS_GAPS="$last_mustang_018_build_machine_wakeup_freshness_gaps" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_EXPECTED_ROOTFS_SOURCE_REF="$last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_EXPECTED_ROOTFS_DOC_PATH="$last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_ROOTFS_EXPECTED_SOURCE_REF_MATCHES="$last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_ROOTFS_EXPECTED_DOC_PATH_MATCHES="$last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_D6_AUDIT_LOG="$last_mustang_018_build_machine_wakeup_local_d6_audit_log" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_D6_AUDIT_GAP_FILE="$last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_D6_AUDIT_GAP_SUMMARY_FILE="$last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_CANDIDATE_SCAN_FILE="$last_mustang_018_build_machine_wakeup_local_candidate_scan_file" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EVIDENCE="$last_remote_claim_plan_evidence" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EVIDENCE_STATUS="$last_remote_claim_plan_evidence_status" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_SINCE_UTC="$last_remote_claim_plan_since_utc" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EXPIRES_UTC="$last_remote_claim_plan_expires_utc" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_NOW_UTC="$last_claim_plan_now_utc" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_EXPIRY_STATUS="$last_claim_plan_expiry_status" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_APPLY_POLICY="$last_claim_plan_apply_policy" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_STATUS="$last_remote_attended_preflight_status" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_GAP_COUNT="$last_remote_attended_preflight_gap_count" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_GAPS="$last_remote_attended_preflight_gaps" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_RESULT="$last_remote_candidate_scan_result" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_SCANNED="$last_remote_candidate_scan_scanned" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_READY="$last_remote_candidate_scan_ready" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_MALFORMED="$last_remote_candidate_scan_malformed" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_FILE="$last_remote_candidate_scan_file" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_OTHER_LANE_CLAIM_HOLDERS="$last_remote_other_lane_claim_holders" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_LANE_STATUS="$last_remote_green_lane_status" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_NEXT_OPERATOR_ACTION="$last_remote_green_next_operator_action" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_LATEST_RESULT="$last_remote_green_018_latest_result" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_LATEST_AGE_SECONDS="$last_remote_green_018_latest_age_seconds" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_LATEST_STALE="$last_remote_green_018_latest_stale" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_CURRENT="$last_remote_green_018_review_current" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT="$last_remote_green_018_review_freshness_result" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_NEXT_RESULT="$last_remote_green_018_review_next_result" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_NEXT_CANDIDATE="$last_remote_green_018_review_next_candidate" \
        P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_PHONE_RUN_AUTHORIZED="$last_remote_green_018_review_phone_run_authorized" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_AUTHORITY="$last_green_018_review_effective_authority" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_NEXT_RESULT="$last_green_018_review_effective_next_result" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_NEXT_CANDIDATE="$last_green_018_review_effective_next_candidate" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_PHONE_RUN_AUTHORIZED="$last_green_018_review_effective_phone_run_authorized" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_DISCRIMINATOR_SUMMARY="$last_green_018_review_effective_discriminator_summary" \
        P_MUSTANG_018_PREFLIGHT_READY_CHECK="$last_mustang_018_preflight_ready_check" \
        P_MUSTANG_018_REVIEW_PACKET_STATUS="$last_mustang_018_review_packet_status" \
        P_MUSTANG_018_REVIEW_PACKET_RESULT="$last_mustang_018_review_packet_result" \
        P_MUSTANG_018_REVIEW_PACKET_NEXT_CANDIDATE="$last_mustang_018_review_packet_next_candidate" \
        P_MUSTANG_018_REVIEW_PACKET_NEXT_ACTION="$last_mustang_018_review_packet_next_action" \
        P_MUSTANG_018_REVIEW_PACKET_PHONE_RUN_AUTHORIZED="$last_mustang_018_review_packet_phone_run_authorized" \
        P_MUSTANG_018_REVIEW_PACKET_REMOTE_SUMMARY="$last_mustang_018_review_packet_remote_summary" \
        P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_WAITING_SUPPLIER_VALUES="$last_mustang_018_review_packet_role_switch_waiting_supplier_values" \
        P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_WAITING_SUPPLIER_ACTIVE="$last_mustang_018_review_packet_role_switch_waiting_supplier_active" \
        P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_DEVICE_LINKS="$last_mustang_018_review_packet_role_switch_device_links" \
        P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_MUX_HOST="$last_mustang_018_review_packet_tcpm_debug_mux_host" \
        P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_PD_TRAFFIC="$last_mustang_018_review_packet_tcpm_debug_pd_traffic" \
        P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_USB_COMM_FALSE="$last_mustang_018_review_packet_tcpm_debug_usb_comm_false" \
        P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_USB_COMM_TRUE="$last_mustang_018_review_packet_tcpm_debug_usb_comm_true" \
        P_MUSTANG_018_REVIEW_PACKET_TCPC_REGMAP_PRESENT="$last_mustang_018_review_packet_tcpc_regmap_present" \
        P_MUSTANG_018_REVIEW_PACKET_TCPC_REGMAP_RANGE_0_95="$last_mustang_018_review_packet_tcpc_regmap_range_0_95" \
        P_MUSTANG_018_PROBE_BOOT_STATUS="$last_mustang_018_probe_boot_status" \
        P_MUSTANG_018_PROBE_BOOT_POLICY="$last_mustang_018_probe_boot_policy" \
        P_MUSTANG_018_PROBE_BOOT_POLICY_STATUS="$last_mustang_018_probe_boot_policy_status" \
        P_MUSTANG_018_PROBE_BOOT_FORCE_USB_COMM_CAPABLE="$last_mustang_018_probe_boot_force_usb_comm_capable" \
        P_MUSTANG_018_BOARD_OPERATOR_STATUS="$last_mustang_018_board_operator_status" \
        P_MUSTANG_018_BOARD_OPERATOR_LANE="$last_mustang_018_board_operator_lane" \
        P_MUSTANG_018_BOARD_POWERED_HUB_KEYBOARD_LANE="$last_mustang_018_board_powered_hub_keyboard_lane" \
        P_MUSTANG_018_BOARD_BUILD_MACHINE_ADB_SERVER_LANE="$last_mustang_018_board_build_machine_adb_server_lane" \
        P_MUSTANG_018_BOARD_BUILD_MACHINE_FASTBOOT_LANE="$last_mustang_018_board_build_machine_fastboot_lane" \
        P_MUSTANG_018_BOARD_BUILD_MACHINE_USB_P_MUSTANG_LANE="$last_mustang_018_board_build_machine_usb_p_mustang_lane" \
        P_MUSTANG_018_BOARD_PIXEL_DESTRUCTIVE_WRITE_LANE="$last_mustang_018_board_pixel_destructive_write_lane" \
        P_MUSTANG_018_LOCK_BUILD_MACHINE_ADB_SERVER_LANE="$last_mustang_018_lock_build_machine_adb_server_lane" \
        P_MUSTANG_018_LOCK_BUILD_MACHINE_FASTBOOT_LANE="$last_mustang_018_lock_build_machine_fastboot_lane" \
        P_MUSTANG_018_LOCK_BUILD_MACHINE_USB_P_MUSTANG_LANE="$last_mustang_018_lock_build_machine_usb_p_mustang_lane" \
        P_MUSTANG_018_LOCK_PIXEL_DESTRUCTIVE_WRITE_LANE="$last_mustang_018_lock_pixel_destructive_write_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_SUMMARY="$last_green_module_bind_audit_018_summary" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_RESULT="$last_green_module_bind_audit_018_result" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_GATE_GAP_COUNT="$last_green_module_bind_audit_018_gate_gap_count" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_QUALIFICATION_RESULT="$last_green_module_bind_audit_018_qualification_result" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_OPERATOR_LANE="$last_green_module_bind_audit_018_board_operator_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_POWERED_HUB_KEYBOARD_LANE="$last_green_module_bind_audit_018_board_powered_hub_keyboard_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_BUILD_MACHINE_ADB_SERVER_LANE="$last_green_module_bind_audit_018_board_build_machine_adb_server_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_BUILD_MACHINE_FASTBOOT_LANE="$last_green_module_bind_audit_018_board_build_machine_fastboot_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_BUILD_MACHINE_USB_P_GREEN_LANE="$last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_BOARD_PIXEL_DESTRUCTIVE_WRITE_LANE="$last_green_module_bind_audit_018_board_pixel_destructive_write_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_LOCK_BUILD_MACHINE_ADB_SERVER_LANE="$last_green_module_bind_audit_018_lock_build_machine_adb_server_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_LOCK_BUILD_MACHINE_FASTBOOT_LANE="$last_green_module_bind_audit_018_lock_build_machine_fastboot_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_LOCK_BUILD_MACHINE_USB_P_GREEN_LANE="$last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane" \
        P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_LOCK_PIXEL_DESTRUCTIVE_WRITE_LANE="$last_green_module_bind_audit_018_lock_pixel_destructive_write_lane" \
        P_MUSTANG_GREEN_STATUS_SOURCE="$last_green_status_source" \
        P_MUSTANG_GREEN_SUPERVISOR_STATUS_CHECK_TIMEOUT_SECONDS="$last_green_supervisor_status_check_timeout_seconds" \
        P_MUSTANG_GREEN_SUPERVISOR_FINAL_RESULT="$last_green_supervisor_final_result" \
        P_MUSTANG_GREEN_SUPERVISOR_ACTION_RESULT="$last_green_supervisor_action_result" \
        P_MUSTANG_GREEN_SUPERVISOR_PROGRESS_AGE_SECONDS="$last_green_supervisor_progress_age_seconds" \
        P_MUSTANG_GREEN_SUPERVISOR_PROGRESS_STALE="$last_green_supervisor_progress_stale" \
        P_MUSTANG_GREEN_SUPERVISOR_LAST_ACTION="$last_green_supervisor_last_action" \
        P_MUSTANG_GREEN_SUPERVISOR_LAST_ACTION_RESULT="$last_green_supervisor_last_action_result" \
        P_MUSTANG_GREEN_LANE_STATUS="$last_green_lane_status" \
        P_MUSTANG_GREEN_NEXT_OPERATOR_ACTION="$last_green_next_operator_action" \
        P_MUSTANG_GREEN_RECAPTURE_RESULT="$last_green_recapture_result" \
        P_MUSTANG_GREEN_QUALIFICATION_RESULT="$last_green_qualification_result" \
        P_MUSTANG_GREEN_MAX77759_RESULT="$last_green_max77759_result" \
        P_MUSTANG_GREEN_MAX77759_GATE_GAP_COUNT="$last_green_max77759_gate_gap_count" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_RESULT="$last_green_max77759_review_result" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_PASS_COUNT="$last_green_max77759_review_pass_count" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_GAP_COUNT="$last_green_max77759_review_gap_count" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_VERDICT="$last_green_max77759_review_candidate_verdict" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_DOWNSTREAM="$last_green_max77759_review_candidate_downstream" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_HID="$last_green_max77759_review_candidate_hid" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_INPUT="$last_green_max77759_review_candidate_input" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_USB_COMM_TRUE="$last_green_max77759_review_candidate_usb_comm_true" \
        P_MUSTANG_GREEN_MAX77759_REVIEW_PASSED="$last_green_max77759_review_passed" \
        P_MUSTANG_GREEN_D6_AUDIT_RESULT="$last_green_d6_audit_result" \
        P_MUSTANG_GREEN_D6_AUDIT_PASS_COUNT="$last_green_d6_audit_pass_count" \
        P_MUSTANG_GREEN_D6_AUDIT_GAP_COUNT="$last_green_d6_audit_gap_count" \
        P_MUSTANG_INTAKE_RESULT="$last_intake_result" \
        P_MUSTANG_D6_ROOTFS_BUNDLE="$last_d6_rootfs_bundle" \
        P_MUSTANG_D6_ROOTFS_EXPECTED_SOURCE_REF="$last_d6_rootfs_expected_source_ref" \
        P_MUSTANG_D6_ROOTFS_EXPECTED_DOC_PATH="$last_d6_rootfs_expected_doc_path" \
        P_MUSTANG_D6_AUDIT_RESULT="$last_d6_audit_result" \
        P_MUSTANG_D6_AUDIT_SOURCE_REF="$last_d6_audit_source_ref" \
        P_MUSTANG_D6_AUDIT_SOURCE_REF_STATUS="$last_d6_audit_source_ref_status" \
        P_MUSTANG_D6_AUDIT_PASS_COUNT="$last_d6_audit_pass_count" \
        P_MUSTANG_D6_AUDIT_GAP_COUNT="$last_d6_audit_gap_count" \
        P_MUSTANG_D6_AUDIT_GAP_KEYS="$last_d6_audit_gap_keys" \
        P_MUSTANG_D6_AUDIT_MINIMUM_NEXT_STEP="$last_d6_audit_minimum_next_step" \
        P_MUSTANG_D6_AUDIT_LOG="$last_d6_audit_log" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_AUTHORITY="$last_d6_audit_effective_authority" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_RESULT="$last_d6_audit_effective_result" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF="$last_d6_audit_effective_source_ref" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF_STATUS="$last_d6_audit_effective_source_ref_status" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_PASS_COUNT="$last_d6_audit_effective_pass_count" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_GAP_COUNT="$last_d6_audit_effective_gap_count" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_GAP_KEYS="$last_d6_audit_effective_gap_keys" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_LOG="$last_d6_audit_effective_log" \
        P_MUSTANG_D6_AUDIT_EFFECTIVE_MINIMUM_NEXT_STEP="$last_d6_audit_effective_minimum_next_step" \
        P_MUSTANG_STATUS_FILE="$last_status_file" \
        P_MUSTANG_BLOCKER_SUMMARY_FILE="$last_blocker_summary_file" \
        P_MUSTANG_SUMMARY_FILE="$SUMMARY_FILE" \
        P_MUSTANG_PROGRESS_FILE="$PROGRESS_FILE" \
        sh -c "$STATUS_CHANGE_COMMAND"
    command_rc=$?
    set -e

    summary_set final_status_change_command_rc "$command_rc"
    printf 'status_change_command_rc=%s\n' "$command_rc"
}

{
    echo "timestamp_utc=$STAMP"
    echo "status_root=$STATUS_ROOT"
    echo "run_dir=$RUN_DIR"
    echo "progress_file=$PROGRESS_FILE"
    echo "interval_seconds=$INTERVAL_SECONDS"
    echo "max_iterations=$MAX_ITERATIONS"
    echo "check_device=$CHECK_DEVICE"
    echo "baseline_status=$BASELINE_STATUS"
    echo "status_change_command=${STATUS_CHANGE_COMMAND:-none}"
} >"$SUMMARY_FILE"

last_status=missing
last_status_file=missing
last_exit_code=missing
last_next_p_mustang_action=missing
last_mustang_018_result=missing
last_mustang_018_gate_gap_count=missing
last_mustang_018_summary_source_ref=missing
last_mustang_018_source_ref=missing
last_mustang_018_source_ref_status=missing
last_source_ref_blocker=missing
last_source_ref_blockers=missing
last_blocker_reason=missing
last_safe_unattended_action=missing
last_board_claim_blocker_expiries=missing
last_lock_blocker_expiries=missing
last_board_claim_blocker_expired_resources=missing
last_board_claim_blocker_missing_expiry_resources=missing
last_lock_blocker_expired_resources=missing
last_lock_blocker_missing_expiry_resources=missing
last_blocking_claims_release_after_utc=missing
last_attended_preflight_effective_authority=missing
last_attended_preflight_effective_status=missing
last_attended_preflight_effective_gap_count=missing
last_attended_preflight_effective_gaps=missing
last_mustang_018_attended_preflight_status=missing
last_mustang_018_attended_preflight_gap_count=missing
last_mustang_018_attended_preflight_gaps=missing
last_mustang_018_required_board_resources=missing
last_mustang_018_required_lock_resources=missing
last_mustang_018_attended_execute_command=missing
last_mustang_018_claim_plan_command=missing
last_mustang_018_wakeup_packet_command=missing
last_mustang_018_build_machine_wakeup_packet_command=missing
last_mustang_018_build_machine_wakeup_authoritative_summary=missing
last_mustang_018_build_machine_wakeup_summary=missing
last_mustang_018_build_machine_wakeup_summary_source=missing
last_mustang_018_build_machine_wakeup_summary_kind=missing
last_mustang_018_build_machine_wakeup_freshness_result=missing
last_mustang_018_build_machine_wakeup_freshness_gap_count=missing
last_mustang_018_build_machine_wakeup_freshness_gaps=missing
last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref=missing
last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path=missing
last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=missing
last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=missing
set_build_machine_wakeup_remote_d6_checklist_missing
last_mustang_018_build_machine_wakeup_local_d6_audit_log=missing
last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file=missing
last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file=missing
last_mustang_018_build_machine_wakeup_local_candidate_scan_file=missing
last_remote_claim_plan_evidence=missing
last_remote_claim_plan_evidence_status=missing
last_remote_claim_plan_since_utc=missing
last_remote_claim_plan_expires_utc=missing
last_claim_plan_now_utc=missing
last_claim_plan_expiry_status=missing
last_claim_plan_apply_policy=missing
last_remote_attended_preflight_status=missing
last_remote_attended_preflight_gap_count=missing
last_remote_attended_preflight_gaps=missing
last_remote_candidate_scan_result=missing
last_remote_candidate_scan_scanned=missing
last_remote_candidate_scan_ready=missing
last_remote_candidate_scan_malformed=missing
last_remote_candidate_scan_file=missing
last_remote_other_lane_claim_holders=missing
last_remote_green_lane_status=missing
last_remote_green_next_operator_action=missing
last_remote_green_018_latest_result=missing
last_remote_green_018_latest_age_seconds=missing
last_remote_green_018_latest_stale=missing
last_remote_green_018_review_current=missing
last_remote_green_018_review_freshness_result=missing
last_remote_green_018_review_next_result=missing
last_remote_green_018_review_next_candidate=missing
last_remote_green_018_review_phone_run_authorized=missing
last_green_018_review_effective_authority=missing
last_green_018_review_effective_next_result=missing
last_green_018_review_effective_next_candidate=missing
last_green_018_review_effective_phone_run_authorized=missing
last_green_018_review_effective_discriminator_summary=missing
last_mustang_018_preflight_ready_check=missing
last_mustang_018_review_packet_status=missing
last_mustang_018_review_packet_result=missing
last_mustang_018_review_packet_next_candidate=missing
last_mustang_018_review_packet_next_action=missing
last_mustang_018_review_packet_phone_run_authorized=missing
last_mustang_018_review_packet_remote_summary=missing
last_mustang_018_review_packet_role_switch_waiting_supplier_values=missing
last_mustang_018_review_packet_role_switch_waiting_supplier_active=missing
last_mustang_018_review_packet_role_switch_device_links=missing
last_mustang_018_review_packet_tcpm_debug_mux_host=missing
last_mustang_018_review_packet_tcpm_debug_pd_traffic=missing
last_mustang_018_review_packet_tcpm_debug_usb_comm_false=missing
last_mustang_018_review_packet_tcpm_debug_usb_comm_true=missing
last_mustang_018_review_packet_tcpc_regmap_present=missing
last_mustang_018_review_packet_tcpc_regmap_range_0_95=missing
last_mustang_018_probe_boot_status=missing
last_mustang_018_probe_boot_policy=missing
last_mustang_018_probe_boot_policy_status=missing
last_mustang_018_probe_boot_force_usb_comm_capable=missing
last_mustang_018_board_operator_status=missing
last_mustang_018_board_operator_lane=missing
last_mustang_018_board_powered_hub_keyboard_lane=missing
last_mustang_018_board_build_machine_adb_server_lane=missing
last_mustang_018_board_build_machine_fastboot_lane=missing
last_mustang_018_board_build_machine_usb_p_mustang_lane=missing
last_mustang_018_board_pixel_destructive_write_lane=missing
last_mustang_018_lock_build_machine_adb_server_lane=missing
last_mustang_018_lock_build_machine_fastboot_lane=missing
last_mustang_018_lock_build_machine_usb_p_mustang_lane=missing
last_mustang_018_lock_pixel_destructive_write_lane=missing
last_green_module_bind_audit_018_summary=missing
last_green_module_bind_audit_018_result=missing
last_green_module_bind_audit_018_gate_gap_count=missing
last_green_module_bind_audit_018_qualification_result=missing
last_green_module_bind_audit_018_probe_init_boot_status=missing
last_green_module_bind_audit_018_probe_boot_status=missing
last_green_module_bind_audit_018_stock_init_boot_status=missing
last_green_module_bind_audit_018_artifact_sha256s_status=missing
last_green_module_bind_audit_018_board_operator_lane=missing
last_green_module_bind_audit_018_board_powered_hub_keyboard_lane=missing
last_green_module_bind_audit_018_board_build_machine_adb_server_lane=missing
last_green_module_bind_audit_018_board_build_machine_fastboot_lane=missing
last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane=missing
last_green_module_bind_audit_018_board_pixel_destructive_write_lane=missing
last_green_module_bind_audit_018_lock_build_machine_adb_server_lane=missing
last_green_module_bind_audit_018_lock_build_machine_fastboot_lane=missing
last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane=missing
last_green_module_bind_audit_018_lock_pixel_destructive_write_lane=missing
last_green_status_source=missing
last_green_supervisor_status_check_timeout_seconds=missing
last_green_supervisor_final_result=missing
last_green_supervisor_action_result=missing
last_green_supervisor_progress_age_seconds=missing
last_green_supervisor_progress_stale=missing
last_green_supervisor_last_action=missing
last_green_supervisor_last_action_result=missing
last_green_lane_status=missing
last_green_next_operator_action=missing
last_green_recapture_result=missing
last_green_qualification_result=missing
last_green_max77759_result=missing
last_green_max77759_gate_gap_count=missing
last_green_max77759_review_result=missing
last_green_max77759_review_pass_count=missing
last_green_max77759_review_gap_count=missing
last_green_max77759_review_candidate_verdict=missing
last_green_max77759_review_candidate_downstream=missing
last_green_max77759_review_candidate_hid=missing
last_green_max77759_review_candidate_input=missing
last_green_max77759_review_candidate_usb_comm_true=missing
last_green_max77759_review_passed=missing
last_green_d6_audit_result=missing
last_green_d6_audit_pass_count=missing
last_green_d6_audit_gap_count=missing
last_intake_result=missing
last_d6_rootfs_bundle=missing
last_d6_rootfs_expected_source_ref=missing
last_d6_rootfs_expected_doc_path=missing
last_d6_audit_result=missing
last_d6_audit_source_ref=missing
last_d6_audit_source_ref_status=missing
last_d6_audit_pass_count=missing
last_d6_audit_gap_count=missing
last_d6_audit_gap_keys=missing
last_d6_audit_minimum_next_step=missing
last_d6_audit_log=missing
last_d6_audit_effective_authority=missing
last_d6_audit_effective_result=missing
last_d6_audit_effective_source_ref=missing
last_d6_audit_effective_source_ref_status=missing
last_d6_audit_effective_pass_count=missing
last_d6_audit_effective_gap_count=missing
last_d6_audit_effective_gap_keys=missing
last_d6_audit_effective_log=missing
last_d6_audit_effective_minimum_next_step=missing
last_blocker_summary_file=missing

iteration=1
while [ "$iteration" -le "$MAX_ITERATIONS" ]; do
    iter_stamp="$(date -u +%Y%m%dT%H%M%SZ)"
    status_file="$RUN_DIR/p-mustang-status-$iter_stamp.txt"
    log_file="$RUN_DIR/p-mustang-status-$iter_stamp.log"
    blocker_summary_file="$RUN_DIR/p-mustang-018-blocker-summary-$iter_stamp.txt"
    args=(--status-file "$status_file")
    if [ "$CHECK_DEVICE" = yes ]; then
        args+=(--check-device)
    fi

    set +e
    "$STATUS_CHECKER" "${args[@]}" >"$log_file" 2>&1
    checker_rc=$?
    set -e

    last_status_file="$status_file"
    last_exit_code="$checker_rc"
    if [ -f "$status_file" ]; then
        last_status="$(summary_value lane_status "$status_file")"
        last_next_p_mustang_action="$(summary_value next_p_mustang_action "$status_file")"
        last_mustang_018_result="$(summary_value mustang_018_result "$status_file")"
        last_mustang_018_gate_gap_count="$(summary_value mustang_018_gate_gap_count "$status_file")"
        last_mustang_018_summary_source_ref="$(summary_value mustang_018_summary_source_ref "$status_file")"
        last_mustang_018_source_ref="$(summary_value mustang_018_source_ref "$status_file")"
        last_mustang_018_source_ref_status="$(summary_value mustang_018_source_ref_status "$status_file")"
        last_mustang_018_attended_preflight_status="$(summary_value mustang_018_attended_preflight_status "$status_file")"
        last_mustang_018_attended_preflight_gap_count="$(summary_value mustang_018_attended_preflight_gap_count "$status_file")"
        last_mustang_018_attended_preflight_gaps="$(summary_value mustang_018_attended_preflight_gaps "$status_file")"
        last_mustang_018_required_board_resources="$(summary_value mustang_018_required_board_resources "$status_file")"
        last_mustang_018_required_lock_resources="$(summary_value mustang_018_required_lock_resources "$status_file")"
        last_mustang_018_attended_execute_command="$(summary_value mustang_018_attended_execute_command "$status_file")"
        last_mustang_018_claim_plan_command="$(summary_value mustang_018_claim_plan_command "$status_file")"
        last_mustang_018_wakeup_packet_command="$(summary_value mustang_018_wakeup_packet_command "$status_file")"
        last_mustang_018_build_machine_wakeup_packet_command="$(summary_value mustang_018_build_machine_wakeup_packet_command "$status_file")"
        last_mustang_018_build_machine_wakeup_authoritative_summary="$(summary_value mustang_018_build_machine_wakeup_authoritative_summary "$status_file")"
        last_mustang_018_build_machine_wakeup_summary="$(summary_value mustang_018_build_machine_wakeup_summary "$status_file")"
        last_mustang_018_build_machine_wakeup_summary_source="$(summary_value mustang_018_build_machine_wakeup_summary_source "$status_file")"
        last_mustang_018_build_machine_wakeup_summary_kind="$(summary_value mustang_018_build_machine_wakeup_summary_kind "$status_file")"
        last_mustang_018_build_machine_wakeup_freshness_result="$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
        last_mustang_018_build_machine_wakeup_freshness_gap_count="$(summary_value mustang_018_build_machine_wakeup_freshness_gap_count "$status_file")"
        last_mustang_018_build_machine_wakeup_freshness_gaps="$(summary_value mustang_018_build_machine_wakeup_freshness_gaps "$status_file")"
        last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref="$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$status_file")"
        last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path="$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$status_file")"
        last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches="$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$status_file")"
        last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches="$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$status_file")"
        read_build_machine_wakeup_remote_d6_checklist_statuses "$status_file"
        last_mustang_018_build_machine_wakeup_local_d6_audit_log="$(summary_value mustang_018_build_machine_wakeup_local_d6_audit_log "$status_file")"
        last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file="$(summary_value mustang_018_build_machine_wakeup_local_d6_audit_gap_file "$status_file")"
        last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file="$(summary_value mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file "$status_file")"
        last_mustang_018_build_machine_wakeup_local_candidate_scan_file="$(summary_value mustang_018_build_machine_wakeup_local_candidate_scan_file "$status_file")"
        last_remote_claim_plan_evidence="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence "$status_file")"
        last_remote_claim_plan_evidence_status="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "$status_file")"
        last_remote_claim_plan_since_utc="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_since_utc "$status_file")"
        last_remote_claim_plan_expires_utc="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc "$status_file")"
        last_claim_plan_now_utc="$(summary_value mustang_018_build_machine_wakeup_claim_plan_now_utc "$status_file")"
        last_claim_plan_expiry_status="$(summary_value mustang_018_build_machine_wakeup_claim_plan_expiry_status "$status_file")"
        last_claim_plan_apply_policy="$(summary_value mustang_018_build_machine_wakeup_claim_plan_apply_policy "$status_file")"
        last_remote_attended_preflight_status="$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_status "$status_file")"
        last_remote_attended_preflight_gap_count="$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count "$status_file")"
        last_remote_attended_preflight_gaps="$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_gaps "$status_file")"
        last_remote_candidate_scan_result="$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_result "$status_file")"
        last_remote_candidate_scan_scanned="$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_scanned "$status_file")"
        last_remote_candidate_scan_ready="$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_ready "$status_file")"
        last_remote_candidate_scan_malformed="$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_malformed "$status_file")"
        last_remote_candidate_scan_file="$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_file "$status_file")"
        last_remote_other_lane_claim_holders="$(summary_value mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$status_file")"
        last_remote_green_lane_status="$(summary_value mustang_018_build_machine_wakeup_remote_green_lane_status "$status_file")"
        last_remote_green_next_operator_action="$(summary_value mustang_018_build_machine_wakeup_remote_green_next_operator_action "$status_file")"
        last_remote_green_018_latest_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result "$status_file")"
        last_remote_green_018_latest_age_seconds="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds "$status_file")"
        last_remote_green_018_latest_stale="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$status_file")"
        last_remote_green_018_review_current="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current "$status_file")"
        last_remote_green_018_review_freshness_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$status_file")"
        last_remote_green_018_review_next_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "$status_file")"
        last_remote_green_018_review_next_candidate="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate "$status_file")"
        last_remote_green_018_review_phone_run_authorized="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized "$status_file")"
        last_green_018_review_effective_authority="$(summary_value green_module_bind_audit_018_review_effective_authority "$status_file")"
        last_green_018_review_effective_next_result="$(summary_value green_module_bind_audit_018_review_effective_next_result "$status_file")"
        last_green_018_review_effective_next_candidate="$(summary_value green_module_bind_audit_018_review_effective_next_candidate "$status_file")"
        last_green_018_review_effective_phone_run_authorized="$(summary_value green_module_bind_audit_018_review_effective_phone_run_authorized "$status_file")"
        last_green_018_review_effective_discriminator_summary="$(summary_value green_module_bind_audit_018_review_effective_discriminator_summary "$status_file")"
        last_mustang_018_preflight_ready_check="$(summary_value mustang_018_preflight_ready_check "$status_file")"
        last_mustang_018_review_packet_status="$(summary_value mustang_018_review_packet_status "$status_file")"
        last_mustang_018_review_packet_result="$(summary_value mustang_018_review_packet_result "$status_file")"
        last_mustang_018_review_packet_next_candidate="$(summary_value mustang_018_review_packet_next_candidate "$status_file")"
        last_mustang_018_review_packet_next_action="$(summary_value mustang_018_review_packet_next_action "$status_file")"
        last_mustang_018_review_packet_phone_run_authorized="$(summary_value mustang_018_review_packet_phone_run_authorized "$status_file")"
        last_mustang_018_review_packet_remote_summary="$(summary_value mustang_018_review_packet_remote_summary "$status_file")"
        last_mustang_018_review_packet_role_switch_waiting_supplier_values="$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_values "$status_file")"
        last_mustang_018_review_packet_role_switch_waiting_supplier_active="$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_active "$status_file")"
        last_mustang_018_review_packet_role_switch_device_links="$(summary_value mustang_018_review_packet_role_switch_device_links "$status_file")"
        last_mustang_018_review_packet_tcpm_debug_mux_host="$(summary_value mustang_018_review_packet_tcpm_debug_mux_host "$status_file")"
        last_mustang_018_review_packet_tcpm_debug_pd_traffic="$(summary_value mustang_018_review_packet_tcpm_debug_pd_traffic "$status_file")"
        last_mustang_018_review_packet_tcpm_debug_usb_comm_false="$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_false "$status_file")"
        last_mustang_018_review_packet_tcpm_debug_usb_comm_true="$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_true "$status_file")"
        last_mustang_018_review_packet_tcpc_regmap_present="$(summary_value mustang_018_review_packet_tcpc_regmap_present "$status_file")"
        last_mustang_018_review_packet_tcpc_regmap_range_0_95="$(summary_value mustang_018_review_packet_tcpc_regmap_range_0_95 "$status_file")"
        last_mustang_018_probe_boot_status="$(summary_value mustang_018_probe_boot_status "$status_file")"
        last_mustang_018_probe_boot_policy="$(summary_value mustang_018_probe_boot_policy "$status_file")"
        last_mustang_018_probe_boot_policy_status="$(summary_value mustang_018_probe_boot_policy_status "$status_file")"
        last_mustang_018_probe_boot_force_usb_comm_capable="$(summary_value mustang_018_probe_boot_force_usb_comm_capable "$status_file")"
        last_mustang_018_board_operator_status="$(summary_value mustang_018_board_operator_status "$status_file")"
        last_mustang_018_board_operator_lane="$(summary_value mustang_018_board_operator_lane "$status_file")"
        last_mustang_018_board_powered_hub_keyboard_lane="$(summary_value mustang_018_board_powered-hub-keyboard_lane "$status_file")"
        last_mustang_018_board_build_machine_adb_server_lane="$(summary_value mustang_018_board_build-machine-adb-server_lane "$status_file")"
        last_mustang_018_board_build_machine_fastboot_lane="$(summary_value mustang_018_board_build-machine-fastboot_lane "$status_file")"
        last_mustang_018_board_build_machine_usb_p_mustang_lane="$(summary_value mustang_018_board_build-machine-usb-p-mustang_lane "$status_file")"
        last_mustang_018_board_pixel_destructive_write_lane="$(summary_value mustang_018_board_pixel-destructive-write_lane "$status_file")"
        last_mustang_018_lock_build_machine_adb_server_lane="$(summary_value mustang_018_lock_build-machine-adb-server_lane "$status_file")"
        last_mustang_018_lock_build_machine_fastboot_lane="$(summary_value mustang_018_lock_build-machine-fastboot_lane "$status_file")"
        last_mustang_018_lock_build_machine_usb_p_mustang_lane="$(summary_value mustang_018_lock_build-machine-usb-p-mustang_lane "$status_file")"
        last_mustang_018_lock_pixel_destructive_write_lane="$(summary_value mustang_018_lock_pixel-destructive-write_lane "$status_file")"
        last_green_module_bind_audit_018_summary="$(summary_value green_module_bind_audit_018_summary "$status_file")"
        last_green_module_bind_audit_018_result="$(summary_value green_module_bind_audit_018_result "$status_file")"
        last_green_module_bind_audit_018_gate_gap_count="$(summary_value green_module_bind_audit_018_gate_gap_count "$status_file")"
        last_green_module_bind_audit_018_qualification_result="$(summary_value green_module_bind_audit_018_qualification_result "$status_file")"
        last_green_module_bind_audit_018_probe_init_boot_status="$(summary_value green_module_bind_audit_018_probe_init_boot_status "$status_file")"
        last_green_module_bind_audit_018_probe_boot_status="$(summary_value green_module_bind_audit_018_probe_boot_status "$status_file")"
        last_green_module_bind_audit_018_stock_init_boot_status="$(summary_value green_module_bind_audit_018_stock_init_boot_status "$status_file")"
        last_green_module_bind_audit_018_artifact_sha256s_status="$(summary_value green_module_bind_audit_018_artifact_sha256s_status "$status_file")"
        last_green_module_bind_audit_018_board_operator_lane="$(summary_value green_module_bind_audit_018_board_operator_lane "$status_file")"
        last_green_module_bind_audit_018_board_powered_hub_keyboard_lane="$(summary_value green_module_bind_audit_018_board_powered-hub-keyboard_lane "$status_file")"
        last_green_module_bind_audit_018_board_build_machine_adb_server_lane="$(summary_value green_module_bind_audit_018_board_build-machine-adb-server_lane "$status_file")"
        last_green_module_bind_audit_018_board_build_machine_fastboot_lane="$(summary_value green_module_bind_audit_018_board_build-machine-fastboot_lane "$status_file")"
        last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane="$(summary_value green_module_bind_audit_018_board_build-machine-usb-p-green_lane "$status_file")"
        last_green_module_bind_audit_018_board_pixel_destructive_write_lane="$(summary_value green_module_bind_audit_018_board_pixel-destructive-write_lane "$status_file")"
        last_green_module_bind_audit_018_lock_build_machine_adb_server_lane="$(summary_value green_module_bind_audit_018_lock_build-machine-adb-server_lane "$status_file")"
        last_green_module_bind_audit_018_lock_build_machine_fastboot_lane="$(summary_value green_module_bind_audit_018_lock_build-machine-fastboot_lane "$status_file")"
        last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane="$(summary_value green_module_bind_audit_018_lock_build-machine-usb-p-green_lane "$status_file")"
        last_green_module_bind_audit_018_lock_pixel_destructive_write_lane="$(summary_value green_module_bind_audit_018_lock_pixel-destructive-write_lane "$status_file")"
        last_green_status_source="$(summary_value green_status_source "$status_file")"
        last_green_supervisor_status_check_timeout_seconds="$(summary_value green_supervisor_status_check_timeout_seconds "$status_file")"
        last_green_supervisor_final_result="$(summary_value green_supervisor_final_result "$status_file")"
        last_green_supervisor_action_result="$(summary_value green_supervisor_action_result "$status_file")"
        last_green_supervisor_progress_age_seconds="$(summary_value green_supervisor_progress_age_seconds "$status_file")"
        last_green_supervisor_progress_stale="$(summary_value green_supervisor_progress_stale "$status_file")"
        last_green_supervisor_last_action="$(summary_value green_supervisor_last_action "$status_file")"
        last_green_supervisor_last_action_result="$(summary_value green_supervisor_last_action_result "$status_file")"
        last_green_lane_status="$(summary_value green_lane_status "$status_file")"
        last_green_next_operator_action="$(summary_value green_next_operator_action "$status_file")"
        last_green_recapture_result="$(summary_value green_recapture_result "$status_file")"
        last_green_qualification_result="$(summary_value green_qualification_result "$status_file")"
        last_green_max77759_result="$(summary_value green_max77759_result "$status_file")"
        last_green_max77759_gate_gap_count="$(summary_value green_max77759_gate_gap_count "$status_file")"
        last_green_max77759_review_result="$(summary_value green_max77759_review_result "$status_file")"
        last_green_max77759_review_pass_count="$(summary_value green_max77759_review_pass_count "$status_file")"
        last_green_max77759_review_gap_count="$(summary_value green_max77759_review_gap_count "$status_file")"
        last_green_max77759_review_candidate_verdict="$(summary_value green_max77759_review_candidate_verdict "$status_file")"
        last_green_max77759_review_candidate_downstream="$(summary_value green_max77759_review_candidate_downstream "$status_file")"
        last_green_max77759_review_candidate_hid="$(summary_value green_max77759_review_candidate_hid "$status_file")"
        last_green_max77759_review_candidate_input="$(summary_value green_max77759_review_candidate_input "$status_file")"
        last_green_max77759_review_candidate_usb_comm_true="$(summary_value green_max77759_review_candidate_usb_comm_true "$status_file")"
        last_green_max77759_review_passed="$(summary_value green_max77759_review_passed "$status_file")"
        last_green_d6_audit_result="$(summary_value green_d6_audit_result "$status_file")"
        last_green_d6_audit_pass_count="$(summary_value green_d6_audit_pass_count "$status_file")"
        last_green_d6_audit_gap_count="$(summary_value green_d6_audit_gap_count "$status_file")"
        last_intake_result="$(summary_value intake_result "$status_file")"
        last_d6_rootfs_bundle="$(summary_value d6_rootfs_bundle "$status_file")"
        last_d6_rootfs_expected_source_ref="$(summary_value d6_rootfs_expected_source_ref "$status_file")"
        last_d6_rootfs_expected_doc_path="$(summary_value d6_rootfs_expected_doc_path "$status_file")"
        last_d6_audit_result="$(summary_value d6_audit_result "$status_file")"
        last_d6_audit_source_ref="$(summary_value d6_audit_source_ref "$status_file")"
        last_d6_audit_source_ref_status="$(summary_value d6_audit_source_ref_status "$status_file")"
        last_d6_audit_pass_count="$(summary_value d6_audit_pass_count "$status_file")"
        last_d6_audit_gap_count="$(summary_value d6_audit_gap_count "$status_file")"
        last_d6_audit_gap_keys="$(summary_value d6_audit_gap_keys "$status_file")"
        last_d6_audit_minimum_next_step="$(summary_value d6_audit_minimum_next_step "$status_file")"
        last_d6_audit_log="$(summary_value d6_audit_log "$status_file")"
        last_d6_audit_effective_authority="$(summary_value d6_audit_effective_authority "$status_file")"
        last_d6_audit_effective_result="$(summary_value d6_audit_effective_result "$status_file")"
        last_d6_audit_effective_source_ref="$(summary_value d6_audit_effective_source_ref "$status_file")"
        last_d6_audit_effective_source_ref_status="$(summary_value d6_audit_effective_source_ref_status "$status_file")"
        last_d6_audit_effective_pass_count="$(summary_value d6_audit_effective_pass_count "$status_file")"
        last_d6_audit_effective_gap_count="$(summary_value d6_audit_effective_gap_count "$status_file")"
        last_d6_audit_effective_gap_keys="$(summary_value d6_audit_effective_gap_keys "$status_file")"
        last_d6_audit_effective_log="$(summary_value d6_audit_effective_log "$status_file")"
        last_d6_audit_effective_minimum_next_step="$(summary_value d6_audit_effective_minimum_next_step "$status_file")"
    else
        last_status=missing
        last_next_p_mustang_action=missing
        last_mustang_018_result=missing
        last_mustang_018_gate_gap_count=missing
        last_mustang_018_summary_source_ref=missing
        last_mustang_018_source_ref=missing
        last_mustang_018_source_ref_status=missing
        last_mustang_018_attended_preflight_status=missing
        last_mustang_018_attended_preflight_gap_count=missing
        last_mustang_018_attended_preflight_gaps=missing
        last_mustang_018_required_board_resources=missing
        last_mustang_018_required_lock_resources=missing
        last_mustang_018_attended_execute_command=missing
        last_mustang_018_claim_plan_command=missing
        last_mustang_018_wakeup_packet_command=missing
        last_mustang_018_build_machine_wakeup_packet_command=missing
        last_mustang_018_build_machine_wakeup_authoritative_summary=missing
        last_mustang_018_build_machine_wakeup_summary=missing
        last_mustang_018_build_machine_wakeup_summary_source=missing
        last_mustang_018_build_machine_wakeup_summary_kind=missing
        last_mustang_018_build_machine_wakeup_freshness_result=missing
        last_mustang_018_build_machine_wakeup_freshness_gap_count=missing
        last_mustang_018_build_machine_wakeup_freshness_gaps=missing
        last_mustang_018_build_machine_wakeup_expected_rootfs_source_ref=missing
        last_mustang_018_build_machine_wakeup_expected_rootfs_doc_path=missing
        last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=missing
        last_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=missing
        set_build_machine_wakeup_remote_d6_checklist_missing
        last_mustang_018_build_machine_wakeup_local_d6_audit_log=missing
        last_mustang_018_build_machine_wakeup_local_d6_audit_gap_file=missing
        last_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file=missing
        last_mustang_018_build_machine_wakeup_local_candidate_scan_file=missing
        last_remote_claim_plan_evidence=missing
        last_remote_claim_plan_evidence_status=missing
        last_remote_claim_plan_since_utc=missing
        last_remote_claim_plan_expires_utc=missing
        last_claim_plan_now_utc=missing
        last_claim_plan_expiry_status=missing
        last_claim_plan_apply_policy=missing
        last_remote_attended_preflight_status=missing
        last_remote_attended_preflight_gap_count=missing
        last_remote_attended_preflight_gaps=missing
        last_remote_candidate_scan_result=missing
        last_remote_candidate_scan_scanned=missing
        last_remote_candidate_scan_ready=missing
        last_remote_candidate_scan_malformed=missing
        last_remote_candidate_scan_file=missing
        last_remote_other_lane_claim_holders=missing
        last_remote_green_lane_status=missing
        last_remote_green_next_operator_action=missing
        last_remote_green_018_latest_result=missing
        last_remote_green_018_latest_age_seconds=missing
        last_remote_green_018_latest_stale=missing
        last_remote_green_018_review_current=missing
        last_remote_green_018_review_freshness_result=missing
        last_remote_green_018_review_next_result=missing
        last_remote_green_018_review_next_candidate=missing
        last_remote_green_018_review_phone_run_authorized=missing
        last_green_018_review_effective_authority=missing
        last_green_018_review_effective_next_result=missing
        last_green_018_review_effective_next_candidate=missing
        last_green_018_review_effective_phone_run_authorized=missing
        last_green_018_review_effective_discriminator_summary=missing
        last_mustang_018_preflight_ready_check=missing
        last_mustang_018_review_packet_status=missing
        last_mustang_018_review_packet_result=missing
        last_mustang_018_review_packet_next_candidate=missing
        last_mustang_018_review_packet_next_action=missing
        last_mustang_018_review_packet_phone_run_authorized=missing
        last_mustang_018_review_packet_remote_summary=missing
        last_mustang_018_review_packet_role_switch_waiting_supplier_values=missing
        last_mustang_018_review_packet_role_switch_waiting_supplier_active=missing
        last_mustang_018_review_packet_role_switch_device_links=missing
        last_mustang_018_review_packet_tcpm_debug_mux_host=missing
        last_mustang_018_review_packet_tcpm_debug_pd_traffic=missing
        last_mustang_018_review_packet_tcpm_debug_usb_comm_false=missing
        last_mustang_018_review_packet_tcpm_debug_usb_comm_true=missing
        last_mustang_018_review_packet_tcpc_regmap_present=missing
        last_mustang_018_review_packet_tcpc_regmap_range_0_95=missing
        last_mustang_018_probe_boot_status=missing
        last_mustang_018_probe_boot_policy=missing
        last_mustang_018_probe_boot_policy_status=missing
        last_mustang_018_probe_boot_force_usb_comm_capable=missing
        last_mustang_018_board_operator_status=missing
        last_mustang_018_board_operator_lane=missing
        last_mustang_018_board_powered_hub_keyboard_lane=missing
        last_mustang_018_board_build_machine_adb_server_lane=missing
        last_mustang_018_board_build_machine_fastboot_lane=missing
        last_mustang_018_board_build_machine_usb_p_mustang_lane=missing
        last_mustang_018_board_pixel_destructive_write_lane=missing
        last_mustang_018_lock_build_machine_adb_server_lane=missing
        last_mustang_018_lock_build_machine_fastboot_lane=missing
        last_mustang_018_lock_build_machine_usb_p_mustang_lane=missing
        last_mustang_018_lock_pixel_destructive_write_lane=missing
        last_green_module_bind_audit_018_summary=missing
        last_green_module_bind_audit_018_result=missing
        last_green_module_bind_audit_018_gate_gap_count=missing
        last_green_module_bind_audit_018_qualification_result=missing
        last_green_module_bind_audit_018_probe_init_boot_status=missing
        last_green_module_bind_audit_018_probe_boot_status=missing
        last_green_module_bind_audit_018_stock_init_boot_status=missing
        last_green_module_bind_audit_018_artifact_sha256s_status=missing
        last_green_module_bind_audit_018_board_operator_lane=missing
        last_green_module_bind_audit_018_board_powered_hub_keyboard_lane=missing
        last_green_module_bind_audit_018_board_build_machine_adb_server_lane=missing
        last_green_module_bind_audit_018_board_build_machine_fastboot_lane=missing
        last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane=missing
        last_green_module_bind_audit_018_board_pixel_destructive_write_lane=missing
        last_green_module_bind_audit_018_lock_build_machine_adb_server_lane=missing
        last_green_module_bind_audit_018_lock_build_machine_fastboot_lane=missing
        last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane=missing
        last_green_module_bind_audit_018_lock_pixel_destructive_write_lane=missing
        last_green_status_source=missing
        last_green_supervisor_status_check_timeout_seconds=missing
        last_green_supervisor_final_result=missing
        last_green_supervisor_action_result=missing
        last_green_supervisor_progress_age_seconds=missing
        last_green_supervisor_progress_stale=missing
        last_green_supervisor_last_action=missing
        last_green_supervisor_last_action_result=missing
        last_green_lane_status=missing
        last_green_next_operator_action=missing
        last_green_recapture_result=missing
        last_green_qualification_result=missing
        last_green_max77759_result=missing
        last_green_max77759_gate_gap_count=missing
        last_green_max77759_review_result=missing
        last_green_max77759_review_pass_count=missing
        last_green_max77759_review_gap_count=missing
        last_green_max77759_review_candidate_verdict=missing
        last_green_max77759_review_candidate_downstream=missing
        last_green_max77759_review_candidate_hid=missing
        last_green_max77759_review_candidate_input=missing
        last_green_max77759_review_candidate_usb_comm_true=missing
        last_green_max77759_review_passed=missing
        last_green_d6_audit_result=missing
        last_green_d6_audit_pass_count=missing
        last_green_d6_audit_gap_count=missing
        last_intake_result=missing
        last_d6_rootfs_bundle=missing
        last_d6_rootfs_expected_source_ref=missing
        last_d6_rootfs_expected_doc_path=missing
        last_d6_audit_result=missing
        last_d6_audit_source_ref=missing
        last_d6_audit_source_ref_status=missing
        last_d6_audit_pass_count=missing
        last_d6_audit_gap_count=missing
        last_d6_audit_gap_keys=missing
        last_d6_audit_minimum_next_step=missing
        last_d6_audit_log=missing
        last_d6_audit_effective_authority=missing
        last_d6_audit_effective_result=missing
        last_d6_audit_effective_source_ref=missing
        last_d6_audit_effective_source_ref_status=missing
        last_d6_audit_effective_pass_count=missing
        last_d6_audit_effective_gap_count=missing
        last_d6_audit_effective_gap_keys=missing
        last_d6_audit_effective_log=missing
        last_d6_audit_effective_minimum_next_step=missing
    fi

    write_blocker_summary "$status_file" "$blocker_summary_file"
    last_source_ref_blocker="$(summary_value source_ref_blocker "$last_blocker_summary_file")"
    last_source_ref_blockers="$(summary_value source_ref_blockers "$last_blocker_summary_file")"
    last_blocker_reason="$(summary_value blocker_reason "$last_blocker_summary_file")"
    last_safe_unattended_action="$(summary_value safe_unattended_action "$last_blocker_summary_file")"
    last_board_claim_blocker_expiries="$(summary_value board_claim_blocker_expiries "$last_blocker_summary_file")"
    last_lock_blocker_expiries="$(summary_value lock_blocker_expiries "$last_blocker_summary_file")"
    last_board_claim_blocker_expired_resources="$(summary_value board_claim_blocker_expired_resources "$last_blocker_summary_file")"
    last_board_claim_blocker_missing_expiry_resources="$(summary_value board_claim_blocker_missing_expiry_resources "$last_blocker_summary_file")"
    last_lock_blocker_expired_resources="$(summary_value lock_blocker_expired_resources "$last_blocker_summary_file")"
    last_lock_blocker_missing_expiry_resources="$(summary_value lock_blocker_missing_expiry_resources "$last_blocker_summary_file")"
    last_blocking_claims_release_after_utc="$(summary_value blocking_claims_release_after_utc "$last_blocker_summary_file")"
    last_attended_preflight_effective_authority="$(summary_value attended_preflight_effective_authority "$last_blocker_summary_file")"
    last_attended_preflight_effective_status="$(summary_value attended_preflight_effective_status "$last_blocker_summary_file")"
    last_attended_preflight_effective_gap_count="$(summary_value attended_preflight_effective_gap_count "$last_blocker_summary_file")"
    last_attended_preflight_effective_gaps="$(summary_value attended_preflight_effective_gaps "$last_blocker_summary_file")"

    printf 'iteration=%s checker_rc=%s lane_status=%s next_p_mustang_action=%s mustang_018_result=%s mustang_018_gate_gap_count=%s mustang_018_summary_source_ref=%s mustang_018_source_ref=%s mustang_018_source_ref_status=%s source_ref_blocker=%s source_ref_blockers=%s blocker_reason=%s safe_unattended_action=%s board_claim_blocker_expiries=%s lock_blocker_expiries=%s board_claim_blocker_expired_resources=%s board_claim_blocker_missing_expiry_resources=%s lock_blocker_expired_resources=%s lock_blocker_missing_expiry_resources=%s blocking_claims_release_after_utc=%s mustang_018_wakeup_packet_command=%s mustang_018_build_machine_wakeup_packet_command=%s mustang_018_build_machine_wakeup_remote_claim_plan_evidence=%s mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status=%s mustang_018_build_machine_wakeup_remote_claim_plan_since_utc=%s mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc=%s mustang_018_build_machine_wakeup_claim_plan_now_utc=%s mustang_018_build_machine_wakeup_claim_plan_expiry_status=%s mustang_018_build_machine_wakeup_claim_plan_apply_policy=%s mustang_018_build_machine_wakeup_remote_candidate_scan_result=%s mustang_018_build_machine_wakeup_remote_candidate_scan_scanned=%s mustang_018_build_machine_wakeup_remote_candidate_scan_ready=%s mustang_018_build_machine_wakeup_remote_candidate_scan_malformed=%s mustang_018_build_machine_wakeup_remote_other_lane_claim_holders=%s mustang_018_build_machine_wakeup_remote_attended_preflight_status=%s mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count=%s mustang_018_build_machine_wakeup_remote_attended_preflight_gaps=%s mustang_018_build_machine_wakeup_remote_green_lane_status=%s mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=%s mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=%s mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=%s mustang_018_attended_preflight_status=%s mustang_018_attended_preflight_gap_count=%s mustang_018_attended_preflight_gaps=%s mustang_018_board_operator_lane=%s mustang_018_board_powered-hub-keyboard_lane=%s mustang_018_board_build-machine-adb-server_lane=%s mustang_018_board_build-machine-fastboot_lane=%s mustang_018_board_build-machine-usb-p-mustang_lane=%s mustang_018_board_pixel-destructive-write_lane=%s mustang_018_lock_build-machine-adb-server_lane=%s mustang_018_lock_build-machine-fastboot_lane=%s mustang_018_lock_build-machine-usb-p-mustang_lane=%s mustang_018_lock_pixel-destructive-write_lane=%s green_module_bind_audit_018_result=%s green_module_bind_audit_018_gate_gap_count=%s green_module_bind_audit_018_qualification_result=%s green_module_bind_audit_018_board_operator_lane=%s green_module_bind_audit_018_board_powered-hub-keyboard_lane=%s green_module_bind_audit_018_board_build-machine-adb-server_lane=%s green_module_bind_audit_018_board_build-machine-fastboot_lane=%s green_module_bind_audit_018_board_build-machine-usb-p-green_lane=%s green_module_bind_audit_018_board_pixel-destructive-write_lane=%s green_module_bind_audit_018_lock_build-machine-adb-server_lane=%s green_module_bind_audit_018_lock_build-machine-fastboot_lane=%s green_module_bind_audit_018_lock_build-machine-usb-p-green_lane=%s green_module_bind_audit_018_lock_pixel-destructive-write_lane=%s green_status_source=%s green_supervisor_status_check_timeout_seconds=%s green_supervisor_final_result=%s green_supervisor_action_result=%s green_supervisor_progress_age_seconds=%s green_supervisor_progress_stale=%s green_supervisor_last_action=%s green_supervisor_last_action_result=%s green_lane_status=%s green_next_operator_action=%s green_recapture_result=%s green_qualification_result=%s green_max77759_result=%s green_max77759_gate_gap_count=%s green_max77759_review_result=%s green_max77759_review_pass_count=%s green_max77759_review_gap_count=%s green_max77759_review_candidate_verdict=%s green_max77759_review_candidate_downstream=%s green_max77759_review_candidate_hid=%s green_max77759_review_candidate_input=%s green_max77759_review_candidate_usb_comm_true=%s green_max77759_review_passed=%s green_d6_audit_result=%s green_d6_audit_pass_count=%s green_d6_audit_gap_count=%s intake_result=%s d6_rootfs_bundle=%s d6_rootfs_expected_source_ref=%s d6_rootfs_expected_doc_path=%s d6_audit_result=%s d6_audit_source_ref=%s d6_audit_source_ref_status=%s d6_audit_pass_count=%s d6_audit_gap_count=%s d6_audit_gap_keys=%s d6_audit_minimum_next_step=%s d6_audit_log=%s d6_audit_effective_authority=%s d6_audit_effective_result=%s d6_audit_effective_source_ref=%s d6_audit_effective_source_ref_status=%s d6_audit_effective_pass_count=%s status_file=%s blocker_summary_file=%s\n' \
        "$iteration" "$checker_rc" "${last_status:-missing}" "${last_next_p_mustang_action:-missing}" \
        "${last_mustang_018_result:-missing}" "${last_mustang_018_gate_gap_count:-missing}" \
        "${last_mustang_018_summary_source_ref:-missing}" "${last_mustang_018_source_ref:-missing}" \
        "${last_mustang_018_source_ref_status:-missing}" "${last_source_ref_blocker:-missing}" \
        "${last_source_ref_blockers:-missing}" "${last_blocker_reason:-missing}" \
        "${last_safe_unattended_action:-missing}" "${last_board_claim_blocker_expiries:-missing}" \
        "${last_lock_blocker_expiries:-missing}" "${last_board_claim_blocker_expired_resources:-missing}" \
        "${last_board_claim_blocker_missing_expiry_resources:-missing}" "${last_lock_blocker_expired_resources:-missing}" \
        "${last_lock_blocker_missing_expiry_resources:-missing}" "${last_blocking_claims_release_after_utc:-missing}" \
        "${last_mustang_018_wakeup_packet_command:-missing}" \
        "${last_mustang_018_build_machine_wakeup_packet_command:-missing}" \
        "${last_remote_claim_plan_evidence:-missing}" "${last_remote_claim_plan_evidence_status:-missing}" \
        "${last_remote_claim_plan_since_utc:-missing}" "${last_remote_claim_plan_expires_utc:-missing}" \
        "${last_claim_plan_now_utc:-missing}" "${last_claim_plan_expiry_status:-missing}" \
        "${last_claim_plan_apply_policy:-missing}" \
        "${last_remote_candidate_scan_result:-missing}" "${last_remote_candidate_scan_scanned:-missing}" \
        "${last_remote_candidate_scan_ready:-missing}" "${last_remote_candidate_scan_malformed:-missing}" \
        "${last_remote_other_lane_claim_holders:-missing}" \
        "${last_remote_attended_preflight_status:-missing}" "${last_remote_attended_preflight_gap_count:-missing}" \
        "${last_remote_attended_preflight_gaps:-missing}" "${last_remote_green_lane_status:-missing}" \
        "${last_remote_green_018_latest_result:-missing}" "${last_remote_green_018_latest_stale:-missing}" \
        "${last_remote_green_018_review_freshness_result:-missing}" \
        "${last_mustang_018_attended_preflight_status:-missing}" "${last_mustang_018_attended_preflight_gap_count:-missing}" \
        "${last_mustang_018_attended_preflight_gaps:-missing}" \
        "${last_mustang_018_board_operator_lane:-missing}" "${last_mustang_018_board_powered_hub_keyboard_lane:-missing}" \
        "${last_mustang_018_board_build_machine_adb_server_lane:-missing}" "${last_mustang_018_board_build_machine_fastboot_lane:-missing}" \
        "${last_mustang_018_board_build_machine_usb_p_mustang_lane:-missing}" "${last_mustang_018_board_pixel_destructive_write_lane:-missing}" \
        "${last_mustang_018_lock_build_machine_adb_server_lane:-missing}" "${last_mustang_018_lock_build_machine_fastboot_lane:-missing}" \
        "${last_mustang_018_lock_build_machine_usb_p_mustang_lane:-missing}" "${last_mustang_018_lock_pixel_destructive_write_lane:-missing}" \
        "${last_green_module_bind_audit_018_result:-missing}" "${last_green_module_bind_audit_018_gate_gap_count:-missing}" \
        "${last_green_module_bind_audit_018_qualification_result:-missing}" \
        "${last_green_module_bind_audit_018_board_operator_lane:-missing}" "${last_green_module_bind_audit_018_board_powered_hub_keyboard_lane:-missing}" \
        "${last_green_module_bind_audit_018_board_build_machine_adb_server_lane:-missing}" "${last_green_module_bind_audit_018_board_build_machine_fastboot_lane:-missing}" \
        "${last_green_module_bind_audit_018_board_build_machine_usb_p_green_lane:-missing}" "${last_green_module_bind_audit_018_board_pixel_destructive_write_lane:-missing}" \
        "${last_green_module_bind_audit_018_lock_build_machine_adb_server_lane:-missing}" "${last_green_module_bind_audit_018_lock_build_machine_fastboot_lane:-missing}" \
        "${last_green_module_bind_audit_018_lock_build_machine_usb_p_green_lane:-missing}" "${last_green_module_bind_audit_018_lock_pixel_destructive_write_lane:-missing}" \
        "${last_green_status_source:-missing}" \
        "${last_green_supervisor_status_check_timeout_seconds:-missing}" \
        "${last_green_supervisor_final_result:-missing}" "${last_green_supervisor_action_result:-missing}" \
        "${last_green_supervisor_progress_age_seconds:-missing}" "${last_green_supervisor_progress_stale:-missing}" \
        "${last_green_supervisor_last_action:-missing}" "${last_green_supervisor_last_action_result:-missing}" \
        "${last_green_lane_status:-missing}" \
        "${last_green_next_operator_action:-missing}" \
        "${last_green_recapture_result:-missing}" "${last_green_qualification_result:-missing}" \
        "${last_green_max77759_result:-missing}" "${last_green_max77759_gate_gap_count:-missing}" \
        "${last_green_max77759_review_result:-missing}" "${last_green_max77759_review_pass_count:-missing}" \
        "${last_green_max77759_review_gap_count:-missing}" "${last_green_max77759_review_candidate_verdict:-missing}" \
        "${last_green_max77759_review_candidate_downstream:-missing}" "${last_green_max77759_review_candidate_hid:-missing}" \
        "${last_green_max77759_review_candidate_input:-missing}" "${last_green_max77759_review_candidate_usb_comm_true:-missing}" \
        "${last_green_max77759_review_passed:-missing}" \
        "${last_green_d6_audit_result:-missing}" "${last_green_d6_audit_pass_count:-missing}" "${last_green_d6_audit_gap_count:-missing}" \
        "${last_intake_result:-missing}" \
        "${last_d6_rootfs_bundle:-missing}" "${last_d6_rootfs_expected_source_ref:-missing}" \
        "${last_d6_rootfs_expected_doc_path:-missing}" \
        "${last_d6_audit_result:-missing}" "${last_d6_audit_source_ref:-missing}" "${last_d6_audit_source_ref_status:-missing}" \
        "${last_d6_audit_pass_count:-missing}" \
        "${last_d6_audit_gap_count:-missing}" "${last_d6_audit_gap_keys:-missing}" \
        "${last_d6_audit_minimum_next_step:-missing}" "${last_d6_audit_log:-missing}" \
        "${last_d6_audit_effective_authority:-missing}" "${last_d6_audit_effective_result:-missing}" \
        "${last_d6_audit_effective_source_ref:-missing}" "${last_d6_audit_effective_source_ref_status:-missing}" \
        "${last_d6_audit_effective_pass_count:-missing}" \
        "$status_file" "${last_blocker_summary_file:-missing}"
    printf 'mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result=%s mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate=%s mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized=%s\n' \
        "${last_remote_green_018_review_next_result:-missing}" \
        "${last_remote_green_018_review_next_candidate:-missing}" \
        "${last_remote_green_018_review_phone_run_authorized:-missing}"
    printf 'green_module_bind_audit_018_review_effective_authority=%s green_module_bind_audit_018_review_effective_next_result=%s green_module_bind_audit_018_review_effective_next_candidate=%s green_module_bind_audit_018_review_effective_phone_run_authorized=%s green_module_bind_audit_018_review_effective_discriminator_summary=%s\n' \
        "${last_green_018_review_effective_authority:-missing}" \
        "${last_green_018_review_effective_next_result:-missing}" \
        "${last_green_018_review_effective_next_candidate:-missing}" \
        "${last_green_018_review_effective_phone_run_authorized:-missing}" \
        "${last_green_018_review_effective_discriminator_summary:-missing}"
    emit_build_machine_wakeup_remote_d6_checklist_statuses
    write_progress

    if [ "$checker_rc" -eq 1 ] || [ -z "$last_status" ] || [ "$last_status" = missing ]; then
        summary_set final_result ERROR_STATUS_CHECK
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "${last_status:-missing}"
        summary_set_final_mustang_fields
        summary_set_final_green_018_fields
        summary_set final_green_status_source "${last_green_status_source:-missing}"
        summary_set final_green_supervisor_status_check_timeout_seconds "${last_green_supervisor_status_check_timeout_seconds:-missing}"
        summary_set final_green_supervisor_final_result "${last_green_supervisor_final_result:-missing}"
        summary_set final_green_supervisor_action_result "${last_green_supervisor_action_result:-missing}"
        summary_set final_green_supervisor_progress_age_seconds "${last_green_supervisor_progress_age_seconds:-missing}"
        summary_set final_green_supervisor_progress_stale "${last_green_supervisor_progress_stale:-missing}"
        summary_set final_green_supervisor_last_action "${last_green_supervisor_last_action:-missing}"
        summary_set final_green_supervisor_last_action_result "${last_green_supervisor_last_action_result:-missing}"
        summary_set final_green_lane_status "${last_green_lane_status:-missing}"
        summary_set final_green_next_operator_action "${last_green_next_operator_action:-missing}"
        summary_set final_green_recapture_result "${last_green_recapture_result:-missing}"
        summary_set final_green_qualification_result "${last_green_qualification_result:-missing}"
        summary_set final_green_max77759_result "${last_green_max77759_result:-missing}"
        summary_set final_green_max77759_gate_gap_count "${last_green_max77759_gate_gap_count:-missing}"
        summary_set final_green_max77759_review_result "${last_green_max77759_review_result:-missing}"
        summary_set final_green_max77759_review_pass_count "${last_green_max77759_review_pass_count:-missing}"
        summary_set final_green_max77759_review_gap_count "${last_green_max77759_review_gap_count:-missing}"
        summary_set final_green_max77759_review_candidate_verdict "${last_green_max77759_review_candidate_verdict:-missing}"
        summary_set final_green_max77759_review_candidate_downstream "${last_green_max77759_review_candidate_downstream:-missing}"
        summary_set final_green_max77759_review_candidate_hid "${last_green_max77759_review_candidate_hid:-missing}"
        summary_set final_green_max77759_review_candidate_input "${last_green_max77759_review_candidate_input:-missing}"
        summary_set final_green_max77759_review_candidate_usb_comm_true "${last_green_max77759_review_candidate_usb_comm_true:-missing}"
        summary_set final_green_max77759_review_passed "${last_green_max77759_review_passed:-missing}"
        summary_set final_green_d6_audit_result "${last_green_d6_audit_result:-missing}"
        summary_set final_green_d6_audit_pass_count "${last_green_d6_audit_pass_count:-missing}"
        summary_set final_green_d6_audit_gap_count "${last_green_d6_audit_gap_count:-missing}"
        summary_set final_intake_result "${last_intake_result:-missing}"
        summary_set final_d6_rootfs_bundle "${last_d6_rootfs_bundle:-missing}"
        summary_set final_d6_rootfs_expected_source_ref "${last_d6_rootfs_expected_source_ref:-missing}"
        summary_set final_d6_rootfs_expected_doc_path "${last_d6_rootfs_expected_doc_path:-missing}"
        summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
        summary_set final_d6_audit_source_ref "${last_d6_audit_source_ref:-missing}"
        summary_set final_d6_audit_source_ref_status "${last_d6_audit_source_ref_status:-missing}"
        summary_set final_d6_audit_pass_count "${last_d6_audit_pass_count:-missing}"
        summary_set final_d6_audit_gap_count "${last_d6_audit_gap_count:-missing}"
        summary_set final_d6_audit_gap_keys "${last_d6_audit_gap_keys:-missing}"
        summary_set final_d6_audit_minimum_next_step "${last_d6_audit_minimum_next_step:-missing}"
        summary_set final_d6_audit_log "${last_d6_audit_log:-missing}"
        summary_set final_d6_audit_effective_authority "${last_d6_audit_effective_authority:-missing}"
        summary_set final_d6_audit_effective_result "${last_d6_audit_effective_result:-missing}"
        summary_set final_d6_audit_effective_source_ref "${last_d6_audit_effective_source_ref:-missing}"
        summary_set final_d6_audit_effective_source_ref_status "${last_d6_audit_effective_source_ref_status:-missing}"
        summary_set final_d6_audit_effective_pass_count "${last_d6_audit_effective_pass_count:-missing}"
        summary_set final_d6_audit_effective_gap_count "${last_d6_audit_effective_gap_count:-missing}"
        summary_set final_d6_audit_effective_gap_keys "${last_d6_audit_effective_gap_keys:-missing}"
        summary_set final_d6_audit_effective_log "${last_d6_audit_effective_log:-missing}"
        summary_set final_d6_audit_effective_minimum_next_step "${last_d6_audit_effective_minimum_next_step:-missing}"
        summary_set final_status_file "$last_status_file"
        summary_set final_blocker_summary_file "${last_blocker_summary_file:-missing}"
        summary_set exit_status 1
        exit 1
    fi

    if [ "$last_status" != "$BASELINE_STATUS" ]; then
        summary_set final_result STATUS_CHANGED
        summary_set final_iteration "$iteration"
        summary_set final_checker_rc "$checker_rc"
        summary_set final_lane_status "$last_status"
        summary_set_final_mustang_fields
        summary_set_final_green_018_fields
        summary_set final_green_status_source "${last_green_status_source:-missing}"
        summary_set final_green_supervisor_status_check_timeout_seconds "${last_green_supervisor_status_check_timeout_seconds:-missing}"
        summary_set final_green_supervisor_final_result "${last_green_supervisor_final_result:-missing}"
        summary_set final_green_supervisor_action_result "${last_green_supervisor_action_result:-missing}"
        summary_set final_green_supervisor_progress_age_seconds "${last_green_supervisor_progress_age_seconds:-missing}"
        summary_set final_green_supervisor_progress_stale "${last_green_supervisor_progress_stale:-missing}"
        summary_set final_green_supervisor_last_action "${last_green_supervisor_last_action:-missing}"
        summary_set final_green_supervisor_last_action_result "${last_green_supervisor_last_action_result:-missing}"
        summary_set final_green_lane_status "${last_green_lane_status:-missing}"
        summary_set final_green_next_operator_action "${last_green_next_operator_action:-missing}"
        summary_set final_green_recapture_result "${last_green_recapture_result:-missing}"
        summary_set final_green_qualification_result "${last_green_qualification_result:-missing}"
        summary_set final_green_max77759_result "${last_green_max77759_result:-missing}"
        summary_set final_green_max77759_gate_gap_count "${last_green_max77759_gate_gap_count:-missing}"
        summary_set final_green_max77759_review_result "${last_green_max77759_review_result:-missing}"
        summary_set final_green_max77759_review_pass_count "${last_green_max77759_review_pass_count:-missing}"
        summary_set final_green_max77759_review_gap_count "${last_green_max77759_review_gap_count:-missing}"
        summary_set final_green_max77759_review_candidate_verdict "${last_green_max77759_review_candidate_verdict:-missing}"
        summary_set final_green_max77759_review_candidate_downstream "${last_green_max77759_review_candidate_downstream:-missing}"
        summary_set final_green_max77759_review_candidate_hid "${last_green_max77759_review_candidate_hid:-missing}"
        summary_set final_green_max77759_review_candidate_input "${last_green_max77759_review_candidate_input:-missing}"
        summary_set final_green_max77759_review_candidate_usb_comm_true "${last_green_max77759_review_candidate_usb_comm_true:-missing}"
        summary_set final_green_max77759_review_passed "${last_green_max77759_review_passed:-missing}"
        summary_set final_green_d6_audit_result "${last_green_d6_audit_result:-missing}"
        summary_set final_green_d6_audit_pass_count "${last_green_d6_audit_pass_count:-missing}"
        summary_set final_green_d6_audit_gap_count "${last_green_d6_audit_gap_count:-missing}"
        summary_set final_intake_result "${last_intake_result:-missing}"
        summary_set final_d6_rootfs_bundle "${last_d6_rootfs_bundle:-missing}"
        summary_set final_d6_rootfs_expected_source_ref "${last_d6_rootfs_expected_source_ref:-missing}"
        summary_set final_d6_rootfs_expected_doc_path "${last_d6_rootfs_expected_doc_path:-missing}"
        summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
        summary_set final_d6_audit_source_ref "${last_d6_audit_source_ref:-missing}"
        summary_set final_d6_audit_source_ref_status "${last_d6_audit_source_ref_status:-missing}"
        summary_set final_d6_audit_pass_count "${last_d6_audit_pass_count:-missing}"
        summary_set final_d6_audit_gap_count "${last_d6_audit_gap_count:-missing}"
        summary_set final_d6_audit_gap_keys "${last_d6_audit_gap_keys:-missing}"
        summary_set final_d6_audit_minimum_next_step "${last_d6_audit_minimum_next_step:-missing}"
        summary_set final_d6_audit_log "${last_d6_audit_log:-missing}"
        summary_set final_d6_audit_effective_authority "${last_d6_audit_effective_authority:-missing}"
        summary_set final_d6_audit_effective_result "${last_d6_audit_effective_result:-missing}"
        summary_set final_d6_audit_effective_source_ref "${last_d6_audit_effective_source_ref:-missing}"
        summary_set final_d6_audit_effective_source_ref_status "${last_d6_audit_effective_source_ref_status:-missing}"
        summary_set final_d6_audit_effective_pass_count "${last_d6_audit_effective_pass_count:-missing}"
        summary_set final_d6_audit_effective_gap_count "${last_d6_audit_effective_gap_count:-missing}"
        summary_set final_d6_audit_effective_gap_keys "${last_d6_audit_effective_gap_keys:-missing}"
        summary_set final_d6_audit_effective_log "${last_d6_audit_effective_log:-missing}"
        summary_set final_d6_audit_effective_minimum_next_step "${last_d6_audit_effective_minimum_next_step:-missing}"
        summary_set final_status_file "$last_status_file"
        summary_set final_blocker_summary_file "${last_blocker_summary_file:-missing}"
        run_status_change_command
        summary_set exit_status 0
        exit 0
    fi

    if [ "$iteration" -lt "$MAX_ITERATIONS" ]; then
        sleep "$INTERVAL_SECONDS"
    fi
    iteration=$((iteration + 1))
done

summary_set final_result TIMEOUT_BASELINE_STATUS
summary_set final_iteration "$MAX_ITERATIONS"
summary_set final_checker_rc "$last_exit_code"
summary_set final_lane_status "$last_status"
summary_set_final_mustang_fields
summary_set_final_green_018_fields
summary_set final_green_status_source "${last_green_status_source:-missing}"
summary_set final_green_supervisor_status_check_timeout_seconds "${last_green_supervisor_status_check_timeout_seconds:-missing}"
summary_set final_green_supervisor_final_result "${last_green_supervisor_final_result:-missing}"
summary_set final_green_supervisor_action_result "${last_green_supervisor_action_result:-missing}"
summary_set final_green_supervisor_progress_age_seconds "${last_green_supervisor_progress_age_seconds:-missing}"
summary_set final_green_supervisor_progress_stale "${last_green_supervisor_progress_stale:-missing}"
summary_set final_green_supervisor_last_action "${last_green_supervisor_last_action:-missing}"
summary_set final_green_supervisor_last_action_result "${last_green_supervisor_last_action_result:-missing}"
summary_set final_green_lane_status "${last_green_lane_status:-missing}"
summary_set final_green_next_operator_action "${last_green_next_operator_action:-missing}"
summary_set final_green_recapture_result "${last_green_recapture_result:-missing}"
summary_set final_green_qualification_result "${last_green_qualification_result:-missing}"
summary_set final_green_max77759_result "${last_green_max77759_result:-missing}"
summary_set final_green_max77759_gate_gap_count "${last_green_max77759_gate_gap_count:-missing}"
summary_set final_green_max77759_review_result "${last_green_max77759_review_result:-missing}"
summary_set final_green_max77759_review_pass_count "${last_green_max77759_review_pass_count:-missing}"
summary_set final_green_max77759_review_gap_count "${last_green_max77759_review_gap_count:-missing}"
summary_set final_green_max77759_review_candidate_verdict "${last_green_max77759_review_candidate_verdict:-missing}"
summary_set final_green_max77759_review_candidate_downstream "${last_green_max77759_review_candidate_downstream:-missing}"
summary_set final_green_max77759_review_candidate_hid "${last_green_max77759_review_candidate_hid:-missing}"
summary_set final_green_max77759_review_candidate_input "${last_green_max77759_review_candidate_input:-missing}"
summary_set final_green_max77759_review_candidate_usb_comm_true "${last_green_max77759_review_candidate_usb_comm_true:-missing}"
summary_set final_green_max77759_review_passed "${last_green_max77759_review_passed:-missing}"
summary_set final_green_d6_audit_result "${last_green_d6_audit_result:-missing}"
summary_set final_green_d6_audit_pass_count "${last_green_d6_audit_pass_count:-missing}"
summary_set final_green_d6_audit_gap_count "${last_green_d6_audit_gap_count:-missing}"
summary_set final_intake_result "${last_intake_result:-missing}"
summary_set final_d6_rootfs_bundle "${last_d6_rootfs_bundle:-missing}"
summary_set final_d6_rootfs_expected_source_ref "${last_d6_rootfs_expected_source_ref:-missing}"
summary_set final_d6_rootfs_expected_doc_path "${last_d6_rootfs_expected_doc_path:-missing}"
summary_set final_d6_audit_result "${last_d6_audit_result:-missing}"
summary_set final_d6_audit_source_ref "${last_d6_audit_source_ref:-missing}"
summary_set final_d6_audit_source_ref_status "${last_d6_audit_source_ref_status:-missing}"
summary_set final_d6_audit_pass_count "${last_d6_audit_pass_count:-missing}"
summary_set final_d6_audit_gap_count "${last_d6_audit_gap_count:-missing}"
        summary_set final_d6_audit_gap_keys "${last_d6_audit_gap_keys:-missing}"
        summary_set final_d6_audit_minimum_next_step "${last_d6_audit_minimum_next_step:-missing}"
        summary_set final_d6_audit_log "${last_d6_audit_log:-missing}"
summary_set final_d6_audit_effective_authority "${last_d6_audit_effective_authority:-missing}"
summary_set final_d6_audit_effective_result "${last_d6_audit_effective_result:-missing}"
summary_set final_d6_audit_effective_source_ref "${last_d6_audit_effective_source_ref:-missing}"
summary_set final_d6_audit_effective_source_ref_status "${last_d6_audit_effective_source_ref_status:-missing}"
summary_set final_d6_audit_effective_pass_count "${last_d6_audit_effective_pass_count:-missing}"
summary_set final_d6_audit_effective_gap_count "${last_d6_audit_effective_gap_count:-missing}"
summary_set final_d6_audit_effective_gap_keys "${last_d6_audit_effective_gap_keys:-missing}"
summary_set final_d6_audit_effective_log "${last_d6_audit_effective_log:-missing}"
summary_set final_d6_audit_effective_minimum_next_step "${last_d6_audit_effective_minimum_next_step:-missing}"
summary_set final_status_file "$last_status_file"
summary_set final_blocker_summary_file "${last_blocker_summary_file:-missing}"
summary_set exit_status 3
exit 3
