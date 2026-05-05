#!/bin/bash
# Expose OS - fixture tests for P-MUSTANG 018 attended preflight status.
# @ref LLP 0134#p-mustang - Porcelain phone work must fail closed until operator, board claims, and locks align.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(git -C "$SCRIPT_DIR" rev-parse --show-toplevel 2>/dev/null || { cd "$SCRIPT_DIR/.." && pwd; })"
D6_DELIVERABLES=expose_kernel_active,expose_pid1,no_stock_init,host_repeatable_boot,built_in_display_text,keyboard_shell_input,rootfs_write_readback,reboot_persistence,power_cycle_persistence,image_source_partition_recovery_doc,non_operator_reproduction,evidence_control_transition
D6_EVIDENCE_PATHS=expose_kernel_evidence,expose_pid1_evidence,no_stock_init_evidence,host_repeatable_boot_evidence,display_text_evidence,keyboard_shell_input_evidence,rootfs_write_readback_evidence,reboot_persistence_evidence,power_cycle_persistence_evidence,image_source_partition_recovery_evidence,non_operator_reproduction_evidence,evidence_control_transition_evidence
CLAIM_EVIDENCE=docs/d6-fleet/runs/20260505T071744Z-p-mustang-018-dp-altmode-t28-refresh-build.md
ROOTFS_SOURCE_REF=fixture-rootfs-source-ref
ROOTFS_DOC_PATH=docs/pixel-rootfs-target-decision.md

future_utc() {
    date -u -d '+1 hour' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return
    date -u -v+1H +%Y-%m-%dT%H:%M:%SZ
}

past_utc() {
    date -u -d '-1 hour' +%Y-%m-%dT%H:%M:%SZ 2>/dev/null && return
    date -u -v-1H +%Y-%m-%dT%H:%M:%SZ
}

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

assert_contains() {
    local label="$1"
    local needle="$2"
    local haystack="$3"

    case "$haystack" in
        *"$needle"*) ;;
        *)
            echo "FAIL $label: expected '$haystack' to contain '$needle'" >&2
            exit 1
            ;;
    esac
}

assert_uint() {
    local label="$1"
    local value="$2"

    case "$value" in
        ''|*[!0-9]*)
            echo "FAIL $label: expected unsigned integer, got '$value'" >&2
            exit 1
            ;;
    esac
}

write_board() {
    local path="$1"
    local operator_status="$2"
    local expires="$3"
    local resource

    {
        echo "# Synthetic P-MUSTANG Board"
        echo
        echo "Updated: 2099-01-01T00:00:00Z"
        echo "Operator status: $operator_status"
        echo
        echo "| Resource | Holder | Lane | Since | Expires | Purpose | Evidence |"
        echo "| --- | --- | --- | --- | --- | --- | --- |"
        for resource in operator powered-hub-keyboard build-machine-adb-server build-machine-fastboot build-machine-usb-p-mustang pixel-destructive-write; do
            echo "| $resource | Codex P-MUSTANG | P-MUSTANG | 2099-01-01T00:00:00Z | $expires | p-mustang-module-bind-audit-018 | fixture |"
        done
    } >"$path"
}

write_lock() {
    local lock_root="$1"
    local resource="$2"
    local lane="$3"
    local source_ref="$4"
    local expires="${5:-$(future_utc)}"
    local lock_dir="$lock_root/$resource.lock"

    [ "$lane" != missing ] || return 0
    mkdir -p "$lock_dir"
    {
        echo "lane=$lane"
        echo "source_ref=$source_ref"
        echo "expires_utc=$expires"
        echo "resource=$resource"
    } >"$lock_dir/owner"
}

write_green_fixtures() {
    local root="$1"
    local status="$root/green-status.txt"
    local progress="$root/green-progress.txt"
    local summary="$root/green-summary.txt"
    local green_018_root="$root/build/firmware/pixel-10-pro-xl/p-green-module-bind-audit-018-runs"
    local green_018_dir="$green_018_root/20990101T010101Z"
    local green_018_latest_dry_run_dir="$green_018_root/20990101T020202Z"

    {
        echo "lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN"
        echo "recapture_result=DRY_RUN_ADB_READY"
        echo "qualification_result=DRY_RUN_READY_FOR_EXECUTE"
        echo "max77759_result=BLOCKED_GATES_INCOMPLETE"
        echo "max77759_gate_gap_count=1"
        echo "d6_audit_result=FAIL_D6_INCOMPLETE"
        echo "d6_audit_gap_count=25"
        echo "d6_audit_pass_count=6"
    } >"$status"
    {
        echo "checker_rc=0"
        echo "status_file=$status"
        echo "lane_status=READY_FOR_RECAPTURE_AND_QUALIFICATION_CHAIN"
        echo "last_action=none"
        echo "last_action_result=none"
    } >"$progress"
    {
        echo "final_result=PASS_QUALIFICATION_SMOKE"
        echo "exit_status=0"
        echo "action=qualification_chain_execute"
        echo "action_result=PASS_QUALIFICATION_SMOKE"
    } >"$summary"
    mkdir -p "$green_018_dir" "$green_018_latest_dry_run_dir"
    {
        echo "result=MODULE_BIND_AUDIT_018_RUN_COMPLETE_REVIEW_REQUIRED"
        echo "gate_gap_count=0"
        echo "qualification_result=PASS_QUALIFICATION_SMOKE"
        echo "probe_init_boot_status=pass"
        echo "probe_boot_status=pass"
        echo "stock_init_boot_status=pass"
        echo "artifact_sha256s_status=pass"
    } >"$green_018_dir/summary.txt"
    {
        echo "result=PASS_018_BIND_AUDIT_CLASSIFIED"
        echo "verdict=BIND_AUDIT_EXPLAINS_MISSING_POWER_TCPCI_CHAIN"
        echo "gap_count=0"
        echo "marker_done=yes"
        echo "gcpm_present=no"
        echo "tcpm_present=yes"
        echo "max77759_bind_present=yes"
        echo "xhci_present=yes"
        echo "downstream=no"
        echo "hid=no"
        echo "input=no"
        echo "tcpm_debug_log_present=no"
        echo "usb_comm_true=no"
        echo "deferred_probe_listed=no"
        echo "waiting_supplier_active=no"
        echo "dp_altmode_active=yes"
        echo "regulator_class_present=no"
        echo "regulator_2_present=no"
        echo "fixed_usb_vreg_paths=no"
        echo "usb_power_uevent_present=no"
        echo "tcpm_power_uevent_present=no"
        echo "usb_voltage_current_present=no"
        echo "tcpm_voltage_current_present=no"
    } >"$green_018_dir/review.txt"
    {
        echo "result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE"
        echo "gate_gap_count=0"
        echo "qualification_result=PASS_QUALIFICATION_SMOKE"
        echo "probe_init_boot_expected_sha256=45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4"
        echo "probe_init_boot_actual_sha256=45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4"
        echo "artifact_sha256s_expected_sha256=f26d2c6ad96bcc7ee7ec0c2195e2395ab17b7b2b7c69dc370ac0b29be02c2b42"
        echo "artifact_sha256s_actual_sha256=f26d2c6ad96bcc7ee7ec0c2195e2395ab17b7b2b7c69dc370ac0b29be02c2b42"
        echo "probe_init_boot_status=pass"
        echo "probe_boot_status=pass"
        echo "stock_init_boot_status=pass"
        echo "artifact_sha256s_status=pass"
    } >"$green_018_latest_dry_run_dir/summary.txt"
    touch -t 200001010000 "$green_018_latest_dry_run_dir/summary.txt"
    ln -sfn "$(basename "$green_018_latest_dry_run_dir")" "$green_018_root/latest"
}

write_split_fixture() {
    local dir="$1"
    local prefix="$2"

    mkdir -p "$dir"
    : >"$dir/$prefix-marker-done.txt"
    printf 'usb1\nusb2\n1-0:1.0\n2-0:1.0\n' >"$dir/$prefix-usb-devices-t60.txt"
    printf 'xhci-hcd.3.auto\n' >"$dir/$prefix-c400-children-t60.txt"
    printf 'normal\n' >"$dir/$prefix-typec-orientation-t60.txt"
    printf 'host\n' >"$dir/$prefix-c450-role-t60.txt"
    printf 'host\n' >"$dir/$prefix-desired-role-t60.txt"
    printf '[device] host\n' >"$dir/$prefix-typec-data-t60.txt"
    printf '[sink] source\n' >"$dir/$prefix-typec-power-t60.txt"
    : >"$dir/$prefix-kmsg-usb-t60.txt"
}

