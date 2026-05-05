#!/bin/bash
# Expose OS - summarize why P-MUSTANG 018 is blocked or ready.
# @ref LLP 0134#p-mustang - Porcelain's attended 018 run must stay blocked until operator, board claims, and locks align.

set -euo pipefail

usage() {
    cat >&2 <<'EOF'
Usage: scripts/summarize-p-mustang-018-blocker.sh STATUS_FILE

Summarizes a no-device P-MUSTANG status/watch file. This script only reads an
existing file; it does not run adb, fastboot, SSH, board edits, lock creation,
or phone commands.

The usual input is one of:
  /tmp/.../p-mustang-build-machine-status-*.txt
  /tmp/.../progress.txt
  /tmp/.../summary.txt
EOF
}

[ "$#" -eq 1 ] || { usage; exit 2; }
STATUS_FILE="$1"
[ -f "$STATUS_FILE" ] || { echo "ERROR: status file not found: $STATUS_FILE" >&2; exit 2; }

summary_value() {
    local key="$1"

    awk -F= -v key="$key" '$1 == key { print substr($0, length(key) + 2); exit }' "$STATUS_FILE" 2>/dev/null | tr -d '\r'
}

value_or_missing() {
    local value

    value="$(summary_value "$1")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

append_csv_unique() {
    local current="$1"
    local value="$2"

    case ",$current," in
        *",$value,"*) printf '%s\n' "$current" ;;
        ,,) printf '%s\n' "$value" ;;
        *) printf '%s,%s\n' "$current" "$value" ;;
    esac
}

is_utc_like() {
    case "$1" in
        ????-??-??T??:??:??Z) return 0 ;;
        *) return 1 ;;
    esac
}

max_utc_value() {
    local current="$1"
    local value="$2"

    if ! is_utc_like "$value"; then
        printf '%s\n' "$current"
        return
    fi

    if [ -z "$current" ] || [ "$current" = none ] || [[ "$value" > "$current" ]]; then
        printf '%s\n' "$value"
    else
        printf '%s\n' "$current"
    fi
}

field_value() {
    local primary="$1"
    local final="$2"
    local value

    value="$(summary_value "$primary")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
        return
    fi

    value="$(summary_value "$final")"
    if [ -n "$value" ]; then
        printf '%s\n' "$value"
    else
        printf 'missing\n'
    fi
}

