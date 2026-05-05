#!/bin/bash
# Expose OS - fixture test for P-MUSTANG watcher source-ref status-change env.
# @ref LLP 0134#p-mustang - Porcelain unattended watchers may alert, but must not run phone commands.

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

    if ! grep -Fqx "$needle" "$file"; then
        echo "FAIL $label: missing '$needle' in $file" >&2
        exit 1
    fi
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-watcher-source-ref-env-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

STATUS_CHECKER="$TMP_ROOT/status-checker.sh"
ENV_CAPTURE="$TMP_ROOT/capture-env.sh"
ENV_OUTPUT="$TMP_ROOT/status-change-env.txt"
STATUS_ROOT="$TMP_ROOT/watch"
STDOUT="$TMP_ROOT/stdout.txt"
STDERR="$TMP_ROOT/stderr.txt"
D6_CHECKLIST_ITEMS=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition

cat >"$STATUS_CHECKER" <<'EOF'
#!/bin/bash
set -euo pipefail

status_file=""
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
cat >"$status_file" <<'STATUS'
lane_status=BLOCKED_OPERATOR_UNAVAILABLE_018_READY
next_p_mustang_action=wait_for_operator_then_claim_and_run_p_mustang_018
mustang_018_result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE
mustang_018_gate_gap_count=0
mustang_018_summary_source_ref=fixture-summary-source-ref
mustang_018_summary_source_ref_status=fixture
mustang_018_source_ref=fixture-current-source-ref
mustang_018_source_ref_status=fixture
mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS
mustang_018_attended_preflight_gap_count=1
mustang_018_attended_preflight_gaps=lock_pixel-destructive-write_source_ref_mismatch
mustang_018_lock_pixel-destructive-write_expires=2099-01-01T01:45:00Z
mustang_018_required_board_resources=operator,powered-hub-keyboard,build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
mustang_018_required_lock_resources=build-machine-adb-server,build-machine-fastboot,build-machine-usb-p-mustang,pixel-destructive-write
mustang_018_attended_execute_command=./scripts/run-p-mustang-module-bind-audit-018-attended-local.sh --execute
mustang_018_claim_plan_command=./scripts/print-p-mustang-018-claim-plan.sh
mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh
mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote
mustang_018_build_machine_wakeup_authoritative_summary=/tmp/fixture-authoritative-summary.txt
mustang_018_build_machine_wakeup_summary=/tmp/fixture-wakeup-summary.txt
mustang_018_build_machine_wakeup_summary_source=authoritative_packet_fallback
mustang_018_build_machine_wakeup_summary_kind=authoritative_packet
mustang_018_build_machine_wakeup_freshness_result=CURRENT
mustang_018_build_machine_wakeup_freshness_gap_count=0
mustang_018_build_machine_wakeup_freshness_gaps=none
mustang_018_build_machine_wakeup_expected_rootfs_source_ref=fixture-rootfs-source-ref
mustang_018_build_machine_wakeup_expected_rootfs_doc_path=docs/pixel-rootfs-target-decision.md
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches=yes
mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches=yes
mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=lane_identity,expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_bundle_review,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
mustang_018_build_machine_wakeup_remote_d6_checklist_lane_identity_status=PASS
mustang_018_build_machine_wakeup_remote_d6_checklist_expose_kernel_active_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_expose_pid1_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_no_stock_init_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_host_repeatable_boot_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_built_in_display_text_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_keyboard_shell_input_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_bundle_review_status=PASS
mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_write_readback_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_reboot_persistence_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_power_cycle_persistence_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_image_source_partition_recovery_doc_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_non_operator_reproduction_status=GAP
mustang_018_build_machine_wakeup_remote_d6_checklist_evidence_control_transition_status=GAP
mustang_018_build_machine_wakeup_local_d6_audit_log=/tmp/local-wrapper-d6-audit.txt
mustang_018_build_machine_wakeup_local_d6_audit_gap_file=/tmp/local-wrapper-d6-audit-gaps.txt
mustang_018_build_machine_wakeup_local_d6_audit_gap_summary_file=/tmp/local-wrapper-d6-audit-gap-summary.txt
mustang_018_build_machine_wakeup_local_candidate_scan_file=/tmp/local-retained-candidate-scan.txt
mustang_018_build_machine_wakeup_remote_claim_plan_evidence=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md
mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status=present
mustang_018_build_machine_wakeup_remote_claim_plan_since_utc=2099-01-01T01:00:00Z
mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc=2099-01-01T01:45:00Z
mustang_018_build_machine_wakeup_claim_plan_now_utc=2099-01-01T01:05:00Z
mustang_018_build_machine_wakeup_claim_plan_expiry_status=active
mustang_018_build_machine_wakeup_claim_plan_apply_policy=rerun_print_claim_plan_after_operator_returns
mustang_018_build_machine_wakeup_remote_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING
mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count=17
mustang_018_build_machine_wakeup_remote_attended_preflight_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN
mustang_018_build_machine_wakeup_remote_candidate_scan_result=NO_READY_CANDIDATES
mustang_018_build_machine_wakeup_remote_candidate_scan_scanned=2
mustang_018_build_machine_wakeup_remote_candidate_scan_ready=0
mustang_018_build_machine_wakeup_remote_candidate_scan_malformed=0
mustang_018_build_machine_wakeup_remote_candidate_scan_file=/home/build/retained-candidate-scan.txt
mustang_018_build_machine_wakeup_remote_other_lane_claim_holders=P-GREEN
mustang_018_build_machine_wakeup_remote_board_claim_blocker_expiries=none
mustang_018_build_machine_wakeup_remote_lock_blocker_expiries=build-machine-adb-server:2099-01-01T01:15:00Z,pixel-destructive-write:2099-01-01T01:45:00Z
mustang_018_build_machine_wakeup_remote_board_claim_blocker_expired_resources=none
mustang_018_build_machine_wakeup_remote_board_claim_blocker_missing_expiry_resources=operator,powered-hub-keyboard
mustang_018_build_machine_wakeup_remote_lock_blocker_expired_resources=none
mustang_018_build_machine_wakeup_remote_lock_blocker_missing_expiry_resources=build-machine-usb-p-mustang
mustang_018_build_machine_wakeup_remote_blocking_claims_release_after_utc=2099-01-01T01:45:00Z
mustang_018_build_machine_wakeup_remote_green_lane_status=BLOCKED_TARGET_ABSENT
mustang_018_build_machine_wakeup_remote_green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds=3121
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=yes
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_current=no
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup
mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized=no
green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper
green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP
green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup
green_module_bind_audit_018_review_effective_phone_run_authorized=no
green_module_bind_audit_018_review_effective_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes
mustang_018_preflight_ready_check=mustang_018_attended_preflight_status=READY_FOR_018_ATTENDED_EXECUTE
mustang_018_review_packet_tcpm_debug_mux_host=yes
mustang_018_review_packet_tcpm_debug_pd_traffic=yes
mustang_018_review_packet_tcpm_debug_usb_comm_false=yes
mustang_018_review_packet_tcpm_debug_usb_comm_true=no
mustang_018_review_packet_tcpc_regmap_present=yes
mustang_018_review_packet_tcpc_regmap_range_0_95=yes
mustang_018_review_packet_role_switch_waiting_supplier_values=yes
mustang_018_review_packet_role_switch_waiting_supplier_active=yes
mustang_018_review_packet_role_switch_device_links=yes
green_max77759_result=BLOCKED_GATES_INCOMPLETE
green_max77759_gate_gap_count=4
green_max77759_review_result=FAIL_MATCHES_BASELINE_SPLIT
green_max77759_review_pass_count=34
green_max77759_review_gap_count=0
green_max77759_review_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW
green_max77759_review_candidate_downstream=no
green_max77759_review_candidate_hid=no
green_max77759_review_candidate_input=no
green_max77759_review_candidate_usb_comm_true=no
green_max77759_review_passed=no
green_d6_audit_result=FAIL_D6_INCOMPLETE
green_d6_audit_pass_count=6
green_d6_audit_gap_count=25
d6_rootfs_bundle=/fixture/p-mustang-rootfs
d6_rootfs_expected_source_ref=fixture-rootfs-source-ref
d6_rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md
d6_audit_result=FAIL_D6_INCOMPLETE
d6_audit_source_ref=fixture-d6-source-ref
d6_audit_source_ref_status=fixture
d6_audit_pass_count=17
d6_audit_gap_count=25
d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback
d6_audit_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
d6_audit_log=/tmp/fixture-d6-audit.txt
d6_audit_effective_authority=build_machine_wakeup_wrapper
d6_audit_effective_result=FAIL_D6_INCOMPLETE
d6_audit_effective_source_ref=fixture-d6-effective-source-ref
d6_audit_effective_source_ref_status=fixture-effective
d6_audit_effective_pass_count=21
d6_audit_effective_gap_count=25
d6_audit_effective_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback
d6_audit_effective_log=/tmp/wrapper-d6-audit.txt
d6_audit_effective_minimum_next_step=attended_018_module_bind_audit_before_rootfs_persistence
STATUS
exit 3
EOF
chmod +x "$STATUS_CHECKER"

