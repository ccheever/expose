#!/bin/bash
# Expose OS - fixture tests for the P-MUSTANG 018 wake-up packet.
# @ref LLP 0134#p-mustang - wake-up packets are no-device handoff artifacts, not phone approval.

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

assert_file_contains() {
    local label="$1"
    local needle="$2"
    local file="$3"

    if ! grep -Fq "$needle" "$file"; then
        echo "FAIL $label: missing '$needle' in $file" >&2
        exit 1
    fi
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-wakeup-packet-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

STATUS_CHECKER="$TMP_ROOT/status-checker.sh"
CANDIDATE_SCAN="$TMP_ROOT/candidate-scan.sh"
OUTPUT_ROOT="$TMP_ROOT/packets"
STDOUT="$TMP_ROOT/stdout.txt"
STDERR="$TMP_ROOT/stderr.txt"
LOCK_ROOT="$TMP_ROOT/no-locks-created"
FIXTURE_D6_AUDIT_LOG="$TMP_ROOT/fixture-d6-audit.txt"
D6_DELIVERABLES=expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
D6_EVIDENCE_PATHS=expose_kernel_evidence,expose_pid1_evidence,no_stock_init_evidence,host_repeatable_boot_evidence,display_text_evidence,keyboard_shell_input_evidence,rootfs_write_readback_evidence,reboot_persistence_evidence,power_cycle_persistence_evidence,image_source_partition_recovery_evidence,non_operator_reproduction_evidence,evidence_control_transition_evidence
D6_CHECKLIST_ITEMS=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
CLAIM_EVIDENCE=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md

cat >"$FIXTURE_D6_AUDIT_LOG" <<'EOF'
GAP   manifest:expose_kernel_active - expected yes, got no
GAP   manifest:expose_kernel_evidence - expected existing path, got
GAP   usb_keyboard_candidate - verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW downstream=no hid=no input=no
GAP   manifest:rootfs_write_readback - expected yes, got no
GAP   manifest:non_operator_reproduction - expected yes, got no
GAP   manifest:image_source_partition_recovery_evidence - expected existing path, got
EOF

cat >"$STATUS_CHECKER" <<'EOF'
#!/bin/bash
set -euo pipefail

status_file=""
fixture_d6_audit_log="${P_MUSTANG_FIXTURE_D6_AUDIT_LOG:-/tmp/fixture-d6-audit.txt}"
while [ "$#" -gt 0 ]; do
    case "$1" in
        --status-file)
            status_file="$2"
            shift 2
            ;;
        --check-device)
            echo "ERROR: fixture status checker must not receive --check-device" >&2
            exit 1
            ;;
        *)
            echo "ERROR: unknown fixture argument: $1" >&2
            exit 2
            ;;
    esac
done