lane_status="$(field_value lane_status final_lane_status)"
next_action="$(field_value next_p_mustang_action final_next_p_mustang_action)"
preflight_status="$(field_value mustang_018_attended_preflight_status final_mustang_018_attended_preflight_status)"
preflight_gap_count="$(field_value mustang_018_attended_preflight_gap_count final_mustang_018_attended_preflight_gap_count)"
preflight_gaps="$(field_value mustang_018_attended_preflight_gaps final_mustang_018_attended_preflight_gaps)"
claim_plan_command="$(field_value mustang_018_claim_plan_command final_mustang_018_claim_plan_command)"
claim_plan_evidence="$(field_value claim_plan_evidence final_claim_plan_evidence)"
claim_plan_evidence_status="$(field_value claim_plan_evidence_status final_claim_plan_evidence_status)"
wakeup_packet_command="$(field_value mustang_018_wakeup_packet_command final_mustang_018_wakeup_packet_command)"
build_machine_wakeup_packet_command="$(field_value mustang_018_build_machine_wakeup_packet_command final_mustang_018_build_machine_wakeup_packet_command)"
build_machine_wakeup_local_d6_audit_log="$(field_value mustang_018_build_machine_wakeup_local_d6_audit_log final_mustang_018_build_machine_wakeup_local_d6_audit_log)"
build_machine_wakeup_local_d6_audit_gap_file="$(field_value mustang_018_build_machine_wakeup_local_d6_audit_gap_file final_mustang_018_build_machine_wakeup_local_d6_audit_gap_file)"
build_machine_wakeup_local_d6_audit_gap_summary_file="$(field_value mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file final_mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file)"
build_machine_wakeup_local_candidate_scan_file="$(field_value mustang_018_build_machine_wakeup_local_candidate_scan_file final_mustang_018_build_machine_wakeup_local_candidate_scan_file)"
build_machine_wakeup_freshness_result="$(field_value mustang_018_build_machine_wakeup_freshness_result final_mustang_018_build_machine_wakeup_freshness_result)"
execute_command="$(field_value mustang_018_attended_execute_command final_mustang_018_attended_execute_command)"
ready_check="$(field_value mustang_018_preflight_ready_check final_mustang_018_preflight_ready_check)"
required_board_resources="$(field_value mustang_018_required_board_resources final_mustang_018_required_board_resources)"
required_lock_resources="$(field_value mustang_018_required_lock_resources final_mustang_018_required_lock_resources)"
d6_audit_result="$(field_value d6_audit_result final_d6_audit_result)"
d6_rootfs_bundle="$(field_value d6_rootfs_bundle final_d6_rootfs_bundle)"
d6_rootfs_expected_source_ref="$(field_value d6_rootfs_expected_source_ref final_d6_rootfs_expected_source_ref)"
d6_rootfs_expected_doc_path="$(field_value d6_rootfs_expected_doc_path final_d6_rootfs_expected_doc_path)"
d6_audit_source_ref="$(field_value d6_audit_source_ref final_d6_audit_source_ref)"
d6_audit_source_ref_status="$(field_value d6_audit_source_ref_status final_d6_audit_source_ref_status)"
d6_audit_pass_count="$(field_value d6_audit_pass_count final_d6_audit_pass_count)"
d6_audit_gap_count="$(field_value d6_audit_gap_count final_d6_audit_gap_count)"
d6_audit_gap_keys="$(field_value d6_audit_gap_keys final_d6_audit_gap_keys)"
d6_audit_minimum_next_step="$(field_value d6_audit_minimum_next_step final_d6_audit_minimum_next_step)"
d6_audit_log="$(field_value d6_audit_log final_d6_audit_log)"
d6_audit_effective_authority="$(field_value d6_audit_effective_authority final_d6_audit_effective_authority)"
d6_audit_effective_result="$(field_value d6_audit_effective_result final_d6_audit_effective_result)"
d6_audit_effective_source_ref="$(field_value d6_audit_effective_source_ref final_d6_audit_effective_source_ref)"
d6_audit_effective_source_ref_status="$(field_value d6_audit_effective_source_ref_status final_d6_audit_effective_source_ref_status)"
d6_audit_effective_pass_count="$(field_value d6_audit_effective_pass_count final_d6_audit_effective_pass_count)"
d6_audit_effective_gap_count="$(field_value d6_audit_effective_gap_count final_d6_audit_effective_gap_count)"
d6_audit_effective_gap_keys="$(field_value d6_audit_effective_gap_keys final_d6_audit_effective_gap_keys)"
d6_audit_effective_log="$(field_value d6_audit_effective_log final_d6_audit_effective_log)"
d6_audit_effective_minimum_next_step="$(field_value d6_audit_effective_minimum_next_step final_d6_audit_effective_minimum_next_step)"
mustang_018_result="$(field_value mustang_018_result final_mustang_018_result)"
mustang_018_gate_gap_count="$(field_value mustang_018_gate_gap_count final_mustang_018_gate_gap_count)"
mustang_018_summary_source_ref="$(field_value mustang_018_summary_source_ref final_mustang_018_summary_source_ref)"
mustang_018_summary_source_ref_status="$(field_value mustang_018_summary_source_ref_status final_mustang_018_summary_source_ref_status)"
mustang_018_summary_source_ref_matches="$(field_value mustang_018_summary_source_ref_matches final_mustang_018_summary_source_ref_matches)"
mustang_018_source_ref="$(field_value mustang_018_source_ref final_mustang_018_source_ref)"
mustang_018_source_ref_status="$(field_value mustang_018_source_ref_status final_mustang_018_source_ref_status)"
review_packet_status="$(field_value mustang_018_review_packet_status final_mustang_018_review_packet_status)"
review_packet_result="$(field_value mustang_018_review_packet_result final_mustang_018_review_packet_result)"
review_packet_next_candidate="$(field_value mustang_018_review_packet_next_candidate final_mustang_018_review_packet_next_candidate)"
review_packet_next_action="$(field_value mustang_018_review_packet_next_action final_mustang_018_review_packet_next_action)"
review_packet_phone_run_authorized="$(field_value mustang_018_review_packet_phone_run_authorized final_mustang_018_review_packet_phone_run_authorized)"
review_packet_remote_summary="$(field_value mustang_018_review_packet_remote_summary final_mustang_018_review_packet_remote_summary)"
review_packet_role_switch_waiting_supplier_values="$(field_value mustang_018_review_packet_role_switch_waiting_supplier_values final_mustang_018_review_packet_role_switch_waiting_supplier_values)"
review_packet_role_switch_waiting_supplier_active="$(field_value mustang_018_review_packet_role_switch_waiting_supplier_active final_mustang_018_review_packet_role_switch_waiting_supplier_active)"
review_packet_role_switch_device_links="$(field_value mustang_018_review_packet_role_switch_device_links final_mustang_018_review_packet_role_switch_device_links)"
review_packet_tcpm_debug_mux_host="$(field_value mustang_018_review_packet_tcpm_debug_mux_host final_mustang_018_review_packet_tcpm_debug_mux_host)"
review_packet_tcpm_debug_pd_traffic="$(field_value mustang_018_review_packet_tcpm_debug_pd_traffic final_mustang_018_review_packet_tcpm_debug_pd_traffic)"
review_packet_tcpm_debug_usb_comm_false="$(field_value mustang_018_review_packet_tcpm_debug_usb_comm_false final_mustang_018_review_packet_tcpm_debug_usb_comm_false)"
review_packet_tcpm_debug_usb_comm_true="$(field_value mustang_018_review_packet_tcpm_debug_usb_comm_true final_mustang_018_review_packet_tcpm_debug_usb_comm_true)"
review_packet_tcpc_regmap_present="$(field_value mustang_018_review_packet_tcpc_regmap_present final_mustang_018_review_packet_tcpc_regmap_present)"
review_packet_tcpc_regmap_range_0_95="$(field_value mustang_018_review_packet_tcpc_regmap_range_0_95 final_mustang_018_review_packet_tcpc_regmap_range_0_95)"
review_packet_power_refresh_fields_present="$(field_value mustang_018_review_packet_power_refresh_fields_present final_mustang_018_review_packet_power_refresh_fields_present)"
review_packet_regulator_class_present="$(field_value mustang_018_review_packet_regulator_class_present final_mustang_018_review_packet_regulator_class_present)"
review_packet_regulator_2_present="$(field_value mustang_018_review_packet_regulator_2_present final_mustang_018_review_packet_regulator_2_present)"
review_packet_fixed_usb_vreg_paths="$(field_value mustang_018_review_packet_fixed_usb_vreg_paths final_mustang_018_review_packet_fixed_usb_vreg_paths)"
review_packet_usb_power_uevent_present="$(field_value mustang_018_review_packet_usb_power_uevent_present final_mustang_018_review_packet_usb_power_uevent_present)"
review_packet_tcpm_power_uevent_present="$(field_value mustang_018_review_packet_tcpm_power_uevent_present final_mustang_018_review_packet_tcpm_power_uevent_present)"
review_packet_usb_voltage_current_present="$(field_value mustang_018_review_packet_usb_voltage_current_present final_mustang_018_review_packet_usb_voltage_current_present)"
review_packet_tcpm_voltage_current_present="$(field_value mustang_018_review_packet_tcpm_voltage_current_present final_mustang_018_review_packet_tcpm_voltage_current_present)"
review_packet_deferred_probe_detail="$(field_value mustang_018_review_packet_deferred_probe_detail final_mustang_018_review_packet_deferred_probe_detail)"
review_packet_waiting_supplier_paths_detail="$(field_value mustang_018_review_packet_waiting_supplier_paths_detail final_mustang_018_review_packet_waiting_supplier_paths_detail)"
review_packet_waiting_supplier_active_detail="$(field_value mustang_018_review_packet_waiting_supplier_active_detail final_mustang_018_review_packet_waiting_supplier_active_detail)"
review_packet_role_switch_waiting_supplier_detail="$(field_value mustang_018_review_packet_role_switch_waiting_supplier_detail final_mustang_018_review_packet_role_switch_waiting_supplier_detail)"
review_packet_role_switch_device_link_detail="$(field_value mustang_018_review_packet_role_switch_device_link_detail final_mustang_018_review_packet_role_switch_device_link_detail)"
review_packet_device_link_detail="$(field_value mustang_018_review_packet_device_link_detail final_mustang_018_review_packet_device_link_detail)"
review_packet_dp_altmode_detail="$(field_value mustang_018_review_packet_dp_altmode_detail final_mustang_018_review_packet_dp_altmode_detail)"
intake_candidate_scan_result="$(field_value intake_candidate_scan_result final_intake_candidate_scan_result)"
intake_candidate_scan_scanned="$(field_value intake_candidate_scan_scanned final_intake_candidate_scan_scanned)"
intake_candidate_scan_ready="$(field_value intake_candidate_scan_ready final_intake_candidate_scan_ready)"
intake_candidate_scan_malformed="$(field_value intake_candidate_scan_malformed final_intake_candidate_scan_malformed)"
intake_candidate_scan_log="$(field_value intake_candidate_scan_log final_intake_candidate_scan_log)"
build_machine_wakeup_remote_claim_plan_evidence="$(field_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence)"
build_machine_wakeup_remote_claim_plan_evidence_status="$(field_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status)"
build_machine_wakeup_remote_candidate_scan_result="$(field_value mustang_018_build_machine_wakeup_remote_candidate_scan_result final_mustang_018_build_machine_wakeup_remote_candidate_scan_result)"
build_machine_wakeup_remote_candidate_scan_scanned="$(field_value mustang_018_build_machine_wakeup_remote_candidate_scan_scanned final_mustang_018_build_machine_wakeup_remote_candidate_scan_scanned)"
build_machine_wakeup_remote_candidate_scan_ready="$(field_value mustang_018_build_machine_wakeup_remote_candidate_scan_ready final_mustang_018_build_machine_wakeup_remote_candidate_scan_ready)"
build_machine_wakeup_remote_candidate_scan_malformed="$(field_value mustang_018_build_machine_wakeup_remote_candidate_scan_malformed final_mustang_018_build_machine_wakeup_remote_candidate_scan_malformed)"
build_machine_wakeup_remote_candidate_scan_file="$(field_value mustang_018_build_machine_wakeup_remote_candidate_scan_file final_mustang_018_build_machine_wakeup_remote_candidate_scan_file)"
build_machine_wakeup_remote_attended_preflight_status="$(field_value mustang_018_build_machine_wakeup_remote_attended_preflight_status final_mustang_018_build_machine_wakeup_remote_attended_preflight_status)"
build_machine_wakeup_remote_attended_preflight_gap_count="$(field_value mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count final_mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count)"
build_machine_wakeup_remote_attended_preflight_gaps="$(field_value mustang_018_build_machine_wakeup_remote_attended_preflight_gaps final_mustang_018_build_machine_wakeup_remote_attended_preflight_gaps)"
build_machine_wakeup_remote_board_claim_blocker_expiries="$(field_value mustang_018_build_machine_wakeup_remote_board_claim_blocker_expiries final_mustang_018_build_machine_wakeup_remote_board_claim_blocker_expiries)"
build_machine_wakeup_remote_lock_blocker_expiries="$(field_value mustang_018_build_machine_wakeup_remote_lock_blocker_expiries final_mustang_018_build_machine_wakeup_remote_lock_blocker_expiries)"
build_machine_wakeup_remote_board_claim_blocker_expired_resources="$(field_value mustang_018_build_machine_wakeup_remote_board_claim_blocker_expired_resources final_mustang_018_build_machine_wakeup_remote_board_claim_blocker_expired_resources)"
build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources="$(field_value mustang_018_build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources final_mustang_018_build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources)"
build_machine_wakeup_remote_lock_blocker_expired_resources="$(field_value mustang_018_build_machine_wakeup_remote_lock_blocker_expired_resources final_mustang_018_build_machine_wakeup_remote_lock_blocker_expired_resources)"
build_machine_wakeup_remote_lock_blocker_missing_expiry_resources="$(field_value mustang_018_build_machine_wakeup_remote_lock_blocker_missing_expiry_resources final_mustang_018_build_machine_wakeup_remote_lock_blocker_missing_expiry_resources)"
build_machine_wakeup_remote_blocking_claims_release_after_utc="$(field_value mustang_018_build_machine_wakeup_remote_blocking_claims_release_after_utc final_mustang_018_build_machine_wakeup_remote_blocking_claims_release_after_utc)"
preflight_effective_authority=local_status
preflight_effective_status="$preflight_status"
preflight_effective_gap_count="$preflight_gap_count"
preflight_effective_gaps="$preflight_gaps"
if [ "$build_machine_wakeup_freshness_result" = CURRENT ] &&
    [ -n "$build_machine_wakeup_remote_attended_preflight_status" ] &&
    [ "$build_machine_wakeup_remote_attended_preflight_status" != missing ]; then
    preflight_effective_authority=build_machine_wakeup_wrapper
    preflight_effective_status="$build_machine_wakeup_remote_attended_preflight_status"
    preflight_effective_gap_count="$build_machine_wakeup_remote_attended_preflight_gap_count"
    preflight_effective_gaps="$build_machine_wakeup_remote_attended_preflight_gaps"
