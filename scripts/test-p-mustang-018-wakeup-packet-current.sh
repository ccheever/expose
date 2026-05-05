#!/bin/bash
# Expose OS - fixture tests for P-MUSTANG wake-up packet freshness checks.
# @ref LLP 0134#p-mustang - wake-up freshness checks are no-device host-side guards.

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

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-wakeup-current-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

RUN_DIR="$TMP_ROOT/packet"
WRAPPER="$RUN_DIR/local-wrapper-summary.txt"
PACKET="$RUN_DIR/summary.txt"
OUT_CURRENT="$TMP_ROOT/current.txt"
OUT_PACKET_CURRENT="$TMP_ROOT/packet-current.txt"
OUT_STALE="$TMP_ROOT/stale.txt"
OUT_PACKET_STALE="$TMP_ROOT/packet-stale.txt"
OUT_ROOTFS_STALE="$TMP_ROOT/rootfs-stale.txt"
OUT_EXPIRED="$TMP_ROOT/expired.txt"
OUT_PACKET_EXPIRED="$TMP_ROOT/packet-expired.txt"
OUT_MISSING="$TMP_ROOT/missing.txt"
D6_DELIVERABLES=expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
D6_EVIDENCE_PATHS=expose_kernel_evidence,expose_pid1_evidence,no_stock_init_evidence,host_repeatable_boot_evidence,display_text_evidence,keyboard_shell_input_evidence,rootfs_write_readback_evidence,reboot_persistence_evidence,power_cycle_persistence_evidence,image_source_partition_recovery_evidence,non_operator_reproduction_evidence,evidence_control_transition_evidence
D6_CHECKLIST_ITEMS=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
CLAIM_EVIDENCE=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md
ROOTFS_BUNDLE=/fixture/p-mustang-rootfs
ROOTFS_SOURCE_REF=fixture-rootfs-source-ref
ROOTFS_DOC=docs/pixel-rootfs-target-decision.md
mkdir -p "$RUN_DIR"

touch "$RUN_DIR/status-d6-audit.txt"
touch "$RUN_DIR/d6-audit-gaps.txt"
touch "$RUN_DIR/d6-audit-gap-summary.txt"
touch "$RUN_DIR/retained-candidate-scan.txt"