write_mustang_summary() {
    local path="$1"
    local expires="$2"
    local lock_pixel_lane="$3"
    local lock_pixel_source_ref="${4:-fixture-source-ref}"
    local summary_source_ref="${5:-fixture-source-ref}"

    {
        echo "source_ref=$summary_source_ref"
        echo "source_ref_status=fixture"
        echo "result=DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE"
        echo "gate_gap_count=0"
        echo "probe_init_boot_status=pass"
        echo "probe_boot_status=pass"
        echo "probe_boot_expected_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3"
        echo "probe_boot_actual_sha256=38fda9fed29394c47bd24fd14ab809686c9f0f0c31c697f77d53d5a1c0b935d3"
        echo "probe_boot_policy=neutral_common_gki_no_force_usb_comm"
        echo "probe_boot_policy_status=pass"
        echo "probe_boot_force_usb_comm_capable=no"
        echo "probe_boot_cmdline_append=rdinit=/expose-init init=/expose-init expose.probe=pixel10xl-common-gki-builtin-initramfs-pmsg-poll-handoff-002 panic=30"
        echo "artifact_sha256s_status=pass"
        echo "board_operator_status=available-attended-window"
        echo "board_operator_lane=P-MUSTANG"
        echo "board_operator_expires=$expires"
        echo "board_powered-hub-keyboard_lane=P-MUSTANG"
        echo "board_powered-hub-keyboard_expires=$expires"
        echo "board_build-machine-adb-server_lane=P-MUSTANG"
        echo "board_build-machine-adb-server_expires=$expires"
        echo "board_build-machine-fastboot_lane=P-MUSTANG"
        echo "board_build-machine-fastboot_expires=$expires"
        echo "board_build-machine-usb-p-mustang_lane=P-MUSTANG"
        echo "board_build-machine-usb-p-mustang_expires=$expires"
        echo "board_pixel-destructive-write_lane=P-MUSTANG"
        echo "board_pixel-destructive-write_expires=$expires"
        echo "lock_build-machine-adb-server_lane=P-MUSTANG"
        echo "lock_build-machine-adb-server_source_ref=fixture-source-ref"
        echo "lock_build-machine-adb-server_expires=$expires"
        echo "lock_build-machine-adb-server_owner_file=/tmp/synthetic/build-machine-adb-server/owner"
        echo "lock_build-machine-fastboot_lane=P-MUSTANG"
        echo "lock_build-machine-fastboot_source_ref=fixture-source-ref"
        echo "lock_build-machine-fastboot_expires=$expires"
        echo "lock_build-machine-fastboot_owner_file=/tmp/synthetic/build-machine-fastboot/owner"
        echo "lock_build-machine-usb-p-mustang_lane=P-MUSTANG"
        echo "lock_build-machine-usb-p-mustang_source_ref=fixture-source-ref"
        echo "lock_build-machine-usb-p-mustang_expires=$expires"
        echo "lock_build-machine-usb-p-mustang_owner_file=/tmp/synthetic/build-machine-usb-p-mustang/owner"
        echo "lock_pixel-destructive-write_lane=$lock_pixel_lane"
        echo "lock_pixel-destructive-write_source_ref=$lock_pixel_source_ref"
        echo "lock_pixel-destructive-write_expires=$expires"
        echo "lock_pixel-destructive-write_owner_file=/tmp/synthetic/pixel-destructive-write/owner"
        echo "post_run_review_packet_status=ready"
        echo "post_run_review_packet_exit_code=0"
        echo "post_run_review_packet_packet_result=READY_SUPPLIER_DEFER_FOLLOWUP"
        echo "post_run_review_packet_next_candidate=pixel_role_switch_supplier_bind_followup"
        echo "post_run_review_packet_next_action=board_review_then_prepare_role_switch_supplier_one_delta_payload"
        echo "post_run_review_packet_phone_run_authorized=no"
        echo "post_run_review_packet_deferred_probe_listed=yes"
        echo "post_run_review_packet_waiting_supplier_active=yes"
        echo "post_run_review_packet_role_switch_waiting_supplier_values=yes"
        echo "post_run_review_packet_role_switch_waiting_supplier_active=yes"
        echo "post_run_review_packet_role_switch_device_links=yes"
        echo "post_run_review_packet_dp_altmode_active=no"
        echo "post_run_review_packet_tcpm_debug_mux_host=yes"
        echo "post_run_review_packet_tcpm_debug_pd_traffic=yes"
        echo "post_run_review_packet_tcpm_debug_usb_comm_false=yes"
        echo "post_run_review_packet_tcpm_debug_usb_comm_true=no"
        echo "post_run_review_packet_tcpc_regmap_present=yes"
        echo "post_run_review_packet_tcpc_regmap_range_0_95=yes"
        echo "post_run_review_packet_power_refresh_fields_present=yes"
        echo "post_run_review_packet_regulator_class_present=no"
        echo "post_run_review_packet_regulator_2_present=no"
        echo "post_run_review_packet_fixed_usb_vreg_paths=no"
        echo "post_run_review_packet_usb_power_uevent_present=yes"
        echo "post_run_review_packet_tcpm_power_uevent_present=no"
        echo "post_run_review_packet_usb_voltage_current_present=yes"
        echo "post_run_review_packet_tcpm_voltage_current_present=yes"
        echo "post_run_review_packet_summary=/tmp/synthetic/post-run-review-packet-summary.txt"
        echo "post_run_review_packet_output_dir=/tmp/synthetic/review-packets/20990101T000000Z"
        echo "post_run_review_packet_summary_file=/tmp/synthetic/review-packets/20990101T000000Z/summary.txt"
    } >"$path"
}