fi
claim_plan_effective_authority=missing
claim_plan_effective_evidence=missing
claim_plan_effective_evidence_status=missing
if [ "$claim_plan_evidence" != missing ]; then
    claim_plan_effective_authority=local_claim_plan
    claim_plan_effective_evidence="$claim_plan_evidence"
    claim_plan_effective_evidence_status="$claim_plan_evidence_status"
elif [ "$build_machine_wakeup_freshness_result" = CURRENT ] &&
    [ "$build_machine_wakeup_remote_claim_plan_evidence" != missing ]; then
    claim_plan_effective_authority=build_machine_wakeup_wrapper
    claim_plan_effective_evidence="$build_machine_wakeup_remote_claim_plan_evidence"
    claim_plan_effective_evidence_status="$build_machine_wakeup_remote_claim_plan_evidence_status"
fi
green_lane_status="$(field_value green_lane_status final_green_lane_status)"
green_next_operator_action="$(field_value green_next_operator_action final_green_next_operator_action)"
green_supervisor_final_result="$(field_value green_supervisor_final_result final_green_supervisor_final_result)"
green_supervisor_action_result="$(field_value green_supervisor_action_result final_green_supervisor_action_result)"
green_supervisor_progress_stale="$(field_value green_supervisor_progress_stale final_green_supervisor_progress_stale)"
green_max77759_result="$(field_value green_max77759_result final_green_max77759_result)"
green_max77759_gate_gap_count="$(field_value green_max77759_gate_gap_count final_green_max77759_gate_gap_count)"
green_max77759_review_result="$(field_value green_max77759_review_result final_green_max77759_review_result)"
green_max77759_review_pass_count="$(field_value green_max77759_review_pass_count final_green_max77759_review_pass_count)"
green_max77759_review_gap_count="$(field_value green_max77759_review_gap_count final_green_max77759_review_gap_count)"
green_max77759_review_candidate_verdict="$(field_value green_max77759_review_candidate_verdict final_green_max77759_review_candidate_verdict)"
green_max77759_review_candidate_downstream="$(field_value green_max77759_review_candidate_downstream final_green_max77759_review_candidate_downstream)"
green_max77759_review_candidate_hid="$(field_value green_max77759_review_candidate_hid final_green_max77759_review_candidate_hid)"
green_max77759_review_candidate_input="$(field_value green_max77759_review_candidate_input final_green_max77759_review_candidate_input)"
green_max77759_review_candidate_usb_comm_true="$(field_value green_max77759_review_candidate_usb_comm_true final_green_max77759_review_candidate_usb_comm_true)"
green_max77759_review_passed="$(field_value green_max77759_review_passed final_green_max77759_review_passed)"
green_d6_audit_result="$(field_value green_d6_audit_result final_green_d6_audit_result)"
green_d6_audit_pass_count="$(field_value green_d6_audit_pass_count final_green_d6_audit_pass_count)"
green_d6_audit_gap_count="$(field_value green_d6_audit_gap_count final_green_d6_audit_gap_count)"
green_018_review_waiting_supplier_active="$(field_value green_module_bind_audit_018_review_waiting_supplier_active final_green_module_bind_audit_018_review_waiting_supplier_active)"
green_018_review_role_switch_waiting_supplier_values="$(field_value green_module_bind_audit_018_review_role_switch_waiting_supplier_values final_green_module_bind_audit_018_review_role_switch_waiting_supplier_values)"
green_018_review_role_switch_waiting_supplier_active="$(field_value green_module_bind_audit_018_review_role_switch_waiting_supplier_active final_green_module_bind_audit_018_review_role_switch_waiting_supplier_active)"
green_018_review_role_switch_device_links="$(field_value green_module_bind_audit_018_review_role_switch_device_links final_green_module_bind_audit_018_review_role_switch_device_links)"
green_018_review_deferred_probe_listed="$(field_value green_module_bind_audit_018_review_deferred_probe_listed final_green_module_bind_audit_018_review_deferred_probe_listed)"
green_018_review_discriminator_summary="$(field_value green_module_bind_audit_018_review_discriminator_summary final_green_module_bind_audit_018_review_discriminator_summary)"
green_018_review_next_result="$(field_value green_module_bind_audit_018_review_next_result final_green_module_bind_audit_018_review_next_result)"
green_018_review_next_candidate="$(field_value green_module_bind_audit_018_review_next_candidate final_green_module_bind_audit_018_review_next_candidate)"
green_018_review_phone_run_authorized="$(field_value green_module_bind_audit_018_review_phone_run_authorized final_green_module_bind_audit_018_review_phone_run_authorized)"
remote_green_018_latest_result="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result)"
remote_green_018_latest_stale="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale)"
remote_green_018_review_freshness_result="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result)"
remote_green_018_review_next_result="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result)"
remote_green_018_review_next_candidate="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate)"
remote_green_018_review_phone_run_authorized="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized)"
remote_green_018_review_waiting_supplier_active="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active)"
remote_green_018_review_role_switch_waiting_supplier_values="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values)"
remote_green_018_review_role_switch_waiting_supplier_active="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active)"
remote_green_018_review_role_switch_device_links="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_links final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_links)"
remote_green_018_review_deferred_probe_listed="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_listed final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_listed)"
remote_green_018_review_discriminator_summary="$(field_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_discriminator_summary final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_discriminator_summary)"
remote_review_packet_role_switch_waiting_supplier_values="$(field_value mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_values final_mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_values)"
remote_review_packet_role_switch_waiting_supplier_active="$(field_value mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_active final_mustang_018_build_machine_wakeup_remote_review_packet_role_switch_waiting_supplier_active)"
remote_review_packet_role_switch_device_links="$(field_value mustang_018_build_machine_wakeup_remote_review_packet_role_switch_device_links final_mustang_018_build_machine_wakeup_remote_review_packet_role_switch_device_links)"