cat >"$ENV_CAPTURE" <<EOF
#!/bin/bash
set -euo pipefail
env | sort >'$ENV_OUTPUT'
EOF
chmod +x "$ENV_CAPTURE"

set +e
P_MUSTANG_STATUS_CHECKER="$STATUS_CHECKER" \
    "$REPO_ROOT/scripts/watch-p-mustang-lane-status.sh" \
    --status-root "$STATUS_ROOT" \
    --interval-seconds 1 \
    --max-iterations 1 \
    --baseline-status FORCE_STATUS_CHANGE \
    --status-change-command "$ENV_CAPTURE" \
    >"$STDOUT" 2>"$STDERR"
rc=$?
set -e

assert_eq watcher_rc 0 "$rc"
assert_eq final_result STATUS_CHANGED "$(summary_value final_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_source_ref fixture-current-source-ref "$(summary_value final_mustang_018_source_ref "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_packet "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$(summary_value final_mustang_018_wakeup_packet_command "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_build_machine_wakeup_packet "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$(summary_value final_mustang_018_build_machine_wakeup_packet_command "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_summary_source authoritative_packet_fallback "$(summary_value final_mustang_018_build_machine_wakeup_summary_source "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_summary_kind authoritative_packet "$(summary_value final_mustang_018_build_machine_wakeup_summary_kind "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_freshness CURRENT "$(summary_value final_mustang_018_build_machine_wakeup_freshness_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_rootfs_source fixture-rootfs-source-ref "$(summary_value final_mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value final_mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_rootfs_source_match yes "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_rootfs_doc_match yes "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_d6_checklist_lane_identity PASS "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_checklist_lane_identity_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_d6_checklist_rootfs_bundle PASS "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_bundle_review_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_wakeup_d6_checklist_keyboard GAP "$(summary_value final_mustang_018_build_machine_wakeup_remote_d6_checklist_keyboard_shell_input_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_local_d6_log /tmp/local-wrapper-d6-audit.txt "$(summary_value final_mustang_018_build_machine_wakeup_local_d6_audit_log "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_local_candidate_scan /tmp/local-retained-candidate-scan.txt "$(summary_value final_mustang_018_build_machine_wakeup_local_candidate_scan_file "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_claim_plan_evidence docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md "$(summary_value final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_claim_plan_evidence_status present "$(summary_value final_mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_claim_plan_since 2099-01-01T01:00:00Z "$(summary_value final_mustang_018_build_machine_wakeup_remote_claim_plan_since_utc "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_claim_plan_expires 2099-01-01T01:45:00Z "$(summary_value final_mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_claim_plan_now 2099-01-01T01:05:00Z "$(summary_value final_mustang_018_build_machine_wakeup_claim_plan_now_utc "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_claim_plan_expiry active "$(summary_value final_mustang_018_build_machine_wakeup_claim_plan_expiry_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_claim_plan_policy rerun_print_claim_plan_after_operator_returns "$(summary_value final_mustang_018_build_machine_wakeup_claim_plan_apply_policy "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value final_mustang_018_build_machine_wakeup_remote_attended_preflight_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_preflight_gap_count 17 "$(summary_value final_mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_preflight_gaps operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN "$(summary_value final_mustang_018_build_machine_wakeup_remote_attended_preflight_gaps "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_candidate_scan_result NO_READY_CANDIDATES "$(summary_value final_mustang_018_build_machine_wakeup_remote_candidate_scan_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_candidate_scan_scanned 2 "$(summary_value final_mustang_018_build_machine_wakeup_remote_candidate_scan_scanned "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_candidate_scan_ready 0 "$(summary_value final_mustang_018_build_machine_wakeup_remote_candidate_scan_ready "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_candidate_scan_malformed 0 "$(summary_value final_mustang_018_build_machine_wakeup_remote_candidate_scan_malformed "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_candidate_scan_file /home/build/retained-candidate-scan.txt "$(summary_value final_mustang_018_build_machine_wakeup_remote_candidate_scan_file "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_other_lane P-GREEN "$(summary_value final_mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_green_lane BLOCKED_TARGET_ABSENT "$(summary_value final_mustang_018_build_machine_wakeup_remote_green_lane_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_green_latest MODULE_BIND_AUDIT_018_RUNNING "$(summary_value final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_green_stale yes "$(summary_value final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_remote_green_review STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value final_mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_green_effective_authority build_machine_wakeup_wrapper "$(summary_value final_green_module_bind_audit_018_review_effective_authority "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_green_effective_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value final_green_module_bind_audit_018_review_effective_next_result "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_green_effective_candidate pixel_role_switch_supplier_bind_followup "$(summary_value final_green_module_bind_audit_018_review_effective_next_candidate "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_source_ref_blocker no "$(summary_value final_source_ref_blocker "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_source_ref_blockers none "$(summary_value final_source_ref_blockers "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_blocker_reason blocked_by_other_lane_claims_or_locks "$(summary_value final_blocker_reason "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_safe_unattended_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value final_safe_unattended_action "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_board_expiries none "$(summary_value final_board_claim_blocker_expiries "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_lock_expiries "build-machine-adb-server:2099-01-01T01:15:00Z,pixel-destructive-write:2099-01-01T01:45:00Z" "$(summary_value final_lock_blocker_expiries "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_board_expired none "$(summary_value final_board_claim_blocker_expired_resources "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_board_missing_expiry operator,powered-hub-keyboard "$(summary_value final_board_claim_blocker_missing_expiry_resources "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_lock_expired none "$(summary_value final_lock_blocker_expired_resources "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_lock_missing_expiry build-machine-usb-p-mustang "$(summary_value final_lock_blocker_missing_expiry_resources "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_release_after 2099-01-01T01:45:00Z "$(summary_value final_blocking_claims_release_after_utc "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_effective_preflight_authority build_machine_wakeup_wrapper "$(summary_value final_attended_preflight_effective_authority "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value final_attended_preflight_effective_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_effective_preflight_gap_count 17 "$(summary_value final_attended_preflight_effective_gap_count "$STATUS_ROOT/latest/summary.txt")"
assert_eq progress_source_ref fixture-current-source-ref "$(summary_value mustang_018_source_ref "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_packet "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$(summary_value mustang_018_wakeup_packet_command "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_build_machine_wakeup_packet "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$(summary_value mustang_018_build_machine_wakeup_packet_command "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_summary_source authoritative_packet_fallback "$(summary_value mustang_018_build_machine_wakeup_summary_source "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_summary_kind authoritative_packet "$(summary_value mustang_018_build_machine_wakeup_summary_kind "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_freshness CURRENT "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_rootfs_source fixture-rootfs-source-ref "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_rootfs_source_match yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_rootfs_doc_match yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_d6_checklist_lane_identity PASS "$(summary_value mustang_018_build_machine_wakeup_remote_d6_checklist_lane_identity_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_d6_checklist_rootfs_bundle PASS "$(summary_value mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_bundle_review_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_wakeup_d6_checklist_keyboard GAP "$(summary_value mustang_018_build_machine_wakeup_remote_d6_checklist_keyboard_shell_input_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_local_d6_log /tmp/local-wrapper-d6-audit.txt "$(summary_value mustang_018_build_machine_wakeup_local_d6_audit_log "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_local_candidate_scan /tmp/local-retained-candidate-scan.txt "$(summary_value mustang_018_build_machine_wakeup_local_candidate_scan_file "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_claim_plan_evidence docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md "$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_claim_plan_evidence_status present "$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_claim_plan_since 2099-01-01T01:00:00Z "$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_since_utc "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_claim_plan_expires 2099-01-01T01:45:00Z "$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_claim_plan_now 2099-01-01T01:05:00Z "$(summary_value mustang_018_build_machine_wakeup_claim_plan_now_utc "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_claim_plan_expiry active "$(summary_value mustang_018_build_machine_wakeup_claim_plan_expiry_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_claim_plan_policy rerun_print_claim_plan_after_operator_returns "$(summary_value mustang_018_build_machine_wakeup_claim_plan_apply_policy "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_preflight_gap_count 17 "$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_preflight_gaps operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN "$(summary_value mustang_018_build_machine_wakeup_remote_attended_preflight_gaps "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_candidate_scan_result NO_READY_CANDIDATES "$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_result "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_candidate_scan_scanned 2 "$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_scanned "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_candidate_scan_ready 0 "$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_ready "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_candidate_scan_malformed 0 "$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_malformed "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_candidate_scan_file /home/build/retained-candidate-scan.txt "$(summary_value mustang_018_build_machine_wakeup_remote_candidate_scan_file "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_other_lane P-GREEN "$(summary_value mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_green_lane BLOCKED_TARGET_ABSENT "$(summary_value mustang_018_build_machine_wakeup_remote_green_lane_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_green_age 3121 "$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_age_seconds "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_green_stale yes "$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_remote_green_next pixel_role_switch_supplier_bind_followup "$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_effective_authority build_machine_wakeup_wrapper "$(summary_value green_module_bind_audit_018_review_effective_authority "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_effective_next READY_SUPPLIER_DEFER_FOLLOWUP "$(summary_value green_module_bind_audit_018_review_effective_next_result "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_effective_candidate pixel_role_switch_supplier_bind_followup "$(summary_value green_module_bind_audit_018_review_effective_next_candidate "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_tcpm_mux yes "$(summary_value mustang_018_review_packet_tcpm_debug_mux_host "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_tcpm_pd yes "$(summary_value mustang_018_review_packet_tcpm_debug_pd_traffic "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_usb_comm_false yes "$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_false "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_usb_comm_true no "$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_true "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_tcpc_regmap yes "$(summary_value mustang_018_review_packet_tcpc_regmap_present "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_tcpc_regmap_range yes "$(summary_value mustang_018_review_packet_tcpc_regmap_range_0_95 "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_role_switch_values yes "$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_values "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_role_switch_active yes "$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_active "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_review_packet_role_switch_device_links yes "$(summary_value mustang_018_review_packet_role_switch_device_links "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_max_result BLOCKED_GATES_INCOMPLETE "$(summary_value green_max77759_result "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_max_review_result FAIL_MATCHES_BASELINE_SPLIT "$(summary_value green_max77759_review_result "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_max_review_candidate SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW "$(summary_value green_max77759_review_candidate_verdict "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_green_d6_pass_count 6 "$(summary_value green_d6_audit_pass_count "$STATUS_ROOT/latest/progress.txt")"
assert_eq final_green_max_review_candidate SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW "$(summary_value final_green_max77759_review_candidate_verdict "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_green_d6_pass_count 6 "$(summary_value final_green_d6_audit_pass_count "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_tcpm_mux yes "$(summary_value final_mustang_018_review_packet_tcpm_debug_mux_host "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_tcpm_pd yes "$(summary_value final_mustang_018_review_packet_tcpm_debug_pd_traffic "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_usb_comm_false yes "$(summary_value final_mustang_018_review_packet_tcpm_debug_usb_comm_false "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_usb_comm_true no "$(summary_value final_mustang_018_review_packet_tcpm_debug_usb_comm_true "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_tcpc_regmap yes "$(summary_value final_mustang_018_review_packet_tcpc_regmap_present "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_tcpc_regmap_range yes "$(summary_value final_mustang_018_review_packet_tcpc_regmap_range_0_95 "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_role_switch_values yes "$(summary_value final_mustang_018_review_packet_role_switch_waiting_supplier_values "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_role_switch_active yes "$(summary_value final_mustang_018_review_packet_role_switch_waiting_supplier_active "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_review_packet_role_switch_device_links yes "$(summary_value final_mustang_018_review_packet_role_switch_device_links "$STATUS_ROOT/latest/summary.txt")"
assert_eq progress_d6_rootfs_bundle /fixture/p-mustang-rootfs "$(summary_value d6_rootfs_bundle "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_rootfs_source fixture-rootfs-source-ref "$(summary_value d6_rootfs_expected_source_ref "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value d6_rootfs_expected_doc_path "$STATUS_ROOT/latest/progress.txt")"
assert_eq final_d6_rootfs_bundle /fixture/p-mustang-rootfs "$(summary_value final_d6_rootfs_bundle "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_rootfs_source fixture-rootfs-source-ref "$(summary_value final_d6_rootfs_expected_source_ref "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value final_d6_rootfs_expected_doc_path "$STATUS_ROOT/latest/summary.txt")"
assert_eq progress_d6_source_ref fixture-d6-source-ref "$(summary_value d6_audit_source_ref "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_source_ref_status fixture "$(summary_value d6_audit_source_ref_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_pass_count 17 "$(summary_value d6_audit_pass_count "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_gap_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value d6_audit_gap_keys "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_minimum_next_step "$STATUS_ROOT/latest/progress.txt")"
assert_eq final_d6_source_ref fixture-d6-source-ref "$(summary_value final_d6_audit_source_ref "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_source_ref_status fixture "$(summary_value final_d6_audit_source_ref_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_pass_count 17 "$(summary_value final_d6_audit_pass_count "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_gap_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value final_d6_audit_gap_keys "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value final_d6_audit_minimum_next_step "$STATUS_ROOT/latest/summary.txt")"
assert_eq progress_d6_effective_authority build_machine_wakeup_wrapper "$(summary_value d6_audit_effective_authority "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_effective_source_ref fixture-d6-effective-source-ref "$(summary_value d6_audit_effective_source_ref "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_effective_source_ref_status fixture-effective "$(summary_value d6_audit_effective_source_ref_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_d6_effective_pass_count 21 "$(summary_value d6_audit_effective_pass_count "$STATUS_ROOT/latest/progress.txt")"
assert_eq final_d6_effective_source_ref fixture-d6-effective-source-ref "$(summary_value final_d6_audit_effective_source_ref "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_effective_source_ref_status fixture-effective "$(summary_value final_d6_audit_effective_source_ref_status "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_effective_pass_count 21 "$(summary_value final_d6_audit_effective_pass_count "$STATUS_ROOT/latest/summary.txt")"
assert_eq final_d6_effective_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value final_d6_audit_effective_minimum_next_step "$STATUS_ROOT/latest/summary.txt")"
assert_eq progress_source_ref_blocker no "$(summary_value source_ref_blocker "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_blocker_reason blocked_by_other_lane_claims_or_locks "$(summary_value blocker_reason "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_safe_unattended_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value safe_unattended_action "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_board_expiries none "$(summary_value board_claim_blocker_expiries "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_lock_expiries "build-machine-adb-server:2099-01-01T01:15:00Z,pixel-destructive-write:2099-01-01T01:45:00Z" "$(summary_value lock_blocker_expiries "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_board_expired none "$(summary_value board_claim_blocker_expired_resources "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_board_missing_expiry operator,powered-hub-keyboard "$(summary_value board_claim_blocker_missing_expiry_resources "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_lock_expired none "$(summary_value lock_blocker_expired_resources "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_lock_missing_expiry build-machine-usb-p-mustang "$(summary_value lock_blocker_missing_expiry_resources "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_release_after 2099-01-01T01:45:00Z "$(summary_value blocking_claims_release_after_utc "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_effective_preflight_authority build_machine_wakeup_wrapper "$(summary_value attended_preflight_effective_authority "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value attended_preflight_effective_status "$STATUS_ROOT/latest/progress.txt")"
assert_eq progress_effective_preflight_gap_count 17 "$(summary_value attended_preflight_effective_gap_count "$STATUS_ROOT/latest/progress.txt")"
assert_eq blocker_summary_source_ref fixture-current-source-ref "$(summary_value mustang_018_source_ref "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_source_ref_blocker no "$(summary_value source_ref_blocker "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_reason blocked_by_other_lane_claims_or_locks "$(summary_value blocker_reason "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_safe_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value safe_unattended_action "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_release_after 2099-01-01T01:45:00Z "$(summary_value blocking_claims_release_after_utc "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_effective_preflight build_machine_wakeup_wrapper "$(summary_value attended_preflight_effective_authority "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_d6_effective_ref fixture-d6-effective-source-ref "$(summary_value d6_audit_effective_source_ref "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_d6_effective_pass_count 21 "$(summary_value d6_audit_effective_pass_count "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_remote_preflight BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value build_machine_wakeup_remote_attended_preflight_status "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_remote_preflight_gap_count 17 "$(summary_value build_machine_wakeup_remote_attended_preflight_gap_count "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_remote_candidate_scan NO_READY_CANDIDATES "$(summary_value build_machine_wakeup_remote_candidate_scan_result "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq blocker_summary_remote_candidate_scan_file /home/build/retained-candidate-scan.txt "$(summary_value build_machine_wakeup_remote_candidate_scan_file "$STATUS_ROOT/latest/p-mustang-018-blocker-summary-latest.txt")"
assert_eq command_rc 0 "$(summary_value final_status_change_command_rc "$STATUS_ROOT/latest/summary.txt")"
blocker_summary_file="$(summary_value final_blocker_summary_file "$STATUS_ROOT/latest/summary.txt")"

assert_file_contains env_summary_ref P_MUSTANG_018_SUMMARY_SOURCE_REF=fixture-summary-source-ref "$ENV_OUTPUT"
assert_file_contains env_source_ref P_MUSTANG_018_SOURCE_REF=fixture-current-source-ref "$ENV_OUTPUT"
assert_file_contains env_source_ref_status P_MUSTANG_018_SOURCE_REF_STATUS=fixture "$ENV_OUTPUT"
assert_file_contains env_wakeup_packet P_MUSTANG_018_WAKEUP_PACKET_COMMAND=./scripts/prepare-p-mustang-018-wakeup-packet.sh "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_packet "P_MUSTANG_018_BUILD_MACHINE_WAKEUP_PACKET_COMMAND=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_summary_source P_MUSTANG_018_BUILD_MACHINE_WAKEUP_SUMMARY_SOURCE=authoritative_packet_fallback "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_summary_kind P_MUSTANG_018_BUILD_MACHINE_WAKEUP_SUMMARY_KIND=authoritative_packet "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_freshness P_MUSTANG_018_BUILD_MACHINE_WAKEUP_FRESHNESS_RESULT=CURRENT "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_local_d6_log P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_D6_AUDIT_LOG=/tmp/local-wrapper-d6-audit.txt "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_local_candidate_scan P_MUSTANG_018_BUILD_MACHINE_WAKEUP_LOCAL_CANDIDATE_SCAN_FILE=/tmp/local-retained-candidate-scan.txt "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_claim_plan_evidence P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EVIDENCE=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_claim_plan_evidence_status P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EVIDENCE_STATUS=present "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_claim_plan_since P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_SINCE_UTC=2099-01-01T01:00:00Z "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_claim_plan_expires P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CLAIM_PLAN_EXPIRES_UTC=2099-01-01T01:45:00Z "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_claim_plan_now P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_NOW_UTC=2099-01-01T01:05:00Z "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_claim_plan_expiry P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_EXPIRY_STATUS=active "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_claim_plan_policy P_MUSTANG_018_BUILD_MACHINE_WAKEUP_CLAIM_PLAN_APPLY_POLICY=rerun_print_claim_plan_after_operator_returns "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_preflight_status P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_STATUS=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_preflight_gap_count P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_GAP_COUNT=17 "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_preflight_gaps P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_ATTENDED_PREFLIGHT_GAPS=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_candidate_scan_result P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_RESULT=NO_READY_CANDIDATES "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_candidate_scan_scanned P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_SCANNED=2 "$ENV_OUTPUT"
assert_file_contains env_build_machine_wakeup_remote_candidate_scan_file P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_CANDIDATE_SCAN_FILE=/home/build/retained-candidate-scan.txt "$ENV_OUTPUT"
assert_file_contains env_remote_other_lane P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_OTHER_LANE_CLAIM_HOLDERS=P-GREEN "$ENV_OUTPUT"
assert_file_contains env_remote_green_lane P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_LANE_STATUS=BLOCKED_TARGET_ABSENT "$ENV_OUTPUT"
assert_file_contains env_remote_green_latest P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_LATEST_RESULT=MODULE_BIND_AUDIT_018_RUNNING "$ENV_OUTPUT"
assert_file_contains env_remote_green_stale P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_LATEST_STALE=yes "$ENV_OUTPUT"
assert_file_contains env_remote_green_review P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_FRESHNESS_RESULT=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$ENV_OUTPUT"
assert_file_contains env_remote_green_authorized P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_GREEN_MODULE_BIND_AUDIT_018_REVIEW_PHONE_RUN_AUTHORIZED=no "$ENV_OUTPUT"
assert_file_contains env_review_packet_tcpm_mux P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_MUX_HOST=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_tcpm_pd P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_PD_TRAFFIC=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_usb_comm_false P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_USB_COMM_FALSE=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_usb_comm_true P_MUSTANG_018_REVIEW_PACKET_TCPM_DEBUG_USB_COMM_TRUE=no "$ENV_OUTPUT"
assert_file_contains env_review_packet_tcpc_regmap P_MUSTANG_018_REVIEW_PACKET_TCPC_REGMAP_PRESENT=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_tcpc_regmap_range P_MUSTANG_018_REVIEW_PACKET_TCPC_REGMAP_RANGE_0_95=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_role_switch_values P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_WAITING_SUPPLIER_VALUES=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_role_switch_active P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_WAITING_SUPPLIER_ACTIVE=yes "$ENV_OUTPUT"
assert_file_contains env_review_packet_role_switch_device_links P_MUSTANG_018_REVIEW_PACKET_ROLE_SWITCH_DEVICE_LINKS=yes "$ENV_OUTPUT"
assert_file_contains env_green_max_gate_gap P_MUSTANG_GREEN_MAX77759_GATE_GAP_COUNT=4 "$ENV_OUTPUT"
assert_file_contains env_green_max_review_pass_count P_MUSTANG_GREEN_MAX77759_REVIEW_PASS_COUNT=34 "$ENV_OUTPUT"
assert_file_contains env_green_max_review_candidate P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_VERDICT=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW "$ENV_OUTPUT"
assert_file_contains env_green_max_review_downstream P_MUSTANG_GREEN_MAX77759_REVIEW_CANDIDATE_DOWNSTREAM=no "$ENV_OUTPUT"
assert_file_contains env_green_d6_pass_count P_MUSTANG_GREEN_D6_AUDIT_PASS_COUNT=6 "$ENV_OUTPUT"
assert_file_contains env_wakeup_rootfs_source P_MUSTANG_018_BUILD_MACHINE_WAKEUP_EXPECTED_ROOTFS_SOURCE_REF=fixture-rootfs-source-ref "$ENV_OUTPUT"
assert_file_contains env_wakeup_rootfs_doc P_MUSTANG_018_BUILD_MACHINE_WAKEUP_EXPECTED_ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md "$ENV_OUTPUT"
assert_file_contains env_wakeup_rootfs_source_match P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_ROOTFS_EXPECTED_SOURCE_REF_MATCHES=yes "$ENV_OUTPUT"
assert_file_contains env_wakeup_rootfs_doc_match P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_ROOTFS_EXPECTED_DOC_PATH_MATCHES=yes "$ENV_OUTPUT"
assert_file_contains env_wakeup_d6_checklist_items "P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_PROMPT_TO_ARTIFACT_CHECKLIST_ITEMS=$D6_CHECKLIST_ITEMS" "$ENV_OUTPUT"
assert_file_contains env_wakeup_d6_checklist_lane_identity P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_CHECKLIST_LANE_IDENTITY_STATUS=PASS "$ENV_OUTPUT"
assert_file_contains env_wakeup_d6_checklist_rootfs_bundle P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_CHECKLIST_ROOTFS_BUNDLE_REVIEW_STATUS=PASS "$ENV_OUTPUT"
assert_file_contains env_wakeup_d6_checklist_keyboard P_MUSTANG_018_BUILD_MACHINE_WAKEUP_REMOTE_D6_CHECKLIST_KEYBOARD_SHELL_INPUT_STATUS=GAP "$ENV_OUTPUT"
assert_file_contains env_d6_rootfs_bundle P_MUSTANG_D6_ROOTFS_BUNDLE=/fixture/p-mustang-rootfs "$ENV_OUTPUT"
assert_file_contains env_d6_rootfs_source P_MUSTANG_D6_ROOTFS_EXPECTED_SOURCE_REF=fixture-rootfs-source-ref "$ENV_OUTPUT"
assert_file_contains env_d6_rootfs_doc P_MUSTANG_D6_ROOTFS_EXPECTED_DOC_PATH=docs/pixel-rootfs-target-decision.md "$ENV_OUTPUT"
assert_file_contains env_d6_source_ref P_MUSTANG_D6_AUDIT_SOURCE_REF=fixture-d6-source-ref "$ENV_OUTPUT"
assert_file_contains env_d6_source_ref_status P_MUSTANG_D6_AUDIT_SOURCE_REF_STATUS=fixture "$ENV_OUTPUT"
assert_file_contains env_d6_pass_count P_MUSTANG_D6_AUDIT_PASS_COUNT=17 "$ENV_OUTPUT"
assert_file_contains env_d6_gap_keys P_MUSTANG_D6_AUDIT_GAP_KEYS=manifest:keyboard_shell_input,rootfs_write_readback "$ENV_OUTPUT"
assert_file_contains env_d6_next P_MUSTANG_D6_AUDIT_MINIMUM_NEXT_STEP=attended_018_module_bind_audit_before_rootfs_persistence "$ENV_OUTPUT"
assert_file_contains env_d6_log P_MUSTANG_D6_AUDIT_LOG=/tmp/fixture-d6-audit.txt "$ENV_OUTPUT"
assert_file_contains env_d6_effective_authority P_MUSTANG_D6_AUDIT_EFFECTIVE_AUTHORITY=build_machine_wakeup_wrapper "$ENV_OUTPUT"
assert_file_contains env_d6_effective_result P_MUSTANG_D6_AUDIT_EFFECTIVE_RESULT=FAIL_D6_INCOMPLETE "$ENV_OUTPUT"
assert_file_contains env_d6_effective_source_ref P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF=fixture-d6-effective-source-ref "$ENV_OUTPUT"
assert_file_contains env_d6_effective_source_ref_status P_MUSTANG_D6_AUDIT_EFFECTIVE_SOURCE_REF_STATUS=fixture-effective "$ENV_OUTPUT"
assert_file_contains env_d6_effective_pass_count P_MUSTANG_D6_AUDIT_EFFECTIVE_PASS_COUNT=21 "$ENV_OUTPUT"
assert_file_contains env_d6_effective_next P_MUSTANG_D6_AUDIT_EFFECTIVE_MINIMUM_NEXT_STEP=attended_018_module_bind_audit_before_rootfs_persistence "$ENV_OUTPUT"
assert_file_contains env_source_ref_blocker P_MUSTANG_018_SOURCE_REF_BLOCKER=no "$ENV_OUTPUT"
assert_file_contains env_source_ref_blockers P_MUSTANG_018_SOURCE_REF_BLOCKERS=none "$ENV_OUTPUT"
assert_file_contains env_blocker_reason P_MUSTANG_BLOCKER_REASON=blocked_by_other_lane_claims_or_locks "$ENV_OUTPUT"
assert_file_contains env_safe_action P_MUSTANG_SAFE_UNATTENDED_ACTION=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$ENV_OUTPUT"
assert_file_contains env_board_expiries P_MUSTANG_BOARD_CLAIM_BLOCKER_EXPIRIES=none "$ENV_OUTPUT"
assert_file_contains env_lock_expiries P_MUSTANG_LOCK_BLOCKER_EXPIRIES=build-machine-adb-server:2099-01-01T01:15:00Z,pixel-destructive-write:2099-01-01T01:45:00Z "$ENV_OUTPUT"
assert_file_contains env_board_expired P_MUSTANG_BOARD_CLAIM_BLOCKER_EXPIRED_RESOURCES=none "$ENV_OUTPUT"
assert_file_contains env_board_missing_expiry P_MUSTANG_BOARD_CLAIM_BLOCKER_MISSING_EXPIRY_RESOURCES=operator,powered-hub-keyboard "$ENV_OUTPUT"
assert_file_contains env_lock_expired P_MUSTANG_LOCK_BLOCKER_EXPIRED_RESOURCES=none "$ENV_OUTPUT"
assert_file_contains env_lock_missing_expiry P_MUSTANG_LOCK_BLOCKER_MISSING_EXPIRY_RESOURCES=build-machine-usb-p-mustang "$ENV_OUTPUT"
assert_file_contains env_release_after P_MUSTANG_BLOCKING_CLAIMS_RELEASE_AFTER_UTC=2099-01-01T01:45:00Z "$ENV_OUTPUT"
assert_file_contains env_effective_preflight_authority P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_AUTHORITY=build_machine_wakeup_wrapper "$ENV_OUTPUT"
assert_file_contains env_effective_preflight_status P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_STATUS=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$ENV_OUTPUT"
assert_file_contains env_effective_preflight_gap_count P_MUSTANG_ATTENDED_PREFLIGHT_EFFECTIVE_GAP_COUNT=17 "$ENV_OUTPUT"
assert_file_contains env_green_effective_authority P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_AUTHORITY=build_machine_wakeup_wrapper "$ENV_OUTPUT"
assert_file_contains env_green_effective_next P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_NEXT_RESULT=READY_SUPPLIER_DEFER_FOLLOWUP "$ENV_OUTPUT"
assert_file_contains env_green_effective_candidate P_MUSTANG_GREEN_MODULE_BIND_AUDIT_018_REVIEW_EFFECTIVE_NEXT_CANDIDATE=pixel_role_switch_supplier_bind_followup "$ENV_OUTPUT"
assert_file_contains env_blocker_file "P_MUSTANG_BLOCKER_SUMMARY_FILE=$blocker_summary_file" "$ENV_OUTPUT"

grep -Fq "mustang_018_source_ref=fixture-current-source-ref" "$STDOUT"
grep -Fq "mustang_018_wakeup_packet_command=./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_packet_command=./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_claim_plan_evidence=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status=present" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_claim_plan_since_utc=2099-01-01T01:00:00Z" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_claim_plan_expires_utc=2099-01-01T01:45:00Z" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_claim_plan_expiry_status=active" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_candidate_scan_result=NO_READY_CANDIDATES" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_candidate_scan_scanned=2" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_candidate_scan_ready=0" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_candidate_scan_malformed=0" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_other_lane_claim_holders=P-GREEN" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_attended_preflight_gap_count=17" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale=yes" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_phone_run_authorized=no" "$STDOUT"
grep -Fq "green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper" "$STDOUT"
grep -Fq "green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP" "$STDOUT"
grep -Fq "green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup" "$STDOUT"
grep -Fq "green_max77759_review_candidate_verdict=SPLIT_ROOT_HUBS_CANDIDATE_MAX77759_USBSW" "$STDOUT"
grep -Fq "green_d6_audit_pass_count=6" "$STDOUT"
grep -Fq "d6_rootfs_bundle=/fixture/p-mustang-rootfs" "$STDOUT"
grep -Fq "d6_rootfs_expected_source_ref=fixture-rootfs-source-ref" "$STDOUT"
grep -Fq "d6_rootfs_expected_doc_path=docs/pixel-rootfs-target-decision.md" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_d6_prompt_to_artifact_checklist_items=$D6_CHECKLIST_ITEMS" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_d6_checklist_lane_identity_status=PASS" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_d6_checklist_rootfs_bundle_review_status=PASS" "$STDOUT"
grep -Fq "mustang_018_build_machine_wakeup_remote_d6_checklist_keyboard_shell_input_status=GAP" "$STDOUT"
grep -Fq "d6_audit_source_ref=fixture-d6-source-ref" "$STDOUT"
grep -Fq "d6_audit_pass_count=17" "$STDOUT"
grep -Fq "d6_audit_effective_source_ref=fixture-d6-effective-source-ref" "$STDOUT"
grep -Fq "d6_audit_effective_pass_count=21" "$STDOUT"
grep -Fq "source_ref_blocker=no" "$STDOUT"
grep -Fq "blocker_reason=blocked_by_other_lane_claims_or_locks" "$STDOUT"
grep -Fq "safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet" "$STDOUT"
grep -Fq "board_claim_blocker_missing_expiry_resources=operator,powered-hub-keyboard" "$STDOUT"
grep -Fq "lock_blocker_missing_expiry_resources=build-machine-usb-p-mustang" "$STDOUT"
grep -Fq "blocking_claims_release_after_utc=2099-01-01T01:45:00Z" "$STDOUT"

echo "PASS p-mustang-watcher-source-ref-env"