[ -n "$status_file" ] || { echo "ERROR: missing --status-file" >&2; exit 2; }
mkdir -p "$(dirname "$status_file")"
cat >"$status_file" <<STATUS
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_summary_source_ref=fixture-summary-source-ref
mustang_018_summary_source_ref_status=fixture
mustang_018_source_ref=fixture-current-source-ref
mustang_018_source_ref_status=fixture
mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_attended_preflight_gap_count=17
mustang_018_attended_preflight_gaps=operator_unavailable,board_operator_lane_-,board_operator_expires_missing,board_powered-hub-keyboard_lane_-,board_powered-hub-keyboard_expires_missing,board_build-machine-adb-server_lane_-,board_build-machine-adb-server_expires_missing,board_build-machine-fastboot_lane_-,board_build-machine-fastboot_expires_missing,board_build-machine-usb-p-mustang_lane_-,board_build-machine-usb-p-mustang_expires_missing,board_pixel-destructive-write_lane_-,board_pixel-destructive-write_expires_missing,lock_build-machine-adb-server_lane_missing,lock_build-machine-fastboot_lane_missing,lock_build-machine-usb-p-mustang_lane_missing,lock_pixel-destructive-write_lane_missing
mustang_018_required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
mustang_018_required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
mustang_018_attended_execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
mustang_018_claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_freshness_gaps=none
mustang_018_build_machine_wakeup_expected_rootfs_source_ref=fixture-rootfs-source-ref
mustang_018_build_machine_wakeup_expected_rootfs_doc_path=docs/pixel-rootfs-target-decision.md
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=yes
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=yes
mustang_018_preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE
green_module_bind_audit_018_summary=/fixture/p-green-selected-summary.txt
green_module_bind_audit_018_summary_source=latest
green_module_bind_audit_018_latest_summary=/fixture/p-green-latest-summary.txt
green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
green_module_bind_audit_018_latest_gate_gap_count=0
green_module_bind_audit_018_latest_age_seconds=42
green_module_bind_audit_018_latest_stale=no
green_module_bind_audit_018_latest_stale_threshold_seconds=900
green_module_bind_audit_018_latest_review_present=yes
green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=fixture-green-expected-sha
green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=fixture-green-actual-sha
green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=fixture-green-artifacts-expected-sha
green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=fixture-green-artifacts-actual-sha
green_module_bind_audit_018_review_current=no
green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
green_module_bind_audit_018_review_result=REVIEW_REQUIRED
green_module_bind_audit_018_review_verdict=STALE
green_module_bind_audit_018_review_gap_count=1
green_module_bind_audit_018_review_next_result=WAIT_FOR_GREEN_REVIEW
green_module_bind_audit_018_review_next_candidate=p-green-module-bind-audit-018
green_module_bind_audit_018_review_phone_run_authorized=no
green_module_bind_audit_018_review_waiting_supplier_active=no
green_module_bind_audit_018_review_role_switch_waiting_supplier_values=missing
green_module_bind_audit_018_review_role_switch_waiting_supplier_active=missing
green_module_bind_audit_018_review_role_switch_device_links=missing
green_module_bind_audit_018_review_deferred_probe_listed=no
green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing
green_module_bind_audit_018_review_deferred_probe_detail=none
green_module_bind_audit_018_review_deferred_probe_chain_hint=none
green_module_bind_audit_018_review_deferred_probe_chain_hint_status=not_applicable
green_module_bind_audit_018_review_waiting_supplier_paths_detail=none
green_module_bind_audit_018_review_waiting_supplier_active_detail=none
green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=none
green_module_bind_audit_018_review_role_switch_device_link_detail=none
green_module_bind_audit_018_review_device_link_detail=none
green_module_bind_audit_018_review_dp_altmode_detail=missing
green_lane_status=BLOCKED_TARGET_ABSENT
green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
green_supervisor_final_result=missing
green_supervisor_action_result=missing
green_supervisor_progress_stale=missing
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized=no
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_links=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_listed=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_detail=devices-deferred-t28:c410000.usb_phy-role-switch
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=generic_deferred_probe
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=generic
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail=waiting-supplier-t28:/sys/kernel/debug/devices_deferred
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_waiting_supplier_active_detail=devices-deferred-t28:c410000.usb_phy-role-switch
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail=role-t8:WAITING_FOR_SUPPLIER
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_role_switch_device_link_detail=role-tcpc-device-t8:../../../0-04
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_device_link_detail=consumer:c450000.usb3->supplier:c410000.usb_phy
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_dp_altmode_detail=mode1-active-t8:yes; dp-enabled-t8:N
mustang_018_review_packet_role_switch_waiting_supplier_values=yes
mustang_018_review_packet_role_switch_waiting_supplier_active=yes
mustang_018_review_packet_role_switch_device_links=yes
d6_audit_result=FAIL_D6_INCOMPLETE
d6_rootfs_bundle=/fixture/p-mustang-rootfs
d6_rootfs_expected_source_ref=fixture-rootfs-source-ref
d6_rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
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
d6_audit_log=$fixture_d6_audit_log
STATUS
exit 3
EOF
chmod +x "$STATUS_CHECKER"

cat >"$CANDIDATE_SCAN" <<'EOF'
#!/bin/bash
set -euo pipefail
cat <<SCAN
P-MUSTANG replication candidate scan
scan_summary:
scanned=2
ready=0
malformed=0
scan_result=NO_READY_CANDIDATES
SCAN
exit 3
EOF
chmod +x "$CANDIDATE_SCAN"