write_current_wakeup_wrapper() {
    local build_root="$1"
    local source_ref="$2"
    local remote_d6_next_step="${3:-attended_018_module_bind_audit_before_rootfs_persistence}"
    local packet_root="$build_root/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets"
    local run_dir="$packet_root/20990101T020202Z"

    mkdir -p "$run_dir"
    : >"$run_dir/summary.txt"
    : >"$run_dir/status-d6-audit.txt"
    : >"$run_dir/d6-audit-gaps.txt"
    : >"$run_dir/d6-audit-gap-summary.txt"
    : >"$run_dir/retained-candidate-scan.txt"
    {
        echo "wrapper_result=REMOTE_PACKET_BLOCKED"
        echo "wrapper_source_ref=$source_ref"
        echo "sync_remote=yes"
        echo "local_run_dir=$run_dir"
        echo "local_packet_summary=$run_dir/summary.txt"
        echo "local_d6_audit_log=$run_dir/status-d6-audit.txt"
        echo "local_d6_audit_gap_file=$run_dir/d6-audit-gaps.txt"
        echo "local_d6_audit_gap_summary_file=$run_dir/d6-audit-gap-summary.txt"
        echo "local_candidate_scan_file=$run_dir/retained-candidate-scan.txt"
        echo "remote_packet_result=BLOCKED_OPERATOR_OR_CLAIMS"
        echo "remote_mustang_018_source_ref=$source_ref"
        echo "remote_mustang_018_attended_preflight_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING"
        echo "remote_mustang_018_attended_preflight_gap_count=17"
        echo "remote_mustang_018_attended_preflight_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN"
        echo "remote_mustang_018_attended_preflight_effective_authority=local_status"
        echo "remote_mustang_018_attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING"
        echo "remote_mustang_018_attended_preflight_effective_gap_count=17"
        echo "remote_mustang_018_attended_preflight_effective_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN"
        echo "remote_claim_plan_since_utc=2099-01-01T02:02:02Z"
        echo "remote_claim_plan_expires_utc=2099-01-01T02:47:02Z"
        echo "remote_claim_plan_evidence=$CLAIM_EVIDENCE"
        echo "remote_claim_plan_evidence_status=present"
        echo "remote_d6_audit_result=FAIL_D6_INCOMPLETE"
        echo "remote_d6_audit_source_ref=$source_ref"
        echo "remote_d6_audit_source_ref_status=fixture"
        echo "remote_d6_audit_pass_count=6"
        echo "remote_d6_audit_gap_count=25"
        echo "remote_d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback"
        echo "remote_d6_audit_minimum_next_step=$remote_d6_next_step"
        echo "remote_d6_objective=porcelain_single_device_d6"
        echo "remote_d6_required_deliverables=$D6_DELIVERABLES"
        echo "remote_d6_required_evidence_paths=$D6_EVIDENCE_PATHS"
        echo "remote_d6_completion_missing_requirements=manifest:keyboard_shell_input,rootfs_write_readback"
        echo "remote_d6_completion_audit_status=FAIL"
        echo "remote_d6_audit_log=/tmp/fixture-d6-audit.txt"
        echo "remote_d6_rootfs_bundle=/fixture/p-mustang-rootfs"
        echo "remote_d6_rootfs_expected_source_ref=$ROOTFS_SOURCE_REF"
        echo "remote_d6_rootfs_expected_doc_path=$ROOTFS_DOC_PATH"
        echo "remote_d6_gap_summary_result=BLOCKED_D6_INCOMPLETE"
        echo "remote_d6_gap_minimum_next_step=$remote_d6_next_step"
        echo "remote_candidate_scan_result=NO_READY_CANDIDATES"
        echo "remote_candidate_scan_scanned=2"
        echo "remote_candidate_scan_ready=0"
        echo "remote_candidate_scan_malformed=0"
        echo "remote_candidate_scan_file=/tmp/fixture-retained-candidate-scan.txt"
        echo "remote_other_lane_claim_holders=P-GREEN"
        echo "remote_blocker_reason=blocked_by_other_lane_claims_or_locks"
        echo "remote_safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet"
        echo "remote_green_lane_status=BLOCKED_TARGET_ABSENT"
        echo "remote_green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader"
        echo "remote_green_supervisor_final_result=missing"
        echo "remote_green_supervisor_action_result=missing"
        echo "remote_green_supervisor_progress_stale=missing"
        echo "remote_green_module_bind_audit_018_summary=/fixture/p-green-selected-summary.txt"
        echo "remote_green_module_bind_audit_018_summary_source=reviewed_summary_fallback"
        echo "remote_green_module_bind_audit_018_latest_summary=/fixture/p-green-latest-summary.txt"
        echo "remote_green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING"
        echo "remote_green_module_bind_audit_018_latest_gate_gap_count=0"
        echo "remote_green_module_bind_audit_018_latest_age_seconds=2770"
        echo "remote_green_module_bind_audit_018_latest_stale=yes"
        echo "remote_green_module_bind_audit_018_latest_stale_threshold_seconds=900"
        echo "remote_green_module_bind_audit_018_latest_review_present=no"
        echo "remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=fixture-remote-green-expected-sha"
        echo "remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=fixture-remote-green-actual-sha"
        echo "remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=fixture-remote-green-artifacts-expected-sha"
        echo "remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=fixture-remote-green-artifacts-actual-sha"
        echo "remote_green_module_bind_audit_018_review_current=no"
        echo "remote_green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY"
        echo "remote_green_module_bind_audit_018_review_result=PASS_018_BIND_AUDIT_CLASSIFIED"
        echo "remote_green_module_bind_audit_018_review_verdict=BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW"
        echo "remote_green_module_bind_audit_018_review_gap_count=0"
        echo "remote_green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP"
        echo "remote_green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup"
        echo "remote_green_module_bind_audit_018_review_phone_run_authorized=no"
        echo "remote_green_module_bind_audit_018_review_deferred_probe_chain_hint=generic_deferred_probe"
        echo "remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status=generic"
        echo "remote_green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper"
        echo "remote_green_module_bind_audit_018_review_effective_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY"
        echo "remote_green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP"
        echo "remote_green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup"
        echo "remote_green_module_bind_audit_018_review_effective_phone_run_authorized=no"
        echo "remote_green_module_bind_audit_018_review_effective_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes"
        echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint=generic_deferred_probe"
        echo "remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status=generic"
    } >"$run_dir/local-wrapper-summary.txt"
    ln -sfn "$(basename "$run_dir")" "$packet_root/latest"
}

write_current_authoritative_wakeup_packet() {
    local build_root="$1"
    local source_ref="$2"
    local remote_d6_next_step="${3:-attended_018_module_bind_audit_before_rootfs_persistence}"
    local packet_root="$build_root/firmware/pixel-10-pro-xl/p-mustang-018-wakeup-packets"
    local run_dir="$packet_root/20990101T030303Z"

    mkdir -p "$run_dir"
    : >"$run_dir/d6-audit-gaps.txt"
    : >"$run_dir/d6-audit-gap-summary.txt"
    {
        echo "packet_result=BLOCKED_OPERATOR_OR_CLAIMS"
        echo "run_dir=$run_dir"
        echo "mustang_018_source_ref=$source_ref"
        echo "mustang_018_attended_preflight_status=BLOCKED_018_CLAIMS_OR_LOCKS"
        echo "mustang_018_attended_preflight_gap_count=16"
        echo "mustang_018_attended_preflight_gaps=lock_build-machine-adb-server_lane_P-GREEN"
        echo "attended_preflight_effective_authority=build_machine_wakeup_wrapper"
        echo "attended_preflight_effective_status=BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING"
        echo "attended_preflight_effective_gap_count=17"
        echo "attended_preflight_effective_gaps=operator_unavailable,lock_build-machine-adb-server_lane_P-GREEN"
        echo "claim_plan_since_utc=2099-01-01T03:03:03Z"
        echo "claim_plan_expires_utc=2099-01-01T03:48:03Z"
        echo "claim_plan_evidence=$CLAIM_EVIDENCE"
        echo "claim_plan_evidence_status=present"
        echo "d6_audit_result=FAIL_D6_INCOMPLETE"
        echo "d6_audit_source_ref=$source_ref"
        echo "d6_audit_source_ref_status=fixture"
        echo "d6_audit_pass_count=6"
        echo "d6_audit_gap_count=25"
        echo "d6_audit_gap_keys=manifest:keyboard_shell_input,rootfs_write_readback"
        echo "d6_audit_minimum_next_step=$remote_d6_next_step"
        echo "d6_objective=porcelain_single_device_d6"
        echo "d6_required_deliverables=$D6_DELIVERABLES"
        echo "d6_required_evidence_paths=$D6_EVIDENCE_PATHS"
        echo "d6_completion_missing_requirements=manifest:keyboard_shell_input,rootfs_write_readback"
        echo "d6_completion_audit_status=FAIL"
        echo "d6_audit_log=/tmp/fixture-d6-audit.txt"
        echo "d6_audit_gap_file=$run_dir/d6-audit-gaps.txt"
        echo "d6_audit_gap_summary_file=$run_dir/d6-audit-gap-summary.txt"
        echo "d6_rootfs_bundle=/fixture/p-mustang-rootfs"
        echo "d6_rootfs_expected_source_ref=$ROOTFS_SOURCE_REF"
        echo "d6_rootfs_expected_doc_path=$ROOTFS_DOC_PATH"
        echo "d6_gap_summary_result=BLOCKED_D6_INCOMPLETE"
        echo "d6_gap_minimum_next_step=$remote_d6_next_step"
        echo "candidate_scan_result=NO_READY_CANDIDATES"
        echo "candidate_scan_scanned=2"
        echo "candidate_scan_ready=0"
        echo "candidate_scan_malformed=0"
        echo "candidate_scan_file=/tmp/fixture-retained-candidate-scan.txt"
        echo "other_lane_claim_holders=P-GREEN"
        echo "blocker_reason=blocked_by_other_lane_claims_or_locks"
        echo "safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet"
        echo "green_lane_status=BLOCKED_TARGET_ABSENT"
        echo "green_next_operator_action=connect_green_to_build_machine_or_enter_bootloader"
        echo "green_supervisor_final_result=missing"
        echo "green_supervisor_action_result=missing"
        echo "green_supervisor_progress_stale=missing"
        echo "green_module_bind_audit_018_summary=/fixture/p-green-selected-summary.txt"
        echo "green_module_bind_audit_018_summary_source=reviewed_summary_fallback"
        echo "green_module_bind_audit_018_latest_summary=/fixture/p-green-latest-summary.txt"
        echo "green_module_bind_audit_018_latest_result=MODULE_BIND_AUDIT_018_RUNNING"
        echo "green_module_bind_audit_018_latest_gate_gap_count=0"
        echo "green_module_bind_audit_018_latest_age_seconds=2770"
        echo "green_module_bind_audit_018_latest_stale=yes"
        echo "green_module_bind_audit_018_latest_stale_threshold_seconds=900"
        echo "green_module_bind_audit_018_latest_review_present=no"
        echo "green_module_bind_audit_018_latest_probe_init_boot_expected_sha256=fixture-remote-green-expected-sha"
        echo "green_module_bind_audit_018_latest_probe_init_boot_actual_sha256=fixture-remote-green-actual-sha"
        echo "green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256=fixture-remote-green-artifacts-expected-sha"
        echo "green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256=fixture-remote-green-artifacts-actual-sha"
        echo "green_module_bind_audit_018_review_current=no"
        echo "green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY"
        echo "green_module_bind_audit_018_review_result=PASS_018_BIND_AUDIT_CLASSIFIED"
        echo "green_module_bind_audit_018_review_verdict=BIND_AUDIT_MISSING_TCPM_DEBUGFS_REVIEW"
        echo "green_module_bind_audit_018_review_gap_count=0"
        echo "green_module_bind_audit_018_review_next_result=READY_SUPPLIER_DEFER_FOLLOWUP"
        echo "green_module_bind_audit_018_review_next_candidate=pixel_role_switch_supplier_bind_followup"
        echo "green_module_bind_audit_018_review_phone_run_authorized=no"
        echo "green_module_bind_audit_018_review_effective_authority=build_machine_wakeup_wrapper"
        echo "green_module_bind_audit_018_review_effective_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY"
        echo "green_module_bind_audit_018_review_effective_next_result=READY_SUPPLIER_DEFER_FOLLOWUP"
        echo "green_module_bind_audit_018_review_effective_next_candidate=pixel_role_switch_supplier_bind_followup"
        echo "green_module_bind_audit_018_review_effective_phone_run_authorized=no"
        echo "green_module_bind_audit_018_review_effective_discriminator_summary=tcpm_mux_host:no,tcpm_pd_traffic:no,tcpm_usb_comm_false:no,tcpm_usb_comm_true:no,tcpc_regmap:yes,tcpc_regmap_0_95:no,deferred_probe:yes,dp_altmode:yes,power_refresh:yes"
        echo "summary_file=$run_dir/summary.txt"
    } >"$run_dir/summary.txt"
    ln -sfn "$(basename "$run_dir")" "$packet_root/latest"
}