cat >"$PACKET" <<EOF
packet_result=BLOCKED_OPERATOR_OR_CLAIMS
phone_run_authorized=no
touches_phone=no
mutates_board=no
mutates_locks=no
run_dir=$RUN_DIR
mustang_018_source_ref=fixture-current-source-ref
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
mustang_018_attended_preflight_gap_count=16
mustang_018_attended_preflight_gaps=lock_build-machine-adb-server_lane_P-GREEN
attended_preflight_effective_authority=build_machine_wakeup_wrapper
attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
attended_preflight_effective_gap_count=17
attended_preflight_effective_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_source_ref=fixture-current-source-ref
d6_audit_source_ref_status=fixture
d6_audit_pass_count=6
d6_audit_gap_count=25
d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
d6_objective=porcelain_single_device_d6
d6_required_deliverables=$D6_DELIVERABLES
d6_required_evidence_paths=$D6_EVIDENCE_PATHS
d6_completion_missing_requirements=manifest:keyboard_shell_input,rootfs_write_readback
d6_completion_audit_status=FAIL
d6_prompt_to_artifact_checklist_items=$D6_CHECKLIST_ITEMS
d6_checklist_lane_identity_status=PASS
d6_checklist_expose_kernel_active_status=GAP
d6_checklist_expose_pid1_status=GAP
d6_checklist_no_stock_init_status=GAP
d6_checklist_host_repeatable_boot_status=GAP
d6_checklist_built_in_display_text_status=GAP
d6_checklist_keyboard_shell_input_status=GAP
d6_checklist_rootfs_bundle_review_status=PASS
d6_checklist_rootfs_write_readback_status=GAP
d6_checklist_reboot_persistence_status=GAP
d6_checklist_power_cycle_persistence_status=GAP
d6_checklist_image_source_partition_recovery_doc_status=GAP
d6_checklist_non_operator_reproduction_status=GAP
d6_checklist_evidence_control_transition_status=GAP
d6_audit_log=/tmp/fixture-d6-audit.txt
d6_rootfs_bundle=$ROOTFS_BUNDLE
d6_rootfs_expected_source_ref=$ROOTFS_SOURCE_REF
d6_rootfs_expected_doc_path=$ROOTFS_DOC
d6_audit_gap_file=$RUN_DIR/d6-audit-gaps.txt
d6_audit_gap_summary_file=$RUN_DIR/d6-audit-gap-summary.txt
d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
candidate_scan_result=NO_READY_CANDIDATES
candidate_scan_scanned=2
candidate_scan_ready=0
candidate_scan_malformed=0
candidate_scan_file=/tmp/fixture-retained-candidate-scan.txt
other_lane_claim_holders=P-GREEN
blocker_reason=blocked_by_other_lane_claims_or_locks
safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet
green_lane_status=BLOCKED_TARGET_ABSENT
green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
green_supervisor_final_result=missing
green_supervisor_action_result=missing
green_supervisor_progress_stale=missing
green_module_bind_audit_018_summary=/fixture/p-green-selected-summary.txt
green_module_bind_audit_018_summary_source=reviewed_summary_fallback
green_module_bind_audit_018_latest_summary=/fixture/p-green-latest-summary.txt
green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
green_module_bind_audit_018_latest_gate_gap_count=0
green_module_bind_audit_018_latest_age_seconds=2770
green_module_bind_audit_018_latest_stale=yes
green_module_bind_audit_018_latest_stale_threshold_seconds=900
green_module_bind_audit_018_latest_review_present=no
green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=fixture-green-expected-sha
green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=fixture-green-actual-sha
green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=fixture-green-artifacts-expected-sha
green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=fixture-green-artifacts-actual-sha
green_module_bind_audit_018_review_current=no
green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
green_module_bind_audit_018_review_result=PASS_018_BIND_AUDIT_CLASSIFIED
green_module_bind_audit_018_review_verdict=BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW
green_module_bind_audit_018_review_gap_count=0
green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup
green_module_bind_audit_018_review_phone_run_authorized=no
green_module_bind_audit_018_review_waiting_supplier_active=yes
green_module_bind_audit_018_review_role_switch_waiting_supplier_values=yes
green_module_bind_audit_018_review_role_switch_waiting_supplier_active=yes
green_module_bind_audit_018_review_role_switch_device_links=yes
green_module_bind_audit_018_review_deferred_probe_listed=no
green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing
green_module_bind_audit_018_review_deferred_probe_detail=none
green_module_bind_audit_018_review_waiting_supplier_paths_detail=none
green_module_bind_audit_018_review_waiting_supplier_active_detail=none
green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=none
green_module_bind_audit_018_review_role_switch_device_link_detail=none
green_module_bind_audit_018_review_device_link_detail=none
green_module_bind_audit_018_review_dp_altmode_detail=missing
green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper
green_module_bind_audit_018_review_effective_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup
green_module_bind_audit_018_review_effective_phone_run_authorized=no
green_module_bind_audit_018_review_effective_waiting_supplier_active=yes
green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=yes
green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=yes
green_module_bind_audit_018_review_effective_role_switch_device_links=yes
green_module_bind_audit_018_review_effective_deferred_probe_listed=yes
green_module_bind_audit_018_review_effective_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
green_module_bind_audit_018_review_effective_deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch
green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=generic_deferred_probe
green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=generic
green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=waiting-supplier-t28:/sys/kernel/debug/devices_deferred
green_module_bind_audit_018_review_effective_waiting_supplier_active_detail=devices-deferred-t28:c410000.usb_phy-role-switch
green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
green_module_bind_audit_018_review_effective_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
green_module_bind_audit_018_review_effective_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
green_module_bind_audit_018_review_effective_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
remote_green_module_bind_audit_018_review_deferred_probe_listed=yes
remote_green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
remote_green_module_bind_audit_018_review_deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=generic_deferred_probe
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=generic
remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail=waiting-supplier-t28:/sys/kernel/debug/devices_deferred
remote_green_module_bind_audit_018_review_waiting_supplier_active_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
remote_green_module_bind_audit_018_review_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
remote_green_module_bind_audit_018_review_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
remote_green_module_bind_audit_018_review_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
mustang_018_review_packet_role_switch_waiting_supplier_values=yes
mustang_018_review_packet_role_switch_waiting_supplier_active=yes
mustang_018_review_packet_role_switch_device_links=yes
mustang_018_review_packet_deferred_probe_detail=pmustang-kmsg-defer:goog_usb_role_sw
mustang_018_review_packet_deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe
mustang_018_review_packet_deferred_probe_chain_hint_status=match
mustang_018_review_packet_waiting_supplier_paths_detail=none
mustang_018_review_packet_waiting_supplier_active_detail=none
mustang_018_review_packet_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
mustang_018_review_packet_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
mustang_018_review_packet_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
mustang_018_review_packet_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
claim_plan_since_utc=2099-01-01T01:01:01Z
claim_plan_expires_utc=2099-01-01T01:31:01Z
claim_plan_evidence=$CLAIM_EVIDENCE
claim_plan_evidence_status=present
summary_file=$PACKET
EOF