green_018_review_effective_authority="$(field_value green_module_bind_audit_018_review_effective_authority final_green_module_bind_audit_018_review_effective_authority)"
green_018_review_effective_freshness_result="$(field_value green_module_bind_audit_018_review_effective_freshness_result final_green_module_bind_audit_018_review_effective_freshness_result)"
green_018_review_effective_next_result="$(field_value green_module_bind_audit_018_review_effective_next_result final_green_module_bind_audit_018_review_effective_next_result)"
green_018_review_effective_next_candidate="$(field_value green_module_bind_audit_018_review_effective_next_candidate final_green_module_bind_audit_018_review_effective_next_candidate)"
green_018_review_effective_phone_run_authorized="$(field_value green_module_bind_audit_018_review_effective_phone_run_authorized final_green_module_bind_audit_018_review_effective_phone_run_authorized)"
green_018_review_effective_waiting_supplier_active="$(field_value green_module_bind_audit_018_review_effective_waiting_supplier_active final_green_module_bind_audit_018_review_effective_waiting_supplier_active)"
green_018_review_effective_role_switch_waiting_supplier_values="$(field_value green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values final_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values)"
green_018_review_effective_role_switch_waiting_supplier_active="$(field_value green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active final_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active)"
green_018_review_effective_role_switch_device_links="$(field_value green_module_bind_audit_018_review_effective_role_switch_device_links final_green_module_bind_audit_018_review_effective_role_switch_device_links)"
green_018_review_effective_deferred_probe_listed="$(field_value green_module_bind_audit_018_review_effective_deferred_probe_listed final_green_module_bind_audit_018_review_effective_deferred_probe_listed)"
green_018_review_effective_discriminator_summary="$(field_value green_module_bind_audit_018_review_effective_discriminator_summary final_green_module_bind_audit_018_review_effective_discriminator_summary)"
if [ "$green_018_review_effective_authority" = missing ]; then
    green_018_review_effective_authority=local_status_review
    green_018_review_effective_freshness_result="$(field_value green_module_bind_audit_018_review_freshness_result final_green_module_bind_audit_018_review_freshness_result)"
    green_018_review_effective_next_result="$green_018_review_next_result"
    green_018_review_effective_next_candidate="$green_018_review_next_candidate"
    green_018_review_effective_phone_run_authorized="$green_018_review_phone_run_authorized"
    green_018_review_effective_waiting_supplier_active="$green_018_review_waiting_supplier_active"
    green_018_review_effective_role_switch_waiting_supplier_values="$green_018_review_role_switch_waiting_supplier_values"
    green_018_review_effective_role_switch_waiting_supplier_active="$green_018_review_role_switch_waiting_supplier_active"
    green_018_review_effective_role_switch_device_links="$green_018_review_role_switch_device_links"
    green_018_review_effective_deferred_probe_listed="$green_018_review_deferred_probe_listed"
    green_018_review_effective_discriminator_summary="$green_018_review_discriminator_summary"
    if [ "$green_018_review_effective_next_result" = missing ]; then
        green_018_review_effective_authority=missing
    fi
    if [ "$build_machine_wakeup_freshness_result" = CURRENT ] &&
        [ "$remote_green_018_review_next_result" != missing ] &&
        { [ "$green_018_review_effective_next_result" = missing ] || [ "$green_018_review_effective_freshness_result" != CURRENT ]; }; then
        green_018_review_effective_authority=build_machine_wakeup_wrapper
        green_018_review_effective_freshness_result="$remote_green_018_review_freshness_result"
        green_018_review_effective_next_result="$remote_green_018_review_next_result"
        green_018_review_effective_next_candidate="$remote_green_018_review_next_candidate"
        green_018_review_effective_phone_run_authorized="$remote_green_018_review_phone_run_authorized"
        green_018_review_effective_waiting_supplier_active="$remote_green_018_review_waiting_supplier_active"
        green_018_review_effective_role_switch_waiting_supplier_values="$remote_green_018_review_role_switch_waiting_supplier_values"
        green_018_review_effective_role_switch_waiting_supplier_active="$remote_green_018_review_role_switch_waiting_supplier_active"
        green_018_review_effective_role_switch_device_links="$remote_green_018_review_role_switch_device_links"
        green_018_review_effective_deferred_probe_listed="$remote_green_018_review_deferred_probe_listed"
        green_018_review_effective_discriminator_summary="$remote_green_018_review_discriminator_summary"
    fi