run_case() {
    local name="$1"
    local operator_status="$2"
    local expires="$3"
    local lock_pixel_lane="$4"
    local expected_status="$5"
    local expected_gap_count="$6"
    local expected_gap="${7:-}"
    local lock_pixel_source_ref="${8:-fixture-source-ref}"
    local summary_source_ref="${9:-fixture-source-ref}"
    local expected_lane_status="${10:-}"
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local mustang_summary="$case_dir/mustang-summary.txt"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0
    local actual_status
    local actual_lane_status
    local actual_gap_count
    local actual_gaps
    local actual_required_board_resources
    local actual_required_lock_resources
    local actual_attended_execute_command
    local actual_claim_plan_command
    local actual_wakeup_packet_command
    local actual_build_machine_wakeup_packet_command
    local actual_build_machine_wakeup_freshness_result
    local actual_build_machine_wakeup_freshness_gaps
    local actual_build_machine_wakeup_claim_evidence
    local actual_build_machine_wakeup_claim_evidence_status
    local actual_build_machine_wakeup_remote_d6_result
    local actual_build_machine_wakeup_remote_d6_source_ref
    local actual_build_machine_wakeup_remote_d6_source_ref_status
    local actual_build_machine_wakeup_remote_d6_pass_count
    local actual_build_machine_wakeup_remote_d6_gap_count
    local actual_build_machine_wakeup_remote_d6_audit_next_step
    local actual_build_machine_wakeup_remote_d6_next_step
    local actual_build_machine_wakeup_local_d6_log
    local actual_build_machine_wakeup_local_candidate_scan
    local actual_build_machine_wakeup_remote_other_lane_holders
    local actual_build_machine_wakeup_remote_blocker_reason
    local actual_build_machine_wakeup_remote_safe_unattended_action
    local actual_build_machine_wakeup_remote_green_lane_status
    local actual_build_machine_wakeup_remote_green_next_operator_action
    local actual_build_machine_wakeup_remote_green_latest_result
    local actual_build_machine_wakeup_remote_green_latest_stale
    local actual_build_machine_wakeup_remote_green_review_freshness_result
    local actual_build_machine_wakeup_remote_green_review_next_result
    local actual_build_machine_wakeup_remote_green_review_chain_hint
    local actual_build_machine_wakeup_remote_green_review_chain_hint_status
    local actual_d6_effective_next_step
    local actual_d6_effective_completion_status
    local actual_preflight_ready_check
    local actual_source_ref
    local actual_summary_source_ref
    local actual_summary_source_ref_matches
    local actual_lock_source_ref
    local actual_adb_lock_owner_file
    local actual_fastboot_lock_owner_file
    local actual_usb_lock_owner_file
    local actual_pixel_lock_owner_file
    local actual_review_packet_status
    local actual_review_packet_result
    local actual_review_packet_next_candidate
    local actual_review_packet_phone_run_authorized
    local actual_review_packet_role_switch_waiting_supplier_values
    local actual_review_packet_role_switch_waiting_supplier_active
    local actual_review_packet_role_switch_device_links
    local actual_review_packet_tcpm_debug_mux_host
    local actual_review_packet_tcpm_debug_pd_traffic
    local actual_review_packet_tcpm_debug_usb_comm_false
    local actual_review_packet_tcpm_debug_usb_comm_true
    local actual_review_packet_tcpc_regmap_present
    local actual_review_packet_tcpc_regmap_range_0_95
    local actual_review_packet_power_refresh_fields_present
    local actual_review_packet_regulator_class_present
    local actual_review_packet_tcpm_power_uevent_present
    local actual_green_018_summary_source
    local actual_green_018_latest_review_present
    local actual_green_018_latest_result
    local actual_green_018_latest_age_seconds
    local actual_green_018_latest_stale
    local actual_green_018_latest_stale_threshold
    local actual_green_018_latest_probe_sha
    local actual_green_018_review_current
    local actual_green_018_review_freshness_result
    local actual_green_018_review_next_result
    local actual_green_018_review_next_candidate
    local actual_green_018_review_phone_run_authorized
    local actual_green_018_effective_chain_hint
    local actual_green_018_effective_chain_hint_status

    mkdir -p "$case_dir"
    write_board "$board" "$operator_status" "$expires"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref "$expires"
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref "$expires"
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref "$expires"
    write_lock "$lock_root" pixel-destructive-write "$lock_pixel_lane" "$lock_pixel_source_ref" "$expires"
    write_mustang_summary "$mustang_summary" "$expires" "$lock_pixel_lane" "$lock_pixel_source_ref" "$summary_source_ref"

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$TMP_ROOT/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY="$mustang_summary" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    actual_status="$(summary_value mustang_018_attended_preflight_status "$status_file")"
    actual_lane_status="$(summary_value lane_status "$status_file")"
    actual_gap_count="$(summary_value mustang_018_attended_preflight_gap_count "$status_file")"
    actual_gaps="$(summary_value mustang_018_attended_preflight_gaps "$status_file")"
    actual_required_board_resources="$(summary_value mustang_018_required_board_resources "$status_file")"
    actual_required_lock_resources="$(summary_value mustang_018_required_lock_resources "$status_file")"
    actual_attended_execute_command="$(summary_value mustang_018_attended_execute_command "$status_file")"
    actual_claim_plan_command="$(summary_value mustang_018_claim_plan_command "$status_file")"
    actual_wakeup_packet_command="$(summary_value mustang_018_wakeup_packet_command "$status_file")"
    actual_build_machine_wakeup_packet_command="$(summary_value mustang_018_build_machine_wakeup_packet_command "$status_file")"
    actual_build_machine_wakeup_freshness_result="$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
    actual_build_machine_wakeup_freshness_gaps="$(summary_value mustang_018_build_machine_wakeup_freshness_gaps "$status_file")"
    actual_build_machine_wakeup_claim_evidence="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence "$status_file")"
    actual_build_machine_wakeup_claim_evidence_status="$(summary_value mustang_018_build_machine_wakeup_remote_claim_plan_evidence_status "$status_file")"
    actual_build_machine_wakeup_remote_d6_result="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_result "$status_file")"
    actual_build_machine_wakeup_remote_d6_source_ref="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref "$status_file")"
    actual_build_machine_wakeup_remote_d6_source_ref_status="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref_status "$status_file")"
    actual_build_machine_wakeup_remote_d6_pass_count="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_pass_count "$status_file")"
    actual_build_machine_wakeup_remote_d6_gap_count="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_gap_count "$status_file")"
    actual_build_machine_wakeup_remote_d6_audit_next_step="$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_minimum_next_step "$status_file")"
    actual_build_machine_wakeup_remote_d6_next_step="$(summary_value mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step "$status_file")"
    actual_build_machine_wakeup_local_d6_log="$(summary_value mustang_018_build_machine_wakeup_local_d6_audit_log "$status_file")"
    actual_build_machine_wakeup_local_candidate_scan="$(summary_value mustang_018_build_machine_wakeup_local_candidate_scan_file "$status_file")"
    actual_build_machine_wakeup_remote_other_lane_holders="$(summary_value mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$status_file")"
    actual_build_machine_wakeup_remote_blocker_reason="$(summary_value mustang_018_build_machine_wakeup_remote_blocker_reason "$status_file")"
    actual_build_machine_wakeup_remote_safe_unattended_action="$(summary_value mustang_018_build_machine_wakeup_remote_safe_unattended_action "$status_file")"
    actual_build_machine_wakeup_remote_green_lane_status="$(summary_value mustang_018_build_machine_wakeup_remote_green_lane_status "$status_file")"
    actual_build_machine_wakeup_remote_green_next_operator_action="$(summary_value mustang_018_build_machine_wakeup_remote_green_next_operator_action "$status_file")"
    actual_build_machine_wakeup_remote_green_latest_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_result "$status_file")"
    actual_build_machine_wakeup_remote_green_latest_stale="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$status_file")"
    actual_build_machine_wakeup_remote_green_review_freshness_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$status_file")"
    actual_build_machine_wakeup_remote_green_review_next_result="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_next_result "$status_file")"
    actual_build_machine_wakeup_remote_green_review_chain_hint="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$status_file")"
    actual_build_machine_wakeup_remote_green_review_chain_hint_status="$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$status_file")"
    actual_d6_effective_next_step="$(summary_value d6_audit_effective_minimum_next_step "$status_file")"
    actual_d6_effective_completion_status="$(summary_value d6_effective_completion_audit_status "$status_file")"
    actual_preflight_ready_check="$(summary_value mustang_018_preflight_ready_check "$status_file")"
    actual_source_ref="$(summary_value mustang_018_source_ref "$status_file")"
    actual_summary_source_ref="$(summary_value mustang_018_summary_source_ref "$status_file")"
    actual_summary_source_ref_matches="$(summary_value mustang_018_summary_source_ref_matches "$status_file")"
    actual_lock_source_ref="$(summary_value mustang_018_lock_build-machine-adb-server_source_ref "$status_file")"
    actual_adb_lock_owner_file="$(summary_value mustang_018_lock_build-machine-adb-server_owner_file "$status_file")"
    actual_fastboot_lock_owner_file="$(summary_value mustang_018_lock_build-machine-fastboot_owner_file "$status_file")"
    actual_usb_lock_owner_file="$(summary_value mustang_018_lock_build-machine-usb-p-mustang_owner_file "$status_file")"
    actual_pixel_lock_owner_file="$(summary_value mustang_018_lock_pixel-destructive-write_owner_file "$status_file")"
    actual_review_packet_status="$(summary_value mustang_018_review_packet_status "$status_file")"
    actual_review_packet_result="$(summary_value mustang_018_review_packet_result "$status_file")"
    actual_review_packet_next_candidate="$(summary_value mustang_018_review_packet_next_candidate "$status_file")"
    actual_review_packet_phone_run_authorized="$(summary_value mustang_018_review_packet_phone_run_authorized "$status_file")"
    actual_review_packet_role_switch_waiting_supplier_values="$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_values "$status_file")"
    actual_review_packet_role_switch_waiting_supplier_active="$(summary_value mustang_018_review_packet_role_switch_waiting_supplier_active "$status_file")"
    actual_review_packet_role_switch_device_links="$(summary_value mustang_018_review_packet_role_switch_device_links "$status_file")"
    actual_review_packet_tcpm_debug_mux_host="$(summary_value mustang_018_review_packet_tcpm_debug_mux_host "$status_file")"
    actual_review_packet_tcpm_debug_pd_traffic="$(summary_value mustang_018_review_packet_tcpm_debug_pd_traffic "$status_file")"
    actual_review_packet_tcpm_debug_usb_comm_false="$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_false "$status_file")"
    actual_review_packet_tcpm_debug_usb_comm_true="$(summary_value mustang_018_review_packet_tcpm_debug_usb_comm_true "$status_file")"
    actual_review_packet_tcpc_regmap_present="$(summary_value mustang_018_review_packet_tcpc_regmap_present "$status_file")"
    actual_review_packet_tcpc_regmap_range_0_95="$(summary_value mustang_018_review_packet_tcpc_regmap_range_0_95 "$status_file")"
    actual_review_packet_power_refresh_fields_present="$(summary_value mustang_018_review_packet_power_refresh_fields_present "$status_file")"
    actual_review_packet_regulator_class_present="$(summary_value mustang_018_review_packet_regulator_class_present "$status_file")"
    actual_review_packet_tcpm_power_uevent_present="$(summary_value mustang_018_review_packet_tcpm_power_uevent_present "$status_file")"
    actual_green_018_summary_source="$(summary_value green_module_bind_audit_018_summary_source "$status_file")"
    actual_green_018_latest_review_present="$(summary_value green_module_bind_audit_018_latest_review_present "$status_file")"
    actual_green_018_latest_result="$(summary_value green_module_bind_audit_018_latest_result "$status_file")"
    actual_green_018_latest_age_seconds="$(summary_value green_module_bind_audit_018_latest_age_seconds "$status_file")"
    actual_green_018_latest_stale="$(summary_value green_module_bind_audit_018_latest_stale "$status_file")"
    actual_green_018_latest_stale_threshold="$(summary_value green_module_bind_audit_018_latest_stale_threshold_seconds "$status_file")"
    actual_green_018_latest_probe_sha="$(summary_value green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$status_file")"
    actual_green_018_review_current="$(summary_value green_module_bind_audit_018_review_current "$status_file")"
    actual_green_018_review_freshness_result="$(summary_value green_module_bind_audit_018_review_freshness_result "$status_file")"
    actual_green_018_review_next_result="$(summary_value green_module_bind_audit_018_review_next_result "$status_file")"
    actual_green_018_review_next_candidate="$(summary_value green_module_bind_audit_018_review_next_candidate "$status_file")"
    actual_green_018_review_phone_run_authorized="$(summary_value green_module_bind_audit_018_review_phone_run_authorized "$status_file")"
    actual_green_018_effective_chain_hint="$(summary_value green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$status_file")"
    actual_green_018_effective_chain_hint_status="$(summary_value green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$status_file")"

    assert_eq "$name status" "$expected_status" "$actual_status"
    if [ -n "$expected_lane_status" ]; then
        assert_eq "$name lane status" "$expected_lane_status" "$actual_lane_status"
    fi
    assert_eq "$name gap count" "$expected_gap_count" "$actual_gap_count"
    assert_eq "$name required board resources" "$EXPECTED_BOARD_RESOURCES" "$actual_required_board_resources"
    assert_eq "$name required lock resources" "$EXPECTED_LOCK_RESOURCES" "$actual_required_lock_resources"
    assert_eq "$name attended execute command" "$EXPECTED_EXECUTE_COMMAND" "$actual_attended_execute_command"
    assert_eq "$name claim plan command" "./scripts/print-p-mustang-018-claim-plan.sh" "$actual_claim_plan_command"
    assert_eq "$name wakeup packet command" "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$actual_wakeup_packet_command"
    assert_eq "$name build-machine wakeup packet command" "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$actual_build_machine_wakeup_packet_command"
    assert_eq "$name build-machine wakeup freshness" CURRENT "$actual_build_machine_wakeup_freshness_result"
    assert_eq "$name build-machine wakeup freshness gaps" none "$actual_build_machine_wakeup_freshness_gaps"
    assert_eq "$name build-machine wakeup claim evidence" "$CLAIM_EVIDENCE" "$actual_build_machine_wakeup_claim_evidence"
    assert_eq "$name build-machine wakeup claim evidence status" present "$actual_build_machine_wakeup_claim_evidence_status"
    assert_eq "$name build-machine wakeup remote d6 result" FAIL_D6_INCOMPLETE "$actual_build_machine_wakeup_remote_d6_result"
    assert_eq "$name build-machine wakeup remote d6 source ref" fixture-source-ref "$actual_build_machine_wakeup_remote_d6_source_ref"
    assert_eq "$name build-machine wakeup remote d6 source ref status" fixture "$actual_build_machine_wakeup_remote_d6_source_ref_status"
    assert_eq "$name build-machine wakeup remote d6 pass count" 6 "$actual_build_machine_wakeup_remote_d6_pass_count"
    assert_eq "$name build-machine wakeup remote d6 gap count" 25 "$actual_build_machine_wakeup_remote_d6_gap_count"
    assert_eq "$name build-machine wakeup remote d6 audit next step" attended_018_module_bind_audit_before_rootfs_persistence "$actual_build_machine_wakeup_remote_d6_audit_next_step"
    assert_eq "$name build-machine wakeup remote d6 next step" attended_018_module_bind_audit_before_rootfs_persistence "$actual_build_machine_wakeup_remote_d6_next_step"
    assert_eq "$name build-machine wakeup local d6 log" "$TMP_ROOT/build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20990101T020202Z/status-d6-audit.txt" "$actual_build_machine_wakeup_local_d6_log"
    assert_eq "$name build-machine wakeup local candidate scan" "$TMP_ROOT/build/firmware/pixel-10-pro-xl/p-mustang-018-build-machine-wakeup-packets/20990101T020202Z/retained-candidate-scan.txt" "$actual_build_machine_wakeup_local_candidate_scan"
    assert_eq "$name build-machine wakeup remote other lane" P-GREEN "$actual_build_machine_wakeup_remote_other_lane_holders"
    assert_eq "$name build-machine wakeup remote blocker reason" blocked_by_other_lane_claims_or_locks "$actual_build_machine_wakeup_remote_blocker_reason"
    assert_eq "$name build-machine wakeup remote safe action" keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$actual_build_machine_wakeup_remote_safe_unattended_action"
    assert_eq "$name build-machine wakeup remote green lane" BLOCKED_TARGET_ABSENT "$actual_build_machine_wakeup_remote_green_lane_status"
    assert_eq "$name build-machine wakeup remote green action" connect_green_to_build_machine_or_enter_bootloader "$actual_build_machine_wakeup_remote_green_next_operator_action"
    assert_eq "$name build-machine wakeup remote green latest" MODULE_BIND_AUDIT_018_RUNNING "$actual_build_machine_wakeup_remote_green_latest_result"
    assert_eq "$name build-machine wakeup remote green stale" yes "$actual_build_machine_wakeup_remote_green_latest_stale"
    assert_eq "$name build-machine wakeup remote green review freshness" STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$actual_build_machine_wakeup_remote_green_review_freshness_result"
    assert_eq "$name build-machine wakeup remote green next" READY_SUPPLIER_DEFER_FOLLOWUP "$actual_build_machine_wakeup_remote_green_review_next_result"
    assert_eq "$name build-machine wakeup remote green chain hint" generic_deferred_probe "$actual_build_machine_wakeup_remote_green_review_chain_hint"
    assert_eq "$name build-machine wakeup remote green chain hint status" generic "$actual_build_machine_wakeup_remote_green_review_chain_hint_status"
    assert_eq "$name effective d6 next step" attended_018_module_bind_audit_before_rootfs_persistence "$actual_d6_effective_next_step"
    assert_eq "$name effective d6 completion status" FAIL "$actual_d6_effective_completion_status"
    assert_eq "$name preflight ready check" "$EXPECTED_PREFLIGHT_READY_CHECK" "$actual_preflight_ready_check"
    assert_eq "$name source ref" fixture-source-ref "$actual_source_ref"
    assert_eq "$name summary source ref" "$summary_source_ref" "$actual_summary_source_ref"
    if [ "$summary_source_ref" = fixture-source-ref ]; then
        assert_eq "$name summary source ref matches" yes "$actual_summary_source_ref_matches"
    else
        assert_eq "$name summary source ref matches" no "$actual_summary_source_ref_matches"
    fi
    assert_eq "$name lock source ref" fixture-source-ref "$actual_lock_source_ref"
    assert_eq "$name adb lock owner path" "$lock_root/build-machine-adb-server.lock/owner" "$actual_adb_lock_owner_file"
    assert_eq "$name fastboot lock owner path" "$lock_root/build-machine-fastboot.lock/owner" "$actual_fastboot_lock_owner_file"
    assert_eq "$name usb lock owner path" "$lock_root/build-machine-usb-p-mustang.lock/owner" "$actual_usb_lock_owner_file"
    assert_eq "$name pixel lock owner path" "$lock_root/pixel-destructive-write.lock/owner" "$actual_pixel_lock_owner_file"
    assert_eq "$name review packet status" ready "$actual_review_packet_status"
    assert_eq "$name review packet result" READY_SUPPLIER_DEFER_FOLLOWUP "$actual_review_packet_result"
    assert_eq "$name review packet next candidate" pixel_role_switch_supplier_bind_followup "$actual_review_packet_next_candidate"
    assert_eq "$name review packet phone authorization" no "$actual_review_packet_phone_run_authorized"
    assert_eq "$name review packet role switch supplier values" yes "$actual_review_packet_role_switch_waiting_supplier_values"
    assert_eq "$name review packet role switch supplier active" yes "$actual_review_packet_role_switch_waiting_supplier_active"
    assert_eq "$name review packet role switch device links" yes "$actual_review_packet_role_switch_device_links"
    assert_eq "$name review packet tcpm mux host" yes "$actual_review_packet_tcpm_debug_mux_host"
    assert_eq "$name review packet tcpm pd traffic" yes "$actual_review_packet_tcpm_debug_pd_traffic"
    assert_eq "$name review packet tcpm usb comm false" yes "$actual_review_packet_tcpm_debug_usb_comm_false"
    assert_eq "$name review packet tcpm usb comm true" no "$actual_review_packet_tcpm_debug_usb_comm_true"
    assert_eq "$name review packet tcpc regmap" yes "$actual_review_packet_tcpc_regmap_present"
    assert_eq "$name review packet tcpc regmap range" yes "$actual_review_packet_tcpc_regmap_range_0_95"
    assert_eq "$name review packet power fields" yes "$actual_review_packet_power_refresh_fields_present"
    assert_eq "$name review packet regulator class" no "$actual_review_packet_regulator_class_present"
    assert_eq "$name review packet tcpm uevent" no "$actual_review_packet_tcpm_power_uevent_present"
    assert_eq "$name green 018 summary source" reviewed_summary_fallback "$actual_green_018_summary_source"
    assert_eq "$name green 018 latest review present" no "$actual_green_018_latest_review_present"
    assert_eq "$name green 018 latest result" DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE "$actual_green_018_latest_result"
    assert_uint "$name green 018 latest age" "$actual_green_018_latest_age_seconds"
    assert_eq "$name green 018 latest stale" yes "$actual_green_018_latest_stale"
    assert_eq "$name green 018 latest stale threshold" 900 "$actual_green_018_latest_stale_threshold"
    assert_eq "$name green 018 latest probe sha" 45fb85ce18312f71698f6ed270f80d42f49da08575038f0cd05a530366ee10a4 "$actual_green_018_latest_probe_sha"
    assert_eq "$name green 018 review current" no "$actual_green_018_review_current"
    assert_eq "$name green 018 review freshness" STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$actual_green_018_review_freshness_result"
    assert_eq "$name green 018 review next result" READY_POWER_TCPCI_CHAIN_FIX "$actual_green_018_review_next_result"
    assert_eq "$name green 018 review next candidate" pixel_power_supply_regulator_bind_followup "$actual_green_018_review_next_candidate"
    assert_eq "$name green 018 review phone authorization" no "$actual_green_018_review_phone_run_authorized"
    assert_eq "$name green 018 effective chain hint" generic_deferred_probe "$actual_green_018_effective_chain_hint"
    assert_eq "$name green 018 effective chain hint status" generic "$actual_green_018_effective_chain_hint_status"
    if [ -n "$expected_gap" ]; then
        assert_contains "$name gaps" "$expected_gap" "$actual_gaps"
    fi

    echo "PASS $name status=$actual_status gaps=$actual_gap_count"
}