set +e
P_MUSTANG_WAKEUP_PACKET_STAMP=20990101T000000Z \
P_MUSTANG_FIXTURE_D6_AUDIT_LOG="$FIXTURE_D6_AUDIT_LOG" \
P_MUSTANG_CLAIM_PLAN_SOURCE_REF=fixture-current-source-ref \
D6_DELIVERABLES="$D6_DELIVERABLES" \
D6_EVIDENCE_PATHS="$D6_EVIDENCE_PATHS" \
D6_CHECKLIST_ITEMS="$D6_CHECKLIST_ITEMS" \
    "$REPO_ROOT/scripts/prepare-p-mustang-018-wakeup-packet.sh" \
    --output-root "$OUTPUT_ROOT" \
    --status-checker "$STATUS_CHECKER" \
    --claim-plan "$REPO_ROOT/scripts/print-p-mustang-018-claim-plan.sh" \
    --blocker-summary "$REPO_ROOT/scripts/summarize-p-mustang-018-blocker.sh" \
    --candidate-scan "$CANDIDATE_SCAN" \
    --since 2099-01-01T00:00:00Z \
    --minutes 30 \
    --holder "Codex P-MUSTANG" \
    >"$STDOUT" 2>"$STDERR"
rc=$?
set -e

SUMMARY="$OUTPUT_ROOT/20990101T000000Z/summary.txt"
HANDOFF="$OUTPUT_ROOT/20990101T000000Z/operator-handoff.md"
CLAIM_PLAN="$OUTPUT_ROOT/20990101T000000Z/claim-plan.txt"
BLOCKER="$OUTPUT_ROOT/20990101T000000Z/blocker-summary.txt"
STATUS="$OUTPUT_ROOT/20990101T000000Z/status.txt"
D6_GAPS="$OUTPUT_ROOT/20990101T000000Z/d6-audit-gaps.txt"
D6_GAP_SUMMARY="$OUTPUT_ROOT/20990101T000000Z/d6-audit-gap-summary.txt"
CANDIDATE_SCAN_FILE="$OUTPUT_ROOT/20990101T000000Z/retained-candidate-scan.txt"