fi

review_packet_effective_role_switch_authority=local_review_packet
review_packet_effective_role_switch_waiting_supplier_values="$review_packet_role_switch_waiting_supplier_values"
review_packet_effective_role_switch_waiting_supplier_active="$review_packet_role_switch_waiting_supplier_active"
review_packet_effective_role_switch_device_links="$review_packet_role_switch_device_links"
if [ "$review_packet_role_switch_waiting_supplier_values" = missing ]; then
    review_packet_effective_role_switch_authority=missing
fi
if [ "$review_packet_role_switch_waiting_supplier_values" = missing ] &&
    [ "$build_machine_wakeup_freshness_result" = CURRENT ] &&
    [ "$remote_review_packet_role_switch_waiting_supplier_values" != missing ]; then
    review_packet_effective_role_switch_authority=build_machine_wakeup_wrapper
    review_packet_effective_role_switch_waiting_supplier_values="$remote_review_packet_role_switch_waiting_supplier_values"
    review_packet_effective_role_switch_waiting_supplier_active="$remote_review_packet_role_switch_waiting_supplier_active"
    review_packet_effective_role_switch_device_links="$remote_review_packet_role_switch_device_links"
fi

operator_blocker=no
gate_blocker=no
board_claim_blockers=""
lock_blockers=""
board_claim_blocker_expiries=""
lock_blocker_expiries=""
board_claim_blocker_expired_resources=""
board_claim_blocker_missing_expiry_resources=""
lock_blocker_expired_resources=""
lock_blocker_missing_expiry_resources=""
blocking_claims_release_after_utc=""
source_ref_blocker=no
source_ref_blockers=""
other_lane_claim_holders=""

case ",$preflight_effective_gaps," in
    *,operator_unavailable,*|*,operator_status_missing,*) operator_blocker=yes ;;
esac

IFS=, read -r -a preflight_gap_items <<<"$preflight_effective_gaps"
for gap in "${preflight_gap_items[@]}"; do
    case "$gap" in
        *_lane_*)
            holder="${gap##*_lane_}"
            case "$holder" in
                ""|"-"|missing|P-MUSTANG) ;;
                N-*|P-*) other_lane_claim_holders="$(append_csv_unique "$other_lane_claim_holders" "$holder")" ;;
            esac
            ;;
    esac
done

case "$mustang_018_result/$mustang_018_gate_gap_count" in
    DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE/0) ;;
    *) gate_blocker=yes ;;
esac

case ",$preflight_effective_gaps," in
    *,018_source_ref_missing,*)
        source_ref_blocker=yes
        source_ref_blockers="$(append_csv_unique "$source_ref_blockers" 018_source_ref_missing)"
        ;;
esac
case ",$preflight_effective_gaps," in
    *,018_summary_source_ref_missing,*|*,018_summary_source_ref_mismatch,*)
        source_ref_blocker=yes
        source_ref_blockers="$(append_csv_unique "$source_ref_blockers" 018_summary_source_ref)"
        ;;
esac

IFS=, read -r -a board_resources <<<"$required_board_resources"
for resource in "${board_resources[@]}"; do
    expires=""
    [ -n "$resource" ] && [ "$resource" != missing ] || continue
    case ",$preflight_effective_gaps," in
        *",board_${resource}_"*)
            board_claim_blockers="$(append_csv_unique "$board_claim_blockers" "$resource")"
            case ",$preflight_effective_gaps," in
                *",board_${resource}_expired,"*) board_claim_blocker_expired_resources="$(append_csv_unique "$board_claim_blocker_expired_resources" "$resource")" ;;
            esac
            case ",$preflight_effective_gaps," in
                *",board_${resource}_expires_missing,"*) board_claim_blocker_missing_expiry_resources="$(append_csv_unique "$board_claim_blocker_missing_expiry_resources" "$resource")" ;;
            esac
            if [ "$preflight_effective_authority" = local_status ]; then
                expires="$(field_value "mustang_018_board_${resource}_expires" "final_mustang_018_board_${resource}_expires")"
            fi
            if is_utc_like "$expires"; then
                board_claim_blocker_expiries="$(append_csv_unique "$board_claim_blocker_expiries" "$resource:$expires")"
                blocking_claims_release_after_utc="$(max_utc_value "$blocking_claims_release_after_utc" "$expires")"
            fi
            ;;
    esac