run_direct_d6_next_step_case() {
    local name=direct_d6_next_step
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local mustang_summary="$case_dir/mustang-summary.txt"
    local baseline_dir="$case_dir/build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    write_split_fixture "$baseline_dir" expose-pixel-d4-017
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    write_mustang_summary "$mustang_summary" "$FUTURE" P-MUSTANG

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY="$mustang_summary" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name wakeup freshness" NOT_CHECKED_NO_LOCAL_MIRROR "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
    assert_eq "$name wakeup remote next" missing "$(summary_value mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step "$status_file")"
    assert_eq "$name direct next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_minimum_next_step "$status_file")"
    assert_eq "$name effective authority" p_mustang_intake "$(summary_value d6_audit_effective_authority "$status_file")"
    assert_eq "$name effective next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_effective_minimum_next_step "$status_file")"

    echo "PASS $name next=$(summary_value d6_audit_effective_minimum_next_step "$status_file")"
}

run_authoritative_wakeup_fallback_case() {
    local name=authoritative_wakeup_fallback
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local mustang_summary="$case_dir/mustang-summary.txt"
    local baseline_dir="$case_dir/build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    write_split_fixture "$baseline_dir" expose-pixel-d4-017
    write_current_authoritative_wakeup_packet "$case_dir/build" fixture-source-ref
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    write_mustang_summary "$mustang_summary" "$FUTURE" P-MUSTANG

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY="$mustang_summary" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name summary source" authoritative_packet_fallback "$(summary_value mustang_018_build_machine_wakeup_summary_source "$status_file")"
    assert_eq "$name summary kind" authoritative_packet "$(summary_value mustang_018_build_machine_wakeup_summary_kind "$status_file")"
    assert_eq "$name wakeup freshness" CURRENT "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
    assert_eq "$name wakeup rootfs source" "$ROOTFS_SOURCE_REF" "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$status_file")"
    assert_eq "$name wakeup rootfs doc" "$ROOTFS_DOC_PATH" "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$status_file")"
    assert_eq "$name wakeup rootfs source match" yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$status_file")"
    assert_eq "$name wakeup rootfs doc match" yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$status_file")"
    assert_eq "$name wrapper source ref" not_applicable_authoritative_packet "$(summary_value mustang_018_build_machine_wakeup_wrapper_source_ref "$status_file")"
    assert_eq "$name remote source ref" fixture-source-ref "$(summary_value mustang_018_build_machine_wakeup_remote_source_ref "$status_file")"
    assert_eq "$name wakeup remote d6 result" FAIL_D6_INCOMPLETE "$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_result "$status_file")"
    assert_eq "$name wakeup remote d6 source ref" fixture-source-ref "$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref "$status_file")"
    assert_eq "$name wakeup remote d6 source ref status" fixture "$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_source_ref_status "$status_file")"
    assert_eq "$name wakeup remote d6 passes" 6 "$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_pass_count "$status_file")"
    assert_eq "$name wakeup remote next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value mustang_018_build_machine_wakeup_remote_d6_audit_minimum_next_step "$status_file")"
    assert_eq "$name wakeup remote other lane" P-GREEN "$(summary_value mustang_018_build_machine_wakeup_remote_other_lane_claim_holders "$status_file")"
    assert_eq "$name wakeup remote blocker reason" blocked_by_other_lane_claims_or_locks "$(summary_value mustang_018_build_machine_wakeup_remote_blocker_reason "$status_file")"
    assert_eq "$name wakeup remote safe action" keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value mustang_018_build_machine_wakeup_remote_safe_unattended_action "$status_file")"
    assert_eq "$name wakeup remote green lane" BLOCKED_TARGET_ABSENT "$(summary_value mustang_018_build_machine_wakeup_remote_green_lane_status "$status_file")"
    assert_eq "$name wakeup remote green stale" yes "$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_latest_stale "$status_file")"
    assert_eq "$name wakeup remote green review" STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value mustang_018_build_machine_wakeup_remote_green_module_bind_audit_018_review_freshness_result "$status_file")"
    assert_eq "$name effective next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_effective_minimum_next_step "$status_file")"

    echo "PASS $name source=authoritative_packet_fallback"
}

