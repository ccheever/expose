#!/bin/bash
# Expose OS - fixture test for the P-MUSTANG build-machine wake-up packet wrapper.
# @ref LLP 0134#p-mustang - the Mac-side packet mirror must remain no-device and claim-free.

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

TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/p-mustang-build-machine-wakeup-test.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

FAKE_SSH="$TMP_ROOT/fake-ssh.sh"
FAKE_SCP="$TMP_ROOT/fake-scp.sh"
STATUS_CHECKER="$TMP_ROOT/status-checker.sh"
CANDIDATE_SCAN="$TMP_ROOT/candidate-scan.sh"
REMOTE_OUTPUT_ROOT="$TMP_ROOT/remote-packets"
LOCAL_OUTPUT_ROOT="$TMP_ROOT/local-packets"
STDOUT="$TMP_ROOT/stdout.txt"
STDERR="$TMP_ROOT/stderr.txt"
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

cat >"$FAKE_SSH" <<'EOF'
#!/bin/bash
set -euo pipefail
[ "$#" -eq 2 ] || { echo "fake ssh expected host and command" >&2; exit 2; }
host="$1"
cmd="$2"
[ "$host" = fake-build ] || { echo "unexpected host: $host" >&2; exit 2; }
sh -c "$cmd"
EOF
chmod +x "$FAKE_SSH"

cat >"$FAKE_SCP" <<'EOF'
#!/bin/bash
set -euo pipefail
[ "$#" -eq 3 ] || { echo "fake scp expected -r source dest" >&2; exit 2; }
[ "$1" = -r ] || { echo "fake scp expected -r" >&2; exit 2; }
source="${2#*:}"
dest="$3"
mkdir -p "$dest"
cp -R "$source" "$dest/"
EOF
chmod +x "$FAKE_SCP"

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
status_sidecar_base="$status_file"
case "$status_sidecar_base" in
    *.txt) status_sidecar_base="${status_sidecar_base%.txt}" ;;
esac
d6_audit_sidecar="$status_sidecar_base-d6-audit.txt"
cp "$fixture_d6_audit_log" "$d6_audit_sidecar"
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
d6_audit_log=$d6_audit_sidecar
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
P_MUSTANG_WAKEUP_PACKET_STAMP=20990101T010101Z \
P_MUSTANG_WRAPPER_SOURCE_REF=fixture-wrapper-source-ref \
P_MUSTANG_PACKET_NOW_UTC=2099-01-01T01:15:00Z \
P_MUSTANG_PACKET_SSH_COMMAND="$FAKE_SSH" \
P_MUSTANG_PACKET_SCP_COMMAND="$FAKE_SCP" \
P_MUSTANG_FIXTURE_D6_AUDIT_LOG="$FIXTURE_D6_AUDIT_LOG" \
P_MUSTANG_CLAIM_PLAN_SOURCE_REF=fixture-current-source-ref \
D6_DELIVERABLES="$D6_DELIVERABLES" \
D6_EVIDENCE_PATHS="$D6_EVIDENCE_PATHS" \
D6_CHECKLIST_ITEMS="$D6_CHECKLIST_ITEMS" \
    "$REPO_ROOT/scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh" \
    --build-host fake-build \
    --remote-repo "$REPO_ROOT" \
    --remote-build-root "$TMP_ROOT/remote-build" \
    --remote-output-root "$REMOTE_OUTPUT_ROOT" \
    --local-output-root "$LOCAL_OUTPUT_ROOT" \
    --remote-status-checker "$STATUS_CHECKER" \
    --remote-candidate-scan "$CANDIDATE_SCAN" \
    --since 2099-01-01T01:01:01Z \
    --minutes 30 \
    >"$STDOUT" 2>"$STDERR"
rc=$?
set -e

WRAPPER="$LOCAL_OUTPUT_ROOT/20990101T010101Z/local-wrapper-summary.txt"
PACKET="$LOCAL_OUTPUT_ROOT/20990101T010101Z/summary.txt"
HANDOFF="$LOCAL_OUTPUT_ROOT/20990101T010101Z/operator-handoff.md"