done

IFS=, read -r -a lock_resources <<<"$required_lock_resources"
for resource in "${lock_resources[@]}"; do
    expires=""
    [ -n "$resource" ] && [ "$resource" != missing ] || continue
    case ",$preflight_effective_gaps," in
        *",lock_${resource}_"*)
            lock_blockers="$(append_csv_unique "$lock_blockers" "$resource")"
            case ",$preflight_effective_gaps," in
                *",lock_${resource}_expired,"*) lock_blocker_expired_resources="$(append_csv_unique "$lock_blocker_expired_resources" "$resource")" ;;
            esac
            case ",$preflight_effective_gaps," in
                *",lock_${resource}_expires_missing,"*) lock_blocker_missing_expiry_resources="$(append_csv_unique "$lock_blocker_missing_expiry_resources" "$resource")" ;;
            esac
            if [ "$preflight_effective_authority" = local_status ]; then
                expires="$(field_value "mustang_018_lock_${resource}_expires" "final_mustang_018_lock_${resource}_expires")"
            fi
            if is_utc_like "$expires"; then
                lock_blocker_expiries="$(append_csv_unique "$lock_blocker_expiries" "$resource:$expires")"
                blocking_claims_release_after_utc="$(max_utc_value "$blocking_claims_release_after_utc" "$expires")"
            fi
            ;;
    esac
    case ",$preflight_effective_gaps," in
        *",lock_${resource}_source_ref_"*)
            source_ref_blocker=yes
            source_ref_blockers="$(append_csv_unique "$source_ref_blockers" "$resource")"
            ;;
    esac
done

if [ "$preflight_effective_authority" = build_machine_wakeup_wrapper ]; then
    [ "$build_machine_wakeup_remote_board_claim_blocker_expiries" = missing ] ||
        board_claim_blocker_expiries="$build_machine_wakeup_remote_board_claim_blocker_expiries"
    [ "$build_machine_wakeup_remote_lock_blocker_expiries" = missing ] ||
        lock_blocker_expiries="$build_machine_wakeup_remote_lock_blocker_expiries"
    [ "$build_machine_wakeup_remote_board_claim_blocker_expired_resources" = missing ] ||
        board_claim_blocker_expired_resources="$build_machine_wakeup_remote_board_claim_blocker_expired_resources"
    [ "$build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources" = missing ] ||
        board_claim_blocker_missing_expiry_resources="$build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources"
    [ "$build_machine_wakeup_remote_lock_blocker_expired_resources" = missing ] ||
        lock_blocker_expired_resources="$build_machine_wakeup_remote_lock_blocker_expired_resources"
    [ "$build_machine_wakeup_remote_lock_blocker_missing_expiry_resources" = missing ] ||
        lock_blocker_missing_expiry_resources="$build_machine_wakeup_remote_lock_blocker_missing_expiry_resources"
    [ "$build_machine_wakeup_remote_blocking_claims_release_after_utc" = missing ] ||
        blocking_claims_release_after_utc="$build_machine_wakeup_remote_blocking_claims_release_after_utc"
fi

if [ "$preflight_effective_status" = READY_FOR_018_ATTENDED_EXECUTE ]; then
    summary_result=READY_FOR_ATTENDED_EXECUTE
else
    summary_result=BLOCKED
fi

if [ "$summary_result" = READY_FOR_ATTENDED_EXECUTE ]; then
    blocker_reason=ready_for_attended_execute_after_claim_preflight
    safe_unattended_action=keep_porcelain_stock_wait_for_operator_confirmation
elif [ -n "$other_lane_claim_holders" ]; then
    blocker_reason=blocked_by_other_lane_claims_or_locks
    safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet
elif [ "$operator_blocker" = yes ]; then
    blocker_reason=blocked_by_operator_unavailable_or_missing
    safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet
elif [ "$gate_blocker" = yes ]; then
    blocker_reason=blocked_by_018_artifact_gate
    safe_unattended_action=refresh_018_dry_run_artifacts_before_claiming
elif [ "$source_ref_blocker" = yes ]; then
    blocker_reason=blocked_by_source_ref_guard
    safe_unattended_action=regenerate_wakeup_packet_claim_plan_and_lock_source_refs
elif [ -n "$board_claim_blockers" ] || [ -n "$lock_blockers" ]; then
    blocker_reason=blocked_by_missing_p_mustang_claims_or_locks
    safe_unattended_action=prepare_claim_plan_only_do_not_touch_phone
else
    blocker_reason=blocked_unknown_review_status_file
    safe_unattended_action=inspect_status_file_board_and_locks
fi

blocker_count=0
[ "$operator_blocker" = no ] || blocker_count=$((blocker_count + 1))
[ "$gate_blocker" = no ] || blocker_count=$((blocker_count + 1))
[ -z "$board_claim_blockers" ] || blocker_count=$((blocker_count + 1))
[ -z "$lock_blockers" ] || blocker_count=$((blocker_count + 1))
if [ "$source_ref_blocker" = yes ] && [ -z "$lock_blockers" ]; then
    blocker_count=$((blocker_count + 1))
fi