cat >"$WRAPPER" <<EOF
wrapper_result=REMOTE_PACKET_BLOCKED
wrapper_source_ref=fixture-current-source-ref
sync_remote=yes
local_run_dir=$RUN_DIR
local_packet_summary=$RUN_DIR/summary.txt
local_d6_audit_log=$RUN_DIR/status-d6-audit.txt
local_d6_audit_gap_file=$RUN_DIR/d6-audit-gaps.txt
local_d6_audit_gap_summary_file=$RUN_DIR/d6-audit-gap-summary.txt
local_candidate_scan_file=$RUN_DIR/retained-candidate-scan.txt
remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS
remote_mustang_018_source_ref=fixture-current-source-ref
remote_mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
remote_mustang_018_attended_preflight_gap_count=17
remote_mustang_018_attended_preflight_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN
remote_mustang_018_attended_preflight_effective_authority=build_machine_wakeup_wrapper
remote_mustang_018_attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
remote_mustang_018_attended_preflight_effective_gap_count=17
remote_mustang_018_attended_preflight_effective_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN
remote_d6_audit_result=FAIL_D6_INCOMPLETE
remote_d6_audit_source_ref=fixture-current-source-ref
remote_d6_audit_source_ref_status=fixture
remote_d6_audit_pass_count=6
remote_d6_audit_gap_count=25
remote_d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback
remote_d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
remote_d6_objective=porcelain_single_device_d6
remote_d6_required_deliverables=$D6_DELIVERABLES
remote_d6_required_evidence_paths=$D6_EVIDENCE_PATHS
remote_d6_completion_missing_requirements=manifest:keyboard_shell_input,rootfs_write_readback
remote_d6_completion_audit_status=FAIL
remote_d6_prompt_to_artifact_checklist_items=$D6_CHECKLIST_ITEMS
remote_d6_checklist_lane_identity_status=PASS
remote_d6_checklist_expose_kernel_active_status=GAP
remote_d6_checklist_expose_pid1_status=GAP
remote_d6_checklist_no_stock_init_status=GAP
remote_d6_checklist_host_repeatable_boot_status=GAP
remote_d6_checklist_built_in_display_text_status=GAP
remote_d6_checklist_keyboard_shell_input_status=GAP
remote_d6_checklist_rootfs_bundle_review_status=PASS
remote_d6_checklist_rootfs_write_readback_status=GAP
remote_d6_checklist_reboot_persistence_status=GAP
remote_d6_checklist_power_cycle_persistence_status=GAP
remote_d6_checklist_image_source_partition_recovery_doc_status=GAP
remote_d6_checklist_non_operator_reproduction_status=GAP
remote_d6_checklist_evidence_control_transition_status=GAP
remote_d6_audit_log=/tmp/fixture-d6-audit.txt
remote_d6_rootfs_bundle=$ROOTFS_BUNDLE
remote_d6_rootfs_expected_source_ref=$ROOTFS_SOURCE_REF
remote_d6_rootfs_expected_doc_path=$ROOTFS_DOC
remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE
remote_d6_gap_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
remote_candidate_scan_result=NO_READY_CANDIDATES
remote_candidate_scan_scanned=2
remote_candidate_scan_ready=0
remote_candidate_scan_malformed=0
remote_candidate_scan_file=/tmp/fixture-retained-candidate-scan.txt
remote_other_lane_claim_holders=P-GREEN
remote_blocker_reason=blocked_by_other_lane_claims_or_locks
remote_safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet
remote_green_lane_status=BLOCKED_TARGET_ABSENT
remote_green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
remote_green_supervisor_final_result=missing
remote_green_supervisor_action_result=missing
remote_green_supervisor_progress_stale=missing
remote_green_module_bind_audit_018_summary=/fixture/p-green-selected-summary.txt
remote_green_module_bind_audit_018_summary_source=reviewed_summary_fallback
remote_green_module_bind_audit_018_latest_summary=/fixture/p-green-latest-summary.txt
remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
remote_green_module_bind_audit_018_latest_gate_gap_count=0
remote_green_module_bind_audit_018_latest_age_seconds=2770
remote_green_module_bind_audit_018_latest_stale=yes
remote_green_module_bind_audit_018_latest_stale_threshold_seconds=900
remote_green_module_bind_audit_018_latest_review_present=no
remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=fixture-green-expected-sha
remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=fixture-green-actual-sha
remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=fixture-green-artifacts-expected-sha
remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=fixture-green-artifacts-actual-sha
remote_green_module_bind_audit_018_review_current=no
remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
remote_green_module_bind_audit_018_review_result=PASS_018_BIND_AUDIT_CLASSIFIED
remote_green_module_bind_audit_018_review_verdict=BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW
remote_green_module_bind_audit_018_review_gap_count=0
remote_green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
remote_green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup
remote_green_module_bind_audit_018_review_phone_run_authorized=no
remote_green_module_bind_audit_018_review_waiting_supplier_active=yes
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values=yes
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active=yes
remote_green_module_bind_audit_018_review_role_switch_device_links=yes
remote_green_module_bind_audit_018_review_deferred_probe_listed=yes
remote_green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
remote_green_module_bind_audit_018_review_deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=generic_deferred_probe
remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=generic
remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail=waiting-supplier-t28:/sys/kernel/debug/devices_deferred
remote_green_module_bind_audit_018_review_waiting_supplier_active_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
remote_green_module_bind_audit_018_review_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
remote_green_module_bind_audit_018_review_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
remote_green_module_bind_audit_018_review_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
remote_green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper
remote_green_module_bind_audit_018_review_effective_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
remote_green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
remote_green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup
remote_green_module_bind_audit_018_review_effective_phone_run_authorized=no
remote_green_module_bind_audit_018_review_effective_waiting_supplier_active=yes
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values=yes
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_active=yes
remote_green_module_bind_audit_018_review_effective_role_switch_device_links=yes
remote_green_module_bind_audit_018_review_effective_deferred_probe_listed=yes
remote_green_module_bind_audit_018_review_effective_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
remote_green_module_bind_audit_018_review_effective_deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=generic_deferred_probe
remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=generic
remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail=waiting-supplier-t28:/sys/kernel/debug/devices_deferred
remote_green_module_bind_audit_018_review_effective_waiting_supplier_active_detail=devices-deferred-t28:c410000.usb_phy-role-switch
remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
remote_green_module_bind_audit_018_review_effective_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
remote_green_module_bind_audit_018_review_effective_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
remote_green_module_bind_audit_018_review_effective_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
remote_mustang_018_review_packet_role_switch_waiting_supplier_values=yes
remote_mustang_018_review_packet_role_switch_waiting_supplier_active=yes
remote_mustang_018_review_packet_role_switch_device_links=yes
remote_mustang_018_review_packet_deferred_probe_detail=pmustang-kmsg-defer:goog_usb_role_sw
remote_mustang_018_review_packet_deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe
remote_mustang_018_review_packet_deferred_probe_chain_hint_status=match
remote_mustang_018_review_packet_waiting_supplier_paths_detail=none
remote_mustang_018_review_packet_waiting_supplier_active_detail=none
remote_mustang_018_review_packet_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
remote_mustang_018_review_packet_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
remote_mustang_018_review_packet_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
remote_mustang_018_review_packet_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
remote_claim_plan_since_utc=2099-01-01T01:01:01Z
remote_claim_plan_expires_utc=2099-01-01T01:31:01Z
remote_claim_plan_evidence=$CLAIM_EVIDENCE
remote_claim_plan_evidence_status=present
EOF