assert_eq packet_rc 3 "$rc"
assert_eq packet_result BLOCKED_OPERATOR_OR_CLAIMS "$(summary_value packet_result "$SUMMARY")"
assert_eq phone_auth no "$(summary_value phone_run_authorized "$SUMMARY")"
assert_eq touches_phone no "$(summary_value touches_phone "$SUMMARY")"
assert_eq mutates_board no "$(summary_value mutates_board "$SUMMARY")"
assert_eq mutates_locks no "$(summary_value mutates_locks "$SUMMARY")"
assert_eq status_rc 3 "$(summary_value status_exit_code "$SUMMARY")"
assert_eq lane_status BLOCKED_OPERATOR_UNAVAILABLE_018_READY "$(summary_value lane_status "$SUMMARY")"
assert_eq source_ref fixture-current-source-ref "$(summary_value mustang_018_source_ref "$SUMMARY")"
assert_eq source_ref_status fixture "$(summary_value mustang_018_source_ref_status "$SUMMARY")"
assert_eq summary_source_ref fixture-summary-source-ref "$(summary_value mustang_018_summary_source_ref "$SUMMARY")"
assert_eq preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value mustang_018_attended_preflight_status "$SUMMARY")"
assert_eq wakeup_packet_command "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$(summary_value mustang_018_wakeup_packet_command "$SUMMARY")"
assert_eq build_machine_wakeup_packet_command "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$(summary_value mustang_018_build_machine_wakeup_packet_command "$SUMMARY")"
assert_eq build_machine_wakeup_freshness CURRENT "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$SUMMARY")"
assert_eq build_machine_wakeup_freshness_gaps none "$(summary_value mustang_018_build_machine_wakeup_freshness_gaps "$SUMMARY")"
assert_eq build_machine_wakeup_rootfs_source fixture-rootfs-source-ref "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$SUMMARY")"
assert_eq build_machine_wakeup_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$SUMMARY")"
assert_eq build_machine_wakeup_rootfs_source_match yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$SUMMARY")"
assert_eq build_machine_wakeup_rootfs_doc_match yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$SUMMARY")"
assert_eq green_018_summary /fixture/p-green-selected-summary.txt "$(summary_value green_module_bind_audit_018_summary "$SUMMARY")"
assert_eq green_018_summary_source latest "$(summary_value green_module_bind_audit_018_summary_source "$SUMMARY")"
assert_eq green_018_latest_summary /fixture/p-green-latest-summary.txt "$(summary_value green_module_bind_audit_018_latest_summary "$SUMMARY")"
assert_eq green_018_latest_result MODULE_BIND_AUDIT_018_RUNNING "$(summary_value green_module_bind_audit_018_latest_result "$SUMMARY")"
assert_eq green_018_latest_gate_gaps 0 "$(summary_value green_module_bind_audit_018_latest_gate_gap_count "$SUMMARY")"
assert_eq green_018_latest_age 42 "$(summary_value green_module_bind_audit_018_latest_age_seconds "$SUMMARY")"
assert_eq green_018_latest_stale no "$(summary_value green_module_bind_audit_018_latest_stale "$SUMMARY")"
assert_eq green_018_latest_stale_threshold 900 "$(summary_value green_module_bind_audit_018_latest_stale_threshold_seconds "$SUMMARY")"
assert_eq green_018_latest_review_present yes "$(summary_value green_module_bind_audit_018_latest_review_present "$SUMMARY")"
assert_eq green_018_latest_probe_expected fixture-green-expected-sha "$(summary_value green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$SUMMARY")"
assert_eq green_018_latest_probe_actual fixture-green-actual-sha "$(summary_value green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$SUMMARY")"
assert_eq green_018_latest_artifacts_expected fixture-green-artifacts-expected-sha "$(summary_value green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$SUMMARY")"
assert_eq green_018_latest_artifacts_actual fixture-green-artifacts-actual-sha "$(summary_value green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$SUMMARY")"
assert_eq green_018_review_current no "$(summary_value green_module_bind_audit_018_review_current "$SUMMARY")"
assert_eq green_018_review_freshness STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value green_module_bind_audit_018_review_freshness_result "$SUMMARY")"
assert_eq green_018_review_result REVIEW_REQUIRED "$(summary_value green_module_bind_audit_018_review_result "$SUMMARY")"
assert_eq green_018_review_verdict STALE "$(summary_value green_module_bind_audit_018_review_verdict "$SUMMARY")"
assert_eq green_018_review_gap_count 1 "$(summary_value green_module_bind_audit_018_review_gap_count "$SUMMARY")"
assert_eq green_018_review_next_result WAIT_FOR_GREEN_REVIEW "$(summary_value green_module_bind_audit_018_review_next_result "$SUMMARY")"
assert_eq green_018_review_next_candidate p-green-module-bind-audit-018 "$(summary_value green_module_bind_audit_018_review_next_candidate "$SUMMARY")"
assert_eq green_018_review_phone_authorized no "$(summary_value green_module_bind_audit_018_review_phone_run_authorized "$SUMMARY")"
assert_eq green_018_effective_authority build_machine_wakeup_wrapper "$(summary_value green_module_bind_audit_018_review_effective_authority "$SUMMARY")"
assert_eq green_018_effective_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value green_module_bind_audit_018_review_effective_next_result "$SUMMARY")"
assert_eq green_018_effective_candidate pixel_role_switch_supplier_bind_followup "$(summary_value green_module_bind_audit_018_review_effective_next_candidate "$SUMMARY")"
assert_eq green_018_effective_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value green_module_bind_audit_018_review_effective_discriminator_summary "$SUMMARY")"
assert_eq green_018_effective_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value green_module_bind_audit_018_review_effective_deferred_probe_detail "$SUMMARY")"
assert_eq green_018_effective_chain_hint generic_deferred_probe "$(summary_value green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$SUMMARY")"
assert_eq green_018_effective_chain_hint_status generic "$(summary_value green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$SUMMARY")"
assert_eq operator_blocker yes "$(summary_value operator_blocker "$SUMMARY")"
assert_eq other_lane_holders none "$(summary_value other_lane_claim_holders "$SUMMARY")"
assert_eq blocker_reason blocked_by_operator_unavailable_or_missing "$(summary_value blocker_reason "$SUMMARY")"
assert_eq safe_unattended_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value safe_unattended_action "$SUMMARY")"
assert_eq effective_preflight_authority local_status "$(summary_value attended_preflight_effective_authority "$SUMMARY")"
assert_eq effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value attended_preflight_effective_status "$SUMMARY")"
assert_eq effective_preflight_gap_count 17 "$(summary_value attended_preflight_effective_gap_count "$SUMMARY")"
assert_eq green_lane_status BLOCKED_TARGET_ABSENT "$(summary_value green_lane_status "$SUMMARY")"
assert_eq green_next_operator_action connect_green_to_build_machine_or_enter_bootloader "$(summary_value green_next_operator_action "$SUMMARY")"
assert_eq remote_green_018_latest MODULE_BIND_AUDIT_018_RUNNING "$(summary_value remote_green_module_bind_audit_018_latest_result "$SUMMARY")"
assert_eq remote_green_018_stale yes "$(summary_value remote_green_module_bind_audit_018_latest_stale "$SUMMARY")"
assert_eq remote_green_018_review STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value remote_green_module_bind_audit_018_review_freshness_result "$SUMMARY")"
assert_eq remote_green_018_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value remote_green_module_bind_audit_018_review_next_result "$SUMMARY")"
assert_eq remote_green_018_candidate pixel_role_switch_supplier_bind_followup "$(summary_value remote_green_module_bind_audit_018_review_next_candidate "$SUMMARY")"
assert_eq remote_green_018_phone no "$(summary_value remote_green_module_bind_audit_018_review_phone_run_authorized "$SUMMARY")"
assert_eq remote_green_018_waiting_supplier yes "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_active "$SUMMARY")"
assert_eq remote_green_018_role_switch_values yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$SUMMARY")"
assert_eq remote_green_018_role_switch_active yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$SUMMARY")"
assert_eq remote_green_018_role_switch_device_links yes "$(summary_value remote_green_module_bind_audit_018_review_role_switch_device_links "$SUMMARY")"
assert_eq remote_green_018_deferred_probe yes "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_listed "$SUMMARY")"
assert_eq remote_green_018_discriminator "tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes" "$(summary_value remote_green_module_bind_audit_018_review_discriminator_summary "$SUMMARY")"
assert_eq remote_green_018_deferred_probe_detail devices-deferred-t28:c410000.usb_phy-role-switch "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_detail "$SUMMARY")"
assert_eq remote_green_018_chain_hint generic_deferred_probe "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$SUMMARY")"
assert_eq remote_green_018_chain_hint_status generic "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$SUMMARY")"
assert_eq remote_green_018_waiting_supplier_paths_detail waiting-supplier-t28:/sys/kernel/debug/devices_deferred "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$SUMMARY")"
assert_eq remote_green_018_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_detail "$SUMMARY")"
assert_eq remote_green_018_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_green_module_bind_audit_018_review_dp_altmode_detail "$SUMMARY")"
assert_eq role_switch_values yes "$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_values "$SUMMARY")"
assert_eq role_switch_active yes "$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_active "$SUMMARY")"
assert_eq role_switch_device_links yes "$(summary_value mustang_018_review_packet_role_switch_device_links "$SUMMARY")"
assert_eq effective_role_switch_authority local_review_packet "$(summary_value mustang_018_review_packet_effective_role_switch_authority "$SUMMARY")"
assert_eq effective_role_switch_values yes "$(summary_value mustang_018_review_packet_effective_role_switch_waiting_supplier_values "$SUMMARY")"
assert_eq effective_role_switch_active yes "$(summary_value mustang_018_review_packet_effective_role_switch_waiting_supplier_active "$SUMMARY")"
assert_eq effective_role_switch_device_links yes "$(summary_value mustang_018_review_packet_effective_role_switch_device_links "$SUMMARY")"
assert_eq source_ref_blocker no "$(summary_value source_ref_blocker "$SUMMARY")"
assert_eq d6_audit FAIL_D6_INCOMPLETE "$(summary_value d6_audit_result "$SUMMARY")"
assert_eq d6_rootfs_bundle /fixture/p-mustang-rootfs "$(summary_value d6_rootfs_bundle "$SUMMARY")"
assert_eq d6_rootfs_source fixture-rootfs-source-ref "$(summary_value d6_rootfs_expected_source_ref "$SUMMARY")"
assert_eq d6_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value d6_rootfs_expected_doc_path "$SUMMARY")"
assert_eq d6_source_ref fixture-current-source-ref "$(summary_value d6_audit_source_ref "$SUMMARY")"
assert_eq d6_source_ref_status fixture "$(summary_value d6_audit_source_ref_status "$SUMMARY")"
assert_eq d6_passes 6 "$(summary_value d6_audit_pass_count "$SUMMARY")"
assert_eq d6_gaps 25 "$(summary_value d6_audit_gap_count "$SUMMARY")"
assert_eq d6_gap_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value d6_audit_gap_keys "$SUMMARY")"
assert_eq d6_audit_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_minimum_next_step "$SUMMARY")"
assert_eq d6_objective porcelain_single_device_d6 "$(summary_value d6_objective "$SUMMARY")"
assert_eq d6_deliverables "$D6_DELIVERABLES" "$(summary_value d6_required_deliverables "$SUMMARY")"
assert_eq d6_evidence_paths "$D6_EVIDENCE_PATHS" "$(summary_value d6_required_evidence_paths "$SUMMARY")"
assert_eq d6_missing manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value d6_completion_missing_requirements "$SUMMARY")"
assert_eq d6_completion_status FAIL "$(summary_value d6_completion_audit_status "$SUMMARY")"
assert_eq d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value d6_prompt_to_artifact_checklist_items "$SUMMARY")"
assert_eq d6_checklist_lane PASS "$(summary_value d6_checklist_lane_identity_status "$SUMMARY")"
assert_eq d6_checklist_keyboard GAP "$(summary_value d6_checklist_keyboard_shell_input_status "$SUMMARY")"
assert_eq d6_checklist_rootfs_bundle PASS "$(summary_value d6_checklist_rootfs_bundle_review_status "$SUMMARY")"
assert_eq d6_checklist_reproduction GAP "$(summary_value d6_checklist_non_operator_reproduction_status "$SUMMARY")"
assert_eq d6_log "$FIXTURE_D6_AUDIT_LOG" "$(summary_value d6_audit_log "$SUMMARY")"
assert_eq d6_gap_file "$D6_GAPS" "$(summary_value d6_audit_gap_file "$SUMMARY")"
assert_eq d6_gap_summary_file "$D6_GAP_SUMMARY" "$(summary_value d6_audit_gap_summary_file "$SUMMARY")"
assert_eq d6_gap_summary BLOCKED_D6_INCOMPLETE "$(summary_value d6_gap_summary_result "$SUMMARY")"
assert_eq d6_gap_line_count 6 "$(summary_value d6_gap_line_count "$SUMMARY")"
assert_eq d6_gap_builtin yes "$(summary_value d6_gap_bucket_builtin_shell_display "$SUMMARY")"
assert_eq d6_gap_usb yes "$(summary_value d6_gap_bucket_usb_keyboard_input "$SUMMARY")"
assert_eq d6_gap_rootfs yes "$(summary_value d6_gap_bucket_rootfs_persistence "$SUMMARY")"
assert_eq d6_gap_recovery yes "$(summary_value d6_gap_bucket_recovery_reproduction "$SUMMARY")"
assert_eq d6_gap_unknown none "$(summary_value d6_gap_unknown_keys "$SUMMARY")"
assert_eq d6_gap_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_gap_minimum_next_step "$SUMMARY")"
assert_eq claim_source fixture-current-source-ref "$(summary_value claim_plan_source_ref "$SUMMARY")"
assert_eq claim_evidence "$CLAIM_EVIDENCE" "$(summary_value claim_plan_evidence "$SUMMARY")"
assert_eq claim_evidence_status present "$(summary_value claim_plan_evidence_status "$SUMMARY")"
assert_eq claim_since 2099-01-01T00:00:00Z "$(summary_value claim_plan_since_utc "$SUMMARY")"
assert_eq claim_expires 2099-01-01T00:30:00Z "$(summary_value claim_plan_expires_utc "$SUMMARY")"
assert_eq claim_now 2099-01-01T00:00:00Z "$(summary_value claim_plan_now_utc "$SUMMARY")"
assert_eq claim_expiry active "$(summary_value claim_plan_expiry_status "$SUMMARY")"
assert_eq claim_policy rerun_print_claim_plan_after_operator_returns "$(summary_value claim_plan_apply_policy "$SUMMARY")"
assert_eq candidate_scan_rc 3 "$(summary_value candidate_scan_exit_code "$SUMMARY")"
assert_eq candidate_scan_result NO_READY_CANDIDATES "$(summary_value candidate_scan_result "$SUMMARY")"
assert_eq candidate_scan_scanned 2 "$(summary_value candidate_scan_scanned "$SUMMARY")"
assert_eq candidate_scan_ready 0 "$(summary_value candidate_scan_ready "$SUMMARY")"
assert_eq candidate_scan_malformed 0 "$(summary_value candidate_scan_malformed "$SUMMARY")"
assert_eq candidate_scan_file "$CANDIDATE_SCAN_FILE" "$(summary_value candidate_scan_file "$SUMMARY")"