run_stale_wakeup_wrapper_next_step_case() {
    local name=stale_wakeup_wrapper_next_step
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local mustang_summary="$case_dir/mustang-summary.txt"
    local baseline_dir="$case_dir/build/firmware/pixel-10-pro-xl/probe-evidence/20260504T000514Z"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    write_split_fixture "$baseline_dir" expose-pixel-d4-017
    write_current_wakeup_wrapper "$case_dir/build" stale-source-ref review_remaining_d6_gaps
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    write_mustang_summary "$mustang_summary" "$FUTURE" P-MUSTANG

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_MODULE_BIND_AUDIT_018_SUMMARY="$mustang_summary" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name wakeup freshness" STALE_OR_INCOMPLETE "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
    assert_eq "$name wakeup remote next" review_remaining_d6_gaps "$(summary_value mustang_018_build_machine_wakeup_remote_d6_gap_minimum_next_step "$status_file")"
    assert_eq "$name direct next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_minimum_next_step "$status_file")"
    assert_eq "$name effective authority" p_mustang_intake "$(summary_value d6_audit_effective_authority "$status_file")"
    assert_eq "$name effective next" attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value d6_audit_effective_minimum_next_step "$status_file")"

    echo "PASS $name next=$(summary_value d6_audit_effective_minimum_next_step "$status_file")"
}