assert_eq wrapper_rc 3 "$rc"
assert_eq wrapper_result REMOTE_PACKET_BLOCKED "$(summary_value wrapper_result "$WRAPPER")"
assert_eq phone no "$(summary_value phone_run_authorized "$WRAPPER")"
assert_eq touches no "$(summary_value touches_phone "$WRAPPER")"
assert_eq board no "$(summary_value mutates_board "$WRAPPER")"
assert_eq locks no "$(summary_value mutates_locks "$WRAPPER")"
assert_eq wrapper_ref fixture-wrapper-source-ref "$(summary_value wrapper_source_ref "$WRAPPER")"
assert_eq wrapper_ref_status env_override "$(summary_value wrapper_source_ref_status "$WRAPPER")"
assert_eq sync_remote no "$(summary_value sync_remote "$WRAPPER")"
assert_eq freshness_command "./scripts/check-p-mustang-018-wakeup-packet-current.sh --summary $WRAPPER" "$(summary_value local_freshness_check_command "$WRAPPER")"
assert_eq local_d6_log "$LOCAL_OUTPUT_ROOT/20990101T010101Z/status-d6-audit.txt" "$(summary_value local_d6_audit_log "$WRAPPER")"
assert_eq local_d6_gap_file "$LOCAL_OUTPUT_ROOT/20990101T010101Z/d6-audit-gaps.txt" "$(summary_value local_d6_audit_gap_file "$WRAPPER")"
assert_eq local_d6_gap_summary_file "$LOCAL_OUTPUT_ROOT/20990101T010101Z/d6-audit-gap-summary.txt" "$(summary_value local_d6_audit_gap_summary_file "$WRAPPER")"
assert_eq local_candidate_scan "$LOCAL_OUTPUT_ROOT/20990101T010101Z/retained-candidate-scan.txt" "$(summary_value local_candidate_scan_file "$WRAPPER")"
assert_eq remote_rc 3 "$(summary_value remote_exit_code "$WRAPPER")"
assert_eq download_rc 0 "$(summary_value download_exit_code "$WRAPPER")"
assert_eq packet_result BLOCKED_OPERATOR_OR_CLAIMS "$(summary_value remote_packet_result "$WRAPPER")"
assert_eq remote_lane BLOCKED_OPERATOR_UNAVAILABLE_018_READY "$(summary_value remote_lane_status "$WRAPPER")"
assert_eq source_ref fixture-current-source-ref "$(summary_value remote_mustang_018_source_ref "$WRAPPER")"
assert_eq wakeup_cmd "./scripts/prepare-p-mustang-018-wakeup-packet.sh" "$(summary_value remote_mustang_018_wakeup_packet_command "$WRAPPER")"
assert_eq build_machine_wakeup_cmd "./scripts/prepare-p-mustang-018-build-machine-wakeup-packet.sh --sync-remote" "$(summary_value remote_mustang_018_build_machine_wakeup_packet_command "$WRAPPER")"
assert_eq remote_claim_since 2099-01-01T01:01:01Z "$(summary_value remote_claim_plan_since_utc "$WRAPPER")"
assert_eq remote_claim_expires 2099-01-01T01:31:01Z "$(summary_value remote_claim_plan_expires_utc "$WRAPPER")"
assert_eq remote_claim_now 2099-01-01T01:01:01Z "$(summary_value remote_claim_plan_now_utc "$WRAPPER")"
assert_eq remote_claim_expiry active "$(summary_value remote_claim_plan_expiry_status "$WRAPPER")"
assert_eq remote_claim_evidence "$CLAIM_EVIDENCE" "$(summary_value remote_claim_plan_evidence "$WRAPPER")"
assert_eq remote_claim_evidence_status present "$(summary_value remote_claim_plan_evidence_status "$WRAPPER")"
assert_eq remote_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value remote_mustang_018_attended_preflight_status "$WRAPPER")"
assert_eq remote_preflight_gap_count 17 "$(summary_value remote_mustang_018_attended_preflight_gap_count "$WRAPPER")"
assert_eq remote_preflight_gaps operator_unavailable,board_operator_lane_-,board_operator_expires_missing,board_powered-hub-keyboard_lane_-,board_powered-hub-keyboard_expires_missing,board_build-machine-adb-server_lane_-,board_build-machine-adb-server_expires_missing,board_build-machine-fastboot_lane_-,board_build-machine-fastboot_expires_missing,board_build-machine-usb-p-mustang_lane_-,board_build-machine-usb-p-mustang_expires_missing,board_pixel-destructive-write_lane_-,board_pixel-destructive-write_expires_missing,lock_build-machine-adb-server_lane_missing,lock_build-machine-fastboot_lane_missing,lock_build-machine-usb-p-mustang_lane_missing,lock_pixel-destructive-write_lane_missing "$(summary_value remote_mustang_018_attended_preflight_gaps "$WRAPPER")"
assert_eq remote_effective_preflight_authority local_status "$(summary_value remote_mustang_018_attended_preflight_effective_authority "$WRAPPER")"
assert_eq remote_effective_preflight_status BLOCKED_OPERATOR_UNAVAILABLE_OR_MISSING "$(summary_value remote_mustang_018_attended_preflight_effective_status "$WRAPPER")"
assert_eq remote_effective_preflight_gap_count 17 "$(summary_value remote_mustang_018_attended_preflight_effective_gap_count "$WRAPPER")"
assert_eq remote_effective_preflight_gaps operator_unavailable,board_operator_lane_-,board_operator_expires_missing,board_powered-hub-keyboard_lane_-,board_powered-hub-keyboard_expires_missing,board_build-machine-adb-server_lane_-,board_build-machine-adb-server_expires_missing,board_build-machine-fastboot_lane_-,board_build-machine-fastboot_expires_missing,board_build-machine-usb-p-mustang_lane_-,board_build-machine-usb-p-mustang_expires_missing,board_pixel-destructive-write_lane_-,board_pixel-destructive-write_expires_missing,lock_build-machine-adb-server_lane_missing,lock_build-machine-fastboot_lane_missing,lock_build-machine-usb-p-mustang_lane_missing,lock_pixel-destructive-write_lane_missing "$(summary_value remote_mustang_018_attended_preflight_effective_gaps "$WRAPPER")"
assert_eq remote_green_018_summary /fixture/p-green-selected-summary.txt "$(summary_value remote_green_module_bind_audit_018_summary "$WRAPPER")"
assert_eq remote_green_018_summary_source latest "$(summary_value remote_green_module_bind_audit_018_summary_source "$WRAPPER")"
assert_eq remote_green_018_latest_summary /fixture/p-green-latest-summary.txt "$(summary_value remote_green_module_bind_audit_018_latest_summary "$WRAPPER")"
assert_eq remote_green_018_latest_result MODULE_BIND_AUDIT_018_RUNNING "$(summary_value remote_green_module_bind_audit_018_latest_result "$WRAPPER")"
assert_eq remote_green_018_latest_gate_gaps 0 "$(summary_value remote_green_module_bind_audit_018_latest_gate_gap_count "$WRAPPER")"
assert_eq remote_green_018_latest_age 42 "$(summary_value remote_green_module_bind_audit_018_latest_age_seconds "$WRAPPER")"
assert_eq remote_green_018_latest_stale no "$(summary_value remote_green_module_bind_audit_018_latest_stale "$WRAPPER")"
assert_eq remote_green_018_latest_stale_threshold 900 "$(summary_value remote_green_module_bind_audit_018_latest_stale_threshold_seconds "$WRAPPER")"
assert_eq remote_green_018_latest_review_present yes "$(summary_value remote_green_module_bind_audit_018_latest_review_present "$WRAPPER")"
assert_eq remote_green_018_latest_probe_expected fixture-green-expected-sha "$(summary_value remote_green_module_bind_audit_018_latest_probe_init_boot_expected_sha256 "$WRAPPER")"
assert_eq remote_green_018_latest_probe_actual fixture-green-actual-sha "$(summary_value remote_green_module_bind_audit_018_latest_probe_init_boot_actual_sha256 "$WRAPPER")"
assert_eq remote_green_018_latest_artifacts_expected fixture-green-artifacts-expected-sha "$(summary_value remote_green_module_bind_audit_018_latest_artifact_sha256s_expected_sha256 "$WRAPPER")"
assert_eq remote_green_018_latest_artifacts_actual fixture-green-artifacts-actual-sha "$(summary_value remote_green_module_bind_audit_018_latest_artifact_sha256s_actual_sha256 "$WRAPPER")"
assert_eq remote_green_018_review_current no "$(summary_value remote_green_module_bind_audit_018_review_current "$WRAPPER")"
assert_eq remote_green_018_review_freshness STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value remote_green_module_bind_audit_018_review_freshness_result "$WRAPPER")"
assert_eq remote_green_018_review_result REVIEW_REQUIRED "$(summary_value remote_green_module_bind_audit_018_review_result "$WRAPPER")"
assert_eq remote_green_018_review_verdict STALE "$(summary_value remote_green_module_bind_audit_018_review_verdict "$WRAPPER")"
assert_eq remote_green_018_review_gap_count 1 "$(summary_value remote_green_module_bind_audit_018_review_gap_count "$WRAPPER")"
assert_eq remote_green_018_review_next_result WAIT_FOR_GREEN_REVIEW "$(summary_value remote_green_module_bind_audit_018_review_next_result "$WRAPPER")"
assert_eq remote_green_018_review_next_candidate p-green-module-bind-audit-018 "$(summary_value remote_green_module_bind_audit_018_review_next_candidate "$WRAPPER")"
assert_eq remote_green_018_review_phone_authorized no "$(summary_value remote_green_module_bind_audit_018_review_phone_run_authorized "$WRAPPER")"
assert_eq remote_green_018_review_waiting_supplier no "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_active "$WRAPPER")"
assert_eq remote_green_018_review_role_switch_values missing "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_values "$WRAPPER")"
assert_eq remote_green_018_review_role_switch_active missing "$(summary_value remote_green_module_bind_audit_018_review_role_switch_waiting_supplier_active "$WRAPPER")"
assert_eq remote_green_018_review_role_switch_device_links missing "$(summary_value remote_green_module_bind_audit_018_review_role_switch_device_links "$WRAPPER")"
assert_eq remote_green_018_review_deferred_probe no "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_listed "$WRAPPER")"
assert_eq remote_green_018_review_discriminator "tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing" "$(summary_value remote_green_module_bind_audit_018_review_discriminator_summary "$WRAPPER")"
assert_eq remote_green_018_review_deferred_probe_detail none "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_detail "$WRAPPER")"
assert_eq remote_green_018_review_deferred_probe_chain_hint missing "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint "$WRAPPER")"
assert_eq remote_green_018_review_deferred_probe_chain_hint_status missing "$(summary_value remote_green_module_bind_audit_018_review_deferred_probe_chain_hint_status "$WRAPPER")"
assert_eq remote_green_018_review_waiting_supplier_paths_detail none "$(summary_value remote_green_module_bind_audit_018_review_waiting_supplier_paths_detail "$WRAPPER")"
assert_eq remote_green_018_review_dp_altmode_detail missing "$(summary_value remote_green_module_bind_audit_018_review_dp_altmode_detail "$WRAPPER")"
assert_eq remote_green_018_effective_authority local_status_review "$(summary_value remote_green_module_bind_audit_018_review_effective_authority "$WRAPPER")"
assert_eq remote_green_018_effective_freshness STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY "$(summary_value remote_green_module_bind_audit_018_review_effective_freshness_result "$WRAPPER")"
assert_eq remote_green_018_effective_next_result WAIT_FOR_GREEN_REVIEW "$(summary_value remote_green_module_bind_audit_018_review_effective_next_result "$WRAPPER")"
assert_eq remote_green_018_effective_next_candidate p-green-module-bind-audit-018 "$(summary_value remote_green_module_bind_audit_018_review_effective_next_candidate "$WRAPPER")"
assert_eq remote_green_018_effective_phone_authorized no "$(summary_value remote_green_module_bind_audit_018_review_effective_phone_run_authorized "$WRAPPER")"
assert_eq remote_green_018_effective_role_switch_values missing "$(summary_value remote_green_module_bind_audit_018_review_effective_role_switch_waiting_supplier_values "$WRAPPER")"
assert_eq remote_green_018_effective_deferred_probe no "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_listed "$WRAPPER")"
assert_eq remote_green_018_effective_discriminator "tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing" "$(summary_value remote_green_module_bind_audit_018_review_effective_discriminator_summary "$WRAPPER")"
assert_eq remote_green_018_effective_deferred_probe_detail none "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_detail "$WRAPPER")"
assert_eq remote_green_018_effective_deferred_probe_chain_hint missing "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint "$WRAPPER")"
assert_eq remote_green_018_effective_deferred_probe_chain_hint_status missing "$(summary_value remote_green_module_bind_audit_018_review_effective_deferred_probe_chain_hint_status "$WRAPPER")"
assert_eq remote_green_018_effective_waiting_supplier_paths_detail none "$(summary_value remote_green_module_bind_audit_018_review_effective_waiting_supplier_paths_detail "$WRAPPER")"
assert_eq remote_green_018_effective_dp_altmode_detail missing "$(summary_value remote_green_module_bind_audit_018_review_effective_dp_altmode_detail "$WRAPPER")"
assert_eq remote_role_switch_values yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_values "$WRAPPER")"
assert_eq remote_role_switch_active yes "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_active "$WRAPPER")"
assert_eq remote_role_switch_device_links yes "$(summary_value remote_mustang_018_review_packet_role_switch_device_links "$WRAPPER")"
assert_eq remote_deferred_probe_detail pmustang-kmsg-defer:goog_usb_role_sw "$(summary_value remote_mustang_018_review_packet_deferred_probe_detail "$WRAPPER")"
assert_eq remote_deferred_probe_chain_hint pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint "$WRAPPER")"
assert_eq remote_deferred_probe_chain_hint_status match "$(summary_value remote_mustang_018_review_packet_deferred_probe_chain_hint_status "$WRAPPER")"
assert_eq remote_waiting_supplier_paths none "$(summary_value remote_mustang_018_review_packet_waiting_supplier_paths_detail "$WRAPPER")"
assert_eq remote_role_switch_detail role-t8:WAITING_FOR_SUPPLIER "$(summary_value remote_mustang_018_review_packet_role_switch_waiting_supplier_detail "$WRAPPER")"
assert_eq remote_device_link_detail 'consumer:c450000.usb3->supplier:c410000.usb_phy' "$(summary_value remote_mustang_018_review_packet_device_link_detail "$WRAPPER")"
assert_eq remote_dp_altmode_detail "mode1-active-t8:yes; dp-enabled-t8:N" "$(summary_value remote_mustang_018_review_packet_dp_altmode_detail "$WRAPPER")"
assert_eq d6_result FAIL_D6_INCOMPLETE "$(summary_value remote_d6_audit_result "$WRAPPER")"
assert_eq d6_rootfs_bundle /fixture/p-mustang-rootfs "$(summary_value remote_d6_rootfs_bundle "$WRAPPER")"
assert_eq d6_rootfs_source fixture-rootfs-source-ref "$(summary_value remote_d6_rootfs_expected_source_ref "$WRAPPER")"
assert_eq d6_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value remote_d6_rootfs_expected_doc_path "$WRAPPER")"
assert_eq d6_source_ref fixture-current-source-ref "$(summary_value remote_d6_audit_source_ref "$WRAPPER")"
assert_eq d6_source_ref_status fixture "$(summary_value remote_d6_audit_source_ref_status "$WRAPPER")"
assert_eq d6_passes 6 "$(summary_value remote_d6_audit_pass_count "$WRAPPER")"
assert_eq d6_gaps 25 "$(summary_value remote_d6_audit_gap_count "$WRAPPER")"
assert_eq d6_gap_keys manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value remote_d6_audit_gap_keys "$WRAPPER")"
assert_eq d6_audit_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value remote_d6_audit_minimum_next_step "$WRAPPER")"
assert_eq d6_objective porcelain_single_device_d6 "$(summary_value remote_d6_objective "$WRAPPER")"
assert_eq d6_deliverables "$D6_DELIVERABLES" "$(summary_value remote_d6_required_deliverables "$WRAPPER")"
assert_eq d6_evidence_paths "$D6_EVIDENCE_PATHS" "$(summary_value remote_d6_required_evidence_paths "$WRAPPER")"
assert_eq d6_missing manifest:keyboard_shell_input,rootfs_write_readback "$(summary_value remote_d6_completion_missing_requirements "$WRAPPER")"
assert_eq d6_completion FAIL "$(summary_value remote_d6_completion_audit_status "$WRAPPER")"
assert_eq d6_checklist_items "$D6_CHECKLIST_ITEMS" "$(summary_value remote_d6_prompt_to_artifact_checklist_items "$WRAPPER")"
assert_eq d6_checklist_lane_identity PASS "$(summary_value remote_d6_checklist_lane_identity_status "$WRAPPER")"
assert_eq d6_checklist_rootfs_bundle PASS "$(summary_value remote_d6_checklist_rootfs_bundle_review_status "$WRAPPER")"
assert_eq d6_checklist_keyboard GAP "$(summary_value remote_d6_checklist_keyboard_shell_input_status "$WRAPPER")"
assert_eq d6_checklist_power_cycle GAP "$(summary_value remote_d6_checklist_power_cycle_persistence_status "$WRAPPER")"
assert_eq d6_log "$REMOTE_OUTPUT_ROOT/20990101T010101Z/status-d6-audit.txt" "$(summary_value remote_d6_audit_log "$WRAPPER")"
assert_eq d6_gap_summary BLOCKED_D6_INCOMPLETE "$(summary_value remote_d6_gap_summary_result "$WRAPPER")"
assert_eq d6_gap_next attended_018_module_bind_audit_before_rootfs_persistence "$(summary_value remote_d6_gap_minimum_next_step "$WRAPPER")"
assert_eq candidate_scan NO_READY_CANDIDATES "$(summary_value remote_candidate_scan_result "$WRAPPER")"
assert_eq candidate_scan_scanned 2 "$(summary_value remote_candidate_scan_scanned "$WRAPPER")"
assert_eq candidate_scan_ready 0 "$(summary_value remote_candidate_scan_ready "$WRAPPER")"
assert_eq candidate_scan_malformed 0 "$(summary_value remote_candidate_scan_malformed "$WRAPPER")"
assert_eq other_lane_holders none "$(summary_value remote_other_lane_claim_holders "$WRAPPER")"
assert_eq remote_blocker_reason blocked_by_operator_unavailable_or_missing "$(summary_value remote_blocker_reason "$WRAPPER")"
assert_eq remote_safe_unattended_action keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet "$(summary_value remote_safe_unattended_action "$WRAPPER")"
assert_eq remote_green_lane_status BLOCKED_TARGET_ABSENT "$(summary_value remote_green_lane_status "$WRAPPER")"
assert_eq remote_green_next_operator_action connect_green_to_build_machine_or_enter_bootloader "$(summary_value remote_green_next_operator_action "$WRAPPER")"
assert_eq freshness_rc 3 "$(summary_value local_freshness_check_exit_code "$WRAPPER")"
assert_eq freshness_result STALE_OR_INCOMPLETE "$(summary_value local_packet_freshness_result "$WRAPPER")"
assert_eq freshness_gaps remote_source_ref_mismatch,sync_remote_not_yes,remote_d6_rootfs_expected_source_ref_mismatch "$(summary_value local_packet_freshness_gaps "$WRAPPER")"
assert_eq freshness_rootfs_source_match no "$(summary_value local_packet_remote_d6_rootfs_expected_source_ref_matches "$WRAPPER")"
assert_eq freshness_rootfs_doc_match yes "$(summary_value local_packet_remote_d6_rootfs_expected_doc_path_matches "$WRAPPER")"
assert_eq freshness_rootfs_doc docs/pixel-rootfs-target-decision.md "$(summary_value local_packet_expected_rootfs_doc_path "$WRAPPER")"
[ "$(summary_value local_packet_expected_rootfs_source_ref "$WRAPPER")" != missing ] || { echo "FAIL freshness_rootfs_source missing" >&2; exit 1; }