set +e
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$WRAPPER" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_CURRENT"
rc_current=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$PACKET" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_PACKET_CURRENT"
rc_packet_current=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$WRAPPER" \
    --expected-source-ref fixture-newer-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_STALE"
rc_stale=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$PACKET" \
    --expected-source-ref fixture-newer-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_PACKET_STALE"
rc_packet_stale=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$WRAPPER" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref fixture-newer-rootfs-source-ref \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_ROOTFS_STALE"
rc_rootfs_stale=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:32:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$WRAPPER" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_EXPIRED"
rc_expired=$?
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:32:00Z \
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$PACKET" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_PACKET_EXPIRED"
rc_packet_expired=$?
"$REPO_ROOT/scripts/check-p-mustang-018-wakeup-packet-current.sh" \
    --summary "$TMP_ROOT/missing-summary.txt" \
    --expected-source-ref fixture-current-source-ref \
    --expected-rootfs-source-ref "$ROOTFS_SOURCE_REF" \
    --expected-rootfs-doc-path "$ROOTFS_DOC" \
    >"$OUT_MISSING"
rc_missing=$?
set -e

assert_eq current_rc 0 "$rc_current"
assert_eq current_result CURRENT "$(summary_value packet_freshness_result "$OUT_CURRENT")"
assert_eq current_kind wrapper "$(summary_value summary_kind "$OUT_CURRENT")"
assert_eq current_phone no "$(summary_value phone_run_authorized "$OUT_CURRENT")"
assert_eq current_wrapper_match yes "$(summary_value wrapper_source_ref_matches "$OUT_CURRENT")"
assert_eq current_remote_match yes "$(summary_value remote_source_ref_matches "$OUT_CURRENT")"
assert_eq current_expected_rootfs_source "$ROOTFS_SOURCE_REF" "$(summary_value expected_rootfs_source_ref "$OUT_CURRENT")"
assert_eq current_expected_rootfs_doc "$ROOTFS_DOC" "$(summary_value expected_rootfs_doc_path "$OUT_CURRENT")"
assert_eq current_rootfs_source_match yes "$(summary_value remote_d6_rootfs_expected_source_ref_matches "$OUT_CURRENT")"
assert_eq current_rootfs_doc_match yes "$(summary_value remote_d6_rootfs_expected_doc_path_matches "$OUT_CURRENT")"
assert_eq current_sync yes "$(summary_value sync_remote_ok "$OUT_CURRENT")"
assert_eq current_remote_d6_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value remote_d6_audit_gap_keys "$OUT_CURRENT")"
assert_eq current_effective_preflight_authority build_machine_wakeup_wrapper "$(summary_value remote_mustang_018_attended_preflight_effective_authority "$OUT_CURRENT")"
assert_eq current_effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value remote_mustang_018_attended_preflight_effective_status "$OUT_CURRENT")"
assert_eq current_effective_preflight_gap_count 17 "$(summary_value remote_mustang_018_attended_preflight_effective_gap_count "$OUT_CURRENT")"
assert_eq current_remote_d6_source_ref fixture-current-source-ref "$(summary_value remote_d6_audit_source_ref "$OUT_CURRENT")"
assert_eq current_remote_d6_source_ref_status fixture "$(summary_value remote_d6_audit_source_ref_status "$OUT_CURRENT")"
assert_eq current_remote_d6_passes 6 "$(summary_value remote_d6_audit_pass_count "$OUT_CURRENT")"
assert_eq current_remote_d6_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value remote_d6_audit_minimum_next_step "$OUT_CURRENT")"
assert_eq current_d6_completion FAIL "$(summary_value remote_d6_completion_audit_status "$OUT_CURRENT")"
assert_eq current_d6_missing manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value remote_d6_completion_missing_requirements "$OUT_CURRENT")"
assert_eq current_d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value remote_d6_prompt_to_artifact_checklist_items "$OUT_CURRENT")"
assert_eq current_d6_checklist_lane_identity PASS "$(summary_value remote_d6_checklist_lane_identity_status "$OUT_CURRENT")"
assert_eq current_d6_checklist_rootfs_bundle PASS "$(summary_value remote_d6_checklist_rootfs_bundle_review_status "$OUT_CURRENT")"
assert_eq current_d6_checklist_keyboard GAP "$(summary_value remote_d6_checklist_keyboard_shell_input_status "$OUT_CURRENT")"
assert_eq current_remote_d6_log /tmp/fixture-d6-audit.txt "$(summary_value remote_d6_audit_log "$OUT_CURRENT")"
assert_eq current_d6_rootfs_bundle "$ROOTFS_BUNDLE" "$(summary_value remote_d6_rootfs_bundle "$OUT_CURRENT")"
assert_eq current_d6_rootfs_source "$ROOTFS_SOURCE_REF" "$(summary_value remote_d6_rootfs_expected_source_ref "$OUT_CURRENT")"
assert_eq current_d6_rootfs_doc "$ROOTFS_DOC" "$(summary_value remote_d6_rootfs_expected_doc_path "$OUT_CURRENT")"
assert_eq current_local_d6_log "$RUN_DIR/status-d6-audit.txt" "$(summary_value local_d6_audit_log "$OUT_CURRENT")"
assert_eq current_local_d6_log_exists yes "$(summary_value local_d6_audit_log_exists "$OUT_CURRENT")"
assert_eq current_local_candidate_scan "$RUN_DIR/retained-candidate-scan.txt" "$(summary_value local_candidate_scan_file "$OUT_CURRENT")"
assert_eq current_local_candidate_scan_exists yes "$(summary_value local_candidate_scan_file_exists "$OUT_CURRENT")"
assert_eq current_candidate_scan NO_READY_CANDIDATES "$(summary_value remote_candidate_scan_result "$OUT_CURRENT")"
assert_eq current_candidate_ready 0 "$(summary_value remote_candidate_scan_ready "$OUT_CURRENT")"
assert_eq current_other_lane P-GREEN "$(summary_value remote_other_lane_claim_holders "$OUT_CURRENT")"
assert_eq current_blocker_reason blocked_by_other_lane_claims_or_locks "$(summary_value remote_blocker_reason "$OUT_CURRENT")"
assert_eq current_safe_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value remote_safe_unattended_action "$OUT_CURRENT")"
assert_eq current_green_lane BLOCKED_TARGET_ABSENT "$(summary_value remote_green_lane_status "$OUT_CURRENT")"
assert_eq current_green_next connect_green_to_build_machine_or_enter_bootloader "$(summary_value remote_green_next_operator_action "$OUT_CURRENT")"
assert_eq current_green_latest MODULE_BIND_AUDIT_018_RUNNING "$(summary_value remote_green_module_bind_audit_018_latest_result "$OUT_CURRENT")"
assert_eq current_green_stale yes "$(summary_value remote_green_module_bind_audit_018_latest_stale "$OUT_CURRENT")"
assert_eq current_green_review STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value remote_green_module_bind_audit_018_review_freshness_result "$OUT_CURRENT")"
assert_eq current_green_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value remote_green_module_bind_audit_018_review_next_result "$OUT_CURRENT")"
assert_eq current_green_waiting_supplier yes "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_active "$OUT_CURRENT")"
assert_eq current_green_role_switch_values yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$OUT_CURRENT")"
assert_eq current_green_role_switch_active yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$OUT_CURRENT")"
assert_eq current_green_role_switch_device_links yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_device_links "$OUT_CURRENT")"
assert_eq current_green_deferred_probe yes "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_listed "$OUT_CURRENT")"
assert_eq current_green_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value remote_green_module_bind_audit_018_review_discriminator_summary "$OUT_CURRENT")"
assert_eq current_green_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_detail "$OUT_CURRENT")"
assert_eq current_green_chain_hint generic_deferred_probe "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$OUT_CURRENT")"
assert_eq current_green_chain_hint_status generic "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$OUT_CURRENT")"
assert_eq current_green_waiting_supplier_paths_detail waiting-supplier-t28:/sys/kernel/debug/devices_deferred "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$OUT_CURRENT")"
assert_eq current_green_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_green_module_bind_audit_018_review_dp_altmode_detail "$OUT_CURRENT")"
assert_eq current_green_effective_authority build_machine_wakeup_wrapper "$(summary_value remote_green_module_bind_audit_018_review_effective_authority "$OUT_CURRENT")"
assert_eq current_green_effective_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value remote_green_module_bind_audit_018_review_effective_next_result "$OUT_CURRENT")"
assert_eq current_green_effective_candidate pixel_role_switch_supplier_bind_followup "$(summary_value remote_green_module_bind_audit_018_review_effective_next_candidate "$OUT_CURRENT")"
assert_eq current_green_effective_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value remote_green_module_bind_audit_018_review_effective_discriminator_summary "$OUT_CURRENT")"
assert_eq current_green_effective_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$OUT_CURRENT")"
assert_eq current_green_effective_chain_hint generic_deferred_probe "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$OUT_CURRENT")"
assert_eq current_green_effective_chain_hint_status generic "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$OUT_CURRENT")"
assert_eq current_green_effective_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$OUT_CURRENT")"
assert_eq current_role_switch_values yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_values "$OUT_CURRENT")"
assert_eq current_role_switch_active yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_active "$OUT_CURRENT")"
assert_eq current_role_switch_device_links yes "$(summary_value remote_mustang_018_review_packet_role_switch_device_links "$OUT_CURRENT")"
assert_eq current_deferred_probe_detail pmustang-kmsg-defer:goog_usb_role_sw "$(summary_value remote_mustang_018_review_packet_deferred_probe_detail "$OUT_CURRENT")"
assert_eq current_chain_hint pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint "$OUT_CURRENT")"
assert_eq current_chain_hint_status match "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint_status "$OUT_CURRENT")"
assert_eq current_waiting_supplier_paths none "$(summary_value remote_mustang_018_review_packet_waiting_supplier_paths_detail "$OUT_CURRENT")"
assert_eq current_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_detail "$OUT_CURRENT")"
assert_eq current_device_link_detail 'consumer:c450000.usb3->supplier:c410000.usb_phy' "$(summary_value remote_mustang_018_review_packet_device_link_detail "$OUT_CURRENT")"
assert_eq current_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_mustang_018_review_packet_dp_altmode_detail "$OUT_CURRENT")"
assert_eq current_claim_since 2099-01-01T01:01:01Z "$(summary_value remote_claim_plan_since_utc "$OUT_CURRENT")"
assert_eq current_claim_expires 2099-01-01T01:31:01Z "$(summary_value remote_claim_plan_expires_utc "$OUT_CURRENT")"
assert_eq current_claim_now 2099-01-01T01:15:00Z "$(summary_value claim_plan_now_utc "$OUT_CURRENT")"
assert_eq current_claim_expiry_status active "$(summary_value claim_plan_expiry_status "$OUT_CURRENT")"
assert_eq current_claim_policy rerun_print_claim_plan_after_operator_returns "$(summary_value claim_plan_apply_policy "$OUT_CURRENT")"
assert_eq current_claim_evidence "$CLAIM_EVIDENCE" "$(summary_value remote_claim_plan_evidence "$OUT_CURRENT")"
assert_eq current_claim_evidence_status present "$(summary_value remote_claim_plan_evidence_status "$OUT_CURRENT")"
assert_eq current_gap_summary yes "$(summary_value local_d6_audit_gap_summary_file_exists "$OUT_CURRENT")"
assert_eq current_gaps none "$(summary_value freshness_gaps "$OUT_CURRENT")"