[ -f "$HANDOFF" ] || { echo "FAIL handoff missing" >&2; exit 1; }
[ -f "$CLAIM_PLAN" ] || { echo "FAIL claim plan missing" >&2; exit 1; }
[ -f "$BLOCKER" ] || { echo "FAIL blocker summary missing" >&2; exit 1; }
[ -f "$STATUS" ] || { echo "FAIL status missing" >&2; exit 1; }
[ -f "$D6_GAPS" ] || { echo "FAIL D6 gap file missing" >&2; exit 1; }
[ -f "$D6_GAP_SUMMARY" ] || { echo "FAIL D6 gap summary missing" >&2; exit 1; }
[ -f "$CANDIDATE_SCAN_FILE" ] || { echo "FAIL candidate scan missing" >&2; exit 1; }
[ "$(readlink "$OUTPUT_ROOT/latest")" = 20990101T000000Z ] || { echo "FAIL latest symlink" >&2; exit 1; }

assert_file_contains handoff_result "Result: \`BLOCKED_OPERATOR_OR_CLAIMS\`" "$HANDOFF"
assert_file_contains handoff_wakeup "Wake-up packet command: \`./scripts/prepare-p-mustang-018-wakeup-packet.sh\`" "$HANDOFF"
assert_file_contains handoff_build_machine_wakeup "Build-machine wake-up packet command: \`./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote\`" "$HANDOFF"
assert_file_contains handoff_build_machine_wakeup_freshness "Build-machine wake-up freshness: \`CURRENT\`; gaps \`none\`; rootfs source \`fixture-rootfs-source-ref\`, doc \`docs/pixel-rootfs-target-decision.md\`; rootfs source match \`yes\`, doc match \`yes\`" "$HANDOFF"
assert_file_contains handoff_green_latest "Green 018 latest: \`MODULE_BIND_AUDIT_018_RUNNING\`; age \`42\` seconds, stale \`no\` at threshold \`900\`" "$HANDOFF"
assert_file_contains handoff_green_review "Green 018 review freshness: \`STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY\`; next result \`WAIT_FOR_GREEN_REVIEW\`, next candidate \`p-green-module-bind-audit-018\`, phone authorized \`no\`; discriminator \`tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing\`; role-switch supplier values \`missing\`, active \`missing\`, device links \`missing\`" "$HANDOFF"
assert_file_contains handoff_effective_green "Effective Green 018 review: \`STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY\`; next result \`READY_SUPPLIER_DEFER_FOLLOWUP\`, next candidate \`pixel_role_switch_supplier_bind_followup\`, phone authorized \`no\`, discriminator \`tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes\`, via \`build_machine_wakeup_wrapper\`" "$HANDOFF"
assert_file_contains handoff_role_switch "P-MUSTANG 018 role-switch review: supplier values \`yes\`, active \`yes\`, device links \`yes\` via \`local_review_packet\`" "$HANDOFF"
assert_file_contains handoff_remote_green "Remote Green 018: latest \`MODULE_BIND_AUDIT_018_RUNNING\`, stale \`yes\`, review \`STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY\`, next result \`READY_SUPPLIER_DEFER_FOLLOWUP\`, next candidate \`pixel_role_switch_supplier_bind_followup\`, phone authorized \`no\`, discriminator \`tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes\`, role-switch supplier values \`yes\`, active \`yes\`, device links \`yes\`" "$HANDOFF"
assert_file_contains handoff_blocker_reason "Blocker reason: \`blocked_by_operator_unavailable_or_missing\`" "$HANDOFF"
assert_file_contains handoff_safe_action "Safe unattended action: \`keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet\`" "$HANDOFF"
assert_file_contains handoff_effective_preflight "Effective attended preflight: \`BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING\` / authority \`local_status\` / gaps \`17\`" "$HANDOFF"
assert_file_contains handoff_d6_audit "D6 audit: \`FAIL_D6_INCOMPLETE\` / source \`fixture-current-source-ref\` (\`fixture\`) / passes \`6\` / gaps \`25\`" "$HANDOFF"
assert_file_contains handoff_d6_rootfs "D6 rootfs bundle: \`/fixture/p-mustang-rootfs\`; expected source \`fixture-rootfs-source-ref\`, doc \`docs/pixel-rootfs-target-decision.md\`" "$HANDOFF"
assert_file_contains handoff_d6_keys "D6 gap keys: \`manifest:keyboard_shell_input,rootfs_write_readback\`" "$HANDOFF"
assert_file_contains handoff_d6_audit_next "D6 auditor next step: \`attended_018_module_bind_audit_before_rootfs_persistence\`" "$HANDOFF"
assert_file_contains handoff_d6_completion "D6 completion status: \`FAIL\`" "$HANDOFF"
assert_file_contains handoff_d6_missing "D6 missing requirements: \`manifest:keyboard_shell_input,rootfs_write_readback\`" "$HANDOFF"
assert_file_contains handoff_d6_checklist "D6 checklist statuses: lane identity \`PASS\`, rootfs bundle \`PASS\`, boot identity \`GAP/GAP/GAP/GAP\`, display \`GAP\`, keyboard \`GAP\`, rootfs readback \`GAP\`, reboot \`GAP\`, power cycle \`GAP\`, recovery doc \`GAP\`, reproduction \`GAP\`, evidence control \`GAP\`" "$HANDOFF"
assert_file_contains handoff_d6_summary "D6 gap summary: \`BLOCKED_D6_INCOMPLETE\`" "$HANDOFF"
assert_file_contains handoff_d6_next "D6 next minimum step: \`attended_018_module_bind_audit_before_rootfs_persistence\`" "$HANDOFF"
assert_file_contains handoff_candidate_scan "Retained Pixel candidate scan: \`NO_READY_CANDIDATES\`" "$HANDOFF"
assert_file_contains handoff_claim_evidence "Claim evidence: \`$CLAIM_EVIDENCE\` (\`present\`)" "$HANDOFF"
assert_file_contains handoff_claim_policy "Claim plan window: \`2099-01-01T00:00:00Z\` to \`2099-01-01T00:30:00Z\`; now \`2099-01-01T00:00:00Z\`; expiry \`active\`; policy \`rerun_print_claim_plan_after_operator_returns\`" "$HANDOFF"
assert_file_contains handoff_green_lane "Green lane status: \`BLOCKED_TARGET_ABSENT\`" "$HANDOFF"
assert_file_contains handoff_green_operator "Green next operator action: \`connect_green_to_build_machine_or_enter_bootloader\`" "$HANDOFF"
assert_file_contains d6_gap_line "GAP   usb_keyboard_candidate" "$D6_GAPS"
assert_file_contains d6_gap_summary_bucket "d6_gap_bucket_usb_keyboard_input=yes" "$D6_GAP_SUMMARY"
assert_file_contains handoff_execute "./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute" "$HANDOFF"
assert_file_contains claim_source "source_ref=fixture-current-source-ref" "$CLAIM_PLAN"
assert_file_contains claim_evidence "evidence=$CLAIM_EVIDENCE" "$CLAIM_PLAN"
assert_file_contains claim_evidence_status "evidence_status=present" "$CLAIM_PLAN"
assert_file_contains claim_board "required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write" "$CLAIM_PLAN"
assert_file_contains blocker_operator "operator_blocker=yes" "$BLOCKER"
assert_file_contains stdout_summary "summary_file=$SUMMARY" "$STDOUT"

[ ! -e "$LOCK_ROOT" ] || { echo "FAIL wake-up packet created lock root" >&2; exit 1; }

echo "PASS p-mustang-018-wakeup-packet"