cat <<EOF
summary_result=$summary_result
phone_run_authorized=no
status_file=$STATUS_FILE
lane_status=$lane_status
next_p_mustang_action=$next_action
mustang_018_result=$mustang_018_result
mustang_018_gate_gap_count=$mustang_018_gate_gap_count
mustang_018_summary_source_ref=$mustang_018_summary_source_ref
mustang_018_summary_source_ref_status=$mustang_018_summary_source_ref_status
mustang_018_summary_source_ref_matches=$mustang_018_summary_source_ref_matches
mustang_018_source_ref=$mustang_018_source_ref
mustang_018_source_ref_status=$mustang_018_source_ref_status
mustang_018_attended_preflight_status=$preflight_status
mustang_018_attended_preflight_gap_count=$preflight_gap_count
mustang_018_attended_preflight_gaps=$preflight_gaps
attended_preflight_effective_authority=$preflight_effective_authority
attended_preflight_effective_status=$preflight_effective_status
attended_preflight_effective_gap_count=$preflight_effective_gap_count
attended_preflight_effective_gaps=$preflight_effective_gaps
operator_blocker=$operator_blocker
gate_blocker=$gate_blocker
board_claim_blockers=${board_claim_blockers:-none}
lock_blockers=${lock_blockers:-none}
board_claim_blocker_expiries=${board_claim_blocker_expiries:-none}
lock_blocker_expiries=${lock_blocker_expiries:-none}
board_claim_blocker_expired_resources=${board_claim_blocker_expired_resources:-none}
board_claim_blocker_missing_expiry_resources=${board_claim_blocker_missing_expiry_resources:-none}
lock_blocker_expired_resources=${lock_blocker_expired_resources:-none}
lock_blocker_missing_expiry_resources=${lock_blocker_missing_expiry_resources:-none}
blocking_claims_release_after_utc=${blocking_claims_release_after_utc:-none}
other_lane_claim_holders=${other_lane_claim_holders:-none}
source_ref_blocker=$source_ref_blocker
source_ref_blockers=${source_ref_blockers:-none}
blocker_count=$blocker_count
blocker_reason=$blocker_reason
safe_unattended_action=$safe_unattended_action
green_lane_status=$green_lane_status
green_next_operator_action=$green_next_operator_action
green_supervisor_final_result=$green_supervisor_final_result
green_supervisor_action_result=$green_supervisor_action_result
green_supervisor_progress_stale=$green_supervisor_progress_stale
intake_candidate_scan_result=$intake_candidate_scan_result
intake_candidate_scan_scanned=$intake_candidate_scan_scanned
intake_candidate_scan_ready=$intake_candidate_scan_ready
intake_candidate_scan_malformed=$intake_candidate_scan_malformed
intake_candidate_scan_log=$intake_candidate_scan_log
build_machine_wakeup_remote_candidate_scan_result=$build_machine_wakeup_remote_candidate_scan_result
build_machine_wakeup_remote_candidate_scan_scanned=$build_machine_wakeup_remote_candidate_scan_scanned
build_machine_wakeup_remote_candidate_scan_ready=$build_machine_wakeup_remote_candidate_scan_ready
build_machine_wakeup_remote_candidate_scan_malformed=$build_machine_wakeup_remote_candidate_scan_malformed
build_machine_wakeup_remote_candidate_scan_file=$build_machine_wakeup_remote_candidate_scan_file
build_machine_wakeup_remote_attended_preflight_status=$build_machine_wakeup_remote_attended_preflight_status
build_machine_wakeup_remote_attended_preflight_gap_count=$build_machine_wakeup_remote_attended_preflight_gap_count
build_machine_wakeup_remote_attended_preflight_gaps=$build_machine_wakeup_remote_attended_preflight_gaps
green_max77759_result=$green_max77759_result
green_max77759_gate_gap_count=$green_max77759_gate_gap_count
green_max77759_review_result=$green_max77759_review_result
green_max77759_review_pass_count=$green_max77759_review_pass_count
green_max77759_review_gap_count=$green_max77759_review_gap_count
green_max77759_review_candidate_verdict=$green_max77759_review_candidate_verdict
green_max77759_review_candidate_downstream=$green_max77759_review_candidate_downstream
green_max77759_review_candidate_hid=$green_max77759_review_candidate_hid
green_max77759_review_candidate_input=$green_max77759_review_candidate_input
green_max77759_review_candidate_usb_comm_true=$green_max77759_review_candidate_usb_comm_true
green_max77759_review_passed=$green_max77759_review_passed
green_d6_audit_result=$green_d6_audit_result
green_d6_audit_pass_count=$green_d6_audit_pass_count
green_d6_audit_gap_count=$green_d6_audit_gap_count
green_module_bind_audit_018_review_waiting_supplier_active=$green_018_review_waiting_supplier_active
green_module_bind_audit_018_review_role_switch_waiting_supplier_values=$green_018_review_role_switch_waiting_supplier_values
green_module_bind_audit_018_review_role_switch_waiting_supplier_active=$green_018_review_role_switch_waiting_supplier_active
green_module_bind_audit_018_review_role_switch_device_links=$green_018_review_role_switch_device_links
green_module_bind_audit_018_review_deferred_probe_listed=$green_018_review_deferred_probe_listed
green_module_bind_audit_018_review_discriminator_summary=$green_018_review_discriminator_summary
green_module_bind_audit_018_review_effective_authority=$green_018_review_effective_authority
green_module_bind_audit_018_review_effective_freshness_result=$green_018_review_effective_freshness_result
green_module_bind_audit_018_review_effective_next_result=$green_018_review_effective_next_result
green_module_bind_audit_018_review_effective_next_candidate=$green_018_review_effective_next_candidate
green_module_bind_audit_018_review_effective_phone_run_authorized=$green_018_review_effective_phone_run_authorized
green_module_bind_audit_018_review_effective_waiting_supplier_active=$green_018_review_effective_waiting_supplier_active
green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=$green_018_review_effective_role_switch_waiting_supplier_values
green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=$green_018_review_effective_role_switch_waiting_supplier_active
green_module_bind_audit_018_review_effective_role_switch_device_links=$green_018_review_effective_role_switch_device_links
green_module_bind_audit_018_review_effective_deferred_probe_listed=$green_018_review_effective_deferred_probe_listed
green_module_bind_audit_018_review_effective_discriminator_summary=$green_018_review_effective_discriminator_summary
remote_green_module_bind_audit_018_latest_result=$remote_green_018_latest_result
remote_green_module_bind_audit_018_latest_stale=$remote_green_018_latest_stale
remote_green_module_bind_audit_018_review_freshness_result=$remote_green_018_review_freshness_result
remote_green_module_bind_audit_018_review_next_result=$remote_green_018_review_next_result
remote_green_module_bind_audit_018_review_next_candidate=$remote_green_018_review_next_candidate
remote_green_module_bind_audit_018_review_phone_run_authorized=$remote_green_018_review_phone_run_authorized
remote_green_module_bind_audit_018_review_waiting_supplier_active=$remote_green_018_review_waiting_supplier_active
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values=$remote_green_018_review_role_switch_waiting_supplier_values
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active=$remote_green_018_review_role_switch_waiting_supplier_active
remote_green_module_bind_audit_018_review_role_switch_device_links=$remote_green_018_review_role_switch_device_links
remote_green_module_bind_audit_018_review_deferred_probe_listed=$remote_green_018_review_deferred_probe_listed
remote_green_module_bind_audit_018_review_discriminator_summary=$remote_green_018_review_discriminator_summary
remote_mustang_018_review_packet_role_switch_waiting_supplier_values=$remote_review_packet_role_switch_waiting_supplier_values
remote_mustang_018_review_packet_role_switch_waiting_supplier_active=$remote_review_packet_role_switch_waiting_supplier_active
remote_mustang_018_review_packet_role_switch_device_links=$remote_review_packet_role_switch_device_links
claim_plan_evidence=$claim_plan_evidence
claim_plan_evidence_status=$claim_plan_evidence_status
claim_plan_effective_authority=$claim_plan_effective_authority
claim_plan_effective_evidence=$claim_plan_effective_evidence
claim_plan_effective_evidence_status=$claim_plan_effective_evidence_status
build_machine_wakeup_remote_claim_plan_evidence=$build_machine_wakeup_remote_claim_plan_evidence
build_machine_wakeup_remote_claim_plan_evidence_status=$build_machine_wakeup_remote_claim_plan_evidence_status
d6_audit_result=$d6_audit_result
d6_rootfs_bundle=$d6_rootfs_bundle
d6_rootfs_expected_source_ref=$d6_rootfs_expected_source_ref
d6_rootfs_expected_doc_path=$d6_rootfs_expected_doc_path
d6_audit_source_ref=$d6_audit_source_ref
d6_audit_source_ref_status=$d6_audit_source_ref_status
d6_audit_pass_count=$d6_audit_pass_count
d6_audit_gap_count=$d6_audit_gap_count
d6_audit_gap_keys=$d6_audit_gap_keys
d6_audit_minimum_next_step=$d6_audit_minimum_next_step
d6_audit_log=$d6_audit_log
d6_audit_effective_authority=$d6_audit_effective_authority
d6_audit_effective_result=$d6_audit_effective_result
d6_audit_effective_source_ref=$d6_audit_effective_source_ref
d6_audit_effective_source_ref_status=$d6_audit_effective_source_ref_status
d6_audit_effective_pass_count=$d6_audit_effective_pass_count
d6_audit_effective_gap_count=$d6_audit_effective_gap_count
d6_audit_effective_gap_keys=$d6_audit_effective_gap_keys
d6_audit_effective_log=$d6_audit_effective_log
d6_audit_effective_minimum_next_step=$d6_audit_effective_minimum_next_step
mustang_018_review_packet_status=$review_packet_status
mustang_018_review_packet_result=$review_packet_result
mustang_018_review_packet_next_candidate=$review_packet_next_candidate
mustang_018_review_packet_next_action=$review_packet_next_action
mustang_018_review_packet_phone_run_authorized=$review_packet_phone_run_authorized
mustang_018_review_packet_remote_summary=$review_packet_remote_summary
mustang_018_review_packet_role_switch_waiting_supplier_values=$review_packet_role_switch_waiting_supplier_values
mustang_018_review_packet_role_switch_waiting_supplier_active=$review_packet_role_switch_waiting_supplier_active
mustang_018_review_packet_role_switch_device_links=$review_packet_role_switch_device_links
mustang_018_review_packet_effective_role_switch_authority=$review_packet_effective_role_switch_authority
mustang_018_review_packet_effective_role_switch_waiting_supplier_values=$review_packet_effective_role_switch_waiting_supplier_values
mustang_018_review_packet_effective_role_switch_waiting_supplier_active=$review_packet_effective_role_switch_waiting_supplier_active
mustang_018_review_packet_effective_role_switch_device_links=$review_packet_effective_role_switch_device_links
mustang_018_review_packet_tcpm_debug_mux_host=$review_packet_tcpm_debug_mux_host
mustang_018_review_packet_tcpm_debug_pd_traffic=$review_packet_tcpm_debug_pd_traffic
mustang_018_review_packet_tcpm_debug_usb_comm_false=$review_packet_tcpm_debug_usb_comm_false
mustang_018_review_packet_tcpm_debug_usb_comm_true=$review_packet_tcpm_debug_usb_comm_true
mustang_018_review_packet_tcpc_regmap_present=$review_packet_tcpc_regmap_present
mustang_018_review_packet_tcpc_regmap_range_0_95=$review_packet_tcpc_regmap_range_0_95
mustang_018_review_packet_power_refresh_fields_present=$review_packet_power_refresh_fields_present
mustang_018_review_packet_regulator_class_present=$review_packet_regulator_class_present
mustang_018_review_packet_regulator_2_present=$review_packet_regulator_2_present
mustang_018_review_packet_fixed_usb_vreg_paths=$review_packet_fixed_usb_vreg_paths
mustang_018_review_packet_usb_power_uevent_present=$review_packet_usb_power_uevent_present
mustang_018_review_packet_tcpm_power_uevent_present=$review_packet_tcpm_power_uevent_present
mustang_018_review_packet_usb_voltage_current_present=$review_packet_usb_voltage_current_present
mustang_018_review_packet_tcpm_voltage_current_present=$review_packet_tcpm_voltage_current_present
mustang_018_review_packet_deferred_probe_detail=$review_packet_deferred_probe_detail
mustang_018_review_packet_waiting_supplier_paths_detail=$review_packet_waiting_supplier_paths_detail
mustang_018_review_packet_waiting_supplier_active_detail=$review_packet_waiting_supplier_active_detail
mustang_018_review_packet_role_switch_waiting_supplier_detail=$review_packet_role_switch_waiting_supplier_detail
mustang_018_review_packet_role_switch_device_link_detail=$review_packet_role_switch_device_link_detail
mustang_018_review_packet_device_link_detail=$review_packet_device_link_detail
mustang_018_review_packet_dp_altmode_detail=$review_packet_dp_altmode_detail
claim_plan_command=$claim_plan_command
wakeup_packet_command=$wakeup_packet_command
build_machine_wakeup_packet_command=$build_machine_wakeup_packet_command
build_machine_wakeup_freshness_result=$build_machine_wakeup_freshness_result
build_machine_wakeup_local_d6_audit_log=$build_machine_wakeup_local_d6_audit_log
build_machine_wakeup_local_d6_audit_gap_file=$build_machine_wakeup_local_d6_audit_gap_file
build_machine_wakeup_local_d6_audit_gap_summary_file=$build_machine_wakeup_local_d6_audit_gap_summary_file
build_machine_wakeup_local_candidate_scan_file=$build_machine_wakeup_local_candidate_scan_file
preflight_ready_check=$ready_check
execute_command=$execute_command
EOF