[ -f "$PACKET" ] || { echo "FAIL packet summary missing" >&2; exit 1; }
[ -f "$HANDOFF" ] || { echo "FAIL handoff missing" >&2; exit 1; }
[ -f "$LOCAL_OUTPUT_ROOT/20990101T010101Z/freshness-check.txt" ] || { echo "FAIL freshness check missing" >&2; exit 1; }
[ -f "$LOCAL_OUTPUT_ROOT/20990101T010101Z/status-d6-audit.txt" ] || { echo "FAIL local D6 audit sidecar missing" >&2; exit 1; }
[ -f "$LOCAL_OUTPUT_ROOT/20990101T010101Z/d6-audit-gaps.txt" ] || { echo "FAIL D6 gap file missing" >&2; exit 1; }
[ -f "$LOCAL_OUTPUT_ROOT/20990101T010101Z/d6-audit-gap-summary.txt" ] || { echo "FAIL D6 gap summary missing" >&2; exit 1; }
[ -f "$LOCAL_OUTPUT_ROOT/20990101T010101Z/retained-candidate-scan.txt" ] || { echo "FAIL local retained candidate scan missing" >&2; exit 1; }
[ "$(readlink "$LOCAL_OUTPUT_ROOT/latest")" = 20990101T010101Z ] || { echo "FAIL latest symlink" >&2; exit 1; }