assert_eq packet_current_rc 0 "$rc_packet_current"
assert_eq packet_current_result CURRENT "$(summary_value packet_freshness_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_kind authoritative_packet "$(summary_value summary_kind "$OUT_PACKET_CURRENT")"
assert_eq packet_current_wrapper_match not_applicable "$(summary_value wrapper_source_ref_matches "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_match yes "$(summary_value remote_source_ref_matches "$OUT_PACKET_CURRENT")"
assert_eq packet_current_expected_rootfs_source "$ROOTFS_SOURCE_REF" "$(summary_value expected_rootfs_source_ref "$OUT_PACKET_CURRENT")"
assert_eq packet_current_expected_rootfs_doc "$ROOTFS_DOC" "$(summary_value expected_rootfs_doc_path "$OUT_PACKET_CURRENT")"
assert_eq packet_current_rootfs_source_match yes "$(summary_value remote_d6_rootfs_expected_source_ref_matches "$OUT_PACKET_CURRENT")"
assert_eq packet_current_rootfs_doc_match yes "$(summary_value remote_d6_rootfs_expected_doc_path_matches "$OUT_PACKET_CURRENT")"
assert_eq packet_current_sync yes "$(summary_value sync_remote_ok "$OUT_PACKET_CURRENT")"
assert_eq packet_current_wrapper_result REMOTE_PACKET_BLOCKED "$(summary_value wrapper_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_packet BLOCKED_OPERATOR_OR_CLAIMS "$(summary_value remote_packet_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_d6 FAIL_D6_INCOMPLETE "$(summary_value remote_d6_audit_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_effective_preflight_authority build_machine_wakeup_wrapper "$(summary_value remote_mustang_018_attended_preflight_effective_authority "$OUT_PACKET_CURRENT")"
assert_eq packet_current_effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value remote_mustang_018_attended_preflight_effective_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_effective_preflight_gap_count 17 "$(summary_value remote_mustang_018_attended_preflight_effective_gap_count "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_d6_source_ref fixture-current-source-ref "$(summary_value remote_d6_audit_source_ref "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_d6_source_ref_status fixture "$(summary_value remote_d6_audit_source_ref_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_remote_d6_passes 6 "$(summary_value remote_d6_audit_pass_count "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value remote_d6_prompt_to_artifact_checklist_items "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_checklist_lane_identity PASS "$(summary_value remote_d6_checklist_lane_identity_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_checklist_rootfs_bundle PASS "$(summary_value remote_d6_checklist_rootfs_bundle_review_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_checklist_keyboard GAP "$(summary_value remote_d6_checklist_keyboard_shell_input_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_rootfs_bundle "$ROOTFS_BUNDLE" "$(summary_value remote_d6_rootfs_bundle "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_rootfs_source "$ROOTFS_SOURCE_REF" "$(summary_value remote_d6_rootfs_expected_source_ref "$OUT_PACKET_CURRENT")"
assert_eq packet_current_d6_rootfs_doc "$ROOTFS_DOC" "$(summary_value remote_d6_rootfs_expected_doc_path "$OUT_PACKET_CURRENT")"
assert_eq packet_current_other_lane P-GREEN "$(summary_value remote_other_lane_claim_holders "$OUT_PACKET_CURRENT")"
assert_eq packet_current_blocker_reason blocked_by_other_lane_claims_or_locks "$(summary_value remote_blocker_reason "$OUT_PACKET_CURRENT")"
assert_eq packet_current_safe_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value remote_safe_unattended_action "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_lane BLOCKED_TARGET_ABSENT "$(summary_value remote_green_lane_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_latest MODULE_BIND_AUDIT_018_RUNNING "$(summary_value remote_green_module_bind_audit_018_latest_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_stale yes "$(summary_value remote_green_module_bind_audit_018_latest_stale "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_review STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value remote_green_module_bind_audit_018_review_freshness_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_waiting_supplier yes "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_active "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_role_switch_values yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_role_switch_active yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_role_switch_device_links yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_device_links "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_deferred_probe yes "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_listed "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value remote_green_module_bind_audit_018_review_discriminator_summary "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_chain_hint generic_deferred_probe "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_chain_hint_status generic "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_waiting_supplier_paths_detail waiting-supplier-t28:/sys/kernel/debug/devices_deferred "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_green_module_bind_audit_018_review_dp_altmode_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_authority build_machine_wakeup_wrapper "$(summary_value remote_green_module_bind_audit_018_review_effective_authority "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value remote_green_module_bind_audit_018_review_effective_next_result "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_candidate pixel_role_switch_supplier_bind_followup "$(summary_value remote_green_module_bind_audit_018_review_effective_next_candidate "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value remote_green_module_bind_audit_018_review_effective_discriminator_summary "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_chain_hint generic_deferred_probe "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_chain_hint_status generic "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_green_effective_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_role_switch_values yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_values "$OUT_PACKET_CURRENT")"
assert_eq packet_current_role_switch_active yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_active "$OUT_PACKET_CURRENT")"
assert_eq packet_current_role_switch_device_links yes "$(summary_value remote_mustang_018_review_packet_role_switch_device_links "$OUT_PACKET_CURRENT")"
assert_eq packet_current_deferred_probe_detail pmustang-kmsg-defer:goog_usb_role_sw "$(summary_value remote_mustang_018_review_packet_deferred_probe_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_chain_hint pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint "$OUT_PACKET_CURRENT")"
assert_eq packet_current_chain_hint_status match "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_waiting_supplier_paths none "$(summary_value remote_mustang_018_review_packet_waiting_supplier_paths_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_device_link_detail 'consumer:c450000.usb3->supplier:c410000.usb_phy' "$(summary_value remote_mustang_018_review_packet_device_link_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_mustang_018_review_packet_dp_altmode_detail "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_since 2099-01-01T01:01:01Z "$(summary_value remote_claim_plan_since_utc "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_expires 2099-01-01T01:31:01Z "$(summary_value remote_claim_plan_expires_utc "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_now 2099-01-01T01:15:00Z "$(summary_value claim_plan_now_utc "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_expiry_status active "$(summary_value claim_plan_expiry_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_evidence "$CLAIM_EVIDENCE" "$(summary_value remote_claim_plan_evidence "$OUT_PACKET_CURRENT")"
assert_eq packet_current_claim_evidence_status present "$(summary_value remote_claim_plan_evidence_status "$OUT_PACKET_CURRENT")"
assert_eq packet_current_run_dir "$RUN_DIR" "$(summary_value local_run_dir "$OUT_PACKET_CURRENT")"
assert_eq packet_current_summary "$PACKET" "$(summary_value local_packet_summary "$OUT_PACKET_CURRENT")"
assert_eq packet_current_gaps none "$(summary_value freshness_gaps "$OUT_PACKET_CURRENT")"

assert_eq stale_rc 3 "$rc_stale"
assert_eq stale_result STALE_OR_INCOMPLETE "$(summary_value packet_freshness_result "$OUT_STALE")"
assert_eq stale_wrapper_match no "$(summary_value wrapper_source_ref_matches "$OUT_STALE")"
assert_eq stale_remote_match no "$(summary_value remote_source_ref_matches "$OUT_STALE")"
assert_eq stale_gaps wrapper_source_ref_mismatch,remote_source_ref_mismatch "$(summary_value freshness_gaps "$OUT_STALE")"

assert_eq packet_stale_rc 3 "$rc_packet_stale"
assert_eq packet_stale_result STALE_OR_INCOMPLETE "$(summary_value packet_freshness_result "$OUT_PACKET_STALE")"
assert_eq packet_stale_wrapper_match not_applicable "$(summary_value wrapper_source_ref_matches "$OUT_PACKET_STALE")"
assert_eq packet_stale_remote_match no "$(summary_value remote_source_ref_matches "$OUT_PACKET_STALE")"
assert_eq packet_stale_gaps remote_source_ref_mismatch "$(summary_value freshness_gaps "$OUT_PACKET_STALE")"

assert_eq rootfs_stale_rc 3 "$rc_rootfs_stale"
assert_eq rootfs_stale_result STALE_OR_INCOMPLETE "$(summary_value packet_freshness_result "$OUT_ROOTFS_STALE")"
assert_eq rootfs_stale_source_match no "$(summary_value remote_d6_rootfs_expected_source_ref_matches "$OUT_ROOTFS_STALE")"
assert_eq rootfs_stale_doc_match yes "$(summary_value remote_d6_rootfs_expected_doc_path_matches "$OUT_ROOTFS_STALE")"
assert_eq rootfs_stale_gaps remote_d6_rootfs_expected_source_ref_mismatch "$(summary_value freshness_gaps "$OUT_ROOTFS_STALE")"

assert_eq expired_rc 3 "$rc_expired"
assert_eq expired_result STALE_OR_INCOMPLETE "$(summary_value packet_freshness_result "$OUT_EXPIRED")"
assert_eq expired_status expired "$(summary_value claim_plan_expiry_status "$OUT_EXPIRED")"
assert_eq expired_gaps claim_plan_expired "$(summary_value freshness_gaps "$OUT_EXPIRED")"

assert_eq packet_expired_rc 3 "$rc_packet_expired"
assert_eq packet_expired_result STALE_OR_INCOMPLETE "$(summary_value packet_freshness_result "$OUT_PACKET_EXPIRED")"
assert_eq packet_expired_status expired "$(summary_value claim_plan_expiry_status "$OUT_PACKET_EXPIRED")"
assert_eq packet_expired_gaps claim_plan_expired "$(summary_value freshness_gaps "$OUT_PACKET_EXPIRED")"

assert_eq missing_rc 3 "$rc_missing"
assert_eq missing_result MISSING_SUMMARY "$(summary_value packet_freshness_result "$OUT_MISSING")"
assert_eq missing_gap summary_missing "$(summary_value freshness_gaps "$OUT_MISSING")"

echo "PASS p-mustang-018-wakeup-packet-current"