run_wrapper_selection_case() {
    local name=local_wrapper_previous
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local raw_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20990101T000000Z"
    local wrapper_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20990101T000100Z"
    local raw_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/latest"
    local wrapper_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/latest"
    local base_summary="$case_dir/base-summary.txt"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    mkdir -p "$raw_dir" "$wrapper_dir"
    write_current_wakeup_wrapper "$case_dir/build" fixture-source-ref
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    {
        echo "result=BLOCKED_GATES_INCOMPLETE"
        echo "gate_gap_count=5"
    } >"$raw_dir/summary.txt"
    write_mustang_summary "$base_summary" "$FUTURE" P-MUSTANG
    {
        echo "result=BLOCKED_REMOTE_ATTENDED_PREFLIGHT"
        sed 's/^/previous_wrapper_/' "$base_summary"
    } >"$wrapper_dir/summary.txt"
    ln -sfn "$(basename "$raw_dir")" "$raw_latest"
    ln -sfn "$(basename "$wrapper_dir")" "$wrapper_latest"

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name summary source" local_attended_remote_wrapper "$(summary_value mustang_018_summary_source "$status_file")"
    assert_eq "$name result" DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE "$(summary_value mustang_018_result "$status_file")"
    assert_eq "$name gate count" 0 "$(summary_value mustang_018_gate_gap_count "$status_file")"
    assert_eq "$name preflight" READY_FOR_018_ATTENDED_EXECUTE "$(summary_value mustang_018_attended_preflight_status "$status_file")"
    assert_eq "$name lock" P-MUSTANG "$(summary_value mustang_018_lock_pixel-destructive-write_lane "$status_file")"
    assert_eq "$name wakeup freshness" CURRENT "$(summary_value mustang_018_build_machine_wakeup_freshness_result "$status_file")"
    assert_eq "$name wakeup rootfs source" "$ROOTFS_SOURCE_REF" "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_source_ref "$status_file")"
    assert_eq "$name wakeup rootfs doc" "$ROOTFS_DOC_PATH" "$(summary_value mustang_018_build_machine_wakeup_expected_rootfs_doc_path "$status_file")"
    assert_eq "$name wakeup rootfs source match" yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_source_ref_matches "$status_file")"
    assert_eq "$name wakeup rootfs doc match" yes "$(summary_value mustang_018_build_machine_wakeup_remote_d6_rootfs_expected_doc_path_matches "$status_file")"
    assert_eq "$name lane status" READY_FOR_P_MUSTANG_018_ATTENDED_EXECUTE "$(summary_value lane_status "$status_file")"

    echo "PASS $name source=local_attended_remote_wrapper"
}