assert_file_contains stdout_wrapper "local_wrapper_summary=$WRAPPER" "$STDOUT"
assert_file_contains stdout_freshness "local_packet_freshness_result=STALE_OR_INCOMPLETE" "$STDOUT"
assert_file_contains packet_status "packet_result=BLOCKED_OPERATOR_OR_CLAIMS" "$PACKET"
assert_file_contains packet_d6_gap_summary "d6_gap_summary_result=BLOCKED_D6_INCOMPLETE" "$PACKET"
assert_file_contains packet_d6_rootfs "d6_rootfs_expected_source_ref=fixture-rootfs-source-ref" "$PACKET"
assert_file_contains packet_d6_gap_unknown "d6_gap_unknown_keys=none" "$PACKET"
assert_file_contains packet_green_latest "green_module_bind_audit_018_latest_stale=no" "$PACKET"
assert_file_contains packet_green_review "green_module_bind_audit_018_review_freshness_result=STALE_NEWER_UNREVIEWED_GREEN_018_SUMMARY" "$PACKET"
assert_file_contains packet_green_role_switch "green_module_bind_audit_018_review_role_switch_waiting_supplier_values=missing" "$PACKET"
assert_file_contains packet_green_discriminator "green_module_bind_audit_018_review_discriminator_summary=tcpm_mux_host:missing,tcpm_pd_traffic:missing,tcpm_usb_comm_false:missing,tcpm_usb_comm_true:missing,tcpc_regmap:missing,tcpc_regmap_0_95:missing,deferred_probe:no,dp_altmode:missing,power_refresh:missing" "$PACKET"
assert_file_contains packet_role_switch "mustang_018_review_packet_effective_role_switch_waiting_supplier_values=yes" "$PACKET"
assert_file_contains packet_deferred_chain "mustang_018_review_packet_deferred_probe_chain_hint=pixel_eusb_role_sw_max77759_dwc3_drd_sw_deferred_probe" "$PACKET"
assert_file_contains packet_green_lane "green_lane_status=BLOCKED_TARGET_ABSENT" "$PACKET"
assert_file_contains packet_blocker_reason "blocker_reason=blocked_by_operator_unavailable_or_missing" "$PACKET"
assert_file_contains packet_safe_action "safe_unattended_action=keep_porcelain_stock_refresh_no_device_status_and_wakeup_packet" "$PACKET"
assert_file_contains handoff_command "Wake-up packet command: \`./scripts/prepare-p-mustang-018-wakeup-packet.sh\`" "$HANDOFF"

echo "PASS p-mustang-018-build-machine-wakeup-packet"