run_dryrun_wrapper_selection_case() {
    local name=local_wrapper_dryrun_remote
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local raw_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20990101T000000Z"
    local wrapper_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20990101T000200Z"
    local raw_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/latest"
    local wrapper_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/latest"
    local base_summary="$case_dir/base-summary.txt"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    mkdir -p "$raw_dir" "$wrapper_dir"
    write_current_wakeup_wrapper "$case_dir/build" fixture-source-ref
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    {
        echo "source_ref=old-summary-ref"
        echo "source_ref_status=fixture"
        echo "result=BLOCKED_GATES_INCOMPLETE"
        echo "gate_gap_count=5"
    } >"$raw_dir/summary.txt"
    write_mustang_summary "$base_summary" "$FUTURE" P-MUSTANG
    {
        echo "result=DRY_RUN_COMPLETE"
        sed 's/^/remote_/' "$base_summary"
    } >"$wrapper_dir/summary.txt"
    ln -sfn "$(basename "$raw_dir")" "$raw_latest"
    ln -sfn "$(basename "$wrapper_dir")" "$wrapper_latest"

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name summary source" local_attended_remote_wrapper "$(summary_value mustang_018_summary_source "$status_file")"
    assert_eq "$name result" DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE "$(summary_value mustang_018_result "$status_file")"
    assert_eq "$name gate count" 0 "$(summary_value mustang_018_gate_gap_count "$status_file")"
    assert_eq "$name summary source ref" fixture-source-ref "$(summary_value mustang_018_summary_source_ref "$status_file")"
    assert_eq "$name source ref match" yes "$(summary_value mustang_018_summary_source_ref_matches "$status_file")"
    assert_eq "$name preflight" READY_FOR_018_ATTENDED_EXECUTE "$(summary_value mustang_018_attended_preflight_status "$status_file")"
    assert_eq "$name lane status" READY_FOR_P_MUSTANG_018_ATTENDED_EXECUTE "$(summary_value lane_status "$status_file")"

    echo "PASS $name source=local_attended_remote_wrapper"
}

run_raw_current_over_stale_wrapper_case() {
    local name=raw_current_over_stale_wrapper
    local case_dir="$TMP_ROOT/$name"
    local board="$case_dir/board.md"
    local lock_root="$case_dir/locks"
    local raw_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/20990101T000000Z"
    local wrapper_dir="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/20990101T000300Z"
    local raw_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-runs/latest"
    local wrapper_latest="$case_dir/build/firmware/pixel-10-pro-xl/p-mustang-module-bind-audit-018-attended-local/latest"
    local stale_summary="$case_dir/stale-summary.txt"
    local status_file="$case_dir/status.txt"
    local log_file="$case_dir/stdout.log"
    local rc=0

    mkdir -p "$raw_dir" "$wrapper_dir"
    write_current_wakeup_wrapper "$case_dir/build" fixture-source-ref
    write_board "$board" available-attended-window "$FUTURE"
    write_lock "$lock_root" build-machine-adb-server P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-fastboot P-MUSTANG fixture-source-ref
    write_lock "$lock_root" build-machine-usb-p-mustang P-MUSTANG fixture-source-ref
    write_lock "$lock_root" pixel-destructive-write P-MUSTANG fixture-source-ref
    write_mustang_summary "$raw_dir/summary.txt" "$FUTURE" P-MUSTANG fixture-source-ref fixture-source-ref
    write_mustang_summary "$stale_summary" "$FUTURE" P-MUSTANG fixture-source-ref old-wrapper-source-ref
    {
        echo "result=DRY_RUN_COMPLETE"
        sed 's/^/remote_/' "$stale_summary"
    } >"$wrapper_dir/summary.txt"
    ln -sfn "$(basename "$raw_dir")" "$raw_latest"
    ln -sfn "$(basename "$wrapper_dir")" "$wrapper_latest"

    set +e
    BOARD_FILE="$board" \
        LOCK_ROOT="$lock_root" \
        EXPOSE_BUILD_ROOT="$case_dir/build" \
        P_GREEN_SUPERVISOR_PROGRESS="$TMP_ROOT/green-progress.txt" \
        P_GREEN_SUPERVISOR_SUMMARY="$TMP_ROOT/green-summary.txt" \
        P_GREEN_MAX77759_REVIEW_LOG="$REPO_ROOT/docs/d6-fleet/runs/20260504T081457Z-p-mustang-green-max77759-review-gate.md" \
        P_MUSTANG_STATUS_SOURCE_REF=fixture-source-ref \
        P_MUSTANG_EXPECTED_ROOTFS_SOURCE_REF="$ROOTFS_SOURCE_REF" \
        P_MUSTANG_EXPECTED_ROOTFS_DOC_PATH="$ROOTFS_DOC_PATH" \
        "$REPO_ROOT/scripts/check-p-mustang-lane-status.sh" --status-file "$status_file" >"$log_file" 2>&1
    rc=$?
    set -e

    if [ "$rc" -ne 0 ] && [ "$rc" -ne 1 ] && [ "$rc" -ne 3 ]; then
        echo "FAIL $name: unexpected checker rc $rc" >&2
        cat "$log_file" >&2
        exit 1
    fi

    assert_eq "$name summary source" raw "$(summary_value mustang_018_summary_source "$status_file")"
    assert_eq "$name result" DRY_RUN_READY_FOR_CLAIMED_ATTENDED_EXECUTE "$(summary_value mustang_018_result "$status_file")"
    assert_eq "$name summary source ref" fixture-source-ref "$(summary_value mustang_018_summary_source_ref "$status_file")"
    assert_eq "$name source ref match" yes "$(summary_value mustang_018_summary_source_ref_matches "$status_file")"
    assert_eq "$name preflight" READY_FOR_018_ATTENDED_EXECUTE "$(summary_value mustang_018_attended_preflight_status "$status_file")"

    echo "PASS $name source=raw"
}

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-018-preflight-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT
mkdir -p "$TMP_ROOT/build" "$TMP_ROOT/logs"
write_green_fixtures "$TMP_ROOT"
write_current_wakeup_wrapper "$TMP_ROOT/build" fixture-source-ref
CLAIM_PLAN="$TMP_ROOT/claim-plan.txt"
"$REPO_ROOT/scripts/print-p-mustang-018-claim-plan.sh" \
    --since 2026-05-04T14:00:00Z \
    --minutes 45 \
    --lock-root "$TMP_ROOT/locks" \
    >"$CLAIM_PLAN"
EXPECTED_BOARD_RESOURCES="$(summary_value required_board_resources "$CLAIM_PLAN")"
EXPECTED_LOCK_RESOURCES="$(summary_value required_lock_resources "$CLAIM_PLAN")"
EXPECTED_EXECUTE_COMMAND="$(summary_value execute_command "$CLAIM_PLAN")"
EXPECTED_PREFLIGHT_READY_CHECK="$(summary_value preflight_ready_check "$CLAIM_PLAN")"

FUTURE="$(future_utc)"
PAST="$(past_utc)"

run_case ready available-attended-window "$FUTURE" P-MUSTANG READY_FOR_018_ATTENDED_EXECUTE 0
run_case operator_unavailable unavailable-asleep-no-attended-runs "$FUTURE" P-MUSTANG BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING 1 operator_unavailable
run_case operator_unavailable_other_lane_lock unavailable-asleep-no-attended-runs "$FUTURE" \
    P-GREEN BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING 2 lock_pixel-destructive-write_lane_P-GREEN \
    fixture-source-ref fixture-source-ref BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
run_case missing_lock available-attended-window "$FUTURE" missing BLOCKED_018_CLAIMS_OR_LOCKS 1 lock_pixel-destructive-write_lane_missing
run_case other_lane_lock available-attended-window "$FUTURE" P-GREEN BLOCKED_018_CLAIMS_OR_LOCKS 1 lock_pixel-destructive-write_lane_P-GREEN fixture-source-ref fixture-source-ref BLOCKED_P_MUSTANG_018_OTHER_LANE_CLAIMS_OR_LOCKS
run_case source_ref_mismatch available-attended-window "$FUTURE" P-MUSTANG BLOCKED_018_CLAIMS_OR_LOCKS 1 lock_pixel-destructive-write_source_ref_mismatch old-source-ref
run_case summary_source_ref_mismatch available-attended-window "$FUTURE" P-MUSTANG BLOCKED_018_GATES 1 018_summary_source_ref_mismatch fixture-source-ref old-summary-source-ref BLOCKED_P_MUSTANG_018_GATES
run_case expired_claim available-attended-window "$PAST" P-MUSTANG BLOCKED_018_CLAIMS_OR_LOCKS 10 lock_build-machine-adb-server_expired
run_direct_d6_next_step_case
run_authoritative_wakeup_fallback_case
run_stale_wakeup_wrapper_next_step_case
run_wrapper_selection_case
run_dryrun_wrapper_selection_case
run_raw_current_over_stale_wrapper_case
